# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Who does what in a run. There is one lane for each owner or group, and the steps go down."""

from .dress import block, second_line
from .legend import EDGE, WORDS
from .look import spread, words_on
from .mirror import as_read
from .paint import rule
from .place import LABEL_SIZE, Box
from .shapes import frame, number_on, stamp, text
from .steps import framed, rows, times_from
from .text import wrap
from .words import say, sentences, small

LANE, BOX, PAD, BETWEEN, CLOSE = 232, 204, 14, 40, 7
SAY, TEXT_LINE = 15, 18.5
HEAD_LINE, HEAD_SIZE = 20, 16
SLOWEST = ' data-slow="1"'


def lane_of(drawing, run):
    """What makes a lane of this run, and the lane of each part that does something in it."""
    return lanes_for(drawing, dict.fromkeys(row.start for row in rows(drawing, run)))


def lanes_for(drawing, doers):
    """What makes a lane, and the lane of each of these parts. The fact that every box shows is the best
    one, then another fact, then the group. It has to bring parts together somewhere in the
    drawing: an owner does that, and a sentence about each part doesn't. A part without the fact
    stands alone, and so does every part when nothing brings any together."""
    nobody = say("draw_nobody")
    facts = {id_: {f.name: f.value or nobody for f in p.facts} for id_, p in drawing.parts.items()}
    names = dict.fromkeys([drawing.show, *(name for part in doers for name in facts[part])])
    ways = [(name, {id_: facts[id_].get(name) for id_ in facts}) for name in names]
    homes = {id_: drawing.groups.get(part.group) for id_, part in drawing.parts.items()}
    ways.append(("group", {id_: home and home.name for id_, home in homes.items()}))
    for name, lanes in ways:
        known = [lane for lane in lanes.values() if lane and lane != nobody]
        most = sum(bool(lanes[part]) for part in doers) > len(doers) / 2
        if len(set(known)) == len(known) or not most:
            continue
        mine = {part: lanes[part] or drawing.parts[part].name for part in doers}
        if len(set(mine.values())) > 1:
            return name, mine
    return "part", {part: drawing.parts[part].name for part in doers}


@as_read
def paint_lanes(drawing, run, look, colours=None, id_="lanes"):
    """Draw the SVG. `colours` are CSS variables for a page, as in `paint`."""
    ink, table = colours or look["day"], rows(drawing, run)
    plain = ink
    what, lane = lane_of(drawing, run)
    names = list(dict.fromkeys(lane[row.start] for row in table))
    heads = [wrap(name, HEAD_SIZE, BOX) for name in names]
    top = max(len(lines) for lines in heads) * HEAD_LINE + 26
    left = {name: n * LANE for n, name in enumerate(names)}
    y, boxes, stacks, stack_of = top + 20, [], {}, {}
    lines_of = {**ink, "line": words_on(look["zones"][0], ink) if look["zones"] else ink["line"]}
    level = {}  # steps of one moment: side by side, or close together in the same lane
    for row, moved in zip(table, run.steps, strict=True):
        if moved.moment not in level:
            y = max([y, *(low + BETWEEN for lows in level.values() for low in lows.values())])
            level = {moved.moment: {}}
        lows = level[moved.moment]
        x = left[lane[row.start]] + (LANE - BOX) / 2
        own = plain
        if fills := spread(look):
            n = names.index(lane[row.start]) % len(fills)
            own = {**ink, "box": ink[f"fill{n}"], "ink": ink[f"word{n}"], "quiet": ink[f"hush{n}"]}
            own |= {"alarm": own["ink"], "edge": own["ink"], "case": ""}
        mine = lane[row.start]
        at = lows[mine] + CLOSE if mine in lows else y
        step, high = _step(drawing, row, names.index(lane[row.start]), x, at, look, own)
        boxes.append(step)
        lows[mine] = at + high
        stack_of[row.index] = moved.moment, mine
        stacks[moved.moment, mine] = Box(x, y, BOX, at + high - y)
    ways = dict.fromkeys((stack_of[a], stack_of[b]) for a, b in _pairs(run.steps))
    arrows = [_then(stacks[a], stacks[b], stacks.values(), look, lines_of) for a, b in ways]
    bottom, wide = max(box.y + box.h for box in stacks.values()) + 24, LANE * len(names)
    out = []
    for n, (name, lines) in enumerate(zip(names, heads, strict=True)):
        word = words_on(look["zones"][n % len(look["zones"])], ink) if look["zones"] else ink["ink"]
        if look["ground"] == "fill":
            fill = ink["zone"] if n % 2 == 0 else ink["page"]
            if look["zones"]:
                fill = look["zones"][n % len(look["zones"])]
            out.append(
                f'<rect class="lane" x="{left[name]}" y="0" width="{LANE}" height="{bottom:g}" fill="{fill}"/>'
            )
        elif n and look["ground"] != "none":
            out.append(f'<path d="M{left[name]} 0V{bottom:g}" fill="none"{rule(look, ink)}/>')
        out += [
            text(
                left[name] + (LANE - BOX) / 2,
                26 + HEAD_LINE * i,
                HEAD_SIZE,
                700,
                ink["alarm"] if name == say("draw_nobody") else word,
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
            f'<rect class="lane-frame" x="0" y="0" width="{wide}" height="{bottom:g}" fill="none" stroke="{ink["rim"]}" stroke-width="1.5"/>'
            if look["ground"] in ("fill", "line") and not look["zones"]
            else ""
        )
    )
    what = say(f"draw_{what}") if what in ("group", "part") else small(what)
    beside = [say("draw_beside")] if _beside(run) else []
    note = sentences([say("draw_lane", x=what), *beside, times_from(drawing)])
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
    return framed(drawing, run, frame, look, ink, picture, id_, bool(colours), "draw_view_lanes")


