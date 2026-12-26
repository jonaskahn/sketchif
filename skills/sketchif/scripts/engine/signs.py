# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The symbols of BPMN 2.0.2, only the small set that it calls "Descriptive", and a process drawn
with them.

A tool may colour the symbols but not change their shapes. So a look gives the colours, the width of
a line and how round a corner is, and nothing else here. `flow.js` draws the same step on the page.
"""

from types import SimpleNamespace

from .dress import edge, shadow
from .flow import ALL, ASK, END, START, STEP
from .flow_place import (
    HEAD_LINE,
    HEAD_ROOM,
    HEAD_TEXT,
    SIDE,
    SIGN_ROOM,
    TASK_LINE,
    TASK_TEXT,
    WHO,
    WHO_LINE,
    WORD,
    WORD_LINE,
    sheet_of,
)
from .lanes import _bent
from .legend import EDGE, WORDS
from .look import spread, words_on
from .mirror import as_read
from .place import Box
from .rules import RULES
from .shapes import text
from .steps import framed
from .text import width, wrap
from .words import say, sentences, small

GLYPHS = RULES["glyphs"]
HEAD, MAIN_HEAD = 11, 12


@as_read
def paint_process(drawing, process, look, colours=None, id_="process"):
    """Draw the SVG. `colours` are CSS variables for a page, as in `paint`."""
    ink = colours or look["day"]
    ink = {**ink, "sign": ink["page" if spread(look) else "box"]}
    if _zoned(look):
        ink["line"] = words_on(look["zones"][0], ink)
    sheet = sheet_of(process, drawing)
    flow, out = sheet.flow, []
    out += [_lane(n, lane, sheet, look, ink) for n, lane in enumerate(sheet.lanes)]
    out += [_pool(box, sheet, look, ink) for box in sheet.pools]
    order = sorted(sheet.lines, key=lambda n: flow.arrows[n].main)
    out += [_arrow(n, sheet, look, ink) for n in order]
    out += [_symbol(id_, sheet, drawing, look, ink) for id_ in flow.nodes]
    out += [_words(key, words, sheet, look, ink) for key, words in sheet.words.items()]
    foot, low = _foot(sheet, drawing, process, look, ink)
    wide = max(sheet.wide, 420)
    frame = Box(-EDGE, -EDGE, round(wide) + 2 * EDGE, round(low) + 2 * EDGE)
    steps = [n for n in flow.nodes.values() if n.kind == STEP]
    told = SimpleNamespace(
        name=process.name,
        steps=[SimpleNamespace(number=n, say=one.say) for n, one in enumerate(steps, 1)],
    )
    picture = "".join(out) + foot
    return framed(drawing, told, frame, look, ink, picture, id_, bool(colours), "draw_view_process")


# ---------- the lanes ----------


def _zoned(look):
    """True when each lane has a colour of its own."""
    return bool(look["zones"]) and look["ground"] == "fill"


def _on_lane(n, look, ink):
    """The colours of words and signs that stand on the ground of a lane."""
    if not _zoned(look):
        return ink
    word = words_on(look["zones"][n % len(look["zones"])], ink)
    return {**ink, "ink": word, "quiet": word}


def _lane(n, lane, sheet, look, ink):
    fill = ink["page"]
    if _zoned(look):
        fill = look["zones"][n % len(look["zones"])]
    elif look["ground"] == "fill":
        fill = ink["page" if n % 2 else "zone"]
    out = f'<rect class="lane" x="0" y="{lane.y:g}" width="{sheet.wide:g}" height="{lane.h:g}" fill="{fill}"/>'
    word = _on_lane(n, look, ink)["ink"]
    lines = wrap(lane.name, HEAD_TEXT, HEAD_ROOM)
    top = lane.y + (lane.h - HEAD_LINE * len(lines)) / 2 + 14.5
    for k, line in enumerate(lines):
        said = text(SIDE, top + HEAD_LINE * k, HEAD_TEXT, 700, word, line, fit=("head", HEAD_ROOM))
        out += said.replace("<text", f'<text class="lane-name" data-lane="{n}"', 1)
    return out


def _pool(box, sheet, look, ink):
    """The frame of a pool, the line beside its names, and the lines between its lanes."""
    inner = [lane.y for lane in sheet.lanes if box.y < lane.y < box.y + box.h]
    lines = f"M{sheet.head:g} {box.y:g}V{box.y + box.h:g}"
    lines += "".join(f"M0 {y:g}H{box.w:g}" for y in inner)
    return (
        f'<path class="pool" d="{lines}" fill="none" stroke="{ink["rim"]}" stroke-width="1"/>'
        f'<rect class="pool" x="0" y="{box.y:g}" width="{box.w:g}" height="{box.h:g}" fill="none" '
        f'stroke="{ink["rim"]}" stroke-width="1.5"/>'
    )


# ---------- the symbols ----------


def _symbol(id_, sheet, drawing, look, ink):
    node, spot = sheet.flow.nodes[id_], sheet.spots[id_]
    at = " ".join(f"{run}:{','.join(map(str, steps))}" for run, steps in node.at.items())
    n = sheet.lane_of[id_]
    if node.kind == STEP:
        own, part = _tones(n, look, ink), drawing.parts[node.part]
        body = task(spot.box, look, own) + _task_words(spot, part, own)
        body += plus_box(spot.box, own, part.id) if node.inside else ""
        kept = _store(spot, drawing.parts[node.store].name, n, look, ink) if node.store else ""
        press = (
            f'<rect class="press" x="{spot.box.x:g}" y="{spot.box.y:g}" width="{spot.box.w:g}" '
            f'height="{spot.box.h:g}" rx="{round_of(look):g}" fill="none" pointer-events="all"/>'
        )
        return (
            f'{kept}<g class="row" data-part="{part.id}" data-lane="{n}" data-node="{id_}" '
            f'data-at="{at}">{body}{press}</g>'
        )
    x, y = spot.middle
    draw = {ASK: _ask, ALL: _all, START: _start, END: _end}[node.kind]
    return f'<g class="knot" data-node="{id_}">{draw(x, y, spot.box.w / 2, look, ink)}</g>'


def _tones(n, look, ink):
    """The colours of a step. A look with colours for the boxes gives each lane its own."""
    if not (fills := spread(look)):
        return ink
    n %= len(fills)
    return {**ink, "box": ink[f"fill{n}"], "ink": ink[f"word{n}"], "quiet": ink[f"hush{n}"]}


def round_of(look):
    """A step always has round corners. A look with sharp ones gets small ones."""
    return min(14, max(5, look["corner"]))


def pen_of(look):
    """The line of a step is thin, because a thick one means something else in BPMN."""
    return min(2, max(1, look["line"]))


def task(box, look, ink):
    """The box of one step."""
    c, wide = round_of(look), pen_of(look)
    under = shadow(box, c) if look["edge"] == "shadow" else ""
    line = ink["rim"] if look["edge"] in ("none", "shadow") else ink["line"]
    return (
        f'{under}<rect class="box" x="{box.x:g}" y="{box.y:g}" width="{box.w:g}" '
        f'height="{box.h:g}" rx="{c:g}" fill="{ink["box"]}" stroke="{line}" stroke-width="{wide:g}"/>'
    )


def _icon(path, x, y, colour, size):
    """A sign on a 24 by 24 grid, `size` wide, with its middle here."""
    k = size / 24
    return (
        f'<path class="does" transform="translate({x - size / 2:g} {y - size / 2:g}) scale({k:g})" '
        f'd="{path}" fill="none" stroke="{colour}" stroke-width="{1.5 / k:.3g}" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _task_words(spot, part, ink):
    box = spot.box
    who = "person" if part.mark == "person" else "work"
    out = [_icon(GLYPHS[who], box.x + 19, box.y + 19, ink["quiet"], 17)]
    high = len(spot.lines) * TASK_LINE + len(spot.who) * WHO_LINE
    x, y = box.x + SIGN_ROOM, box.y + (box.h - high) / 2
    room = box.w - SIGN_ROOM - 7
    out += [
        text(x, y + 11.5 + WHO_LINE * n, WHO, 400, ink["quiet"], line, fit=("who", room))
        for n, line in enumerate(spot.who)
    ]
    y += len(spot.who) * WHO_LINE
    out += [
        text(x, y + 13 + TASK_LINE * n, TASK_TEXT, 600, ink["ink"], line, fit=("say", room))
        for n, line in enumerate(spot.lines)
    ]
    return "".join(out)


def plus_box(box, ink, part):
    """The small (+) at the bottom of a step that holds a smaller process."""
    x, y = box.x + box.w / 2, box.y + box.h - 8
    return (
        f'<g class="holds" data-into="{part}"><rect x="{x - 7:g}" y="{y - 7:g}" width="14" height="14" '
        f'fill="{ink["box"]}" stroke="{ink["ink"]}" stroke-width="1.25"/>'
        f'<path d="M{x - 4:g} {y:g}h8M{x:g} {y - 4:g}v8" fill="none" stroke="{ink["ink"]}" stroke-width="1.5"/></g>'
    )


def _jar(box, ink):
    """A data store: a jar with the lines of its lid."""
    x, y, w, h, lid = box.x, box.y, box.w, box.h, 5
    curve = f"c0 {lid * 1.33:g} {w:g} {lid * 1.33:g} {w:g} 0"
    return (
        f'<path d="M{x:g} {y + lid:g}c0 {-lid * 1.33:g} {w:g} {-lid * 1.33:g} {w:g} 0v{h - 2 * lid:g}'
        f'c0 {lid * 1.33:g} {-w:g} {lid * 1.33:g} {-w:g} 0z" class="sym" fill="{ink["sign"]}" stroke="{ink["line"]}" '
        f'stroke-width="1.25"/><path d="M{x:g} {y + lid:g}{curve}M{x:g} {y + lid + 4:g}{curve}" '
        f'fill="none" stroke="{ink["line"]}" stroke-width="1.25"/>'
    )


def _store(spot, name, lane, look, ink):
    """What a step reads or writes, below it, with a dotted line."""
    quiet = _on_lane(lane, look, ink)["quiet"]
    box, x = spot.store, spot.store.x + spot.store.w / 2
    top, room = spot.box.y + spot.box.h, spot.box.w - SIGN_ROOM - box.w - 8
    lines = wrap(name, WHO, room)
    y = box.y + box.h / 2 - 7 * len(lines) + 10.5
    words = "".join(
        text(box.x + box.w + 8, y + 14 * n, WHO, 400, quiet, line, fit=("store", room))
        for n, line in enumerate(lines)
    )
    return (
        f'<g class="kept" data-lane="{lane}"><path d="M{x:g} {top + 2:g}V{box.y - 2:g}" fill="none" stroke="{ink["line"]}" '
        f'stroke-width="1.25" stroke-dasharray="0.1 3.4" stroke-linecap="round"/>'
        f'<path d="M{x - 4:g} {box.y - 6:g}l4 5l4 -5" fill="none" stroke="{ink["line"]}" stroke-width="1.25"/>'
        f"{_jar(box, ink)}{words}</g>"
    )


def _diamond(x, y, r, look, ink):
    return (
        f'<path d="M{x - r:g} {y:g}L{x:g} {y - r:g}L{x + r:g} {y:g}L{x:g} {y + r:g}Z" class="sym" fill="{ink["sign"]}" '
        f'stroke="{ink["ink"]}" stroke-width="{pen_of(look):g}" stroke-linejoin="round"/>'
    )


def _ask(x, y, r, look, ink):
    cross = f"M{x - 6.5:g} {y - 8:g}l13 16M{x + 6.5:g} {y - 8:g}l-13 16"
    return _diamond(x, y, r, look, ink) + _strong(cross, ink)


def _all(x, y, r, look, ink):
    return _diamond(x, y, r, look, ink) + _strong(f"M{x - 10:g} {y:g}h20M{x:g} {y - 10:g}v20", ink)


def _strong(way, ink):
    return f'<path d="{way}" fill="none" stroke="{ink["ink"]}" stroke-width="3"/>'


def _start(x, y, r, look, ink):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r - 1:g}" class="sym" fill="{ink["sign"]}" stroke="{ink["ink"]}" stroke-width="1.25"/>'


def _end(x, y, r, look, ink):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r - 2:g}" class="sym" fill="{ink["sign"]}" stroke="{ink["ink"]}" stroke-width="4"/>'


# ---------- the arrows and the words ----------


def _arrow(n, sheet, look, ink):
    """A thick or a thin arrow. To another pool it's a message: dashed, from a small circle to an
    open head."""
    arrow, line = sheet.flow.arrows[n], sheet.lines[n]
    pools = [sheet.lanes[sheet.lane_of[id_]].pool for id_ in (arrow.start, arrow.end)]
    message = pools[0] != pools[1]
    way, head = arrow_ways(line, look, arrow.main)
    colour = ink["signal"] if arrow.main else ink["line"]
    wide = arrow_wide(look, arrow.main)
    dash = ' stroke-dasharray="6 5"' if message else ""
    fill = ink["page"] if message else colour
    (x, y), (a, b) = line[:2]
    x, y = x + 4 * ((a > x) - (a < x)), y + 4 * ((b > y) - (b < y))
    dot = f'<circle cx="{x:g}" cy="{y:g}" r="3.5" fill="{ink["page"]}" stroke="{colour}" stroke-width="1.25"/>'
    points = " ".join(f"{a:g},{b:g}" for a, b in line)
    return (
        f'<g class="way{" first" if arrow.main else ""}{" message" if message else ""}" data-n="{n}" '
        f'data-from="{arrow.start}" data-to="{arrow.end}" data-runs="{" ".join(arrow.runs)}" data-way="{points}">'
        f'{edge(way, colour, wide, ink, dash)}<path class="line" d="{way}" fill="none" stroke="{colour}" '
        f'stroke-width="{wide:g}"{dash}/><path class="head" d="{head}" fill="{fill}" stroke="{colour}" '
        f'stroke-width="1.25" stroke-linejoin="round"/>{dot if message else ""}</g>'
    )


def arrow_wide(look, main):
    return max(1, look["line"]) * 1.5 if main else max(1, look["line"] * 0.875)


def arrow_ways(line, look, main):
    """The line with the bend of the look, and the head at its end."""
    far = (MAIN_HEAD if main else HEAD) * look["head"]
    (a, b), (x, y) = line[-2], line[-1]
    dx, dy = (a > x) - (a < x), (b > y) - (b < y)
    neck = (x + far * dx, y + far * dy)
    half = far * 0.48
    head = (
        f"M{x:g} {y:g}L{neck[0] + half * dy:g} {neck[1] + half * dx:g}"
        f"L{neck[0] - half * dy:g} {neck[1] - half * dx:g}Z"
    )
    return _bent([*line[:-1], neck], min(look["bend"], 12)), head


def _words(key, words, sheet, look, ink):
    """A question, the name of a way, or what the symbols can't say."""
    box, kind, lane = words.box, key[1], sheet.lane_of[key[0]]
    ink = _on_lane(lane, look, ink)
    x = {"start": box.x, "middle": box.x + box.w / 2, "end": box.x + box.w}[words.anchor]
    ask = kind == ASK
    out = [
        text(
            x,
            box.y + 12 + WORD_LINE * n,
            WORD,
            700 if ask else 400,
            ink["ink" if ask or kind == END else "quiet"],
            line,
            words.anchor,
            fit=("asked" if ask else "way", box.w + 6),
        )
        for n, line in enumerate(words.lines)
    ]
    return f'<g class="said{" strong" if ask or kind == END else ""}" data-lane="{lane}" data-of="{key[0]} {kind}">{"".join(out)}</g>'


