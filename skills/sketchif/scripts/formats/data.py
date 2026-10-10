# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The data as text, with one line for each part, link and step. So Git shows small changes."""

import json


def to_text(data):
    """Write the JSON. Tables open up until their entries are parts, links, runs or steps."""
    return _open(data, 0, ("groups", "parts", "links", "runs", "looks", "places", "checked")) + "\n"


def _open(table, depth, inside=()):
    if not table:
        return "{}"
    pad, rows = "  " * (depth + 1), []
    for key, value in table.items():
        name = f"{pad}{json.dumps(key, ensure_ascii=False)}: "
        if key == "runs" and isinstance(value, dict):
            rows.append(name + _rows(value, depth + 1, _run))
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


def _run(run, depth):
    if not isinstance(run, dict) or not run.get("steps"):
        return _line(run)
    pad, rows = "  " * (depth + 1), []
    for key, value in run.items():
        if key == "steps":
            steps = ",\n".join(f"{pad}  {_line(step)}" for step in value)
            rows.append(f'{pad}"steps": [\n{steps}\n{pad}]')
        else:
            rows.append(f"{pad}{json.dumps(key, ensure_ascii=False)}: {_line(value)}")
    return "{\n" + ",\n".join(rows) + "\n" + "  " * depth + "}"


def _line(value):
    return json.dumps(value, ensure_ascii=False)
