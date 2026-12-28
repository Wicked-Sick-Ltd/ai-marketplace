#!/usr/bin/env python3
"""Smoke tests for marketplace catalog validation."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
VALIDATE = ROOT / "scripts" / "validate.py"

sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402


def expect_fail(what: str, expected: str, call) -> None:
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        try:
            call()
        except SystemExit:
            if expected not in buf.getvalue():
                raise SystemExit(f"wrong error for {what}: {buf.getvalue()}")
            return
    raise SystemExit(f"validator accepted {what}")


def run_validate() -> None:
    proc = subprocess.run(
        [sys.executable, str(VALIDATE)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(f"validate.py failed:\n{proc.stdout}\n{proc.stderr}")
    if "ok: marketplace catalogs are valid" not in proc.stdout:
        raise SystemExit(f"unexpected validate.py output:\n{proc.stdout}")


PR_FLOW_SHA = "4d1dc387bc618b32ae2120aa6603bf9914ff5218"
PR_FLOW_VERSION = "1.1.5"
PONYTAIL_SHA = "c01848810e995f356b91dfcf5d1d24fa8c5dda67"
PONYTAIL_VERSION = "5.4.0"


def cursor_accepts_pr_flow_github_pin() -> None:
    source = {
        "source": "github",
        "repo": "Wicked-Sick-Ltd/pr-flow",
        "sha": PR_FLOW_SHA,
    }
    if validate._cursor_source_path("pr-flow", source) is not None:
        raise SystemExit("pr-flow github pin should not resolve to a local directory")
    expect_fail(
        "pr-flow pointed at another repository",
        "Wicked-Sick-Ltd/pr-flow",
        lambda: validate._cursor_source_path(
            "pr-flow",
            {
                "source": "github",
                "repo": "Wicked-Sick-Ltd/ai-grok-repo",
                "sha": "a" * 40,
            },
        ),
    )
    expect_fail(
        "pr-flow with a short sha",
        "40 lowercase hex chars",
        lambda: validate._cursor_source_path(
            "pr-flow",
            {"source": "github", "repo": "Wicked-Sick-Ltd/pr-flow", "sha": "abc"},
        ),
    )


def pr_flow_pins_dedicated_repo() -> None:
    expected = {
        "claude": {
            "source": "github",
            "repo": "Wicked-Sick-Ltd/pr-flow",
            "sha": PR_FLOW_SHA,
        },
        "cursor": {
            "source": "github",
            "repo": "Wicked-Sick-Ltd/pr-flow",
            "sha": PR_FLOW_SHA,
        },
        "codex": {
            "source": "url",
            "url": "https://github.com/Wicked-Sick-Ltd/pr-flow.git",
            "sha": PR_FLOW_SHA,
        },
        "copilot": {
            "source": "url",
            "url": "https://github.com/Wicked-Sick-Ltd/pr-flow.git",
            "sha": PR_FLOW_SHA,
        },
    }
    descriptions = {
        "claude": "Skills and a Bash/gh/jq helper for creating pull requests, waiting for checks, addressing reviews and landing changes.",
        "codex": "Skills and a Bash/gh/jq helper for creating pull requests, waiting for checks, addressing reviews and landing changes.",
        "copilot": "Skills and a Bash/gh/jq helper for creating pull requests, waiting for checks, addressing reviews and landing changes.",
        "cursor": "Skills and a Bash/gh/jq helper for opening a finished pull request ready for review, waiting for checks, addressing reviews and landing changes.",
    }
    categories = {
        "claude": "productivity",
        "cursor": "developer-tools",
        "codex": "Developer Tools",
        "copilot": "productivity",
    }
    for key, source in expected.items():
        data = json.loads(validate.INDEXES[key].read_text())
        matches = [plugin for plugin in data["plugins"] if plugin.get("name") == "pr-flow"]
        if len(matches) != 1:
            raise SystemExit(f"{key} should list pr-flow once, found {len(matches)}")
        plugin = matches[0]
        if plugin.get("source") != source:
            raise SystemExit(f"{key} pr-flow source is {plugin.get('source')!r}")
        if plugin.get("description") != descriptions[key]:
            raise SystemExit(f"{key} pr-flow description drifted")
        if plugin.get("category") != categories[key]:
            raise SystemExit(f"{key} pr-flow category is {plugin.get('category')!r}")
        if key == "codex":
            policy = plugin.get("policy")
            if policy != {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}:
                raise SystemExit(f"codex pr-flow policy is {policy!r}")
            if "version" in plugin:
                raise SystemExit("codex pr-flow must not grow a version field")
        elif plugin.get("version") != "1.1.5":
            raise SystemExit(f"{key} pr-flow version is {plugin.get('version')!r}")
        blob = json.dumps(plugin)
        if "ai-grok-repo" in blob or "plugins/pr-flow" in blob:
            raise SystemExit(f"{key} pr-flow still points at the old tree")
    if (ROOT / "plugins" / "pr-flow").exists():
        raise SystemExit("plugins/pr-flow must not be vendored")


def cursor_accepts_external_github_pin() -> None:
    source = {
        "source": "github",
        "repo": "Wicked-Sick-Ltd/agent-workflows",
        "sha": "a" * 40,
    }
    if validate._cursor_source_path("agent-workflows", source) is not None:
        raise SystemExit("external github pin should not resolve to a local directory")
    sub = {
        "source": "github",
        "repo": "Wicked-Sick-Ltd/ai-cursor-repo",
        "path": "plugins/estate-maintenance",
        "sha": "b" * 40,
    }
    if validate._cursor_source_path("estate-maintenance", sub) is not None:
        raise SystemExit("subdirectory github pin should not resolve locally")
    expect_fail(
        "a Cursor path that escapes the source repo",
        "stay inside the source repository",
        lambda: validate._cursor_source_path(
            "estate-maintenance",
            {**sub, "path": "../secrets"},
        ),
    )
    expect_fail(
        "a Windows path that escapes with backslashes",
        "stay inside the source repository",
        lambda: validate._cursor_source_path(
            "estate-maintenance",
            {**sub, "path": "plugins\\..\\..\\outside"},
        ),
    )
    expect_fail(
        "a drive-qualified Windows path",
        "stay inside the source repository",
        lambda: validate._cursor_source_path(
            "estate-maintenance",
            {**sub, "path": "C:\\outside"},
        ),
    )
    expect_fail(
        "a non-string path",
        "non-empty string",
        lambda: validate._cursor_source_path(
            "estate-maintenance",
            {**sub, "path": 12},
        ),
    )


def cursor_rejects_github_source() -> None:
    expect_fail(
        "a Cursor GitHub SHA source",
        "in-repo path",
        lambda: validate._cursor_source_path(
            "token-usage",
            {
                "source": "github",
                "repo": "Wicked-Sick-Ltd/token-usage",
                "sha": "67164452fb51eff2e76df65b937dd3e725b75103",
            },
        ),
    )


def codex_shape_validates() -> None:
    names = validate.codex_plugin_names(
        {
            "plugins": [
                {
                    "name": "wizzo-fleet-presence",
                    "source": {
                        "source": "url",
                        "url": "https://github.com/Wicked-Sick-Ltd/ai-codex-repo.git",
                        "sha": "a" * 40,
                    },
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Developer Tools",
                }
            ]
        }
    )
    if names != ["wizzo-fleet-presence"]:
        raise SystemExit(f"unexpected codex_plugin_names result: {names}")


def claude_catalog(source: object) -> dict:
    return {"plugins": [{"name": "wizzo-fleet-presence", "source": source}]}


def sha_pin_is_enforced() -> None:
    expect_fail(
        "a Claude source object with no sha",
        "40 lowercase hex chars",
        lambda: validate.plugin_names(
            claude_catalog(
                {
                    "source": "git-subdir",
                    "url": "https://github.com/Wicked-Sick-Ltd/claude-repo.git",
                    "path": "plugins/wizzo-fleet-presence",
                }
            ),
            require_sha=True,
        ),
    )
    expect_fail(
        "a Claude entry with no source",
        "source object pinned to a sha",
        lambda: validate.plugin_names(claude_catalog(None), require_sha=True),
    )
    expect_fail(
        "a Claude entry whose source is a bare string",
        "source object pinned to a sha",
        lambda: validate.plugin_names(
            claude_catalog("plugins/wizzo-fleet-presence"), require_sha=True
        ),
    )
    expect_fail(
        "a Claude github source with no repo",
        "github source missing repo",
        lambda: validate.plugin_names(
            claude_catalog(
                {
                    "source": "github",
                    "sha": "0cb15af9a28adac61f0c7e9ffc709f96b5d92576",
                }
            ),
            require_sha=True,
        ),
    )


def duplicate_names_fail_on_every_catalog() -> None:
    for label in ("Claude", "Cursor", "Codex", "Copilot"):
        expect_fail(
            f"duplicate names in the {label} catalog",
            f"duplicate plugin names in {label} catalog",
            lambda label=label: validate.check_names(
                label, ["wizzo-fleet-presence", "wizzo-fleet-presence"]
            ),
        )
    validate.check_names("Copilot", ["token-usage"])
    validate.check_names("Gemini", ["token-usage"])
    expect_fail(
        "token-usage on an unverified host",
        "without a supported runtime",
        lambda: validate.check_names("Unverified", ["token-usage"]),
    )


def codex_native_sources():
    source = {"source": "git-subdir", "url": "https://github.com/Wicked-Sick-Ltd/ai-codex-repo.git",
              "path": "plugins/example", "sha": "a" * 40, "ref": "main"}
    entry = {"name": "pr-flow", "source": source,
             "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
             "category": "Developer Tools"}
    assert validate.codex_plugin_names({"plugins": [entry]}) == ["pr-flow"]
    for key, value, error in [("sha", "main", "40 lowercase"),
                              ("path", "", "missing path"),
                              ("path", "../outside", "inside the source"),
                              ("ref", "", "non-empty")]:
        bad = dict(entry, source=dict(source, **{key: value}))
        expect_fail(f"invalid Codex {key}", error,
                    lambda: validate.codex_plugin_names({"plugins": [bad]}))
    missing_pin = dict(entry, source={k: v for k, v in source.items() if k != "sha"})
    expect_fail("unversioned Codex source", "pinned to a sha",
                lambda: validate.codex_plugin_names({"plugins": [missing_pin]}))
    local_base = {
        "name": "bare",
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": "Developer Tools",
    }
    for path in ("", "   ", None, 1):
        expect_fail(
            f"a Codex local source with path {path!r}",
            "missing path",
            lambda path=path: validate.codex_plugin_names(
                {"plugins": [dict(local_base, source={"source": "local", "path": path})]}
            ),
        )
    validate.check_names("Codex", ["token-usage"])


TREE_HASH_ONLY = (
    "- Skill tree at that commit: `cef77bef9a6706476bd5fdae6cb42d534fac676e`.\n"
)
UPSTREAM_SHA = "5ba30a22df385e75135101e3f886471ee0e9ee9d"


def relative_source_records_provenance() -> None:
    """A directory source names a labeled upstream commit or the first-party form."""
    if validate.provenance_recorded(UPSTREAM_SHA):
        raise SystemExit("a bare hash must not count as an upstream commit")
    if validate.provenance_recorded(TREE_HASH_ONLY):
        raise SystemExit("a tree hash must not count as an upstream commit")
    if validate.upstream_commit_recorded(TREE_HASH_ONLY):
        raise SystemExit("a tree-hash line must not match an upstream-commit label")
    for labeled in (
        f"- Source commit: `{UPSTREAM_SHA}`\n",
        f"- Content source: `Wicked-Sick-Ltd/example` `plugins/name` at `{UPSTREAM_SHA}` (`main`).\n",
        f"- Pinned checkout: `Wicked-Sick-Ltd/example` `plugins/name` at `{UPSTREAM_SHA}`.\n",
    ):
        if not validate.provenance_recorded(labeled):
            raise SystemExit(f"labeled upstream commit was rejected: {labeled}")
    if not validate.provenance_recorded(
        "Provenance: first-party. There is no separate upstream pin."
    ):
        raise SystemExit("the first-party statement must count as provenance")
    if validate.provenance_recorded("This package declares nothing about provenance."):
        raise SystemExit("a VENDORED.md without a commit or the statement must fail")
    if validate.provenance_recorded("short sha 5ba30a22 is not a pin"):
        raise SystemExit("a short hex string must not count as an upstream commit")
    amiga = (ROOT / "plugins" / "amiga-decoding" / "VENDORED.md").read_text()
    if not validate.upstream_commit_recorded(amiga):
        raise SystemExit("amiga-decoding VENDORED.md must record an upstream commit")
    without_source = "\n".join(
        line for line in amiga.splitlines() if "Content source:" not in line
    )
    if validate.provenance_recorded(without_source):
        raise SystemExit("amiga-decoding provenance must not survive on its skill-tree hash")
    for name in ("token-usage", "publicuniverse", "obsidian"):
        text = (ROOT / "plugins" / name / "VENDORED.md").read_text()
        if not validate.upstream_commit_recorded(text):
            raise SystemExit(f"{name} VENDORED.md must identify an upstream commit")
    red_team = (ROOT / "plugins" / "red-team-review" / "VENDORED.md").read_text()
    if validate.NO_UPSTREAM_PIN not in red_team.lower():
        raise SystemExit("red-team-review VENDORED.md must state there is no separate upstream pin")
    if validate.upstream_commit_recorded(red_team):
        raise SystemExit("red-team-review VENDORED.md must not invent an upstream commit")


def _cursor_package(plugin_dir: Path, vendored: str | None) -> None:
    manifest_dir = plugin_dir / ".cursor-plugin"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (manifest_dir / "plugin.json").write_text("{}\n")
    if vendored is not None:
        (plugin_dir / "VENDORED.md").write_text(vendored)


def provenance_is_required_for_cursor_and_relative_sources() -> None:
    """Missing and unlabeled provenance fail on Claude, Codex, and Cursor."""
    saved = validate.ROOT
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            validate.ROOT = root
            bare = root / "plugins" / "bare"
            _cursor_package(bare, None)
            claude = {"plugins": [{"name": "bare", "source": "./plugins/bare"}]}
            codex_local = {
                "plugins": [
                    {
                        "name": "bare",
                        "source": {"source": "local", "path": "./plugins/bare"},
                        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                        "category": "Developer Tools",
                    }
                ]
            }
            expect_fail(
                "a relative source with no VENDORED.md",
                "needs",
                lambda: validate.plugin_names(claude, require_sha=True),
            )
            expect_fail(
                "a Cursor package with no VENDORED.md",
                "needs",
                lambda: validate.cursor_plugin_names(
                    {"plugins": [{"name": "bare", "source": "plugins/bare"}]}
                ),
            )
            expect_fail(
                "a Codex local source with no VENDORED.md",
                "needs",
                lambda: validate.codex_plugin_names(codex_local),
            )
            _cursor_package(bare, TREE_HASH_ONLY)
            expect_fail(
                "a relative source whose only hash is a tree hash",
                "must identify an upstream commit",
                lambda: validate.plugin_names(claude, require_sha=True),
            )
            expect_fail(
                "a Cursor package whose only hash is a tree hash",
                "must identify an upstream commit",
                lambda: validate.cursor_plugin_names(
                    {"plugins": [{"name": "bare", "source": "plugins/bare"}]}
                ),
            )
            expect_fail(
                "a Codex local source whose only hash is a tree hash",
                "must identify an upstream commit",
                lambda: validate.codex_plugin_names(codex_local),
            )
            (bare / "VENDORED.md").write_text("")
            expect_fail(
                "a Cursor package with an empty VENDORED.md",
                "must identify an upstream commit",
                lambda: validate.cursor_plugin_names(
                    {"plugins": [{"name": "bare", "source": "plugins/bare"}]}
                ),
            )
            resolved = root / "vendor" / "plugins" / "bare"
            _cursor_package(resolved, "There is no separate upstream pin.\n")
            (bare / "VENDORED.md").write_text(TREE_HASH_ONLY)
            names = validate.cursor_plugin_names(
                {
                    "metadata": {"pluginRoot": "vendor"},
                    "plugins": [{"name": "bare", "source": "plugins/bare"}],
                }
            )
            if names != ["bare"]:
                raise SystemExit(f"Cursor provenance ignored pluginRoot: {names}")
            (resolved / "VENDORED.md").write_text(TREE_HASH_ONLY)
            (bare / "VENDORED.md").write_text(
                f"- Source commit: `{UPSTREAM_SHA}`\n"
            )
            expect_fail(
                "a Cursor package whose resolved directory has only a tree hash",
                "must identify an upstream commit",
                lambda: validate.cursor_plugin_names(
                    {
                        "metadata": {"pluginRoot": "vendor"},
                        "plugins": [{"name": "bare", "source": "plugins/bare"}],
                    }
                ),
            )
    finally:
        validate.ROOT = saved


def vendored_relative_source_is_allowed() -> None:
    names = validate.plugin_names(
        {"plugins": [{"name": "amiga-decoding", "source": "./plugins/amiga-decoding"}]},
        require_sha=True,
    )
    if names != ["amiga-decoding"]:
        raise SystemExit(f"relative Claude source was rejected: {names}")
    codex_names = validate.codex_plugin_names(
        {
            "plugins": [
                {
                    "name": "amiga-decoding",
                    "source": "./plugins/amiga-decoding",
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Developer Tools",
                }
            ]
        }
    )
    if codex_names != ["amiga-decoding"]:
        raise SystemExit(f"relative Codex source was rejected: {codex_names}")
    local_names = validate.codex_plugin_names(
        {
            "plugins": [
                {
                    "name": "amiga-decoding",
                    "source": {"source": "local", "path": "./plugins/amiga-decoding"},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Developer Tools",
                }
            ]
        }
    )
    if local_names != ["amiga-decoding"]:
        raise SystemExit(f"Codex local source was rejected: {local_names}")
    expect_fail(
        "a missing vendored directory",
        "not a directory",
        lambda: validate.plugin_names(
            {"plugins": [{"name": "missing", "source": "./plugins/missing-plugin"}]},
            require_sha=True,
        ),
    )
    expect_fail(
        "a vendored source outside plugins/",
        "under ./plugins/",
        lambda: validate.plugin_names(
            {"plugins": [{"name": "docs", "source": "./docs"}]},
            require_sha=True,
        ),
    )


def amiga_decoding_is_public() -> None:
    description = (
        "AI agent plugin that works with any AI agent. Evidence-led Amiga ADF extraction and decompilation to exhaustion, "
        "with separate disk, content and semantic coverage."
    )
    private = (
        "ai-grok-repo",
        "ai-codex-repo",
        "ai-claude-repo",
        "ai-copilot-repo",
        "ai-cursor-repo",
        "ai-gemini-repo",
        "code-catalog",
        "Proprietary",
    )
    # SHA-256 of personal tokens that must not appear. Plaintext is not stored.
    forbidden_sha256 = {
        "0cf548e7d1b66f356aa4be3ef8884f0ec14158a3c09300fb08ed9651f39ddd25",
        "6c2a806e0d9ad255834ea0e03f159be06346c0d7718d6e1e31c330243509fdd6",
    }
    token_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|[A-Za-z0-9]+")
    for key, path in validate.INDEXES.items():
        data = json.loads(path.read_text())
        matches = [plugin for plugin in data["plugins"] if plugin.get("name") == "amiga-decoding"]
        if len(matches) != 1:
            raise SystemExit(f"{key} should list amiga-decoding once, found {len(matches)}")
        plugin = matches[0]
        if plugin.get("description") != description:
            raise SystemExit(f"{key} description drifted: {plugin.get('description')!r}")
        blob = json.dumps(plugin)
        for token in private:
            if token in blob:
                raise SystemExit(f"{key} amiga-decoding still contains {token}")
        for token in token_re.findall(blob):
            digest = hashlib.sha256(token.encode()).hexdigest()
            if digest in forbidden_sha256:
                raise SystemExit(f"{key} amiga-decoding contains a forbidden token")
        source = plugin.get("source")
        if key == "cursor":
            if source != "plugins/amiga-decoding":
                raise SystemExit(f"cursor source is {source!r}")
        elif source != "./plugins/amiga-decoding":
            raise SystemExit(f"{key} source is {source!r}")
        if key != "codex" and plugin.get("version") != "1.0.0":
            raise SystemExit(f"{key} version is {plugin.get('version')!r}")
        if not plugin.get("category"):
            raise SystemExit(f"{key} amiga-decoding is missing category")
    manifest = ROOT / "plugins" / "amiga-decoding" / ".claude-plugin" / "plugin.json"
    version = json.loads(manifest.read_text())["version"]
    if version != "1.0.0":
        raise SystemExit(f"plugin.json version is {version!r}")
    extension = ROOT / "plugins" / "amiga-decoding" / "gemini-extension.json"
    if not extension.is_file():
        raise SystemExit("gemini-extension.json must sit at the plugin root")
    if "contextFileName" in extension.read_text():
        raise SystemExit("gemini-extension.json must not set contextFileName")
    plugin_text = "\n".join(
        path.read_text() for path in (ROOT / "plugins" / "amiga-decoding").rglob("*") if path.is_file()
    )
    for token in token_re.findall(plugin_text):
        digest = hashlib.sha256(token.encode()).hexdigest()
        if digest in forbidden_sha256:
            raise SystemExit("vendored amiga-decoding contains a forbidden token")


OBSIDIAN_SHA = "cd51b7076a1207c805cf1d95da4c56cb96bbe859"
OBSIDIAN_DESCRIPTION = (
    "Vetted Obsidian format skills: Obsidian Flavored Markdown, Bases (.base) "
    "and JSON Canvas. Instruction-only; no shell, network or credentials."
)
OBSIDIAN_SKILLS = ("json-canvas", "obsidian-bases", "obsidian-markdown")
OBSIDIAN_HELD = ("defuddle", "knap", "obsidian-cli", "obsidian-headless")


def obsidian_pin_is_the_merge_commit() -> None:
    """Catalogs pin wicked-main's merge, and the Cursor copy is that same tree."""
    for key, path in validate.INDEXES.items():
        data = json.loads(path.read_text())
        matches = [plugin for plugin in data["plugins"] if plugin.get("name") == "obsidian"]
        if len(matches) != 1:
            raise SystemExit(f"{key} should list obsidian once, found {len(matches)}")
        plugin = matches[0]
        if plugin.get("description") != OBSIDIAN_DESCRIPTION:
            raise SystemExit(f"{key} obsidian description drifted: {plugin.get('description')!r}")
        if not plugin.get("category"):
            raise SystemExit(f"{key} obsidian is missing category")
        blob = json.dumps(plugin)
        for held in OBSIDIAN_HELD:
            if held in blob:
                raise SystemExit(f"{key} obsidian entry names held skill {held}")
        source = plugin.get("source")
        if key == "cursor":
            if source != "plugins/obsidian":
                raise SystemExit(f"cursor obsidian source is {source!r}")
            if plugin.get("version") != "1.2.0":
                raise SystemExit(f"cursor obsidian version is {plugin.get('version')!r}")
            continue
        if not isinstance(source, dict):
            raise SystemExit(f"{key} obsidian source must be an object")
        if source.get("sha") != OBSIDIAN_SHA:
            raise SystemExit(f"{key} obsidian sha is {source.get('sha')!r}")
        if source.get("path") != "plugins/obsidian":
            raise SystemExit(f"{key} obsidian path is {source.get('path')!r}")
        if source.get("ref") != "wicked-main":
            raise SystemExit(f"{key} obsidian ref is {source.get('ref')!r}")
        if key == "copilot":
            if source.get("source") != "github":
                raise SystemExit(f"{key} obsidian source type is {source.get('source')!r}")
            if source.get("repo") != "Wicked-Sick-Ltd/obsidian-skills":
                raise SystemExit(f"{key} obsidian repo is {source.get('repo')!r}")
        else:
            if source.get("url") != "https://github.com/Wicked-Sick-Ltd/obsidian-skills.git":
                raise SystemExit(f"{key} obsidian url is {source.get('url')!r}")
            if source.get("source") != "git-subdir":
                raise SystemExit(f"{key} obsidian source type is {source.get('source')!r}")
        if key != "codex" and plugin.get("version") != "1.2.0":
            raise SystemExit(f"{key} obsidian version is {plugin.get('version')!r}")
        if key == "codex" and "version" in plugin:
            raise SystemExit("codex obsidian must not set version")
    skills_dir = ROOT / "plugins" / "obsidian" / "skills"
    found = tuple(sorted(path.name for path in skills_dir.iterdir() if path.is_dir()))
    if found != OBSIDIAN_SKILLS:
        raise SystemExit(f"vendored obsidian skills are {found}")
    vendored = (ROOT / "plugins" / "obsidian" / "VENDORED.md").read_text()
    if OBSIDIAN_SHA not in vendored:
        raise SystemExit("VENDORED.md is missing the obsidian pin")
    if (ROOT / "plugins" / "obsidian" / "held").exists():
        raise SystemExit("vendored obsidian contains held/")
    for held in OBSIDIAN_HELD:
        if (skills_dir / held).exists():
            raise SystemExit(f"vendored obsidian skills contain {held}")
    gemini = (ROOT / "gemini" / "README.md").read_text()
    if OBSIDIAN_SHA not in gemini or "obsidian" not in gemini:
        raise SystemExit("gemini/README.md must pin obsidian")


