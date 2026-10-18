# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Icon files: read them, refuse the unsafe ones, and carry the others as one closed picture.

An icon is never mixed with the drawing's own shapes, and never changed.
"""

import re
import xml.etree.ElementTree as xml
from base64 import b64decode, b64encode
from binascii import Error as NotBase64

MOST = 40 * 1024
SVG = "{http://www.w3.org/2000/svg"
PNG = b"\x89PNG\r\n\x1a\n"
COPY = re.compile(r"^data:image/(?:svg\+xml|png);base64,([A-Za-z0-9+/]+={0,2})$")
SHAPES = {
    "svg", "g", "defs", "symbol", "use", "title", "desc", "metadata", "style",
    "path", "rect", "circle", "ellipse", "line", "polyline", "polygon",
    "linearGradient", "radialGradient", "stop", "clipPath", "mask",
}  # fmt: skip
OUTSIDE = re.compile(r"url\(\s*['\"]?(?!#)|@import|javascript:|expression\(", re.I)


def why_not(data):
    """Why this file can't be an icon, in the words after its name. None means that it can."""
    if len(data) > MOST:
        return f"has {len(data) // 1024 + 1} KB, and {MOST // 1024} KB is the limit."
    if data.startswith(PNG):
        return None
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        return "has a DOCTYPE. Save it as a plain SVG first."
    try:
        root = xml.fromstring(data)
    except xml.ParseError:
        return "is no SVG and no PNG, or it's broken."
    if root.tag != f"{SVG}}}svg":
        return "is no SVG and no PNG, or it's broken."
    if "viewBox" not in root.attrib and not {"width", "height"} <= set(root.attrib):
        return "has no size."
    return next(filter(None, map(_unsafe, root.iter())), None)


def ratio(data):
    """How wide a picture is for its height. 1 when the file doesn't say it."""
    if data.startswith(PNG) and len(data) > 24:
        wide, high = (int.from_bytes(data[at : at + 4], "big") for at in (16, 20))
    else:
        about = xml.fromstring(data).attrib
        numbers = re.findall(r"\d+\.?\d*", about.get("viewBox", "")) if data[:1] != b"\x89" else []
        size = numbers[-2:] if len(numbers) > 3 else [about.get("width"), about.get("height")]
        try:
            wide, high = (float(re.sub(r"[a-z]+$", "", str(one))) for one in size)
        except ValueError:
            return 1
    return round(wide / high, 2) if high else 1


def as_copy(data):
    """The file as text that fits into the page."""
    kind = "png" if data.startswith(PNG) else "svg+xml"
    return f"data:image/{kind};base64,{b64encode(data).decode()}"


def copy_problem(text):
    """Why a copy inside a page can't be used. A page can come from anybody."""
    found = COPY.match(str(text))
    if not found:
        return "has a copy that is no picture."
    try:
        return why_not(b64decode(found[1], validate=True))
    except NotBase64:
        return "has a copy that is no picture."


def _unsafe(node):
    space, _, name = str(node.tag).rpartition("}")
    if space and space != SVG:
        # Notes that drawing apps leave behind. Nothing draws them.
        return "has a web page inside." if "xhtml" in space else None
    if name not in SHAPES:
        return f"has a <{name}> inside, and icons may only have plain shapes."
    for key, value in node.attrib.items():
        key = key.rpartition("}")[2].lower()
        if key.startswith("on"):
            return f"runs code ({key})."
        if OUTSIDE.search(value) or (key == "href" and not value.startswith("#")):
            return "links to something outside."
    if name == "style" and OUTSIDE.search(node.text or ""):
        return "links to something outside."
    return None
