#!/usr/bin/env python3
"""Keep Linux optional-binary selectors in package-lock.json.

npm can drop `libc` while rewriting the lockfile. Those selectors are what
stop `npm ci` from installing the wrong Sharp or SWC binary.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "package-lock.json"

LINUX_PREFIXES = (
    "node_modules/@img/sharp-libvips-linux",
    "node_modules/@img/sharp-linux",
    "node_modules/@next/swc-linux",
)


def libc_for(name: str) -> str:
    package = name.rsplit("/", 1)[-1]
    if "musl" in package:
        return "musl"
    return "glibc"


class NpmLockfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.packages = json.loads(LOCK.read_text())["packages"]

    def test_linux_optional_binaries_keep_libc(self) -> None:
        matched = [
            name
            for name in self.packages
            if name.startswith(LINUX_PREFIXES)
        ]
        self.assertGreaterEqual(len(matched), 20)
        for name in matched:
            entry = self.packages[name]
            self.assertEqual(
                entry.get("libc"),
                [libc_for(name)],
                name,
            )

    def test_detect_libc_is_dev_optional(self) -> None:
        # lightningcss (dev, via @tailwindcss/postcss) requires detect-libc,
        # and optional sharp does too. npm records that pair as devOptional.
        entry = self.packages["node_modules/detect-libc"]
        self.assertTrue(entry.get("devOptional"))
        self.assertNotIn("optional", entry)

    def test_tailwind_postcss_replaces_autoprefixer(self) -> None:
        package = json.loads((ROOT / "package.json").read_text())
        dev = package["devDependencies"]
        self.assertEqual(dev.get("@tailwindcss/postcss"), "4.3.3")
        self.assertNotIn("autoprefixer", dev)
        self.assertIn("node_modules/@tailwindcss/postcss", self.packages)
        self.assertNotIn("node_modules/autoprefixer", self.packages)
        postcss = (ROOT / "postcss.config.mjs").read_text()
        self.assertIn('"@tailwindcss/postcss"', postcss)
        self.assertNotIn("autoprefixer", postcss)
        css = (ROOT / "src/app/globals.css").read_text()
        self.assertIn('@import "tailwindcss"', css)
        self.assertFalse((ROOT / "tailwind.config.ts").exists())


if __name__ == "__main__":
    unittest.main()
