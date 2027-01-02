# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The drawing as plain data: parts, links, groups, runs and a look.

People and the AI write short forms. This module turns them into one full form
and refuses anything that it can't understand.
"""

import json
import re
from dataclasses import dataclass, field

from .kinds import misfits
from .rules import RULES
from .words import ENGLISH, FILES, listed, speaking

FORMAT = 1
PART_ID = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
PLAIN_ID = re.compile(r"[^\x00-\x1f\x7f\"'<>&\\`]+")  # it stands in the code of the page
LINK_KEY = re.compile(r"^(\S+) > (\S+?)(?: #(\S+))?$")
STEP_ON = re.compile(r"^(\S+) ([<>]) (\S+?)(?: #(\S+))?$")
WITHOUT = re.compile(r"^(stop|go on)(?::\s*(.+))?$", re.S)
MARKS = RULES["roles"]
SHAPES = ("wide", "tall", "tree")
AUDIENCE = {
    "who": ("makers", "deciders", "new"),
    "where": ("desk", "room", "call", "wall", "sun", "print"),
}
WAYS = ("together", "in turn")
WAITS = ("all", "first")
MOST_WAYS = 8
MOST_PLACES = RULES["mostPlaces"]
SPEEDS = tuple(RULES["speeds"])
INSIDE = ("ask", "always", "pass")
SHARED = ("look", "looks", "audience", "times", "format", "speed", "inside", "inner", "language")
TIME = re.compile(r"^(\d+(?:\.\d+)?)\s*(ms|s|min|h|days?|weeks?|months?|years?)$", re.ASCII)
TIME_MS = RULES["times"]


class DrawingError(ValueError):
    """The data can't be read. `problems` holds one plain sentence for each reason."""

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("\n".join(self.problems))


@dataclass
class Fact:
    """One thing we know about a part or a link, and where it comes from."""

    name: str
    value: str | None
    source: str | None


@dataclass
class Part:
    """A box in the drawing: something that works, lets in, passes on or keeps, or a person.

    `tally` is the number on the box, and `reasons` are the lines below its words: `counts.py`."""

    id: str
    name: str
    kind: str = ""
    mark: str = "work"
    outside: bool = False
    group: str | None = None
    icon: str | None = None
    icons: list[str] = field(default_factory=list)
    inside: str | None = None
    facts: list[Fact] = field(default_factory=list)
    more: dict = field(default_factory=dict)
    tally: object = None
    reasons: dict | None = None


@dataclass
class Link:
    """An arrow from one part to another. `leaves` and `enters` are the doors: the parts inside its
    two ends where it really begins and ends. `tags` are short values that stand after its name."""

    key: str
    start: str
    end: str
    name: str = ""
    waits: bool = True
    answer: str = ""
    leaves: str | None = None
    enters: str | None = None
    facts: list[Fact] = field(default_factory=list)
    more: dict = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)

    @property
    def words(self):
        """What stands on the arrow, like "by phone, 240"."""
        return listed(filter(None, (self.name, *self.tags)))


@dataclass
class Group:
    """A border around parts that belong together."""

    id: str
    name: str
    group: str | None = None


@dataclass
class Step:
    """One thing that happens in a run, on a link or inside one part.

    `number` is what people read: "3", or "3a" and "3b" for steps of two ways that go at the same
    time. Steps with the same `moment` are shown together. `split` and `way` say where it belongs.
    `run` is the run of the smaller drawing that this step stands for.
    """

    say: str
    link: str | None = None
    back: bool = False
    part: str | None = None
    run: str | None = None
    takes: float | None = None
    seconds: float | None = None
    without: dict[str, tuple[str, str]] = field(default_factory=dict)
    number: str = ""
    moment: int = 0
    split: int | None = None
    way: int = 0


@dataclass
class Split:
    """A place in a run where one point becomes several. They meet again before the next step."""

    kind: str
    wait: str
    ways: int
    first: str = ""


@dataclass
class Run:
    """Something that the system does from start to end."""

    id: str
    name: str
    steps: list[Step]
    seconds: float | None = None
    start: str = "click"
    repeat: bool = False
    splits: list[Split] = field(default_factory=list)


