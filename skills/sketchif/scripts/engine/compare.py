# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What is new, gone or changed between two versions of a drawing.

Ids say which parts belong together. A part that got a new id but kept its name and kind is still
the same one, so nobody reads "one gone, one new" about it.
"""

import copy
from dataclasses import dataclass, field, replace

from .model import LINK_KEY, STEP_ON, plain, split_of
from .more import LINK, PART, TABLES, differs
from .nest import deeper, needs, places, stop_at, sum_times, walk_nested
from .runs import CHANGED as CHANGED_RUN
from .runs import NEVER, STOPS, UNKNOWN, WORKS, open_questions, say_time

NEW, GONE, CHANGED = "new", "gone", "changed"


@dataclass
class Change:
    """One part, link or run that isn't the same. `what` has the old and new words."""

    kind: str
    name: str
    what: list[str] = field(default_factory=list)


@dataclass
class Comparison:
    """`before` uses the ids of `after`, so both can be laid on top of each other."""

    before: object
    after: object
    parts: dict[str, Change]
    links: dict[str, Change]
    runs: dict[str, Change]
    groups: list[str]
    inner: list[tuple[str, "Comparison"]] = field(default_factory=list)
    more: dict[str, dict[str, Change]] = field(default_factory=dict)

    @property
    def same(self):
        """True when no difference was found."""
        tables = (self.parts, self.links, self.runs, self.groups, *self.more.values())
        return not any(tables)


def compare(before, after):
    """Compare two drawings, and the smaller ones that both have."""
    old = {
        id_: _with_new_ids(one, after.inner[id_]) if id_ in after.inner else one
        for id_, one in before.inner.items()
    }
    found = _compare(replace(before, inner=old), after)
    inner = {
        id_: _compare(_alone(old[id_], old), _alone(one, after.inner))
        for id_, one in after.inner.items()
        if id_ in old
    }
    changed = {id_ for id_, one in inner.items() if not one.same}
    # A box is changed when what it holds is changed, also two levels down.
    for one in (*inner.values(), found):
        for id_, part in one.after.parts.items():
            small = after.inner.get(part.inside)
            if small and {part.inside, *deeper(small, after.inner)} & changed:
                there = one.parts.setdefault(id_, Change(CHANGED, part.name))
                if there.kind == CHANGED:
                    there.what.append("changed inside")
    found.inner = [
        (after.inner[id_].title, one) for id_, one in inner.items() if not one.same or stops(one)
    ]
    return found


def _alone(one, inner):
    """A smaller drawing with only the drawings that it holds itself."""
    return replace(one, inner=deeper(one, inner))


def _compare(before, after):
    before = _with_new_ids(before, after)
    old, new = _names(before), _names(after)
    return Comparison(
        before,
        after,
        _differences(before.parts, after.parts, lambda d, p: p.name, _part, before, after),
        _differences(before.links, after.links, _way, _link, before, after),
        _differences(before.runs, after.runs, lambda d, r: r.name, _run, before, after),
        [
            f'group "{old[id_]}" is now "{new[id_]}"'
            for id_ in old
            if new.get(id_, old[id_]) != old[id_]
        ]
        + [f'group "{old[id_]}" is gone' for id_ in old if id_ not in new]
        + [f'group "{new[id_]}" is new' for id_ in new if id_ not in old],
        more={
            name: _differences(
                before.more[name],
                after.more[name],
                lambda d, one: one.name,
                lambda a, b, *_, table=table: table.differs(a, b),
                before,
                after,
            )
            for name, table in TABLES.items()
        },
    )


def say(found):
    """The differences in short lines. What stops now is a difference too, and `stops` says it."""
    if found.same:
        return [] if found.inner or stops(found) else ["Nothing changed."]
    out = []
    for table in (found.parts, found.links, found.runs, *found.more.values()):
        for kind, word in ((NEW, "New"), (GONE, "Gone"), (CHANGED, "Changed")):
            names = [one for one in table.values() if one.kind == kind]
            if kind == CHANGED:
                out += [f"Changed: {one.name}: {'; '.join(one.what)}." for one in names]
            elif names:
                out.append(f"{word}: {', '.join(one.name for one in names)}.")
    return out + [f"{line[0].upper()}{line[1:]}." for line in found.groups]


def stops(found):
    """What a missing part does now, when it did something else before: one line for each."""
    out, there, then = [], places(found.after), places(found.before)
    for id_, run in found.after.runs.items():
        was = found.before.runs.get(id_)
        for part, name in needs(there, "", run).items():
            now = walk_nested(there, "", run, {part})
            old = walk_nested(then, "", was, {part}) if was and _is_there(then, part) else None
            if now.say == NEVER or (old and old.result == now.result):
                continue
            words = _ending(run, now)
            if not old:
                if now.result in (STOPS, UNKNOWN):
                    out.append(f"Without {name}, which is new, {_small(run.name)}: {words}.")
            else:
                out.append(
                    f"Without {name}, {_small(run.name)}: {words}. Before: {_ending(was, old)}."
                )
    return out


def unsaid(found):
    """The parts of changed runs that nobody has answered for. The rest of `stops` can't know."""
    runs = [run for id_, run in found.after.runs.items() if id_ in found.runs]
    parts = dict.fromkeys(
        part.name for run, _, part in open_questions(found.after) if any(run is r for r in runs)
    )
    return [f"Nobody has said what stops now without {', '.join(parts)}."] if parts else []


def _small(name):
    """The name of a run in the middle of a sentence. Names like "SMS" stay as they are."""
    return name[:1].lower() + name[1:] if name[1:2].islower() or name[1:2] == " " else name


