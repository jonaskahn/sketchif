# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A draw.io file with real shapes. Ids and facts stay on each shape, so people can edit it."""

import xml.etree.ElementTree as xml

from engine.place import KIND_SIZE, LABEL_SIZE, NAME_SIZE

SHAPES = {
    "store": {"shape": "cylinder3", "size": 8},
    "queue": {"shape": "cylinder3", "size": 8, "direction": "south"},
    "door": {"shape": "process", "size": 0.06},
}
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
                fillColor="none",
                strokeColor=ink["rim"],
                align="left",
                verticalAlign="top",
                spacingLeft=20,
                spacingTop=6,
                fontStyle=1,
                fontSize=KIND_SIZE,
                fontColor=ink["quiet"],
            ),
        )
    for id_, box in sheet.boxes.items():
        part = drawing.parts[id_]
        label = part.name + (f"\n{part.kind}" if part.kind else "")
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
                fillColor=ink["box"],
                strokeColor=ink["line"],
                strokeWidth=look["line"],
                fontColor=ink["ink"],
                fontSize=NAME_SIZE,
                dashed=int(part.outside),
                **SHAPES.get(part.mark, {}),
            ),
        )
    for key, line in sheet.lines.items():
        _arrow(
            root,
            drawing.links[key],
            line,
            sheet,
            move,
            _style(
                edgeStyle="orthogonalEdgeStyle",
                rounded=1,
                endArrow="block",
                endFill=int(drawing.links[key].waits),
                dashed=int(not drawing.links[key].waits),
                strokeColor=ink["line"],
                strokeWidth=look["line"],
                fontColor=ink["ink"],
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


def _arrow(root, link, line, sheet, move, style):
    cell = xml.SubElement(
        _holder(root, f"link:{link.key}", link.name, link.facts),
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