def _step(drawing, row, lane, x, y, look, ink):
    """One box: the number, the sentence, the part that does it, and the time."""
    told = wrap(row.say, SAY, BOX - 2 * PAD - 26)
    doer, to = drawing.parts[row.start].name, drawing.parts[row.end].name
    way = doer if row.start == row.end else say("a_to_b", a=doer, b=to)
    where = wrap(way, LABEL_SIZE, BOX - 2 * PAD)
    so_far = say("row_slow", x=row.so_far) if row.slowest else row.so_far
    time = [t for t in wrap(so_far, 12, BOX - 2 * PAD) if t]
    high = 2 * PAD + TEXT_LINE * (len(told) + len(where) + len(time)) + 6
    edge = ink["alarm"] if row.slowest else ink["ink"]
    card = Box(x, y, BOX, high)
    base, over = frame(card, look["corner"], ink["box"], edge, look, kind="card")
    if look["edge"] == "block":
        base = block(card, look["corner"], edge, look["shape"]) + base
    elif look["edge"] == "double":
        over = second_line(card, look["corner"], 0, ink["rim"], look["shape"])
    out = [
        f'<g class="row" data-step="{row.index}" data-lane="{lane}"{SLOWEST if row.slowest else ""}>'
        f"{base}{over}"
        f'<rect class="press" x="{x:g}" y="{y:g}" width="{BOX}" height="{high:g}" rx="{look["corner"]}" fill="none" pointer-events="all"/>'
        f"{stamp(x + PAD + 9, y + PAD + 8, 11, look, ink)}"
        + number_on(x + PAD + 9, y + PAD + 8, row.number, ink)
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
        for n, line in enumerate(told)
    ]
    at += TEXT_LINE * len(told) + 6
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


def _beside(run):
    return any(split.kind == "together" for split in run.splits)


def _pairs(steps):
    """Which step leads to which one. All ways of a split begin after the step before it, and the
    step after it begins when they meet."""
    ends, pairs = [], []
    for n, step in enumerate(steps):
        same = [i for i in range(n) if steps[i].split == step.split is not None]
        mine = [i for i in same if steps[i].way == step.way]
        if mine:
            pairs.append((mine[-1], n))
        else:
            if not same:
                ends = _last(steps[:n])
            pairs += [(i, n) for i in ends]
    return pairs


def _last(steps):
    """The steps that nothing follows yet: one, or the last one of each way."""
    if not steps:
        return []
    split, last = steps[-1].split, {}
    for n, step in enumerate(steps):
        if n == len(steps) - 1 or step.split == split is not None:
            last[step.way if split is not None else 0] = n
    return list(last.values())


def _then(a, b, boxes, look, ink):
    """The arrow to the next step. When another box stands in the way, it goes down beside the
    lane, where no box can be."""
    start, end, one, two = a.y + a.h, b.y, a.x + a.w / 2, b.x + b.w / 2
    tip = end - 11
    lanes = [box for box in boxes if start < box.y + box.h and box.y < end and box not in (a, b)]
    turn = end - BETWEEN / 2 - 3 if end - start > BETWEEN else start + (end - start) / 2 - 3
    if any(box.x == a.x for box in lanes):
        side = a.x + a.w + (LANE - BOX) / 2
        points = [(one, start), (one, start + 9), (side, start + 9), (side, turn), (two, turn)]
    elif one != two:
        points = [(one, start), (one, turn), (two, turn)]
    else:
        points = [(one, start)]
    way = _bent([*points, (two, tip)], min(look["bend"], 16))
    return (
        f'<path class="then" d="{way}" fill="none" stroke="{ink["line"]}" stroke-width="{max(1, look["line"])}"/>'
        f'<path class="then-head" d="M{two:g} {end:g}l-5.5 -11h11Z" fill="{ink["line"]}"/>'
    )


def _bent(points, bend):
    """A line through the points with round corners."""
    out = f"M{points[0][0]:g} {points[0][1]:g}"
    for before, here, after in zip(points, points[1:], points[2:], strict=False):
        long = [max(abs(p[0] - here[0]), abs(p[1] - here[1])) for p in (before, after)]
        round_ = min(bend, *(one / 2 for one in long))
        ends = [
            [here[i] + round_ * ((p[i] > here[i]) - (p[i] < here[i])) for i in (0, 1)]
            for p in (before, after)
        ]
        out += f"L{ends[0][0]:g} {ends[0][1]:g}"
        if round_:
            out += f"Q{here[0]:g} {here[1]:g} {ends[1][0]:g} {ends[1][1]:g}"
    return out + f"L{points[-1][0]:g} {points[-1][1]:g}"
