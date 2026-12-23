# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""How many are left at each step, why the others left, and who owns how much.

`count` is on a part or a link, `why` and `share` are on a link. Nothing is ever worked out from a
gap: a number that nobody knows stays "not known", and what must add up is only added up when all
of it is known.
"""

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .model import Fact
from .text import width, wrap
from .words import grouped, listed, say

SIZE, REASON_SIZE, REASON_LINE = 18, 12.5, 18
EDGE, GAP, BETWEEN = 16, 16, 8  # beside the number, above the reasons, and from number to reason
REASON_LIMIT = 190
SHARE = re.compile(r"^(\d+(?:\.\d+)?)\s*%?$", re.ASCII)
NEARLY = 0.5  # shares are often rounded, like three times 33.3 %


@dataclass(frozen=True)
class Known:
    """A number with its source. `number` is None when nobody knows it."""

    number: float | None
    source: str | None = None

    def __str__(self):
        return say("unknown") if self.number is None else grouped(self.number)


def _pair(value):
    value, source = (list(value) + [None, None])[:2] if isinstance(value, list) else (value, None)
    return (None if value == "" else value), source and str(source)


def read_count(value, where, problems):
    """`400`, `[400, "report, page 3"]`, or `[]` when nobody knows it."""
    number, source = _pair(value)
    if number is not None and (type(number) is not int or number < 0):
        problems.append(f'{where}: a "count" is a whole number, like 400 or [400, "page 3"].')
        number = None
    return Known(number, source)


def read_why(value, where, problems):
    """`{"Said no": 40}`: the reasons why people left on this way. Empty: nobody knows them."""
    if value == []:
        return {}
    if not isinstance(value, dict):
        problems.append(f'{where}: "why" is an object, like {{"Said no": 40}}, or [].')
        return {}
    return {str(why): read_count(one, where, problems) for why, one in value.items()}


def read_share(value, where, problems):
    """`"40 %"`, also with a source, or `[]` when nobody knows it."""
    share, source = _pair(value)
    if share is None:
        return Known(None, source)
    found = SHARE.match(str(share).strip())
    if not found or not 0 < float(found[1]) <= 100:
        problems.append(f'{where}: "share" is a part of 100 %, like "40 %".')
        return Known(None, source)
    return Known(float(found[1]), source)


def percent(number):
    """A share as people read it, like "33.3 %"."""
    if number is None:
        return say("unknown")
    # Half goes up, as people do it and as the page does it.
    rounded = Decimal(f"{number:.9f}").quantize(Decimal("0.1"), ROUND_HALF_UP)
    return say("share_of", n=float(rounded))


def say_why(value):
    """The reasons in a comparison."""
    return listed(f"{why} {one}" for why, one in value.items()) or say("unknown")


def count_facts(value):
    """A count as a fact, so that the check asks for its source and looks it up."""
    return [_fact(say("count"), value)]


def why_facts(value):
    """The reasons as facts. One without a source has that of the count, so nobody asks for it."""
    all_ = (_fact(f"{say('count')}, {why}", one) for why, one in value.items())
    return [fact for fact in all_ if fact.source or fact.value is None]


def share_facts(value):
    """A share as a fact, with the whole number, because it is looked up like that."""
    known = value.number is not None
    return [Fact(say("share"), f"{value.number:g} %" if known else None, value.source)]


def _fact(name, one):
    return Fact(name, None if one.number is None else str(one.number), one.source)


def _ways(drawing):
    """The links into each part and out of it: {part id: (into, out)}."""
    found = {id_: ([], []) for id_ in drawing.parts}
    for link in drawing.links.values():
        found[link.end][0].append(link)
        found[link.start][1].append(link)
    return found


def settle(drawing):
    """Say where each number stands. A box shows how many come to it and why they left. So an arrow
    needs a number of its own only when several arrows come to one box."""
    for id_, (into, _) in _ways(drawing).items():
        part = drawing.parts[id_]
        counts = [link.more.get("count") for link in into]
        part.tally = part.more.get("count") or _sum(counts)
        if len(into) > 1:
            for link, count in zip(into, counts, strict=True):
                link.tags += [str(count)] if count else []
        whys = [link.more["why"] for link in into if "why" in link.more]
        part.reasons = {why: n for one in whys for why, n in one.items()} if whys else None
    for link in drawing.links.values():
        if share := link.more.get("share"):
            link.tags.append(percent(share.number))


def _sum(counts):
    """All of them together, or not known when one of them isn't. Without any count: nothing."""
    if not counts or None in counts:
        return None
    if len(counts) == 1:
        return counts[0]
    known = [one.number for one in counts]
    return Known(None if None in known else sum(known))


