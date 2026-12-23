# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""One run, step by step: the parts stand on top, and each step is a row below them.

It needs no new data. The rows tell what happens, how long it took so far, and what a missing
part does.
"""

from dataclasses import dataclass, field

from .dress import edge
from .fit import fitted
from .legend import EDGE, WORDS, title
from .mirror import as_read
from .paint import BIG, RAIL, SMALL, Ground, draw_part, icons_of, inside, open_svg, rule, said_again
from .place import Box, part_size
from .rules import RULES
from .runs import CHANGED, NEVER, UNKNOWN, WORKS, ahead, clock, say_time, touches, walk
from .shapes import WAIT, fate_mark, number_on, stamp, text
from .text import width, wrap
from .words import listed, say, sentences

STORY, ANSWER = 330, 250
GAP, ROW, TEXT_LINE = 20, 72, 21
SAY, ON_LINE = 17, 15
HEAD = 1.15  # people read the names from the same distance as the steps
SLOW = RULES["slow"]
CAPTION = 34


@dataclass
class Row:
    """One step with the things that people want to know about it."""

    number: str
    index: int
    say: str
    name: str
    start: str
    end: str
    waits: bool
    so_far: str
    slowest: bool
    without: str
    why: str
    back: bool = False
    lines: list[str] = field(default_factory=list)


def rows(drawing, run):
    """The steps of a run in the full form."""
    times = [step.takes for step in run.steps]
    known, ends_at, out = [t for t in times if t], clock(run), []
    late = [
        step.split is not None
        and run.splits[step.split].wait == "first"
        and step.way != ahead(run, step.split)
        for step in run.steps
    ]
    counts = [t for t, no in zip(times, late, strict=True) if t and not no]
    for index, step in enumerate(run.steps):
        total, sure = ends_at[index]
        ends = touches(step, drawing)
        link = drawing.links.get(step.link)
        so_far = say("row_none") if step.takes is None else say_time(step.takes)
        if not known:  # one note below the drawing is enough
            so_far = ""
        if step.moment and total:
            so_far = listed((so_far, say("row_sure" if sure else "row_least", x=say_time(total))))
        end = walk(run, drawing, {ends[-1]})
        slowest = (
            len(known) == len(run.steps) > 1
            and not late[index]
            and step.takes == max(counts, default=0)
        )
        slowest = slowest and step.takes > SLOW * ends_at[-1][0]
        out.append(
            Row(
                step.number,
                index,
                step.say,
                _words_on(link, step),
                ends[0],
                ends[-1],
                link is None or step.back or link.waits,
                so_far,
                slowest,
                end.result,
                _why(end),
                step.back,
            )
        )
    return out


def _words_on(link, step):
    if not link:
        return ""
    return link.answer or link.name if step.back else link.name


def _why(end):
    if end.say == NEVER:
        return ""
    if end.result == UNKNOWN:
        return say("unknown")
    said = end.say or listed(filter(None, end.skipped.values()), long=True)
    return said or {CHANGED: say("draw_changes"), WORKS: say("draw_works")}.get(
        end.result, say("draw_stops")
    )


@as_read
def paint_steps(drawing, run, look, colours=None, id_="steps"):
    """Draw the SVG. `colours` are CSS variables for a page, as in `paint`."""
    ink, table = colours or look["day"], rows(drawing, run)
    seen = list(dict.fromkeys(part for row in table for part in (row.start, row.end)))
    head = {part: part_size(drawing.parts[part], drawing.show) for part in seen}
    head = {part: (w * HEAD, h * HEAD) for part, (w, h) in head.items()}
    middle = _columns(drawing, seen, head, table)
    left, right = STORY + EDGE, max(middle[part] + head[part][0] / 2 for part in seen)
    told = any(row.why and row.without != UNKNOWN for row in table)
    side = ANSWER if told else 0  # a column that only says "not known" helps nobody
    wide, tall = right + GAP + side, round(max(high for _, high in head.values()))
    top = tall + 20
    out = [_words(left - 20, top - 30, 600, say("draw_what"), ink, "end")]
    if told:
        out.append(_words(right + GAP, top - 30, 600, say("draw_without"), ink))
    y, bands, body, joined = top, [], [], {}
    for n, row in enumerate(table):
        split = run.steps[n].split
        if split is not None and split not in joined:
            joined[split] = [y, y]
            y += CAPTION
        row.lines = wrap(row.say, SAY, STORY - 30)
        why = wrap(row.why, SAY, ANSWER - 50) if row.why and told else []
        high = max(
            ROW, TEXT_LINE * (len(row.lines) + bool(row.so_far)) + 30, TEXT_LINE * len(why) + 22
        )
        if look["ground"] in ("line", "dash"):
            bands.append(f'<path d="M0 {y + high}H{wide:g}" fill="none"{rule(look, ink)}/>')
        elif not n % 2 and look["ground"] == "fill":
            bands.append(
                f'<rect class="band" x="0" y="{y}" width="{wide:g}" height="{high}" rx="10" fill="{ink["zone"]}"/>'
            )
        back = ink["zone"] if not n % 2 and look["ground"] == "fill" else ink["page"]
        body.append(_row(row, y, high, middle, right + GAP, wide, why, look, ink, back))
        y += high
        if split is not None:
            joined[split][1] = y
    body += [_joined(run.splits[n], *at, wide, ink) for n, at in joined.items()]
    threads = [
        f'<path d="M{middle[part]:g} {tall}V{y}" stroke="{ink["line"]}" stroke-width="1.25" stroke-dasharray="2 5"/>'
        for part in seen
    ]
    ground = Ground(None, None, ink)
    boxes = [
        draw_part(
            drawing,
            drawing.parts[part],
            Box((middle[part] - w / 2) / HEAD, 0, w / HEAD, tall / HEAD),
            look,
            ink,
            ground,
            None,
        )
        for part, (w, _) in head.items()
    ]
    foot = [f'<path d="M0 {y + 28}H{wide:g}" stroke="{ink["rim"]}" stroke-width="1.5"/>']
    notes = [say("draw_small_head")] if any(row.back for row in table) else []
    notes += [say("draw_dashed")] if any(not row.waits for row in table) else []
    note = sentences([*notes, say("draw_numbers"), times_from(drawing)])
    foot.append(text(0, y + 60, WORDS, 400, ink["quiet"], note, fit=("note", wide)))
    frame = Box(-EDGE, -EDGE, round(wide) + 2 * EDGE, y + 60 + 20 + 2 * EDGE)
    picture = "".join(
        [
            *out,
            *bands,
            *threads,
            f'<g class="heads-at" data-scale="{HEAD}" transform="scale({HEAD})">',
            *boxes,
            "</g>",
            *body,
            *foot,
        ]
    )
    return framed(
        drawing, run, frame, look, ink, picture, id_, bool(colours), "draw_view_steps", seen
    )


def times_from(drawing):
    """One sentence about the origin of the times, or nothing when the data doesn't say it."""
    if drawing.times.strip().lower() == "made up":
        return say("draw_made_up")
    return say("draw_times", x=drawing.times) if drawing.times else ""


