#!/usr/bin/env python3
"""Fail when any marketplace host is missing a plugin from the union.

In-repo packages must also carry a plugin manifest for Claude, Cursor,
Codex and Copilot. A host that genuinely cannot run a plugin is listed in
scripts/catalog_allowlist.json with a reason that also appears in the README.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HOSTS = ("claude", "cursor", "codex", "copilot")
INDEXES = {
    "claude": ROOT / ".claude-plugin" / "marketplace.json",
    "cursor": ROOT / ".cursor-plugin" / "marketplace.json",
    "codex": ROOT / ".agents" / "plugins" / "marketplace.json",
    "copilot": ROOT / ".github" / "plugin" / "marketplace.json",
}
# Copilot packages in this tree publish both paths. amiga-decoding and
# red-team-review already do; token-usage upstream uses .plugin/plugin.json.
MANIFESTS_BY_HOST = {
    "claude": (".claude-plugin/plugin.json",),
    "cursor": (".cursor-plugin/plugin.json",),
    "codex": (".codex-plugin/plugin.json",),
    "copilot": (".github/plugin/plugin.json", ".plugin/plugin.json"),
}
ALLOWLIST_PATH = ROOT / "scripts" / "catalog_allowlist.json"


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def plugin_names(data: dict) -> list[str]:
    plugins = data.get("plugins")
    if not isinstance(plugins, list):
        fail("plugins must be an array")
    names = []
    for plugin in plugins:
        if not isinstance(plugin, dict) or not plugin.get("name"):
            fail("each plugin needs a name")
        names.append(plugin["name"])
    return names


def load_allowlist(path: Path) -> dict[str, dict[str, str]]:
    if not path.is_file():
        fail(f"missing {path}")
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        fail("catalog allowlist must be a JSON object")
    parsed: dict[str, dict[str, str]] = {host: {} for host in HOSTS}
    for host, entries in data.items():
        if host not in HOSTS:
            fail(f"allowlist host {host!r} must be one of {', '.join(HOSTS)}")
        if not isinstance(entries, dict):
            fail(f"allowlist[{host!r}] must map plugin names to reasons")
        for name, reason in entries.items():
            if not isinstance(name, str) or not name.strip():
                fail(f"allowlist[{host!r}] has an empty plugin name")
            if not isinstance(reason, str) or not reason.strip():
                fail(f"allowlist {host}/{name} needs a one-line reason")
            if "\n" in reason:
                fail(f"allowlist {host}/{name} reason must be one line")
            parsed[host][name] = reason.strip()
    return parsed


_EXTERNAL_SOURCES = {"github", "url", "git-subdir"}


def _in_repo_relative(source: object) -> str | None:
    """Return a relative path when this source is a directory in the catalog repo."""
    if isinstance(source, str):
        rel = source[2:] if source.startswith("./") else source
    elif isinstance(source, dict):
        if source.get("source") in _EXTERNAL_SOURCES:
            return None
        path = source.get("path")
        if not isinstance(path, str):
            return None
        rel = path[2:] if path.startswith("./") else path
    else:
        return None
    normalized = rel.replace("\\", "/")
    parts = [part for part in normalized.split("/") if part not in ("", ".")]
    if (
        not normalized.strip()
        or normalized.startswith(("/", "~"))
        or re.match(r"^[A-Za-z]:", normalized)
        or ".." in parts
    ):
        return None
    return normalized


def local_package_dirs(catalogs: dict[str, dict], root: Path) -> list[tuple[str, Path]]:
    """Directories this catalog actually installs, including Cursor pluginRoot."""
    found: list[tuple[str, Path]] = []
    seen: set[tuple[str, Path]] = set()
    root_resolved = root.resolve()
    for host, data in catalogs.items():
        plugin_root = ""
        if host == "cursor" and isinstance(data.get("metadata"), dict):
            plugin_root = str(data["metadata"].get("pluginRoot") or "")
        for plugin in data.get("plugins") or []:
            if not isinstance(plugin, dict):
                continue
            name = plugin.get("name")
            rel = _in_repo_relative(plugin.get("source"))
            if not isinstance(name, str) or rel is None:
                continue
            base = root / plugin_root if plugin_root else root
            path = (base / rel).resolve()
            try:
                path.relative_to(root_resolved)
            except ValueError:
                continue
            key = (name, path)
            if key in seen:
                continue
            seen.add(key)
            found.append(key)
    return found


def check_parity(
    catalogs: dict[str, dict],
    allowlist: dict[str, dict[str, str]],
    readme: str,
    root: Path,
) -> set[str]:
    """Return the union of plugin names. Exit on a gap."""
    by_host: dict[str, list[str]] = {}
    union: set[str] = set()
    for host in HOSTS:
        names = plugin_names(catalogs[host])
        dupes = sorted({name for name in names if names.count(name) > 1})
        if dupes:
            fail(f"duplicate plugin names in {host} catalog: {dupes}")
        by_host[host] = names
        union.update(names)
    for host in HOSTS:
        present = set(by_host[host])
        excused = set(allowlist.get(host, {}))
        missing = sorted(union - present - excused)
        if missing:
            fail(f"{host} catalog is missing plugins: {', '.join(missing)}")
        still_listed = sorted(excused & present)
        if still_listed:
            fail(
                f"{host} allowlist entries are still in the catalog: "
                + ", ".join(still_listed)
            )
        for name, reason in allowlist.get(host, {}).items():
            if not any(name in line and reason in line for line in readme.splitlines()):
                fail(
                    f"README must name {name!r} and its {host} allowlist reason "
                    "on the same line"
                )
    for name, plugin_dir in local_package_dirs(catalogs, root):
        if name not in union:
            continue
        if not plugin_dir.is_dir():
            fail(f"plugin {name!r} source is not a directory: {plugin_dir}")
        required = []
        for host, rels in MANIFESTS_BY_HOST.items():
            if name in allowlist.get(host, {}):
                continue
            required.extend(rels)
        for rel in required:
            path = plugin_dir / rel
            if not path.is_file():
                fail(f"plugin {name!r} is missing {rel}")
            try:
                manifest = json.loads(path.read_text())
            except json.JSONDecodeError as exc:
                fail(f"plugin {name!r} {rel}: {exc}")
            if not isinstance(manifest, dict) or manifest.get("name") != name:
                fail(f"plugin {name!r} {rel} name must be {name!r}")
    return union


def main() -> None:
    catalogs = {host: json.loads(path.read_text()) for host, path in INDEXES.items()}
    allowlist = load_allowlist(ALLOWLIST_PATH)
    readme = (ROOT / "README.md").read_text()
    union = check_parity(catalogs, allowlist, readme, ROOT)
    print(f"ok: {len(union)} plugins are listed on every host")


if __name__ == "__main__":
    main()