# ---------- below the drawing ----------


def _foot(sheet, drawing, process, look, ink):
    """What the symbols mean, for people who don't know them, and what a lane is: (svg, height)."""
    room = max(sheet.wide, 420)
    x, y, out = 0, sheet.high + 34, []
    for draw, wide, words in _signs(sheet, drawing, process, look, ink):
        long = wide + 9 + width(words, WORDS)
        if x and x + long > room:
            x, y = 0, y + 32
        out.append(
            draw(x, y)
            + text(
                x + wide + 9, y + 4.5, WORDS, 400, ink["quiet"], words, fit=("sign", long - wide)
            )
        )
        x += round(long + 26)
    y += 34
    what = say(f"draw_{sheet.what}") if sheet.what in ("group", "part") else small(sheet.what)
    note = sentences([say("draw_lane", x=what), say("flow_bpmn")])
    lines = wrap(note, WORDS, room)
    out += [
        text(0, y + 18 * n, WORDS, 400, ink["quiet"], line, fit=("note", room))
        for n, line in enumerate(lines)
    ]
    return f'<g class="key">{"".join(out)}</g>', y + 18 * (len(lines) - 1) + 6


def _signs(sheet, drawing, process, look, ink):
    """Only the symbols that this process has: (how to draw it, its width, its words)."""
    nodes = sheet.flow.nodes.values()
    kinds = {node.kind for node in nodes}
    steps = [node for node in nodes if node.kind == STEP]
    people = {drawing.parts[node.part].mark == "person" for node in steps}
    pen = f'stroke="{ink["signal"]}" stroke-width="{arrow_wide(look, True):g}"'
    yield (
        lambda x, y: f'<path class="first" d="M{x:g} {y:g}h28" fill="none" {pen}/>',
        28,
        drawing.runs[process.runs[0]].name,
    )
    for there, name, key in ((True, "person", "flow_person"), (False, "work", "flow_work")):
        if there in people:
            yield (
                lambda x, y, name=name: _icon(GLYPHS[name], x + 9, y, ink["quiet"], 18),
                18,
                say(key),
            )
    for kind, draw, key in ((ASK, _ask, "flow_ask"), (ALL, _all, "flow_all")):
        if kind in kinds:
            yield (
                lambda x, y, draw=draw: (
                    f'<g transform="translate({x + 11:g} {y:g}) scale(0.44)">'
                    f"{draw(0, 0, 25, {**look, 'line': 2}, ink)}</g>"
                ),
                22,
                say(key),
            )
    if any(node.inside for node in steps):
        yield (
            lambda x, y: plus_box(Box(x, y - 6, 14, 14), ink, "").replace(
                ' class="holds" data-into=""', ""
            ),
            14,
            say("draw_holds"),
        )
    if any(node.store for node in steps):
        yield (
            lambda x, y: f'<g class="jar">{_jar(Box(x, y - 9, 22, 18), ink)}</g>',
            22,
            say("draw_is_store"),
        )
    if len(sheet.pools) > 1:
        yield lambda x, y: _message(x, y, ink), 34, say("flow_message")


def _message(x, y, ink):
    return (
        f'<path d="M{x + 3:g} {y:g}h22" fill="none" stroke="{ink["line"]}" stroke-width="1.5" stroke-dasharray="6 5"/>'
        f'<circle cx="{x + 3:g}" cy="{y:g}" r="3" fill="{ink["page"]}" stroke="{ink["line"]}"/>'
        f'<path d="M{x + 34:g} {y:g}l-10 -5v10Z" fill="{ink["page"]}" stroke="{ink["line"]}" stroke-width="1.25"/>'
    )
