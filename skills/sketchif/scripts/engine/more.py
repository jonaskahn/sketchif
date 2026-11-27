# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What else a drawing can have: tables beside `runs`, and fields of parts and links.

A new kind of drawing adds one line here and reads its data in a file of its own. `change`, `show`,
`compare` and `check` then know it too. This also finds the fields that nothing reads.
"""

from collections.abc import Callable
from dataclasses import dataclass

from . import plan
from .flow import read_process
from .flow_check import flow_differs, flow_notes, flow_problems
from .model import split_of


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
    and `words` says it in a comparison."""

    read: Callable
    words: Callable = str


TABLES: dict[str, Table] = {
    "processes": Table(read_process, flow_problems, flow_notes, flow_differs),
    "plans": Table(plan.read_plan, plan.problems, plan.notes, plan.differs, plan.facts),
}
PART: dict[str, Field] = {}
LINK: dict[str, Field] = {}

KNOWN = {
    "top": {
        *("format", "title", "question", "show", "times", "shape", "speed", "audience"),
        *("groups", "parts", "links", "runs", "inside", "inner"),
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


def problems(drawing):
    """What the own tables say must be fixed."""
    return [line for n, t in TABLES.items() for line in t.problems(drawing, drawing.more[n])]


def notes(drawing):
    """What the own tables don't know yet."""
    return [line for n, t in TABLES.items() for line in t.notes(drawing, drawing.more[n])]


def facts(drawing):
    """The facts in the own tables: (whose, facts)."""
    return [one for n, t in TABLES.items() for one in t.facts(drawing.more[n])]


def differs(old, new, known):
    """What changed in the own fields of a part or a link."""
    out = []
    for name, field in known.items():
        a, b = (field.words(one[name]) if name in one else "not known" for one in (old, new))
        if a != b:
            out.append(f"{name} was {a}, now {b}")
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
