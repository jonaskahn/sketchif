# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Mermaid text: names, arrows and groups, in the colours of the look. Places can't travel in it.

People read this in a README, so one text shows one level, and each smaller drawing is a text of its
own. Ids are the ones of the data, so a new part changes no other line.
"""

import re

from engine.runs import answers, numbers
from engine.words import in_its_words, say

from .scene import words
from .worn import Worn

SHAPES = {
    "work": ('["', '"]'),
    "screen": ('[/"', '"/]'),
    "door": ('{{"', '"}}'),
    "queue": ('[["', '"]]'),
    "store": ('[("', '")]'),
    "person": ('(["', '"])'),
    "question": ('{"', '"}'),
}
# Words that Mermaid reads as its own, wherever they begin an id.
SIGNS = {"#": "#35;", '"': "#quot;", "<": "#lt;", ">": "#gt;", "`": "#96;"}
KEPT = re.compile(
    r"^(end|graph|flowchart|subgraph|style|linkstyle|classdef|class|click|call|href|direction|"
    r"default|interpolate|accdescr|acctitle)\b",
    re.I,
)


@in_its_words
def to_mermaid(drawing, look=None):
    """One level as a Mermaid flowchart, in the colours of a full look."""
    names, out = _names(drawing), [*_theme(look), "flowchart LR"]
    worn, full = look and Worn(drawing, look, look["day"]), _full(drawing)

    def scope(group, pad):
        for part in drawing.parts.values():
            if part.group == group:
                before, after = SHAPES[part.mark]
                out.append(f"{pad}{names[part.id]}{before}{_lines(drawing, part)}{after}")
        for one in drawing.groups.values():
            if one.group == group and one.id in full:
                out.append(f'{pad}subgraph {names[one.id, "group"]}["{_safe(one.name)}"]')
                scope(one.id, pad + "  ")
                out.append(f"{pad}end")

    scope(None, "  ")
    both, steps = answers(drawing), numbers(drawing)
    for link in drawing.links.values():
        label = ": ".join(filter(None, (", ".join(steps.get(link.key, ())), link.words)))
        arrow = "-->" if link.waits else "-.->"
        # Mermaid has only one size of head, so both ends get the same one.
        arrow = f"<{arrow}" if link.key in both else arrow
        label = f'|"{_safe(label)}"|' if label else ""
        out.append(f"  {names[link.start]} {arrow}{label} {names[link.end]}")
    if look:
        out += _colours(drawing, look, worn, names, steps, full)
    return "\n".join(out) + "\n"


def to_markdown(drawings, look=None):
    """Every level with its title, for a README: a block for each drawing. `drawings` begins with
    the big one."""
    first, *rest = drawings
    out = [f"## {_title(first.title)}", "", _block(first, look)]
    for one in rest:
        out += ["", f"### {_title(one.title)}", "", _block(one, look)]
    return "\n".join(out) + "\n"


@in_its_words
def _block(drawing, look):
    return f"```mermaid\n{to_mermaid(drawing, look)}```"


def _names(drawing):
    """The id of each part, and of each group as (id, "group"). A few can't be used as they are."""
    found, taken = {}, set()
    keys = [*drawing.parts, *((id_, "group") for id_ in drawing.groups)]
    for key in keys:
        id_ = key if isinstance(key, str) else key[0]
        name = re.sub(r"[^A-Za-z0-9_-]", "_", re.sub(r"-(?=-|$)", "_", id_))
        name = f"the_{name}" if KEPT.match(name) else name
        while name in taken:
            name += "_"
        taken.add(name)
        found[key] = name
    return found


def _theme(look):
    """Without these, Mermaid draws violet boxes with bent lines. No look yet: then plain grey."""
    if not look:
        return ["---", "config:", "  theme: neutral", "---"]
    ink = look["day"]
    colours = {
        "background": ink["page"],
        "primaryColor": ink["box"],
        "primaryTextColor": ink["ink"],
        "primaryBorderColor": ink["ink"],
        "lineColor": ink["line"],
        "clusterBkg": ink["zone"],
        "clusterBorder": ink["rim"],
        "edgeLabelBackground": ink["page"],
        "titleColor": ink["ink"],
        "fontFamily": look["font"]["text"],
    }
    return [
        *("---", "config:", "  theme: base", "  flowchart:", "    curve: linear"),
        "  themeVariables:",
        *(f'    {name}: "{value}"' for name, value in colours.items()),
        "---",
    ]


def _full(drawing):
    """The groups with something in them, as a set of ids."""
    found = set()
    for part in drawing.parts.values():
        up = part.group
        while up is not None:
            found.add(up)
            up = drawing.groups[up].group
    return found


def _colours(drawing, look, worn, names, steps, full):
    """A line for each box, for each group, and for the arrows of the main run."""
    ink = look["day"]
    for id_ in drawing.parts:
        one = worn.part(id_)
        edge = "none" if look["edge"] in ("none", "shadow") and not one.dash else one.strong
        dash = ",stroke-dasharray:6 4" if one.dash else ""
        yield (
            f"  style {names[id_]} fill:{one.fill},color:{one.ink},stroke:{edge},"
            f"stroke-width:{max(1, one.line):g}px{dash}"
        )
    line = ink["rim"] if look["ground"] in ("line", "dash") else "none"
    for id_ in filter(full.__contains__, drawing.groups):
        yield (
            f"  style {names[id_, 'group']} fill:{worn.ground(id_)},color:{worn.title(id_)},"
            f"stroke:{line}"
        )
    main = [str(n) for n, key in enumerate(drawing.links) if key in steps]
    if main:
        wide = max(1, look["line"]) * 1.75
        yield f"  linkStyle {','.join(main)} stroke:{ink['tip']},stroke-width:{wide:g}px"


def _lines(drawing, part):
    """The words of a box, with its number, why people left, and what it needs."""
    one = words(drawing, part)
    out = [part.name, part.kind, *one.get("fact", ())]
    out += [one["tally"][0]] if "tally" in one else []
    out += [" ".join(filter(None, row)) for row in one.get("why", ())]
    if sign := one.get("sign"):
        out.append(
            say(f"draw_needs_{sign[0]}", **dict(zip("nm", sign[1].split("/"), strict=False)))
        )
    return "<br>".join(_safe(line) for line in out if line)


def _safe(text):
    text = "".join(SIGNS.get(char, char) for char in _plain(text))
    # `%%{init}%%` in a name would be a command, and `&lt;` would be another sign.
    return re.sub(r"&(?=\w+;|#35;)", "#amp;", text.replace("%%", "%#37;"))


def _title(text):
    """A title in Markdown, where a sign like `<` or `*` would do something."""
    return re.sub(r"([\\`*_\[\]<>#|])", r"\\\1", _plain(text))


def _plain(text):
    return " ".join(text.split())