@dataclass
class Drawing:
    """The full form of one drawing. `source` keeps the short form as it was written, and `inner`
    holds the smaller drawings that its parts hold. `more` has the tables of `more.py`."""

    title: str
    question: str
    parts: dict[str, Part]
    links: dict[str, Link]
    groups: dict[str, Group]
    runs: dict[str, Run]
    look: dict
    looks: dict[str, dict]
    audience: dict[str, str]
    places: dict[str, list]
    show: str
    times: str
    shape: str
    sizes: int
    source: dict
    speed: str = "medium"
    language: str = ENGLISH
    inside: str | dict[str, str] = "ask"
    inner: dict[str, "Drawing"] = field(default_factory=dict)
    more: dict[str, dict] = field(default_factory=dict)


def read(text):
    """Read a drawing from JSON text."""
    return build(parse(text))


def parse(text):
    """The data in a JSON text."""
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise DrawingError(
            [f"Line {error.lineno}: this isn't valid JSON ({error.msg})."]
        ) from error


def build(data):
    """Turn the short form into a Drawing, or raise DrawingError with every problem found."""
    drawing = plain(data)
    if nested := _nested(drawing):
        raise DrawingError(nested)
    from .nest import choice_problems, sum_times  # they need this module first

    if wrong := choice_problems(drawing):
        raise DrawingError(wrong)
    sum_times(drawing)
    return drawing


def plain(data):
    """One drawing as it is written. What its parts hold isn't looked at yet."""
    from .more import settle, tables  # they need this module first

    if not isinstance(data, dict):
        raise DrawingError(["The drawing must be one JSON object."])
    if problems := misfits(data):
        raise DrawingError(problems)
    if data.get("format", FORMAT) != FORMAT:
        problems.append(
            f"This file has format {data['format']}, and this version reads format {FORMAT}."
        )
    groups = _groups(_table(data, "groups", problems), problems)
    parts = _parts(_table(data, "parts", problems), groups, problems)
    links = _links(_table(data, "links", problems), parts, problems)
    runs = _runs(_table(data, "runs", problems), parts, links, problems)
    if data.get("shape", "wide") not in SHAPES:
        problems.append(f'"shape" is "{data["shape"]}". Use one of: {", ".join(SHAPES)}.')
    audience = _audience(_table(data, "audience", problems), problems)
    for id_, look in _table(data, "looks", problems).items():
        if not PART_ID.match(id_) or not isinstance(look, dict):
            problems.append(f'Look "{id_}" needs a plain id and must be an object.')
    places = _places(_table(data, "places", problems), parts, problems)
    if (speed := data.get("speed", "medium")) not in SPEEDS:
        problems.append(
            f'"speed" is "{speed}". It must be {", ".join(SPEEDS[:-1])} or {SPEEDS[-1]}.'
        )
    if (language := str(data.get("language", ENGLISH))) not in FILES:
        problems.append(f'"language" is "{language}". Use one of: {", ".join(FILES)}.')
        language = ENGLISH
    if not parts:
        problems.append("There are no parts, so there is nothing to draw.")
    inner = _inner(data, parts, language, problems)
    if problems:
        raise DrawingError(problems)
    drawing = Drawing(
        title=str(data.get("title") or "Untitled"),
        question=str(data.get("question") or ""),
        parts=parts,
        links=links,
        groups=groups,
        runs=runs,
        look=data.get("look") or {},
        looks=data.get("looks") or {},
        audience=audience,
        places=places,
        show=str(data.get("show") or ""),
        times=str(data.get("times") or ""),
        shape=str(data.get("shape") or "wide"),
        sizes=data["sizes"] if isinstance(data.get("sizes"), int) else 1,
        source=data,
        speed=speed,
        language=language,
        inside=data.get("inside", "ask"),
        inner=inner,
    )
    drawing.more = tables(data, drawing, problems)
    if problems:
        raise DrawingError(problems)
    with speaking(language):
        settle(drawing)
    return drawing


def _inner(data, parts, language, problems):
    """The smaller drawings: {id: Drawing}. They share the times and the language of the big one,
    and `levels` in `nest.py` gives them its look."""
    found, shared = {}, {"times": data.get("times"), "language": language}
    for id_, entry in _table(data, "inner", problems).items():
        if not PART_ID.match(id_) or not isinstance(entry, dict):
            problems.append(f'Inner drawing "{id_}" needs a plain id and must be an object.')
            continue
        if own := [name for name in SHARED if name in entry]:
            problems.append(
                f'Inner drawing "{id_}" has its own "{own[0]}". Write it once, on top of the file.'
            )
            continue
        holder = next((part.name for part in parts.values() if part.inside == id_), id_)
        try:
            found[id_] = plain({"title": holder, **entry, **shared})
        except DrawingError as error:
            problems += [f'In "{id_}": {line}' for line in error.problems]
            continue
        found[id_].source = entry
    return found


