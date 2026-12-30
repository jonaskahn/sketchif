# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What else a drawing can have: tables beside `runs`, and fields of parts and links.

A new kind of drawing adds one line here and reads its data in a file of its own. `change`, `show`,
`compare` and `check` then know it too. This also finds the fields that nothing reads.
"""

from collections.abc import Callable
from dataclasses import dataclass

from . import causes, counts, plan, questions, tree
from .colour import HEX
from .flow import read_process
from .flow_check import flow_differs, flow_notes, flow_problems
from .model import split_of
from .rules import RULES
from .words import called, say


def _nothing(*_):
    return []


@dataclass(frozen=True)
class Table:
    """One table on top of the data. `read(id, entry, drawing, problems)` gives an object with a
    `name`. `problems` and `notes` take (drawing, the objects by id), and `differs` takes (old, new)
    and says what isn't the same. All three give short lines. `facts` takes the objects by id and
    gives (whose, facts) for each one that has facts, so that their sources can be looked up."""

    read: Callable
    problems: Callable = _nothing
    notes: Callable = _nothing
    differs: Callable = _nothing
    facts: Callable = _nothing


@dataclass(frozen=True)
class Field:
    """One field of a part or a link. `read(value, where, problems)` gives what the drawing keeps,
    and `words` says it in a comparison. `facts` gives the values that need a source, and the check
    then asks for them like for any other fact."""

    read: Callable
    words: Callable = str
    facts: Callable = _nothing


@dataclass(frozen=True)
class Kind:
    """A kind of drawing that lives on the map, and what its fields mean together.
    `settle(drawing)` runs once, when everything is read. `problems` and `notes` take the drawing
    and give short lines."""

    settle: Callable = _nothing
    problems: Callable = _nothing
    notes: Callable = _nothing


TABLES: dict[str, Table] = {
    "processes": Table(read_process, flow_problems, flow_notes, flow_differs),
    "plans": Table(plan.read_plan, plan.problems, plan.notes, plan.differs, plan.facts),
}


def _read_size(value, where, problems):
    """A box can be bigger than its words need: `"wide"` or `"large"`."""
    if value in RULES["bigger"]:
        return value
    problems.append(f'{where}: "size" is {" or ".join(RULES["bigger"])}, or missing.')
    return None


def _read_colour(value, where, problems):
    """The number of one of the `fills` of the look, for this box alone, where the first one is 0.
    Or a colour of its own, like "#1F55D6"."""
    if type(value) is int and 0 <= value < RULES["mostFills"]:
        return value
    if isinstance(value, str) and HEX.match(value):
        return value.upper()
    most = RULES["mostFills"] - 1
    problems.append(f'{where}: "colour" is a number from 0 to {most}, or like "#1F55D6".')
    return None


PART: dict[str, Field] = {
    "size": Field(_read_size),
    "colour": Field(_read_colour, lambda n: n if isinstance(n, str) else say("i_fill", n=n + 1)),
    "needs": Field(causes.read_needs, causes.say_needs),
    "count": Field(counts.read_count, facts=counts.count_facts),
}
LINK: dict[str, Field] = {
    "count": Field(counts.read_count, facts=counts.count_facts),
    "why": Field(counts.read_why, counts.say_why, counts.why_facts),
    "share": Field(counts.read_share, lambda one: counts.percent(one.number), counts.share_facts),
}
KINDS: list[Kind] = [
    Kind(counts.settle, counts.problems, counts.notes),
    Kind(notes=tree.notes),
    Kind(problems=questions.problems),
    Kind(problems=causes.problems, notes=causes.notes),
]

KNOWN = {
    "top": {
        *("format", "title", "question", "language", "show", "times", "shape", "speed"),
        "audience",
        *("groups", "parts", "links", "runs", "inside", "inner", "edit"),
        *("look", "looks", "places", "sizes", "checked"),
    },
    "groups": {"name", "in"},
    "parts": {"name", "kind", "is", "outside", "in", "icon", "icons", "facts", "inside"},
    "links": {"name", "answer", "waits", "leaves", "enters", "facts"},
    "runs": {"name", "steps", "seconds", "start", "repeat"},
    "step": {"on", "say", "takes", "seconds", "without", "run"},
    "split": {"wait"},
}


def tables(data, drawing, problems):
    """The entries of every own table: {table: {id: object}}."""
    found = {}
    for name, table in TABLES.items():
        entries = data.get(name) or {}
        if not isinstance(entries, dict):
            problems.append(f'"{name}" must be an object with one entry for each id.')
            continue
        found[name] = {
            id_: table.read(id_, entry, drawing, problems) for id_, entry in entries.items()
        }
    return found


def fields(entry, known, where, problems):
    """The own fields of one part or link: {field: value}. A field that is missing isn't there."""
    return {
        name: field.read(entry[name], where, problems)
        for name, field in known.items()
        if entry.get(name) is not None
    }


def settle(drawing):
    """Let the own fields say what they mean together."""
    for kind in KINDS:
        kind.settle(drawing)


def facts(owner):
    """The facts of a part or a link, and the values of its own fields that need a source."""
    known = {**PART, **LINK}
    own = (known[name].facts(value) for name, value in owner.more.items() if name in known)
    return [*owner.facts, *(fact for some in own for fact in some)]


def problems(drawing):
    """What the own tables and fields say must be fixed."""
    found = [line for n, t in TABLES.items() for line in t.problems(drawing, drawing.more[n])]
    return found + [line for kind in KINDS for line in kind.problems(drawing)]


def notes(drawing):
    """What the own tables and fields don't know yet."""
    found = [line for n, t in TABLES.items() for line in t.notes(drawing, drawing.more[n])]
    return found + [line for kind in KINDS for line in kind.notes(drawing)]


def table_facts(drawing):
    """The facts in the own tables: (whose, facts)."""
    return [one for n, t in TABLES.items() for one in t.facts(drawing.more[n])]


def differs(old, new, known):
    """What changed in the own fields of a part or a link."""
    out = []
    for name, field in known.items():
        a, b = (field.words(one[name]) if name in one else say("unknown") for one in (old, new))
        if a != b:
            out.append(say("diff_was", x=called("field", name), a=a, b=b))
    return out


def unknown(data):
    """The fields that nothing reads, like "parts.api.colour". Without a word, a typing mistake
    would look like an answer."""
    known = {
        **KNOWN,
        "top": KNOWN["top"] | set(TABLES),
        "parts": KNOWN["parts"] | set(PART),
        "links": KNOWN["links"] | set(LINK),
    }
    found = [name for name in data if name not in known["top"]]
    for table in ("groups", "parts", "links", "runs"):
        for id_, entry in (data.get(table) or {}).items():
            if isinstance(entry, dict):
                found += [f"{table}.{id_}.{name}" for name in entry if name not in known[table]]
    for id_, run in (data.get("runs") or {}).items():
        for n, step in enumerate(run.get("steps") or [] if isinstance(run, dict) else [], 1):
            found += [f"runs.{id_}, entry {n}: {name}" for name in _strange(step, known)]
    return found


def _strange(step, known):
    kind = split_of(step)
    if not kind:
        return [name for name in step if name not in known["step"]]
    ways = [way if isinstance(way, list) else [way] for way in step[kind]]
    own = [name for name in step if name not in known["split"] | {kind}]
    return own + [name for way in ways for one in way for name in _strange(one, known)]
