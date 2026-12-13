# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Causes of a fault: what has to come together before something happens.

`needs` on a part says how many of its causes are enough: "all", "any" or a number. Its causes are
the parts with a link into it, and they can have causes themselves. From this the script knows if
the top happens, and which smallest groups of causes are enough. The page asks `causes.js` the same.
"""

from .place import Box
from .words import say

ALL, ANY = "all", "any"
YES, NO, OPEN = "it happens", "it doesn't happen", "not known"
WIDE, HIGH = 36, 30  # the sign under a box
SHOWN, MOST = 20, 2000  # groups in one answer, and groups that the script looks at


def read_needs(value, where, problems):
    """`"all"`, `"any"`, or how many of the causes are enough."""
    if value in (ALL, ANY) or (type(value) is int and value > 0):
        return value
    problems.append(f'{where}: "needs" is "all", "any", or how many of its causes are enough.')
    return ANY


def say_needs(value):
    """How many causes are enough, in a comparison."""
    return say(f"needs_{value}") if value in (ALL, ANY) else str(value)


def causes_of(drawing):
    """The causes of each part in a tree of causes: {part id: [part ids]}, in the order of the
    data. A part at the bottom has none, and a part that isn't in such a tree isn't here."""
    into = {id_: [] for id_ in drawing.parts}
    for link in drawing.links.values():
        if link.start not in into[link.end]:
            into[link.end].append(link.start)
    found, waiting = {}, [p.id for p in drawing.parts.values() if "needs" in p.more]
    while waiting:
        id_ = waiting.pop(0)
        if id_ not in found:
            found[id_] = into[id_]
            waiting += into[id_]
    return found


def tops(drawing, causes=None):
    """The parts that are no cause of anything else: what the drawing asks about."""
    causes = causes_of(drawing) if causes is None else causes
    lower = {id_ for some in causes.values() for id_ in some}
    return [id_ for id_ in drawing.parts if id_ in causes and id_ not in lower]


def enough(drawing, id_, causes):
    """How many causes of a part are enough, or None when nobody said it."""
    needs = drawing.parts[id_].more.get("needs")
    if needs is None and len(causes[id_]) != 1:
        return None
    return {ALL: len(causes[id_]), ANY: 1, None: 1}.get(needs, needs)


def follow(drawing, off):
    """What happens when the causes in `off` do: {part id: YES, NO or OPEN}. It never guesses."""
    causes, found = causes_of(drawing), {}

    def ask(id_):
        if id_ not in found:
            found[id_] = NO  # a circle is an error, and it must still come to an end
            found[id_] = YES if id_ in off else answer(causes[id_], id_)
        return found[id_]

    def answer(some, id_):
        all_, least = [ask(other) for other in some], enough(drawing, id_, causes)
        maybe = sum(one != NO for one in all_)
        if least is None:
            return OPEN if maybe else NO
        if sum(one == YES for one in all_) >= least:
            return YES
        return OPEN if maybe >= least else NO

    for id_ in causes:
        ask(id_)
    return found


def smallest(drawing, top):
    """The smallest groups of causes that are enough for `top`, the shortest first. Returns them,
    and how many causes a group may have so that none is missing: None when these are all."""
    causes, best, size = causes_of(drawing), [], 0
    while True:
        try:
            found, longer = _groups(drawing, top, causes, size + 1)
        except OverflowError:
            return best, size
        size += 1
        best = sorted(found, key=lambda one: (len(one), _order(drawing, one)))
        if not longer:
            return best, None


def _order(drawing, group):
    ids = list(drawing.parts)
    return sorted(ids.index(id_) for id_ in group)


def _groups(drawing, top, causes, most):
    """All smallest groups with at most `most` causes, and if some would be longer."""
    known, longer = {}, []

    def ask(id_):
        if id_ not in known:
            known[id_] = [frozenset([id_])]  # the bottom, or something that nobody explained
            if least := causes[id_] and enough(drawing, id_, causes):
                known[id_] = some(causes[id_], least)
        return known[id_]

    def some(ids, least):
        # ways[n]: what is enough for n of the causes so far.
        ways = [[frozenset()], *([] for _ in range(least))]
        for id_ in ids:
            for n in reversed(range(least)):
                ways[n + 1] = _least([*ways[n + 1], *both(ways[n], ask(id_))])
        return ways[least]

    def both(ones, others):
        found = {one | other for one in ones for other in others}
        good = [one for one in found if len(one) <= most]
        if len(good) < len(found):
            longer.append(True)
        return good

    return ask(top), bool(longer)


def _least(groups):
    """Only the groups that hold no smaller one."""
    if len(groups) > MOST:
        raise OverflowError
    out = []
    for one in sorted(set(groups), key=len):
        if not any(other <= one for other in out):
            out.append(one)
    return out


def tell(drawing, top):
    """The smallest groups as lines for people."""
    name = drawing.parts[top].name
    groups, size = smallest(drawing, top)
    count = f"{len(groups)} smallest groups of causes" if len(groups) != 1 else "one way"
    lines = [f"{name}: {count}. In each line, all of it together is enough."]
    for one in groups[:SHOWN]:
        ids = sorted(one, key=list(drawing.parts).index)
        lines.append(f"{len(one)}: {' + '.join(drawing.parts[id_].name for id_ in ids)}")
    if len(groups) > SHOWN:
        lines.append(f"And {len(groups) - SHOWN} more, none of them shorter.")
    if size is not None:
        lines.append(f"There are more with over {size} causes each, too many to work out.")
    causes = causes_of(drawing)
    if unsaid := [p for p in _unsaid(drawing, causes) if any(p.id in one for one in groups)]:
        names = "; ".join(part.name for part in unsaid)
        lines.append(f"Nobody said how many causes are enough, so each counts as one: {names}.")
    return lines


def outcome(drawing, off):
    """What happens at each top that has to do with `off`: one line for each."""
    causes, lines = causes_of(drawing), []
    if not off & causes.keys():
        return lines
    now = follow(drawing, off)
    for top in tops(drawing, causes):
        below = _below(top, causes)
        if not off & below:
            continue
        through = [i for i in below if now[i] == now[top] != NO and causes[i] and i not in off]
        names = [drawing.parts[i].name for i in drawing.parts if i in through and i != top]
        because = f" ({'; '.join(names)})" if names and now[top] == YES else ""
        lines.append(f"{drawing.parts[top].name}: {now[top]}{because}")
    return lines


def _below(top, causes):
    found, waiting = set(), [top]
    while waiting:
        id_ = waiting.pop()
        if id_ not in found:
            found.add(id_)
            waiting += causes[id_]
    return found


def _unsaid(drawing, causes):
    return [
        drawing.parts[id_]
        for id_, some in causes.items()
        if len(some) > 1 and enough(drawing, id_, causes) is None
    ]


def problems(drawing):
    """What can't be true in a tree of causes."""
    causes, found = causes_of(drawing), []
    for id_, some in causes.items():
        part, needs = drawing.parts[id_], drawing.parts[id_].more.get("needs")
        if needs is not None and not some:
            found.append(f'{part.name} has "needs", but no arrow leads into it.')
        elif len(some) == 1:
            found.append(
                f"{part.name} has only one cause. What else is needed or enough? "
                "Nothing: then make one box of the two."
            )
        elif isinstance(needs, int) and needs > len(some):
            found.append(f"{part.name} needs {needs} causes, but it has only {len(some)}.")
    if circle := _circle(causes):
        names = " > ".join(drawing.parts[id_].name for id_ in circle)
        found.append(f"These cause each other in a circle: {names}.")
    return found


