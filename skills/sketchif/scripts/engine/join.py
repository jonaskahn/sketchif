# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Two people changed the same drawing: one on its page, and one in its data.

The page knows what it was before (`was`) and what people did since (`patch`). So each change is
one of three things: the data still has the old value, and takes the new one. It has the new one
already. Or it has something else, and then nobody can say which one is right but the user.
`change.js` has the same rule for the page, and `bring.py` uses it for files of other tools.
"""

import copy
from dataclasses import dataclass, field

from .change import change

GONE = object()
SIDES = ("page", "data")


@dataclass
class Joined:
    """The data with the changes, how many there were, what else went with them, the clashes as
    (path, before, page, data), and what has no place in the data any more."""

    data: dict
    took: int = 0
    said: list[str] = field(default_factory=list)
    clashes: list[tuple] = field(default_factory=list)
    lost: list[str] = field(default_factory=list)


def join(data, edits, page, prefer=None):
    """Put what people changed on a page into the data. `page` is the newest data of that page, and
    `prefer` says who is right when both changed the same: "page" or "data"."""
    out, patch = Joined(data), {}
    for path, old, new in sorted(_leaves(edits["patch"], edits["was"]), key=_order):
        now = get(data, path)
        if same(now, new) or _of_the_page(data, path):
            continue
        free = "places" in path or same(now, old)
        if new is not GONE and (gone := missing(data, patch, path, new)):
            if prefer:
                out.lost.append(f"{way(path)}, because {gone} is gone")
            else:
                out.clashes.append((path, old, new, GONE))
        elif not (free or prefer):
            out.clashes.append((path, old, new, now))
        elif free or prefer == "page":
            put(patch, path, None if new is GONE else new)
            out.took += 1
    if patch and not out.clashes:
        out.data, out.said = change(data, patch)
        _rest(out.data, page)
    return out


def _leaves(patch, was, path=()):
    """Every single change: (path, before, after). A table that was there before goes on inside."""
    for key, new in patch.items():
        old = was.get(key)
        if isinstance(new, dict) and isinstance(old, dict):
            yield from _leaves(new, old, (*path, key))
        elif key != "sizes":
            yield (*path, key), GONE if old is None else old, GONE if new is None else new


def _order(change_):
    """Groups come before the boxes in them, and boxes before their arrows and places."""
    steps = ("inner", "groups", "parts", "links", "runs", "places")
    path = change_[0]
    table = path[2] if path[0] == "inner" and len(path) > 2 else path[0]
    return steps.index(table) if table in steps else len(steps)


def _of_the_page(data, path):
    """Data from before 0.12 may have no look. Then it takes the whole one from the page."""
    return path[0] in ("look", "looks") and path[0] not in data


def _rest(data, page):
    """What the page has and the data never had: the look, and the places of all boxes, so that no
    box jumps because another one was moved by hand."""
    for name in ("look", "looks"):
        if page.get(name) and name not in data:
            data[name] = copy.deepcopy(page[name])
    inner = page.get("inner") or {}
    pairs = [(data, page), *((one, inner.get(id_)) for id_, one in _inner(data).items())]
    for one, other in pairs:
        if other and other.get("places"):
            there = {id_: at for id_, at in other["places"].items() if id_ in one["parts"]}
            one["places"] = {**there, **(one.get("places") or {})}
            one["sizes"] = other.get("sizes") or one.get("sizes")


def _inner(data):
    return data.get("inner") or {}


# ---------- places in the data, by their path ----------


def full(entry):
    """The long form of a part, a group or an arrow."""
    return {"name": entry} if isinstance(entry, str) else entry if isinstance(entry, dict) else {}


def get(data, path):
    """The value at a place of the data, or GONE."""
    for step in path:
        data = full(data) if isinstance(data, str) else data
        if not isinstance(data, dict) or step not in data:
            return GONE
        data = data[step]
    return data


def dig(patch, path):
    for step in path:
        patch = (patch or {}).get(step)
    return patch


def put(patch, path, value):
    *way, last = path
    for step in way:
        patch = patch.setdefault(step, {})
    patch[last] = value


def same(one, two):
    """Short and full forms say the same."""

    def plain(value):
        if value is GONE or value is None:
            return None
        if isinstance(value, dict):
            value = {k: plain(v) for k, v in value.items() if v not in (None, "", {})}
            return value["name"] if set(value) == {"name"} else value
        return value

    return plain(one) == plain(two)


def missing(data, patch, path, new):
    """What a change needs and the drawing has no more: the entry around a field, the ends of an
    arrow, or a group."""
    needs, n = [], 0
    while n < len(path) - 1:
        if path[n] not in ("parts", "links", "groups", "runs", "inner"):
            break
        if n + 2 < len(path):
            needs.append(path[: n + 2])
        n += 2
    around = path[:2] if path[0] == "inner" else ()
    if path[-2:-1] == ("links",) and new is not GONE:
        needs += [(*around, "parts", end) for end in path[-1].split(" #")[0].split(" > ")]
    if path[-2:-1] == ("places",):
        needs.append((*path[:-2], "parts", path[-1]))
    up = new.get("in") if isinstance(new, dict) else new if path[-1] == "in" else None
    if isinstance(up, str):
        needs.append((*around, "groups", up))
    lost = [need for need in needs if get(data, need) is GONE and not dig(patch, need)]
    return f'"{lost[0][-1]}"' if lost else ""


def way(path):
    return " > ".join(map(str, path))
