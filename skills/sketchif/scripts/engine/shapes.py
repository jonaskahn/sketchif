# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""One shape for each role, so people see what a part does before they read its name."""

from html import escape

from .dress import block, second_line
from .look import letters_of
from .place import SCREEN_BAR, TILE
from .runs import STOPS, UNKNOWN

GLYPHS = {
    "work": (
        "M12 5.8a6.2 6.2 0 1 0 0 12.4a6.2 6.2 0 1 0 0-12.4z M12 9.6a2.4 2.4 0 1 0 0 4.8a2.4 2.4 "
        "0 1 0 0-4.8z M12 5.8V3.4 M12 18.2v2.4 M5.8 12H3.4 M18.2 12h2.4 M7.6 7.6L5.9 5.9 "
        "M16.4 16.4l1.7 1.7 M7.6 16.4l-1.7 1.7 M16.4 7.6l1.7-1.7"
    ),
    "screen": "M3 5h18v13H3z M3 9h18 M9 21h6",
    "door": "M4 20V4h16v16 M8 12h8 M13 9l3 3l-3 3",
    "queue": "M4 6v12 M9 6v12 M14 6v12 M18 9l3 3l-3 3",
    "store": "M4 6c0-3.4 16-3.4 16 0s-16 3.4-16 0z M4 6v12c0 3.4 16 3.4 16 0V6 M4 12c0 3.4 16 3.4 16 0",
    "person": "M12 3.5a4 4 0 1 0 0 8a4 4 0 1 0 0-8z M4 20.5c0-8 16-8 16 0",
}
DASH = ' stroke-dasharray="6 4"'


def text(x, y, size, weight, colour, words, anchor="start", font=""):
    """One line of text. Without `font` it has the one of the whole picture."""
    own = f' font-family="{escape(font)}"' if font else ""
    side = "" if anchor == "start" else f' text-anchor="{anchor}"'
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{colour}"{side}{own}>{escape(str(words))}</text>'


def filled(part):
    """A store is one dark block, so its words need light colours."""
    return part.mark == "store" and not part.outside


def body(part, part_group, box, look, ink, ground):
    """The box itself, with the mark of its role on the left. `ground` is the colour behind it,
    and `part_group` the number of its group, for a look with a colour for each group."""
    x, y, w, h = box.x, box.y, box.w, box.h
    edge, wide, out = ink["ink"], look["line"], []
    tile = ink.get(f"tile{part_group}", edge)
    round_ = max(24, look["corner"]) if part.mark == "person" else look["corner"]
    fill = ground if part.outside else tile if filled(part) else ink["box"]
    if look["edge"] == "block" and not part.outside:
        edge, wide = tile, 2
        out.append(block(box, round_, tile))
    out.append(
        f'<rect class="box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{round_:g}" fill="{fill}" '
        f'stroke="{edge}" stroke-width="{wide:g}"{DASH if part.outside else ""}/>'
    )
    glyph, top = ink["page"], 0
    if part.outside:
        glyph = ink["ink"]
        out.append(_upright(x + TILE, y + 1, y + h - 1, edge, 1.5, DASH))
    elif part.mark == "store":
        out.append(_upright(x + TILE, y + 12, y + h - 12, ink["pale"], 1.25))
    elif part.mark == "screen":
        glyph, top = ink["ink"], SCREEN_BAR
        out.append(_bar(x, y, w, round_, tile))
        out += [
            f'<circle cx="{x + 14 + i * 9:g}" cy="{y + 6.5:g}" r="2.4" fill="{ink["signal" if i == 0 else "page"]}"/>'
            for i in range(3)
        ]
    else:
        out.append(_side(x, y, h, round_, tile))
    if look["edge"] == "double" and not part.outside:
        out.append(second_line(box, round_, top, ink["rim"]))
    if part.mark == "queue" and not part.outside:
        out += [_upright(x + w - 10 - i * 7, y + 1, y + h - 1, edge, 2.5) for i in range(3)]
    return "".join(out) + mark(part, x + TILE / 2, y + top / 2 + h / 2, look, glyph)


def mark(part, x, y, look, colour):
    """The icon of the look around this middle, or else the sign of the role."""
    icon = look["icons"].get(part.icon)
    if isinstance(icon, dict) and "copy" in icon:
        return (
            f'<rect class="plate" x="{x - 18:g}" y="{y - 18:g}" width="36" height="36" rx="8" fill="#FFFFFF"/>'
            f'<image x="{x - 14:g}" y="{y - 14:g}" width="28" height="28" href="{escape(icon["copy"])}"/>'
        )
    if isinstance(icon, dict):
        letters = letters_of(part.icon, icon)
        size = 21 if len(letters) < 3 else 16
        return text(x, y + 1, size, 800, colour, letters, "middle") + _line_icon(
            GLYPHS[part.mark], x, y + 18, colour, 0.62
        )
    return _line_icon(icon or GLYPHS[part.mark], x, y, colour, 1)


def _line_icon(path, x, y, colour, size):
    return (
        f'<path class="mark" transform="translate({x - 12 * size:g} {y - 12 * size:g}) scale({size})" d="{path}" '
        f'fill="none" stroke="{colour}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def fate_mark(x, y, result, ink):
    """What the main run does without a part: it stops, it goes on but changes, or nobody knows."""
    red, page = ink["signal"], ink["page"]
    out = f'<g class="fate {result.replace(" ", "-")}"><circle cx="{x}" cy="{y}" r="13.5" fill="{page}"/>'
    if result == STOPS:
        return (
            f'{out}<circle cx="{x}" cy="{y}" r="11" fill="{red}"/>'
            f'<rect x="{x - 4}" y="{y - 4}" width="8" height="8" fill="{ink["on"]}"/></g>'
        )
    if result == UNKNOWN:
        ring = f'<circle cx="{x}" cy="{y}" r="10" fill="{page}" stroke="{red}" stroke-width="2"/>'
        return out + ring + text(x, y + 5, 14, 700, red, "?", "middle") + "</g>"
    return (
        f'{out}<circle cx="{x}" cy="{y}" r="10" fill="{page}" stroke="{ink["ink"]}" stroke-width="2"/>'
        f'<path d="M{x - 3} {y - 4.5}L{x + 5} {y}L{x - 3} {y + 4.5}Z" fill="{ink["ink"]}"/></g>'
    )


def _upright(x, top, bottom, colour, wide, dash=""):
    return f'<path d="M{x:g} {top:g}V{bottom:g}" stroke="{colour}" stroke-width="{wide}"{dash}/>'


def _side(x, y, h, c, colour):
    return (
        f'<path class="tile" d="M{x + c:g} {y}H{x + TILE}V{y + h}H{x + c:g}A{c:g} {c:g} 0 0 1 {x} {y + h - c:g}'
        f'V{y + c:g}A{c:g} {c:g} 0 0 1 {x + c:g} {y}Z" fill="{colour}"/>'
    )


def _bar(x, y, w, c, colour):
    c = min(c, SCREEN_BAR)
    return (
        f'<path class="tile" d="M{x} {y + SCREEN_BAR}V{y + c:g}A{c:g} {c:g} 0 0 1 {x + c:g} {y}H{x + w - c:g}'
        f'A{c:g} {c:g} 0 0 1 {x + w} {y + c:g}V{y + SCREEN_BAR}Z" fill="{colour}"/>'
    )
