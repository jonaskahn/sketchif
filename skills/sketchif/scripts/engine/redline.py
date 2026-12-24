# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Two versions on one sheet. What is new, gone or changed is red, and the rest is pale."""

import copy
from collections import Counter

from .check import problems
from .colour import mix
from .compare import CHANGED, GONE, NEW, Was, stops, unsaid
from .compare import say as differences
from .compose import compose
from .dress import credits, hand, in_sight
from .fit import fitted
from .legend import EDGE, LINE, WORDS, title
from .look import has_look
from .mirror import across, seen
from .model import build
from .more import TABLES
from .paint import (
    BIG,
    NORMAL,
    Ground,
    draw_group,
    draw_label,
    draw_link,
    draw_part,
    icons_of,
    open_svg,
)
from .place import LABEL_SIZE, SIZES, Box
from .runs import answers
from .shapes import WAIT, text
from .text import width, wrap
from .words import is_rtl, listed, say, sentences

COLUMN, MOST = 300, 9  # how wide a column of old words is, and how many of them there are
SIGNS = (NEW, GONE, CHANGED)


def together(found, tall=False):
    """One drawing with the parts of both versions, and its sheet. Boxes keep their places when
    the versions have them, and a part that is gone stands where it was, if that is still free."""
    before, after = (_flat(one) for one in (found.before, found.after))
    data = copy.deepcopy(after)
    data["runs"], data["shape"] = {}, "tall" if tall else data.get("shape", "wide")
    for table in ("groups", "parts", "links"):
        data[table] = {**(data.get(table) or {})}
        for id_, one in (before.get(table) or {}).items():
            data[table].setdefault(id_, copy.deepcopy(one))
    if not has_look(data["look"]) and has_look(before["look"]):
        data["look"] = {**before["look"], **data["look"]}
    icons = {**_icons(before), **_icons(after)}  # a part that is gone keeps its icon
    if icons:
        data["look"] = {**(data.get("look") or {}), "icons": icons}
    places = {} if tall else after.get("places")
    if not places:
        alone = build({**after, "places": {}, "shape": data["shape"]})
        places = {id_: [box.x, box.y] for id_, box in compose(alone).boxes.items()}
        data["sizes"] = SIZES
    gone = {k: v for k, v in (before.get("places") or {}).items() if k not in after["parts"]}
    for some in ({**places, **({} if tall else gone)}, places):
        drawing = build({**data, "places": some})
        sheet = compose(drawing)
        if not problems(drawing, sheet):
            return drawing, sheet
    drawing = build({**data, "places": {}})
    return drawing, compose(drawing)


def _flat(drawing):
    """The data of one drawing with its look, and without what its parts hold."""
    data = {**copy.deepcopy(drawing.source), "look": drawing.look}
    for name in ("inner", "inside", "runs", *TABLES):
        data.pop(name, None)
    for table, names in (("parts", ("inside",)), ("links", ("leaves", "enters"))):
        for one in (data.get(table) or {}).values():
            for name in names if isinstance(one, dict) else ():
                one.pop(name, None)
    return data


def _icons(source):
    return (source.get("look") or {}).get("icons") or {}


