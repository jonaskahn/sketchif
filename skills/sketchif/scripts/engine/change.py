# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Small changes instead of whole files.

A change is a piece of the drawing: null removes something.
"""

import copy

from .kinds import misfits
from .model import LINK_KEY, STEP_ON, DrawingError, flat, split_of
from .more import TABLES as MORE

TABLES = ("parts", "links", "groups", "runs", "looks")


def change(data, patch):
    """Change the short form. Returns the new data and one line for each thing that changed."""
    before, after = data, _merge(copy.deepcopy(data), patch)
    inner = after.get("inner") if isinstance(after.get("inner"), dict) else {}
    if wrong := [line for one in (after, *inner.values()) for line in misfits(one)]:
        raise DrawingError(wrong)
    said = _tidy(before, after, patch)
    if not isinstance(after.get("inner"), dict):
        return after, said
    old = before.get("inner") or {}
    lost, ended = ({id_: set() for id_ in after["inner"]} for _ in range(2))
    for id_, one in after["inner"].items():
        if id_ in old and isinstance(one, dict) and isinstance(old[id_], dict):
            lost[id_] = set(old[id_].get("parts") or {}) - set(one.get("parts") or {})
            more = (patch.get("inner") or {}).get(id_) or {}
            said += [f"inner {id_}: {line}" for line in _tidy(old[id_], one, more)]
            ended[id_] = set(old[id_].get("runs") or {}) - set(one.get("runs") or {})
    # A drawing goes with the last box that holds it, and a door goes with its part.
    all_ = [after, *(one for one in after["inner"].values() if isinstance(one, dict))]
    for one in all_:
        _doors(one, lost)
    for one, was in (
        (after, before),
        *((after["inner"][id_], old[id_]) for id_ in lost if id_ in old),
    ):
        _emptied(one, _holds(was).keys() - _holds(one).keys(), ended)
    while loose := set(after["inner"]) & set(old) - {h for one in all_ for h in _held(one)}:
        for id_ in sorted(loose):
            all_.remove(after["inner"].pop(id_))
            said.append(f"inner: removed {id_}")
    said += [f"inner: added {id_}" for id_ in after["inner"] if id_ not in old]
    if isinstance(after.get("inside"), dict) and "inside" not in patch:
        _answers(after)
    if not after["inner"]:
        del after["inner"]
    return after, said


def _holds(one):
    """Which part holds which drawing: {part id: inner id}."""
    parts = one.get("parts") or {}
    return {k: v["inside"] for k, v in parts.items() if isinstance(v, dict) and v.get("inside")}


def _held(one):
    return set(_holds(one).values())


def _doors(one, lost):
    held = _holds(one)
    for key, link in (one.get("links") or {}).items():
        ends = LINK_KEY.match(key)
        for door, end in (("leaves", 1), ("enters", 2)) if ends and isinstance(link, dict) else ():
            if link.get(door) in lost.get(held.get(ends[end]), ()):
                del link[door]


def _emptied(one, boxes, ended):
    """A box that holds no drawing any more has no doors, and no run inside for its steps. And no
    step opens a run that isn't there any more: `ended` has those of each drawing inside."""
    held = _holds(one)
    for key, link in (one.get("links") or {}).items():
        ends = LINK_KEY.match(key)
        for door, end in (("leaves", 1), ("enters", 2)) if ends and isinstance(link, dict) else ():
            if ends[end] in boxes:
                link.pop(door, None)
    for run in (one.get("runs") or {}).values():
        for step, *_ in flat(run.get("steps") or [] if isinstance(run, dict) else []):
            on = step.get("on")
            if on in boxes or step.get("run") in ended.get(held.get(on), ()):
                step.pop("run", None)


def _answers(after):
    """Settings for places that aren't there any more go away."""

    def there(path):
        if path == "*":
            return True
        one = after
        for id_ in path.split("/"):
            one = after["inner"].get(_holds(one).get(id_)) if one else None
        return one is not None

    after["inside"] = {path: say for path, say in after["inside"].items() if there(path)}


