# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""One shape for each role, so people see what a part does before they read its name."""

import math
from dataclasses import replace
from html import escape

from .causes import sign_box
from .dress import SHIFT, block, corners, hand, outline, second_line, shadow
from .look import letters_of
from .pack import SHAPE
from .place import SCREEN_BAR, TILE, Box
from .rules import RULES
from .runs import STOPS, UNKNOWN, WORKS
from .words import say

GLYPHS = RULES["glyphs"]
DASH, WAIT = (f' stroke-dasharray="{RULES["dash"][name]}"' for name in ("outside", "wait"))


def text(x, y, size, weight, colour, words, anchor="start", font="", fit=None):
    """One line of text. Without `font` it has the one of the whole picture. `fit` is its kind and
    the room that it has, so that `fitted` can make it smaller in a wide font."""
    own = f' font-family="{escape(font)}"' if font else ""
    side = "" if anchor == "start" else f' text-anchor="{anchor}"'
    room = f' data-fit="{fit[0]} {fit[1]:g}"' if fit else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{colour}"{side}{own}{room}>{escape(str(words))}</text>'


def filled(part, look=None):
    """A store is one dark block, so its words need light colours. In a look without dark sides
    it isn't."""
    dark = look is None or look["side"] == "solid"
    return dark and part.mark == "store" and not part.outside


def frame(box, round_, fill, edge, look, wide=None, dash="", kind="box"):
    """A box with the edge of the look, and nothing inside it yet."""
    how, wide = look["edge"], look["line"] if wide is None else wide
    wide = max(1, wide) if dash else wide  # only a line can say "not ours"
    under = shadow(box, round_) if how == "shadow" and not dash else ""
    drawn = "" if dash else {"corners": corners, "hand": hand}.get(how)
    own = (
        "none"
        if not dash and how in ("none", "shadow", "corners", "hand", "offset", "under")
        else edge
    )
    line = f'fill="none" stroke="{edge}" stroke-width="{wide:g}"'
    way, over = outline(box, round_, look["shape"]), drawn(box, round_, edge, wide) if drawn else ""
    at = box
    if how == "offset" and not dash:  # the colour sits beside its line, as in a quick print
        at = replace(box, x=box.x + SHIFT, y=box.y + SHIFT)
        over = f'<path class="edge" d="{way}" {line}/>'
    elif how == "under" and not dash:
        low = box.y + box.h
        over = f'<path class="edge" d="M{box.x:g} {low:g}H{box.x + box.w:g}" {line}/>'
    plate = f'rect x="{at.x:g}" y="{at.y:g}" width="{at.w:g}" height="{at.h:g}" rx="{round_:g}"'
    if look["shape"] != "round":
        plate = f'path d="{outline(at, round_, look["shape"])}"'
    return (
        f'{under}<{plate} class="{kind}" fill="{fill}" stroke="{own}" stroke-width="{wide:g}"{dash}/>',
        over,
    )


def stamp(x, y, r, look, ink):
    """The ground of a step number."""
    rim = f' stroke="{ink["case"]}" stroke-width="1.5"' if ink["case"] else ""
    if look["number"] == "square":
        r -= 0.5
        return f'<rect x="{x - r:g}" y="{y - r:g}" width="{2 * r:g}" height="{2 * r:g}" rx="{min(3, look["corner"] / 3):g}" fill="{ink["signal"]}"{rim}/>'
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{ink["signal"]}"{rim}/>'


def number_on(x, y, number, ink):
    """The number itself. One with more than two signs, like "12a", is smaller."""
    size = 12 if len(number) < 3 else 9.5
    return text(x, y + (4.3 if size == 12 else 3.4), size, 700, ink["on"], number, "middle")


