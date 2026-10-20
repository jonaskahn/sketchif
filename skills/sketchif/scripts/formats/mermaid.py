# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Mermaid text: names, arrows and groups. Places and facts can't travel in this format."""

from engine.paint import dressed
from engine.runs import answers

SHAPES = {
    "work": ('["', '"]'),
    "screen": ('[/"', '"/]'),
    "door": ('{{"', '"}}'),
    "queue": ('[["', '"]]'),
    "store": ('[("', '")]'),
    "person": ('(["', '"])'),
}


def to_mermaid(drawing, look=None):
    """Write the drawing as a Mermaid flowchart, with the colours of the boxes from a full look."""
    ids = {id_: f"n{index}" for index, id_ in enumerate(drawing.parts, 1)}
    out, both = ["flowchart LR"], answers(drawing)

    def scope(group, indent):
        pad = "  " * indent
        for part in drawing.parts.values():
            if part.group == group:
                before, after = SHAPES[part.mark]
                name = _safe(part.name) + (f"<br>{_safe(part.kind)}" if part.kind else "")
                out.append(f"{pad}{ids[part.id]}{before}{name}{after}")
        for index, inner in enumerate(drawing.groups.values(), 1):
            if inner.group == group:
                out.append(f'{pad}subgraph g{index}["{_safe(inner.name)}"]')
                scope(inner.id, indent + 1)
                out.append(f"{pad}end")

    scope(None, 1)
    for link in drawing.links.values():
        words = f'|"{_safe(link.name)}"|' if link.name else ""
        arrow = "-->" if link.waits else "-.->"
        # Mermaid has only one size of head, so both ends get the same one.
        arrow = f"<{arrow}" if link.key in both else arrow
        out.append(f"  {ids[link.start]} {arrow}{words} {ids[link.end]}")
    for part in drawing.parts.values() if look and look["fills"] else ():
        if not part.outside:
            own = dressed(drawing, part, look, look["day"])
            colours = f"fill:{own['box']},color:{own['ink']},stroke:{own['edge']}"
            out.append(f"  style {ids[part.id]} {colours}")
    return "\n".join(out) + "\n"


def _safe(text):
    text = " ".join(text.split())
    codes = {"#": "#35;", '"': "#quot;", "<": "#lt;", ">": "#gt;", "`": "#96;"}
    return "".join(codes.get(char, char) for char in text)
