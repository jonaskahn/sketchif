# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Hands for the tests: they change a file as people do in draw.io or Excalidraw, and as those tools
then save it. Every method takes the level first: None for the big drawing, or the id of a smaller
one."""

import re
import xml.etree.ElementTree as xml
from html import escape, unescape


class Drawio:
    """A draw.io file in the hands of somebody."""

    def __init__(self, text):
        self.root, self.next = xml.fromstring(text), 1

    def text(self):
        return xml.tostring(self.root, encoding="unicode")

    def page(self, level):
        id_ = f"in-{level}" if level else "drawing"
        return next(one for one in self.root if one.get("id") == id_)

    def cells(self, level):
        return self.page(level).find(".//root")

    def item(self, level, id_):
        return next(one for one in self.cells(level) if one.get("id") == id_)

    def cell(self, level, id_):
        item = self.item(level, id_)
        return item if item.tag == "mxCell" else item.find("mxCell")

    def move(self, level, id_, right, down, kind="part"):
        place = self.cell(level, f"{kind}:{id_}").find("mxGeometry")
        for name, by in (("x", right), ("y", down)):
            place.set(name, f"{float(place.get(name)) + by:g}")

    def rename(self, level, id_, name):
        """draw.io keeps the HTML around the words that people type."""
        item = self.item(level, f"part:{id_}")
        item.set("label", re.sub(r"^[^<]*", lambda _: escape(name), item.get("label")))

    def rename_arrow(self, level, key, name):
        item = self.item(level, f"link:{key}")
        steps = re.match(r"\d+[a-z]?(, \d+[a-z]?)*(: |$)", item.get("label"))
        item.set("label", f"{steps[0].removesuffix(': ')}: {name}" if steps else name)

    def rename_group(self, level, id_, name):
        self.item(level, f"group:{id_}").set("label", name)

    def add(self, level, name, x, y, group=None, style="rounded=0;whiteSpace=wrap;html=1;", **more):
        """A new box, with the id that draw.io makes up."""
        id_ = f"Zk3-{self.next}"
        self.next += 1
        parent = f"group:{group}" if group else "1"
        about = {"id": id_, "value": name, "style": style, "vertex": "1", "parent": parent, **more}
        cell = xml.SubElement(self.cells(level), "mxCell", about)
        size = {"width": "120", "height": "60", "as": "geometry"}
        xml.SubElement(cell, "mxGeometry", {"x": str(x), "y": str(y), **size})
        return id_

    def join(self, level, start, end, name=""):
        """A new arrow between two cells, by the ids of the file."""
        id_ = f"Zk3-{self.next}"
        self.next += 1
        about = {"id": id_, "value": name, "style": "edgeStyle=orthogonalEdgeStyle;html=1;"}
        about |= {"edge": "1", "parent": "1", "source": start, "target": end}
        cell = xml.SubElement(self.cells(level), "mxCell", about)
        xml.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        return id_

    def delete(self, level, id_, kind="part"):
        """A box goes with its children and its arrows, as in draw.io."""
        cells, gone = self.cells(level), {f"{kind}:{id_}"}
        while True:
            more = set()
            for item in cells:
                cell = item if item.tag == "mxCell" else item.find("mxCell")
                if gone & {cell.get("parent"), cell.get("source"), cell.get("target")}:
                    more.add(item.get("id"))
            if more <= gone:
                break
            gone |= more
        for item in [one for one in cells if one.get("id") in gone]:
            cells.remove(item)

    def into(self, level, id_, group):
        """Drop a box into another group. It stays where it is on the screen."""
        cell = self.cell(level, f"part:{id_}")
        place = cell.find("mxGeometry")
        for name in ("x", "y"):
            here = self._corner(level, cell.get("parent"), name)
            there = self._corner(level, f"group:{group}" if group else "1", name)
            place.set(name, f"{float(place.get(name)) + here - there:g}")
        cell.set("parent", f"group:{group}" if group else "1")

    def _corner(self, level, id_, name):
        if id_ in ("0", "1"):
            return 0
        cell = self.cell(level, id_)
        up = self._corner(level, cell.get("parent"), name)
        return up + float(cell.find("mxGeometry").get(name))

    def fact(self, level, id_, name, value):
        item = self.item(level, f"part:{id_}")
        if value is None:
            del item.attrib[name]
        else:
            item.set(name, value)

    def name(self, level, id_):
        """The name on a box, as people read it."""
        return unescape(re.match(r"[^<]*", self.item(level, f"part:{id_}").get("label"))[0])
