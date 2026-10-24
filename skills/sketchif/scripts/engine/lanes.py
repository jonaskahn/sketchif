# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Who does what in a run. There is one lane for each owner or group, and the steps go down."""

from .dress import block, second_line
from .legend import EDGE, WORDS
from .look import words_on
from .paint import rule
from .place import LABEL_SIZE, Box
from .shapes import frame, stamp, text
from .steps import framed, rows, times_from
from .text import wrap

LANE, BOX, PAD, BETWEEN = 232, 204, 14, 40
SAY, TEXT_LINE = 15, 18.5
HEAD_LINE, HEAD_SIZE = 20, 16
NOBODY = "Not known"
SLOWEST = ' data-slow="1"'


def lane_of(drawing, run):
    """What makes a lane, and the lane of each part. The fact that every box shows is the best
    one, then another fact, then the group. It has to bring parts together somewhere in the
    drawing: an owner does that, and a sentence about each part doesn't. A part without the fact
    stands alone, and so does every part when nothing brings any together."""
    doers = dict.fromkeys(row.start for row in rows(drawing, run))
    facts = {id_: {f.name: f.value or NOBODY for f in p.facts} for id_, p in drawing.parts.items()}
    names = dict.fromkeys([drawing.show, *(name for part in doers for name in facts[part])])
    ways = [(name, {id_: facts[id_].get(name) for id_ in facts}) for name in names]
    homes = {id_: drawing.groups.get(part.group) for id_, part in drawing.parts.items()}
    ways.append(("group", {id_: home and home.name for id_, home in homes.items()}))
    for name, lanes in ways:
        known = [lane for lane in lanes.values() if lane and lane != NOBODY]
        most = sum(bool(lanes[part]) for part in doers) > len(doers) / 2
        if len(set(known)) == len(known) or not most:
            continue
        mine = {part: lanes[part] or drawing.parts[part].name for part in doers}
        if len(set(mine.values())) > 1:
            return name, mine
    return "part", {part: drawing.parts[part].name for part in doers}


def paint_lanes(drawing, run, look, colours=None, id_="lanes"):
    """Draw the SVG. `colours` are CSS variables for a page, as in `paint`."""
    ink, table = colours or look["day"], rows(drawing, run)
    plain = ink
    what, lane = lane_of(drawing, run)
    names = list(dict.fromkeys(lane[row.start] for row in table))
    heads = [wrap(name, HEAD_SIZE, BOX) for name in names]
    top = max(len(lines) for lines in heads) * HEAD_LINE + 26
    left = {name: n * LANE for n, name in enumerate(names)}
    y, boxes, arrows, before = top + 20, [], [], None
    for row in table:
        x = left[lane[row.start]] + (LANE - BOX) / 2
        own = plain
        if look["fills"]:
            n = names.index(lane[row.start]) % len(look["fills"])
            own = {**ink, "box": ink[f"fill{n}"], "ink": ink[f"word{n}"], "quiet": ink[f"hush{n}"]}
            own |= {"alarm": own["ink"], "edge": own["ink"], "case": ""}
        step, high = _step(drawing, row, names.index(lane[row.start]), x, y, look, own)
        middle = x + BOX / 2
        if before:
            ways = words_on(look["zones"][0], ink) if look["zones"] else ink["line"]
            arrows.append(_then(*before, middle, y, look, {**ink, "line": ways}))
        boxes.append(step)
        before = middle, y + high
        y += high + BETWEEN
    bottom, wide = y - BETWEEN + 24, LANE * len(names)
    out = []
    for n, (name, lines) in enumerate(zip(names, heads, strict=True)):
        word = words_on(look["zones"][n % len(look["zones"])], ink) if look["zones"] else ink["ink"]
        if look["ground"] == "fill":
            fill = ink["zone"] if n % 2 == 0 else ink["page"]
            if look["zones"]:
                fill = look["zones"][n % len(look["zones"])]
            out.append(
                f'<rect class="lane" x="{left[name]}" y="0" width="{LANE}" height="{bottom}" fill="{fill}"/>'
            )
        elif n and look["ground"] != "none":
            out.append(f'<path d="M{left[name]} 0V{bottom}" fill="none"{rule(look, ink)}/>')
        out += [
            text(
                left[name] + (LANE - BOX) / 2,
                26 + HEAD_LINE * i,
                HEAD_SIZE,
                700,
                ink["alarm"] if name == NOBODY else word,
                line,
                fit=("head", LANE - 20),
            ).replace("<text", f'<text class="lane-name" data-lane="{n}"', 1)
            for i, line in enumerate(lines)
        ]
    out.append(
        (
            f'<path class="lane-top" d="M0 {top}H{wide}" stroke="{ink["rim"]}" stroke-width="1.5"/>'
            if not look["zones"]
            else ""
        )
        + (
            f'<rect class="lane-frame" x="0" y="0" width="{wide}" height="{bottom}" fill="none" stroke="{ink["rim"]}" stroke-width="1.5"/>'
            if look["ground"] in ("fill", "line") and not look["zones"]
            else ""
        )
    )
    note = f"One lane for each {what.lower()}. {times_from(drawing)}".strip()
    lines = wrap(note, WORDS, max(wide, 300))
    out += [
        text(
            0,
            bottom + 30 + TEXT_LINE * n,
            WORDS,
            400,
            ink["quiet"],
            line,
            fit=("note", max(wide, 300)),
        )
        for n, line in enumerate(lines)
    ]
    frame = Box(
        -EDGE,
        -EDGE,
        max(wide, 420) + 2 * EDGE,
        bottom + 24 + TEXT_LINE * len(lines) + 2 * EDGE,
    )
    picture = "".join([*out, *arrows, *boxes])
    return framed(drawing, run, frame, look, ink, picture, id_, bool(colours), "who does what")


