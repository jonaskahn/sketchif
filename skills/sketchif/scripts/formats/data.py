# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The data as text, with one line for each part, link and step. So Git shows small changes."""

import json

from engine.model import split_of
from engine.more import TABLES as MORE

TABLES = ("groups", "parts", "links", "runs", "looks", "places", "checked")


def to_text(data):
    """Write the JSON. Tables open up until their entries are parts, links, runs or steps."""
    return _open(data, 0, (*TABLES, *MORE)) + "\n"


def _open(table, depth, inside=()):
    if not table:
        return "{}"
    pad, rows = "  " * (depth + 1), []
    for key, value in table.items():
        name = f"{pad}{json.dumps(key, ensure_ascii=False)}: "
        if key == "runs" and isinstance(value, dict):
            rows.append(name + _rows(value, depth + 1, _run))
        elif key == "inner" and inside and isinstance(value, dict):
            rows.append(name + _rows(value, depth + 1, _drawing))
        elif key in inside and key in MORE and isinstance(value, dict):
            rows.append(name + _rows(value, depth + 1, _entry))
        elif key in inside and isinstance(value, dict):
            rows.append(name + _open(value, depth + 1))
        else:
            rows.append(name + _line(value))
    return "{\n" + ",\n".join(rows) + "\n" + "  " * depth + "}"


def _rows(table, depth, write):
    pad = "  " * (depth + 1)
    rows = [
        f"{pad}{json.dumps(key, ensure_ascii=False)}: {write(value, depth + 1)}"
        for key, value in table.items()
    ]
    return "{\n" + ",\n".join(rows) + "\n" + "  " * depth + "}" if rows else "{}"


def _drawing(one, depth):
    return _open(one, depth, (*TABLES, *MORE)) if isinstance(one, dict) else _line(one)


def _entry(one, depth):
    """An entry of an own table. When it holds a table itself, that one gets a line for each row."""
    held = [k for k, v in one.items() if _is_table(v)] if isinstance(one, dict) else []
    return _open(one, depth, held) if held else _line(one)


def _is_table(value):
    return isinstance(value, dict) and any(isinstance(one, dict) for one in value.values())


def _run(run, depth):
    if not isinstance(run, dict) or not run.get("steps"):
        return _line(run)
    pad, rows = "  " * (depth + 1), []
    for key, value in run.items():
        if key == "steps":
            steps = ",\n".join(f"{pad}  {_step(step, pad + '  ')}" for step in value)
            rows.append(f'{pad}"steps": [\n{steps}\n{pad}]')
        else:
            rows.append(f"{pad}{json.dumps(key, ensure_ascii=False)}: {_line(value)}")
    return "{\n" + ",\n".join(rows) + "\n" + "  " * depth + "}"


def _step(step, pad):
    """A place where a run splits gets a line for each step of each way."""
    if not (kind := split_of(step)):
        return _line(step)

    def way(steps):
        if not isinstance(steps, list):
            return _line(steps)
        return "[\n" + ",\n".join(f"{pad}    {_line(one)}" for one in steps) + f"\n{pad}  ]"

    rest = "".join(f", {_line(k)}: {_line(v)}" for k, v in step.items() if k != kind)
    ways = ",\n".join(f"{pad}  {way(one)}" for one in step[kind])
    return f"{{ {_line(kind)}: [\n{ways}\n{pad}]{rest} }}"


def _line(value):
    return json.dumps(value, ensure_ascii=False)
