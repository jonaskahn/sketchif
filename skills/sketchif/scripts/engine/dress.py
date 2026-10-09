# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What a look adds to the plain shapes: its paper, its sign and its edges.

A page puts these on by itself, because people can change the look there.
"""

from html import escape

from .colour import mix

SIGN = 44


def paper(look, box, id_, ink):
    """A pattern on the page. It stays pale, so that words are clear on it."""
    one = look["paper"]
    if not one:
        return ""
    size, colour = one["size"], mix(ink["page"], ink["ink"], one["strong"])
    return (
        f'<defs><pattern id="{id_}-paper" width="{size}" height="{size}" patternUnits="userSpaceOnUse">'
        f'<path d="{escape(one["path"])}" fill="none" stroke="{colour}" stroke-width="{one["wide"]}" '
        f'stroke-linecap="round"/></pattern></defs><rect class="paper" x="{box.x}" y="{box.y}" '
        f'width="{box.w}" height="{box.h}" fill="url(#{id_}-paper)"/>'
    )


def sign(look, x, y, ink):
    """The sign of the look, in front of the title."""
    shapes = "".join(
        f'<path d="{escape(path)}" fill="{ink.get(colour, ink["ink"])}"/>'
        for colour, path in look["sign"]
    )
    return f'<g class="sign" transform="translate({x} {y}) scale({SIGN / 48:.4f})">{shapes}</g>'


def block(box, round_, colour):
    """A box on a darker side, so it looks like something that people can press."""
    side = f'<rect x="{box.x - 1}" y="{box.y + 5}" width="{box.w + 2}" height="{box.h + 1}" rx="{round_:g}" '
    return f'{side}fill="{colour}"/>{side}fill="#000000" fill-opacity="0.28"/>'


def second_line(box, round_, top, colour):
    """A thin line inside the edge. `top` is the room that a bar needs."""
    return (
        f'<rect x="{box.x + 4}" y="{box.y + 4 + top}" width="{box.w - 8}" height="{box.h - 8 - top}" '
        f'rx="{max(0, round_ - 4):g}" fill="none" stroke="{colour}" stroke-width="0.8"/>'
    )