def _tidy(before, after, patch):
    """One drawing after a change: what belonged to a part that is gone goes too."""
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
    _named(before, after, gone)
    for table in (*TABLES, *MORE):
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
        for k in (
            *("title", "question", "language", "times", "speed", "inside", "look", "audience"),
            "places",
        )
        if before.get(k) != after.get(k) and k in patch
    ]
    return said


def _named(before, after, gone):
    """A process and a plan let go of the parts and runs that aren't there any more."""
    runs, groups = (
        set(before.get(name) or {}) - set(after.get(name) or {}) for name in ("runs", "groups")
    )
    processes, plans = (_dicts(after.get(name)) for name in ("processes", "plans"))
    for id_, one in processes.items():
        if isinstance(one.get("runs"), list):
            one["runs"] = [run for run in one["runs"] if run not in runs]
            if not one["runs"]:
                del after["processes"][id_]
        asks = _dicts(one.get("asks"))
        for key in [key for key in one.get("asks") or {} if key.split(" ")[0] in gone]:
            del one["asks"][key]
        for ask in asks.values():
            for run in runs & set(ask.get("ways") or {}):
                del ask["ways"][run]
    for plan in plans.values():
        for row in _dicts(plan.get("rows")).values():
            for name in ("by", "part"):
                if row.get(name) in gone | groups:
                    del row[name]


def _dicts(table):
    """The entries of a table that are objects."""
    table = table if isinstance(table, dict) else {}
    return {id_: one for id_, one in table.items() if isinstance(one, dict)}


def piece(data, id_=None):
    """The data that matters for one id: the entry, its links and the runs that use it. An id like
    "sched/good" is in the drawing that "sched" holds, and a part comes with what it holds."""
    if id_ is None:
        return _bare(data)
    if id_ in ("look", "looks") and id_ not in (data.get("parts") or {}):
        looks = data.get(id_) or {}
        return {id_: light(looks) if id_ == "look" else {k: light(v) for k, v in looks.items()}}
    inner, whole = data.get("inner") or {}, id_
    *way, id_ = id_.split("/") if id_ not in (data.get("links") or {}) else (id_,)
    for step in way:
        data = inner.get(_holds(data).get(step))
        if data is None:
            raise KeyError(whole)
    if id_ in (data.get("runs") or {}):
        return {"runs": {id_: data["runs"][id_]}}
    if id_ in (data.get("links") or {}):
        return {"links": {id_: data["links"][id_]}}
    if id_ not in (data.get("parts") or {}):
        for table in MORE:
            if id_ in (data.get(table) or {}):
                return {table: {id_: data[table][id_]}}
        raise KeyError(whole)
    links = {
        k: v
        for k, v in (data.get("links") or {}).items()
        if (m := LINK_KEY.match(k)) and id_ in (m[1], m[2])
    }
    found = {"parts": {id_: data["parts"][id_]}, "links": links}
    if holds := _holds(data).get(id_):
        found["inner"] = {holds: piece(inner.get(holds) or {})}
    return found


def _bare(data):
    """The drawing without its look and without what the script writes, at every level."""
    hidden = ("places", "sizes", "look", "looks", "checked")
    left = {k: v for k, v in data.items() if k not in hidden}
    if isinstance(inner := left.get("inner"), dict):
        left["inner"] = {k: _bare(v) if isinstance(v, dict) else v for k, v in inner.items()}
    return left


def light(look):
    """A look without the copies of its files. `make` finds them in the project."""
    look = dict(look)
    if isinstance(look.get("icons"), dict):
        look["icons"] = {k: _light(v, "file", "copy", "wide") for k, v in look["icons"].items()}
    if isinstance(look.get("packs"), dict):
        look["packs"] = {k: _light(v, "licence", "notice") for k, v in look["packs"].items()}
    if isinstance(look.get("fonts"), dict):
        look["fonts"] = {k: _light(v, "licence", "text") for k, v in look["fonts"].items()}
        for font in look["fonts"].values():
            if isinstance(font, dict) and isinstance(font.get("files"), list):
                font["files"] = [_light(one, "file", "copy") for one in font["files"]]
    return look


def _light(one, name, *copies):
    if not isinstance(one, dict):
        return one
    return {k: v for k, v in one.items() if not one.get(name) or k not in copies}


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
