# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Drawings inside drawings: which part holds which one, and what they share.

A place is a path, like "sched/filter", because one smaller drawing can be used twice and be broken
in only one of the two.
"""

import json
from dataclasses import dataclass

from .files import read_inside
from .model import Drawing, DrawingError
from .runs import clock


@dataclass
class Place:
    """One drawing where people find it. The big one has the path ""."""

    path: str
    drawing: Drawing
    name: str
    up: str | None = None
    part: str | None = None


def under(path, id_):
    """The path of a part, or of the drawing that it holds."""
    return f"{path}/{id_}" if path else id_


def levels(drawing):
    """The drawing and all smaller ones. They wear one look, so one page has one meaning."""
    for one in drawing.inner.values():
        one.look, one.looks = drawing.look, drawing.looks
    return [drawing, *drawing.inner.values()]


def places(drawing):
    """Every place of a drawing: {path: Place}."""
    found = {"": Place("", drawing, drawing.title)}

    def visit(place):
        for part in place.drawing.parts.values():
            if part.inside:
                path = under(place.path, part.id)
                inside = drawing.inner[part.inside]
                found[path] = Place(path, inside, part.name, place.path, part.id)
                visit(found[path])

    levels(drawing)
    visit(found[""])
    return found


def trail(all_, path):
    """The way down to a place, the big drawing first."""
    out = []
    while path is not None:
        out.insert(0, all_[path])
        path = all_[path].up
    return out


def small_run(place_or_drawing, step):
    """The run of the smaller drawing that this step stands for: the one with its name, or the
    first one."""
    runs = place_or_drawing.runs
    return runs.get(step.run) or next(iter(runs.values()), None)


def inside_steps(drawing, one):
    """Every step of `one` that stands for a smaller run: (run, step, small run)."""
    for run in one.runs.values():
        for step in run.steps:
            holds = step.part and one.parts[step.part].inside
            small = holds and small_run(drawing.inner[holds], step)
            if small:
                yield run, step, small


def sum_times(drawing):
    """A step without a time takes as long as the steps inside, when all of them have one."""
    done = set()

    def fill(one):
        if id(one) in done:
            return
        done.add(id(one))
        for part in one.parts.values():
            if part.inside:
                fill(drawing.inner[part.inside])
        for _, step, small in inside_steps(drawing, one):
            total, sure = clock(small)[-1]
            if step.takes is None and sure and total:
                step.takes = total

    fill(drawing)


def nest_notes(drawing):
    """What doesn't fit between a drawing and the smaller ones. Nothing here is an error."""
    found = []
    for one in levels(drawing):
        told = set()
        for run, step, small in inside_steps(drawing, one):
            told.add((run.id, step.part))
            total, sure = clock(small)[-1]
            if sure and total and step.takes != total:
                found.append(
                    f'{run.name}: step {step.number} has another time than "{small.name}" inside.'
                )
        for run in one.runs.values():
            used = {id_ for s in run.steps if s.link for id_ in _ends(one.links[s.link])}
            for id_ in one.parts:
                if id_ in used and one.parts[id_].inside and (run.id, id_) not in told:
                    found.append(
                        f"{run.name}: it passes {one.parts[id_].name}, but no step is on it. "
                        "So the run never goes inside."
                    )
    return found


def _ends(link):
    return link.start, link.end


def bring_inner(data, folders):
    """A smaller drawing can be a file of its own. Its data is copied in, because a page has to
    work alone. Returns what people should know."""
    said, table = [], data.get("inner")
    for id_, name in list(table.items()) if isinstance(table, dict) else ():
        if not isinstance(name, str):
            continue
        raw = read_inside(name, folders)
        try:
            one = json.loads(raw) if raw is not None else None
        except ValueError:
            one = None
        if not isinstance(one, dict):
            raise DrawingError([f'Inner drawing "{id_}": {name} isn\'t there, or it is no JSON.'])
        if one.get("inner"):
            raise DrawingError(
                [f'{name} has smaller drawings itself. Put them into this file\'s "inner".']
            )
        own = ("look", "looks", "audience", "times", "format", "sizes", "inner")
        table[id_] = {key: value for key, value in one.items() if key not in own}
        said.append(f"Copied {name} into the drawing.")
    return said
