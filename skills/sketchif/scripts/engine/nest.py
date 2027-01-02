# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Drawings inside drawings: which part holds which one, and what they share.

A place is a path, like "sched/filter", because one smaller drawing can be used twice and be broken
in only one of the two.
"""

import json
from dataclasses import dataclass, replace

from .files import read_inside
from .model import FORMAT, INSIDE, SHARED, Drawing, DrawingError
from .runs import CHANGED, NEVER, STOPS, WORKS, Outcome, clock, touches, walk
from .words import say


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


def choice_problems(drawing):
    """What a run does at a box that holds a drawing: one word for all of them, or settings for
    single places. Then "*" is the word for the others, and without it the page asks once."""
    chosen = drawing.inside
    if not isinstance(chosen, dict):
        if chosen in INSIDE:
            return []
        return [f'"inside" is "{chosen}". Use ask, always or pass, or a setting for each place.']
    all_ = places(drawing)
    others = chosen.get("*", INSIDE[0])
    wrong = [] if others in INSIDE else [f'"inside" has "*": "{others}". Use ask, always or pass.']
    return wrong + [
        f'"inside" has "{path}": "{answer}". It needs a part that holds a drawing, and go or pass.'
        for path, answer in chosen.items()
        if path != "*" and (not path or path not in all_ or answer not in ("go", "pass"))
    ]


def deeper(one, inner, found=None):
    """The smaller drawings that this one holds, and those that they hold: {id: Drawing}."""
    found = {} if found is None else found
    for part in one.parts.values():
        if part.inside and part.inside not in found:
            found[part.inside] = inner[part.inside]
            deeper(inner[part.inside], inner, found)
    return found


def standing_alone(drawing, path):
    """The smaller drawing at a place as a drawing of its own, with the look of the big one."""
    all_ = places(drawing)
    if path not in all_ or not path:
        known = ", ".join(place for place in all_ if place) or "none"
        raise DrawingError([f'No drawing inside is at "{path}". The places are: {known}.'])
    one = replace(all_[path].drawing, inner=deeper(all_[path].drawing, drawing.inner))
    shared = {
        name: drawing.source[name]
        for name in ("times", "audience", "language")
        if name in drawing.source
    }
    one.source = {"format": FORMAT, "title": one.title, **one.source, **shared, "look": one.look}
    if one.inner:
        one.source["inner"] = {id_: small.source for id_, small in one.inner.items()}
    return one


def trail(all_, path):
    """The way down to a place, the big drawing first."""
    out = []
    while path is not None:
        out.insert(0, all_[path])
        path = all_[path].up
    return out


def name_of(all_, place):
    """The name of a place. Two boxes with one name: then the group tells them apart."""
    if place.up is None:
        return place.name
    up = all_[place.up].drawing
    twins = [part for part in up.parts.values() if part.name == place.name]
    part = up.parts[place.part]
    more = up.groups[part.group].name if part.group else part.kind
    return f"{place.name} ({more})" if len(twins) > 1 and more else place.name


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


def asleep(all_, path, off):
    """The nearest box around a place that is off, or None. Without it, nothing in there works."""
    return next((place for place in trail(all_, path)[1:] if place.path in off), None)


def walk_nested(all_, path, run, off):
    """Follow a run while some parts are off, here or in any drawing inside. `off` has whole paths.

    A part whose own work stopped inside doesn't work any more for the rest of this run.
    """
    if asleep(all_, path, off):
        return Outcome(STOPS, {}, 0, NEVER)
    here, inside, down = all_[path].drawing, {}, {}
    for index, step in enumerate(run.steps):
        place = all_.get(under(path, step.part)) if step.part else None
        small = place and place.path not in off and small_run(place.drawing, step)
        if not small:
            continue
        end = walk_nested(all_, place.path, small, off)
        if end.result == WORKS:
            continue
        end.place, end.run = place, small
        inside[index] = end
        if end.result != CHANGED:
            down.setdefault(step.part, index)

    def gone(index, id_):
        whole, link = under(path, id_), here.links.get(run.steps[index].link)
        door = link and (link.leaves if link.start == id_ else link.enters)
        return (
            whole in off or index > down.get(id_, index) or bool(door and under(whole, door) in off)
        )

    return walk(run, here, gone=gone, inside=inside)


def where(end):
    """Where a run really stops, also inside: ", in Scheduler at step 2, in Filter at step 5"."""
    out = ""
    while end.small:
        end = end.small
        out += say("deeper", x=end.place.name, n=end.run.steps[end.end].number)
    return out


def stop_at(run, end):
    """Where a run ends, with the numbers of the picture: " at step 2a, in Scheduler at step 3"."""
    if end.end is None:
        return ""
    return say("diff_at_step", n=run.steps[end.end].number) + where(end)


def needs(all_, path, run):
    """Every part that a run needs, also in the smaller drawings on its way: {whole path: name}."""
    here, found = all_[path].drawing, {}
    for step in run.steps:
        for id_ in touches(step, here):
            name = here.parts[id_].name
            inside = say("diff_inside", x=name, y=all_[path].name) if path else name
            found.setdefault(under(path, id_), inside)
        place = all_.get(under(path, step.part)) if step.part else None
        small = place and small_run(place.drawing, step)
        if small:
            for id_, name in needs(all_, place.path, small).items():
                found.setdefault(id_, name)
    return found


def why(end):
    """What people said about this end, here and in the drawings inside."""
    if end.say:
        return [end.say]
    words = [*end.skipped.values(), *(line for one in end.changed for line in why(one))]
    return list(dict.fromkeys(filter(None, words)))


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
        table[id_] = {k: v for k, v in one.items() if k not in (*SHARED, "sizes")}
        said.append(f"Copied {name} into the drawing.")
    return said
