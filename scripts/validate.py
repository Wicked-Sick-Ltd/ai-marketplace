#!/usr/bin/env python3
"""Validate Wicked Sick marketplace catalogs."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
NO_UPSTREAM_PIN = "no separate upstream pin"
# The pin is the sha on one of these lines. A hash elsewhere, including a
# skill-tree hash, is not an upstream commit.
UPSTREAM_COMMIT_LINE = re.compile(
    r"(?i)^[ \t]*[-*]?\s*(?:content source|source commit|pinned checkout)\b"
)
BACKTICK_SHA = re.compile(r"`[0-9a-f]{40}`")

INDEXES = {
    "claude": ROOT / ".claude-plugin" / "marketplace.json",
    "cursor": ROOT / ".cursor-plugin" / "marketplace.json",
    "codex": ROOT / ".agents" / "plugins" / "marketplace.json",
    "copilot": ROOT / ".github" / "plugin" / "marketplace.json",
}

TOKEN_USAGE_HOSTS = {"Claude", "Codex", "Cursor", "Copilot", "Gemini"}


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def load(path: Path) -> dict:
    if not path.is_file():
        fail(f"missing {path.relative_to(ROOT)}")
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        fail(f"{path.relative_to(ROOT)}: {exc}")
    if not isinstance(data, dict):
        fail(f"{path.relative_to(ROOT)} must be a JSON object")
    return data


def plugin_names(data: dict, *, require_sha: bool) -> list[str]:
    plugins = data.get("plugins")
    if not isinstance(plugins, list):
        fail("plugins must be an array")
    names = []
    for i, plugin in enumerate(plugins):
        if not isinstance(plugin, dict):
            fail(f"plugins[{i}] must be an object")
        name = plugin.get("name")
        if not name:
            fail(f"plugins[{i}] missing name")
        names.append(name)
        source = plugin.get("source")
        if require_sha and isinstance(source, str) and source.startswith("./"):
            _require_vendored_dir(name, source)
            continue
        if require_sha:
            if not isinstance(source, dict):
                fail(f"plugin {name!r} needs a source object pinned to a sha")
            sha = source.get("sha")
            if not isinstance(sha, str) or not SHA_RE.match(sha):
                fail(f"plugin {name!r} sha must be 40 lowercase hex chars")
            source_type = source.get("source")
            if source_type == "github" and not source.get("repo"):
                fail(f"plugin {name!r} github source missing repo")
            if source_type == "git-subdir" and not source.get("url"):
                fail(f"plugin {name!r} git-subdir source missing url")
    return names


CODEX_SOURCE_TYPES = {"url", "local", "git-subdir"}


def codex_plugin_names(data: dict) -> list[str]:
    """Validate native Codex sources, including revision pins and subdirectories."""
    plugins = data.get("plugins")
    if not isinstance(plugins, list):
        fail("plugins must be an array")
    names = []
    for i, plugin in enumerate(plugins):
        if not isinstance(plugin, dict):
            fail(f"plugins[{i}] must be an object")
        name = plugin.get("name")
        if not name:
            fail(f"plugins[{i}] missing name")
        names.append(name)
        source = plugin.get("source")
        if isinstance(source, str):
            _require_vendored_dir(name, source)
        elif not isinstance(source, dict):
            fail(f"Codex plugin {name!r} missing source")
        else:
            if "sha" in source and (not isinstance(source["sha"], str) or not SHA_RE.fullmatch(source["sha"])):
                fail(f"Codex plugin {name!r} sha must be 40 lowercase hex chars")
            if "ref" in source and (not isinstance(source["ref"], str) or not source["ref"].strip()):
                fail(f"Codex plugin {name!r} ref must be a non-empty string")
            source_type = source.get("source")
            if source_type not in CODEX_SOURCE_TYPES:
                fail(f"Codex plugin {name!r} source.source must be one of {sorted(CODEX_SOURCE_TYPES)}")
            if source_type in ("url", "git-subdir") and "sha" not in source:
                fail(f"Codex plugin {name!r} needs a source pinned to a sha (40 lowercase hex chars)")
            if source_type in ("url", "git-subdir") and not source.get("url"):
                fail(f"Codex plugin {name!r} source is missing url")
            if source_type == "local":
                path = source.get("path")
                if not isinstance(path, str) or not path.strip():
                    fail(f"Codex plugin {name!r} local source is missing path")
                _require_vendored_dir(name, path)
            if source_type == "git-subdir":
                path = source.get("path")
                if not isinstance(path, str) or not path.strip():
                    fail(f"Codex plugin {name!r} git-subdir source is missing path")
                if path.startswith(("/", "\\", "~")) or ":" in path or ".." in path.replace("\\", "/").split("/"):
                    fail(f"Codex plugin {name!r} path must stay inside the source repository")
        policy = plugin.get("policy")
        if (
            not isinstance(policy, dict)
            or not policy.get("installation")
            or not policy.get("authentication")
        ):
            fail(f"Codex plugin {name!r} missing policy.installation/policy.authentication")
        if not plugin.get("category"):
            fail(f"Codex plugin {name!r} missing category")
    return names


def upstream_commit_recorded(text: str) -> bool:
    """True when a labeled line names the upstream commit in backticks.

    Accepted labels are Content source, Source commit, and Pinned checkout.
    The first backtick sha on that line is the pin. A sha on any other line
    does not count.
    """
    return any(
        UPSTREAM_COMMIT_LINE.match(line) and BACKTICK_SHA.search(line)
        for line in text.splitlines()
    )


def provenance_recorded(text: str) -> bool:
    """A package names an upstream commit, or states there is none.

    Vendored copies identify the commit on a Content source, Source commit,
    or Pinned checkout line. A first-party package published in this
    repository states that there is no separate upstream pin.
    """
    return upstream_commit_recorded(text) or NO_UPSTREAM_PIN in text.lower()


def _require_provenance(name: str, plugin_dir: Path) -> None:
    """The resolved plugin directory must record provenance in VENDORED.md."""
    vendored = plugin_dir / "VENDORED.md"
    try:
        display = vendored.relative_to(ROOT)
    except ValueError:
        display = vendored
    if not vendored.is_file():
        fail(
            f"plugin {name!r} needs {display} with an upstream commit "
            "(Content source, Source commit, or Pinned checkout) "
            "or a statement that there is no separate upstream pin"
        )
    if not provenance_recorded(vendored.read_text()):
        fail(
            f"plugin {name!r} {display} must identify an upstream commit "
            "on a Content source, Source commit, or Pinned checkout line, "
            "or state that there is no separate upstream pin"
        )


def _require_vendored_dir(name: str, source: str) -> None:
    """A public plugin in this repo is a directory under ./plugins/<name>."""
    prefix = "./plugins/"
    if not source.startswith(prefix):
        fail(f"plugin {name!r} vendored source must be a directory under ./plugins/")
    rel = source[2:]
    parts = Path(rel).parts
    if (
        len(parts) < 2
        or parts[0] != "plugins"
        or any(part in ("", ".", "..") for part in parts)
        or not (ROOT / rel).is_dir()
    ):
        fail(f"plugin {name!r} vendored source is not a directory under ./plugins/: {source}")
    _require_provenance(name, ROOT / rel)


def check_claude_vendored_versions(data: dict) -> None:
    """claude plugin validate --strict warns when the catalog version differs."""
    for plugin in data["plugins"]:
        source = plugin.get("source")
        if not isinstance(source, str) or not source.startswith("./"):
            continue
        manifest_path = ROOT / source[2:] / ".claude-plugin" / "plugin.json"
        if not manifest_path.is_file():
            fail(
                f"Claude plugin {plugin['name']!r} relative source has no "
                f"{manifest_path.relative_to(ROOT)}"
            )
        manifest = json.loads(manifest_path.read_text())
        if plugin.get("version") != manifest.get("version"):
            fail(
                f"Claude plugin {plugin['name']!r} marketplace version "
                f"{plugin.get('version')!r} must match plugin.json version "
                f"{manifest.get('version')!r}"
            )


def _cursor_pr_flow_pin(source: dict) -> bool:
    """pr-flow is the whole Wicked-Sick-Ltd/pr-flow repo, not a directory here."""
    if source.get("source") != "github" or "path" in source:
        return False
    if source.get("repo") != "Wicked-Sick-Ltd/pr-flow":
        fail("Cursor plugin 'pr-flow' github source repo must be Wicked-Sick-Ltd/pr-flow")
    sha = source.get("sha")
    if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
        fail("Cursor plugin 'pr-flow' sha must be 40 lowercase hex chars")
    return True


def _cursor_external_github_pin(name: str, source: dict) -> None:
    """A plugin that is not vendored here may use a github repo pin.

    Optional path selects a subdirectory. pr-flow keeps its own checker.
    """
    if (ROOT / "plugins" / name).is_dir():
        fail(
            f"Cursor plugin {name!r} must use an in-repo path, not a GitHub SHA pin "
            "(see docs/cursor-integration.md)"
        )
    repo = source.get("repo")
    if (
        not isinstance(repo, str)
        or repo.count("/") != 1
        or not all(part.strip() for part in repo.split("/"))
    ):
        fail(f"Cursor plugin {name!r} github source repo must be owner/name")
    sha = source.get("sha")
    if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
        fail(f"Cursor plugin {name!r} sha must be 40 lowercase hex chars")
    path = source.get("path")
    if path is None:
        return
    if not isinstance(path, str) or not path.strip():
        fail(f"Cursor plugin {name!r} path must be a non-empty string")
    normalized = path.replace("\\", "/")
    parts = [part for part in normalized.split("/") if part not in ("", ".")]
    if (
        path.startswith("~")
        or normalized.startswith("/")
        or re.match(r"^[A-Za-z]:", normalized)
        or ".." in parts
    ):
        fail(f"Cursor plugin {name!r} path must stay inside the source repository")


def _cursor_source_path(name: str, source: object) -> Path | None:
    """Cursor catalogs resolve source as a directory inside this git repo.

    pr-flow, and any other plugin that is not a directory under plugins/,
    may use a github pin. None means that pin.
    """
    if isinstance(source, dict) and source.get("source") == "github":
        if name == "pr-flow":
            if not _cursor_pr_flow_pin(source):
                fail(
                    "Cursor plugin 'pr-flow' github source must be "
                    "Wicked-Sick-Ltd/pr-flow with a sha and no path"
                )
        else:
            _cursor_external_github_pin(name, source)
        return None
    if isinstance(source, str):
        rel = source
    elif isinstance(source, dict):
        if source.get("source") == "github" or "sha" in source or "repo" in source:
            fail(
                f"Cursor plugin {name!r} must use an in-repo path, not a GitHub SHA pin "
                "(see docs/cursor-integration.md)"
            )
        rel = source.get("path")
        if not rel:
            fail(f"Cursor plugin {name!r} source object is missing path")
    else:
        fail(f"Cursor plugin {name!r} source must be a relative path string or {{path}} object")
    if not isinstance(rel, str) or not rel.strip():
        fail(f"Cursor plugin {name!r} source path must be a non-empty string")
    if rel.startswith("/") or rel.startswith("~") or ".." in Path(rel).parts:
        fail(f"Cursor plugin {name!r} source path must be relative and stay in-repo")
    return ROOT / rel


def cursor_plugin_names(data: dict) -> list[str]:
    names = plugin_names(data, require_sha=False)
    plugin_root = ""
    metadata = data.get("metadata")
    if isinstance(metadata, dict):
        plugin_root = metadata.get("pluginRoot") or ""
        if plugin_root and (
            str(plugin_root).startswith("/") or ".." in Path(str(plugin_root)).parts
        ):
            fail("Cursor metadata.pluginRoot must be a relative in-repo path")
    for plugin in data["plugins"]:
        name = plugin["name"]
        source = plugin.get("source")
        if source is None:
            fail(f"Cursor plugin {name!r} missing source")
        plugin_dir = _cursor_source_path(name, source)
        if plugin_dir is None:
            continue
        if plugin_root:
            plugin_dir = ROOT / plugin_root / plugin_dir.relative_to(ROOT)
        if not plugin_dir.is_dir():
            fail(f"Cursor plugin {name!r} source is not a directory: {plugin_dir.relative_to(ROOT)}")
        cursor_manifest = plugin_dir / ".cursor-plugin" / "plugin.json"
        agent_manifest = plugin_dir / "plugin.json"
        if not cursor_manifest.is_file() and not agent_manifest.is_file():
            fail(
                f"Cursor plugin {name!r} needs {cursor_manifest.relative_to(ROOT)} "
                f"or {agent_manifest.relative_to(ROOT)}"
            )
        _require_provenance(name, plugin_dir)
    return names


def check_names(label: str, names: list[str], *, allow_claude_only: bool = False) -> None:
    dupes = sorted({name for name in names if names.count(name) > 1})
    if dupes:
        fail(f"duplicate plugin names in {label} catalog: {dupes}")
    if allow_claude_only:
        return
    leaked = ["token-usage"] if "token-usage" in names and label not in TOKEN_USAGE_HOSTS else []
    if leaked:
        fail(f"{label} catalog must not list plugins without a supported runtime: {leaked}")


def check_gemini_readme() -> None:
    path = ROOT / "gemini" / "README.md"
    if not path.is_file():
        fail("missing gemini/README.md")
    text = path.read_text()
    for name in ("token-usage", "obsidian"):
        if name not in text:
            fail(f"gemini/README.md must document the {name!r} extension")


def main() -> None:
    catalogs = {key: load(path) for key, path in INDEXES.items()}

    claude = catalogs["claude"]
    if claude.get("name") != "wickedsick":
        fail("Claude marketplace name must be wickedsick")
    claude_names = plugin_names(claude, require_sha=True)
    check_claude_vendored_versions(claude)
    if "token-usage" not in claude_names:
        fail("Claude catalog must list token-usage")
    check_names("Claude", claude_names, allow_claude_only=True)

    cursor = catalogs["cursor"]
    if cursor.get("name") != "wickedsick":
        fail("Cursor marketplace name must be wickedsick")
    check_names("Cursor", cursor_plugin_names(cursor))
    check_names("Codex", codex_plugin_names(catalogs["codex"]))
    check_names("Copilot", plugin_names(catalogs["copilot"], require_sha=True))

    check_gemini_readme()

    import catalog_parity

    catalog_parity.main()

    print("ok: marketplace catalogs are valid")


if __name__ == "__main__":
    main()
