# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Hands for the tests: they change a file as people do in draw.io or Excalidraw, and as those tools
then save it. Every method takes the level first: None for the big drawing, or the id of a smaller
one."""

import json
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


class Excalidraw:
    """An Excalidraw file in the hands of somebody. A box is a group there, and moves with all that
    stands on it."""

    def __init__(self, text):
        self.file, self.next = json.loads(text), 1

    def text(self):
        return json.dumps(self.file, ensure_ascii=False)

    @property
    def elements(self):
        return self.file["elements"]

    def named(self, level, id_):
        name = f"in-{level}" if level else "drawing"
        return f"{name}/{id_}" if id_ else name

    def item(self, level, id_):
        name = self.named(level, id_)
        return next(one for one in self.elements if one["id"] == name)

    def group(self, level, id_, kind="part"):
        """Everything that is selected with a press on a box or a group."""
        name = self.named(level, f"{kind}:{id_}")
        return [one for one in self.elements if name in one["groupIds"]]

    def move(self, level, id_, right, down, kind="part"):
        for one in self.group(level, id_, kind):
            one["x"], one["y"] = one["x"] + right, one["y"] + down

    def _type(self, one, words):
        one["text"], one["originalText"] = words, words

    def rename(self, level, id_, name):
        self._type(self.item(level, f"part:{id_}/name"), name)

    def rename_arrow(self, level, key, name):
        one = self.item(level, f"link:{key}/name")
        steps = re.match(r"\d+[a-z]?(, \d+[a-z]?)*(: |$)", one["text"])
        self._type(one, f"{steps[0].removesuffix(': ')}: {name}" if steps else name)

    def rename_group(self, level, id_, name):
        self._type(self.item(level, f"group:{id_}/name"), name)

    def add(self, level, name, x, y, kind="rectangle", **more):
        """A new box with bound words, at a place counted from the corner of the drawing."""
        frame = self.item(level, "")
        left, top = (a + b for a, b in zip(self._xy(frame), self._begin(frame), strict=True))
        box = self._new(kind, left + x, top + y, 120, 60, frame["id"], **more)
        if name:
            words = {"text": name, "originalText": name, "containerId": box["id"]}
            self._new("text", left + x, top + y, 100, 20, frame["id"], **words)
        return box["id"]

    def _xy(self, one):
        return one["x"], one["y"]

    def _begin(self, frame):
        return frame["customData"]["sketchif_at"][4:]

    def _new(self, kind, x, y, w, h, frame, **more):
        """An element with an id that Excalidraw makes up, just before its frame."""
        one = {"id": f"kT9-{self.next}x", "type": kind, "x": x, "y": y, "width": w, "height": h}
        self.next += 1
        one |= {"frameId": frame, "groupIds": [], "isDeleted": False, "link": None, **more}
        ids = [other["id"] for other in self.elements]
        self.elements.insert(ids.index(frame) if frame in ids else len(ids), one)
        return one

    def join(self, level, start, end, name=""):
        start, end = (id_ if "-" in id_[:4] else self.named(level, id_) for id_ in (start, end))
        ties = {
            f"{which}Binding": {"elementId": id_, "fixedPoint": [0.5, 1], "mode": "orbit"}
            for which, id_ in (("start", start), ("end", end))
        }
        more = {"points": [[0, 0], [9, 9]], "startArrowhead": None, "endArrowhead": "arrow"}
        frame = self.named(level, "")
        arrow = self._new("arrow", 0, 0, 9, 9, frame, **ties, **more)
        if name:
            words = {"text": name, "originalText": name, "containerId": arrow["id"]}
            self._new("text", 0, 0, 50, 20, frame, **words)
        return arrow["id"]

    def delete(self, level, id_, kind="part"):
        """A box goes with its group. Its arrows stay, and hang loose."""
        gone = {one["id"] for one in self.group(level, id_, kind)}
        for one in self.elements:
            one["isDeleted"] |= one["id"] in gone
            for end in ("startBinding", "endBinding"):
                if (one.get(end) or {}).get("elementId") in gone:
                    one[end] = None

    def into(self, level, id_, group):
        """Drag a box onto another group, or out of all of them."""
        box = self.item(level, f"part:{id_}")
        x, y = -900, -900
        if group:
            x, y = self._xy(self.item(level, f"group:{group}"))
        self.move(level, id_, x + 6 - box["x"], y + 6 - box["y"])

    def copy(self, level, id_, right, down):
        """Copy and paste a box: every element gets a new id, and our name stays in it."""
        ids, more = {}, []
        for one in self.group(level, id_):
            ids[one["id"]] = f"cP2-{self.next}"
            self.next += 1
            new = json.loads(json.dumps(one)) | {"id": ids[one["id"]], "boundElements": []}
            new |= {"x": one["x"] + right, "y": one["y"] + down}
            more.append(new | {"groupIds": [f"copy-{name}" for name in one["groupIds"]]})
        self.elements[:0] = more
        return ids[self.named(level, f"part:{id_}")]

    def name(self, level, id_):
        return self.item(level, f"part:{id_}/name")["originalText"]
