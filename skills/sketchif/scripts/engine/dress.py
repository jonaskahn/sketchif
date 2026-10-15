# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What a look adds to the plain shapes: its paper, its sign and its edges.

A page puts these on by itself, because people can change the look there.
"""

from html import escape

from .colour import mix

SIGN = 44
SIDE = 6  # how far the darker side of a box reaches below it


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
    side = f'<rect x="{box.x - 1}" y="{box.y + 5}" width="{box.w + 2}" height="{box.h + SIDE - 5}" rx="{round_:g}" '
    return f'{side}fill="{colour}"/>{side}fill="#000000" fill-opacity="0.28"/>'


def in_sight(drawing, sheet, look):
    """The arrows as people see them: {link key: points}. The darker side of a box hides what
    comes from below, so there an arrow ends under that side."""
    if look["edge"] != "block":
        return sheet.lines

    def end(id_, tip, before):
        low = tip[1] == sheet.boxes[id_].bottom and before[1] > tip[1]
        return (tip[0], tip[1] + SIDE) if low and not drawing.parts[id_].outside else tip

    return {
        key: [
            end(drawing.links[key].start, line[0], line[1]),
            *line[1:-1],
            end(drawing.links[key].end, line[-1], line[-2]),
        ]
        for key, line in sheet.lines.items()
    }


def second_line(box, round_, top, colour):
    """A thin line inside the edge. `top` is the room that a bar needs."""
    return (
        f'<rect x="{box.x + 4}" y="{box.y + 4 + top}" width="{box.w - 8}" height="{box.h - 8 - top}" '
        f'rx="{max(0, round_ - 4):g}" fill="none" stroke="{colour}" stroke-width="0.8"/>'
    )
