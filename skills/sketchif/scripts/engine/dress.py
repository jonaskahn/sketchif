# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What a look adds to the plain shapes: its paper, its sign and its edges.

A page puts these on by itself, because people can change the look there.
"""

import re
from dataclasses import replace
from html import escape

from .colour import mix
from .pack import pack_of

SIGN = 44
SHIFT = 5  # how far the colour is beside its line, in a look with "offset"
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


def sign(look, x, y, ink, size=SIGN):
    """The sign of the look, in front of the title. It can be the logo of a product, unchanged."""
    if isinstance(look["sign"], dict):
        copy, wide = look["icons"][look["sign"]["icon"]]["copy"], sign_width(look, size)
        high = min(size, size * 0.55 if wide > size else size)
        return (
            f'<image class="sign" x="{x:g}" y="{y + (size - high) / 2:g}" width="{wide:g}" '
            f'height="{high:g}" href="{escape(copy)}"/>'
        )
    shapes = "".join(
        f'<path d="{escape(path)}" {_pen(ink.get(colour, ink["ink"]), *wide)}/>'
        for colour, path, *wide in look["sign"]
    )
    return f'<g class="sign" transform="translate({x} {y}) scale({size / 48:.4f})">{shapes}</g>'


def _pen(colour, wide=0):
    """A shape of the sign is filled. With a width it's a drawn line."""
    if not wide:
        return f'fill="{colour}"'
    return (
        f'fill="none" stroke="{colour}" stroke-width="{wide:g}" '
        'stroke-linecap="round" stroke-linejoin="round"'
    )


def sign_width(look, size):
    """A wide logo is less high than a square one, and takes more room before the title."""
    if not isinstance(look["sign"], dict):
        return size if look["sign"] else 0
    ratio = look["icons"][look["sign"]["icon"]].get("wide", 1)
    return round(size * 0.55 * min(6, ratio)) if ratio > 1.5 else size


def credits(look, icons):
    """The words that the owners of the logos in this picture ask for."""
    sign = look["sign"].get("icon") if isinstance(look["sign"], dict) else None
    shown = {sign, *(icons if look["logos"] == "real" else ())}
    used = [look["icons"][name] for name in look["icons"] if name in shown]
    said = [icon["credit"] for icon in used if isinstance(icon, dict) and icon.get("credit")]
    packs = {pack_of(name) for name in icons if name in look["icons"]}
    said += [p["credit"] for id_, p in look["packs"].items() if id_ in packs and p.get("credit")]
    return re.sub(r"\.? \| ", ". ", " | ".join(dict.fromkeys(said)))


def outline(box, round_, shape="round"):
    """The way around a box. Every shape stays inside the same box, so a look moves nothing."""
    x, y, right, low = box.x, box.y, box.x + box.w, box.y + box.h
    c = min(round_, box.w / 2, box.h / 2)
    if shape == "pill":
        c = box.h / 2 if box.h < 90 else 36
    if not c:
        return f"M{x:g} {y:g}H{right:g}V{low:g}H{x:g}Z"
    ends = ((x, y, 1, 1), (right, y, -1, 1), (right, low, -1, -1), (x, low, 1, -1))
    out = []
    for n, (a, b, across, down) in enumerate(ends):
        one, two = (a, b + c * down), (a + c * across, b)
        if n % 2:
            one, two = two, one
        out.append(f"{'L' if out else 'M'}{one[0]:g} {one[1]:g}")
        if shape == "cut":
            out.append(f"L{two[0]:g} {two[1]:g}")
        elif shape == "leaf" and n % 2:
            out.append(f"L{a:g} {b:g}L{two[0]:g} {two[1]:g}")
        else:
            out.append(f"A{c:g} {c:g} 0 0 {0 if shape == 'scoop' else 1} {two[0]:g} {two[1]:g}")
    return "".join(out) + "Z"


