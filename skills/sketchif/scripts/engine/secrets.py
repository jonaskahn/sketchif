# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Find secrets before they get into a drawing, because people send drawings around.

This is a net, not a promise: a short password in a sentence looks like any other word. The
answer says where a secret is and never repeats it.
"""

import math
import re
from collections import Counter

SHAPES = (
    ("a private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY")),
    ("a signed token", re.compile(r"\beyJ[\w-]{8,}\.[\w-]{8,}\.")),
    ("a password in an address", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/:@]*:[^\s/@]+@", re.I)),
)
NAME = re.compile(r"\b(pass(word|wd|phrase|code)?|secret|(api|access) ?key|token|pin)\b", re.I)
PIECE = re.compile(r"[A-Za-z0-9+=]{16,}")
SWITCH = re.compile(r"(?<=[A-Za-z])(?=\d)|(?<=\d)(?=[A-Za-z])")
MIXED = 3.4
SKIPPED = ("places", "sizes", "look", "looks", "checked")


def secrets(data):
    """One line for each text that looks like a secret. An icon's own data is never one."""
    found = []

    def walk(value, path):
        if isinstance(value, dict):
            for key, inner in value.items():
                walk(key, path)
                walk(inner, [*path, str(key)])
        elif isinstance(value, list):
            # In a fact the value comes first, and then its source, like "app.yml:12".
            for n, inner in enumerate(value):
                walk(inner, [] if n and path[-2:-1] == ["facts"] else path)
        elif isinstance(value, str) and (what := _kind(path, value)):
            found.append(
                f"{' > '.join(path) or 'A name'} looks like {what}. Take it out, and write only "
                'the kind in plain words, like "API key" or "OAuth2 token".'
            )

    walk({k: v for k, v in data.items() if k not in SKIPPED}, [])
    return list(dict.fromkeys(found))


def _kind(path, text):
    for what, shape in SHAPES:
        if shape.search(text):
            return what
    if any(map(_random, PIECE.findall(text))):
        return "a key or a token"
    named = path and "facts" in path[:-1] and NAME.search(re.sub(r"[_-]", " ", path[-1]))
    if named and re.fullmatch(r"(?=.*\d)(?=.*[A-Za-z])\S{8,}", text):
        return "a secret, because of its name"
    return ""


def _random(word):
    """True for a long word that nobody would write: letters and digits mixed without a plan. A
    commit and a checksum look the same in every tool, so plain hex words are fine."""
    if re.fullmatch(r"[0-9a-f]+|[0-9A-F]+|\d+|[A-Za-z+=]+", word):
        return False
    switches = len(SWITCH.findall(word))
    mixed = -sum(n / len(word) * math.log2(n / len(word)) for n in Counter(word).values())
    return mixed >= MIXED and (switches > 2 or word.isupper())
