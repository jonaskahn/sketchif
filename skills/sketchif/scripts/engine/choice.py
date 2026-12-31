# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Two to nine looks of one drawing in one picture, so that people can choose. And what they
chose: a whole look, or the colours of one with the icons of another. The project remembers it.
"""

import json
import re
from html import escape

from .files import read_inside
from .look import MOVES, complete, full_look, has_look, look_problems, with_moves
from .mirror import as_read
from .model import DrawingError
from .paint import paint
from .rules import RULES
from .shapes import text
from .text import width, wrap
from .words import listed, say, spoken

KEPT = "looks/chosen.json"
MOST = 9
COLOURS = ("day", "night", "fills", "zones", "groups", "colour")
ICONS = ("side", "logos")
EDGE, GAP, PAD, SWATCH = 80, 48, 16, 58
FONT = "'Helvetica Neue', Arial, sans-serif"
WALL, CARD, INK, QUIET, RIM = "#EBEDEE", "#FFFFFF", "#23292D", "#566067", "#C6CCD0"


def options(drawing):
    """The looks that people choose from, the first one in front: [(id, look)]."""
    icons = {name: drawing.look.get(name) or {} for name in ("icons", "packs")}
    own = [("look", drawing.look)] if has_look(drawing.look) else []
    more = [(id_, {**with_moves(look, drawing), **icons}) for id_, look in drawing.looks.items()]
    return [*own, *more][:MOST]


@as_read
def board(drawing, sheet):
    """The picture. Wide drawings stand below each other, because their words get small."""
    looks = [full_look(look, drawing.groups) for _, look in options(drawing)]
    pictures = [_small(paint(drawing, sheet, look), n) for n, look in enumerate(looks)]
    rows = max(w / h for _, w, h in pictures) > 1.7
    # Three side by side at most, and four as two by two, so that their words stay big enough.
    across = 1 if rows else 2 if len(looks) == 4 else min(len(looks), 3)
    room = 1240 if rows else (2400 - 2 * EDGE - (across - 1) * GAP) / across - 2 * PAD
    side = 800 if rows else room
    tallest = max(room * h / w for _, w, h in pictures)
    out, x, y, low = [], EDGE, 200, 0
    for n, (look, (draw, w, h)) in enumerate(zip(looks, pictures, strict=True)):
        high = room * h / w
        about = (x + PAD + room + 32, y + PAD) if rows else (x + PAD, y + 2 * PAD + tallest)
        words, end = _about(n + 1, look, *about, side - (40 if rows else 0))
        low = max(low, end, y + PAD + high)
        out.append((x, y, n, f"{draw(x + PAD, y + PAD, room, high)}{words}", bool(look["why"])))
        x += room + 2 * PAD + GAP
        if (n + 1) % across == 0 or n + 1 == len(looks):
            # The cards of one row end at the same height.
            start = len(out) - (n % across + 1)
            out[start:] = [(*one, low + PAD) for one in out[start:]]
            x, y, low = EDGE, low + PAD + GAP, 0
    wide = room + 2 * PAD + (side + 32 if rows else 0)
    cards = "".join(_card(one[0], one[1], wide, one[5] - one[1], one[3], one[4]) for one in out)
    foot = out[-1][5] + 70
    full = 2 * EDGE + (wide if rows else 2400 - 2 * EDGE)
    title_ = {2: "board_two", 3: "board_three"}.get(len(looks), "board_many")
    head = text(EDGE, 108, 46, 800, INK, say(title_, x=drawing.title, n=len(looks)))
    head += text(EDGE, 152, 25, 400, QUIET, say("board_made"))
    foot_words = text(EDGE, foot, 24, 700, INK, say("board_answer"))
    x = EDGE + max(220, width(say("board_answer"), 24) + 8)
    for one in ("1", say("board_mix"), say("board_blue"), say("board_more")):
        long = width(one, 23) + 44
        foot_words += (
            f'<rect x="{x:g}" y="{foot - 33:g}" width="{long:g}" height="48" rx="24" fill="{INK}"/>'
            + text(x + long / 2, foot, 23, 600, CARD, one, "middle")
        )
        x += long + 16
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {full:g} {foot + 70:g}" '
        f'width="{full:g}" height="{foot + 70:g}" {spoken()}font-family="{FONT}">'
        f'<rect width="100%" height="100%" fill="{WALL}"/>{head}{cards}{foot_words}</svg>'
    )


def _small(svg, n):
    """A drawing as a piece of a bigger picture. Its ids may not meet those of the others."""
    size = re.search(r'viewBox="([^"]+)" width="([\d.]+)" height="([\d.]+)"', svg)
    svg = re.sub(r'(id="|labelledby="|#| )map-(?=paper|[td]\b)', rf"\1look{n}-", svg)

    def draw(x, y, w, h):
        where = f'x="{x:g}" y="{y:g}" viewBox="{size[1]}" width="{w:g}" height="{h:g}"'
        return svg.replace(size[0], where, 1)

    return draw, float(size[2]), float(size[3])


def _card(x, y, w, h, inside, best):
    line = f'stroke="{INK}" stroke-width="5"' if best else f'stroke="{RIM}" stroke-width="1.5"'
    mark = ""
    if best:
        mark = (
            f'<rect x="{x + w - 250:g}" y="{y - 26:g}" width="226" height="50" rx="25" fill="{INK}"/>'
            + text(x + w - 137, y + 8, 25, 700, CARD, say("best"), "middle")
        )
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="22" fill="{CARD}" {line}/>{inside}{mark}'


def _about(number, look, x, y, room):
    """The name of a look, its colours, where it comes from and why it's the best one."""
    out, y = [text(x, y + 38, 34, 800, INK, f"{number}. {look['name']}")], y + 58
    day = look["day"]
    colours = [day["page"], *(look["fills"] or [day["box"]]), day["ink"], day["signal"]]
    colours = list(dict.fromkeys(colours))[:7]
    step = min(130, (room + 10) / len(colours))
    for n, colour in enumerate(colours):
        out.append(
            f'<rect x="{x + n * step:g}" y="{y:g}" width="{step - 10:g}" height="{SWATCH}" rx="10" '
            f'fill="{escape(colour)}" stroke="{RIM}" stroke-width="1.5"/>'
        )
        out.append(
            text(x + n * step + (step - 10) / 2, y + SWATCH + 24, 17, 400, QUIET, colour, "middle")
        )
    y += SWATCH + 62
    said = [
        (say("board_from", x=listed(look["from"])), QUIET, 400),
        (say("board_icons", x=icon_words(look)), QUIET, 400),
    ]
    said += [(say("board_why", x=look["why"]), INK, 700)] if look["why"] else []
    for words, colour, weight in said:
        for line in wrap(words, 23, room):
            out.append(text(x, y, 23, weight, colour, line))
            y += 31
        y += 6
    return "".join(out), y