def redline(found, drawing, sheet, look, time="day"):
    """Draw the SVG. The differences and the picture speak the language that is spoken now."""
    ink, sheet = look[time], across(sheet) if is_rtl() else sheet
    frame = sheet.frame
    ground = Ground(drawing, sheet, ink, look)
    counts = Counter(
        one.kind for table in (found.parts, found.links, found.runs) for one in table.values()
    )
    many = [say(f"red_{kind}", n=counts[kind]) for kind in SIGNS if counts[kind]]
    question = say("red_title", x=listed(many) or say("diff_none"))
    back = answers(found.before) | answers(found.after)
    calm_ink, calm_look = _calm(look, ink)
    red, line = {**ink, "line": ink["signal"]}, max(1, look["line"])
    plain, thick = (calm_ink["line"], line * 0.875, NORMAL), (ink["signal"], line * 1.5, BIG)
    lines = in_sight(drawing, sheet, look)
    links = sorted(lines, key=lambda key: key in found.links)
    head, above = title(drawing.title, question, frame.x, frame.y, frame.w, look, ink)
    foot, below = _legend(found, drawing, sheet, look, ink)
    below += 16 if credits(look, icons_of(drawing)) else 0
    full = Box(frame.x, frame.y - above, frame.w, frame.h + above + below)
    out = [
        open_svg(
            full,
            full,
            look,
            "changes",
            drawing.title,
            sentences(differences(found)),
            ink,
            icons_of(drawing),
        ),
        head + foot,
    ]
    out += [draw_group(drawing.groups[k], b, look, ink, ground) for k, b in sheet.borders.items()]
    for key in links:
        change = found.links.get(key)
        pen = thick if change else plain
        one = draw_link(drawing.links[key], lines[key], pen, False, key in back, look=look, ink=ink)
        if change and change.kind == GONE:
            one = draw_link(
                drawing.links[key],
                lines[key],
                (ink["case"] or ink["signal"], line, NORMAL),
                False,
                key in back,
                look=look,
            )
            one = one.replace(WAIT, "").replace(
                'class="line"', 'class="line" stroke-dasharray="2 6" stroke-linecap="round"'
            )
        out.append(one)
    for key, box in sheet.labels.items():
        change = found.links.get(key)
        words = red if change else {**ink, "ink": ink["quiet"]}
        out.append(
            draw_label(drawing.links[key], box, words, ground, sheet.keys.get(key), (), look)
        )
        if change and change.kind == GONE:
            out.append(_stroke(f"M{box.x + 4} {box.y + box.h / 2:g}H{box.right - 4}", ink, 1.5))
    for id_, box in sheet.boxes.items():
        change = found.parts.get(id_)
        kind = change and change.kind
        how = (look, ink) if kind in (NEW, CHANGED) else (calm_look, calm_ink)
        if look["fills"]:  # one colour for what is new, one for what is changed, one for the rest
            n = {NEW: 0, CHANGED: 1}.get(kind, 2) % len(look["fills"])
            how = (
                {**look, "fills": [look["fills"][n]]},
                {**ink, **{f"{k}0": ink[f"{k}{n}"] for k in ("fill", "word", "hush")}},
            )
            if kind == GONE:
                how = (
                    {**calm_look, "fills": [], "side": look["side"], "edge": "none"},
                    {**ink, "box": ink["page"], "quiet": ink["ink"]},
                )
        out.append(draw_part(drawing, drawing.parts[id_], box, *how, ground, None, True))
        if kind:
            out.append(
                _frame(
                    box,
                    kind,
                    _old_name(change),
                    look,
                    ink,
                    lines.values(),
                    ring=kind == GONE or not look["fills"],
                )
            )
    return seen(fitted("".join(out) + "</svg>", look["font"]["text"]))


def _calm(look, ink):
    """What stays the same steps back: thin, without dark sides, and with quiet words. They are
    never paler than that, because people still have to read them."""
    calm = {**ink, "ink": ink["quiet"], "signal": ink["quiet"], "box": ink["page"]}
    calm["line"] = mix(ink["line"], ink["page"], 0.35)
    calm["case"] = ""
    calm |= {name: ink["quiet"] for name in ink if name.startswith("tile")}
    edge = "line" if look["edge"] in ("block", "double", "shadow", "none") else look["edge"]
    side = look["side"] if look["side"] in ("badge", "plain", "none") else "open"
    return calm, {**look, "side": side, "edge": edge, "line": min(look["line"], 1.25)}


def _stroke(way, ink, wide, dash=""):
    return f'<path d="{way}" fill="none" stroke="{ink["case"] or ink["signal"]}" stroke-width="{wide}"{dash}/>'


def _old_name(change):
    """The tag of a renamed part tells its old name, because people look for that one."""
    old = next((w.before for w in change.what if isinstance(w, Was) and w.about == "name"), "")
    return say("diff_before", x=old) if old else say(f"red_tag_{change.kind}")


def _frame(box, kind, tag, look, ink, lines, ring=True):
    """What says that a part is new, gone or changed. With a colour for each, a ring is too much."""
    far = 5 if ring else 0
    x, y, w, h = box.x - far, box.y - far, box.w + 2 * far, box.h + 2 * far
    dots = ' stroke-dasharray="2 7" stroke-linecap="round"' if kind == GONE else ""
    round_ = look["corner"] and look["corner"] + 5
    if not ring:
        ring = ""
    elif look["edge"] == "hand" and kind != GONE:
        ring = hand(Box(x, y, w, h), 14, ink["signal"], 3.6)
    else:
        ring = (
            f'<rect class="{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{round_:g}" fill="none" '
            f'stroke="{ink["case"] or ink["signal"]}" stroke-width="{2 if ink["case"] else 1.5}"{dots}/>'
        )
    out = [ring]
    # On the right, because a group's name can stand above the left corner.
    long = min(width(tag, 12) + 18, box.w)
    left = box.right - 10 - long
    # An arrow can stand there. Then the tag goes to a free place on one of the two edges.
    spots = [(left, y), (left, y + h), (x + 10, y + h), (box.right - 4, y)]
    left, y = min(
        spots, key=lambda at: (_covers(Box(at[0], at[1] - 10, long, 21), lines), spots.index(at))
    )
    out.append(
        f'<rect x="{left:g}" y="{y - 9}" width="{long:g}" height="19" rx="{min(9.5, look["corner"]):g}" '
        f'fill="{ink["case"] or ink["signal"]}"/>'
        + text(
            left + long / 2,
            y + 5,
            12,
            700,
            ink["signal"] if ink["case"] else ink["on"],
            tag,
            "middle",
            fit=("tag", long - 8),
        )
    )
    return "".join(out)


