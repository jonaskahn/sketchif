# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The title above the drawing and the legend below it, so that a saved picture explains itself."""

from .dress import edge, sign, sign_width
from .place import LABEL_SIZE
from .runs import CHANGED, STOPS, UNKNOWN, answers, fates, main_run, numbers
from .shapes import DASH, WAIT, fate_mark, inside_mark, number_on, stamp, text
from .text import width, wrap
from .words import say

EDGE, LINE = 36, 32
TITLE, QUESTION, WORDS = 26, 15, 13
FATES = {STOPS: "draw_stops", CHANGED: "draw_changes", UNKNOWN: "draw_nobody_said"}


def title(name, question, x, y, wide, look, ink):
    """The title and the question: (svg, height). `x` and `y` are the corner above the drawing."""
    big = look["font"].get("size", TITLE)
    tall, icon = big * 31 / 26, 44 * big / 26 if big < 34 else 60
    left = sign_width(look, icon)
    left += 16 if left else 0
    room = wide - 2 * EDGE - left
    names, asks = wrap(name, big, room), []
    if question:
        asks = wrap(question, QUESTION, room)
    high = round(EDGE + max(icon, tall * len(names) + 21 * len(asks)) - 6 + (big > TITLE) * 14)
    x, y = x + EDGE, y - high + EDGE
    out, font = [sign(look, x, y, ink, icon)], look["font"]["title"]
    out += [
        text(
            x + left,
            y + tall * 0.72 + tall * i,
            big,
            look["font"].get("weight", 700),
            ink["ink"],
            line,
            font=font,
            fit=("title", room),
        )
        for i, line in enumerate(names)
    ]
    y += tall * len(names)
    out += [
        text(x + left, y + 13 + 21 * i, QUESTION, 400, ink["quiet"], line, fit=("ask", room))
        for i, line in enumerate(asks)
    ]
    return "".join(out), high


def legend(drawing, sheet, x, y, wide, look, ink):
    """Only the signs that this drawing uses, and the words that had no room: (svg, height)."""
    signs = [*_signs(drawing, sheet, look, ink)]
    words = _words(drawing, sheet, wide - 2 * EDGE)
    if not signs and not words:
        return "", 0
    left, right, top = x + EDGE, x + wide - EDGE, y
    out = [f'<path d="M{left} {y}H{right}" stroke="{ink["rim"]}" stroke-width="1.5"/>']
    x, y = left, y + LINE
    for room, draw, told in signs:
        long = room + width(told, WORDS)
        if x > left and x + long > right:
            x, y = left, y + LINE
        out.append(
            draw(x, y)
            + text(
                x + room, y + 4.5, WORDS, 400, ink["quiet"], told, fit=("sign", long - room + 10)
            )
        )
        x += round(long + 24)
    y += LINE if signs else 0
    out += [
        text(left, y + 4.5 + 20 * i, LABEL_SIZE, 400, ink["ink"], t, fit=("key", wide - 2 * EDGE))
        for i, t in enumerate(words)
    ]
    return "".join(out), y + 20 * len(words) + 4 - top


def _signs(drawing, sheet, look, ink):
    def line(colour, thick, dash=""):
        return lambda x, y: (
            edge(f"M{x} {y}h30", colour, thick, ink, dash)
            + f'<path d="M{x} {y}h30" stroke="{colour}" stroke-width="{thick:g}"{dash}/>'
        )

    run, thick = main_run(drawing), max(1, look["line"])
    if run and numbers(drawing):
        yield 40, line(ink["signal"], thick * 1.75), run.name
    if run and any(split.kind == "together" for split in run.splits):
        yield 54, lambda x, y: _pair(x, y, look, ink), say("draw_same_number")
    if answers(drawing):
        yield 43, _both(ink["line"], thick * 0.875), say("draw_answer")
    if any(not link.waits for link in drawing.links.values()):
        dash = WAIT
        yield 40, line(ink["line"], thick * 0.875, dash), say("draw_sends")
    if any(part.inside for part in drawing.parts.values()):
        yield 34, lambda x, y: inside_mark(x + 12, y, ink), say("draw_holds")
    if any(part.outside for part in drawing.parts.values()):
        box = (
            f'<rect x="{{}}" y="{{}}" width="28" height="18" rx="5" fill="none" stroke="{ink["ink"]}" '
            f'stroke-width="1.5"{DASH}/>'
        )
        yield 38, lambda x, y: box.format(x, y - 9), say("draw_not_ours")
    seen = set(fates(drawing).values()) & set(FATES)
    first = say("draw_without_this")
    for result, key in FATES.items():
        if result in seen:
            room = 32 + (width(first, WORDS) + 12 if first else 0)
            yield room, _fate(first, room, result, ink), say(key)
            first = ""


def _pair(x, y, look, ink):
    """Two numbers of steps that go at the same time."""
    return "".join(
        stamp(x + 10 + 22 * n, y, 10, look, ink) + number_on(x + 10 + 22 * n, y, number, ink)
        for n, number in enumerate(("2a", "2b"))
    )


def _both(colour, thick):
    """An arrow with its two heads."""
    return lambda x, y: (
        f'<path d="M{x + 6} {y}h15" stroke="{colour}" stroke-width="{thick:g}"/>'
        f'<path d="M{x + 33} {y}l-13 -7.4v14.8Z" fill="{colour}"/>'
        f'<path d="M{x} {y}l7.8 -4.4v8.8Z" fill="{colour}"/>'
    )


def _fate(first, room, result, ink):
    """The words in front stay on one line with the first sign."""
    return lambda x, y: (
        (text(x, y + 4.5, WORDS, 700, ink["ink"], first, fit=("sign", room - 36)) if first else "")
        + fate_mark(x + room - 19, y, result, ink)
    )


def _words(drawing, sheet, room):
    lines, steps = [], numbers(drawing)
    for key, letter in sheet.keys.items():
        link = drawing.links[key]
        ends = say("a_to_b", a=drawing.parts[link.start].name, b=drawing.parts[link.end].name)
        lost = [] if key in sheet.labels else [say("draw_step", n=n) for n in steps.get(key, ())]
        if said := ", ".join(filter(None, (link.name, *lost))):
            lines += wrap(f"{letter or ends}: {said}", LABEL_SIZE, room)
    return lines
