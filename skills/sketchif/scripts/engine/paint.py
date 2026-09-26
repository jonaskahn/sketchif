# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The drawing as SVG. The same shapes go into the page, the SVG file and the PNG."""

from html import escape

from .measure import crossings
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
    SCREEN_BAR,
    TITLE_SIZE,
    Box,
    part_fact,
    part_text,
)
from .shapes import body, filled, text
from .text import wrap

CORNER = 10


def paint(drawing, sheet, look, colours=None):
    """Draw the SVG. `colours` can hold real colours for a file, or CSS variables for a page."""
    ink = colours or look["day"]
    ground = _Ground(drawing, sheet, ink)
    frame = sheet.frame
    words, tall = _below(drawing, sheet, ink)
    frame = Box(frame.x, frame.y, frame.w, frame.h + tall)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{frame.x} {frame.y} {frame.w} {frame.h}" '
        f'width="{frame.w}" height="{frame.h}" role="img" aria-labelledby="t d" font-family="{escape(look["font"])}">',
        f'<title id="t">{escape(drawing.title)}</title><desc id="d">{escape(describe(drawing))}</desc>',
        f'<rect class="page" x="{frame.x}" y="{frame.y}" width="{frame.w}" height="{frame.h}" fill="{ink["page"]}"/>',
        '<g class="groups">',
        *(
            _group(drawing.groups[id_], box, look, ink, ground)
            for id_, box in sheet.borders.items()
        ),
        '</g><g class="links">',
        *(_link(drawing.links[k], line, look, ink, ground) for k, line in sheet.lines.items()),
        *(_bridge(drawing, sheet, look, ink, ground, *one) for one in crossings(sheet.lines)),
        '</g><g class="labels">',
        *(
            _label(drawing.links[k], box, ink, ground, sheet.keys.get(k))
            for k, box in sheet.labels.items()
        ),
        '</g><g class="parts">',
        *(
            _part(drawing, drawing.parts[id_], box, look, ink, ground)
            for id_, box in sheet.boxes.items()
        ),
        f"</g>{words}</svg>",
    ]
    return "".join(out)


def describe(drawing):
    """The drawing in words, for people who can't see it."""
    names = {id_: part.name for id_, part in drawing.parts.items()}
    links = [
        f"{names[link.start]} to {names[link.end]}" + (f" ({link.name})" if link.name else "")
        for link in drawing.links.values()
    ]
    return (
        f"{len(names)} parts: {', '.join(names.values())}. {len(links)} links: {'; '.join(links)}."
    )


class _Ground:
    """The colour behind a point. A group inside a group is light again, so both can be seen."""

    def __init__(self, drawing, sheet, ink):
        def depth(id_):
            return 0 if id_ is None else 1 + depth(drawing.groups[id_].group)

        self.page = ink["page"]
        self.fill = {}
        for n, id_ in enumerate(drawing.groups):
            own = ink.get(f"zone{n}", ink["zone"])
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
        out = [_rect(box, self.page, round_)]
        for area, own in self.areas:
            x, y = max(box.x, area.x), max(box.y, area.y)
            right, bottom = min(box.right, area.right), min(box.bottom, area.bottom)
            if x < right and y < bottom:
                out.append(_rect(Box(x, y, right - x, bottom - y), own))
        return "".join(out)


def _rect(box, fill, round_=0):
    return f'<rect x="{box.x:g}" y="{box.y:g}" width="{box.w:g}" height="{box.h:g}" rx="{round_}" fill="{fill}"/>'


def _below(drawing, sheet, ink):
    """The words that had no room on their arrow, and how much height they need."""
    if not sheet.keys:
        return "", 0
    lines = []
    for key, letter in sheet.keys.items():
        link = drawing.links[key]
        ends = f"{drawing.parts[link.start].name} to {drawing.parts[link.end].name}"
        lines += wrap(f"{letter or ends}: {link.name}", LABEL_SIZE, sheet.frame.w - 72)
    x, y = sheet.frame.x + 36, sheet.frame.bottom
    rows = [text(x, y + i * 20, LABEL_SIZE, 400, ink["ink"], t) for i, t in enumerate(lines)]
    return f'<g class="below">{"".join(rows)}</g>', 20 * len(lines)


def _group(group, box, look, ink, ground):
    x, y = box.x + GROUP_PAD, box.y + 13
    return (
        f'<g class="group">{_rect(box, ground.fill[group.id], round(look["corner"] * 1.4))}'
        f'<rect x="{x}" y="{y}" width="11" height="11" fill="{ink["ink"]}"/>'
        + text(x + 19, y + 11, TITLE_SIZE, 700, ink["ink"], group.name)
        + "</g>"
    )


