# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Lets every test import the skill's modules and the workshop tools by name."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ROOT / "skills" / "sketchif" / "scripts"), str(_ROOT / "workshop" / "tools")]