AGENT_WORKFLOWS_CURSOR_SHA = "9e38413cdd81bd5491dedebc99991910447d66ad"
AGENT_WORKFLOWS_HOST_REPOS = {
    "claude": "ai-claude-repo",
    "cursor": "ai-cursor-repo",
    "codex": "ai-codex-repo",
    "copilot": "ai-copilot-repo",
}


def agent_workflows_points_at_source_repos() -> None:
    """Every host pins the public Wicked-Sick-Ltd/agent-workflows repository."""
    readme = (ROOT / "README.md").read_text()
    for needle in ("agent-workflows", "ultracode", "ultrareview", "Wicked-Sick-Ltd/agent-workflows"):
        if needle not in readme:
            raise SystemExit(f"README.md is missing {needle}")
    if "plugins/red-team-review" not in readme:
        raise SystemExit("README must keep plugins/red-team-review as the canonical skill package")
    shas = set()
    for key, path in validate.INDEXES.items():
        data = json.loads(path.read_text())
        matches = [plugin for plugin in data["plugins"] if plugin.get("name") == "agent-workflows"]
        if len(matches) != 1:
            raise SystemExit(f"{key} should list agent-workflows once, found {len(matches)}")
        plugin = matches[0]
        source = plugin.get("source")
        if not isinstance(source, dict):
            raise SystemExit(f"{key} agent-workflows source must be an object")
        if source.get("path"):
            raise SystemExit(f"{key} agent-workflows must pin the repository root, not a subdirectory")
        blob = json.dumps(source)
        if "Wicked-Sick-Ltd/agent-workflows" not in blob:
            raise SystemExit(f"{key} agent-workflows source is {source!r}")
        sha = source.get("sha")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise SystemExit(f"{key} agent-workflows sha is {sha!r}")
        shas.add(sha)
        if key == "codex":
            if "version" in plugin:
                raise SystemExit("codex agent-workflows must not set version")
            if plugin.get("policy") != {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}:
                raise SystemExit(f"codex agent-workflows policy is {plugin.get('policy')!r}")
        elif plugin.get("version") != "1.2.0":
            raise SystemExit(f"{key} agent-workflows version is {plugin.get('version')!r}")
    if len(shas) != 1:
        raise SystemExit(f"agent-workflows shas differ: {shas}")


