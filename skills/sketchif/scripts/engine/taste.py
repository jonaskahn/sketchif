# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What the script says about a look that is allowed. It warns, and it never stops anybody."""

from .colour import CLEAR, apart

GOOD = 19.5  # a little less than CLEAR, because the colours are rounded


def look_notes(look):
    """One line for each thing that is worth another look. `look` is a full one."""
    return [
        f"{look['name']}: {line}" for time in ("day", "night") for line in _eyes(time, look[time])
    ]


def _eyes(time, ink):
    """The main run has to differ from the other arrows, also without red and green."""
    far = min(apart(ink["signal"], ink["line"], eye) for eye in ("protan", "deutan"))
    if far < GOOD:
        yield (
            f"by {time}, colour-blind people can take the main run for another arrow "
            f"({far:.0f}, and {CLEAR} is clear). Make signal and line differ in how light they are."
        )