def _nested(drawing):
    """What is wrong between a drawing and the smaller ones: one plain sentence for each thing."""
    if len(drawing.inner) > MOST_PLACES:
        return [_too_many(len(drawing.inner))]
    found, used = [], set()

    def look(one, name, way):
        """One drawing. Each is looked at once, also when many boxes hold it."""
        where = f'In "{name}": ' if name else ""
        for part in one.parts.values():
            holds = part.inside
            if holds is None:
                continue
            if holds not in drawing.inner:
                found.append(
                    f'{where}Part "{part.id}" holds "{holds}", but "inner" has no such drawing.'
                )
                continue
            if holds in way:
                loop = " > ".join([*way[way.index(holds) :], holds])
                found.append(f'"{holds}" is inside itself: {loop}.')
            elif holds not in used:
                used.add(holds)
                look(drawing.inner[holds], holds, [*way, holds])
        for run in one.runs.values():
            for step in run.steps:
                holds = one.parts[step.part].inside if step.part else None
                here = f'{where}Run "{run.id}", step {step.number}'
                if step.run and not holds:
                    found.append(f'{here}: "run" needs a step on a part that holds a drawing.')
                elif (
                    step.run
                    and holds in drawing.inner
                    and step.run not in drawing.inner[holds].runs
                ):
                    found.append(f'{here}: "{holds}" has no run "{step.run}".')
        for link in one.links.values():
            for word, door, end in (
                ("leaves", link.leaves, link.start),
                ("enters", link.enters, link.end),
            ):
                inside = drawing.inner.get(one.parts[end].inside)
                if door and (not inside or door not in inside.parts):
                    found.append(
                        f'{where}Link "{link.key}" {word} "{door}", but "{end}" has no such part '
                        "inside."
                    )

    if drawing.inner or any(part.inside for part in drawing.parts.values()):
        look(drawing, "", [])
        if not found:
            found += [f'No part holds the drawing "{i}".' for i in drawing.inner if i not in used]
        if not found and (many := _count_places(drawing)) > MOST_PLACES:
            found.append(_too_many(many))
    return list(dict.fromkeys(found))


def _count_places(drawing):
    """How many drawings people can open. One that two boxes hold counts twice, with all inside."""
    known = {}

    def count(one):
        held = [part.inside for part in one.parts.values() if part.inside]
        for id_ in held:
            if id_ not in known:
                known[id_] = 1 + count(drawing.inner[id_])
        return sum(known[id_] for id_ in held)

    return count(drawing)


def _too_many(many):
    return (
        f"There are {many} drawings inside to open, and {MOST_PLACES} is the most for one page. "
        "One that several boxes hold counts each time. Make a page of its own for some of them."
    )


def time_ms(text):
    """Read a time like "40 ms" or "2 days". The answer is in milliseconds."""
    found = TIME.match(str(text).strip())
    if not found:
        raise ValueError(text)
    return float(found[1]) * TIME_MS[found[2].rstrip("s") if len(found[2]) > 2 else found[2]]


def _table(data, name, problems):
    table = data.get(name) or {}
    if isinstance(table, dict):
        return table
    problems.append(f'"{name}" must be an object with one entry for each id.')
    return {}


def _entry(value, where, problems):
    if isinstance(value, str):
        return {"name": value}
    if isinstance(value, dict):
        return value
    problems.append(f"{where} must be a name or an object.")
    return {}


def _facts(entry, where, problems):
    table = entry.get("facts") or {}
    if not isinstance(table, dict):
        problems.append(f"The facts of {where} must be an object.")
        return []
    facts = []
    for name, value in table.items():
        value, source = (
            (list(value) + [None, None])[:2] if isinstance(value, list) else (value, None)
        )
        facts.append(
            Fact(name, None if value in (None, "") else str(value), source and str(source))
        )
    return facts


def _groups(table, problems):
    groups = {}
    for id_, value in table.items():
        plain_id("Group", id_, problems)
        entry = _entry(value, f'Group "{id_}"', problems)
        groups[id_] = Group(id_, str(entry.get("name") or id_), entry.get("in"))
    for group in groups.values():
        seen, up = {group.id}, group.group
        while up is not None:
            if up not in groups:
                problems.append(f'Group "{group.id}" is in "{up}", but that group doesn\'t exist.')
                break
            if up in seen:
                problems.append(f'Group "{group.id}" is inside itself.')
                break
            seen.add(up)
            up = groups[up].group
    return groups