def body(part, part_group, box, look, ink, ground):
    """The box itself, with the mark of its role on the left. `ground` is the colour behind it,
    and `part_group` the number of its group, for a look with a colour for each group."""
    x, y, w, h = box.x, box.y, box.w, box.h
    edge, wide, out = ink.get("edge", ink["ink"]), look["line"], []
    if look["side"] in ("badge", "plain", "none"):
        return _badge(part, box, look, ink, ground, edge)
    solid, store = look["side"] == "solid", part.mark == "store"
    tile = strong = ink.get(f"tile{part_group}", edge)
    if not solid:
        tile = ink["box"] if look["side"] == "open" else ink.get(f"soft{part_group}", ink["soft"])
        edge = strong
    round_ = max(24, look["corner"]) if part.mark == "person" else look["corner"]
    fill = ground if part.outside else tile if store else ink["box"]
    if look["edge"] == "block" and not part.outside:
        edge, wide = strong, 2
        out.append(block(box, round_, strong))
    base, over = frame(box, round_, fill, edge, look, wide, DASH if part.outside else "")
    out.append(base)
    glyph, top = ink["page"] if solid else strong, 0
    if part.outside:
        glyph = ink["ink"]
        out.append(_upright(x + TILE, y + 1, y + h - 1, edge, 1.5, DASH))
    elif store:
        out.append(
            _upright(x + TILE, y + 12, y + h - 12, ink["pale"] if solid else ink["rim"], 1.25)
        )
        if not solid:  # the rim of a jar, so a store is still a store without the dark
            out += [
                _level(x + round_ / 2 + 6, x + w - round_ / 2 - 6, y + at, strong, 1.25)
                for at in (5, h - 5)
            ]
    elif part.mark == "screen":
        glyph, top = ink["ink"], SCREEN_BAR
        out.append(_bar(x, y, w, round_, tile))
        if not solid:
            out.append(_level(x, x + w, y + SCREEN_BAR, ink["rim"], 1))
    else:
        out.append(_side(x, y, h, round_, tile))
        if look["side"] == "open":
            out.append(_upright(x + TILE, y + 12, y + h - 12, ink["rim"], 1))
    if look["edge"] == "double" and not part.outside:
        out.append(second_line(box, round_, top, ink["rim"]))
    if part.mark == "queue" and not part.outside:
        out += [_upright(x + w - 10 - i * 7, y + 1, y + h - 1, edge, 2.5) for i in range(3)]
    if not solid and not part.outside and look["edge"] in ("line", "double", "block"):
        # A pale side would hide half of the edge.
        over = f'<rect class="edge" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{round_:g}" fill="none" stroke="{edge}" stroke-width="{wide:g}"/>'
    out.append(over)
    return "".join(out) + mark(part, x + TILE / 2, y + top / 2 + h / 2, look, glyph)


def _badge(part, box, look, ink, ground, edge):
    """A plain box with its sign in a disc. The sign alone says what the part does."""
    away = part.outside
    person = (
        part.mark == "person"
        and look["side"] == "badge"
        and look["shape"] == "round"
        and look["corner"]
    )
    round_ = min(max(24, look["corner"]) if person else look["corner"], box.h / 2)
    under = block(box, round_, edge, look["shape"]) if look["edge"] == "block" and not away else ""
    base, over = frame(
        box, round_, ground if away else ink["box"], edge, look, None, DASH if away else ""
    )
    if look["edge"] == "double" and not away:
        over = second_line(box, round_, 0, ink["rim"], look["shape"])
    if look["side"] == "none":
        return under + base + over
    x, y = box.x + TILE / 2 + 3, box.y + box.h / 2
    if look["side"] == "plain":
        return under + base + over + mark(part, x + 2, y, look, ink["ink"])
    icon = chosen(part, look)
    if isinstance(icon, dict):
        return under + base + over + mark(part, x + 2, y, look, ink["ink"])
    disc, sign = ink["ink"], ground if away else ink["box"]
    r = min(17, box.h / 2 - 8)
    shape = (
        f'<rect x="{x - r:g}" y="{y - r:g}" width="{2 * r:g}" height="{2 * r:g}" rx="{look["corner"] / 3:g}" fill="{disc}"/>'
        if look["number"] == "square"
        else f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{disc}"/>'
    )
    path = icon or GLYPHS[part.mark]
    return under + base + shape + _line_icon(path, x, y, sign, 0.8) + over


def chosen(part, look):
    """The icon that a part shows in this look: a logo, letters, a line, or nothing for its role.
    A look can say "no logos". Then the first line icon of the other suggestions stands in."""
    own = look["icons"].get(part.icon)
    if look["logos"] != "none" or not isinstance(own, dict):
        return own
    others = (look["icons"].get(name) for name in part.icons)
    return next((one for one in others if isinstance(one, str)), None)


