# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Is every value of the right kind: a text, a list or an object? The rest of the code and the page
then needn't ask again. A number where a text belongs, like a name 2027, becomes that text."""

import re

TEXTS = {
    "groups": ("name", "in"),
    "parts": ("name", "kind", "is", "in", "icon", "inside"),
    "links": ("name", "answer", "leaves", "enters"),
    "runs": ("name",),
    "processes": ("name",),
    "plans": ("name",),
}
STRANGE = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]")  # no file can keep these


def misfits(data):
    """One line for each value of a wrong kind. An entry of a table that is no object has its own
    line in the file that reads it."""
    if not isinstance(data, dict):
        return []
    if strange := _strange(data, ""):
        return [f"{strange} holds a sign that a file can't keep. Write it again without it."]
    found = _texts(data, ("title", "question", "show", "times"), "The drawing")
    found += [
        f'"{table}" must be an object with one entry for each id.'
        for table in TEXTS
        if data.get(table) and not isinstance(data[table], dict)
    ]
    for table, names in TEXTS.items():
        found += _order(table, data.get(table))
        for id_, entry in _dicts(data.get(table)):
            where = f'{table}, "{id_}"'
            found += _texts(entry, names, where)
            if table == "runs":
                found += _run(entry.get("steps"), where)
            if table == "plans":
                found += _order(f"plans, {id_}", entry.get("rows"))
                for row, one in _dicts(entry.get("rows")):
                    own = f'{where}, row "{row}"'
                    found += _texts(one, ("name", "by", "part"), own)
                    after = one.get("after")
                    if isinstance(after, list) and not all(isinstance(id_, str) for id_ in after):
                        found.append(f'{own}: "after" is a list of rows, like ["design"].')
    return found


def _order(table, entries):
    """A page puts ids that are only a number first, and the smallest of them on top."""
    ids = [*entries] if _is(entries, dict) and table not in ("groups", "parts", "links") else []
    numbers = [id_ for id_ in ids if re.fullmatch("0|[1-9][0-9]{0,8}", id_)]
    if ids[: len(numbers)] == sorted(numbers, key=int):
        return []
    return [
        f"{table}: the ids {', '.join(numbers)} are only numbers, and the page would change their "
        f'order. Write a letter before them, like "r{numbers[0]}".'
    ]


def _dicts(table):
    return [one for one in table.items() if isinstance(one[1], dict)] if _is(table, dict) else []


def _is(value, kind):
    return isinstance(value, kind)


def _texts(entry, names, where):
    found = []
    for name in names:
        value = entry.get(name)
        if _is(value, (int, float)) and not _is(value, bool):
            entry[name] = str(value)
        elif value is not None and not _is(value, str):
            found.append(f'{where}: "{name}" must be a text.')
    return found


def _run(steps, where):
    if steps is not None and not _is(steps, list):
        return [f'{where}: "steps" must be a list.']
    found = []
    for step in _steps(steps):
        found += _texts(step, ("on", "say", "run"), where)
        if step.get("without") is not None and not _is(step["without"], dict):
            found.append(f'{where}: "without" must be an object with an answer for each part.')
    return found


def _steps(steps):
    """Every step, also those of ways that go together."""
    for one in steps or ():
        if _is(one, list):
            yield from _steps(one)
        elif _is(one, dict):
            yield one
            yield from (step for way in one.values() if _is(way, list) for step in _steps(way))


def _strange(value, where):
    """The first place with a sign that no file can keep, or None."""
    if _is(value, str):
        return (where or "A text") if STRANGE.search(value) else None
    if _is(value, dict):
        for name, one in value.items():
            if STRANGE.search(str(name)):
                return f"A name in {where or 'the drawing'}"
            if found := _strange(one, f"{where}, {name}" if where else str(name)):
                return found
    if _is(value, list):
        return next((found for one in value if (found := _strange(one, where))), None)
    return None
