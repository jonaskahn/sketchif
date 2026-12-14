# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A plan as a picture: a row for each task, real dates above, and the longest chain as the strong
line.

The words stand in columns on the left, so no bar and no arrow ever comes near them. `plan.js` draws
the same picture again on the page, with the look that people chose and with what is late. A test
compares both letter by letter. The page can't cut lines by itself, so it gets them from here.
"""

import json
from datetime import date, timedelta
from html import escape
from math import floor

from .dress import outline
from .fit import fitted
from .lanes import _bent as bent
from .legend import EDGE, WORDS, title
from .mirror import as_read
from .paint import open_svg, rule, said_again
from .place import Box
from .plan import chain, day_words, finish, later, length_words, month_words, placed, span_words
from .shapes import text
from .steps import HIDDEN, times_from
from .text import wrap
from .words import say

PAD, NAMES, STARTS, ENDS = 16, 268, 372, 470  # where the words of a row stand
LEFT, CHART = 504, 780  # where the days begin, and how wide they are
WIDE = LEFT + CHART + PAD
NAME, NAME_LINE, WHO, WHO_LINE = 15, 19, 12.5, 17
HEAD, LEAST, AIR = 52, 54, 11
BAR, POINT, TIP = 9, 8.5, 7  # half of a bar, half of a point, and the head of an arrow
BESIDE, NEAR = 8, 5  # how far an arrow stays from the end of a bar, and from one in its way
TURN = 20  # a bend costs as much as this way
DETOUR, EARLIER, REACH = 160, 0.25, 7  # what a bad order of the rows costs, and how far one moves
FOOT, CLOSE = 20, 28
# The steps of the axis: the name, how many days one has, and the room that its label needs. The
# last number is the room that it needs as a finer step, between the others, when people go close.
STEPS = (
    ("day", 1, 22, 14),
    ("week", 7, 40, 14),
    ("month", 30.4375, 46, 28),
    ("quarter", 91.3125, 46, 28),
    ("year", 365.25, 46, 28),
    ("ten", 3652.5, 46, 28),
)
MONTHS = {"month": 1, "quarter": 3, "year": 12, "ten": 120}


@as_read
def paint_plan(drawing, plan, look, colours=None, id_="plan"):
    """Draw the SVG. `colours` are CSS variables for a page, as in `paint`."""
    ink, page = colours or look["day"], bool(colours)
    words = _words(drawing, plan, page)
    picture, wide, high = chart(plan, words, look, ink)
    frame = Box(-EDGE, -EDGE, wide + 2 * EDGE, high + 2 * EDGE)
    name = say("draw_view", x=plan.name, y=say("draw_view_plan"))
    head, above = title(drawing.title, name, frame.x, frame.y, frame.w, look, ink)
    full = Box(frame.x, frame.y - above, frame.w, frame.h + above)
    kept = f" data-words='{_kept(words)}'" if page else ""
    where = placed(plan)
    said = " ".join(
        say("plan_said", x=row.name, t=span_words(row, where[row.id]))
        if row.id in where
        else say("plan_said", x=row.name, t=say("plan_open"))
        for row in plan.rows.values()
    )
    whole = (
        open_svg(frame if page else full, full, look, id_, name, said, ink, ())
        + f'<g class="title"{HIDDEN if page else ""}{said_again(drawing.title, name, frame, page)}>{head}</g>'
        + f'<g class="plan"{kept}>{picture}</g></svg>'
    )
    return whole if page else fitted(whole, look["font"]["text"])


def _kept(words):
    return escape(json.dumps(words, ensure_ascii=False, separators=(",", ":")))


def _words(drawing, plan, page):
    """Every line of words that needs a measure: the title, the names, who does it, and the note."""
    names = {**drawing.groups, **drawing.parts}
    rows = {}
    for row in plan.rows.values():
        who = names[row.by].name if row.by else ""
        long = length_words(row.takes) if row.takes and row.takes[0] else ""
        both = say("plan_who", a=who, b=long) if who and long else who or long
        rows[row.id] = [
            wrap(row.name, NAME, NAMES - PAD),
            wrap(both, WHO, NAMES - PAD) if both else [],
        ]
    notes = [say("plan_chain"), say("plan_last"), times_from(drawing)]
    return {
        "order": in_order(plan, placed(plan)),
        "title": wrap(plan.name, NAME, NAMES - PAD) if page else [],
        "rows": rows,
        "ask": [say("plan_ask")] if page else [],
        "note": wrap(" ".join(filter(None, notes)), WORDS, WIDE - 2 * PAD),
    }


# ---------- the picture, the same as in plan.js ----------


def chart(plan, words, look, ink, late=None):
    """Everything below the title: (svg, width, height). With `late`, the scale stays the same, so
    that people can compare: the days only go on to the right."""
    old = placed(plan)
    where = placed(plan, late) if late else old
    first, step, scale = _axis(old)
    ends = _up(finish(where) + timedelta(days=1), step)
    wide = max(WIDE, _x(ends, first, scale) + PAD)
    order = words["order"]
    only = {day.year for one in old.values() for day in (one.start, one.last)}
    only = only.pop() if len(only) == 1 else None
    top = max(HEAD, 24 + NAME_LINE * len(words["title"]))
    y, tops, spots = top, {}, {}
    for id_ in order:
        names, who = words["rows"][id_]
        high = max(LEAST, 2 * AIR + NAME_LINE * len(names) + WHO_LINE * len(who))
        tops[id_] = y, high
        if id_ in where:
            spots[id_] = spot(plan.rows[id_], where[id_], first, scale, y + high / 2)
        y += high
    strong, tied = chain(plan, late)
    out = [_ground(n, *tops[id_], wide, look, ink) for n, id_ in enumerate(order)]
    out.append(_grid(first, ends, step, scale, top, y, ink))
    ways = arrows([id_ for id_ in order if id_ in spots], tops, spots, plan)
    out += [
        _arrow(ways[one], one in tied, look, ink) for one in sorted(ways, key=tied.__contains__)
    ]
    for id_ in order:
        row, moved = plan.rows[id_], where.get(id_) != old.get(id_)
        ghost = spot(row, old[id_], first, scale, spots[id_]["y"]) if moved else None
        longer = late and late[0] == id_ and not row.point
        head = f'<g class="row" data-row="{id_}"><rect class="press" x="0" y="{tops[id_][0]:g}" width="{wide:g}" height="{tops[id_][1]:g}" fill="none" pointer-events="all"/>'
        out.append(
            head
            + _said(row, words["rows"][id_], *tops[id_], where.get(id_), old.get(id_), only, ink)
            + (_shape(ghost, None, look, ink) if ghost and not longer else "")
            + (_shape(spots[id_], id_ in strong, look, ink) if id_ in spots else "")
            + (_cut(ghost, ink) if longer else "")
            + "</g>"
        )
    foot, high = _foot(plan, words, late, y, wide, ink)
    out += [foot, _heads(words, first, ends, step, scale, top, wide, ink)]
    return "".join(out), wide, high


def in_order(plan, where):
    """The rows from the first day to the last one, each one below everything that it waits for. A
    row may stand a little too early when its arrows are calmer there."""
    late = date.max
    order = sorted(plan.rows, key=lambda id_: where[id_].start if id_ in where else late)
    first, _, scale = _axis(where)
    spots = {id_: spot(plan.rows[id_], where[id_], first, scale, 0) for id_ in where}
    least = _unrest(order, plan, spots)
    for _ in range(4):
        before = least
        for id_ in plan.rows:
            here = order.index(id_)
            for to in range(max(0, here - REACH), min(len(order), here + REACH + 1)):
                tried = [one for one in order if one != id_]
                tried.insert(to, id_)
                if (now := _unrest(tried, plan, spots, least)) < least:
                    order, least = tried, now
        if least == before:
            break
    return order


def _unrest(order, plan, spots, most=float("inf")):
    """How restless the arrows are in this order: long ones, and those that go around a bar."""
    at, cost = {id_: n for n, id_ in enumerate(order)}, 0
    for n, id_ in enumerate(order):
        if any(at[one] > n for one in plan.rows[id_].after):
            return float("inf")
        if id_ not in spots:
            cost += 1000 * any(one in spots for one in order[n:])
            continue
        for one in order[:n]:
            if one in spots and spots[one]["left"] > spots[id_]["left"]:
                cost += 4 + EARLIER * (spots[one]["left"] - spots[id_]["left"])
        for one in plan.rows[id_].after:
            between = [spots[row] for row in order[at[one] + 1 : n] if row in spots]
            ways = spots[one]["right"] + BESIDE, spots[one]["right"] - BESIDE, _into(spots[id_])
            clear = any(all(_free(row, x) for row in between) for x in ways)
            cost += 6 * len(between) + (0 if clear else DETOUR)
        if cost >= most:
            return cost
    return cost


def _free(one, x):
    """True when an arrow can go down through this row here."""
    return x <= one["left"] - NEAR or x >= one["right"] + NEAR


def _into(end):
    """Where an arrow comes into this bar or point from above."""
    narrow = end["point"] or end["right"] - end["left"] < 20
    return _middle(end) if narrow else end["left"] + BESIDE


def _axis(where):
    """The first day of the picture, the step of its axis, and how wide one day is."""
    first = min(one.start for one in where.values())
    last = max(finish(where) + timedelta(days=1), first + timedelta(days=7))
    room = CHART / (last - first).days
    step = next((one for one in STEPS if one[1] * room >= one[2]), STEPS[-1])
    first = _down(first, step)
    return first, step, CHART / (_up(last, step) - first).days


def _down(day, step):
    """The day on which this step of the axis begins."""
    if step[0] == "day":
        return day
    if step[0] == "week":
        return day - timedelta(days=day.weekday())
    if step[0] == "ten":
        return date(day.year - day.year % 10, 1, 1)
    many = MONTHS[step[0]]
    return date(day.year, (day.month - 1) // many * many + 1, 1)


def _up(day, step):
    """The end of the step that this day closes."""
    start = _down(day, step)
    return start if start == day else _next(start, step[0])


def _next(day, name):
    if name in MONTHS:
        return later(day, (MONTHS[name], "month"))
    return day + timedelta(days=7 if name == "week" else 1)


def _marks(first, ends, name):
    """The days on which each step begins, up to the end."""
    out = [first]
    while (day := _next(out[-1], name)) < ends:
        out.append(day)
    return out


def _x(day, first, scale, more=0):
    """Where a day begins, on a whole pixel. `more` is a part of the day."""
    return floor(LEFT + ((day - first).days + more) * scale + 0.5)


def spot(row, place, first, scale, y):
    """Where the bar or the point of a row is. A point stands in the middle of its day."""
    if row.point:
        middle = _x(place.last, first, scale, 0.5)
        return {"y": y, "left": middle - POINT, "right": middle + POINT, "point": True}
    left = _x(place.start, first, scale)
    right = left + 2 * BAR if place.open else max(left + BAR, _x(place.end, first, scale))
    return {"y": y, "left": left, "right": right, "point": False, "open": place.open}


def _middle(one):
    return (one["left"] + one["right"]) / 2


# ---------- arrows ----------


def arrows(order, tops, spots, plan):
    """The way of each arrow: {(from, to): points}. An arrow goes down from row to row, and turns
    between two rows, where no bar can be."""
    ways, taken, tracks = {}, {}, {}
    for n, id_ in enumerate(order):
        for one in plan.rows[id_].after:
            m = order.index(one)
            down = _down_from(order[m : n + 1], spots, taken, one, id_)
            for row, x in zip(order[m : n + 1], down, strict=True):
                taken.setdefault(row, []).append((x, one, id_))
            ways[one, id_] = _points(order[m : n + 1], down, tops, spots, tracks)
    return ways


def _down_from(rows, spots, taken, one, id_):
    """Where the arrow goes down through each of these rows. It takes the cheapest way: short, with
    few turns, and not on the line of an arrow that has nothing to do with it."""
    start, end = spots[one], spots[id_]
    into = _into(end)
    places = {start["right"] + BESIDE, into, end["left"] - 14}
    places |= {_middle(start)} if start["point"] else set()
    places |= {start["right"] - BESIDE} if start["right"] - start["left"] > 20 else set()
    for row in rows[1:-1]:
        places |= {spots[row]["left"] - 14, spots[row]["left"] - 20, spots[row]["right"] + BESIDE}
    places = sorted(places)
    least = _middle(start) if start["point"] else start["left"] + 4

    def busy(row, x):
        return 60 * any(
            abs(x - there) < 4 and {a, b}.isdisjoint((one, id_))
            for there, a, b in taken.get(row, ())
        )

    def cost(row, x):
        if row == rows[0]:
            there = abs(x - start["right"]) + (0 if x <= start["right"] else TURN)
            return there + busy(row, x) if x >= least else None
        if row == rows[-1]:
            if x == into or (not end["point"] and end["left"] + 6 <= x <= end["right"] - 6):
                return abs(x - into) / 2 + busy(row, x)
            return TURN + end["left"] - x + busy(row, x) if x <= end["left"] - 12 else None
        return busy(row, x) if _free(spots[row], x) else None

    sums, from_ = [cost(rows[0], x) for x in places], []
    for row in rows[1:]:
        now, back = [], []
        for n, x in enumerate(places):
            own, best, at = cost(row, x), None, n
            for m, there in enumerate(places):
                if own is None or sums[m] is None:
                    continue
                way = sums[m] + (0 if m == n else 2 * TURN + abs(x - there))
                if best is None or way < best:
                    best, at = way, m
            now.append(None if best is None else best + own)
            back.append(at)
        sums = now
        from_.append(back)
    n = min((n for n in range(len(places)) if sums[n] is not None), key=lambda n: sums[n])
    out = [n]
    for back in reversed(from_):
        out.append(back[out[-1]])
    return [places[n] for n in reversed(out)]


def _points(rows, down, tops, spots, tracks):
    start, end, x = spots[rows[0]], spots[rows[-1]], down[0]
    own = _middle(start) if start["point"] else min(x, start["right"])
    points = [(own, start["y"])] + ([(x, start["y"])] if x != own else [])
    for row, x in zip(rows[1:], down[1:], strict=True):
        before = points[-1][0]
        if x != before:
            y = tops[row][0] + _track(tracks.setdefault(row, []), before, x)
            points += [(before, y), (x, y)]
    half = POINT if end["point"] else BAR
    if x <= end["left"] - 12:
        return [*points, (x, end["y"]), (end["left"] - 1, end["y"])]
    return [*points, (x, end["y"] - half - 1)]


def _track(used, a, b):
    """Two arrows between the same rows go beside each other."""
    low, high = min(a, b), max(a, b)
    for far in (0, 5, -5, 9, -9):
        if not any(far == at and low < right + 6 and left - 6 < high for at, left, right in used):
            break
    used.append((far, low, high))
    return far


# ---------- shapes ----------


def _arrow(points, strong, look, ink):
    colour, wide = (ink["signal"], 2) if strong else (ink["line"], 1.25)
    (a, b), (x, y) = points[-2:]
    across, down = (x > a) - (x < a), (y > b) - (y < b)
    neck = x - TIP * across, y - TIP * down
    way = bent([*points[:-1], neck], min(look["bend"], 7))
    half = TIP * 0.57
    head = f"M{x:g} {y:g}L{neck[0] + half * down:g} {neck[1] + half * across:g}L{neck[0] - half * down:g} {neck[1] - half * across:g}Z"
    case = f' stroke="{ink["case"]}"' if strong and ink["case"] else ""
    under = f'<path d="{way}" fill="none"{case} stroke-width="{wide + 2:g}"/>' if case else ""
    return (
        f'<g class="tie{" strong" if strong else ""}">{under}<path d="{way}" fill="none" stroke="{colour}" stroke-width="{wide:g}"/>'
        f'<path d="{head}" fill="{colour}"/></g>'
    )


def _shape(one, strong, look, ink):
    """A bar or a point. `strong` is None for an old place."""
    x, y, w = one["left"], one["y"], one["right"] - one["left"]
    if one["point"]:
        m = _middle(one)
        way = f"M{m:g} {y - POINT:g}L{m + POINT:g} {y:g}L{m:g} {y + POINT:g}L{m - POINT:g} {y:g}Z"
    else:
        most = BAR if look["shape"] == "round" else BAR / 2
        way = outline(Box(x, y - BAR, w, 2 * BAR), min(look["corner"], most), look["shape"])
    if strong is None:
        return f'<path class="was" d="{way}" fill="none" stroke="{ink["quiet"]}" stroke-width="1" stroke-dasharray="3 3"/>'
    fill, edge = (
        (ink["signal"], ink["case"] or ink["signal"]) if strong else (ink["box"], ink["line"])
    )
    dash = ' stroke-dasharray="3 3"' if one.get("open") else ""
    return f'<path class="{"point" if one["point"] else "bar"}" d="{way}" fill="{fill}" stroke="{edge}" stroke-width="1.5"{dash}/>'


def _cut(old, ink):
    """Where a task that is late should have ended."""
    x, y = old["right"], old["y"]
    return f'<path class="cut" d="M{x:g} {y - BAR:g}V{y + BAR:g}" stroke="{ink["page"]}" stroke-width="2.5"/>'


def _said(row, lines, y, high, place, was, only, ink):
    """The words of a row: its name, who does it and how long, and its days. A day that has moved
    is bold."""
    names, who = lines
    at = y + (high - NAME_LINE * len(names) - WHO_LINE * len(who)) / 2
    out = [
        text(PAD, at + 14.5 + NAME_LINE * n, NAME, 600, ink["ink"], line, fit=("name", NAMES - PAD))
        for n, line in enumerate(names)
    ]
    at += NAME_LINE * len(names)
    out += [
        text(PAD, at + 12.5 + WHO_LINE * n, WHO, 400, ink["quiet"], line, fit=("who", NAMES - PAD))
        for n, line in enumerate(who)
    ]
    middle = y + high / 2 + 4.5
    for x, day, before in zip((STARTS, ENDS), _days(row, place), _days(row, was), strict=False):
        said = day_words(day, day.year != only) if day else say("plan_open")
        weight = 700 if day != before else 400
        colour = ink["ink"] if day else ink["quiet"]
        out.append(text(x, middle, 13, weight, colour, said, "end", fit=("day", 88)))
    return "".join(out)


def _days(row, place):
    """The first and the last day, or None for one that nobody knows. A point has only one."""
    days = [place and place.start, place and (None if place.open else place.last)]
    return days[:1] if row.point else days


def _ground(n, y, high, wide, look, ink):
    if look["ground"] == "fill":
        return (
            f'<rect class="band" x="0" y="{y:g}" width="{wide:g}" height="{high:g}" rx="10" fill="{ink["zone"]}"/>'
            if n % 2
            else ""
        )
    return f'<path d="M0 {y:g}H{wide:g}" fill="none"{rule(look, ink)}/>' if rule(look, ink) else ""


def _grid(first, ends, step, scale, top, bottom, ink):
    """A light line where each step of the axis begins."""
    days = [first, ends]
    if step[0] == "day":  # a line for each week is enough
        days += _marks(first + timedelta(days=-first.weekday() % 7), ends, "week")
    else:
        days += _marks(first, ends, step[0])
    days = sorted(set(days))
    way = "".join(f"M{_x(day, first, scale):g} {top:g}V{bottom:g}" for day in days)
    return f'<path class="grid" d="{way}" fill="none" stroke="{ink["rim"]}" stroke-width="1" stroke-opacity="0.45"/>'


def _heads(words, first, ends, step, scale, top, wide, ink):
    """The dates above. On a page they stay in sight."""
    low, out = top - 14, []
    out.append(
        f'<g class="heads" data-top="0" data-high="{top:g}"><rect class="stuck" x="{-EDGE}" y="{-EDGE}" width="{wide + 2 * EDGE:g}" height="{top + EDGE:g}" fill="{ink["page"]}" opacity="0"/>'
    )
    title_ = [
        text(
            PAD,
            low - NAME_LINE * (len(words["title"]) - 1 - n),
            NAME,
            700,
            ink["ink"],
            line,
            fit=("head", NAMES - PAD),
        )
        for n, line in enumerate(words["title"])
    ]
    out += [f'<g class="page-only">{"".join(title_)}</g>'] if title_ else []
    out += [
        text(x, low, WHO, 400, ink["quiet"], say(key), "end")
        for x, key in ((STARTS, "plan_starts"), (ENDS, "plan_ends"))
    ]
    if step[0] not in ("year", "ten"):
        big = "month" if step[0] in ("day", "week") else "year"
        out += _bigger(first, ends, big, scale, low - 20, ink)
    fine = STEPS.index(step) - 1
    marks = _marks(first, ends, step[0])
    out += [_mark(day, step[0], first, scale, low, ink) for day in marks]
    if fine >= 0 and STEPS[fine][1] * scale >= STEPS[fine][3]:
        name = STEPS[fine][0]
        there = {_x(day, first, scale) for day in marks}
        own = _marks(_down(first, STEPS[fine]) if name == "week" else first, ends, name)
        own = [day for day in own if day > first]
        out.append('<g class="closer" opacity="0">')
        out += [
            _mark(day, name, first, scale, low, ink)
            for day in own
            if all(abs(_x(day, first, scale) - x) >= CLOSE for x in there)
        ]
        out.append("</g>")
    return "".join(out) + "</g>"


def _bigger(first, ends, name, scale, y, ink):
    """The month or the year above the steps. The first one stays away when the next one is near,
    and the last one when the days end there."""
    days = [first]
    day = _next(date(first.year, first.month if name == "month" else 1, 1), name)
    while day < ends:
        days.append(day)
        day = _next(day, name)
    need = 70 if name == "month" else 40
    if len(days) > 1 and _x(days[1], first, scale) - LEFT < need:
        days = days[1:]
    days = [day for day in days if (ends - day).days * scale >= need * 0.7]
    out = []
    for day in days:
        said = (
            say("plan_month", m=month_words(day), n=day.month, y=day.year)
            if name == "month"
            else say("plan_year", y=day.year)
        )
        out.append(text(_x(day, first, scale), y, WHO, 700, ink["ink"], said))
    return out


def _mark(day, name, first, scale, y, ink):
    """One label. A day has its number in the middle, and every other step begins at its line."""
    x, side = _x(day, first, scale), "start"
    if name == "day":
        x, side = _x(day, first, scale, 0.5), "middle"
    said = str(day.year) if name in ("year", "ten") else str(day.day)
    if name in ("month", "quarter"):
        said = month_words(day)
    return text(x, y, WHO, 400, ink["quiet"], said, side)


def _foot(plan, words, late, y, wide, ink):
    lines = [(line, 400, "quiet") for line in (*words["note"], *words["ask"])]
    if late:
        said = say("plan_late", x=plan.rows[late[0]].name, t=length_words(late[1]))
        lines.insert(0, (said, 600, "ink"))
    out = [
        text(PAD, y + 38 + FOOT * n, WORDS, weight, ink[colour], line, fit=("note", WIDE - 2 * PAD))
        for n, (line, weight, colour) in enumerate(lines)
    ]
    if words["ask"]:
        out[-1] = f'<g class="page-only">{out[-1]}</g>'
    rule_ = f'<path d="M0 {y + 12:g}H{wide:g}" stroke="{ink["rim"]}" stroke-width="1.5"/>'
    return rule_ + "".join(out), y + 38 + FOOT * (len(lines) - 1) + 8