def _parts(table, groups, problems):
    from .more import PART, fields

    parts = {}
    for id_, value in table.items():
        if not PART_ID.match(id_):
            problems.append(f'Part id "{id_}" may only use a-z, 0-9, "-" and "_".')
        entry = _entry(value, f'Part "{id_}"', problems)
        mark = entry.get("is", "work")
        if mark not in MARKS:
            problems.append(f'Part "{id_}" is "{mark}". Use one of: {", ".join(MARKS)}.')
        if entry.get("in") is not None and entry["in"] not in groups:
            problems.append(
                f'Part "{id_}" is in group "{entry["in"]}", but that group doesn\'t exist.'
            )
        parts[id_] = Part(
            id_,
            str(entry.get("name") or id_),
            str(entry.get("kind") or ""),
            mark,
            bool(entry.get("outside")),
            entry.get("in"),
            entry.get("icon"),
            _names(entry, f'Part "{id_}"', problems),
            _word(entry, "inside"),
            _facts(entry, f'part "{id_}"', problems),
            fields(entry, PART, f'Part "{id_}"', problems),
        )
    return parts


def plain_id(what, id_, problems):
    """The id of a group, a run or an entry of a table: no sign in it may end a piece of code."""
    if not PLAIN_ID.fullmatch(id_):
        problems.append(f"{what} id {id_!r} may not hold quotes, <, >, & or a backslash.")


def _word(entry, name):
    return None if entry.get(name) is None else str(entry[name])


def _names(entry, where, problems):
    """The other icons that somebody suggests for a part."""
    names = entry.get("icons") or []
    if isinstance(names, list) and all(isinstance(name, str) for name in names):
        return names
    problems.append(f'{where}: "icons" is a list of names, like ["truck", "box"].')
    return []


def _links(table, parts, problems):
    from .more import LINK, fields

    links = {}
    for key, value in table.items():
        found = LINK_KEY.match(key)
        if not found:
            problems.append(f'Link "{key}" must look like "a > b".')
            continue
        start, end = found[1], found[2]
        for id_ in dict.fromkeys((start, end)):
            if id_ not in parts:
                problems.append(f'Link "{key}" uses "{id_}", but that part doesn\'t exist.')
        if start == end:
            problems.append(
                f'Link "{key}" goes back to the same part. '
                "Write a run step inside the part instead."
            )
        entry = _entry(value, f'Link "{key}"', problems)
        if not isinstance(entry.get("waits", True), bool):
            problems.append(f'"waits" of link "{key}" must be true or false.')
        links[key] = Link(
            key,
            start,
            end,
            str(entry.get("name") or ""),
            entry.get("waits") is not False,
            str(entry.get("answer") or ""),
            _word(entry, "leaves"),
            _word(entry, "enters"),
            _facts(entry, f'link "{key}"', problems),
            fields(entry, LINK, f'Link "{key}"', problems),
        )
    return links


def _runs(table, parts, links, problems):
    runs = {}
    for id_, value in table.items():
        plain_id("Run", id_, problems)
        entry = _entry(value, f'Run "{id_}"', problems)
        steps, splits = _steps(entry.get("steps") or [], f'Run "{id_}"', parts, links, problems)
        if not steps:
            problems.append(f'Run "{id_}" has no steps.')
        if entry.get("start", "click") not in ("click", "auto"):
            problems.append(f'Run "{id_}" can start on "click" or "auto".')
        runs[id_] = Run(
            id_,
            str(entry.get("name") or id_),
            steps,
            _seconds(entry, f'Run "{id_}"', problems),
            entry.get("start", "click"),
            bool(entry.get("repeat")),
            splits,
        )
    return runs


def flat(steps):
    """The steps as (raw step, number, moment, split, way), in the order of the rows.

    Ways that go together share their numbers: 2a, 2b, then 3a. Ways in turn come one by one.
    """
    out, number, moment, split = [], 1, 0, 0
    for raw in steps:
        kind = split_of(raw)
        if not kind:
            out.append((raw, str(number), moment, None, 0))
            number, moment = number + 1, moment + 1
            continue
        ways = [way if isinstance(way, list) else [way] for way in raw[kind]]
        all_ = [(at, w, one) for w, way in enumerate(ways) for at, one in enumerate(way)]
        long = max((len(way) for way in ways), default=0)
        if kind == "together":
            all_.sort(key=lambda one: one[:2])
        for n, (at, w, one) in enumerate(all_):
            when = moment + (at if kind == "together" else n)
            out.append((one, f"{number + at}{chr(97 + w)}", when, split, w))
        number, split = number + long, split + 1
        moment += long if kind == "together" else len(all_)
    return out