def icon_words(look):
    """How a look shows its icons, in plain words."""
    side = look["side"]
    if side == "badge":
        side = "square" if look["number"] == "square" else "disc"
    place = say(f"board_{side}")
    style = say("board_line" if look["logos"] == "none" else "board_real")
    return place if side == "none" else listed((place, style))


def mixed(drawing, look, colours=None, icons=None):
    """The look with this number, maybe with the colours or the icons of another one."""
    found = options(drawing)
    for number in (look, colours, icons):
        if number is not None and not 1 <= number <= len(found):
            raise DrawingError([f"There is no look {number}. There are {len(found)}."])
    id_, one = found[look - 1]
    one = {name: value for name, value in one.items() if name != "why"}
    for number, names in ((icons, ICONS), (colours, COLOURS)):
        if number and number != look:
            other = found[number - 1][1]
            whole = complete(other)
            one |= {name: whole[name] for name in names}
            both = [part.get("name", "") for part in (one, other)]
            one["name"] = " and ".join(filter(None, both))[:80]
            one["from"] = [thing for part in (one, other) for thing in part.get("from", [])[:2]]
    if colours and colours != look:
        one["fills"] = as_seen(found[colours - 1][1], one)
    if complete(one)["side"] in RULES["strips"]:
        one.pop("shape", None)  # only a plain box has room for a strip
    if wrong := look_problems(one):
        raise DrawingError([f"These two don't fit together. {line}" for line in wrong])
    return id_, one


def a_theme(text_, drawing):
    """The look in a file that the page saved as its theme, with the icons of this drawing."""
    try:
        look = json.loads(text_)
        look = look.get("look", look)
        look = {name: value for name, value in look.items() if name != "why"}
    except (ValueError, AttributeError) as error:
        raise DrawingError(["This file holds no theme. Export on the page saves one."]) from error
    if not has_look(look):
        raise DrawingError(["This file holds no theme. Export on the page saves one."])
    fonts = drawing.look.get("fonts") or {}
    used = {name: one for name, one in fonts.items() if name in str(look.get("font"))}
    own = {name: drawing.look.get(name) for name in ("icons", "packs")} | {"fonts": used}
    look = {**{name: value for name, value in own.items() if value}, **look}
    if wrong := look_problems(look):
        raise DrawingError(wrong)
    return look


def as_seen(before, after):
    """The box colours of one look for another one. With a dark strip, a store is dark as a whole.
    Without the strip it needs that colour in the list, or else people get what they never saw."""
    before, after = complete(before), complete(after)
    fills, ink = list(before["fills"]), before["day"].get("ink")
    if not fills or not before["side"] == "solid" != after["side"] or before["colour"] != "role":
        return fills
    roles = RULES["roles"][: RULES["mostFills"]]
    return [ink if role == "store" else fills[n % len(fills)] for n, role in enumerate(roles)]


def to_keep(look):
    """What the project remembers: the look without the icons that only this drawing needs, and
    without what moves on its arrows."""
    icons, sign = look.get("icons") or {}, look.get("sign")
    own = sign.get("icon") if isinstance(sign, dict) else None
    icons = {own: {k: v for k, v in icons[own].items() if k != "copy"}} if own in icons else {}
    kept = {name: value for name, value in look.items() if name not in ("icons", "packs", *MOVES)}
    return (
        json.dumps(
            {"look": {**kept, **({"icons": icons} if icons else {})}}, indent=2, ensure_ascii=False
        )
        + "\n"
    )


def remembered(drawing, folders):
    """A drawing without a look of its own takes the one that the project chose."""
    text_ = None if has_look(drawing.look) else read_inside(KEPT, folders)
    if text_ is None:
        return []
    try:
        look = json.loads(text_)["look"]
        icons = {**(look.get("icons") or {}), **(drawing.look.get("icons") or {})}
        # Until 0.12, this file held the running icons of the drawing before.
        look = {name: value for name, value in look.items() if name not in MOVES}
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise DrawingError([f'{KEPT} must look like {{"look": {{...}}}}.']) from error
    drawing.look = drawing.source["look"] = {
        **look,
        **drawing.look,
        **({"icons": icons} if icons else {}),
    }
    return [f"This is the look that the project chose: {look.get('name')} ({KEPT})."]
