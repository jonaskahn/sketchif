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
    "question": ('{"', '"}'),
}


def nodes(drawing, inner=None, prefix="", level=None):
    """The name of each part in the text: (node, level, drawing, part). A part that holds a drawing
    comes before the parts inside it."""
    for index, part in enumerate(drawing.parts.values(), 1):
        node = f"{prefix}n{index}"
        yield node, level, drawing, part
        if inner and part.inside:
            yield from nodes(inner[part.inside], inner, f"{node}_", part.inside)


def to_mermaid(drawing, look=None, inner=None):
    """Write the drawing as a Mermaid flowchart, with the colours of the boxes from a full look.
    With `inner`, a part that holds a drawing becomes a frame around it."""
    out, inner = ["flowchart LR"], inner or {}
    _level(out, drawing, inner, "", 1)
    for node, _, one, part in nodes(drawing, inner) if look and look["fills"] else ():
        if not part.outside:
            own = dressed(one, part, look, look["day"])
            colours = f"fill:{own['box']},color:{own['ink']},stroke:{own['edge']}"
            out.append(f"  style {node} {colours}")
    return "\n".join(out) + "\n"


def _level(out, drawing, inner, prefix, depth):
    ids = {id_: f"{prefix}n{index}" for index, id_ in enumerate(drawing.parts, 1)}
    both = answers(drawing)

    def scope(group, indent):
        pad = "  " * indent
        for part in drawing.parts.values():
            if part.group != group:
                continue
            node = ids[part.id]
            name = _safe(part.name) + (f"<br>{_safe(part.kind)}" if part.kind else "")
            if part.inside in inner:
                out.append(f'{pad}subgraph {node}["{name}"]')
                _level(out, inner[part.inside], inner, f"{node}_", indent + 1)
                out.append(f"{pad}end")
            else:
                before, after = SHAPES[part.mark]
                out.append(f"{pad}{node}{before}{name}{after}")
        for index, one in enumerate(drawing.groups.values(), 1):
            if one.group == group:
                out.append(f'{pad}subgraph {prefix}g{index}["{_safe(one.name)}"]')
                scope(one.id, indent + 1)
                out.append(f"{pad}end")

    def end(id_, door):
        """An arrow goes to its door inside, when somebody said which one that is."""
        one = inner.get(drawing.parts[id_].inside)
        return f"{ids[id_]}_n{list(one.parts).index(door) + 1}" if one and door else ids[id_]

    scope(None, depth)
    for link in drawing.links.values():
        words = f'|"{_safe(link.name)}"|' if link.name else ""
        arrow = "-->" if link.waits else "-.->"
        # Mermaid has only one size of head, so both ends get the same one.
        arrow = f"<{arrow}" if link.key in both else arrow
        start, stop = end(link.start, link.leaves), end(link.end, link.enters)
        out.append(f"{'  ' * depth}{start} {arrow}{words} {stop}")


def _safe(text):
    text = " ".join(text.split())
    codes = {"#": "#35;", '"': "#quot;", "<": "#lt;", ">": "#gt;", "`": "#96;"}
    return "".join(codes.get(char, char) for char in text)
