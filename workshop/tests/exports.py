# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Drawings for the tests of the files for other tools: with everything that a map can show, and in
looks that differ a lot."""

import json
from functools import cache

from engine.compose import compose
from engine.look import full_look
from engine.model import build
from engine.picture import as_copy

from .support import LOOK, ROOT, example, random_system

SAIL = as_copy(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"/>')
ICONS = {"two words": {"letters": "Tw"}, "sail": {"copy": SAIL}, "gear": "M4 4h16v16h-16z"}
LOOKS = (
    {},
    {"side": "soft", "edge": "double", "groups": ["#8A5A00"], "corner": 20},
    {"side": "none", "edge": "hand", "shape": "scoop"},
    {"side": "open", "edge": "block", "ground": "line", "zones": ["#335577"]},
    {"side": "badge", "edge": "corners", "fills": ["#FFE8C0", "#CCE8D0"], "ground": "dash"},
    {"side": "plain", "edge": "shadow", "shape": "leaf", "colour": "group"},
    {"side": "plain", "edge": "offset", "shape": "pill", "line": 0, "bend": 0, "sign": []},
    {"side": "badge", "edge": "under", "shape": "cut", "sign": {"icon": "sail"}},
)

# Counts, reasons, shares, causes, names in other languages, and signs that XML and HTML read as
# their own.
FULL = {
    "title": 'Study & <people> "2026"',
    "question": "Có bao nhiêu người hoàn thành?",
    "show": "Site",
    "groups": {"all": "Everything", "end": {"name": "ある 病院", "in": "all"}, "empty": "Empty"},
    "parts": {
        "a": {
            "name": "Asked",
            "count": [6444, "report"],
            "is": "screen",
            "in": "end",
            "facts": {
                "Site": ["Hà Nội", "x.md:3"],
                "Chủ sở hữu": ["Lan & Minh", "a <b>"],
                "Ngôn ngữ": [],
                "m² / 1.5": ["12", None],
                "المالك": ["ليلى", "ملف"],
                "ID": "7",
                "1st": "one",
            },
        },
        "b": {"name": "Said yes", "kind": "in 4 <clinics>", "count": 400, "icon": "two words"},
        "c": {"name": "Finished the whole study", "is": "queue", "count": [], "in": "all"},
        "top": {"name": "停電", "needs": "any", "is": "question", "in": "all"},
        "grid--": {"name": "انقطاع الشبكة", "icon": "gear", "in": "all"},
        "fuse": {"name": "Fuse", "needs": 2},
        "f1": {"name": "F1", "is": "store", "icon": "sail"},
        "f2": {"name": "F2", "is": "person"},
        "f3": {"name": "F3", "outside": True, "is": "door"},
    },
    "links": {
        "a > b": {"why": {"Too far away from the clinic": 5000, "Didn't answer": 1044}},
        "b > c": {"name": "visits", "why": []},
        "grid-- > top": {},
        "fuse > top": {"name": "or", "share": "40 %"},
        "f1 > fuse": {},
        "f2 > fuse": {"name": 'a "b" <c>', "answer": "có", "facts": {"step 2a": ["x", "y"]}},
        "f2 > fuse #2": {"name": "again"},
        "f3 > fuse": {"waits": False, "name": "spare"},
    },
    "runs": {
        "one": {
            "name": "One & only",
            "steps": [
                {"on": "a > b", "say": 'They say "yes" & go on.', "takes": "2 days"},
                {"together": [{"on": "f2 > fuse", "say": "One."}, {"on": "f3 > fuse", "say": "2"}]},
                {"on": "f2 < fuse", "say": "Back."},
            ],
        }
    },
}


def big():
    """Drawings with many boxes, arrows and groups."""
    return [build({**random_system(seed), "look": LOOK}) for seed in range(6)]


@cache
def cases():
    """(drawing, full look, sheet, the smaller ones as {id: (drawing, sheet)}) for each case. The
    colours of the night are a look too. No look moves a box, so each drawing is placed once."""
    out = [(FULL, [{**LOOK, **look, "icons": ICONS} for look in LOOKS])]
    for path in sorted((ROOT / "examples").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        look = data["look"]
        out.append((data, [look, {**look, "day": look["night"]}]))
    out += [(example(name), [LOOK]) for name in ("new-teammate", "search", "shop")]
    found = []
    for data, looks in out:
        sheets = None
        for look in looks:
            drawing = build({**json.loads(json.dumps(data)), "look": look})
            sheets = sheets or [compose(one) for one in (drawing, *drawing.inner.values())]
            inside = dict(
                zip(
                    drawing.inner, zip(drawing.inner.values(), sheets[1:], strict=True), strict=True
                )
            )
            found.append((drawing, full_look(look, drawing.groups), sheets[0], inside))
    return found