def split_of(raw):
    """The word that makes an entry of `steps` a split, or None for a plain step."""
    return next((word for word in WAYS if isinstance(raw, dict) and word in raw), None)


def _steps(table, where, parts, links, problems):
    """All steps in one list, and the splits between them."""
    splits, good = [], []
    for n, raw in enumerate(table, 1):
        kind = split_of(raw)
        if kind:
            found = _split_problems(raw, kind, f"{where}, entry {n}")
            problems += found
            if found:
                continue
            splits.append(Split(kind, raw.get("wait", "all"), len(raw[kind])))
        good.append(raw)
    steps = []
    for raw, number, moment, split, way in flat(good):
        step = _step(raw, f"{where}, step {number}", parts, links, problems)
        step.number, step.moment, step.split, step.way = number, moment, split, way
        if split is not None:
            splits[split].first = splits[split].first or number
        steps.append(step)
    return steps, splits


def _split_problems(raw, kind, where):
    ways = raw[kind]
    if not isinstance(ways, list) or not 2 <= len(ways) <= MOST_WAYS:
        return [f'{where}: "{kind}" needs a list with 2 to {MOST_WAYS} ways.']
    if any(way == [] or not isinstance(way, (dict, list)) for way in ways):
        return [f'{where}: each way of "{kind}" is one step or a list of steps.']
    if any(split_of(one) for way in ways for one in (way if isinstance(way, list) else [way])):
        return [f"{where}: a way can't split again. Let the ways meet first, or make a second run."]
    if raw.get("wait", "all") not in WAITS:
        return [f'{where}: "wait" can be "all" or "first".']
    if kind == "in turn" and raw.get("wait") == "first":
        return [
            f'{where}: ways "in turn" always wait for all. Only "together" can have a first one.'
        ]
    return []


def _places(table, parts, problems):
    """Saved places of parts that are still there: [across, down], and "you" for a fixed one."""
    places = {id_: place for id_, place in table.items() if id_ in parts}
    for id_, place in places.items():
        spot = place[:2] if isinstance(place, list) else []
        if len(spot) < 2 or not all(type(v) in (int, float) and abs(v) < 1e6 for v in spot):
            problems.append(f'The place of "{id_}" must be two numbers, like [240, 120].')
    return places


def _audience(table, problems):
    """Who sees the drawing, and where. The first word of each kind is the usual one."""
    for name, word in table.items():
        if word not in AUDIENCE.get(name, ()):
            problems.append(
                f'"audience" can have "who": {", ".join(AUDIENCE["who"])}, '
                f'and "where": {", ".join(AUDIENCE["where"])}.'
            )
            break
    return {name: table.get(name, words[0]) for name, words in AUDIENCE.items()}


def _step(raw, where, parts, links, problems):
    if not isinstance(raw, dict):
        problems.append(f"{where} must be an object.")
        return Step("")
    step = Step(str(raw.get("say") or ""), run=_word(raw, "run"))
    step.seconds = _seconds(raw, where, problems)
    on = str(raw.get("on") or "")
    if found := STEP_ON.match(on):
        a, way, b, extra = found.groups()
        step.link, step.back = f"{a} > {b}" + (f" #{extra}" if extra else ""), way == "<"
        if step.link not in links:
            problems.append(f'{where} happens on "{on}", but that link doesn\'t exist.')
    elif on in parts:
        step.part = on
    else:
        problems.append(f'{where} needs "on": a part, a link like "a > b", or its answer "a < b".')
    if not step.say:
        problems.append(f'{where} needs "say": one short sentence.')
    if raw.get("takes") is not None:
        try:
            step.takes = time_ms(raw["takes"])
        except ValueError:
            problems.append(
                f'{where} takes "{raw["takes"]}". Write it like "40 ms", "1.5 s" or "2 days".'
            )
    for id_, answer in (raw.get("without") or {}).items():
        found = WITHOUT.match(str(answer))
        if id_ not in parts:
            problems.append(
                f'{where} says what happens without "{id_}", but that part doesn\'t exist.'
            )
        elif not found:
            problems.append(
                f'{where}, without "{id_}": start with "stop" or "go on", '
                'like "go on: the email waits".'
            )
        else:
            step.without[id_] = (found[1], found[2] or "")
    return step


def _seconds(entry, where, problems):
    value = entry.get("seconds")
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= 3600:
        problems.append(f'{where} has "seconds": {json.dumps(value)}. Use a number from 1 to 3600.')
        return None
    return float(value)