def _step(drawing, row, lane, x, y, look, ink):
    """One box: the number, the sentence, the part that does it, and the time."""
    say = wrap(row.say, SAY, BOX - 2 * PAD - 26)
    doer, to = drawing.parts[row.start].name, drawing.parts[row.end].name
    where = wrap(doer if row.start == row.end else f"{doer} to {to}", LABEL_SIZE, BOX - 2 * PAD)
    time = [
        t for t in wrap(("slowest: " if row.slowest else "") + row.so_far, 12, BOX - 2 * PAD) if t
    ]
    high = 2 * PAD + TEXT_LINE * (len(say) + len(where) + len(time)) + 6
    edge = ink["alarm"] if row.slowest else ink["ink"]
    card = Box(x, y, BOX, high)
    base, over = frame(card, look["corner"], ink["box"], edge, look, kind="card")
    if look["edge"] == "block":
        base = block(card, look["corner"], edge, look["shape"]) + base
    elif look["edge"] == "double":
        over = second_line(card, look["corner"], 0, ink["rim"], look["shape"])
    out = [
        f'<g class="row" data-step="{row.number - 1}" data-lane="{lane}"{SLOWEST if row.slowest else ""}>'
        f"{base}{over}"
        f'<rect class="press" x="{x:g}" y="{y}" width="{BOX}" height="{high}" rx="{look["corner"]}" fill="none" pointer-events="all"/>'
        f"{stamp(x + PAD + 9, y + PAD + 8, 11, look, ink)}"
        + text(x + PAD + 9, y + PAD + 12.3, 12, 700, ink["on"], row.number, "middle")
    ]
    at = y + PAD + 12.5
    out += [
        text(
            x + PAD + 26,
            at + TEXT_LINE * n,
            SAY,
            600,
            ink["ink"],
            line,
            fit=("say", BOX - PAD - 34),
        )
        for n, line in enumerate(say)
    ]
    at += TEXT_LINE * len(say) + 6
    out += [
        text(
            x + PAD,
            at + TEXT_LINE * n,
            LABEL_SIZE,
            400,
            ink["quiet"],
            line,
            fit=("where", BOX - PAD - 8),
        )
        for n, line in enumerate(where)
    ]
    at += TEXT_LINE * len(where)
    out += [
        text(
            x + PAD,
            at + TEXT_LINE * n,
            12,
            600 if row.slowest else 400,
            edge if row.slowest else ink["quiet"],
            line,
            fit=("time", BOX - PAD - 8),
        )
        for n, line in enumerate(time)
    ]
    return "".join(out) + "</g>", high


def _then(a, start, b, end, look, ink):
    """The arrow to the next step. Every row is free, so no arrow can cross another one."""
    turn, tip = start + (end - start) / 2 - 3, end - 11
    way = f"M{a:g} {start}V{end - 11}"
    if a != b:
        side, round_ = (1 if b > a else -1), min(look["bend"], abs(b - a) / 2, 16)
        way = (
            f"M{a:g} {start}V{turn - round_:g}Q{a:g} {turn:g} {a + side * round_:g} {turn:g}"
            f"H{b - side * round_:g}Q{b:g} {turn:g} {b:g} {turn + round_:g}V{tip}"
        )
    return (
        f'<path class="then" d="{way}" fill="none" stroke="{ink["line"]}" stroke-width="{max(1, look["line"])}"/>'
        f'<path class="then-head" d="M{b:g} {end}l-5.5 -11h11Z" fill="{ink["line"]}"/>'
    )
