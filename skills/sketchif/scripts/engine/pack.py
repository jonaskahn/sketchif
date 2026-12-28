# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Icon packs: "lucide/cpu" is the icon "cpu" of the pack "lucide".

`icons/icons.json` remembers each pack that the project uses: its name, its owner, its licence and
the notice that has to go along. The single icons lie in `icons/lucide/cpu.svg`, as their owner drew
them. Only the ones that a drawing uses go into it, with the notice. They become plain shapes, so
they take the colours of the look.
"""

import re
import xml.etree.ElementTree as xml

from .files import read_inside
from .picture import why_not
from .rules import RULES

NEEDED = {"name": "how people call it", "from": "where it comes from", "licence": "what allows it"}
KEPT = ("name", "by", "licence", "from", "notice", "credit", "read")
# A shape that isn't made of lines on the usual grid says so first: "fill 0 -960 960 960: M40 …".
SHAPE = re.compile(
    r"^(fill|evenodd|line) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"
    r"(?: (\d+(?:\.\d+)?))?: (.+)$",
    re.S,
)
NONE = ("none", "transparent")
NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?"
SHOWN = {"path", "circle", "ellipse", "rect", "line", "polyline", "polygon"}


def pack_of(name):
    """The pack of an icon, or None for an icon that stands alone."""
    return str(name).rpartition("/")[0] or None


def problems(id_, pack):
    """Why nobody may use this pack."""
    if not isinstance(pack, dict):
        return [f'The pack "{id_}" isn\'t in icons/icons.json. Put it there first.']
    if not pack.get("licence"):
        return [f'The pack "{id_}" has no licence, and that counts as not allowed.']
    return [f'The pack "{id_}" needs "{k}": {why}.' for k, why in NEEDED.items() if not pack.get(k)]


def with_notice(pack, folders):
    """The pack as it travels in a drawing, with the whole text of its notice. And what is missing."""
    out = {name: pack[name] for name in KEPT if pack.get(name)}
    notice = str(pack.get("notice") or "")
    if "\n" in notice or not notice:
        return out, None if notice else "has no notice. Most licences want it in every copy"
    data = read_inside(notice, folders)
    if data is not None:
        out["notice"] = data.decode("utf-8", "replace").strip()
    elif re.search(r"^\S*(/|\.(txt|md)$)", notice):
        return out, f"names {notice}, and that file isn't there"
    return out, None


def shape_of(data):
    """An icon of a pack as one shape: (shape, None), or (None, why it can't be one)."""
    if why := why_not(data):
        return None, why
    root = xml.fromstring(data)
    box = [float(n) for n in re.findall(NUMBER, root.get("viewBox") or "")]
    if len(box) != 4 or min(box[2:]) <= 0:
        return None, "has no viewBox."
    found = list(_drawn(root, {}))
    if not found or any(one is None for one in found):
        return None, "has parts that are moved or see-through. Take another style of this icon."
    kinds, colours = {kind for kind, *_ in found}, {colour for _, colour, *_ in found}
    if len(colours) > 1:
        return None, "has its own colours, so it's a logo and no icon of a pack."
    if len(kinds) > 1:
        return None, "has lines and filled shapes. Take another style of this icon."
    d, [kind] = "".join(one[3] for one in found), kinds
    if kind == "line" and box == [0, 0, 24, 24] and not _outside(d):
        return d, None if len(d) <= RULES["longestIcon"] else "is too long."
    if len(d) > RULES["longestShape"]:
        return None, f"has {len(d)} signs, and {RULES['longestShape']} is the limit."
    wide = f" {max(one[2] for one in found):g}" if kind == "line" else ""
    return f"{kind} {' '.join(f'{n:g}' for n in box)}{wide}: {d}", None


def _outside(d):
    return any(abs(float(n)) > 24 for n in re.findall(NUMBER, d))


def _drawn(node, above):
    """Every visible shape: (fill, evenodd or line; its colour; how wide; its path)."""
    name = node.tag.rpartition("}")[2]
    here = {**above, **_style(node)}
    if name in ("svg", "g"):
        for one in node:
            yield from _drawn(one, here)
        return
    if name not in SHOWN:
        return
    fill, stroke = here.get("fill", "black"), here.get("stroke", "none")
    if here.get("display") == "none" or (fill in NONE and stroke in NONE):
        return
    if "transform" in here or any(
        here.get(k, "1") != "1" for k in ("opacity", "fill-opacity", "stroke-opacity")
    ):
        yield None
        return
    d = _path(name, node.attrib)
    if stroke not in NONE and fill in NONE:
        wide = re.match(NUMBER, here.get("stroke-width", "1"))
        yield "line", stroke.lower(), float(wide[0]) if wide else 1, d
    elif stroke in NONE:
        kind = "evenodd" if here.get("fill-rule") == "evenodd" else "fill"
        yield kind, fill.lower(), 0, d
    else:
        yield None


def _style(node):
    out = {k: v.strip() for k, v in node.attrib.items() if k not in ("style", "viewBox", "d")}
    for one in (node.get("style") or "").split(";"):
        name, colon, value = one.partition(":")
        if colon:
            out[name.strip()] = value.strip()
    if node.tag.rpartition("}")[2] == "svg":
        out.pop("transform", None)
    return out


def _path(name, given):
    """Any plain shape as a path."""

    def n(key, otherwise=0.0):
        found = re.match(NUMBER, given.get(key, ""))
        return float(found[0]) if found else otherwise

    if name == "path":
        d = re.sub(r"\s+", " ", given.get("d", "").strip())
        return f"M{d[1:]}" if d[:1] == "m" else d  # the first move is the same in both forms
    if name in ("polyline", "polygon"):
        points = re.findall(NUMBER, given.get("points", ""))
        pairs = [f"{a} {b}" for a, b in zip(points[::2], points[1::2], strict=False)]
        return f"M{'L'.join(pairs)}{'Z' if name == 'polygon' else ''}" if pairs else ""
    if name == "line":
        return f"M{n('x1'):g} {n('y1'):g}L{n('x2'):g} {n('y2'):g}"
    if name in ("circle", "ellipse"):
        x, y, a, b = n("cx"), n("cy"), n("r", n("rx")), n("r", n("ry"))
        return f"M{x - a:g} {y:g}a{a:g} {b:g} 0 1 0 {2 * a:g} 0a{a:g} {b:g} 0 1 0 {-2 * a:g} 0Z"
    x, y, w, h = n("x"), n("y"), n("width"), n("height")
    a = min(n("rx", n("ry")), w / 2)
    b = min(n("ry", n("rx")), h / 2)
    if not a or not b:
        return f"M{x:g} {y:g}h{w:g}v{h:g}h{-w:g}Z"
    corner = f"a{a:g} {b:g} 0 0 1"
    return (
        f"M{x + a:g} {y:g}h{w - 2 * a:g}{corner} {a:g} {b:g}v{h - 2 * b:g}{corner} {-a:g} {b:g}"
        f"h{2 * a - w:g}{corner} {-a:g} {-b:g}v{2 * b - h:g}{corner} {a:g} {-b:g}Z"
    )


def notes(packs, icons):
    """The notices of the packs that these icons come from, for a file that carries them."""
    used = {pack_of(name) for name in icons if name}
    lines = [
        f"Icons: {pack['name']}, {pack['licence']}, from {pack['from']}\n{pack.get('notice', '')}"
        for id_, pack in (packs or {}).items()
        if id_ in used
    ]
    return "\n\n".join(line.strip() for line in lines)