def _covers(tag, lines):
    """How many arrows go through this place."""
    return sum(
        min(a[0], b[0]) < tag.right + 5
        and max(a[0], b[0]) > tag.x - 5
        and min(a[1], b[1]) < tag.bottom + 2
        and max(a[1], b[1]) > tag.y - 2
        for line in lines
        for a, b in zip(line, line[1:], strict=False)
    )


def _swatch(x, y, fill, rim, dots=""):
    return (
        f'<rect x="{x}" y="{y - 9}" width="28" height="18" rx="6" fill="{fill}" '
        f'stroke="{rim}" stroke-width="2"{dots}/>'
    )


def _before(found):
    """What was there before, one short text for each change. The drawing shows what is there now,
    and the tag of a renamed part has its old name."""
    out = []
    for table in (found.parts, found.links, found.runs):
        for one in (one for one in table.values() if one.kind == CHANGED):
            said = [_short(what, table is found.parts) for what in one.what]
            if said := [words for words in said if words]:
                out.append(say("red_was", x=one.name, y=listed(said, long=True)))
    return out + found.groups


def _short(what, is_part):
    """Only the old words of a name or a kind."""
    about = what.about if isinstance(what, Was) else ""
    if about == "name" and is_part:
        return ""
    if about not in ("name", "kind"):
        return what
    return say("diff_before", x=say("quoted", x=what.before) if what.before else say("unknown"))


def _legend(found, drawing, sheet, look, ink):
    """What the red signs mean, and the old and new words of everything that changed."""
    frame, kinds = sheet.frame, {one.kind for one in (*found.parts.values(), *found.links.values())}
    left, y = frame.x + EDGE, frame.bottom
    out = [f'<path d="M{left} {y}H{frame.right - EDGE}" stroke="{ink["rim"]}" stroke-width="1.5"/>']
    x, y = left, y + LINE
    for kind in SIGNS:
        if kind in kinds:
            words = say(f"red_sign_{kind}")
            dots = ' stroke-dasharray="2 5" stroke-linecap="round"' if kind == GONE else ""
            fill, rim = ink["signal"] if kind == NEW else "none", ink["signal"]
            if look["fills"]:
                rim = (ink["case"] or rim) if kind == GONE else "none"
                fill = {NEW: ink["fill0"], CHANGED: look["fills"][1 % len(look["fills"])]}.get(
                    kind, "none"
                )
            out.append(
                _swatch(x, y, fill, rim, dots)
                + text(x + 38, y + 4.5, WORDS, 400, ink["quiet"], words)
            )
            x += round(38 + width(words, WORDS) + 24)
    same = say("red_same_thin")
    if x + 38 + width(same, WORDS) > frame.right - EDGE:  # a narrow picture needs a second line
        x, y = left, y + LINE
    if look["fills"]:
        out.append(_swatch(x, y, look["fills"][2 % len(look["fills"])], "none"))
        x, same = x + 38, say("red_same")
    out.append(text(x, y + 4.5, WORDS, 400, ink["quiet"], same))
    y, room = y + LINE, frame.w - 2 * EDGE
    letters = [f"{k}: {drawing.links[key].words}" for key, k in sheet.keys.items() if k]
    many = max(1, min(3, int(room // COLUMN)))
    before = _before(found)
    for bold, lines, columns in (
        (400, letters, many),
        (400, before[:MOST] if len(before) > MOST + 1 else before, many),
        (400, [say("red_more", n=len(before) - MOST)] if len(before) > MOST + 1 else [], 1),
        (700, [*stops(found), *unsaid(found)], 1),
    ):
        wide = room / columns
        for row in (lines[n : n + columns] for n in range(0, len(lines), columns)):
            cells = [wrap(line, LABEL_SIZE, wide - 16) for line in row]
            for n, cell in enumerate(cells):
                out += [
                    text(
                        left + n * wide,
                        y + 4.5 + 18 * i,
                        LABEL_SIZE,
                        bold,
                        ink["ink"],
                        words,
                        fit=("key", wide - 10),
                    )
                    for i, words in enumerate(cell)
                ]
            y += 18 * max(map(len, cells)) + 4
    return "".join(out), y + 4 - frame.bottom
