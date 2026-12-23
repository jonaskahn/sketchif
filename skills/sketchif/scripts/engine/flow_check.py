# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Checks on a finished process. They measure the drawing again, as `check.py` does with the map,
and trust neither the places nor the ways."""

from itertools import combinations, pairwise

from .flow import ALL, ASK, MOST_WAYS, STEP
from .flow_place import SIGN_ROOM, TASK_TEXT, WHO, WORD, sheet_of
from .runs import touches
from .text import width
from .words import listed, say, speaking

NEAR = 0.01  # places are no whole numbers here


def flow_problems(drawing, processes):
    """What is wrong in the finished processes and must be fixed."""
    return [
        f"{process.name}: {line}"
        for process in processes.values()
        for line in sheet_problems(sheet_of(process, drawing), drawing)
    ]


def sheet_problems(sheet, drawing):
    """What is wrong in one finished process: one plain sentence for each thing."""
    names = {id_: _name(node) for id_, node in sheet.flow.nodes.items()}
    boxes = {f"{names[id_]} ({id_})": spot.box for id_, spot in sheet.spots.items()}
    boxes |= {
        f"the store of {names[id_]} ({id_})": spot.store
        for id_, spot in sheet.spots.items()
        if spot.store
    }
    kinds = [sheet.flow.nodes[id_].kind for id_ in sheet.spots]
    diamonds = {name for name, kind in zip(boxes, kinds, strict=False) if kind in (ASK, ALL)}
    words = {
        f'the words "{" ".join(one.lines)}" at {names[key[0]]} ({key[1]})': one.box
        for key, one in sheet.words.items()
    }
    return [
        *_steps(sheet, drawing),
        *_ways(sheet, names),
        *_boxes({**boxes, **words}, diamonds),
        *_lanes(sheet, names),
        *_lines(sheet, names, {**boxes, **words}),
        *_texts(sheet, names, drawing.language),
    ]


def _name(node):
    return f'"{node.say}"' if node.say else f"the {node.kind}"


def _steps(sheet, drawing):
    """Every step of every run is there once."""
    there = {}
    for node in sheet.flow.nodes.values():
        for run, steps in node.at.items():
            there.setdefault(run, []).extend(steps)
    return [
        f"not every step of {drawing.runs[run].name} is there once."
        for run in {run for arrow in sheet.flow.arrows for run in arrow.runs}
        if sorted(there.get(run, ())) != list(range(len(drawing.runs[run].steps)))
    ]


def _ways(sheet, names):
    """More ways than people can read at one question."""
    for id_, node in sheet.flow.nodes.items():
        ways = [arrow for arrow in sheet.flow.arrows if arrow.start == id_]
        if node.kind == ASK and len(ways) > MOST_WAYS:
            yield (
                f"{len(ways)} ways begin at {names[id_]}, and {MOST_WAYS} is the most. "
                "Ask two questions, one after the other."
            )


def _boxes(boxes, diamonds):
    return [
        f"{a} covers {b}."
        for (a, one), (b, two) in combinations(boxes.items(), 2)
        if one.grow(-NEAR).hits(two)
        and not (a in diamonds and _beside(one, two))
        and not (b in diamonds and _beside(two, one))
    ]


def _beside(diamond, box):
    """True when a box is in the square around a diamond, and still outside of the diamond."""
    x, y = diamond.middle
    near = min(max(x, box.x), box.right), min(max(y, box.y), box.bottom)
    return abs(near[0] - x) + abs(near[1] - y) >= diamond.w / 2 - NEAR


def _lanes(sheet, names):
    for id_, spot in sheet.spots.items():
        lane = sheet.lanes[sheet.lane_of[id_]]
        low = max(box.bottom for box in (spot.box, spot.store) if box)
        if spot.box.y < lane.y or low > lane.y + lane.h or spot.box.x < sheet.head:
            yield f"{names[id_]} leaves its lane."


def _lines(sheet, names, boxes):
    arrows = sheet.flow.arrows
    said = [f"from {names[arrow.start]} to {names[arrow.end]}" for arrow in arrows]
    found = [
        f"no way found for the arrow {said[n]}." for n in range(len(arrows)) if n not in sheet.lines
    ]
    pieces = {n: list(pairwise(line)) for n, line in sheet.lines.items()}
    for n, line in sheet.lines.items():
        for id_, point in ((arrows[n].start, line[0]), (arrows[n].end, line[-1])):
            if not _touches(sheet.flow.nodes[id_], sheet.spots[id_].box, point):
                found.append(f"the arrow {said[n]} doesn't touch {names[id_]}.")
        own = [f"({id_})" for id_ in (arrows[n].start, arrows[n].end)]
        for name, box in boxes.items():
            # In the square around a diamond, its own arrow is still outside of the diamond.
            mine = pieces[n][1:-1] if any(name.endswith(end) for end in own) else pieces[n]
            if any(_enters(box, a, b) for a, b in mine):
                found.append(f"the arrow {said[n]} goes through {name}.")
    for one, two in combinations(pieces, 2):
        if any(_share(a, b) for a in pieces[one] for b in pieces[two]):
            found.append(f"the arrows {said[one]} and {said[two]} share a piece of line.")
    return found


def _touches(node, box, point):
    """True when this point is on the edge of the symbol: a box, a diamond or a circle."""
    x, y = abs(point[0] - box.x - box.w / 2), abs(point[1] - box.y - box.h / 2)
    if node.kind == STEP:
        on, inside = abs(x - box.w / 2) < NEAR, abs(y - box.h / 2) < NEAR
        return (on and y < box.h / 2) or (inside and x < box.w / 2)
    return abs(x + y - box.w / 2) < NEAR


def _enters(box, a, b):
    return (
        max(a[0], b[0]) > box.x + NEAR
        and min(a[0], b[0]) < box.right - NEAR
        and max(a[1], b[1]) > box.y + NEAR
        and min(a[1], b[1]) < box.bottom - NEAR
    )


def _share(one, two):
    """True when two pieces lie on each other, or when one of them ends on the other."""
    for axis in (0, 1):
        across = 1 - axis
        flat = [abs(piece[0][axis] - piece[1][axis]) < NEAR for piece in (one, two)]
        if all(flat) and abs(one[0][axis] - two[0][axis]) < NEAR:
            low = max(min(one[0][across], one[1][across]), min(two[0][across], two[1][across]))
            high = min(max(one[0][across], one[1][across]), max(two[0][across], two[1][across]))
            return high >= low - NEAR
    ends = [(point, two) for point in one] + [(point, one) for point in two]
    return any(_on(point, piece) for point, piece in ends)


def _on(point, piece):
    (x, y), ((a, b), (c, d)) = point, piece
    return min(a, c) - NEAR < x < max(a, c) + NEAR and min(b, d) - NEAR < y < max(b, d) + NEAR


def _texts(sheet, names, language):
    """No words are wider or higher than their room."""
    with speaking(language):
        return list(_too_big(sheet, names))


def _too_big(sheet, names):
    for id_, spot in sheet.spots.items():
        if sheet.flow.nodes[id_].kind != STEP:
            continue
        room = spot.box.w - SIGN_ROOM
        wide = [width(line, TASK_TEXT) for line in spot.lines]
        wide += [width(line, WHO) for line in spot.who]
        if max(wide) > room or 17 * len(spot.lines) + 16 * len(spot.who) > spot.box.h:
            yield f"the text of {names[id_]} is bigger than its box."
    for one in sheet.words.values():
        if any(width(line, WORD) > one.box.w + NEAR for line in one.lines):
            yield f'the words "{" ".join(one.lines)}" are wider than their room.'


# ---------- what isn't known, and what changed ----------


def flow_notes(drawing, processes):
    """What a process doesn't say yet, and what the small set of symbols can't say."""
    found = []
    for process in processes.values():
        flow, name = sheet_of(process, drawing).flow, process.name
        if process.strange:
            found.append(
                f"{name}: The script doesn't know these fields, so they do nothing: "
                f"{', '.join(process.strange)}."
            )
        for node in flow.nodes.values():
            if node.kind == ASK and not node.say:
                ways = [arrow.name for arrow in flow.arrows if arrow.start == node.id]
                found.append(
                    f"{name}: nobody said what is asked at {drawing.parts[node.part].name}, "
                    f'where the ways part: {"; ".join(ways)}. Write it into "asks".'
                )
        found += [
            f'{name}: "asks" has a question for "{key}", but the runs don\'t part there.'
            for key in process.asks
            if key not in flow.asked
        ]
        if any(split.wait == "first" for run in process.runs for split in drawing.runs[run].splits):
            found.append(
                f"{name}: the basic symbols of BPMN have none for ways where the first one is "
                "enough. So the drawing says it in words."
            )
        found += _strangers(flow, drawing, name)
        found += _silent(process, flow, drawing, name)
    return found


def _silent(process, flow, drawing, name):
    """Someone outside who only gets something has no step, and so no frame in the drawing."""
    steps = [step for run in process.runs for step in drawing.runs[run].steps]
    met = {id_ for step in steps for id_ in touches(step, drawing)}
    drawn = {node.part for node in flow.nodes.values()}
    return [
        f"{name}: {part.name} does no step, so the drawing leaves it out. "
        "Write what it does, if people should see it."
        for part in drawing.parts.values()
        if part.outside and part.id in met - drawn
    ]


def _strangers(flow, drawing, name):
    """An arrow between two pools is a message, and a message goes from one step to another."""
    for arrow in flow.arrows:
        ends = [flow.nodes[id_] for id_ in (arrow.start, arrow.end)]
        away = [drawing.parts[node.part].outside for node in ends]
        apart = any(away) and ends[0].part != ends[1].part
        if apart and any(node.kind != STEP for node in ends):
            here, there = (drawing.parts[node.part].name for node in ends)
            yield (
                f"{name}: a message goes from {here} to {there} without a step at each end. "
                "Say who sends it and who reads it."
            )


def flow_differs(old, new):
    """What changed in a process, in short lines."""
    out = []
    if old.name != new.name:
        out.append(say("diff_before", x=say("quoted", x=old.name)))
    if old.runs != new.runs:
        out.append(say("diff_runs", a=listed(old.runs), b=listed(new.runs)))
    for key in dict.fromkeys([*old.asks, *new.asks]):
        a, b = (one.asks.get(key) for one in (old, new))
        if a != b:
            said = [say("quoted", x=one.question) if one else say("diff_none") for one in (a, b)]
            other = say("diff_ways") if said[0] == said[1] else said[1]
            out.append(say("diff_was", x=say("diff_question", x=key), a=said[0], b=other))
    return out