RED_TEAM_DESCRIPTION = (
    "Adversarial fact-check and pre-mortem for a claim, plan, launch or merge. "
    "The reviewer did not author the work and does not fix it. Instructions only."
)


def red_team_review_is_public() -> None:
    """The public skill is listed on every host and names no private source."""
    private = (
        "ultracode",
        "ultrareview",
        "ai-grok-repo",
        "ai-codex-repo",
        "ai-claude-repo",
        "ai-copilot-repo",
        "ai-cursor-repo",
        "ai-gemini-repo",
        "skills-port",
        "code-catalog",
    )
    forbidden_sha256 = {
        "0cf548e7d1b66f356aa4be3ef8884f0ec14158a3c09300fb08ed9651f39ddd25",
        "6c2a806e0d9ad255834ea0e03f159be06346c0d7718d6e1e31c330243509fdd6",
    }
    token_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|[A-Za-z0-9]+")
    for key, path in validate.INDEXES.items():
        data = json.loads(path.read_text())
        matches = [plugin for plugin in data["plugins"] if plugin.get("name") == "red-team-review"]
        if len(matches) != 1:
            raise SystemExit(f"{key} should list red-team-review once, found {len(matches)}")
        plugin = matches[0]
        if plugin.get("description") != RED_TEAM_DESCRIPTION:
            raise SystemExit(f"{key} red-team-review description drifted: {plugin.get('description')!r}")
        blob = json.dumps(plugin)
        for token in private:
            if token in blob:
                raise SystemExit(f"{key} red-team-review still contains {token}")
        for token in token_re.findall(blob):
            digest = hashlib.sha256(token.encode()).hexdigest()
            if digest in forbidden_sha256:
                raise SystemExit(f"{key} red-team-review contains a forbidden token")
        source = plugin.get("source")
        if key == "cursor":
            if source != "plugins/red-team-review":
                raise SystemExit(f"cursor source is {source!r}")
        elif source != "./plugins/red-team-review":
            raise SystemExit(f"{key} source is {source!r}")
        if key == "codex":
            if "version" in plugin:
                raise SystemExit("codex red-team-review must not set version")
            if plugin.get("category") != "Developer Tools":
                raise SystemExit(f"codex category is {plugin.get('category')!r}")
        else:
            if plugin.get("version") != "1.0.0":
                raise SystemExit(f"{key} version is {plugin.get('version')!r}")
            if plugin.get("category") != "developer-tools":
                raise SystemExit(f"{key} category is {plugin.get('category')!r}")
    manifest = ROOT / "plugins" / "red-team-review" / ".claude-plugin" / "plugin.json"
    version = json.loads(manifest.read_text())["version"]
    if version != "1.0.0":
        raise SystemExit(f"plugin.json version is {version!r}")
    extension = ROOT / "plugins" / "red-team-review" / "gemini-extension.json"
    if not extension.is_file():
        raise SystemExit("gemini-extension.json must sit at the plugin root")
    if "contextFileName" in extension.read_text():
        raise SystemExit("gemini-extension.json must not set contextFileName")
    skill = ROOT / "plugins" / "red-team-review" / "skills" / "red-team-review" / "SKILL.md"
    skill_text = skill.read_text()
    if "an independent code review" not in skill_text:
        raise SystemExit("skill must pair code review with an independent review")
    if "fresh, isolated contexts" not in skill_text or "same conversation" not in skill_text:
        raise SystemExit("skill must require fresh isolated prosecutor and defender contexts")
    if "independent session" not in skill_text:
        raise SystemExit("skill must ask for independent sessions when the host cannot isolate contexts")
    if "or passes" in skill_text:
        raise SystemExit("skill must not offer a same-conversation pass as isolation")
    if "the fallback when neither HOLDS nor FAILS is established" not in skill_text:
        raise SystemExit("UNPROVEN must be the fallback when neither HOLDS nor FAILS is established")
    if "material objection" not in skill_text:
        raise SystemExit("UNPROVEN must cover an unanswered material objection")
    if "ultracode" in skill_text or "ultrareview" in skill_text:
        raise SystemExit("skill must not name unpublished review workflows")
    package_readme = (ROOT / "plugins" / "red-team-review" / "README.md").read_text()
    if "does not run tools" in package_readme or "call a network" in package_readme:
        raise SystemExit("package README must not guarantee the review avoids tools or the network")
    if "Carrying out the review may" not in package_readme:
        raise SystemExit("package README must distinguish the package from the review")
    if "agy plugin install" not in package_readme:
        raise SystemExit("package README must include the Antigravity install")
    plugin_text = "\n".join(
        path.read_text() for path in (ROOT / "plugins" / "red-team-review").rglob("*") if path.is_file()
    )
    for token in private:
        if token in plugin_text:
            raise SystemExit(f"red-team-review plugin contains {token}")
    for token in token_re.findall(plugin_text):
        digest = hashlib.sha256(token.encode()).hexdigest()
        if digest in forbidden_sha256:
            raise SystemExit("red-team-review plugin contains a forbidden token")
    readme = (ROOT / "README.md").read_text()
    if not any(line.startswith("| red-team-review |") for line in readme.splitlines()):
        raise SystemExit("README inventory is missing red-team-review")
    gemini = (ROOT / "gemini" / "README.md").read_text()
    if "plugins/red-team-review" not in gemini:
        raise SystemExit("gemini/README.md must document red-team-review")
    section = gemini.split("## Red-team review", 1)[-1].split("\n## ", 1)[0]
    if "agy plugin install" not in section or "gemini extensions install" not in section:
        raise SystemExit("gemini/README.md must give Antigravity and Gemini CLI install steps")


