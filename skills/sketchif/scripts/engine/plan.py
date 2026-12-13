# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A plan over time: when each task runs, what it waits for, and what moves when one is late.

A plan is a table of rows. A row is a task with a length, or a point in time. Its place comes from
its own date or from the rows that it waits for. `plan.js` has the same rules for the page, and
`plan.test.js` compares both.
"""

import re
from calendar import monthrange
from dataclasses import dataclass, field
from datetime import date, timedelta

from .model import PART_ID, TIME, DrawingError, Fact
from .nest import places as all_places
from .nest import under
from .words import say

DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
DAYS, MONTHS = {"day": 1, "week": 7}, {"month": 1, "year": 12}
FIRST_YEAR, LAST_YEAR = 1900, 2999
LONGEST = 100  # years
FIELDS = {"name", "by", "part", "after", "from", "on", "takes"}
MANY = 40


@dataclass
class Row:
    """One line of a plan. `fixed` is the date from `from` or `on`, and `point` says that it has no
    length. `takes` is (number, unit), or None when nobody said it. `leads` is true when another row
    waits for this one."""

    id: str
    name: str
    by: str | None = None
    part: str | None = None
    after: list[str] = field(default_factory=list)
    fixed: date | None = None
    point: bool = False
    takes: tuple[int, str] | None = None
    fact: Fact | None = None
    leads: bool = False


@dataclass
class Plan:
    """The rows by id, each one after everything that it waits for. `strange` are the fields that
    nothing reads."""

    id: str
    name: str
    rows: dict[str, Row]
    strange: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Place:
    """Where a row stands. The next one can start on `end`. People read `last`: it's the last day
    of the work, or the day of a point. `open` means that nobody knows the length."""

    start: date
    end: date
    last: date
    open: bool = False


# ---------- reading ----------


def read_plan(id_, entry, drawing, problems):
    """One entry of `plans`."""
    where, name = f'Plan "{id_}"', id_
    rows = entry.get("rows") if isinstance(entry, dict) else None
    if not isinstance(rows, dict) or not rows:
        problems.append(f'{where} needs "rows": an object with one entry for each task.')
        return Plan(id_, str(name), {})
    before = len(problems)
    problems += [
        f'{where}: the id "{one}" may only use a-z, 0-9, "-" and "_".'
        for one in (id_, *rows)
        if not PART_ID.match(one)
    ]
    name = str(entry.get("name") or id_)
    strange = [f"plans.{id_}.{one}" for one in entry if one not in ("name", "rows")]
    found = {}
    for row, value in rows.items():
        value = {"name": value} if isinstance(value, str) else value
        if not isinstance(value, dict):
            problems.append(f'{where}, row "{row}" must be a name or an object.')
            continue
        strange += [f"plans.{id_}.{row}.{one}" for one in value if one not in FIELDS]
        found[row] = _row(row, value, rows, drawing, f'{where}, row "{row}"', problems)
    for row in found.values():
        row.leads = any(row.id in one.after for one in found.values())
    plan = Plan(id_, name, found, strange)
    if len(problems) == before:
        plan.rows = _ordered(found, where, problems)
    if len(problems) == before:
        _whole(plan, where, problems)
    return plan


def _row(id_, entry, rows, drawing, where, problems):
    row = Row(id_, str(entry.get("name") or id_), entry.get("by"), entry.get("part"))
    if row.by is not None and row.by not in drawing.parts and row.by not in drawing.groups:
        problems.append(f'{where} is by "{row.by}", but there is no such part or group.')
    if row.part is not None and row.part not in drawing.parts:
        problems.append(f'{where} is about "{row.part}", but that part doesn\'t exist.')
    after = entry.get("after") or []
    if not isinstance(after, list):
        problems.append(f'{where}: "after" must be a list, like ["design"].')
        after = []
    for one in after:
        if one not in rows:
            problems.append(f'{where} waits for "{one}", but the plan has no such row.')
    row.after = list(dict.fromkeys(str(one) for one in after))
    if entry.get("from") is not None and entry.get("on") is not None:
        problems.append(f'{where} has "from" and "on". A task has "from", and a point has "on".')
    if entry.get("on") is not None and entry.get("takes") is not None:
        problems.append(
            f'{where} has "on" and "takes". A task that takes time begins "from" a day.'
        )
    row.point = entry.get("on") is not None
    for name in ("from", "on"):
        if entry.get(name) is not None:
            row.fact = _date(name, entry[name], where, problems)
            row.fixed = row.fact.value and date.fromisoformat(row.fact.value)
    if entry.get("takes") is not None:
        row.takes = length(entry["takes"])
        row.point = bool(row.takes) and row.takes[0] == 0
        if row.takes is None:
            problems.append(
                f'{where} takes "{entry["takes"]}". A plan counts in whole days, weeks, months or '
                'years, like "6 weeks".'
            )
    return row


def _date(name, value, where, problems):
    """A date with its source, like every other fact."""
    value, source = (list(value) + [None, None])[:2] if isinstance(value, list) else (value, None)
    if value in (None, ""):
        return Fact(name, None, None)
    if not _is_date(str(value)):
        problems.append(
            f'{where}: "{value}" isn\'t a day in the calendar. Write it like "2027-01-04".'
        )
        value = None
    return Fact(name, value and str(value), source and str(source))


def _is_date(text):
    if not DATE.fullmatch(text):
        return False
    try:
        return FIRST_YEAR <= date.fromisoformat(text).year <= LAST_YEAR
    except ValueError:
        return False


def length(text):
    """A length in whole calendar units: (6, "week"). None when it's something else."""
    found = TIME.match(str(text).strip())
    unit = found and found[2].rstrip("s")
    if not found or unit not in (*DAYS, *MONTHS) or not found[1].isdigit():
        return None
    number = int(found[1])
    most = {"day": 366, "week": 53, "month": 12, "year": 1}[unit] * LONGEST
    return (number, unit) if number <= most else None


