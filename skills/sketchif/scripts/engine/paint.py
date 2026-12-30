# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The drawing as SVG. The same shapes go into the page, the SVG file and the PNG."""

from html import escape

from . import counts
from .causes import sign_of
from .colour import contrast
from .dress import credits, edge, in_sight, paper
from .fit import fitted
from .fonts import faces, font_notes
from .legend import legend, title
from .look import words_on
from .measure import crossings
from .mirror import across, as_read
from .pack import notes
from .place import (
    FACT_GAP,
    FACT_LINE,
    FACT_SIZE,
    GROUP_PAD,
    KIND_LINE,
    KIND_SIZE,
    LABEL_SIZE,
    MARK_ROOM,
    NAME_LINE,
    NAME_SIZE,
    NUMBER,
    SCREEN_BAR,
    TITLE_SIZE,
    TITLE_TOP,
    Box,
    part_fact,
    part_text,
    words_high,
)
from .rules import RULES
from .runs import WORKS, answers, fates, numbers
from .shapes import WAIT, body, fate_mark, filled, gate, inside_mark, number_on, stamp, text
from .words import is_rtl, listed, say, sentences, spoken

BIG, NORMAL = 15, 13  # how long the head of an arrow is, in the main run and in the others
RAIL = 2.2  # how much wider the main run is as a rail
SMALL = 0.6  # the head of an answer, next to the one of a question
EDGE_TAIL = 22  # the lines at the end of a box that passes things on
BARE = 20  # where words begin in a box without a sign


@as_read
def paint(drawing, sheet, look, colours=None):
    """Draw the SVG. `colours` can hold real colours for a file, or CSS variables for a page."""
    ink, sheet = colours or look["day"], across(sheet) if is_rtl() else sheet
    ground, steps = Ground(drawing, sheet, ink, look), numbers(drawing)
    ends, back = fates(drawing), answers(drawing)
    pens = {key: _pen(look, ink, key in steps) for key in drawing.links}
    lines = in_sight(drawing, sheet, look)
    frame = sheet.frame
    head, above = title(drawing.title, drawing.question, frame.x, frame.y, frame.w, look, ink)
    foot, below = legend(drawing, sheet, frame.x, frame.bottom, frame.w, look, ink)
    inner = Box(frame.x, frame.y, frame.w, frame.h + below)
    full = Box(frame.x, frame.y - above, frame.w, frame.h + above + below)
    # The page has its own title. It shows this one only in the pictures that people save.
    shown, hidden = (inner, ' display="none"') if colours else (full, "")
    out = [
        open_svg(
            shown, full, look, "map", drawing.title, describe(drawing), ink, icons_of(drawing)
        ),
        f'<g class="title"{hidden}{said_again(drawing.title, drawing.question, frame, colours)}>{head}</g><g class="legend">{foot}</g>',
        '<g class="groups">',
        *(
            draw_group(drawing.groups[id_], box, look, ink, ground)
            for id_, box in sheet.borders.items()
        ),
        '</g><g class="links">',
        *(
            draw_link(
                drawing.links[k], lines[k], pens[k], k in steps, k in back, bool(colours), look, ink
            )
            for k in sorted(lines, key=lambda k: k in steps)
        ),
        *(_bridge(sheet, pens, steps, ground, look, ink, *one) for one in crossings(sheet.lines)),
        '</g><g class="labels">',
        *(
            draw_label(
                drawing.links[k], box, ink, ground, sheet.keys.get(k), steps.get(k, ()), look
            )
            for k, box in sheet.labels.items()
        ),
        '</g><g class="parts">',
        *(
            draw_part(drawing, drawing.parts[id_], box, look, ink, ground, ends.get(id_), True)
            for id_, box in sheet.boxes.items()
        ),
        "</g></svg>",
    ]
    return "".join(out) if colours else fitted("".join(out), look["font"]["text"])


def icons_of(drawing, shown=None):
    """The names of the icons that these parts show, or all of them."""
    return {part.icon for part in drawing.parts.values() if shown is None or part.id in shown}


