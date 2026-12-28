"""Tests never touch the Jinn that is open on this computer: another port, another home, no camera, no notifications."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("JINN_PORT", "8799")
os.environ.setdefault("JINN_HANDS", "no")
os.environ.setdefault("JINN_NOTIFY", "no")
os.environ.setdefault("JINN_HOME_DATA", tempfile.mkdtemp(prefix="jinn-test-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
