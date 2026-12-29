# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The icons of products and of icon packs: from the project's files into the drawing.

`icons/icons.json` is what the project knows about each product: its file or its letters,
where that comes from, and what the owner allows. So nobody looks a product up twice.
"""

import json

from .files import read_inside
from .look import letters_of
from .model import DrawingError
from .nest import levels
from .pack import pack_of, shape_of, with_notice
from .pack import problems as not_allowed
from .picture import as_copy, ratio, why_not

KNOWN = "icons/icons.json"


def bring_icons(drawing, folders):
    """Put a copy of every icon file into the drawing's look. Returns what people should know."""
    icons, said, wrong = dict(drawing.look.get("icons") or {}), [], []
    known = _known(folders, "icons")
    sign = drawing.look.get("sign")
    signs = [sign.get("icon")] if isinstance(sign, dict) else []
    for name in [*(p.icon for one in levels(drawing) for p in one.parts.values()), *signs]:
        if name in known and name not in icons:
            icons[name] = known[name]
    packs, more, bad = _from_packs(drawing, folders, icons)
    said, wrong = [*said, *more], [*wrong, *bad]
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
    if packs or drawing.look.get("packs"):
        drawing.look = drawing.source["look"] = {**drawing.look, "packs": packs}
    return said


def _from_packs(drawing, folders, icons):
    """Put the icons of packs into `icons`. Returns the packs that the drawing uses, with their
    notices, what people should know, and why some can't be used."""
    parts = [part for one in levels(drawing) for part in one.parts.values()]
    used = dict.fromkeys(name for p in parts for name in (p.icon, *p.icons) if pack_of(name or ""))
    if not used:
        return {}, [], []
    known = _known(folders, "packs")
    for id_, pack in (drawing.look.get("packs") or {}).items():
        known[id_] = {**known.get(id_, {}), **pack} if isinstance(pack, dict) else pack
    packs, said, wrong = {}, [], []
    # An icon that is there already, and has no pack, is an icon with a slash in its name.
    used = [name for name in used if name not in icons or pack_of(name) in known]
    for id_ in dict.fromkeys(pack_of(name) for name in used):
        if bad := not_allowed(id_, known.get(id_)):
            wrong += bad
            continue
        packs[id_], lost = with_notice(known[id_], folders)
        said += [f'The pack "{id_}" {lost}.'] if lost else []
    for name in used:
        if name in icons or pack_of(name) not in packs:
            continue
        data = read_inside(f"icons/{name}.svg", folders)
        if data is None:
            said.append(f"icons/{name}.svg isn't there, so {name} shows the sign of its role.")
            continue
        shape, why = shape_of(data)
        if why:
            wrong.append(f'Icon "{name}" {why}')
        else:
            icons[name] = shape
    return packs, said, wrong


def _known(folders, table):
    text = read_inside(KNOWN, folders)
    if text is None:
        return {}
    try:
        known = json.loads(text)
        entries = known.get(table) or {} if "packs" in known else known[table]
        return {name: one for name, one in entries.items() if isinstance(one, dict)}
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise DrawingError([f'{KNOWN} must look like {{"icons": {{"name": {{...}}}}}}.']) from error