def _circle(causes):
    """One circle, from a cause to what it leads to, or nothing."""
    done = set()

    def visit(id_, way):
        if id_ in way:
            return [id_, *reversed(way[way.index(id_) :])]
        if id_ in done:
            return None
        for other in causes[id_]:
            if found := visit(other, [*way, id_]):
                return found
        done.add(id_)
        return None

    return next(filter(None, (visit(id_, []) for id_ in causes)), None)


def notes(drawing):
    """What nobody said about the causes."""
    causes, found = causes_of(drawing), []
    if unsaid := _unsaid(drawing, causes):
        names = "; ".join(part.name for part in unsaid)
        found.append(f"Nobody said if all causes are needed, or if one is enough: {names}.")
    bare = [
        drawing.parts[id_].name
        for id_, some in causes.items()
        if not some and not any(fact.value for fact in drawing.parts[id_].facts)
    ]
    if bare:
        more = f"; and {len(bare) - 5} more" if len(bare) > 5 else ""
        found.append(
            f"Causes that nobody explained: {'; '.join(bare[:5])}{more}. "
            "Say in a fact where each one comes from, or draw its own causes."
        )
    return found


def sign_of(drawing, id_):
    """The sign under a box: ("all", ""), ("any", "") or ("some", "2/3"). Without one: None."""
    needs, many = drawing.parts[id_].more.get("needs"), len(causes_of(drawing).get(id_, ()))
    if needs is None:
        return None
    if needs in (ALL, ANY) or needs in (1, many):
        return {1: ANY, many: ALL}.get(needs, needs), ""
    return "some", f"{needs}/{many}"


def sign_box(part, box):
    """Where that sign stands."""
    if "needs" not in part.more:
        return None
    return Box(int(box.middle[0] - WIDE / 2), box.bottom, WIDE, HIGH)


def legend(drawing):
    """The signs that are there, with their words: [(kind, text, words)]."""
    signs = dict.fromkeys(filter(None, (sign_of(drawing, id_) for id_ in drawing.parts)))
    order = {ALL: 0, ANY: 1, "some": 2}
    return [
        (kind, text, say(f"draw_needs_{kind}", **dict(zip("nm", text.split("/"), strict=False))))
        for kind, text in sorted(signs, key=lambda one: (order[one[0]], one[1]))
    ]
