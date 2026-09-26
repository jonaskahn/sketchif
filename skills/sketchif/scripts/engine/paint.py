# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The drawing as SVG. The same shapes go into the page, the SVG file and the PNG."""

from html import escape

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
    Box,
    part_fact,
    part_text,
)
from .text import wrap

MARKS = {
    "work": "M5 5h14v14h-14z",
    "screen": "M3 4h18v13h-18z M9 19h6v2h-6z",
    "door": "M4 3h16v18h-4v-14h-8v14h-4z",
    "queue": "M4 5h3v14h-3z M9 5h3v14h-3z M14 7l6 5l-6 5z",
    "store": "M4 5h16v4h-16z M4 10h16v4h-16z M4 15h16v4h-16z",
    "person": "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0 -16z",
}


def paint(drawing, sheet, look, colours=None):
    """Draw the SVG. `colours` can hold real colours for a file, or CSS variables for a page."""
    ink = colours or look["day"]
    frame = sheet.frame
    words, tall = _below(drawing, sheet, ink)
    frame = Box(frame.x, frame.y, frame.w, frame.h + tall)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{frame.x} {frame.y} {frame.w} {frame.h}" '
        f'width="{frame.w}" height="{frame.h}" role="img" aria-labelledby="t d" font-family="{escape(look["font"])}">',
        f'<title id="t">{escape(drawing.title)}</title><desc id="d">{escape(describe(drawing))}</desc>',
        f'<rect class="page" x="{frame.x}" y="{frame.y}" width="{frame.w}" height="{frame.h}" fill="{ink["page"]}"/>',
        '<g class="groups">',
        *(_group(drawing.groups[id_], box, look, ink) for id_, box in sheet.borders.items()),
        '</g><g class="links">',
        *(_link(drawing.links[k], line, look, ink) for k, line in sheet.lines.items()),
        '</g><g class="labels">',
        *(_label(drawing.links[k], box, ink, sheet.keys.get(k)) for k, box in sheet.labels.items()),
        '</g><g class="parts">',
        *(
            _part(drawing.parts[id_], drawing.show, box, look, ink)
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
    rows = [_text(x, y + i * 20, LABEL_SIZE, 400, ink["ink"], t) for i, t in enumerate(lines)]
    return f'<g class="below">{"".join(rows)}</g>', 20 * len(lines)


def _group(group, box, look, ink):
    return (
        f'<g class="group"><rect x="{box.x}" y="{box.y}" width="{box.w}" height="{box.h}" rx="{look["corner"] * 1.6:g}" '
        f'fill="none" stroke="{ink["rim"]}" stroke-width="1.25"/><text x="{box.x + GROUP_PAD}" y="{box.y + 23}" '
        f'font-size="{KIND_SIZE}" font-weight="600" fill="{ink["quiet"]}">{escape(group.name)}</text></g>'
    )


def _link(link, line, look, ink):
    corner = min(look["corner"], 8)
    path = [f"M{line[0][0]} {line[0][1]}"]
    for before, here, after in zip(line, line[1:], line[2:], strict=False):
        a, b = _toward(here, before, corner), _toward(here, after, corner)
        path.append(f"L{a[0]:g} {a[1]:g}Q{here[0]} {here[1]} {b[0]:g} {b[1]:g}")
    tip, last = line[-1], line[-2]
    neck = _toward(tip, last, 9)
    path.append(f"L{neck[0]:g} {neck[1]:g}")
    dx, dy = (last[0] > tip[0]) - (last[0] < tip[0]), (last[1] > tip[1]) - (last[1] < tip[1])
    dash = "" if link.waits else ' stroke-dasharray="7 5"'
    head = f"M{tip[0]} {tip[1]}L{neck[0] + 5 * dy:g} {neck[1] + 5 * dx:g}L{neck[0] - 5 * dy:g} {neck[1] - 5 * dx:g}Z"
    return (
        f'<g class="link" data-link="{escape(link.key)}"><path class="line" d="{"".join(path)}" fill="none" '
        f'stroke="{ink["line"]}" stroke-width="{look["line"]}"{dash}/><path class="head" d="{head}" fill="{ink["line"] if link.waits else ink["page"]}" '
        f'stroke="{ink["line"]}" stroke-width="{look["line"]}" stroke-linejoin="round"/></g>'
    )


def _label(link, box, ink, letter=None):
    ring = "" if letter is None else f' stroke="{ink["line"]}" stroke-width="1.5"'
    return (
        f'<g class="label" data-link="{escape(link.key)}"><rect x="{box.x}" y="{box.y}" width="{box.w}" height="{box.h}" '
        f'rx="{4 if letter is None else 10}" fill="{ink["page"]}"{ring}/><text x="{box.x + box.w / 2:g}" y="{box.y + 14}" text-anchor="middle" '
        f'font-size="{LABEL_SIZE}" fill="{ink["ink"]}">{escape(letter or link.name)}</text></g>'
    )


def _part(part, show, box, look, ink):
    names, kinds = part_text(part)
    fact = part_fact(part, show)
    tall = len(names) * NAME_LINE + len(kinds) * KIND_LINE
    tall += FACT_GAP + len(fact) * FACT_LINE if fact else 0
    top = box.y + (box.h - tall) / 2
    dash = ' stroke-dasharray="5 4"' if part.outside else ""
    icon = look["icons"].get(part.icon) if part.icon else None
    out = [
        f'<g class="part" data-part="{part.id}"><rect class="box" x="{box.x}" y="{box.y}" width="{box.w}" '
        f'height="{box.h}" rx="{look["corner"]}" fill="{ink["box"]}" stroke="{ink["line"]}" '
        f'stroke-width="{look["line"]}"{dash}/>',
        f'<path class="mark" transform="translate({box.x + 14} {box.y + box.h / 2 - 11:g}) scale(.92)" '
        + (
            f'd="{icon}" fill="none" stroke="{ink["ink"]}" stroke-width="1.6" stroke-linecap="round" '
            f'stroke-linejoin="round"/>'
            if icon
            else f'd="{MARKS[part.mark]}" fill="{ink["ink"]}"/>'
        ),
    ]
    for index, line in enumerate(names):
        out.append(
            _text(box.x + MARK_ROOM, top + index * NAME_LINE + 14, NAME_SIZE, 600, ink["ink"], line)
        )
    top += len(names) * NAME_LINE
    for index, line in enumerate(kinds):
        out.append(
            _text(
                box.x + MARK_ROOM, top + index * KIND_LINE + 12, KIND_SIZE, 400, ink["quiet"], line
            )
        )
    top += len(kinds) * KIND_LINE + FACT_GAP
    known = any(f.name == show and f.value for f in part.facts)
    for index, line in enumerate(fact):
        y = top + index * FACT_LINE + 12
        colour = ink["ink"] if known else ink["signal"]
        out.append(_text(box.x + MARK_ROOM, y, FACT_SIZE, 600, colour, line))
    return "".join(out) + "</g>"


def _text(x, y, size, weight, colour, line):
    return f'<text x="{x}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{colour}">{escape(line)}</text>'


def _toward(here, there, far):
    dx, dy = there[0] - here[0], there[1] - here[1]
    long = abs(dx) + abs(dy)
    step = min(far, long / 2) / long if long else 0
    return here[0] + dx * step, here[1] + dy * step
