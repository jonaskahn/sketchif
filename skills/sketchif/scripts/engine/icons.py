# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The icons of products: from the project's files into the drawing.

`icons/icons.json` is what the project knows about each product: its file or its letters,
where that comes from, and what the owner allows. So nobody looks a product up twice.
"""

import json

from .files import read_inside
from .look import letters_of
from .model import DrawingError
from .nest import levels
from .picture import as_copy, ratio, why_not

KNOWN = "icons/icons.json"


def bring_icons(drawing, folders):
    """Put a copy of every icon file into the drawing's look. Returns what people should know."""
    icons, said, wrong = dict(drawing.look.get("icons") or {}), [], []
    known = _known(folders)
    sign = drawing.look.get("sign")
    signs = [sign.get("icon")] if isinstance(sign, dict) else []
    for name in [*(p.icon for one in levels(drawing) for p in one.parts.values()), *signs]:
        if name in known and name not in icons:
            icons[name] = known[name]
    for name, icon in icons.items():
        if not isinstance(icon, dict) or not icon.get("file"):
            continue
        data = read_inside(icon["file"], folders)
        if data is None and icon.get("copy"):
            continue
        if data is None:
            icons[name] = {**icon, "letters": letters_of(name, icon)}
            said.append(f"{icon['file']} isn't there, so {name} shows letters.")
        elif why := why_not(data):
            wrong.append(f'Icon "{name}" ({icon["file"]}) {why}')
        else:
            icons[name] = {**icon, "copy": as_copy(data), "wide": ratio(data)}
    if wrong:
        raise DrawingError(wrong)
    if icons:
        drawing.look = drawing.source["look"] = {**drawing.look, "icons": icons}
    return said


def _known(folders):
    text = read_inside(KNOWN, folders)
    if text is None:
        return {}
    try:
        icons = json.loads(text)["icons"]
        return {name: icon for name, icon in icons.items() if isinstance(icon, dict)}
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise DrawingError([f'{KNOWN} must look like {{"icons": {{"name": {{...}}}}}}.']) from error
