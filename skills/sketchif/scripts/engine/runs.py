# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Runs are small simulations. Switch a part off, and see if the run still ends."""

from dataclasses import dataclass, field

from .model import TIME_MS, Run

WORKS, CHANGED, STOPS, UNKNOWN = "works", "works differently", "stops", "not known"
NEVER = "nothing begins it"
ENOUGH = "another way is enough"


@dataclass
class Outcome:
    """How one run ends when some parts are off. When a step stands for a smaller run, `small` is
    what stopped there, and `changed` has the smaller runs that go on in another way."""

    result: str
    skipped: dict[int, str]
    end: int | None = None
    say: str = ""
    missing: str | None = None
    small: "Outcome | None" = None
    changed: list["Outcome"] = field(default_factory=list)
    place: object = None
    run: Run | None = None


def say_time(ms):
    """A time as people say it, like "1.5 s". The page says it the same way."""
    unit, size = next(((u, s) for u, s in reversed(TIME_MS.items()) if ms >= s), ("ms", 1))
    count = f"{ms / size:.1f}" if ms / size < 10 else f"{ms / size:.0f}"
    count = count.removesuffix(".0")
    return f"{count} {unit}{'s' if size >= TIME_MS['day'] and count != '1' else ''}"


def touches(step, drawing):
    """The ids of the parts that a step needs."""
    if step.part:
        return [step.part]
    link = drawing.links[step.link]
    return [link.end, link.start] if step.back else [link.start, link.end]


def answers(drawing):
    """The links on which something comes back: the data names it, or a step walks back."""
    back = {step.link for run in drawing.runs.values() for step in run.steps if step.back}
    return {key for key, link in drawing.links.items() if link.answer or key in back}


def main_run(drawing):
    """The first run is the one that the map shows all the time."""
    return next(iter(drawing.runs.values()), None)


def numbers(drawing):
    """The step numbers of the main run on each link: {link key: ["1", "3a"]}."""
    run, found = main_run(drawing), {}
    for step in run.steps if run else ():
        if step.link:
            found.setdefault(step.link, []).append(step.number)
    return found


def begins(run, index):
    """True for the first step of a run. A run that begins with several ways has several of them.
    Without the part that begins it nothing begins, so nobody has to say that."""
    step = run.steps[index]
    if not index:
        return True
    mine = [s for s in run.steps if (s.split, s.way) == (step.split, step.way)]
    return step.split == 0 == run.steps[0].split and step is mine[0]


def clock(run):
    """When each step ends in real life, and if that is sure: [(ms, sure)].

    Ways that go together count once: the longest one, or the first one when that is enough.
    """
    now, out, ways, split = (0, True), [], {}, None
    for step in run.steps:
        if step.split != split:
            now = _plus(now, _long(run, split, ways))
            split, ways = step.split, {}
        way = step.way if split is not None and run.splits[split].kind == "together" else 0
        ways[way] = _plus(ways.get(way, (0, True)), (step.takes or 0, step.takes is not None))
        out.append(_plus(now, ways[way]))
    return [*out, _plus(now, _long(run, split, ways))]


def _plus(a, b):
    return a[0] + b[0], a[1] and b[1]


def _long(run, split, ways):
    """How long the ways of a split take: {way: (ms, sure)}."""
    if split is not None and run.splits[split].wait == "first":
        return ways[_fastest(ways)][0], all(sure for _, sure in ways.values())
    return max((ms for ms, _ in ways.values()), default=0), all(sure for _, sure in ways.values())


def _fastest(ways):
    return min(ways, key=lambda way: (not ways[way][1], ways[way][0] if ways[way][1] else way))


def ahead(run, split):
    """The way that comes first when the first one is enough: the fastest one that we know."""
    ways = {}
    for step in run.steps:
        if step.split == split:
            took = step.takes or 0, step.takes is not None
            ways[step.way] = _plus(ways.get(step.way, (0, True)), took)
    return _fastest(ways)


def walk(run, drawing, off=(), gone=None, inside=None):
    """Follow a run while the parts in `off` don't work.

    It never guesses. When the data doesn't say what happens, the answer is "not known". Smaller
    drawings know more: `gone(index, id)` says if a part is missing at one step, and `inside` has
    what happened in the smaller run of a step.
    """
    is_gone = gone or (lambda index, id_: id_ in off)
    inside = inside or {}
    skipped, left_out, lost = {}, set(), {}
    for index, step in enumerate(run.steps):
        broken = [id_ for id_ in touches(step, drawing) if is_gone(index, id_)]
        small = None if broken else inside.get(index)
        failed = small and small.result != CHANGED
        gone = lost.setdefault(step.split, set())
        if step.split is not None and step.way in gone:
            skipped[index] = ""
            continue
        if not broken and not failed:
            continue
        doer = touches(step, drawing)[0]
        answers_ = [step.without.get(id_) for id_ in broken or [doer]]
        fails = any(not one or one[0] == "stop" for one in answers_)
        race = step.split is not None and run.splits[step.split]
        if fails and race and race.wait == "first" and len(gone) + 1 < race.ways:
            # One way is enough, so a way that fails stops nothing while another one is left.
            gone.add(step.way)
            skipped[index] = ENOUGH
            continue
        if failed:
            # The step is the smaller run. So it stops with it, unless somebody said how to go on.
            if small.result == UNKNOWN:
                return Outcome(UNKNOWN, skipped, index, missing=small.missing, small=small)
            if fails:
                return Outcome(STOPS, skipped, index, small.say, small=small)
            skipped[index] = answers_[0][1]
            left_out.add(doer)
            continue
        if begins(run, index) and is_gone(index, doer) and doer not in step.without:
            return Outcome(STOPS, skipped, index, NEVER)
        if is_gone(index, doer) and doer in left_out and doer not in step.without:
            # The run goes on without this part, and somebody said how. So it does nothing here.
            skipped[index] = ""
            continue
        unanswered = next((id_ for id_ in broken if id_ not in step.without), None)
        if unanswered:
            return Outcome(UNKNOWN, skipped, index, missing=unanswered)
        stop = next((step.without[id_] for id_ in broken if step.without[id_][0] == "stop"), None)
        if stop:
            return Outcome(STOPS, skipped, index, stop[1])
        skipped[index] = step.without[broken[0]][1]
        left_out.update(broken)
    changed = [s for i, s in inside.items() if i not in skipped and s.result == CHANGED]
    return Outcome(CHANGED if skipped or changed else WORKS, skipped, changed=changed)


def fates(drawing):
    """How the main run ends without each of its parts: {part id: result}. The part that begins it
    has a mark only when the data says what happens. When it says nothing about the whole run, a
    question mark on every part would tell nobody anything."""
    run = main_run(drawing)
    if run and not any(step.without for step in run.steps):
        return {}
    used = dict.fromkeys(id_ for step in run.steps for id_ in touches(step, drawing)) if run else ()
    ends = {id_: walk(run, drawing, {id_}) for id_ in used}
    return {id_: end.result for id_, end in ends.items() if end.say != NEVER}


def open_questions(drawing):
    """Every "what if this stops?" that the data can't answer yet: (run, step number, part)."""
    found = []
    for run in drawing.runs.values():
        parts = dict.fromkeys(id_ for step in run.steps for id_ in touches(step, drawing))
        for id_ in parts:
            outcome = walk(run, drawing, {id_})
            if outcome.result == UNKNOWN:
                found.append((run, run.steps[outcome.end].number, drawing.parts[id_]))
    return found
