# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import json
import re
import unittest
import xml.etree.ElementTree as xml

from engine.compose import compose
from engine.look import full_look
from engine.model import MARKS, build
from engine.paint import paint
from engine.picture import as_copy
from formats.drawio import to_drawio
from formats.excalidraw import to_excalidraw
from formats.mermaid import to_mermaid
from tests.exports import FULL, cases
from tests.support import LOOK, example


def shop():
    return build(example("shop"))


END = ("start", "end")


class Drawio(unittest.TestCase):
    def setUp(self):
        self.drawing = shop()
        self.root = xml.fromstring(
            to_drawio(self.drawing, compose(self.drawing), full_look(LOOK))
        ).find(".//root")

    def test_every_id_is_there_once(self):
        ids = [item.get("id") for item in self.root]
        self.assertEqual(len(ids), len(set(ids)))
        for name, table in (
            ("part", self.drawing.parts),
            ("link", self.drawing.links),
            ("group", self.drawing.groups),
        ):
            for id_ in table:
                self.assertIn(f"{name}:{id_}", ids)

    def test_arrows_are_tied_to_shapes(self):
        ids = {item.get("id") for item in self.root}
        arrows = self.root.findall(".//mxCell[@edge]")
        self.assertEqual(len(arrows), len(self.drawing.links))
        for arrow in arrows:
            self.assertLessEqual({arrow.get("source"), arrow.get("target")}, ids)

    def test_the_main_run_and_the_title_are_there(self):
        labels = {item.get("id"): item.get("label") for item in self.root}
        self.assertEqual(labels["link:app > api"], "1, 5: HTTPS")
        self.assertEqual(labels["link:support > api"], "HTTPS")
        title = next(item for item in self.root if item.get("id") == "title")
        self.assertTrue(title.get("value").startswith("Online shop\n"))

    def test_an_icon_moves_with_its_shape(self):
        copy = as_copy(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"/>')
        icons = {"x": {"copy": copy}, "y": {"letters": "Yy"}}
        parts = {id_: {"name": id_, "icon": id_} for id_ in "xy"}
        drawing = build({"parts": parts, "look": {**LOOK, "icons": icons}})
        text = to_drawio(drawing, compose(drawing), full_look(drawing.look))
        cells = {cell.get("id"): cell for cell in xml.fromstring(text).iter("mxCell")}
        self.assertEqual(cells["icon:x"].get("parent"), "part:x")
        self.assertIn(f"image={copy.replace(';base64', '')};", cells["icon:x"].get("style"))
        self.assertEqual(cells["icon:y"].get("value"), "Yy")

    def test_facts_travel_with_their_source(self):
        queue = next(item for item in self.root if item.get("id") == "part:queue")
        api = next(item for item in self.root if item.get("id") == "part:api")
        self.assertEqual(queue.get("Owner"), "not known")
        self.assertEqual(api.get("Runs_on"), "3 servers (from: made up)")


class DrawioLook(unittest.TestCase):
    """An exported file looks like the page: the signs, the fonts, the shapes and the colours."""

    def cells(self, drawing, look, sheet, inside):
        root = xml.fromstring(to_drawio(drawing, sheet, look, inside))
        for page in root:
            cells = {}
            for item in page.find(".//root"):
                cell = item if item.tag == "mxCell" else item.find("mxCell")
                pairs = (one.partition("=")[::2] for one in (cell.get("style") or "").split(";"))
                cells[item.get("id")] = item, cell, {k: v for k, v in pairs if k}
            yield page, cells

    def test_nothing_is_left_to_the_tool(self):
        """draw.io fills what a cell doesn't say with its own blue, black and Arial."""
        for drawing, look, *sheets in cases():
            own = set(look["day"].values()) | {"none", "#000000"}
            for _, cells in self.cells(drawing, look, *sheets):
                for id_, (item, cell, style) in cells.items():
                    if id_ in "01":
                        continue
                    words = item.get("label") or item.get("value")
                    needs = {"strokeColor"} if cell.get("edge") else {"fillColor", "strokeColor"}
                    needs = {"image"} if style.get("shape") == "image" else needs
                    needs |= {"fontFamily", "fontColor", "fontSize"} if words else set()
                    self.assertLessEqual(needs, set(style), id_)
                    shown = {v for k, v in style.items() if k.endswith("Color") and k[:2] != "sh"}
                    self.assertLessEqual(shown, own, id_)
                    self.assertNotIn("sketch", style)

    def test_every_box_has_its_sign(self):
        for drawing, look, *sheets in cases():
            if look["side"] == "none":
                continue
            for page, cells in self.cells(drawing, look, *sheets):
                one = drawing.inner.get(page.get("id")[3:], drawing)
                for id_ in one.parts:
                    signs = {f"mark:{id_}", f"icon:{id_}"} & set(cells)
                    self.assertTrue(signs, id_)
                    self.assertTrue(all(cells[n][1].get("parent") == f"part:{id_}" for n in signs))

    def test_a_group_takes_its_boxes_along(self):
        _, _, sheet, _ = cases()[0]
        [(_, cells)] = self.cells(*cases()[0])
        self.assertEqual(cells["part:a"][1].get("parent"), "group:end")
        self.assertEqual(cells["group:end"][1].get("parent"), "group:all")
        self.assertEqual(cells["group:end"][2]["container"], "1")
        self.assertEqual(cells["link:grid-- > top"][1].get("parent"), "group:all")
        self.assertEqual(cells["link:a > b"][1].get("parent"), "1")
        # The places are counted from the corner of the container.
        at = {id_: cells[id_][1].find("mxGeometry") for id_ in ("part:a", "group:end", "group:all")}
        box, frame = sheet.boxes["a"], sheet.frame
        whole = sum(float(one.get("x")) for one in at.values())
        self.assertEqual(whole, box.x - frame.x)

    def test_no_side_of_a_box_hides_the_end_of_an_arrow(self):
        """The box with a darker side reaches a little further down, as on the page."""
        [(_, cells)] = self.cells(*cases()[3])
        self.assertEqual(cases()[3][1]["edge"], "block")
        self.assertGreater(float(cells["link:f2 > fuse"][2]["exitY"]), 1)
        self.assertEqual(float(cells["link:f2 > fuse"][2]["entryY"]), 0)

    def test_facts_stay_readable_in_every_language(self):
        [(_, cells)] = self.cells(*cases()[0])
        facts = dict(cells["part:a"][0].attrib)
        self.assertEqual(facts["Chủ_sở_hữu"], "Lan & Minh (from: a <b>)")
        self.assertEqual(facts["Ngôn_ngữ"], "not known")
        self.assertEqual(facts["المالك"], "ليلى (from: ملف)")
        self.assertEqual(
            (facts["fact_ID"], facts["fact_1st"], facts["m____1_5"]), ("7", "one", "12")
        )
        link = cells["link:f2 > fuse"][0].attrib
        self.assertEqual(
            (link["answer"], link["step_2a"], link["step_2a_"]), ("có", "One.", "x (from: y)")
        )

    def test_numbers_reasons_and_signs_are_there(self):
        [(_, cells)] = self.cells(*cases()[0])
        self.assertEqual(cells["count:a"][0].get("value"), "6,444")
        self.assertIn("5,000", cells["why:b"][0].get("value"))
        self.assertIn("Too far away from the clinic", cells["reasons:b"][0].get("value"))
        self.assertIn("gate:fuse", cells)
        self.assertEqual(cells["link:fuse > top"][0].get("label"), "or, 40 %")

    def test_ways_in_and_out_of_a_smaller_drawing(self):
        kubernetes = next(case for case in cases() if case[0].title == "Kubernetes")
        pages = {
            page.get("id"): {
                id_: item.get("link") or item.get("label") for id_, (item, *_) in cells.items()
            }
            for page, cells in self.cells(*kubernetes)
        }
        self.assertEqual(pages["drawing"]["part:sched"], "data:page/id,in-scheduler")
        self.assertEqual(pages["in-scheduler"]["up:drawing"], "data:page/id,drawing")
        self.assertEqual(pages["in-scheduler"]["door:0"], "data:page/id,drawing")
        self.assertEqual(pages["in-filter"]["door:0"], "data:page/id,in-scheduler")


class Excalidraw(unittest.TestCase):
    """The fields are the ones that `restore.ts` of Excalidraw reads. What a file doesn't say, it
    fills with its own black, its rough lines and its handwriting."""

    def files(self):
        for drawing, look, *sheets in cases():
            yield drawing, look, json.loads(to_excalidraw(drawing, *sheets[:1], look, *sheets[1:]))

    def test_nothing_is_left_to_the_tool(self):
        every = "id type x y width height angle strokeColor backgroundColor fillStyle strokeWidth"
        every += (
            " strokeStyle roughness opacity groupIds frameId boundElements link locked customData"
        )
        more = {
            "text": "text originalText fontSize fontFamily lineHeight textAlign verticalAlign",
            "arrow": "points startBinding endBinding startArrowhead endArrowhead elbowed",
            "image": "fileId status scale crop",
            "frame": "name",
        }
        for _, look, file in self.files():
            own = {*look["day"].values(), "transparent"}
            self.assertEqual(file["appState"]["viewBackgroundColor"], look["day"]["page"])
            for one in file["elements"]:
                needs = {*every.split(), *more.get(one["type"], "").split()}
                self.assertLessEqual(needs, set(one), one["id"])
                self.assertLessEqual({one["strokeColor"], one["backgroundColor"]}, own, one["id"])
                hand = look["edge"] == "hand" and one["type"] in ("arrow", "rectangle")
                self.assertLessEqual(one["roughness"], int(hand))
                self.assertGreater(one["strokeWidth"], 0)  # a zero would become its own 2
                if one["type"] == "text":
                    self.assertIn(one["fontFamily"], (2, 3))
                    self.assertTrue(one["text"])  # an empty one is deleted
                    high = one["fontSize"] * one["lineHeight"] * (one["text"].count("\n") + 1)
                    self.assertAlmostEqual(high, one["height"], 1)

    def test_everything_hangs_together(self):
        """Each name that an element uses is there, on both sides, and every point of an arrow is
        where its box says."""
        for drawing, _, file in self.files():
            by_id = {one["id"]: one for one in file["elements"]}
            self.assertEqual(len(by_id), len(file["elements"]))
            frames = [one for one in file["elements"] if one["type"] == "frame"]
            self.assertEqual(len(frames), 1 + len(drawing.inner))
            for a, b in zip(frames, frames[1:], strict=False):
                self.assertGreater(b["x"], a["x"] + a["width"])
            for one in file["elements"]:
                for other in one["boundElements"]:
                    there = by_id[other["id"]]
                    ends = {there.get("containerId")}
                    ends |= {(there.get(f"{end}Binding") or {}).get("elementId") for end in END}
                    self.assertIn(one["id"], ends)
                if one["type"] == "image":
                    data = file["files"][one["fileId"]]
                    self.assertTrue(data["dataURL"].startswith(f"data:{data['mimeType']};base64,"))
                if one["type"] not in ("frame", "arrow"):
                    frame = by_id[one["frameId"]]  # what stands out of it would be cut off
                    self.assertGreaterEqual(one["x"], frame["x"])
                    self.assertLessEqual(one["y"] + one["height"], frame["y"] + frame["height"])
                if one["type"] != "arrow":
                    continue
                for end, (x, y) in zip(END, (one["points"][0], one["points"][-1]), strict=True):
                    tie = one[f"{end}Binding"]
                    box, (a, b) = by_id[tie["elementId"]], tie["fixedPoint"]
                    self.assertIn({"id": one["id"], "type": "arrow"}, box["boundElements"])
                    self.assertAlmostEqual(one["x"] + x, box["x"] + a * box["width"], 0)
                    self.assertAlmostEqual(one["y"] + y, box["y"] + b * box["height"], 0)

    def test_a_box_moves_with_all_that_stands_on_it(self):
        file = json.loads(to_excalidraw(*cases()[0][:1], cases()[0][2], cases()[0][1]))
        groups = {one["id"].removeprefix("drawing/"): one["groupIds"] for one in file["elements"]}
        own = [f"drawing/{id_}" for id_ in ("part:a", "group:end", "group:all")]
        for id_ in ("part:a", "part:a/name", "part:a/fact", "mark:a", "count:a/name"):
            self.assertEqual(groups[id_], own, id_)
        self.assertEqual(groups["group:end/name"], own[1:])
        self.assertEqual(groups["link:grid-- > top"], own[2:])
        self.assertEqual(groups["title/name"], [])

    def test_a_box_opens_the_frame_of_its_drawing(self):
        drawing, look, sheet, inside = next(c for c in cases() if c[0].title == "Kubernetes")
        file = json.loads(to_excalidraw(drawing, sheet, look, inside))
        links = {one["id"]: one["link"] for one in file["elements"] if one["link"]}
        there = "https://excalidraw.com/?element="
        self.assertEqual(links["drawing/part:sched"], f"{there}in-scheduler")
        self.assertEqual(links["in-filter/up:in-scheduler/name"], f"{there}in-scheduler")
        self.assertEqual(links["in-scheduler/door:0"], f"{there}drawing")
        bare = to_excalidraw(drawing, sheet, look, inside, bare=True)
        self.assertNotIn("customData", bare)


class Roles(unittest.TestCase):
    def test_every_role_in_every_format(self):
        drawing = build({"parts": {role: {"name": role, "is": role} for role in MARKS}})
        sheet, look = compose(drawing), full_look(LOOK)
        marks = re.findall(r'class="mark"[^>]* d="([^"]+)"', paint(drawing, sheet, look))
        self.assertEqual(len(set(marks)), len(MARKS))
        xml.fromstring(to_drawio(drawing, sheet, look))
        shapes = re.findall(r'^  \w+([^"]+)"', to_mermaid(drawing), re.M)
        self.assertEqual(len(set(shapes)), len(MARKS))


class Waiting(unittest.TestCase):
    def test_a_dashed_arrow_in_every_format(self):
        links = {"a > b": {"name": "event", "waits": False}, "b > a": "asks"}
        drawing = build({"parts": {"a": "A", "b": "B"}, "links": links})
        sheet, look = compose(drawing), full_look(LOOK)
        svg = paint(drawing, sheet, look)
        dashed = re.findall(r'class="line"[^>]*stroke-dasharray', svg)
        self.assertEqual(len(dashed), 1)
        self.assertEqual(to_drawio(drawing, sheet, look).count("dashed=1"), 1)
        self.assertEqual(to_mermaid(drawing).count("-.->"), 1)


class Answers(unittest.TestCase):
    def test_the_way_back_is_in_every_format(self):
        links = {"a > b": {"name": "asks", "answer": "yes"}, "b > a": "tells"}
        drawing = build({"parts": {"a": "A", "b": "B"}, "links": links})
        text = to_drawio(drawing, compose(drawing), full_look(LOOK))
        self.assertEqual((text.count("startArrow=block"), text.count("startArrow=none")), (1, 1))
        self.assertEqual(to_mermaid(drawing).count("<-->"), 1)


class Mermaid(unittest.TestCase):
    def test_every_part_and_arrow(self):
        drawing = shop()
        text = to_mermaid(drawing)
        self.assertEqual(text.count("-->") + text.count("-.->"), len(drawing.links))
        for part in drawing.parts.values():
            self.assertIn(part.name, text)

    def test_quotes_cannot_break_out(self):
        text = to_mermaid(build({"parts": {"a": 'Say "hi" #1 <b>'}}))
        self.assertIn("Say #quot;hi#quot; #35;1 #lt;b#gt;", text)

    def test_a_new_part_changes_no_other_line(self):
        data = example("shop")
        before = to_mermaid(build(data), full_look(LOOK)).splitlines()
        data["parts"] = {"early": "New", **data["parts"]}
        after = to_mermaid(build(data), full_look(LOOK)).splitlines()
        self.assertEqual([line for line in after if "early" not in line], before)

    def test_ids_that_mermaid_would_read_as_its_own_words(self):
        parts = dict.fromkeys(("end", "end-user", "style-guide", "the_end", "a--b", "ending", "x-"))
        parts = {id_: id_ for id_ in parts} | {"api": {"name": "API", "in": "api"}}
        text = to_mermaid(build({"parts": parts, "groups": {"api": "APIs"}}))
        found = re.findall(r"^\s*(?:subgraph )?([\w-]+)\[", text, re.M)
        self.assertEqual(
            found,
            ["the_end", "the_end-user", "the_style-guide", "the_end_", "a_-b", "ending", "x_"]
            + ["api_", "api"],
        )

    def test_the_numbers_and_the_signs_are_there(self):
        text = to_mermaid(build(FULL))
        for words in ("6,444", "5,000 Too far away", "one cause is enough", "or, 40 %", "Hà Nội"):
            self.assertIn(words, text)
        self.assertIn('|"1: a #quot;b#quot;'.replace("1:", "2a, 3:"), text)
        self.assertNotIn("Empty", text)  # a frame around nothing

    def test_a_name_is_never_a_command(self):
        text = to_mermaid(build({"parts": {"a": "%%{init: {}}%% &lt;b", "b": "R&D, 5 %"}}))
        self.assertNotIn("%%", text)
        self.assertIn("#amp;lt;b", text)
        self.assertIn("R&D, 5 %", text)


class NoDefaults(unittest.TestCase):
    """A file for another tool has only colours of its look, and says all of them itself."""

    def test_mermaid(self):
        for drawing, look, *_ in cases():
            text, own = to_mermaid(drawing, look), set(look["day"].values())
            self.assertLessEqual(set(re.findall(r"(?<!&)#[0-9A-Fa-f]{6}", text)), own)
            boxes = re.findall(r"^  style \S+ fill:(\S+?),color:(\S+?),stroke:", text, re.M)
            self.assertGreaterEqual(len(boxes), len(drawing.parts))
            self.assertIn("theme: base", text)
            self.assertIn("curve: linear", text)


if __name__ == "__main__":
    unittest.main()
