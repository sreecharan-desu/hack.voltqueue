"""ASGI entry for Vercel and other hosts that load a top-level `app`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

# Vercel Functions can write only under /tmp. Set this before matplotlib imports.
if os.environ.get("VERCEL"):
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
    os.environ.setdefault("BATTERY_ALLOCATION_OUTPUT_DIR", "/tmp/voltqueue-outputs")
    os.environ.setdefault("BATTERY_ALLOCATION_MPL_CONFIG_DIR", "/tmp/matplotlib")

from battery_allocation.api.app import create_app

app = create_app()