def framed(drawing, run, frame, look, ink, picture, id_, page, view, shown=()):
    """The picture with its title. A page has its own title, so it hides this one. `view` is the key
    of the words for it, and `shown` are the parts that have a box here."""
    name = say("draw_view", x=run.name, y=say(view))
    head, above = title(drawing.title, name, frame.x, frame.y, frame.w, look, ink)
    said = sentences(f"{step.number}. {step.say}" for step in run.steps)
    full = Box(frame.x, frame.y - above, frame.w, frame.h + above)
    whole = (
        open_svg(
            frame if page else full, full, look, id_, name, said, ink, icons_of(drawing, shown)
        )
        + f'<g class="title"{HIDDEN if page else ""}{said_again(drawing.title, name, frame, page)}>{head}</g>{picture}</svg>'
    )
    return whole if page else fitted(whole, look["font"]["text"])


HIDDEN = ' display="none"'


def _columns(drawing, seen, head, table):
    """The middle of each part. Neighbours stand further apart when the words between are long."""
    middle, x = {}, STORY + EDGE
    for n, part in enumerate(seen):
        far = head[part][0] / 2
        x += far
        if n:
            before = seen[n - 1]
            words = [row.name for row in table if {row.start, row.end} == {part, before}]
            room = max((width(name, ON_LINE) + 50 for name in words), default=0)
            x = max(x, middle[before] + room)
        middle[part] = round(x)
        x = middle[part] + far + GAP
    return middle