def open_svg(shown, full, look, id_, name, said, ink, icons):
    """The start of a picture. `full` is the part that a saved file shows, with the title."""
    style = faces(look)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{shown.x:g} {shown.y:g} {shown.w:g} {shown.h:g}" '
        f'width="{shown.w:g}" height="{shown.h:g}" data-full="{full.x:g} {full.y:g} {full.w:g} {full.h:g}" '
        f'{spoken()}role="img" aria-labelledby="{id_}-t {id_}-d" font-family="{escape(look["font"]["text"])}">'
        f'<title id="{id_}-t">{escape(name)}</title><desc id="{id_}-d">{escape(said)}</desc>'
        f"{'' if ink['page'].startswith('var') else _pack_notes(look, icons)}"
        f"{font_notes(look)}{f'<style>{style}</style>' if style else ''}"
        f'<rect class="page" x="{full.x:g}" y="{full.y:g}" width="{full.w:g}" height="{full.h:g}" fill="{ink["page"]}"/>'
        + paper(look, full, id_, ink)
        + _credit(look, full, ink, icons)
    )


def _pack_notes(look, icons):
    """The notices of the icon packs go along with a file. In a page, its data has them."""
    said = notes(look["packs"], icons)
    return f"<metadata>{escape(said)}</metadata>" if said else ""


def said_again(name, question, frame, page):
    """What a page needs to set the title again, when another look has bigger letters."""
    if not page:
        return ""
    return f' data-name="{escape(name)}" data-ask="{escape(question)}" data-y="{frame.y:g}"'


def _credit(look, full, ink, icons):
    said, page = credits(look, icons), ink["page"].startswith("var")
    if not said and not page:  # in a page, another look can bring a logo
        return ""
    words = text(full.x + full.w - 14, full.y + full.h - 12, 10, 400, ink["quiet"], said, "end")
    return f'<g class="credit">{words}</g>'


def describe(drawing):
    """The drawing in words, for people who can't see it."""
    names = {
        id_: f"{part.name} ({part.tally})" if part.tally else part.name
        for id_, part in drawing.parts.items()
    }
    links = [
        say("a_to_b", a=names[link.start], b=names[link.end])
        + (f" ({link.words})" if link.words else "")
        for link in drawing.links.values()
    ]
    parts = say("draw_parts", n=len(names), x=listed(names.values()))
    return sentences([parts, say("draw_links", n=len(links), x=listed(links, long=True))])


class Ground:
    """The colour behind a point. A group inside a group is light again, so both can be seen.
    Without a sheet, everything is the page."""

    def __init__(self, drawing, sheet, ink, look=None):
        def depth(id_):
            return 0 if id_ is None else 1 + depth(drawing.groups[id_].group)

        self.page = ink["page"]
        self.fill, self.areas = {}, []
        if sheet is None:
            return
        for n, id_ in enumerate(drawing.groups):
            own = ink.get(f"zone{n}", ink["zone"])
            if look and look["ground"] != "fill":
                own = ink["page"]
            self.fill[id_] = own if depth(id_) % 2 else ink["page"]
        self.areas = [
            (sheet.borders[id_], self.fill[id_]) for id_ in sorted(sheet.borders, key=depth)
        ]

    def at(self, x, y):
        colour = self.page
        for box, own in self.areas:
            if box.x < x < box.right and box.y < y < box.bottom:
                colour = own
        return colour

    def under(self, box, round_=3):
        """A patch that hides a line and looks like the ground, also across a group's border."""
        # What lies fully under another colour only leaves a hair line at the edge.
        whole = [n for n, (area, _) in enumerate(self.areas) if _inside(box, area)]
        first = whole[-1] if whole else -1
        out = [_rect(box, self.areas[first][1] if whole else self.page, round_)]
        for area, own in self.areas[first + 1 :]:
            x, y = max(box.x, area.x), max(box.y, area.y)
            right, bottom = min(box.right, area.right), min(box.bottom, area.bottom)
            if x < right and y < bottom:
                out.append(_rect(Box(x, y, right - x, bottom - y), own))
        return "".join(out)


def _inside(box, area):
    across = area.x <= box.x and box.right <= area.right
    return across and area.y <= box.y and box.bottom <= area.bottom


def _rect(box, fill, round_=0, more=""):
    return f'<rect x="{box.x:g}" y="{box.y:g}" width="{box.w:g}" height="{box.h:g}" rx="{round_}" fill="{fill}"{more}/>'


def rule(look, ink):
    """The line of an area that has a line and no colour: a group, a row or a lane."""
    if look["ground"] in ("fill", "none"):
        return ""
    dash = ' stroke-dasharray="3 5" stroke-linecap="round"' if look["ground"] == "dash" else ""
    return f' stroke="{ink["rim"]}" stroke-width="1.25"{dash}'