def problems(drawing):
    """Numbers that don't add up."""
    ways, found = _ways(drawing), []
    for id_, (into, out) in ways.items():
        part = drawing.parts[id_]
        have = part.tally and part.tally.number
        if have is not None:
            for links, few, many in (
                (into, "has {n}, but only {m} come in", "has {n}, but {m} come in"),
                (out, "has {n}, but only {m} go on", "has {n}, but {m} go on"),
            ):
                known = [_flow(link, ways, drawing) for link in links]
                total = sum(n for n in known if n is not None)
                sure = links and None not in known
                if total > have or (sure and total < have):
                    words = (few if total < have else many).format(n=f"{have:,}", m=f"{total:,}")
                    found.append(f"{part.name} {words}. {_apart(abs(have - total), total < have)}.")
        for link in into:
            found += _reasons(link, _flow(link, ways, drawing), part.name)
        shares = [link.more["share"].number or 0 for link in into if "share" in link.more]
        if sum(shares) > 100 + NEARLY:
            found.append(f"The shares of {part.name} add up to {percent(sum(shares))}.")
    return found


def _apart(n, missing):
    if missing:
        return f"{n:,} {'is' if n == 1 else 'are'} missing"
    return f"That is {n:,} too many"


def _flow(link, ways, drawing):
    """How many go this way: its own count, or that of the box, when no other way leads there."""
    own = link.more.get("count")
    if own is None and len(ways[link.end][0]) == 1:
        own = drawing.parts[link.end].tally
    return own and own.number


def _reasons(link, left, name):
    numbers = [one.number for one in link.more.get("why", {}).values()]
    total = sum(n for n in numbers if n is not None)
    if left is None or not numbers:
        return []
    if total > left or (total < left and None not in numbers):
        return [f"The reasons of {name} add up to {total:,}, but {left:,} left."]
    return []


def notes(drawing):
    """What nobody counted, and what isn't known about who owns something."""
    ways, found = _ways(drawing), []
    open_ = [part.name for part in drawing.parts.values() if _open(part)]
    if open_:
        found.append(f"Nobody said why they left: {'; '.join(open_)}.")
    uncounted = [
        drawing.parts[link.end].name
        for part in drawing.parts.values()
        if part.tally
        for link in ways[part.id][1]
        if not link.more.get("count") and not drawing.parts[link.end].tally
    ]
    if uncounted:
        found.append(f"Nobody counted how many come here: {'; '.join(dict.fromkeys(uncounted))}.")
    for id_, (into, _) in ways.items():
        shares = [link.more.get("share") for link in into]
        if not any(shares):
            continue
        rest = 100 - sum(one.number or 0 for one in shares if one)
        if rest > NEARLY:
            found.append(f"{drawing.parts[id_].name}: {percent(rest)} not known.")
    return found


def _open(part):
    """People left here, and nobody said why. When nobody left, there is nothing to say."""
    return part.reasons == {} and not (part.tally and part.tally.number == 0)


def rows(part):
    """The reasons as lines: [(number or "", words)]. A long reason goes on in the next line."""
    if _open(part):
        return [("", say("draw_why_open"))]
    if not part.reasons:
        return []
    return [
        (str(one) if n == 0 and one.number is not None else "", line)
        for why, one in part.reasons.items()
        for n, line in enumerate(
            wrap(why if one.number is not None else f"{why}: {one}", REASON_SIZE, REASON_LIMIT)
        )
    ]


def column(part):
    """How wide the numbers before the reasons are."""
    return max((width(number, REASON_SIZE) for number, _ in rows(part)), default=0)


def room(part):
    """What the number and the reasons take from the box: (at the right, at the bottom)."""
    right = width(str(part.tally), size(part)) + EDGE if part.tally else 0
    lines = rows(part)
    return right, len(lines) * REASON_LINE + GAP if lines else 0


def size(part):
    """How big the number on a box is. "Not known" is words, so it's smaller."""
    return 12 if part.tally.number is None else SIZE


def reasons_width(part):
    """How wide the reasons are, with their numbers."""
    lines = rows(part)
    first = column(part)
    return (
        max((width(words, REASON_SIZE) for _, words in lines), default=0)
        + first
        + BETWEEN * (first > 0)
    )
