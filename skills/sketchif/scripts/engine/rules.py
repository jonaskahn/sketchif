# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What the script and the page both have to know. It stands once, in `assets/rules.js`."""

import json
import re
from pathlib import Path

FILE = Path(__file__).parents[2] / "assets" / "rules.js"
_text = FILE.read_text(encoding="utf-8")
RULES = json.loads(_text[_text.index("\n{") : _text.index("\n};") + 2])


def says(key, **values):
    """The words for a key, with the values in their places, as `say` does on the page."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m[1], m[0])), RULES["says"][key])
