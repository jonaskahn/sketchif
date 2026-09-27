# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The icons of products: from the project's files into the drawing."""

from .look import letters_of
from .model import DrawingError
from .picture import as_copy, why_not


def bring_icons(drawing, folders):
    """Put a copy of every icon file into the drawing's look. Returns what people should know."""
    icons, said, wrong = dict(drawing.look.get("icons") or {}), [], []
    for name, icon in icons.items():
        if not isinstance(icon, dict) or not icon.get("file"):
            continue
        data = _read(icon["file"], folders)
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


def _read(name, folders):
    """The file, but only from inside one of the folders."""
    for folder in folders:
        path = (folder / str(name)).resolve()
        if path.is_relative_to(folder.resolve()) and path.is_file():
            return path.read_bytes()
    return None