def _row(row, y, high, middle, answer, wide, why, look, ink, back):
    centre = y + high / 2
    told = len(row.lines) + bool(row.so_far)
    first = centre - TEXT_LINE * told / 2 + 15
    x = STORY + EDGE - 20
    out = [f'<g class="row" data-step="{row.index}">']
    out.append(
        f'<rect class="press" x="0" y="{y}" width="{wide:g}" height="{high}" fill="none" pointer-events="all"/>'
    )
    out += [
        text(x, first + TEXT_LINE * n, SAY, 600, ink["ink"], line, "end", fit=("say", STORY - 14))
        for n, line in enumerate(row.lines)
    ]
    said = say("row_slow", x=row.so_far) if row.slowest else row.so_far
    colour = ink["alarm"] if row.slowest else ink["quiet"]
    last = first + TEXT_LINE * len(row.lines)
    if row.so_far:
        out.append(
            text(
                x,
                last,
                13,
                600 if row.slowest else 400,
                colour,
                said,
                "end",
                fit=("time", STORY - 14),
            )
        )
    a, b, thick = middle[row.start], middle[row.end], max(1, look["line"]) * 1.75
    at = centre + (8 if row.name else 0)
    if a != b:
        side = 1 if b > a else -1
        dash = "" if row.waits else WAIT
        far = (
            (BIG * SMALL if row.back else BIG)
            * (1.4 if look["run"] == "rail" else 1)
            * look["head"]
            * max(1, look["line"] / 2)
        )
        way, inner = f"M{a:g} {at:g}H{b - far * side:g}", ""
        if look["run"] == "rail":
            thick *= RAIL
            dash, inner = "", inside(way, thick, ink, dash)
        out.append(
            edge(way, ink["signal"], thick, ink, dash)
            + f'<path class="line" d="{way}" stroke="{ink["signal"]}" stroke-width="{thick:g}"{dash}/>{inner}'
            f'<path class="head" d="M{b:g} {at:g}l{-far * side:g} {-far * 0.57:g}v{far * 1.14:g}Z" fill="{ink["signal"]}" stroke="{ink["tip"]}" '
            'stroke-width="1.5" stroke-linejoin="round"/>'
        )
    if row.name:
        long, mid = width(row.name, ON_LINE) + 12, (a + b) / 2
        out.append(
            f'<rect x="{mid - long / 2:g}" y="{at - 31:g}" width="{long:g}" height="21" class="patch" fill="{back}"/>'
            + text(
                mid, at - 15.5, ON_LINE, 600, ink["ink"], row.name, "middle", fit=("line", long - 4)
            )
        )
    out.append(stamp(a, at, 11, look, ink) + number_on(a, at, row.number, ink))
    if why and row.without != WORKS:
        out.append(fate_mark(answer + 13, centre, row.without, ink))
    top = centre - TEXT_LINE * len(why) / 2 + 13
    out += [
        text(
            answer + 36,
            top + TEXT_LINE * n,
            SAY,
            400,
            ink["quiet" if row.without == UNKNOWN else "ink"],
            line,
            fit=("why", ANSWER - 38),
        )
        for n, line in enumerate(why)
    ]
    return "".join(out) + "</g>"


def _joined(split, top, bottom, wide, ink):
    """A bar beside the steps of a split, and one sentence about how they go."""
    kind = say("draw_together" if split.kind == "together" else "draw_in_turn")
    said = sentences([kind, say("draw_first" if split.wait == "first" else "draw_all")])
    return (
        f'<g class="split"><path d="M4 {top + 6}V{bottom - 6}" fill="none" stroke="{ink["signal"]}" stroke-width="4" stroke-linecap="round"/>'
        + text(18, top + CAPTION / 2 + 6, 14, 700, ink["ink"], said, fit=("split", wide - 30))
        + "</g>"
    )


def _words(x, y, weight, words, ink, anchor="start"):
    return text(x, y, 14, weight, ink["quiet"], words, anchor)