def draw_group(group, box, look, ink, ground):
    word = words_on(ground.fill[group.id], ink) if look["zones"] else ink["ink"]
    x, y = box.x + GROUP_PAD, box.y + TITLE_TOP
    return (
        f'<g class="group" data-group="{group.id}">{_rect(box, ground.fill[group.id], round(look["corner"] * 1.4), rule(look, ink))}'
        f'<rect x="{x}" y="{y}" width="11" height="11" rx="{min(5.5, look["corner"] / 4):g}" fill="{word}"/>'
        + text(
            x + 19,
            y + 11,
            TITLE_SIZE,
            700,
            word,
            group.name,
            font=look["font"]["title"],
            fit=("group", box.right - x - 24),
        )
        + "</g>"
    )


def _pen(look, ink, main):
    """Colour, width and arrow size. The main run is thick and in the signal colour."""
    big = BIG * 1.4 if look["run"] == "rail" else BIG
    grow = min(1.4, max(1, look["line"] / 2)) * look["head"]
    if main:
        return ink["signal"], max(1, look["line"]) * 1.75, round(big * grow, 1)
    return ink["line"], max(1, look["line"] * 0.875), round(NORMAL * grow, 1)


def draw_link(link, line, pen, main, back=False, page=False, look=None, ink=None):
    """An arrow. The big head is where something goes in. A small one of the same shape at the
    start says that an answer comes back."""
    colour, wide, far = pen
    bend = look["bend"] if look else 10
    start = _toward(line[0], line[1], far * SMALL) if back else line[0]
    path = [f"M{start[0]:g} {start[1]:g}"]
    for before, here, after in zip(line, line[1:], line[2:], strict=False):
        a, b = _toward(here, before, bend), _toward(here, after, bend)
        path.append(f"L{a[0]:g} {a[1]:g}Q{here[0]} {here[1]} {b[0]:g} {b[1]:g}")
    tip, last = line[-1], line[-2]
    neck = _toward(tip, last, far)
    path.append(f"L{neck[0]:g} {neck[1]:g}")
    points = f' data-way="{" ".join(f"{x:g},{y:g}" for x, y in line)}"' if page else ""
    dash = "" if link.waits else WAIT
    rim = ink["tip"] if ink and colour == ink["signal"] else colour
    heads = _head("head", tip, last, far, colour, page, rim)
    if back:
        heads += _head("tail", line[0], line[1], far * SMALL, colour, page, rim)
    if back and page:
        heads += _stub("out", line[0], start, pen) + _stub("into", tip, neck, pen)
    way = "".join(path)
    rail = main and look and look["run"] == "rail"
    if rail:
        wide *= RAIL
    inner = inside(way, wide, ink, dash) if rail else ""
    return (
        f'<g class="link{" main" if main else ""}" data-link="{escape(link.key)}"{points}>{edge(way, colour, wide, ink, "" if rail else dash) if ink else ""}<path class="line" d="{way}" '
        f'fill="none" stroke="{colour}" stroke-width="{wide:g}"{"" if rail else dash}/>{inner}{heads}</g>'
    )


def inside(way, wide, ink, dash=""):
    """The light line in the middle of a rail. It's dashed when nobody waits."""
    return f'<path class="inner" d="{way}" fill="none" stroke="{ink["page"]}" stroke-width="{wide * 0.28:g}"{dash}/>'


def _stub(name, one, two, pen):
    """A piece of line under a head. A page shows it when it hides that head during a run."""
    return (
        f'<path class="stub {name}" d="M{one[0]:g} {one[1]:g}L{two[0]:g} {two[1]:g}" '
        f'stroke="{pen[0]}" stroke-width="{pen[1]:g}" opacity="0"/>'
    )


def _head(name, tip, before, far, colour, page=False, rim=""):
    """The head at `tip`, for a line that comes from `before`."""
    dx, dy = (
        (before[0] > tip[0]) - (before[0] < tip[0]),
        (before[1] > tip[1]) - (before[1] < tip[1]),
    )
    x, y, half = tip[0] + far * dx, tip[1] + far * dy, far * 0.57
    spot = f' data-tip="{tip[0]} {tip[1]}"' if page else ""  # the page can make it bigger there
    return (
        f'<path class="{name}" d="M{tip[0]} {tip[1]}L{x + half * dy:g} {y + half * dx:g}'
        f'L{x - half * dy:g} {y - half * dx:g}Z"{spot} fill="{colour}" stroke="{rim or colour}" '
        'stroke-width="1.5" stroke-linejoin="round"/>'
    )


