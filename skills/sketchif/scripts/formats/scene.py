# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What a finished map shows, as plain data, for the tools that draw it again.

It has places and lines of words, and no colours: those come from a look. A page carries it too,
because its own code writes the same files there (`others.js`) in the look that people see.
"""

from engine import counts
from engine.causes import sign_of
from engine.place import part_fact, part_text, words_high
from engine.runs import answers, numbers

from .doors import doors_of


def scenes(drawing, sheet, inside=()):
    """Every drawing with its scene, the big one first: {id or None: (drawing, scene)}. `inside`
    has the sheets of the smaller ones."""
    sheets = zip(drawing.inner.items(), inside, strict=True)
    all_ = {None: (drawing, sheet), **{id_: (one, its) for (id_, one), its in sheets}}
    return {
        id_: (one, scene(one, its, doors_of(drawing, id_, its) if id_ else ()))
        for id_, (one, its) in all_.items()
    }


def scene(drawing, sheet, doors=()):
    """One map. The keys are short, because every page carries this."""
    steps, back = numbers(drawing), answers(drawing)
    return {
        "frame": _box(sheet.frame),
        "groups": {id_: _box(box) for id_, box in sheet.borders.items()},
        "parts": {
            id_: {"at": _box(box), **words(drawing, drawing.parts[id_], box.h)}
            for id_, box in sheet.boxes.items()
        },
        "links": {
            key: _slim(
                way=[list(point) for point in _line(sheet, drawing.links[key])],
                words=drawing.links[key].words,
                steps=steps.get(key),
                back=key in back,
                label=(at := sheet.labels.get(key)) and _box(at),
                on=at and _ground(drawing, sheet, *at.middle),
            )
            for key in drawing.links
        },
        "doors": list(doors),
    }


def words(drawing, part, high=0):
    """What stands on a box: its lines, the number at its right, why people left, and the sign of
    what it needs. `room` is what the number takes at the right, and the reasons below."""
    names, kinds = part_text(part)
    known = any(fact.name == drawing.show and fact.value for fact in part.facts)
    fact, (right, low) = part_fact(part, drawing.show), counts.room(part)
    return _slim(
        name=names,
        kind=kinds,
        fact=fact,
        gap=bool(fact) and not known,
        tally=part.tally and [str(part.tally), counts.size(part), part.tally.number is None],
        room=[right, low and high - words_high(part, drawing.show)] if right or low else None,
        why=[list(row) for row in counts.rows(part)],
        first=counts.column(part),
        sign=(sign := sign_of(drawing, part.id)) and list(sign),
    )


def _line(sheet, link):
    """The way of an arrow. One that found no way is a straight line, so that no file loses it."""
    ends = (sheet.boxes[id_].middle for id_ in (link.start, link.end))
    return sheet.lines.get(link.key) or list(ends)


def _ground(drawing, sheet, x, y):
    """The smallest group around a point, or None."""
    found = None
    for id_, box in sheet.borders.items():  # the outer ones come first
        if box.x < x < box.right and box.y < y < box.bottom:
            found = id_
    return found


def _box(box):
    return [box.x, box.y, box.w, box.h]


def _slim(**values):
    return {name: value for name, value in values.items() if value}
