# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Decisions: a part that `is` a question, and its answers. An answer is the name of a link."""

QUESTION = "question"


def problems(drawing):
    """Questions that nobody can answer to the end."""
    out = {id_: [] for id_ in drawing.parts}
    for link in drawing.links.values():
        out[link.start].append(link)
    asks = [part for part in drawing.parts.values() if part.mark == QUESTION]
    found = []
    for part in asks:
        links = out[part.id]
        if not links:
            found.append(f"{part.name} is a question, but no answer leads on from it.")
        elif len(links) == 1:
            found.append(f"{part.name} is a question with only one answer.")
        names = [link.name for link in links]
        found += [
            f"Which answer leads from {part.name} to {drawing.parts[link.end].name}? "
            "Write it as the name of the link."
            for link in links
            if not link.name
        ]
        twice = dict.fromkeys(name for name in names if name and names.count(name) > 1)
        found += [f'{part.name} has the answer "{name}" more than once.' for name in twice]
    ends = _coming_to_an_end(out)
    lost = [part.name for part in asks if part.id not in ends]
    if lost:
        found.append(f"No answer ever comes to an end from here: {'; '.join(lost)}.")
    return found


def _coming_to_an_end(out):
    """The parts from which some way leads to a part with nothing after it."""
    ends = {id_ for id_, links in out.items() if not links}
    while more := {
        id_
        for id_, links in out.items()
        if id_ not in ends and any(link.end in ends for link in links)
    }:
        ends |= more
    return ends
