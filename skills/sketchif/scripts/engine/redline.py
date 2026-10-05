# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Two versions on one sheet. What is new, gone or changed is red, and the rest is pale."""

import copy
from collections import Counter
from html import escape

from .check import problems
from .compare import CHANGED, GONE, NEW, say, stops
from .compose import compose
from .legend import EDGE, LINE, WORDS, title
from .model import build
from .paint import Ground, draw_group, draw_label, draw_link, draw_part
from .place import LABEL_SIZE, SIZES, Box
from .shapes import text
from .text import width, wrap

PALE, FADED = 0.4, 0.55
SIGNS = {NEW: "new", GONE: "taken out", CHANGED: "changed"}


def together(found, tall=False):
    """One drawing with the parts of both versions, and its sheet. Boxes keep their places when
    the versions have them, and a part that is gone stands where it was, if that is still free."""
    before, after = found.before.source, found.after.source
    data = copy.deepcopy(after)
    data["runs"], data["shape"] = {}, "tall" if tall else data.get("shape", "wide")
    for table in ("groups", "parts", "links"):
        data[table] = {**(data.get(table) or {})}
        for id_, one in (before.get(table) or {}).items():
            data[table].setdefault(id_, copy.deepcopy(one))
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


def redline(found, drawing, sheet, look, time="day"):
    """Draw the SVG."""
    ink, frame = look[time], sheet.frame
    ground = Ground(drawing, sheet, ink)
    counts = Counter(one.kind for table in (found.parts, found.links) for one in table.values())
    drawing.question = "What changed: " + (
        ", ".join(f"{counts[kind]} {kind}" for kind in SIGNS if counts[kind]) or "nothing"
    )
    red, line = {**ink, "line": ink["signal"]}, look["line"]
    plain, thick = (ink["line"], line * 0.875, 9), (ink["signal"], line * 1.5, 11)
    links = sorted(sheet.lines, key=lambda key: key in found.links)
    head, above = title(drawing, frame.x, frame.y, frame.w, ink)
    foot, below = _legend(found, drawing, sheet, look, ink)
    full = Box(frame.x, frame.y - above, frame.w, frame.h + above + below)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{full.x} {full.y} {full.w} {full.h}" '
        f'width="{full.w}" height="{full.h}" role="img" aria-labelledby="t d" '
        f'font-family="{escape(look["font"])}"><title id="t">{escape(drawing.title)}</title>'
        f'<desc id="d">{escape(" ".join(say(found)))}</desc>'
        f'<rect x="{full.x}" y="{full.y}" width="{full.w}" height="{full.h}" fill="{ink["page"]}"/>'
        f"{head}{foot}",
    ]
    out += [draw_group(drawing.groups[k], b, look, ink, ground) for k, b in sheet.borders.items()]
    for key in links:
        change = found.links.get(key)
        one = draw_link(
            drawing.links[key], sheet.lines[key], thick if change else plain, ground, False
        )
        if change and change.kind == GONE:
            one = one.replace(' stroke-dasharray="7 5"', "").replace(
                'class="line"', 'class="line" stroke-dasharray="2 6" stroke-linecap="round"'
            )
        out.append(_faded(one, 1 if change else PALE))
    for key, box in sheet.labels.items():
        change = found.links.get(key)
        words = red if change else {**ink, "ink": ink["quiet"]}
        out.append(draw_label(drawing.links[key], box, words, ground, sheet.keys.get(key), ()))
        if change and change.kind == GONE:
            out.append(_stroke(f"M{box.x + 4} {box.y + box.h / 2:g}H{box.right - 4}", ink, 1.5))
    for id_, box in sheet.boxes.items():
        change = found.parts.get(id_)
        one = draw_part(drawing, drawing.parts[id_], box, look, ink, ground, None)
        kind = change and change.kind
        out.append(_faded(one, PALE if not kind else FADED if kind == GONE else 1))
        if kind:
            out.append(_frame(box, kind, _old_name(change), ink))
    return "".join(out) + "</svg>"


def _faded(one, how_much):
    return one if how_much == 1 else f'<g opacity="{how_much}">{one}</g>'


def _stroke(way, ink, wide, dash=""):
    return f'<path d="{way}" fill="none" stroke="{ink["signal"]}" stroke-width="{wide}"{dash}/>'


def _old_name(change):
    """The tag of a renamed part tells its old name, because people look for that one."""
    old = next((w for w in change.what if w.startswith('name was "')), "")
    return f"was {old[10:].split(chr(34))[0]}" if old else change.kind


def _frame(box, kind, tag, ink):
    x, y, w, h = box.x - 5, box.y - 5, box.w + 10, box.h + 10
    dots = ' stroke-dasharray="2 7" stroke-linecap="round"' if kind == GONE else ""
    out = [
        f'<rect class="{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="none" '
        f'stroke="{ink["signal"]}" stroke-width="3"{dots}/>'
    ]
    if kind == GONE:
        out.append(_stroke(f"M{box.x + 6} {box.bottom - 6}L{box.right - 6} {box.y + 6}", ink, 2))
    long = min(width(tag, 12) + 18, box.w)
    out.append(
        f'<rect x="{box.x + 10}" y="{y - 9}" width="{long:g}" height="19" rx="9.5" '
        f'fill="{ink["signal"]}"/>' + text(box.x + 19, y + 5, 12, 700, ink["on"], tag)
    )
    return "".join(out)


def _legend(found, drawing, sheet, look, ink):
    """What the red signs mean, and the old and new words of everything that changed."""
    frame, kinds = sheet.frame, {one.kind for one in (*found.parts.values(), *found.links.values())}
    left, y = frame.x + EDGE, frame.bottom
    out = [f'<path d="M{left} {y}H{frame.right - EDGE}" stroke="{ink["rim"]}" stroke-width="1.5"/>']
    x, y = left, y + LINE
    for kind, words in SIGNS.items():
        if kind in kinds:
            dots = ' stroke-dasharray="2 5" stroke-linecap="round"' if kind == GONE else ""
            fill = ink["signal"] if kind == NEW else "none"
            out.append(
                f'<rect x="{x}" y="{y - 9}" width="28" height="18" rx="6" fill="{fill}" '
                f'stroke="{ink["signal"]}" stroke-width="2.5"{dots}/>'
                + text(x + 38, y + 4.5, WORDS, 400, ink["quiet"], words)
            )
            x += round(38 + width(words, WORDS) + 24)
    out.append(text(x, y + 4.5, WORDS, 400, ink["quiet"], "Pale: the same as before"))
    y, room = y + LINE, frame.w - 2 * EDGE
    letters = [f"{k}: {drawing.links[key].name}" for key, k in sheet.keys.items() if k]
    changed = [line for line in say(found) if not line.startswith(("New:", "Gone:"))]
    for bold, lines in ((400, [*letters, *changed]), (700, stops(found))):
        for words in (words for line in lines for words in wrap(line, LABEL_SIZE, room)):
            out.append(text(left, y + 4.5, LABEL_SIZE, bold, ink["ink"], words))
            y += 20
    return "".join(out), y + 4 - frame.bottom
