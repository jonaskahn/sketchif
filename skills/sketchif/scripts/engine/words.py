# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What people read in a drawing and on its page. It stands once, in `assets/words.js`."""

import re

from .rules import FILE, plain_json

WORDS = plain_json(FILE.with_name("words.js"))


def say(key, **values):
    """The words for a key, with the values in their places, as `say` does on the page."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m[1], "")), WORDS[key])