def _link(link, line, look, ink, ground):
    path = [f"M{line[0][0]} {line[0][1]}"]
    for before, here, after in zip(line, line[1:], line[2:], strict=False):
        a, b = _toward(here, before, CORNER), _toward(here, after, CORNER)
        path.append(f"L{a[0]:g} {a[1]:g}Q{here[0]} {here[1]} {b[0]:g} {b[1]:g}")
    tip, last = line[-1], line[-2]
    neck = _toward(tip, last, 9)
    path.append(f"L{neck[0]:g} {neck[1]:g}")
    dx, dy = (last[0] > tip[0]) - (last[0] < tip[0]), (last[1] > tip[1]) - (last[1] < tip[1])
    dash = "" if link.waits else ' stroke-dasharray="7 5"'
    head = f"M{tip[0]} {tip[1]}L{neck[0] + 5 * dy:g} {neck[1] + 5 * dx:g}L{neck[0] - 5 * dy:g} {neck[1] - 5 * dx:g}Z"
    inside = ink["line"] if link.waits else ground.at(neck[0] + 3 * dx, neck[1] + 3 * dy)
    return (
        f'<g class="link" data-link="{escape(link.key)}"><path class="line" d="{"".join(path)}" fill="none" '
        f'stroke="{ink["line"]}" stroke-width="{_thick(look):g}"{dash}/><path class="head" d="{head}" fill="{inside}" '
        f'stroke="{ink["line"]}" stroke-width="1.5" stroke-linejoin="round"/></g>'
    )


def _bridge(drawing, sheet, look, ink, ground, one, two, at):
    """Where two arrows cross, the upright one goes over the flat one."""
    x, y = at
    over = one if _stands(sheet.lines[one], x, y) else two
    gap = _thick(look) / 2 + 4
    return (
        f'<g class="bridge" data-link="{escape(over)}">{ground.under(Box(x - gap, y - 4, 2 * gap, 8), 0)}'
        f'<path class="line" d="M{x} {y - 5}V{y + 5}" stroke="{ink["line"]}" stroke-width="{_thick(look):g}"/></g>'
    )


def _stands(line, x, y):
    return any(
        a[0] == b[0] == x and min(a[1], b[1]) < y < max(a[1], b[1])
        for a, b in zip(line, line[1:], strict=False)
    )


def _thick(look):
    return max(1, look["line"] * 0.875)


def _label(link, box, ink, ground, letter=None):
    x, y = box.middle
    ring = f'<circle cx="{x:g}" cy="{y:g}" r="10" fill="{ink["page"]}" stroke="{ink["line"]}" stroke-width="1.5"/>'
    return (
        f'<g class="label" data-link="{escape(link.key)}">{ground.under(box)}{ring if letter else ""}'
        + text(
            x,
            y + 4.5,
            LABEL_SIZE,
            700 if letter else 400,
            ink["ink"],
            letter or link.name,
            "middle",
        )
        + "</g>"
    )


def _part(drawing, part, box, look, ink, ground):
    names, kinds = part_text(part)
    fact = part_fact(part, drawing.show)
    number = next((n for n, id_ in enumerate(drawing.groups) if id_ == part.group), None)
    bold, quiet = (ink["page"], ink["pale"]) if filled(part) else (ink["ink"], ink["quiet"])
    tall = len(names) * NAME_LINE + len(kinds) * KIND_LINE
    tall += FACT_GAP + len(fact) * FACT_LINE if fact else 0
    bar = SCREEN_BAR if part.mark == "screen" and not part.outside else 0
    x, y = box.x + MARK_ROOM, box.y + bar + (box.h - bar - tall) / 2
    out = [
        f'<g class="part" data-part="{part.id}">',
        body(part, number, box, look, ink, ground.at(*box.middle)),
    ]
    out += [
        text(x, y + i * NAME_LINE + 14, NAME_SIZE, 700, bold, line) for i, line in enumerate(names)
    ]
    y += len(names) * NAME_LINE
    out += [
        text(x, y + i * KIND_LINE + 12, KIND_SIZE, 400, quiet, line) for i, line in enumerate(kinds)
    ]
    y += len(kinds) * KIND_LINE + FACT_GAP
    known = any(f.name == drawing.show and f.value for f in part.facts)
    gap = bold if filled(part) else ink["alarm"]
    out += [
        text(x, y + i * FACT_LINE + 12, FACT_SIZE, 600, bold if known else gap, line)
        for i, line in enumerate(fact)
    ]
    return "".join(out) + "</g>"


def _toward(here, there, far):
    dx, dy = there[0] - here[0], there[1] - here[1]
    long = abs(dx) + abs(dy)
    step = min(far, long / 2) / long if long else 0
    return here[0] + dx * step, here[1] + dy * step