def public_setup_plugins_are_local() -> None:
    """onboarding and product-lifecycle install from this repo and name no vault."""
    versions = {"onboarding": "1.0.0", "product-lifecycle": "1.0.1"}
    forbidden = (
        "op://",
        "Shared-Secrets",
        "gmail.com",
        "llm1",
        "coordctl",
        "Developer/GitHub",
        "Jarvis-WS",
    )
    readme = (ROOT / "README.md").read_text()
    private_doc = (ROOT / "docs" / "private-plugins.md").read_text()
    for needle in ("gh auth login", "gh auth setup-git", "GITHUB_TOKEN", "session-lifecycle", "wizzo-fleet-presence"):
        if needle not in private_doc:
            raise SystemExit(f"docs/private-plugins.md is missing {needle}")
    if "docs/private-plugins.md" not in readme:
        raise SystemExit("README must link the private-plugin note")
    for name, version in versions.items():
        for key, path in validate.INDEXES.items():
            data = json.loads(path.read_text())
            matches = [plugin for plugin in data["plugins"] if plugin.get("name") == name]
            if len(matches) != 1:
                raise SystemExit(f"{key} should list {name} once, found {len(matches)}")
            plugin = matches[0]
            source = plugin.get("source")
            expected = f"plugins/{name}" if key == "cursor" else f"./plugins/{name}"
            if source != expected:
                raise SystemExit(f"{key} {name} source is {source!r}")
            blob = json.dumps(plugin)
            for token in forbidden:
                if token in blob:
                    raise SystemExit(f"{key} {name} catalog entry contains {token}")
            if key == "codex":
                if "version" in plugin:
                    raise SystemExit(f"codex {name} must not set version")
            elif plugin.get("version") != version:
                raise SystemExit(f"{key} {name} version is {plugin.get('version')!r}")
        manifest = json.loads((ROOT / "plugins" / name / ".claude-plugin" / "plugin.json").read_text())
        if manifest.get("version") != version:
            raise SystemExit(f"{name} plugin.json version is {manifest.get('version')!r}")
        for rel in (
            ".claude-plugin/plugin.json",
            ".cursor-plugin/plugin.json",
            ".codex-plugin/plugin.json",
            ".github/plugin/plugin.json",
            ".plugin/plugin.json",
            "gemini-extension.json",
            "VENDORED.md",
        ):
            if not (ROOT / "plugins" / name / rel).is_file():
                raise SystemExit(f"{name} is missing {rel}")
        codex_manifest = json.loads((ROOT / "plugins" / name / ".codex-plugin" / "plugin.json").read_text())
        prompt = codex_manifest.get("interface", {}).get("defaultPrompt")
        if not isinstance(prompt, list) or not all(isinstance(item, str) for item in prompt):
            raise SystemExit(f"{name} Codex defaultPrompt must be a list of strings")
        for path in (ROOT / "plugins" / name).rglob("*"):
            if not path.is_file() or path.name == "VENDORED.md":
                continue
            text = path.read_text()
            for token in forbidden + ("ai-claude-repo", "ai-codex-repo"):
                if token in text:
                    raise SystemExit(f"{path.relative_to(ROOT)} contains {token}")
        published = "\n".join(
            path.read_text()
            for path in (ROOT / "plugins" / name).rglob("*")
            if path.is_file() and path.name != "VENDORED.md"
        )
        for snapshot in ("5.7%", "94.3%", "£300,000", "57,443", "19,548", "Playwire"):
            if snapshot in published:
                raise SystemExit(f"{name} still publishes {snapshot}")
        if name == "onboarding":
            for skill in ("onboard", "verify-setup"):
                text = (ROOT / "plugins" / name / "skills" / skill / "SKILL.md").read_text()
                for host in ("Claude", "Codex", "Cursor", "Copilot"):
                    if host not in text:
                        raise SystemExit(f"{skill} does not name {host}")
                if "`codex` (required)" in text:
                    raise SystemExit(f"{skill} still requires Codex on every host")
                if "not a failed check because `codex` is absent" not in text:
                    raise SystemExit(f"{skill} must allow a machine without Codex")
                if "run the bootstrap for HOST" in text:
                    raise SystemExit(f"{skill} still sends every host to the bootstrap")
                if "mkdir -p" not in text or "CONVENTIONS.md" not in text:
                    raise SystemExit(f"{skill} has no portfolio-root setup for Cursor and Copilot")
            verify = (ROOT / "plugins" / name / "skills" / "verify-setup" / "SKILL.md").read_text()
            if "wicked-sick-codex" in verify:
                raise SystemExit("verify-setup still installs only from the private Codex catalogue")
        legal = (ROOT / "plugins" / "product-lifecycle" / "skills" / "product-legal" / "SKILL.md").read_text()
        legal_description = legal.split("---", 2)[1]
        if "execute the DPA" in legal_description:
            raise SystemExit("product-legal description still says it executes the DPA")
        if "does not approve, sign, or execute" not in legal_description:
            raise SystemExit("product-legal description must keep the signature boundary")
        scoring = (ROOT / "plugins" / "product-lifecycle" / "skills" / "opportunity-scoring" / "SKILL.md").read_text()
        scoring_description = scoring.split("---", 2)[1]
        if "Decide whether" in scoring_description:
            raise SystemExit("opportunity-scoring description still records the investment decision")
        if "human approval" not in scoring_description:
            raise SystemExit("opportunity-scoring description must leave the decision to a person")
        icp = (ROOT / "plugins" / "product-lifecycle" / "skills" / "product-icp" / "SKILL.md").read_text()
        icp_description = icp.split("---", 2)[1]
        if "Writes the chosen ICP" in icp_description:
            raise SystemExit("product-icp description still writes the Audience field")
        if "does not write that field" not in icp_description:
            raise SystemExit("product-icp description must leave Audience to a person")
        if "using Apollo counts" in icp_description:
            raise SystemExit("product-icp description still says it uses Apollo counts")
        if "does not call Apollo" not in icp_description:
            raise SystemExit("product-icp description must refuse an Apollo call")
        lifecycle = (ROOT / "plugins" / "product-lifecycle" / "README.md").read_text()
        if "Claude invokes a skill as `/product-scope`" in lifecycle:
            raise SystemExit("product-lifecycle README still uses a bare Claude command")
        if "/product-lifecycle:product-scope" not in lifecycle or "$product-scope" not in lifecycle:
            raise SystemExit("product-lifecycle README omits the host command namespaces")
        if name == "onboarding" and "/onboarding:onboard" not in verify:
            raise SystemExit("verify-setup still points every host at the Codex command")
        readme = (ROOT / "README.md").read_text()
        codex_doc = (ROOT / "docs" / "codex-integration.md").read_text()
        cursor_doc = (ROOT / "docs" / "cursor-integration.md").read_text()
        for label, text in (("README", readme), ("docs/codex-integration.md", codex_doc)):
            if "onboarding" not in text or "product-lifecycle" not in text:
                raise SystemExit(f"{label} omits the local onboarding and product-lifecycle installs")
            if "--sparse .agents/plugins" not in text:
                raise SystemExit(f"{label} no longer documents the sparse marketplace add")
        for plugin in ("onboarding", "product-lifecycle"):
            if f"`ai-codex-repo` `plugins/{plugin}`" in codex_doc:
                raise SystemExit(f"codex-integration still requires organisation access for {plugin}")
        if "five first-party" in codex_doc or "**twelve**" in codex_doc:
            raise SystemExit("codex-integration still describes the old package count or private set")
        failure = codex_doc.split("## If adding or installing fails", 1)[1].split("## ", 1)[0]
        local_installs = (
            "**amiga-decoding**",
            "**red-team-review**",
            "**asana-work-picker**",
            "**bounceiq**",
            "**textexpander**",
            "**onboarding**",
            "**product-lifecycle**",
        )
        for plugin in local_installs:
            if failure.count(plugin) != 1:
                raise SystemExit(
                    f"codex install-failure section lists {plugin} {failure.count(plugin)} times"
                )
        if "**amiga-decoding**,\n**red-team-review**," not in failure:
            raise SystemExit("codex install-failure list must continue with red-team-review")
        if "those seven" not in failure:
            raise SystemExit("codex install-failure section must count the seven local installs")
        codex_private_sha = "15e471147d7a1f61cdec5fc77b2be23a415e79d9"
        if "d55f2c14259f3079aad43763d46a25bc4b06edfd" in codex_doc or "d55f2c14259f3079aad43763d46a25bc4b06edfd" in readme:
            raise SystemExit("stale Codex session-lifecycle pin remains in the docs")
        for plugin in ("estate-maintenance", "session-lifecycle", "wizzo-fleet-presence"):
            codex_row = f"| {plugin} |"
            if not any(line.startswith(codex_row) and codex_private_sha in line for line in codex_doc.splitlines()):
                raise SystemExit(f"codex-integration {plugin} row is not pinned to {codex_private_sha}")
            if not any(line.startswith(codex_row) and codex_private_sha in line for line in readme.splitlines()):
                raise SystemExit(f"README {plugin} row is not pinned to {codex_private_sha}")
        private_line = "Private host plugins (`estate-maintenance`, `onboarding`, `product-lifecycle`"
        if private_line in cursor_doc:
            raise SystemExit("cursor-integration still requires a private marketplace import for public plugins")
        if "do not need `ai-cursor-repo`" not in cursor_doc:
            raise SystemExit("cursor-integration must say the public plugins need no second import")
        vendored = (ROOT / "plugins" / name / "VENDORED.md").read_text()
        for sha in (
            "fdea66a23473481e5a11d9ba178ec6850014d3e0",
            "06f5c0a19808e91ccc53bba9111346fdbb86ee23",
        ):
            if f"`{sha}`" not in vendored:
                raise SystemExit(f"{name} VENDORED.md is missing {sha}")


