#!/usr/bin/env python3
"""Regression tests for marketplace parity and the Cursor token-usage package."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import catalog_parity  # noqa: E402


def expect_fail(what: str, expected: str, call) -> None:
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        try:
            call()
        except SystemExit:
            if expected not in buf.getvalue():
                raise SystemExit(f"wrong error for {what}: {buf.getvalue()}")
            return
    raise SystemExit(f"parity check accepted {what}")


def live_catalogs_match() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "catalog_parity.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(proc.stderr or proc.stdout)
    if "plugins are listed on every host" not in proc.stdout:
        raise SystemExit(proc.stdout)


def gap_is_rejected() -> None:
    catalogs = {
        host: {"plugins": [{"name": "alpha"}, {"name": "beta"}]}
        for host in catalog_parity.HOSTS
    }
    catalogs["cursor"] = {"plugins": [{"name": "alpha"}]}
    expect_fail(
        "a cursor gap",
        "cursor catalog is missing",
        lambda: catalog_parity.check_parity(
            catalogs, {host: {} for host in catalog_parity.HOSTS}, "", ROOT
        ),
    )


def allowlist_requires_readme_reason() -> None:
    catalogs = {
        host: {"plugins": [{"name": "alpha"}, {"name": "beta"}]}
        for host in catalog_parity.HOSTS
    }
    catalogs["cursor"] = {"plugins": [{"name": "alpha"}]}
    allow = {host: {} for host in catalog_parity.HOSTS}
    allow["cursor"] = {"beta": "beta has no Cursor runtime"}
    expect_fail(
        "an allowlist reason missing from the README",
        "README must name",
        lambda: catalog_parity.check_parity(catalogs, allow, "nothing about beta", ROOT),
    )
    catalog_parity.check_parity(
        catalogs,
        allow,
        "beta has no Cursor runtime\n",
        ROOT,
    )
    split = {host: {} for host in catalog_parity.HOSTS}
    split["cursor"] = {"beta": "has no Cursor runtime"}
    expect_fail(
        "a plugin name and allowlist reason on different lines",
        "same line",
        lambda: catalog_parity.check_parity(
            catalogs,
            split,
            "beta is mentioned\nhas no Cursor runtime\n",
            ROOT,
        ),
    )
    catalog_parity.check_parity(
        catalogs,
        split,
        "beta has no Cursor runtime\n",
        ROOT,
    )


def allowlist_skips_the_excluded_host_manifest() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        plugin = root / "plugins" / "beta"
        for rel in (
            ".claude-plugin/plugin.json",
            ".cursor-plugin/plugin.json",
            ".github/plugin/plugin.json",
            ".plugin/plugin.json",
        ):
            path = plugin / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"name": "beta"}))
        catalogs = {
            host: {"plugins": [{"name": "beta", "source": "plugins/beta"}]}
            for host in catalog_parity.HOSTS
        }
        catalogs["codex"] = {"plugins": []}
        allow = {host: {} for host in catalog_parity.HOSTS}
        allow["codex"] = {"beta": "beta has no Codex runtime"}
        catalog_parity.check_parity(catalogs, allow, "beta has no Codex runtime\n", root)
        for rel in (".github/plugin/plugin.json", ".plugin/plugin.json"):
            (plugin / rel).unlink()
        catalogs["copilot"] = {"plugins": []}
        allow["copilot"] = {"beta": "beta has no Copilot runtime"}
        catalog_parity.check_parity(
            catalogs,
            allow,
            "beta has no Codex runtime\nbeta has no Copilot runtime\n",
            root,
        )


def plugin_root_and_nested_sources_are_enforced() -> None:
    """Manifests are required on the directory the catalog source names."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        nested = root / "vendor" / "plugins" / "beta"
        for rel in (
            ".claude-plugin/plugin.json",
            ".cursor-plugin/plugin.json",
            ".codex-plugin/plugin.json",
            ".github/plugin/plugin.json",
            ".plugin/plugin.json",
        ):
            path = nested / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"name": "beta"}))
        decoy = root / "plugins" / "beta" / ".cursor-plugin"
        decoy.mkdir(parents=True)
        (decoy / "plugin.json").write_text(json.dumps({"name": "beta"}))
        catalogs = {
            host: {"plugins": [{"name": "beta", "source": {"source": "github", "repo": "a/b", "sha": "a" * 40}}]}
            for host in catalog_parity.HOSTS
        }
        catalogs["cursor"] = {
            "metadata": {"pluginRoot": "vendor"},
            "plugins": [{"name": "beta", "source": "plugins/beta"}],
        }
        allow = {host: {} for host in catalog_parity.HOSTS}
        catalog_parity.check_parity(catalogs, allow, "", root)
        (nested / ".cursor-plugin" / "plugin.json").unlink()
        expect_fail(
            "a pluginRoot package missing its Cursor manifest",
            "missing .cursor-plugin/plugin.json",
            lambda: catalog_parity.check_parity(catalogs, allow, "", root),
        )


def token_usage_cursor_package_is_loadable() -> None:
    """The vendored Cursor package contains every file the manifest and MCP server read."""
    plugin = ROOT / "plugins" / "token-usage"
    manifest = json.loads((plugin / ".cursor-plugin" / "plugin.json").read_text())
    for key in ("skills", "hooks", "logo"):
        rel = manifest[key]
        if not (plugin / rel).exists():
            raise SystemExit(f"token-usage cursor manifest {key} is missing: {rel}")
    script = manifest["mcpServers"]["token-usage"]["args"][0]
    if script != "${CURSOR_PLUGIN_ROOT}/scripts/mcp_server.py":
        raise SystemExit(f"unexpected mcp args: {script}")
    for rel in (
        "scripts/mcp_server.py",
        "scripts/token_usage.py",
        "data/pricing.json",
        ".claude-plugin/plugin.json",
    ):
        if not (plugin / rel).is_file():
            raise SystemExit(f"token-usage is missing {rel}")
    ignored = (ROOT / ".gitignore").read_text()
    for rel in ("scripts/mcp_server.py", "scripts/token_usage.py", "data/pricing.json"):
        name = Path(rel).name
        if name in ignored.split():
            raise SystemExit(f"{rel} is gitignored")
    env = os.environ.copy()
    env["TOKEN_USAGE_RUNTIME"] = "cursor"
    proc = subprocess.run(
        [sys.executable, str(plugin / "scripts" / "mcp_server.py")],
        input=json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "parity-test", "version": "0"},
                },
            }
        )
        + "\n",
        capture_output=True,
        text=True,
        cwd=plugin,
        env=env,
        timeout=30,
    )
    if proc.returncode != 0:
        raise SystemExit(f"mcp server exited {proc.returncode}: {proc.stderr}")
    reply = json.loads(proc.stdout.splitlines()[0])
    version = reply["result"]["serverInfo"]["version"]
    if version != "0.9.0":
        raise SystemExit(f"token-usage MCP reported version {version!r}")


def main() -> None:
    live_catalogs_match()
    gap_is_rejected()
    allowlist_requires_readme_reason()
    allowlist_skips_the_excluded_host_manifest()
    plugin_root_and_nested_sources_are_enforced()
    token_usage_cursor_package_is_loadable()
    print("ok: catalog parity tests passed")


if __name__ == "__main__":
    main()
