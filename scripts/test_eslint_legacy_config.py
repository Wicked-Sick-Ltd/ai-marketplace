#!/usr/bin/env python3
"""Keep the demo app's ESLint pin on the legacy config that next lint loads.

ESLint 10 removed eslintrc. This app still lints with `next lint` and
`.eslintrc.json` (`extends: next/core-web-vitals`). eslint-config-next 15.5
peers ESLint 7, 8, or 9, so an ESLint 10 pin fails `npm ci` and never loads
that ruleset. The direct `glob` package must stay absent: that removal is
the dependency update this pin has to preserve.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _version_tuple(version: str) -> tuple[int, int, int]:
    major, minor, patch = version.split(".")
    return int(major), int(minor), int(patch)


def _satisfies_npm_range(version: str, expr: str) -> bool:
    """True when an exact x.y.z satisfies one alternative of a caret/exact range."""
    got = _version_tuple(version)
    for alternative in expr.split("||"):
        token = alternative.strip()
        if token.startswith("^"):
            base = _version_tuple(token[1:])
            if got[0] == base[0] and got >= base:
                return True
        elif token[:1].isdigit() and _version_tuple(token) == got:
            return True
    return False


class EslintLegacyConfigTests(unittest.TestCase):
    def test_eslint_pin_loads_eslintrc_inside_next_peer(self) -> None:
        package = json.loads((ROOT / "package.json").read_text())
        lock = json.loads((ROOT / "package-lock.json").read_text())
        pinned = package["devDependencies"]["eslint"]
        locked = lock["packages"]["node_modules/eslint"]["version"]
        peer = lock["packages"]["node_modules/eslint-config-next"]["peerDependencies"][
            "eslint"
        ]
        eslintrc = json.loads((ROOT / ".eslintrc.json").read_text())

        self.assertEqual(pinned, locked)
        self.assertEqual(_version_tuple(pinned)[0], 9)
        self.assertIn("^9.0.0", peer)
        self.assertNotIn("^10", peer)
        self.assertTrue(_satisfies_npm_range(pinned, peer))
        self.assertEqual(eslintrc.get("extends"), "next/core-web-vitals")
        self.assertIn("node_modules/@eslint/eslintrc", lock["packages"])

    def test_glob_package_stays_removed(self) -> None:
        lock = json.loads((ROOT / "package-lock.json").read_text())
        glob_paths = [
            path
            for path in lock["packages"]
            if path.split("node_modules/")[-1] == "glob"
        ]
        self.assertEqual(glob_paths, [])


if __name__ == "__main__":
    unittest.main()
