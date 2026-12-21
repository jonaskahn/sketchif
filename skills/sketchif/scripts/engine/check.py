# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Checks on the finished drawing. They measure the result again, whoever made it."""

from itertools import combinations, pairwise

from .causes import sign_box
from .look import full_look, has_look, letters_of, looks_problems, with_moves
from .measure import crossings
from .mirror import across
from .more import facts
from .more import notes as more_notes
from .more import problems as more_problems
from .more import unknown as unread
from .place import FACT_SIZE, KIND_SIZE, MARK_ROOM, NAME_SIZE, PAD, part_fact, part_text, title_box
from .rules import RULES
from .runs import begins, fates, main_run, numbers, open_questions, touches
from .shapes import mark_boxes
from .taste import look_notes
from .text import width
from .words import in_its_words, is_rtl

MANY = 5  # with fewer arrows, all of them may be the way


def problems(drawing, sheet):
    """What is wrong and must be fixed before anyone sees the drawing."""
    return [
        *_boxes(drawing, sheet),
        *_lines(drawing, sheet),
        *_labels(drawing, sheet),
        *_titles(drawing, sheet),
        *(looks_problems(drawing) if has_look(drawing.look) else ()),
        *_same_letters(drawing),
        *more_problems(drawing),
    ]


def _same_letters(drawing):
    """Two products that people can't tell apart. One that shows its logo has no letters."""
    owner, found = {}, []
    icons = drawing.look.get("icons") or {}
    for name in dict.fromkeys(p.icon for p in drawing.parts.values()):
        if isinstance(icons.get(name), dict) and "copy" not in icons[name]:
            letters = letters_of(name, icons[name])
            if letters in owner:
                found.append(f'"{owner[letters]}" and "{name}" both show {letters}. Change one.')
            owner[letters] = name
    return found


def notes(drawing, sheet):
    """What the drawing doesn't know yet, and what is hard to read. Nothing here is an error."""
    found = []
    if fields := unread(drawing.source):
        found.append(f"The script doesn't know these fields, so they do nothing: {_short(fields)}.")
    if crossed := len(crossings(sheet.lines)):
        found.append(
            "One arrow crosses another." if crossed == 1 else f"Arrows cross in {crossed} places."
        )
    if sheet.keys:
        moved = [drawing.links[key].words or key for key in sheet.keys]
        found.append(f"Too long for their arrow, so they stand below: {_short(moved)}.")
    if drawing.show and not any(part_fact(p, drawing.show) for p in drawing.parts.values()):
        found.append(f'Every box should show "{drawing.show}", but no part has that fact.')
    icons = drawing.look.get("icons") or {}
    strange = dict.fromkeys(p.icon for p in drawing.parts.values() if p.icon not in (None, *icons))
    if strange:
        found.append(f"Icons that nobody added yet: {_short(list(strange))}.")
    shown = {
        p.icon: icons[p.icon] for p in drawing.parts.values() if isinstance(icons.get(p.icon), dict)
    }
    asks = [name for name, icon in shown.items() if icon.get("ask")]
    if asks:
        found.append(
            f"Their owners decide, so ask the user once: {_short(asks)}. Until then, letters."
        )
    letters = [
        f"{name} ({icon['rule']})"
        for name, icon in shown.items()
        if icon.get("rule") and "copy" not in icon and name not in asks
    ]
    if letters:
        found.append(f"Letters in place of a logo: {_short(letters)}.")
    all_ = [
        (owner, f)
        for owner in (*drawing.parts.values(), *drawing.links.values())
        for f in facts(owner)
    ]
    unknown = [f"{getattr(o, 'name', '') or o.key}: {f.name}" for o, f in all_ if f.value is None]
    unsourced = [
        f"{getattr(o, 'name', '') or o.key}: {f.name}" for o, f in all_ if f.value and not f.source
    ]
    if not drawing.times and any(s.takes for run in drawing.runs.values() for s in run.steps):
        unsourced.append("the times")
    if unknown:
        found.append(f"Not known: {_short(unknown)}.")
    if unsourced:
        found.append(f"No source: {_short(unsourced)}.")
    questions = [
        f"{run.name}, step {n}, without {part.name}" for run, n, part in open_questions(drawing)
    ]
    if questions:
        found.append(f"Nobody said what happens: {_short(questions)}.")
    for run in drawing.runs.values():
        found += _jumps(run, drawing)
    found += more_notes(drawing)
    if len(drawing.parts) > 25:
        found.append(
            f"{len(drawing.parts)} parts are a lot. "
            "Put some of them inside another one, or make a drawing for each group."
        )
    if len(drawing.links) > MANY and set(numbers(drawing)) == set(drawing.links):
        found.append(
            f'Every arrow belongs to "{main_run(drawing).name}", so none of them stands out. '
            "A shorter first run shows the way better."
        )
    if has_look(drawing.look) and not looks_problems(drawing):
        grey = drawing.audience["where"] == "print"
        more = (with_moves(look, drawing) for look in drawing.looks.values())
        for look in (drawing.look, *more):
            look = full_look(look)
            found += [*look_notes(look, grey), *_far_fonts(look)]
    return found


def _far_fonts(look):
    """The fonts that somebody chose and that most people don't have."""
    first = [look["font"][name].split(",")[0].strip("'\" ") for name in ("title", "text")]
    far = [
        name
        for name in dict.fromkeys(first)
        if name.lower() not in RULES["common"] and name not in look["fonts"]
    ]
    if far:
        yield (
            f"{look['name']}: most people don't have {' and '.join(far)}, "
            "so they see the next font. references/fonts.md says how a font travels in the page."
        )


