# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The icons of products: from the project's files into the drawing.

`icons/icons.json` is what the project knows about each product: its file or its letters,
where that comes from, and what the owner allows. So nobody looks a product up twice.
"""

import json

from .look import letters_of
from .model import DrawingError
from .picture import as_copy, why_not

KNOWN = "icons/icons.json"


def bring_icons(drawing, folders):
    """Put a copy of every icon file into the drawing's look. Returns what people should know."""
    icons, said, wrong = dict(drawing.look.get("icons") or {}), [], []
    known = _known(folders)
    for part in drawing.parts.values():
        if part.icon in known and part.icon not in icons:
            icons[part.icon] = known[part.icon]
    for name, icon in icons.items():
        if not isinstance(icon, dict) or not icon.get("file"):
            continue
        data = _read(icon["file"], folders)
        if data is None and icon.get("copy"):
            continue
        if data is None:
            icons[name] = {**icon, "letters": letters_of(name, icon)}
            said.append(f"{icon['file']} isn't there, so {name} shows letters.")
        elif why := why_not(data):
            wrong.append(f'Icon "{name}" ({icon["file"]}) {why}')
        else:
            icons[name] = {**icon, "copy": as_copy(data)}
    if wrong:
        raise DrawingError(wrong)
    if icons:
        drawing.look = drawing.source["look"] = {**drawing.look, "icons": icons}
    return said


def _known(folders):
    text = _read(KNOWN, folders)
    if text is None:
        return {}
    try:
        icons = json.loads(text)["icons"]
        return {name: icon for name, icon in icons.items() if isinstance(icon, dict)}
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise DrawingError([f'{KNOWN} must look like {{"icons": {{"name": {{...}}}}}}.']) from error


def _read(name, folders):
    """The file, but only from inside one of the folders."""
    for folder in folders:
        path = (folder / str(name)).resolve()
        if path.is_relative_to(folder.resolve()) and path.is_file():
            return path.read_bytes()
    return None