def block(box, round_, colour, shape="round"):
    """A box on a darker side, so it looks like something that people can press."""
    low = replace(box, x=box.x - 1, y=box.y + 5, w=box.w + 2, h=box.h + SIDE - 5)
    side = f'<path class="lip" d="{outline(low, round_, shape)}" '
    return f'{side}fill="{colour}"/>{side}fill="#000000" fill-opacity="0.28"/>'


def edge(way, colour, wide, ink, dash=""):
    """A thin dark edge on both sides of a line that is too bright for the page."""
    if colour != ink["signal"] or not ink["case"]:
        return ""
    return f'<path class="case" d="{way}" fill="none" stroke="{ink["case"]}" stroke-width="{wide + 3:g}"{dash}/>'


def shadow(box, round_):
    """A soft shadow from flat shapes, because not every tool can draw a blur."""
    return "".join(
        f'<rect x="{box.x - far:g}" y="{box.y - far + 4:g}" width="{box.w + 2 * far:g}" '
        f'height="{box.h + 2 * far:g}" rx="{round_ + far:g}" fill="#000000" fill-opacity="0.035"/>'
        for far in (6, 4, 2, 0.5)
    )


def corners(box, round_, colour, wide):
    """Only the four corners, as on a technical drawing, with a hair line between them."""
    long, x, y, right, low = 13, box.x, box.y, box.x + box.w, box.y + box.h
    ends = ((x, y, 1, 1), (right, y, -1, 1), (right, low, -1, -1), (x, low, 1, -1))
    way = "".join(
        f"M{a:g} {b + long * down:g}V{b:g}H{a + long * side:g}" for a, b, side, down in ends
    )
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{box.w:g}" height="{box.h:g}" fill="none" '
        f'stroke="{colour}" stroke-width="0.6" stroke-opacity="0.55"/>'
        f'<path d="{way}" fill="none" stroke="{colour}" stroke-width="{max(1.5, wide * 1.25):g}"/>'
    )


def hand(box, round_, colour, wide):
    """Two loose lines around the box, like a pencil. The same box always gets the same lines."""
    out = []
    for turn in (0, 1):
        a = [
            ((int(box.x) * 7 + int(box.y) * 13 + turn * 31 + n * 17) % 11 / 10 - 0.5) * 3.2
            for n in range(12)
        ]
        x, y, right, low = box.x, box.y, box.x + box.w, box.y + box.h
        mid, half, c = (x + right) / 2, (y + low) / 2, min(round_, 10)
        out.append(
            f"M{x + c + a[0]:.1f} {y + a[1]:.1f}Q{mid:.1f} {y + a[2]:.1f} {right - c:.1f} {y + a[3]:.1f}"
            f"Q{right:.1f} {y:.1f} {right + a[4]:.1f} {y + c:.1f}Q{right + a[5]:.1f} {half:.1f} {right + a[6]:.1f} {low - c:.1f}"
            f"Q{right:.1f} {low:.1f} {right - c:.1f} {low + a[7]:.1f}Q{mid:.1f} {low + a[8]:.1f} {x + c:.1f} {low + a[9]:.1f}"
            f"Q{x:.1f} {low:.1f} {x + a[10]:.1f} {low - c:.1f}Q{x + a[11]:.1f} {half:.1f} {x + a[0]:.1f} {y + c:.1f}"
            f"Q{x:.1f} {y:.1f} {x + c + 5:.1f} {y + a[2]:.1f}"
        )
    return (
        f'<path d="{"".join(out)}" fill="none" stroke="{colour}" stroke-width="{max(0.8, wide * 0.7):g}" '
        'stroke-linecap="round"/>'
    )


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


def second_line(box, round_, top, colour, shape="round"):
    """A thin line inside the edge. `top` is the room that a bar needs."""
    inner = replace(box, x=box.x + 4, y=box.y + 4 + top, w=box.w - 8, h=box.h - 8 - top)
    c = round_ if shape in ("cut", "scoop") else max(0, round_ - 4)
    return (
        f'<path d="{outline(inner, c, shape)}" fill="none" stroke="{colour}" stroke-width="0.8"/>'
    )