HELIO_SHA = "28ea7e7254c7a778f635185805badd09b9568721"
HELIO_PLUGINS = {
    "helioadditive-dragon": "dragon",
    "scripting": "scripting",
    "helioadditive-slicing": "slicing",
}
HELIO_VERSIONS = {
    "helioadditive-dragon": "0.1.2",
    "scripting": "0.1.1",
    "helioadditive-slicing": "0.1.2",
}
HELIO_CURSOR_REASON = "no Cursor variant in Helio-Additive/ai-plugins"
HELIO_COPILOT_REASON = "no Copilot package in Helio-Additive/ai-plugins"


def helio_plugins_are_pinned() -> None:
    """Third-party Helio plugins are pinned on Claude and Codex, and omitted elsewhere."""
    allow = json.loads((ROOT / "scripts" / "catalog_allowlist.json").read_text())
    readme = (ROOT / "README.md").read_text()
    readme_lines = readme.splitlines()
    codex_doc = (ROOT / "docs" / "codex-integration.md").read_text()
    cursor_doc = (ROOT / "docs" / "cursor-integration.md").read_text()
    stale_sha = "8bc7a5fb50a80e609ce73544b081219a901041ec"
    for label, text in (
        ("README", readme),
        ("docs/codex-integration.md", codex_doc),
        ("docs/cursor-integration.md", cursor_doc),
    ):
        if stale_sha in text:
            raise SystemExit(f"{label} still pins Helio plugins to {stale_sha}")
        if HELIO_SHA not in text:
            raise SystemExit(f"{label} must pin Helio plugins to {HELIO_SHA}")
    for name, slug in HELIO_PLUGINS.items():
        if allow.get("cursor", {}).get(name) != HELIO_CURSOR_REASON:
            raise SystemExit(f"cursor allowlist for {name} is {allow.get('cursor', {}).get(name)!r}")
        if allow.get("copilot", {}).get(name) != HELIO_COPILOT_REASON:
            raise SystemExit(f"copilot allowlist for {name} is {allow.get('copilot', {}).get(name)!r}")
        if not any(name in line and HELIO_CURSOR_REASON in line for line in readme_lines):
            raise SystemExit(f"README must name {name} and the Cursor allowlist reason on one line")
        if not any(name in line and HELIO_COPILOT_REASON in line for line in readme_lines):
            raise SystemExit(f"README must name {name} and the Copilot allowlist reason on one line")
        expected_version = HELIO_VERSIONS[name]
        if not any(
            line.startswith(f"| {name} |") and expected_version in line and HELIO_SHA in line
            for line in readme_lines
        ):
            raise SystemExit(f"README must pin {name} {expected_version} to {HELIO_SHA}")
    for key, path in validate.INDEXES.items():
        data = json.loads(path.read_text())
        by_name = {plugin.get("name"): plugin for plugin in data["plugins"]}
        for name, slug in HELIO_PLUGINS.items():
            plugin = by_name.get(name)
            if key in ("cursor", "copilot"):
                if plugin is not None:
                    raise SystemExit(f"{key} lists {name} without a {key} package")
                continue
            if plugin is None:
                raise SystemExit(f"{key} is missing {name}")
            if plugin.get("version") != HELIO_VERSIONS[name]:
                raise SystemExit(
                    f"{key} {name} version is {plugin.get('version')!r}, expected {HELIO_VERSIONS[name]}"
                )
            author = plugin.get("author") or {}
            if author.get("name") != "Helio-Additive":
                raise SystemExit(f"{key} {name} author is {author!r}")
            if plugin.get("license") != "Helio AI Plugins License":
                raise SystemExit(f"{key} {name} license is {plugin.get('license')!r}")
            if plugin.get("repository") != "https://github.com/Helio-Additive/ai-plugins":
                raise SystemExit(f"{key} {name} repository is {plugin.get('repository')!r}")
            source = plugin.get("source")
            if not isinstance(source, dict) or source.get("sha") != HELIO_SHA or source.get("ref") != "main":
                raise SystemExit(f"{key} {name} source is {source!r}")
            if source.get("source") != "git-subdir":
                raise SystemExit(f"{key} {name} source type is {source.get('source')!r}")
            host_dir = "anthropic" if key == "claude" else "codex"
            expected_path = f"plugins/{slug}/_generated/{host_dir}"
            if source.get("path") != expected_path:
                raise SystemExit(f"{key} {name} path is {source.get('path')!r}")
            if name == "scripting" and "homepage" in plugin:
                raise SystemExit("scripting has no homepage in Helio's plugin.json")
            if name != "scripting" and plugin.get("homepage") != "https://www.helioadditive.com":
                raise SystemExit(f"{key} {name} homepage is {plugin.get('homepage')!r}")