def _is_there(all_, whole):
    """True when a drawing has this part, also inside a smaller one."""
    path, _, id_ = whole.rpartition("/")
    return path in all_ and id_ in all_[path].drawing.parts


def _ending(run, end):
    return {
        WORKS: "it still works",
        CHANGED_RUN: "it goes on, but changes",
        STOPS: f"it stops{stop_at(run, end)}",
        UNKNOWN: "nobody has said",
    }[end.result]


def _names(drawing):
    return {id_: group.name for id_, group in drawing.groups.items()}


def _way(drawing, link):
    ends = f"{drawing.parts[link.start].name} to {drawing.parts[link.end].name}"
    return f"{ends} ({link.name})" if link.name else ends


def _differences(old, new, name, look, before, after):
    found = {}
    for id_, one in new.items():
        if id_ not in old:
            found[id_] = Change(NEW, name(after, one))
        elif what := look(old[id_], one, before, after):
            found[id_] = Change(CHANGED, name(after, one), what)
    for id_, one in old.items():
        if id_ not in new:
            found[id_] = Change(GONE, name(before, one))
    return found


def _word(what, old, new):
    """ "job was x, now y", or nothing when both are the same."""
    if old == new:
        return []
    return [f"{what} was {_quoted(old)}, now {_quoted(new)}"]


def _quoted(value):
    return "not known" if value in (None, "") else f'"{value}"'


def _facts(old, new):
    old, new = ({fact.name: fact.value for fact in one.facts} for one in (old, new))
    out = [line for name in old if name in new for line in _word(name, old[name], new[name])]
    out += [f"no longer says {name}" for name in old if name not in new]
    return out + [f"{name} is {_quoted(new[name])}" for name in new if name not in old]


def _part(old, new, before, after):
    def home(drawing, part):
        return drawing.groups[part.group].name if part.group else "no group"

    out = _word("name", old.name, new.name) + _word("kind", old.kind, new.kind)
    out += _word("role", old.mark, new.mark)
    if old.group != new.group:
        out += _word("group", home(before, old), home(after, new))
    if old.outside != new.outside:
        out.append("is not ours now" if new.outside else "is ours now")
    out += _word("the drawing inside", old.inside, new.inside)
    return out + differs(old.more, new.more, PART) + _facts(old, new)


def _link(old, new, before, after):
    out = _word("name", old.name, new.name)
    if old.waits != new.waits:
        out.append("now waits for an answer" if new.waits else "no longer waits for an answer")
    out += _word("answer", old.answer, new.answer)
    out += _word("the door in", old.enters, new.enters) + _word("out", old.leaves, new.leaves)
    return out + differs(old.more, new.more, LINK) + _facts(old, new)


def _run(old, new, before, after):
    out = _word("name", old.name, new.name)
    if len(old.steps) != len(new.steps):
        out.append(f"had {len(old.steps)} steps, now {len(new.steps)}")
    elif [(s.link, s.part, s.back) for s in old.steps] != [
        (s.link, s.part, s.back) for s in new.steps
    ]:
        out.append("its steps go another way")
    was, now = (
        ([(s.kind, s.wait) for s in run.splits], [step.number for step in run.steps])
        for run in (old, new)
    )
    if was != now and len(old.steps) == len(new.steps):
        out.append("its steps go together in another way")
    slower = [
        f"step {b.number} {_took(a.takes, b.takes)}"
        for a, b in zip(old.steps, new.steps, strict=False)
        if a.takes != b.takes and len(old.steps) == len(new.steps)
    ]
    return out + slower


def _took(old, new):
    old, new = (say_time(ms) if ms else "an unknown time" for ms in (old, new))
    return f"took {old}, now {new}"


def _with_new_ids(before, after):
    """The old drawing with the ids of the new one, for parts that kept their name and kind."""

    def alone(parts, others):
        seen = {}
        for id_, part in parts.items():
            if id_ not in others:
                seen.setdefault((part.name, part.kind), []).append(id_)
        return {key: ids[0] for key, ids in seen.items() if len(ids) == 1}

    old, new = alone(before.parts, after.parts), alone(after.parts, before.parts)
    ids = {old[key]: new[key] for key in old if key in new}
    if not ids:
        return before
    data = copy.deepcopy(before.source)

    def link(key):
        found = LINK_KEY.match(key)
        return f"{ids.get(found[1], found[1])} > {ids.get(found[2], found[2])}{_twin(found[3])}"

    def step(raw):
        if kind := split_of(raw):
            ways = [[step(s) for s in w] if isinstance(w, list) else step(w) for w in raw[kind]]
            return {**raw, kind: ways}
        found = STEP_ON.match(raw["on"])
        on = ids.get(raw["on"], raw["on"])
        if found:
            a, way, b, extra = found.groups()
            on = f"{ids.get(a, a)} {way} {ids.get(b, b)}{_twin(extra)}"
        without = {ids.get(id_, id_): say for id_, say in (raw.get("without") or {}).items()}
        return {**raw, "on": on, **({"without": without} if without else {})}

    data["parts"] = {ids.get(id_, id_): part for id_, part in data["parts"].items()}
    data["links"] = {link(key): one for key, one in (data.get("links") or {}).items()}
    data["places"] = {ids.get(id_, id_): at for id_, at in (data.get("places") or {}).items()}
    for run in (data.get("runs") or {}).values():
        run["steps"] = [step(raw) for raw in run["steps"]]
    found = plain(data)
    found.inner, found.look = before.inner, before.look
    sum_times(found)
    return found


def _twin(extra):
    return f" #{extra}" if extra else ""