def _short(items):
    return "; ".join(items[:5]) + (f"; and {len(items) - 5} more" if len(items) > 5 else "")


def _jumps(run, drawing):
    """Steps that begin where the run hasn't been, and ways that never meet the others."""
    seen, found = set(), []
    for index, step in enumerate(run.steps):
        ends = touches(step, drawing)
        if ends[0] not in seen and not begins(run, index):
            found.append(
                f"{run.name}: step {step.number} starts at {drawing.parts[ends[0]].name}, "
                "but the run hasn't been there yet."
            )
        seen.update(ends)
    for n in range(len(run.splits)):
        mine = [step for step in run.steps if step.split == n]
        after = next((s for s in run.steps if s.moment > mine[-1].moment and s.split != n), None)
        if not after:
            continue
        goal = touches(after, drawing)[0]
        for way in dict.fromkeys(step.way for step in mine):
            own = [step for step in mine if step.way == way]
            if not any(goal in touches(step, drawing) for step in own):
                found.append(
                    f"{run.name}: the way of step {own[0].number} never comes to "
                    f"{drawing.parts[goal].name}, where step {after.number} begins. "
                    "So it can't meet the others."
                )
    return found


@in_its_words
def _boxes(drawing, sheet):
    found = [
        f"{drawing.parts[a].name} covers {drawing.parts[b].name}."
        for (a, one), (b, two) in combinations(sheet.boxes.items(), 2)
        if one.hits(two)
    ]
    for id_, box in sheet.boxes.items():
        names, kinds = part_text(drawing.parts[id_])
        fact = part_fact(drawing.parts[id_], drawing.show)
        widest = max(
            [width(t, NAME_SIZE) for t in names]
            + [width(t, KIND_SIZE) for t in kinds]
            + [width(t, FACT_SIZE) for t in fact]
        )
        if widest > box.w - MARK_ROOM - PAD + 1:
            found.append(f"The text of {drawing.parts[id_].name} is wider than its box.")
    return found


def _lines(drawing, sheet):
    found = [
        f'No way found for the arrow "{key}".' for key in drawing.links if key not in sheet.lines
    ]
    pieces = {key: list(pairwise(line)) for key, line in sheet.lines.items()}
    for key, line in sheet.lines.items():
        link = drawing.links[key]
        for id_, point in ((link.start, line[0]), (link.end, line[-1])):
            if not _on_edge(sheet.boxes[id_], point):
                found.append(f'The arrow "{key}" doesn\'t touch {drawing.parts[id_].name}.')
        end, box = drawing.parts[link.end], sheet.boxes[link.end]
        if sheet.bundles and sign_box(end, box) and line[-1] != (int(box.middle[0]), box.bottom):
            found.append(f'The arrow "{key}" doesn\'t end at the sign under {end.name}.')
        for id_, box in sheet.boxes.items():
            if any(_enters(box, a, b) for a, b in pieces[key]):
                found.append(f'The arrow "{key}" goes through {drawing.parts[id_].name}.')
    for one, two in combinations(pieces, 2):
        if any({one, two} <= bundle for bundle in sheet.bundles):
            continue  # they run as one line on purpose
        if any(_share(a, b) for a in pieces[one] for b in pieces[two]):
            found.append(f'The arrows "{one}" and "{two}" share a piece of line.')
    return found


def _labels(drawing, sheet):
    found = [
        f'The words on "{key}" are nowhere.'
        for key, link in drawing.links.items()
        if (link.words or key in numbers(drawing))
        and key in sheet.lines
        and key not in sheet.labels
        and key not in sheet.keys
    ]
    for key, box in sheet.labels.items():
        for other, line in sheet.lines.items():
            if other != key and any(_enters(box, a, b) for a, b in pairwise(line)):
                found.append(f'The words on "{key}" cover the arrow "{other}".')
        found += [
            f'The words on "{key}" cover {drawing.parts[id_].name}.'
            for id_, part in sheet.boxes.items()
            if part.hits(box)
        ]
    found += [
        f'The words on "{a}" and "{b}" cover each other.'
        for (a, one), (b, two) in combinations(sheet.labels.items(), 2)
        if one.hits(two)
    ]
    return found


@in_its_words
def _titles(drawing, sheet):
    """A mark that stands on the name of a group. People can read neither of them."""
    ends, sheet = fates(drawing), across(sheet) if is_rtl() else sheet
    names = {id_: title_box(box, drawing.groups[id_].name) for id_, box in sheet.borders.items()}
    return [
        f"A mark of {drawing.parts[id_].name} covers the name of {drawing.groups[group].name}."
        for id_, box in sheet.boxes.items()
        for mark in mark_boxes(drawing.parts[id_], box, ends.get(id_))
        for group, name in names.items()
        if mark.hits(name)
    ]


def _on_edge(box, point):
    x, y = point
    return (x in (box.x, box.right) and box.y < y < box.bottom) or (
        y in (box.y, box.bottom) and box.x < x < box.right
    )


def _enters(box, a, b):
    return (
        max(a[0], b[0]) > box.x
        and min(a[0], b[0]) < box.right
        and max(a[1], b[1]) > box.y
        and min(a[1], b[1]) < box.bottom
    )


def _share(one, two):
    for axis in (0, 1):
        other = 1 - axis
        if one[0][axis] == one[1][axis] == two[0][axis] == two[1][axis]:
            low = max(min(one[0][other], one[1][other]), min(two[0][other], two[1][other]))
            high = min(max(one[0][other], one[1][other]), max(two[0][other], two[1][other]))
            return high >= low
    return False