def _bridge(sheet, pens, steps, ground, look, ink, one, two, at):
    """Where two arrows cross, the main run goes over the other one. Or else the upright one."""
    x, y = at
    upright = one if _stands(sheet.lines[one], x, y) else two
    over = upright if (one in steps) == (two in steps) else one if one in steps else two
    colour, wide, _ = pens[over]
    rail = over in steps and look["run"] == "rail"
    wide *= RAIL if rail else 1
    gap = wide / 2 + 4
    patch, way = Box(x - gap, y - 4, 2 * gap, 8), f"M{x} {y - 5}V{y + 5}"
    if over != upright:
        patch, way = Box(x - 4, y - gap, 8, 2 * gap), f"M{x - 5} {y}H{x + 5}"
    return (
        f'<g class="bridge{" main" if over in steps else ""}" data-link="{escape(over)}">{ground.under(patch, 0)}'
        f'<path class="line" d="{way}" stroke="{colour}" stroke-width="{wide:g}"/>{inside(way, wide, ink) if rail else ""}</g>'
    )


def _stands(line, x, y):
    return any(
        a[0] == b[0] == x and min(a[1], b[1]) < y < max(a[1], b[1])
        for a, b in zip(line, line[1:], strict=False)
    )


def draw_label(link, box, ink, ground, letter, steps, look):
    """The words on an arrow, after the numbers of its steps in the main run."""
    left, y = box.x + 10, box.y + box.h / 2
    out = [f'<g class="label" data-link="{escape(link.key)}">{ground.under(box)}']
    left += 0 if letter or link.words else 2
    for n in steps:
        out.append(
            f'<g class="num">{stamp(left + 9, y, 10, look, ink)}'
            + number_on(left + 9, y, n, ink)
            + "</g>"
        )
        left += NUMBER
    x = (left + box.right - 10) / 2
    if letter:
        out.append(
            f'<circle cx="{x:g}" cy="{y:g}" r="10" fill="{ink["page"]}" stroke="{ink["line"]}" stroke-width="1.5"/>'
        )
    bold = 700 if letter else 600 if steps else 400
    if letter or link.words:
        out.append(
            text(
                x,
                y + 4.5,
                LABEL_SIZE,
                bold,
                ink["ink"],
                letter or link.words,
                "middle",
                fit=None if letter else ("label", box.right - 9 - left),
            )
        )
    return "".join(out) + "</g>"


def dressed(drawing, part, look, ink):
    """The colours of one part, when the look has a colour for each role, group or part, or when this
    part has one of its own."""
    mine = part.more.get("colour")
    if isinstance(mine, str) and not part.outside:
        # A colour of its own: its words are white or black, whichever people read better.
        word = max(("#FFFFFF", "#000000"), key=lambda one: contrast(mine, one))
        out = {**ink, "edge": ink["ink"], "box": mine, "ink": word, "quiet": word, "alarm": word}
        if part.mark != "store":
            return out
        # A store is one block, so its colour goes over the whole of it, not only the strip.
        out = {name: one for name, one in out.items() if not name.startswith(("tile", "soft"))}
        out["soft"] = mine
        if filled(part, look):
            out |= {"edge": mine, "ink": mine, "page": word, "pale": word}
        return out
    if not look["fills"] or part.outside:
        return ink
    order = {
        "role": RULES["roles"],
        "group": [*drawing.groups, None],
        "part": list(drawing.parts),
    }.get(look["colour"])
    own = {"role": part.mark, "group": part.group, "part": part.id}.get(look["colour"])
    n = part.more.get("colour")
    if n is None and look["colour"] == "own":
        return ink
    n = (order.index(own) if n is None else n) % len(look["fills"])
    box, word, hush = (ink[f"{name}{n}"] for name in ("fill", "word", "hush"))
    return {**ink, "edge": ink["ink"], "box": box, "ink": word, "quiet": hush, "alarm": word}