def _ordered(rows, where, problems):
    """The rows, each one after all that it waits for, and else as they were written."""
    out, left = {}, dict(rows)
    while left:
        ready = next((id_ for id_, row in left.items() if all(a in out for a in row.after)), None)
        if ready is None:
            problems.append(f"{where} goes in a circle: {' > '.join(_circle(left))}.")
            return rows
        out[ready] = left.pop(ready)
    return out


def _circle(left):
    """One circle among rows that all wait for each other, in the order of the work."""
    way = [next(iter(left))]
    while way.count(way[-1]) < 2:
        way.append(next(one for one in left[way[-1]].after if one in left))
    return way[way.index(way[-1]) :][::-1]


def _whole(plan, where, problems):
    where_ = placed(plan)
    if not where_:
        problems.append(
            f'{where} has no date, so nothing in it has a place. Give its first row a "from".'
        )
    elif (finish(where_) - min(one.start for one in where_.values())).days > 366 * LONGEST:
        problems.append(f"{where} is longer than {LONGEST} years.")


# ---------- the calendar ----------


def later(day, takes):
    """The same day some time later. Days and weeks are exact. Months and years follow the calendar:
    one month after 31 January is the last day of February."""
    number, unit = takes
    if unit in DAYS:
        return date.fromordinal(min(day.toordinal() + number * DAYS[unit], date.max.toordinal()))
    months = day.year * 12 + day.month - 1 + number * MONTHS[unit]
    year, month = min(months // 12, date.max.year), months % 12 + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def placed(plan, *late):
    """Where each row stands: {id: Place}. A row that nobody can place isn't in it. A `late` is
    (row, (number, unit)): that row then ends so much later, and all that wait for it move."""
    late, found = [one for one in late if one], {}
    for row in plan.rows.values():
        before = [found.get(id_) for id_ in row.after]
        if any(one is None or one.open for one in before):
            continue
        ends = [one.end for one in before]
        if row.point:
            place = _point(row, ends, [one.last for one in before])
        elif row.fixed or ends:
            start = max([*ends, *([row.fixed] if row.fixed else [])])
            end = later(start, row.takes) if row.takes else start
            last = end - timedelta(days=1) if row.takes else start
            place = Place(start, end, last, open=not row.takes)
        else:
            place = None
        for one, takes in late if place else ():
            place = _delayed(row, place, takes) if one == row.id else place
        if place:
            found[row.id] = place
    return found


def _point(row, ends, lasts):
    """A point takes no time. The last one is on the last day of the work before it, and one that
    begins something new is on the day after. A date of its own counts when the work is done."""
    if row.fixed and all(last <= row.fixed for last in lasts):
        day = row.fixed
    elif ends:
        day = max(ends if row.leads else lasts)
    else:
        return None
    return Place(day, max([day, *ends]), day)


def _delayed(row, place, takes):
    """The same row when it ends later. A task keeps its start, and a point moves."""
    if row.point:
        last = later(place.last, takes)
        return Place(last, last + (place.end - place.last), last)
    end = later(place.end, takes)
    return Place(place.start, end, end - timedelta(days=1), place.open)


def finish(where):
    """The last day of all."""
    return max(place.last for place in where.values())


# ---------- the longest chain, and what a delay does ----------


def chain(plan, late=None):
    """The longest chain: the rows, and the pairs that lie one after the other. It begins with the
    row that ends last. From there it goes back on the way with the least room, so it's still the
    one that matters when a date stands fixed. Two ways with the same room are both in it."""
    where = placed(plan, late)
    end, tight = finish(where), {}
    for id_, row in plan.rows.items():  # each one comes after all that it waits for
        if id_ in where:
            best = min((tight[one] for one in row.after), default=0)
            tight[id_] = max(room(plan, id_, late), best)
    rows, pairs = {id_ for id_, place in where.items() if place.last == end}, set()
    for id_ in reversed(plan.rows):
        if id_ not in rows or not plan.rows[id_].after:
            continue
        least = min(tight[one] for one in plan.rows[id_].after)
        near = [one for one in plan.rows[id_].after if tight[one] == least]
        rows.update(near)
        pairs.update((one, id_) for one in near)
    return rows, pairs


def room(plan, id_, late=None):
    """How many days a row can be late before the end of the plan moves."""
    where = placed(plan, late)
    end = finish(where)
    least, most = 0, (end - where[id_].last).days
    while least < most:
        middle = (least + most + 1) // 2
        if finish(placed(plan, late, (id_, (middle, "day")))) == end:
            least = middle
        else:
            most = middle - 1
    return least


def without_length(plan, id_):
    """The first task that waits for this row, near or far, and that nobody gave a length."""
    waits = {id_}
    for row in plan.rows.values():  # each one comes after all that it waits for
        if waits & set(row.after):
            waits.add(row.id)
            if not row.point and not row.takes:
                return row
    return None


def missed(plan, where):
    """The rows with a date of their own that comes too early for what they wait for."""
    return [row for row in plan.rows.values() if row.fixed and _too_early(row, where)]


def _too_early(row, where):
    place = where.get(row.id)
    return place is not None and place.start > row.fixed


# ---------- words ----------


def day_words(day, year=True):
    """A day as people read it: "4 Jan 2027"."""
    key = "plan_date" if year else "plan_day"
    return say(key, d=day.day, m=month_words(day), n=day.month, y=day.year)


def month_words(day):
    """The short name of a month, as the axis writes it."""
    return say("plan_months").split()[day.month - 1]


def span_words(row, place):
    """The days of a row: "4 Jan to 14 Feb 2027"."""
    if row.point or place.open or place.start == place.last:
        return day_words(place.last)
    start = day_words(place.start, place.start.year != place.last.year)
    return say("plan_span", a=start, b=day_words(place.last))


def length_words(takes):
    """A length as people write it: "1 week"."""
    return say(f"time_{takes[1]}", n=takes[0])


def late_words(plan, id_, takes, several=False):
    """What happens when one row is late, in short lines."""
    before, after, row = placed(plan), placed(plan, (id_, takes)), plan.rows[id_]
    old, new = before[id_], after[id_]
    out = [
        say(
            "late_point" if row.point else "late_ends",
            x=row.name,
            a=day_words(new.last),
            b=day_words(old.last),
        )
    ]
    for one in sorted(after, key=lambda one: after[one].start):
        if one != id_ and after[one] != before[one]:
            words = [span_words(plan.rows[one], where[one]) for where in (after, before)]
            out.append(say("late_moves", x=plan.rows[one].name, a=words[0], b=words[1]))
    met = missed(plan, before)
    out += [
        say("late_missed", x=one.name, a=day_words(one.fixed))
        for one in missed(plan, after)
        if one not in met and one is not row
    ]
    return [*out, end_words(plan, id_, before, after, several)]


def end_words(plan, id_, before, after, several=False):
    """If the end moves, and how late the row can be before it does. A task without a length on the
    way there hides how much room is left, so nobody can say that the end stays."""
    old, new, gap = finish(before), finish(after), without_length(plan, id_)
    what = say("late_plan", x=plan.name) if several else say("late_end")
    if old == new and gap:
        return room_words(plan, id_)
    if old != new:
        said = say("late_end_moves", x=what, a=day_words(new), b=day_words(old))
    else:
        said = say("late_end_stays", x=what, a=day_words(old))
    return f"{said} {room_words(plan, id_)}" if room(plan, id_) and not gap else said


def room_words(plan, id_):
    """How late a row can be before the end moves."""
    if gap := without_length(plan, id_):
        return say("late_open", x=gap.name)
    days = room(plan, id_)
    if not days:
        return say("late_no_room", x=plan.rows[id_].name)
    return say("late_room", x=plan.rows[id_].name, t=length_words((days, "day")))


# ---------- what a check says ----------


def problems(drawing, plans):
    """Dates that can't be true together."""
    found = []
    for plan in plans.values():
        where = placed(plan)
        for row in missed(plan, where):
            blocks = max((id_ for id_ in row.after), key=lambda id_: where[id_].last)
            name, end = plan.rows[blocks].name, day_words(where[blocks].last)
            if row.point:
                line = f"{row.name} can't be on {day_words(row.fixed)}: {name} ends on {end}"
            else:
                line = f"{row.name} starts on {day_words(row.fixed)}, before {name} ends on {end}"
            found.append(f"{plan.name}: {line}. Change a date, a length or the order.")
    return found


def notes(drawing, plans):
    """What a plan doesn't know yet, and what makes it weak."""
    found = []
    for plan in plans.values():
        rows, where = plan.rows.values(), placed(plan)
        waited = {id_ for row in rows for id_ in row.after}
        said = {
            "The script doesn't know these fields, so they do nothing": plan.strange,
            "Nobody said how long this takes": [
                row.name for row in rows if not row.point and not row.takes
            ],
            "No place in time yet": [row.name for row in rows if row.id not in where],
            "No source for the date": [
                row.name for row in rows if row.fact and row.fact.value and not row.fact.source
            ],
            "It waits for nothing, and nothing waits for it": [
                row.name for row in rows if not row.after and row.id not in waited and len(rows) > 1
            ],
            "Nobody said who does it": [row.name for row in rows if not row.by and not row.point],
        }
        found += [f"{plan.name}: {what}: {_short(names)}." for what, names in said.items() if names]
        if not drawing.times and any(row.takes and row.takes[0] for row in rows):
            found.append(f'{plan.name}: No source for the lengths. "times" on top says it.')
        if len(rows) > MANY:
            found.append(f"{plan.name}: {len(rows)} rows are a lot. Make two plans of them.")
    return found


def _short(names):
    return "; ".join(names[:5]) + (f"; and {len(names) - 5} more" if len(names) > 5 else "")


def differs(old, new):
    """What isn't the same in two versions of a plan."""
    a, b = placed(old), placed(new)
    out = [say("diff_is_new", x=row.name) for id_, row in new.rows.items() if id_ not in old.rows]
    out += [say("diff_is_gone", x=row.name) for id_, row in old.rows.items() if id_ not in new.rows]
    for id_, row in new.rows.items():
        was = old.rows.get(id_, row)
        before, now = (
            span_words(one, where[id_]) if id_ in where else say("plan_open")
            for one, where in ((was, a if id_ in old.rows else b), (row, b))
        )
        if before != now:
            out.append(say("diff_was", x=row.name, a=before, b=now))
        elif was != row:
            out.append(say("diff_details", x=row.name))
    if a and b and finish(a) != finish(b):
        ends = {"a": day_words(finish(a)), "b": day_words(finish(b))}
        out.append(say("diff_was", x=say("diff_the_end"), **ends))
    return out


def facts(plans):
    """The dates with a source, to look them up in their files: (whose, facts)."""
    return [
        (f"{plan.name}, {row.name}", [row.fact])
        for plan in plans.values()
        for row in plan.rows.values()
        if row.fact
    ]


# ---------- the command ----------


def find_row(drawing, asked):
    """The plan and the row that somebody names: "build", "move/build", or "shop/move/build" for a
    plan in a smaller drawing. The third answer says if there are several plans."""
    found, every = {}, 0
    for path, place in all_places(drawing).items():
        for plan in place.drawing.more.get("plans", {}).values():
            every += 1
            for id_ in plan.rows:
                found[under(path, f"{plan.id}/{id_}")] = plan, id_
    fits = [name for name in found if name == asked or name.endswith(f"/{asked}")]
    if len({id(found[name][0]) for name in fits}) > 1 and asked not in found:
        raise DrawingError(
            [f'"{asked}" is in several plans. Write one of these: {", ".join(fits)}.']
        )
    if not fits:
        rows = ", ".join(name.rpartition("/")[2] for name in found) or "none yet"
        raise DrawingError([f'There is no row "{asked}" in a plan. The rows are: {rows}.'])
    return *found[asked if asked in found else fits[0]], every > 1