ASANA_WORK_PICKER_DESCRIPTION = (
    "Pick matching Asana work, check it is fixable, claim it, and hand the "
    "pull request to pr-flow. Read-only until a card is claimed. Default land "
    "policy is needs-review."
)


def asana_work_picker_is_public() -> None:
    private = (
        "ultracode",
        "ultrareview",
        "ai-grok-repo",
        "ai-codex-repo",
        "ai-claude-repo",
        "ai-copilot-repo",
        "ai-cursor-repo",
        "ai-gemini-repo",
        "skills-port",
        "code-catalog",
    )
    forbidden_sha256 = {
        "0cf548e7d1b66f356aa4be3ef8884f0ec14158a3c09300fb08ed9651f39ddd25",
        "6c2a806e0d9ad255834ea0e03f159be06346c0d7718d6e1e31c330243509fdd6",
    }
    token_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|[A-Za-z0-9]+")
    for key, path in validate.INDEXES.items():
        data = json.loads(path.read_text())
        matches = [plugin for plugin in data["plugins"] if plugin.get("name") == "asana-work-picker"]
        if len(matches) != 1:
            raise SystemExit(f"{key} should list asana-work-picker once, found {len(matches)}")
        plugin = matches[0]
        if plugin.get("description") != ASANA_WORK_PICKER_DESCRIPTION:
            raise SystemExit(f"{key} asana-work-picker description drifted: {plugin.get('description')!r}")
        blob = json.dumps(plugin)
        for token in private:
            if token in blob:
                raise SystemExit(f"{key} asana-work-picker still contains {token}")
        for token in token_re.findall(blob):
            digest = hashlib.sha256(token.encode()).hexdigest()
            if digest in forbidden_sha256:
                raise SystemExit(f"{key} asana-work-picker contains a forbidden token")
        source = plugin.get("source")
        if key == "cursor":
            if source != "plugins/asana-work-picker":
                raise SystemExit(f"cursor source is {source!r}")
        elif source != "./plugins/asana-work-picker":
            raise SystemExit(f"{key} source is {source!r}")
        if key == "codex":
            if "version" in plugin:
                raise SystemExit("codex asana-work-picker must not set version")
            if plugin.get("category") != "Developer Tools":
                raise SystemExit(f"codex category is {plugin.get('category')!r}")
        else:
            if plugin.get("version") != "1.0.0":
                raise SystemExit(f"{key} version is {plugin.get('version')!r}")
            if plugin.get("category") != "developer-tools":
                raise SystemExit(f"{key} category is {plugin.get('category')!r}")
    manifest = ROOT / "plugins" / "asana-work-picker" / ".claude-plugin" / "plugin.json"
    version = json.loads(manifest.read_text())["version"]
    if version != "1.0.0":
        raise SystemExit(f"plugin.json version is {version!r}")
    extension = ROOT / "plugins" / "asana-work-picker" / "gemini-extension.json"
    if not extension.is_file():
        raise SystemExit("gemini-extension.json must sit at the plugin root")
    if "contextFileName" in extension.read_text():
        raise SystemExit("gemini-extension.json must not set contextFileName")
    skill = ROOT / "plugins" / "asana-work-picker" / "skills" / "asana-work-picker" / "SKILL.md"
    skill_text = skill.read_text()
    for phrase in (
        "dry-run",
        "ensure_fields",
        "pr-flow",
        "needs-review",
        "advisor",
        "dependencies",
        "ASANA_ACCESS_TOKEN",
    ):
        if phrase not in skill_text:
            raise SystemExit(f"skill is missing {phrase}")
    package_readme = (ROOT / "plugins" / "asana-work-picker" / "README.md").read_text()
    for phrase in ("Claude Code", "Codex", "Cursor", "Grok", "agy plugin install"):
        if phrase not in package_readme:
            raise SystemExit(f"package README is missing {phrase}")
    vendored = (ROOT / "plugins" / "asana-work-picker" / "VENDORED.md").read_text()
    if "no separate upstream pin" not in vendored.lower():
        raise SystemExit("asana-work-picker VENDORED.md must state there is no separate upstream pin")
    if re.search(r"`[0-9a-f]{40}`", vendored):
        raise SystemExit("asana-work-picker VENDORED.md must not invent an upstream commit")
    text_suffixes = {".py", ".md", ".json", ".yaml", ".yml", ".txt"}
    plugin_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (ROOT / "plugins" / "asana-work-picker").rglob("*")
        if path.is_file() and path.suffix in text_suffixes and "__pycache__" not in path.parts
    )
    for token in private:
        if token in plugin_text:
            raise SystemExit(f"asana-work-picker plugin contains {token}")
    for token in token_re.findall(plugin_text):
        digest = hashlib.sha256(token.encode()).hexdigest()
        if digest in forbidden_sha256:
            raise SystemExit("asana-work-picker plugin contains a forbidden token")
    readme = (ROOT / "README.md").read_text()
    if not any(line.startswith("| asana-work-picker |") for line in readme.splitlines()):
        raise SystemExit("README inventory is missing asana-work-picker")
    gemini = (ROOT / "gemini" / "README.md").read_text()
    if "plugins/asana-work-picker" not in gemini:
        raise SystemExit("gemini/README.md must document asana-work-picker")
    section = gemini.split("## Asana work picker", 1)[-1].split("\n## ", 1)[0]
    if "agy plugin install" not in section or "gemini extensions install" not in section:
        raise SystemExit("gemini/README.md must give Antigravity and Gemini CLI install steps")

