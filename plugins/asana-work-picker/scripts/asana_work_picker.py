#!/usr/bin/env python3
"""Run the Asana work-picker helper.

The access token is read from ASANA_ACCESS_TOKEN. Do not pass it as an argument.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from asana_work_picker.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
