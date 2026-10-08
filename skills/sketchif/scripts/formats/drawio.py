# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A draw.io file with real shapes. Ids and facts stay on each shape, so people can edit it."""

import xml.etree.ElementTree as xml

from engine.compose import MARGIN
from engine.look import letters_of
from engine.place import LABEL_SIZE, NAME_SIZE, TITLE_SIZE, part_fact
from engine.runs import answers, numbers
from engine.shapes import filled

SHAPES = {
    "store": {"shape": "cylinder3", "size": 8},
    "queue": {"shape": "cylinder3", "size": 8, "direction": "south"},
    "door": {"shape": "process", "size": 0.06},
}
ICON = 28
RESERVED = {"id", "label", "placeholders", "tooltip", "link"}


def to_drawio(drawing, sheet, look):
    """Write the drawing as an uncompressed draw.io file."""
    ink, frame = look["day"], sheet.frame
    file = xml.Element("mxfile", host="sketchif")
    page = xml.SubElement(file, "diagram", id="drawing", name=drawing.title[:60])
    model = xml.SubElement(
        page, "mxGraphModel", grid="1", gridSize="12", page="0", background=ink["page"]
    )
    root = xml.SubElement(model, "root")
    xml.SubElement(root, "mxCell", id="0")
    xml.SubElement(root, "mxCell", id="1", parent="0")
    move = -frame.x, -frame.y
    _title(root, drawing, ink["ink"])
    for id_, box in sheet.borders.items():
        _shape(
            root,
            f"group:{id_}",
            drawing.groups[id_].name,
            box,
            move,
            [],
            _style(
                rounded=1,
                arcSize=16,
                absoluteArcSize=1,
                fillColor=ink.get(f"zone{list(drawing.groups).index(id_)}", ink["zone"]),
                strokeColor="none",
                align="left",
                verticalAlign="top",
                spacingLeft=20,
                spacingTop=6,
                fontStyle=1,
                fontSize=TITLE_SIZE,
                fontColor=ink["ink"],
            ),
        )
    for id_, box in sheet.boxes.items():
        part = drawing.parts[id_]
        fact = " ".join(part_fact(part, drawing.show))
        label = "\n".join(filter(None, (part.name, part.kind, fact)))
        icon = look["icons"].get(part.icon)
        dark = filled(part)
        _shape(
            root,
            f"part:{id_}",
            label,
            box,
            move,
            part.facts,
            _style(
                rounded=1,
                arcSize=box.h if part.mark == "person" else look["corner"] * 2,
                absoluteArcSize=1,
                whiteSpace="wrap",
                fillColor="none" if part.outside else ink["ink"] if dark else ink["box"],
                strokeColor=ink["ink"],
                strokeWidth=look["line"],
                fontColor=ink["page"] if dark else ink["ink"],
                fontSize=NAME_SIZE,
                dashed=int(part.outside),
                spacingLeft=ICON + 12 if isinstance(icon, dict) else 4,
                **SHAPES.get(part.mark, {}),
            ),
        )
        if isinstance(icon, dict):
            _icon(root, part, icon, box, ink["page"] if dark else ink["ink"])
    steps, back = numbers(drawing), answers(drawing)
    for key, line in sheet.lines.items():
        main = key in steps
        _arrow(
            root,
            drawing.links[key],
            steps.get(key, ()),
            line,
            sheet,
            move,
            _style(
                edgeStyle="orthogonalEdgeStyle",
                rounded=1,
                endArrow="block",
                endFill=1,
                endSize=9,
                startArrow="block" if key in back else "none",
                startFill=1,
                startSize=4,
                dashed=int(not drawing.links[key].waits),
                strokeColor=ink["signal"] if main else ink["line"],
                strokeWidth=look["line"] * (1.75 if main else 1),
                fontColor=ink["ink"],
                fontStyle=int(main),
                fontSize=LABEL_SIZE,
                labelBackgroundColor=ink["page"],
                **_touch("exit", sheet.boxes[drawing.links[key].start], line[0]),
                **_touch("entry", sheet.boxes[drawing.links[key].end], line[-1]),
            ),
        )
    xml.indent(file)
    return xml.tostring(file, encoding="unicode") + "\n"