BOUNCEIQ_DESCRIPTION = (
    "Validate one email, clean a contact list, or check a domain's MX, SPF and "
    "DMARC with the BounceIQ remote MCP server."
)
BOUNCEIQ_URL = "https://mcp.bounceiq.com/mcp"
BOUNCEIQ_TOOLS = (
    "verify_email",
    "verify_emails_batch",
    "check_domain_deliverability",
    "get_credits",
)


def _links_host(text: str, host: str) -> bool:
    """True when a URL in text has this hostname, not a lookalike substring."""
    for raw in re.findall(r"https?://[^\s)>\"'`]+", text):
        raw = raw.rstrip(".,;:!")
        if urlparse(raw).hostname == host:
            return True
    return False


def bounceiq_is_registered() -> None:
    """The first-party BounceIQ package is on every host and pins the remote MCP contract."""
    for key, path in validate.INDEXES.items():
        data = json.loads(path.read_text())
        matches = [plugin for plugin in data["plugins"] if plugin.get("name") == "bounceiq"]
        if len(matches) != 1:
            raise SystemExit(f"{key} should list bounceiq once, found {len(matches)}")
        plugin = matches[0]
        if plugin.get("description") != BOUNCEIQ_DESCRIPTION:
            raise SystemExit(f"{key} bounceiq description drifted: {plugin.get('description')!r}")
        source = plugin.get("source")
        if key == "cursor":
            if source != "plugins/bounceiq":
                raise SystemExit(f"cursor source is {source!r}")
        elif source != "./plugins/bounceiq":
            raise SystemExit(f"{key} source is {source!r}")
        if key == "codex":
            if "version" in plugin:
                raise SystemExit("codex bounceiq must not set version")
            if plugin.get("category") != "Productivity":
                raise SystemExit(f"codex category is {plugin.get('category')!r}")
        else:
            if plugin.get("version") != "1.0.0":
                raise SystemExit(f"{key} version is {plugin.get('version')!r}")
            if plugin.get("category") != "productivity":
                raise SystemExit(f"{key} category is {plugin.get('category')!r}")
        blob = json.dumps(plugin)
        if re.search(r"biq_live_[A-Za-z0-9]", blob):
            raise SystemExit(f"{key} bounceiq catalog entry contains an API key")
    plugin_dir = ROOT / "plugins" / "bounceiq"
    manifest = json.loads((plugin_dir / ".claude-plugin" / "plugin.json").read_text())
    if manifest.get("name") != "bounceiq" or manifest.get("version") != "1.0.0":
        raise SystemExit("bounceiq Claude manifest name or version drifted")
    if manifest.get("author", {}).get("email") != "hello@wickedsick.com":
        raise SystemExit("bounceiq contact email must be hello@wickedsick.com")
    for rel in (
        ".cursor-plugin/plugin.json",
        ".codex-plugin/plugin.json",
        ".github/plugin/plugin.json",
        ".plugin/plugin.json",
        "plugin.json",
        "gemini-extension.json",
    ):
        body = json.loads((plugin_dir / rel).read_text())
        if body.get("name") != "bounceiq":
            raise SystemExit(f"{rel} name must be bounceiq")
    claude_mcp = (plugin_dir / ".mcp.json").read_text()
    if BOUNCEIQ_URL not in claude_mcp or "Bearer ${BOUNCEIQ_API_KEY}" not in claude_mcp:
        raise SystemExit(".mcp.json must keep the Claude ${BOUNCEIQ_API_KEY} header")
    cursor_manifest = json.loads((plugin_dir / ".cursor-plugin" / "plugin.json").read_text())
    variables = cursor_manifest.get("variables", {}).get("properties", {})
    if "BOUNCEIQ_API_KEY" not in variables:
        raise SystemExit("Cursor plugin must declare the BOUNCEIQ_API_KEY variable")
    if cursor_manifest.get("mcpServers") != "./.mcp.json":
        raise SystemExit("Cursor plugin must load .mcp.json so ${BOUNCEIQ_API_KEY} matches the declared variable")
    cursor_client = (plugin_dir / "clients" / "cursor.json").read_text()
    if "Bearer ${env:BOUNCEIQ_API_KEY}" not in cursor_client:
        raise SystemExit("standalone Cursor MCP config must use ${env:BOUNCEIQ_API_KEY}")
    if "Bearer ${BOUNCEIQ_API_KEY}" in cursor_client:
        raise SystemExit("standalone Cursor MCP config must not use the plugin-variable placeholder")
    vscode_client = (plugin_dir / "clients" / "vscode.json").read_text()
    if "Bearer ${env:BOUNCEIQ_API_KEY}" not in vscode_client:
        raise SystemExit("VS Code MCP config must use ${env:BOUNCEIQ_API_KEY}")
    portable_mcp = (plugin_dir / "mcp.json").read_text()
    if "bearer_token_env_var" in portable_mcp:
        raise SystemExit("portable mcp.json must stay on the Agent Plugins schema")
    if "Bearer ${BOUNCEIQ_API_KEY}" not in portable_mcp:
        raise SystemExit("portable mcp.json must keep the header placeholder")
    codex_mcp = (plugin_dir / ".mcp-codex.json").read_text()
    if '"bearer_token_env_var": "BOUNCEIQ_API_KEY"' not in codex_mcp:
        raise SystemExit("Codex .mcp-codex.json must set bearer_token_env_var")
    if "Authorization" in codex_mcp:
        raise SystemExit("Codex .mcp-codex.json must not send a static Authorization header")
    codex_manifest = json.loads((plugin_dir / ".codex-plugin" / "plugin.json").read_text())
    if codex_manifest.get("mcpServers") != "./.mcp-codex.json":
        raise SystemExit("Codex plugin must load .mcp-codex.json")
    codex_toml = (plugin_dir / "clients" / "codex.toml").read_text()
    if 'bearer_token_env_var = "BOUNCEIQ_API_KEY"' not in codex_toml:
        raise SystemExit("Codex tools-only config must set bearer_token_env_var")
    if "${BOUNCEIQ_API_KEY}" in codex_toml:
        raise SystemExit("Codex tools-only config must not use an unexpanded placeholder")
    if "Authorization" in codex_toml:
        raise SystemExit("Codex tools-only config must not set an Authorization header")
    catalogue = (ROOT / "docs" / "bounceiq.md").read_text()
    clients_doc = (plugin_dir / "docs" / "clients.md").read_text()
    key_docs = {
        "docs/bounceiq.md": catalogue,
        "plugins/bounceiq/docs/clients.md": clients_doc,
        "plugins/bounceiq/README.md": (plugin_dir / "README.md").read_text(),
        "plugins/bounceiq/.cursor-plugin/plugin.json": (
            plugin_dir / ".cursor-plugin" / "plugin.json"
        ).read_text(),
        "plugins/bounceiq/server.json": (plugin_dir / "server.json").read_text(),
        "plugins/bounceiq/plugin.json": (plugin_dir / "plugin.json").read_text(),
        "plugins/bounceiq/.codex-plugin/plugin.json": (
            plugin_dir / ".codex-plugin" / "plugin.json"
        ).read_text(),
        "gemini/README.md": (ROOT / "gemini" / "README.md").read_text(),
        "README.md": (ROOT / "README.md").read_text(),
    }
    tool_docs = {
        "docs/bounceiq.md": catalogue,
        "plugins/bounceiq/docs/clients.md": clients_doc,
        "plugins/bounceiq/README.md": key_docs["plugins/bounceiq/README.md"],
        "plugins/bounceiq/VENDORED.md": (plugin_dir / "VENDORED.md").read_text(),
        "plugins/bounceiq/server.json": key_docs["plugins/bounceiq/server.json"],
        "plugins/bounceiq/plugin.json": key_docs["plugins/bounceiq/plugin.json"],
        "plugins/bounceiq/.codex-plugin/plugin.json": key_docs[
            "plugins/bounceiq/.codex-plugin/plugin.json"
        ],
        "gemini/README.md": key_docs["gemini/README.md"],
        "docs/cursor-integration.md": (ROOT / "docs" / "cursor-integration.md").read_text(),
    }
    blanket_read_only = (
        "all four tools are read-only",
        "four read-only tools",
        "four tools are read-only",
        "every tool is read-only",
        "tools are read-only",
    )
    for label, text in key_docs.items():
        folded = text.lower()
        if "self-serve" in folded or _links_host(text, "app.bounceiq.com"):
            raise SystemExit(f"{label} must not claim self-serve dashboard API keys")
        if "php artisan bounceiq:api-key:create" not in text or "BounceIQ support" not in text:
            raise SystemExit(f"{label} must say BounceIQ support and the CLI issue keys")
        if "biq_live_" not in text:
            raise SystemExit(f"{label} must name the biq_live_ prefix")
    if not _links_host("see `https://app.bounceiq.com` now", "app.bounceiq.com"):
        raise SystemExit("dashboard host check must match an inline-code URL")
    if not _links_host("Visit https://app.bounceiq.com.", "app.bounceiq.com"):
        raise SystemExit("dashboard host check must match a URL before sentence punctuation")
    if not _links_host("See https://app.bounceiq.com!", "app.bounceiq.com"):
        raise SystemExit("dashboard host check must match a URL before an exclamation mark")
    if _links_host("https://app.bounceiq.com.evil.example/path", "app.bounceiq.com"):
        raise SystemExit("dashboard host check must ignore a lookalike hostname")
    registry_description = json.loads((plugin_dir / "server.json").read_text()).get("description", "")
    if len(registry_description) > 100:
        raise SystemExit(
            f"server.json description is {len(registry_description)} characters; the MCP registry allows 100"
        )
    for label, text in tool_docs.items():
        folded = text.lower()
        if any(phrase in folded for phrase in blanket_read_only):
            raise SystemExit(f"{label} must not claim every BounceIQ tool is read-only")
        if "check_domain_deliverability" not in text or "get_credits" not in text:
            raise SystemExit(f"{label} must name the read-only BounceIQ tools")
        if "read-only" not in folded:
            raise SystemExit(f"{label} must say which BounceIQ tools are read-only")
        if "verify_email" not in text or "verify_emails_batch" not in text:
            raise SystemExit(f"{label} must name both credit-consuming tools")
        if "consume credits" not in folded:
            raise SystemExit(f"{label} must say verify_email and verify_emails_batch consume credits")
    for label in (
        "docs/bounceiq.md",
        "plugins/bounceiq/docs/clients.md",
        "plugins/bounceiq/README.md",
        "gemini/README.md",
    ):
        if "readOnlyHint: false" not in tool_docs[label]:
            raise SystemExit(f"{label} must record readOnlyHint: false on credit-consuming tools")
    codex_section = clients_doc.split("## Codex and ChatGPT", 1)[-1].split("\n## ", 1)[0]
    if 'bearer_token_env_var = "BOUNCEIQ_API_KEY"' not in codex_section:
        raise SystemExit('clients.md Codex section must show bearer_token_env_var = "BOUNCEIQ_API_KEY"')
    if "Authorization:" in codex_section:
        raise SystemExit("clients.md Codex section must not show an Authorization header example")
    if clients_doc.count('bearer_token_env_var = "BOUNCEIQ_API_KEY"') < 3:
        raise SystemExit("clients.md must use the same Codex bearer_token_env_var assignment as the config files")
    registry = (plugin_dir / "server.json").read_text()
    if "Bearer {BOUNCEIQ_API_KEY}" not in registry or '"BOUNCEIQ_API_KEY"' not in registry:
        raise SystemExit("server.json must declare the registry {BOUNCEIQ_API_KEY} variable")
    if "${BOUNCEIQ_API_KEY}" in registry:
        raise SystemExit("server.json must not use client-style ${} substitution")
    for rel in (".mcp.json", "mcp.json", "mcp_config.json", "server.json", "gemini-extension.json"):
        text = (plugin_dir / rel).read_text()
        if BOUNCEIQ_URL not in text:
            raise SystemExit(f"{rel} is missing the BounceIQ MCP URL")
        if re.search(r"biq_live_[A-Za-z0-9]", text):
            raise SystemExit(f"{rel} contains an API key")
    for tool in BOUNCEIQ_TOOLS:
        if tool not in (plugin_dir / "README.md").read_text():
            raise SystemExit(f"package README is missing {tool}")
    skills = {
        "validate-email": "verify_email",
        "clean-contact-list": "verify_emails_batch",
        "check-domain": "check_domain_deliverability",
    }
    for skill, tool in skills.items():
        text = (plugin_dir / "skills" / skill / "SKILL.md").read_text()
        if tool not in text:
            raise SystemExit(f"{skill} does not name {tool}")
        if "get_credits" not in text and skill == "clean-contact-list":
            raise SystemExit("clean-contact-list must check credits first")
    vendored = (plugin_dir / "VENDORED.md").read_text()
    if "no separate upstream pin" not in vendored.lower():
        raise SystemExit("bounceiq VENDORED.md must state there is no separate upstream pin")
    if re.search(r"`[0-9a-f]{40}`", vendored):
        raise SystemExit("bounceiq VENDORED.md must not invent an upstream commit")
    readme = (ROOT / "README.md").read_text()
    if not any(line.startswith("| bounceiq |") for line in readme.splitlines()):
        raise SystemExit("README inventory is missing bounceiq")
    gemini = (ROOT / "gemini" / "README.md").read_text()
    if "plugins/bounceiq" not in gemini:
        raise SystemExit("gemini/README.md must document bounceiq")
    section = gemini.split("## BounceIQ", 1)[-1].split("\n## ", 1)[0]
    if "agy plugin install" not in section or "gemini extensions install" not in section:
        raise SystemExit("gemini/README.md must give Antigravity and Gemini CLI install steps")
    if "check_domain_deliverability" not in section:
        raise SystemExit("gemini/README.md must name the domain tool from the merged MCP contract")


def main() -> None:
    run_validate()
    relative_source_records_provenance()
    provenance_is_required_for_cursor_and_relative_sources()
    vendored_relative_source_is_allowed()
    amiga_decoding_is_public()
    red_team_review_is_public()
    asana_work_picker_is_public()
    bounceiq_is_registered()
    pr_flow_pins_dedicated_repo()
    cursor_accepts_pr_flow_github_pin()
    obsidian_pin_is_the_merge_commit()
    cursor_rejects_github_source()
    cursor_accepts_external_github_pin()
    codex_shape_validates()
    codex_native_sources()
    sha_pin_is_enforced()
    duplicate_names_fail_on_every_catalog()
    agent_workflows_points_at_source_repos()
    helio_plugins_are_pinned()
    public_setup_plugins_are_local()
    print("ok: validate tests passed")


if __name__ == "__main__":
    main()
