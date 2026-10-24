# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Words that stay in their place in every font.

The places come from one plain measure, so a look never moves a box. A wide font needs more room
than that. So every text that has neighbours says how much room it has, and all texts of one kind
get a little smaller together until the widest one fits. The page does the same with the real
widths of the reader's fonts."""

import re
from html import unescape

from .text import width

# How much wider than the plain measure the widest common words are: (regular, bold).
WIDER = {
    "verdana": (1.02, 1.17),
    "dejavu sans": (1.02, 1.17),
    "bitstream vera sans": (1.02, 1.17),
    "dejavu serif": (1.04, 1.18),
    "arial black": (1.2, 1.2),
    "archivo black": (1.13, 1.13),
    "bowlby one": (1.3, 1.3),
    "chivo": (1.01, 1.05),
    "climate crisis": (1.56, 1.56),
    "dela gothic one": (1.29, 1.29),
    "epilogue": (1.05, 1.1),
    "libre caslon text": (1.01, 1.09),
    "rubik": (1, 1.06),
    "unbounded": (1.28, 1.36),
    "young serif": (1.07, 1.07),
}
FIXED = re.compile(r"\bmono(space)?\b|\bcode\b|courier|consolas|menlo|monaco")
CELL = 0.618  # one letter of a typewriter font
ROOM = re.compile(r'<text ([^>]*) data-fit="(\w+) ([\d.]+)"([^>]*)>([^<]*)</text>')


def measure(text, size, weight, font):
    """The width in this list of fonts. Any of them can be the one, so the widest counts."""
    plain, bold, wide = width(text, size), weight >= 600, [1]
    for name in font.lower().split(","):
        name = name.strip(" '\"")
        if FIXED.search(name):
            wide.append(CELL * size * len(text) / plain if plain else 1)
        else:
            wide.append(WIDER.get(name, (1, 1))[bold])
    return plain * max(wide)


def fitted(svg, font):
    """The same picture with sizes that fit. `font` is the one of all texts without their own."""
    small = {}
    for one in ROOM.finditer(svg):
        kind, room, said = one[2], float(one[3]), unescape(one[5])
        own = _of("font-family", one[1] + one[4], font)
        size, weight = float(_of("font-size", one[1])), int(_of("font-weight", one[1]))
        now = room / max(measure(said, size, weight, own), 1)
        small[kind] = min(small.get(kind, 1), now)

    def fit(one):
        size = float(_of("font-size", one[1]))
        start = one[1]
        if small[one[2]] < 1:
            now = f'font-size="{size * small[one[2]]:.2f}"'
            start = re.sub(r'font-size="[^"]*"', now, start)
        return f"<text {start}{one[4]}>{one[5]}</text>"

    return ROOM.sub(fit, svg)


def _of(name, attributes, other=""):
    found = re.search(rf'\b{name}="([^"]*)"', attributes)
    return unescape(found[1]) if found else other