def _style(**values):
    return "".join(f"{name}={value};" for name, value in values.items()) + "html=0;"


def _holder(root, id_, label, facts):
    names = {}
    for fact in facts:
        name = (
            "".join(c if c.isalnum() and c.isascii() else "_" for c in fact.name).strip("_")
            or "fact"
        )
        name = name if name[0].isalpha() and name.lower() not in RESERVED else f"fact_{name}"
        while name in names:
            name += "_"
        value = fact.value or "not known"
        names[name] = f"{value} (from: {fact.source})" if fact.source else value
    return xml.SubElement(root, "object", id=id_, label=label, **names)


def _shape(root, id_, label, box, move, facts, style):
    cell = xml.SubElement(
        _holder(root, id_, label, facts), "mxCell", style=style, vertex="1", parent="1"
    )
    xml.SubElement(
        cell,
        "mxGeometry",
        {
            "x": str(box.x + move[0]),
            "y": str(box.y + move[1]),
            "width": str(box.w),
            "height": str(box.h),
            "as": "geometry",
        },
    )


def _icon(root, part, icon, box, colour):
    """A small picture or the letters, inside the shape, so that both move together."""
    if "copy" in icon:
        # In a draw.io style, ";" ends a value. So its data addresses have no ";base64".
        picture = icon["copy"].replace(";base64", "")
        words, style = "", _style(shape="image", aspect="fixed", image=picture)
    else:
        words = letters_of(part.icon, icon)
        style = _style(fillColor="none", strokeColor="none", fontColor=colour, fontStyle=1)
    cell = xml.SubElement(
        root,
        "mxCell",
        id=f"icon:{part.id}",
        value=words,
        style=style,
        vertex="1",
        parent=f"part:{part.id}",
    )
    size = {"width": str(ICON), "height": str(ICON), "as": "geometry"}
    xml.SubElement(cell, "mxGeometry", {"x": "10", "y": str((box.h - ICON) // 2), **size})


def _title(root, drawing, colour):
    """The title stands above the shapes, and people can move it like one."""
    words = "\n".join(filter(None, (drawing.title, drawing.question)))
    cell = xml.SubElement(
        root,
        "mxCell",
        id="title",
        value=words,
        style=_style(
            strokeColor="none",
            fillColor="none",
            fontColor=colour,
            align="left",
            fontSize=16,
            fontStyle=1,
        ),
        vertex="1",
        parent="1",
    )
    size = {"width": "600", "height": "48", "as": "geometry"}
    xml.SubElement(cell, "mxGeometry", {"x": str(MARGIN), "y": "-36", **size})


def _arrow(root, link, steps, line, sheet, move, style):
    """The step numbers of the main run stand in front of the name, like "1, 5: HTTPS"."""
    label = ": ".join(filter(None, (", ".join(map(str, steps)), link.name)))
    cell = xml.SubElement(
        _holder(root, f"link:{link.key}", label, link.facts),
        "mxCell",
        {
            "style": style,
            "edge": "1",
            "parent": "1",
            "source": f"part:{link.start}",
            "target": f"part:{link.end}",
        },
    )
    shape = xml.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
    if len(line) > 2:
        points = xml.SubElement(shape, "Array", {"as": "points"})
        for x, y in line[1:-1]:
            xml.SubElement(points, "mxPoint", x=str(x + move[0]), y=str(y + move[1]))


def _touch(name, box, point):
    return {
        f"{name}X": round((point[0] - box.x) / box.w, 4),
        f"{name}Y": round((point[1] - box.y) / box.h, 4),
        f"{name}Dx": 0,
        f"{name}Dy": 0,
    }
