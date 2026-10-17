# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Runs are small simulations. Switch a part off, and see if the run still ends."""

from dataclasses import dataclass

from .model import TIME_MS

WORKS, CHANGED, STOPS, UNKNOWN = "works", "works differently", "stops", "not known"
NEVER = "nothing begins it"


@dataclass
class Outcome:
    """How one run ends when some parts are off."""

    result: str
    skipped: dict[int, str]
    end: int | None = None
    say: str = ""
    missing: str | None = None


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
    """The step numbers of the main run on each link: {link key: [1, 5]}."""
    run, found = main_run(drawing), {}
    for number, step in enumerate(run.steps if run else (), 1):
        if step.link:
            found.setdefault(step.link, []).append(number)
    return found


def starter(run, drawing):
    """The part that begins a run. Without it nothing begins, so nobody has to say that."""
    return touches(run.steps[0], drawing)[0] if run and run.steps else None


def walk(run, drawing, off=()):
    """Follow a run while the parts in `off` don't work.

    It never guesses. When the data doesn't say what happens, the answer is "not known".
    """
    skipped, left_out = {}, set()
    for index, step in enumerate(run.steps):
        broken = [id_ for id_ in touches(step, drawing) if id_ in off]
        if not broken:
            continue
        if not index and starter(run, drawing) in off and starter(run, drawing) not in step.without:
            return Outcome(STOPS, skipped, index, NEVER)
        doer = touches(step, drawing)[0]
        if doer in off and doer in left_out and doer not in step.without:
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
    return Outcome(CHANGED if skipped else WORKS, skipped)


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
                found.append((run, outcome.end + 1, drawing.parts[id_]))
    return found
