# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The ways to see a drawing beside its map. A new one adds a line here, its traits in
`assets/views.js`, a sign in `buttons.js`, and its name as `view_...` in `words.js`."""

from collections.abc import Callable
from dataclasses import dataclass

from .lanes import paint_lanes
from .paint_plan import paint_plan
from .signs import paint_process
from .steps import paint_steps


@dataclass(frozen=True)
class View:
    """One view. `paint(drawing, one, look, colours, id_)` draws the SVG of one run, or of one entry
    of `table`, when the view has a table of its own in `more.py`."""

    paint: Callable
    table: str = "runs"


VIEWS = {
    "steps": View(paint_steps),
    "lanes": View(paint_lanes),
    "process": View(paint_process, "processes"),
    "plan": View(paint_plan, "plans"),
}


def things(drawing, view):
    """What a view can draw in this drawing: {id: a run, or an entry of its table}."""
    table = VIEWS[view].table
    return drawing.runs if table == "runs" else drawing.more.get(table, {})


def several(drawing):
    """True when some view has more than one entry of its own table, so that people must choose."""
    own = [view for view in VIEWS if VIEWS[view].table != "runs"]
    return any(len(things(o, view)) > 1 for o in (drawing, *drawing.inner.values()) for view in own)


def views_of(drawing):
    """The views that have something to show here or in a smaller drawing. The page hides the button
    of a view while people are in a drawing that has nothing for it."""
    all_ = (drawing, *drawing.inner.values())
    return [view for view in VIEWS if any(things(one, view) for one in all_)]
