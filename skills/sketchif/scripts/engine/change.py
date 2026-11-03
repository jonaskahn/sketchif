# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Small changes instead of whole files.

A change is a piece of the drawing: null removes something.
"""

import copy

from .model import LINK_KEY, STEP_ON, flat, split_of

TABLES = ("parts", "links", "groups", "runs", "looks")


def change(data, patch):
    """Change the short form. Returns the new data and one line for each thing that changed."""
    before, after = data, _merge(copy.deepcopy(data), patch)
    said = []
    gone = set(before.get("parts") or {}) - set(after.get("parts") or {})
    for id_ in gone:
        (after.get("places") or {}).pop(id_, None)
    for key in [
        k for k in after.get("links") or {} if (m := LINK_KEY.match(k)) and {m[1], m[2]} & gone
    ]:
        if key in (before.get("links") or {}):
            del after["links"][key]
    links = {(m[1], m[2], m[3]) for k in after.get("links") or {} if (m := LINK_KEY.match(k))}
    for id_, run in list((after.get("runs") or {}).items()):
        steps = run.get("steps") or [] if isinstance(run, dict) else []
        kept = _kept(steps, lambda step: _possible(step, gone, links, before))
        for step, *_ in flat(kept):
            for part in gone & set(step.get("without") or {}):
                del step["without"][part]
        lost = _count(steps) - _count(kept)
        if lost:
            said.append(f'run "{id_}": steps removed with their part or link: {lost}')
            run["steps"] = kept
            if not kept:
                del after["runs"][id_]
        old = (before.get("runs") or {}).get(id_)
        was = _count(old.get("steps") or []) if isinstance(old, dict) else 0
        if was > _count(steps):
            said.append(f'run "{id_}": it had {was} steps, and now it has {_count(steps)}')
    for table in TABLES:
        old, new = before.get(table) or {}, after.get(table) or {}
        said += [f"{table}: added {k}" for k in new if k not in old]
        said += [f"{table}: removed {k}" for k in old if k not in new]
        said += [
            f"{table}: changed {k}"
            for k in new
            if k in old
            and old[k] != new[k]
            and not any(line.startswith(f'run "{k}"') for line in said)
        ]
    said += [
        f"{k}: changed"
        for k in ("title", "question", "times", "speed", "inside", "look", "audience", "places")
        if before.get(k) != after.get(k) and k in patch
    ]
    return after, said


def piece(data, id_=None):
    """The data that matters for one id: the entry, its links and the runs that use it."""
    if id_ is None:
        hidden = ("places", "sizes", "look", "looks", "checked")
        return {k: v for k, v in data.items() if k not in hidden}
    if id_ in (data.get("runs") or {}):
        return {"runs": {id_: data["runs"][id_]}}
    if id_ in (data.get("links") or {}):
        return {"links": {id_: data["links"][id_]}}
    if id_ not in (data.get("parts") or {}):
        raise KeyError(id_)
    links = {
        k: v
        for k, v in (data.get("links") or {}).items()
        if (m := LINK_KEY.match(k)) and id_ in (m[1], m[2])
    }
    return {"parts": {id_: data["parts"][id_]}, "links": links}


def _merge(target, patch):
    if not isinstance(patch, dict):
        return copy.deepcopy(patch)
    target = (
        {"name": target} if isinstance(target, str) else target if isinstance(target, dict) else {}
    )
    for key, value in patch.items():
        if value is None and key in target:
            del target[key]
        elif value is not None:
            fits = isinstance(value, dict) and key in target
            target[key] = _merge(target[key], value) if fits else copy.deepcopy(value)
    return target


def _ways(raw):
    """The ways of a split, each one as a list of steps. Wrong data has none."""
    ways = raw[split_of(raw)]
    ways = [way if isinstance(way, list) else [way] for way in ways if way]
    return ways if all(isinstance(one, dict) for way in ways for one in way) else []


def _count(steps):
    return sum(sum(map(len, _ways(raw))) if split_of(raw) else 1 for raw in steps)


def _kept(steps, good):
    """The steps that are still possible. A split with one way left is a plain list again."""
    out = []
    for raw in steps:
        kind = split_of(raw)
        if not kind:
            out += [raw] if good(raw) else []
            continue
        ways = [left for way in _ways(raw) if (left := [one for one in way if good(one)])]
        if len(ways) > 1 or not _ways(raw):
            out.append({**raw, kind: ways or raw[kind]})
        else:
            out += ways[0] if ways else []
    return out


def _possible(step, gone, links, before):
    on = str(step.get("on") or "")
    found = STEP_ON.match(on)
    if not found:
        return on not in gone
    a, _, b, extra = found.groups()
    was = {(m[1], m[2], m[3]) for k in before.get("links") or {} if (m := LINK_KEY.match(k))}
    return (a, b, extra) in links or (a, b, extra) not in was