def draw_part(drawing, part, box, look, ink, ground, fate, below=False):
    """The box of a part with its words. `below`: there is room under it for the sign of what it
    needs."""
    plain, ink = ink, dressed(drawing, part, look, ink)
    names, kinds = part_text(part)
    fact = part_fact(part, drawing.show)
    number = next((n for n, id_ in enumerate(drawing.groups) if id_ == part.group), None)
    bold, quiet = (ink["page"], ink["pale"]) if filled(part, look) else (ink["ink"], ink["quiet"])
    tall = len(names) * NAME_LINE + len(kinds) * KIND_LINE
    tall += FACT_GAP + len(fact) * FACT_LINE if fact else 0
    bar = (
        SCREEN_BAR
        if part.mark == "screen" and not part.outside and look["side"] in RULES["strips"]
        else 0
    )
    right, low = counts.room(part)  # its number stands beside its words, and its reasons below
    low = low and box.h - words_high(part, drawing.show)
    x, y = box.x + MARK_ROOM, box.y + bar + (box.h - low - bar - tall) / 2
    anchor, face = "start", look["font"]["title"] if look["font"].get("names") == "title" else ""
    tail = part.mark == "queue" and not part.outside and look["side"] in RULES["strips"]
    room = box.w - right - MARK_ROOM - (36 if tail else 14)
    if look["side"] == "none":  # only words, so they stand in the middle
        x, anchor, room = box.x + box.w / 2, "middle", box.w - 28
        if right:  # or in one line with the reasons, when a number stands beside them
            x, anchor, room = box.x + BARE, "start", box.w - right - BARE - 14
    taken = f' data-taken="{right:g} {low:g}"' if right or low else ""
    out = [
        f'<g class="part" data-part="{part.id}"{taken}>',
        body(part, number, box, look, ink, ground.at(*box.middle)),
    ]
    out += [
        text(x, y + i * NAME_LINE + 14, NAME_SIZE, 700, bold, line, anchor, face, ("name", room))
        for i, line in enumerate(names)
    ]
    y += len(names) * NAME_LINE
    out += [
        text(x, y + i * KIND_LINE + 12, KIND_SIZE, 400, quiet, line, anchor, fit=("kind", room))
        for i, line in enumerate(kinds)
    ]
    y += len(kinds) * KIND_LINE + FACT_GAP
    known = any(f.name == drawing.show and f.value for f in part.facts)
    gap = bold if filled(part, look) else ink["alarm"]
    out += [
        text(
            x,
            y + i * FACT_LINE + 12,
            FACT_SIZE,
            600,
            bold if known else gap,
            line,
            anchor,
            fit=("fact", room),
        )
        for i, line in enumerate(fact)
    ]
    if part.tally:
        middle = box.y + bar + (box.h - low - bar) / 2
        out.append(_tally(part, box.right - (EDGE_TAIL if tail else 0), middle, bold, gap))
    if low:
        out.append(_reasons(part, box, low, look, bold, quiet, gap, ink))
    if fate and fate != WORKS:
        out.append(fate_mark(box.right - 4, box.y + 4, fate, plain))
    if sign := below and sign_of(drawing, part.id):
        out.append(gate(*sign, box.middle[0], box.bottom, look, plain))
    if part.inside:
        out.append(inside_mark(box.right - 5, box.bottom - 4, plain))
    return "".join(out) + "</g>"


def _tally(part, right, middle, colour, gap):
    """How many come to this box. All these numbers end at the right edge, so people can compare
    them from box to box."""
    size, known = counts.size(part), part.tally.number is not None
    weight, fill = (700, colour) if known else (600, gap)
    x, y = right - counts.EDGE, middle + size * 0.36
    words = text(x, y, size, weight, fill, part.tally, "end")
    return f'<g class="tally">{words}</g>'


def _reasons(part, box, below, look, colour, quiet, gap, ink):
    """Why people left here: a thin line, and the numbers in front of their reasons."""
    move = BARE - MARK_ROOM if look["side"] == "none" else 0
    x, y = box.x + MARK_ROOM, box.bottom - below
    first = x + counts.column(part)
    right = box.right - 14
    out = [f'<path d="M{x:g} {y - 1:g}H{right - move:g}" stroke="{ink["rim"]}" stroke-width="1"/>']
    y += counts.GAP / 2
    for n, (number, words) in enumerate(counts.rows(part)):
        low = y + n * counts.REASON_LINE + 8
        if number:
            out.append(text(first, low, counts.REASON_SIZE, 700, colour, number, "end"))
        start = first + counts.BETWEEN * (first > x)
        fill, fit = (quiet, ("reason", right - start)) if part.reasons else (gap, None)
        out.append(text(start, low, counts.REASON_SIZE, 400, fill, words, fit=fit))
    moved = f' transform="translate({move} 0)"' if move else ""
    return f'<g class="reasons"{moved}>{"".join(out)}</g>'


def _toward(here, there, far):
    dx, dy = there[0] - here[0], there[1] - here[1]
    long = abs(dx) + abs(dy)
    step = min(far, long / 2) / long if long else 0
    return here[0] + dx * step, here[1] + dy * step
