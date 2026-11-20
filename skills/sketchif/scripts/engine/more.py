# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What else a drawing can have: tables beside `runs`, and fields of parts and links.

A new kind of drawing adds one line here and reads its data in a file of its own. `change`, `show`,
`compare` and `check` then know it too.
"""

from collections.abc import Callable
from dataclasses import dataclass


def _nothing(*_):
    return []


@dataclass(frozen=True)
class Table:
    """One table on top of the data. `read(id, entry, drawing, problems)` gives an object with a
    `name`. `problems` and `notes` take (drawing, the objects by id), and `differs` takes (old, new)
    and says what isn't the same. All three give short lines."""

    read: Callable
    problems: Callable = _nothing
    notes: Callable = _nothing
    differs: Callable = _nothing


@dataclass(frozen=True)
class Field:
    """One field of a part or a link. `read(value, where, problems)` gives what the drawing keeps,
    and `words` says it in a comparison."""

    read: Callable
    words: Callable = str


TABLES: dict[str, Table] = {}
PART: dict[str, Field] = {}
LINK: dict[str, Field] = {}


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


def differs(old, new, known):
    """What changed in the own fields of a part or a link."""
    out = []
    for name, field in known.items():
        a, b = (field.words(one[name]) if name in one else "not known" for one in (old, new))
        if a != b:
            out.append(f"{name} was {a}, now {b}")
    return out