def mark(part, x, y, look, colour):
    """The icon of the look around this middle, or else the sign of the role."""
    icon = chosen(part, look)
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
    if own := SHAPE.match(path):
        return _own_shape(own, x, y, colour, size)
    return (
        f'<path class="mark" transform="translate({x - 12 * size:g} {y - 12 * size:g}) scale({size})" d="{path}" '
        f'fill="none" stroke="{colour}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def mark_boxes(part, box, fate):
    """Where the marks of a part are: what happens without it, and that it holds a drawing."""
    if fate and fate != WORKS:
        yield Box(box.right - 17.5, box.y - 9.5, 27, 27)
    if part.inside:
        yield Box(box.right - 17.5, box.bottom - 16.5, 25, 25)
    if sign := sign_box(part, box):
        yield sign


def fate_mark(x, y, result, ink):
    """What the main run does without a part: it stops, it goes on but changes, or nobody knows."""
    red, page = ink["signal"], ink["page"]
    rim = ink["tip"]
    out = f'<g class="fate {result.replace(" ", "-")}"><circle cx="{x:g}" cy="{y:g}" r="13.5" fill="{page}"/>'
    if result == STOPS:
        return (
            f'{out}<circle cx="{x:g}" cy="{y:g}" r="10.5" fill="{red}" stroke="{rim}" stroke-width="1"/>'
            f'<rect x="{x - 4:g}" y="{y - 4:g}" width="8" height="8" fill="{ink["on"]}"/></g>'
        )
    if result == UNKNOWN:
        ring = (
            f'<circle cx="{x:g}" cy="{y:g}" r="10" fill="{page}" stroke="{rim}" stroke-width="2"/>'
        )
        return out + ring + text(x, y + 5, 14, 700, rim, say("unknown_sign"), "middle") + "</g>"
    return (
        f'{out}<circle cx="{x:g}" cy="{y:g}" r="10" fill="{page}" stroke="{ink["ink"]}" stroke-width="2"/>'
        f'<path d="M{x - 3:g} {y - 4.5:g}L{x + 5:g} {y:g}L{x - 3:g} {y + 4.5:g}Z" fill="{ink["ink"]}"/></g>'
    )


def inside_mark(x, y, ink):
    """A small drawing in a drawing: this part holds one."""
    dark, page = ink["ink"], ink["page"]
    return (
        f'<g class="extra holds"><rect x="{x - 11:g}" y="{y - 11:g}" width="22" height="22" rx="5" '
        f'fill="{dark}" stroke="{page}" stroke-width="3" paint-order="stroke"/>'
        f'<rect x="{x - 6.5:g}" y="{y - 6.5:g}" width="13" height="13" rx="2" fill="none" '
        f'stroke="{page}" stroke-width="1.6"/>'
        f'<rect x="{x - 2.6:g}" y="{y - 2.6:g}" width="5.2" height="5.2" rx="1" fill="{page}"/></g>'
    )


def gate(kind, words, x, y, look, ink):
    """The sign of a box that needs causes, hanging at (x, y): the usual shapes of a fault tree.
    All together is a flat one with a round top, and one is enough has a point. `words` is for a
    number of causes, like "2/3"."""
    way = f"M{x - 17:g} {y + 28:g}V{y + 16:g}A17 16 0 0 1 {x + 17:g} {y + 16:g}V{y + 28:g}Z"
    if kind != "all":
        way = (
            f"M{x:g} {y:g}C{x + 10:g} {y + 4:g} {x + 17:g} {y + 13:g} {x + 17:g} {y + 28:g}"
            f"Q{x:g} {y + 21:g} {x - 17:g} {y + 28:g}C{x - 17:g} {y + 13:g} {x - 10:g} {y + 4:g} {x:g} {y:g}Z"
        )
    wide = max(1.25, min(2, look["line"]))
    out = (
        f'<path d="{way}" fill="{ink["box"]}" stroke="{ink["ink"]}" stroke-width="{wide:g}" '
        'stroke-linejoin="round"/>'
    )
    out += text(x, y + 20, 11, 700, ink["ink"], words, "middle") if words else ""
    return f'<g class="gate">{out}</g>'


def told(parts, look):
    """Which roles need a word in the legend: {role: "shape" or "sign"}. A shape is what this look
    draws for a role, and a sign is its small picture. Another icon speaks for itself."""
    out = {}
    for role in RULES["told"]:
        own = [part for part in parts if part.mark == role]
        if any(_shaped(part, look) for part in own):
            out[role] = "shape"
        elif look["side"] != "none" and any(_signed(part, look) for part in own):
            out[role] = "sign"
    return out


def _own_shape(own, x, y, colour, size):
    """An icon of a pack with another grid, or with filled shapes. It gets the same room."""
    kind, left, top, wide, high, pen, d = own.groups()
    a, b, w, h = (float(n) for n in (left, top, wide, high))
    scale = 24 * size / max(w, h)
    place = f"translate({x - (a + w / 2) * scale:g} {y - (b + h / 2) * scale:g}) scale({scale:g})"
    if kind == "line":
        how = (
            f'fill="none" stroke="{colour}" stroke-width="{float(pen or 1):g}" '
            'stroke-linecap="round" stroke-linejoin="round"'
        )
    else:
        rule = ' fill-rule="evenodd"' if kind == "evenodd" else ""
        how = f'fill="{colour}"{rule}'
    return f'<path class="mark" transform="{place}" d="{d}" {how}/>'


def _tint(role, look):
    """The place of the colour that all parts of this role have, or None."""
    if not look["fills"] or look["colour"] != "role":
        return None
    return RULES["roles"].index(role) % len(look["fills"])


def _shaped(part, look):
    strip, n = look["side"] in RULES["strips"], _tint(part.mark, look)
    if part.mark == "person":
        round_ = strip or (look["side"] == "badge" and look["shape"] == "round" and look["corner"])
        if round_ and look["corner"] < 24:
            return True
    elif strip and part.mark not in ("door", "question") and not part.outside:
        return True
    return bool(n) and not part.outside and look["fills"][n] != look["fills"][0]


def _signed(part, look):
    icon = chosen(part, look)
    return not isinstance(icon, str) and not (isinstance(icon, dict) and "copy" in icon)


def small(role, how, x, y, look, ink):
    """A small picture of a role for the legend, 28 wide, with its middle at `y`."""
    if how == "sign":
        return _line_icon(GLYPHS[role], x + 14, y, ink["ink"], 0.8)
    solid, strip, n = look["side"] == "solid", look["side"] in RULES["strips"], _tint(role, look)
    line, dark = ink["ink"], solid and role == "store"
    fill = line if dark else ink["box"] if n is None else ink[f"fill{n}"]
    round_ = 9 if role == "person" else min(5, look["corner"] / 3)
    out = (
        f'<rect x="{x:g}" y="{y - 9:g}" width="28" height="18" rx="{round_:g}" fill="{fill}" '
        f'stroke="{line}" stroke-width="1.5"/>'
    )
    if dark:
        out += _upright(x + 9, y - 5, y + 5, ink["pale"], 1.25)
    elif strip and role == "store":
        out += "".join(_level(x + 5, x + 23, y + at, line, 1.25) for at in (-5.5, 5.5))
    elif strip and role == "queue":
        out += "".join(_upright(x + 24 - 4 * i, y - 8, y + 8, line, 1.5) for i in range(3))
    elif strip and role == "screen":
        out += _level(x, x + 28, y - 7, line, 4) if solid else _level(x, x + 28, y - 5, line, 1.25)
    return out


def _upright(x, top, bottom, colour, wide, dash=""):
    return f'<path d="M{x:g} {top:g}V{bottom:g}" stroke="{colour}" stroke-width="{wide}"{dash}/>'


def _level(left, right, y, colour, wide):
    return f'<path d="M{left:g} {y:g}H{right:g}" stroke="{colour}" stroke-width="{wide}"/>'


def _side(x, y, h, c, colour):
    return (
        f'<path class="tile" d="M{x + c:g} {y:g}H{x + TILE:g}V{y + h:g}H{x + c:g}A{c:g} {c:g} 0 0 1 {x:g} {y + h - c:g}'
        f'V{y + c:g}A{c:g} {c:g} 0 0 1 {x + c:g} {y:g}Z" fill="{colour}"/>'
    )


def _bar(x, y, w, c, colour):
    """The bar of a screen follows the round corner, also when the corner is bigger than the bar."""
    into = c - math.sqrt(c * c - (c - SCREEN_BAR) ** 2) if c > SCREEN_BAR else 0
    down, end = min(c, SCREEN_BAR), y + SCREEN_BAR
    start = f"V{y + c:g}" if c < SCREEN_BAR else ""
    return (
        f'<path class="tile" d="M{x + into:g} {end:g}{start}A{c:g} {c:g} 0 0 1 {x + c:g} {y:g}H{x + w - c:g}'
        f'A{c:g} {c:g} 0 0 1 {x + w - into:g} {y + down:g}V{end:g}Z" fill="{colour}"/>'
    )
