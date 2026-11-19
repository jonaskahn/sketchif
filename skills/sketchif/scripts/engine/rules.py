# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What the script and the page both have to know. It stands once, in `assets/rules.js`."""

import json
import re
from pathlib import Path

FILE = Path(__file__).parents[2] / "assets" / "rules.js"


def plain_json(path):
    """The one object of a file that the page reads as code, and the script as JSON."""
    text = path.read_text(encoding="utf-8")
    return json.loads(text[text.index("\n{") : text.index("\n};") + 2])


RULES = plain_json(FILE)


def says(key, **values):
    """The words for a key, with the values in their places, as `say` does on the page."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m[1], m[0])), RULES["says"][key])
