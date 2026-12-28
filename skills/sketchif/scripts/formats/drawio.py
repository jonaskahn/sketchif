# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A draw.io file with real shapes, in the look of the drawing, that people can edit and bring back.

Each smaller drawing is a page of its own, and its box links to it. A group is a container, so its
boxes move with it. The first page also carries a copy of the data, so that `bring.py` can later
tell what people changed.

`others.js` writes the same file on the page, letter by letter. The names and values are the ones of
https://www.drawio.com/docs/reference/file-format/ and of mxGraph.
"""

import json
import re
from html import escape

from engine.found import line
from engine.place import FACT_GAP
from engine.words import in_its_words

from .cells import Arrow, levels_of, thanks


@in_its_words
def to_drawio(drawing, sheet, look, inside=None, bare=False):
    """Write the drawing as an uncompressed draw.io file, by day. `inside` has the smaller ones:
    {id: (drawing, sheet)}. A `bare` file has no copy of the data, no facts and no sources."""
    levels, copy = levels_of(drawing, sheet, look, inside, bare)
    pages = "".join(_page(level, copy, bare) for level in levels)
    said = thanks(drawing, look)
    credits = f' credits="{escape(said).replace(chr(10), "&#10;")}"' if said else ""
    return f'<mxfile host="sketchif"{credits}>\n{pages}</mxfile>\n'


def _page(level, copy, bare):
    """The whole page. The copy of the data stands in the first cell of the first page."""
    own = {} if bare else {"sketchif_level": level.own}
    if copy and not level.own:
        own["sketchif"] = json.dumps(copy, ensure_ascii=False, separators=(",", ":"))
    first = _tag("mxCell", {} if own else {"id": "0"})
    if own:
        first = _tag("UserObject", {"id": "0", "label": "", **own}, first)
    cells = [first, _tag("mxCell", {"id": "1", "parent": "0"})]
    cells += [_arrow(one) if isinstance(one, Arrow) else _shape(one) for one in level.cells]
    model = {
        **{"grid": 1, "gridSize": 12, "guides": 1, "tooltips": 1, "connect": 1, "arrows": 1},
        **{"fold": 1, "page": 0, "background": level.background, "adaptiveColors": "none"},
    }
    root = "\n".join(["", "<root>", *cells, "</root>", ""])
    page = {"id": level.id, "name": level.title[:60]}
    return _tag("diagram", page, _tag("mxGraphModel", model, root)) + "\n"


def _shape(one):
    """A shape. One with a link or with fields has a holder around it."""
    names = ("x", "y", "width", "height")
    place = _tag("mxGeometry", {**dict(zip(names, one.at, strict=True)), "as": "geometry"})
    about = {"style": _style(_bare_words(one.style)), "vertex": 1, "parent": one.parent}
    kind = one.id.partition(":")[0]
    if one.opens is None and kind not in ("part", "group"):
        return _tag("mxCell", {"id": one.id, "value": _label(one), **about}, place)
    link = {"link": f"data:page/id,{one.opens}"} if one.opens else {}
    holder = "object" if kind in ("part", "group") else "UserObject"
    fields = {"id": one.id, "label": _label(one), **link, **one.fields}
    return _tag(holder, fields, _tag("mxCell", about, place))


def _arrow(one):
    at, right, down = one.spot
    points = "".join(_tag("mxPoint", {"x": x, "y": y}) for x, y in one.way[1:-1])
    shape = _tag("Array", {"as": "points"}, points) if points else ""
    if right or down:
        shape += _tag("mxPoint", {"x": right, "y": down, "as": "offset"})
    place = {**({"x": at} if at else {}), "relative": 1, "as": "geometry"}
    about = {"style": _style(one.style), "edge": 1, "parent": one.parent}
    about |= {"source": one.start, "target": one.end}
    cell = _tag("mxCell", about, _tag("mxGeometry", place, shape))
    return _tag("object", {"id": one.id, "label": one.text, **one.fields}, cell)


def _label(one):
    """The words of a shape: the first ones in its own letters, and the lines below in theirs."""
    if one.column is not None:
        return f'<div style="line-height:18px">{"<br>".join(map(_html, one.column))}</div>'
    words = _html(one.text) if one.style.get("html") else one.text
    return "\n".join([words, *(["".join(map(_div, one.more))] if one.more else [])])


def _bare_words(style):
    """Words alone. Without this, draw.io gives them a blue box."""
    if "shape" in style or "fillColor" in style:
        return style
    return {"text": None, "fillColor": "none", "strokeColor": "none", **style}


def _style(style):
    if "image" in style:  # ";" ends a value, so an address has no ";base64" there
        style = {**style, "image": style["image"].replace(";base64", "")}
    return "".join(
        f"{name};" if value is None else f"{name}={_number(value)};"
        for name, value in style.items()
    )


def _number(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def _tag(name, fields, inner=""):
    about = "".join(f' {key}="{_quoted(value)}"' for key, value in fields.items())
    return f"<{name}{about}>{inner}</{name}>" if inner else f"<{name}{about}/>"


def _quoted(value):
    """A value in XML. A sign that XML can't hold goes away."""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", _number(value))
    codes = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}
    codes |= {"\n": "&#10;", "\r": "&#13;", "\t": "&#9;"}
    return re.sub(r'[&<>"\n\r\t]', lambda found: codes[found[0]], text)


def _html(text):
    text = line(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return text.replace('"', "&quot;")


def _div(one):
    """A line of a label in letters of its own."""
    names = (f"'{name}'" if re.search(r"\W", name) else name for name in one.font.split(","))
    font = ",".join(names).replace("'sans-serif'", "sans-serif")
    style = f"margin-top:{FACT_GAP}px;" if one.what == "fact" else ""
    style += f"font-size:{one.size:g}px;font-weight:{one.weight};font-family:{font}"
    return f'<div style="{style};color:{one.colour}">{_html(one.text)}</div>'
