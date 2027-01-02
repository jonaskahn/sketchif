# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A drawing goes to another tool and comes back."""

import base64
import copy
import io
import json
import os
import random
import re
import tempfile
import unittest
import xml.etree.ElementTree as xml
import zlib
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from urllib.parse import quote

from engine.bring import YOU, bring
from engine.change import change, piece
from engine.compose import compose
from engine.look import full_look
from engine.model import DrawingError, build
from engine.nest import places, standing_alone
from formats.drawio import to_drawio
from formats.excalidraw import to_excalidraw
from formats.from_drawio import read_drawio
from formats.from_excalidraw import read_excalidraw
from sketchif import main

from .edits import Drawio, Excalidraw
from .exports import FULL, cases
from .support import LOOK, ROOT, example, random_nested, random_system

FIRST, LAST = (int(n) for n in os.environ.get("SYSTEMS", "0:9").split(":"))


def copied(data):
    return json.loads(json.dumps(data))


def as_entry(one):
    return {"name": one} if isinstance(one, str) else one


def plain(data):
    """The data without places, and with every short form as a full one."""

    def full(value, table=False):
        if isinstance(value, dict):
            value = {k: full(v, k in ("parts", "links", "groups")) for k, v in value.items()}
            return {k: {"name": v} if table and isinstance(v, str) else v for k, v in value.items()}
        return value

    return _bare(full(piece(data)))


def _bare(value):
    if not isinstance(value, dict):
        return value
    out = {key: _bare(one) for key, one in value.items()}
    return {key: one for key, one in out.items() if one not in ("", None) and (one != {} or key)}


def twice_nested(seed):
    """A system with two levels inside: a random one, and in one of its boxes another one."""
    data = random_nested(seed)
    small = random_nested(5000 + seed)["inner"]["small"]
    parts = data["inner"]["small"]["parts"]
    parts[list(parts)[seed % len(parts)]]["inside"] = "tiny"
    data["inner"]["tiny"] = small
    return data


def random_drawing(seed):
    """With none, one and two levels inside, one after the other."""
    data = (random_system, random_nested, twice_nested)[seed % 3](seed)
    return build({**data, "look": LOOK})


class ThereAndBack:
    """The same tests for each tool. `write` and `read` are its formats, `Hands` edits a file."""

    def out(self, drawing, look=None):
        look = look or full_look(drawing.look, drawing.groups)
        inside = {id_: (one, compose(one)) for id_, one in drawing.inner.items()}
        return self.write(drawing, compose(drawing), look, inside)

    def back(self, text, data):
        return bring(self.read(text), copied(data))

    def test_without_an_edit_nothing_changes(self):
        for drawing, look, sheet, inside in cases():
            brought = self.back(self.write(drawing, sheet, look, inside), drawing.source)
            self.assertIsNone(brought.data, drawing.title)
            self.assertEqual([brought.asks, brought.notes, dict(brought.left)], [[], [], {}])

    def test_random_systems_come_back_the_same(self):
        for seed in range(FIRST, LAST):
            with self.subTest(seed=seed):
                drawing = random_drawing(seed)
                brought = self.back(self.out(drawing), drawing.source)
                self.assertIsNone(brought.data, brought.said)
                self.assertEqual([brought.asks, dict(brought.left)], [[], {}])

    def test_random_edits_come_back_exactly(self):
        """What people did there is what changes, and nothing else."""
        for seed in range(FIRST, LAST):
            with self.subTest(seed=seed):
                drawing, pick = random_drawing(seed), random.Random(seed)
                hands = self.Hands(self.out(drawing))
                patch, spots = self.edit(hands, drawing, pick)
                brought = self.back(hands.text(), drawing.source)
                self.assertEqual(brought.asks, [])
                expected = change(copied(drawing.source), patch)[0]
                self.assertEqual(plain(brought.data), plain(expected))
                for (level, id_), at in spots.items():
                    one = brought.data["inner"][level] if level else brought.data
                    self.assertEqual(one["places"][id_], [*at, "you"], id_)
                build(brought.data)
                again = self.back(hands.text(), brought.data)
                self.assertEqual([again.data, again.asks, again.said], [None, [], []])

    def edit(self, hands, drawing, pick):
        """Some edits on every level, as (the patch that they mean, the new places)."""
        patch, spots = {}, {}
        for level, one in {None: drawing, **drawing.inner}.items():
            sheet, ids = compose(one), list(one.parts)
            pick.shuffle(ids)
            here = patch.setdefault("inner", {}).setdefault(level, {}) if level else patch
            parts, links = here.setdefault("parts", {}), here.setdefault("links", {})
            ends = {end for link in one.links.values() for end in (link.start, link.end)}
            old = [link for link in one.links.values() if link.name]
            # A door that goes takes its mark on the arrow along, and that is another test.
            every = [
                link for up in (drawing, *drawing.inner.values()) for link in up.links.values()
            ]
            held = {door for link in every for door in (link.leaves, link.enters)}
            gone = next((id_ for id_ in ids if id_ not in held and not one.parts[id_].inside), None)
            moved, named, *_ = [id_ for id_ in ids if id_ != gone] * 2
            right, down = 12 * pick.randint(-9, 9), 12 * pick.randint(1, 9)
            hands.move(level, moved, right, down)
            spots[level, moved] = [sheet.boxes[moved].x + right, sheet.boxes[moved].y + down]
            parts.update(self.lands(one, sheet, moved, right, down))
            hands.rename(level, named, f"Tên mới & <{pick.randint(1, 99)}>")
            parts.setdefault(named, {})["name"] = self.name_now(hands, level, named)
            free = [link for link in old if gone not in (link.start, link.end)]
            if free:
                hands.rename_arrow(level, free[0].key, "another name")
                links[free[0].key] = {"name": "another name"}
            if gone and len(ids) > 3 and gone in ends:
                hands.delete(level, gone)
                parts[gone] = None
            new = hands.add(level, f"Added {level or 'here'}", 24, -240)
            id_ = f"added-{level or 'here'}"
            parts[id_] = {"name": f"Added {level or 'here'}"}
            hands.join(level, new, f"part:{moved}", "calls")
            links[f"{id_} > {moved}"] = {"name": "calls"}
        return patch, spots

    def lands(self, drawing, sheet, id_, right, down):
        """The change of a group that such a move means in this tool: none in most of them."""
        return {}

    def name_now(self, hands, level, id_):
        return re.sub(r"\s+", " ", hands.name(level, id_))

    # ---------- one edit at a time ----------

    def edited(self, change_file, name="Kubernetes", change_data=lambda data: None):
        """What comes back after an edit, for a drawing that perhaps changed here too."""
        drawing, look, sheet, inside = next(case for case in cases() if case[0].title == name)
        hands = self.Hands(self.write(drawing, sheet, look, inside))
        change_file(hands)
        data = copied(drawing.source)
        # A page knows its places.
        data["places"] = {id_: [box.x, box.y] for id_, box in sheet.boxes.items()}
        for id_, (_, its) in inside.items():
            data["inner"][id_]["places"] = {k: [box.x, box.y] for k, box in its.boxes.items()}
        change_data(data)
        self.before, self.sheet = data, sheet
        return self.back(hands.text(), data)

    def test_a_box_that_goes_takes_its_steps_along_and_they_are_named(self):
        brought = self.edited(lambda file: file.delete(None, "etcd"))
        self.assertNotIn("etcd", brought.data["parts"])
        self.assertEqual(brought.said[0], "etcd is gone.")
        self.assertIn('run "deploy": steps removed with their part or link: 1', brought.said)
        facts = [
            set(one["parts"][k].get("facts", {}))
            for one in (self.before, brought.data)
            for k in brought.data["parts"]
        ]
        self.assertEqual(facts[: len(facts) // 2], facts[len(facts) // 2 :])
        doors = [link.get("enters") for link in brought.data["links"].values()]
        self.assertIn("queue", doors)

    def test_a_group_that_moves_takes_its_boxes_along(self):
        brought = self.edited(lambda file: file.move(None, "n2", 24, 48, "group"))
        box = self.sheet.boxes["k2"]
        self.assertEqual(brought.data["places"]["k2"], [box.x + 24, box.y + 48, "you"])
        self.assertEqual(brought.data["places"]["k1"], self.before["places"]["k1"])
        self.assertEqual(brought.said, ["Moved: Kubelet, Your app."])

    def test_a_box_in_another_group(self):
        def edit(file):
            file.into(None, "etcd", "n1")
            file.into(None, "ctrl", None)

        brought = self.edited(edit)
        self.assertEqual(brought.data["parts"]["etcd"]["in"], "n1")
        self.assertNotIn("in", brought.data["parts"]["ctrl"])
        self.assertIn('etcd is in the group "Node 1" now.', brought.said)

    def test_when_everything_moved_nothing_did(self):
        def edit(file):
            for id_ in ("you", "control", "n1", "n2"):
                file.move(None, id_, 120, -36, "part" if id_ == "you" else "group")

        self.assertIsNone(self.edited(edit).data)

    def test_one_drawing_in_two_boxes_stays_one(self):
        brought = self.edited(lambda file: file.rename("kubelet", "vol", "Disks"))
        self.assertEqual(brought.data["inner"]["kubelet"]["parts"]["vol"]["name"], "Disks")
        self.assertEqual(brought.said, ['Volumes (in "Inside a kubelet") is now called "Disks".'])
        self.assertEqual(
            [brought.data["parts"][id_]["inside"] for id_ in ("k1", "k2")], ["kubelet"] * 2
        )

    def test_an_empty_drawing_inside_goes_away(self):
        def edit(file):
            for id_ in list(self.before_inner("filter")):
                file.delete("filter", id_)

        brought = self.edited(edit)
        self.assertNotIn("filter", brought.data["inner"])
        self.assertNotIn("inside", brought.data["inner"]["scheduler"]["parts"]["filter"])
        build(copied(brought.data))

    def before_inner(self, id_):
        drawing = next(case[0] for case in cases() if case[0].title == "Kubernetes")
        return drawing.inner[id_].parts

    def test_what_changed_here_stays_too(self):
        def here(data):
            data["parts"]["etcd"]["kind"] = "changed here"
            data["parts"]["new"] = "Made here"

        brought = self.edited(lambda file: file.rename(None, "etcd", "Store"), change_data=here)
        self.assertEqual(brought.data["parts"]["etcd"]["name"], "Store")
        self.assertEqual(brought.data["parts"]["etcd"]["kind"], "changed here")
        self.assertEqual(brought.data["parts"]["new"], "Made here")
        self.assertEqual(brought.asks, [])

    def test_the_same_thing_changed_twice_is_one_question(self):
        def there(file):
            file.rename(None, "etcd", "There")
            file.rename(None, "api", "API")
            file.move(None, "you", 48, 0)

        def here(data):
            data["parts"]["etcd"]["name"] = "Here"
            data["places"]["you"] = [600, 600]

        brought = self.edited(there, change_data=here)
        self.assertEqual(brought.data["parts"]["etcd"]["name"], "Here")
        self.assertEqual(brought.data["parts"]["api"]["name"], "API")
        self.assertEqual(brought.data["places"]["you"], [600, 600])
        self.assertEqual(len(brought.asks), 2)
        self.assertIn('etcd is now called "There". But it was changed here too', brought.asks[0])

    def test_the_same_change_on_both_sides_is_no_change(self):
        brought = self.edited(
            lambda file: file.rename(None, "etcd", "Store"),
            change_data=lambda data: data["parts"]["etcd"].update(name="Store"),
        )
        self.assertIsNone(brought.data)
        self.assertEqual(brought.asks, [])

    def test_a_part_that_is_gone_here_is_a_question(self):
        def here(data):
            data.update(change(data, {"parts": {"etcd": None}})[0])

        def there(file):
            file.rename(None, "etcd", "Store")
            file.join(None, "part:etcd", "part:you", "tells")

        brought = self.edited(there, change_data=here)
        self.assertIsNone(brought.data)
        self.assertEqual(len(brought.asks), 2)

    def test_new_names_in_every_language_get_an_id(self):
        def edit(file):
            for n, name in enumerate(
                ("Hàng đợi thư", "قاعدة البيانات", "注文 データベース", "注文")
            ):
                file.add(None, name, 24 + 200 * n, -300)

        brought = self.edited(edit)
        new = {k: v for k, v in brought.data["parts"].items() if k not in self.before["parts"]}
        self.assertEqual(
            new,
            {
                "hang-doi-thu": "Hàng đợi thư",
                **{"part-1": "قاعدة البيانات", "part-2": "注文 データベース", "part-3": "注文"},
            }
            | {k: v for k, v in new.items() if isinstance(v, dict)},
        )

    def test_a_smaller_drawing_that_went_out_alone_goes_back_to_its_place(self):
        for seed in range(FIRST, LAST):
            drawing = random_drawing(seed)
            for path in filter(None, places(drawing)):
                one = standing_alone(drawing, path)
                hands = self.Hands(self.out(one, full_look(one.look, one.groups)))
                self.assertIsNone(self.back(hands.text(), drawing.source).data)
                part = next(iter(one.parts))
                hands.rename(None, part, "Another")
                hands.move(None, part, 48, 24)
                there = places(drawing)[path].drawing
                (id_,) = [key for key, inner in drawing.inner.items() if inner is there]
                brought = self.back(hands.text(), drawing.source)
                self.assertEqual(brought.patch["inner"][id_]["parts"], {part: {"name": "Another"}})
                self.assertEqual(set(brought.patch), {"inner"})
                self.assertIn(one.title, brought.said[0])

    def test_a_file_never_goes_onto_another_drawing(self):
        drawing = random_drawing(1)
        other = {"title": "Other", "parts": {"moon": "Moon", "sun": "Sun"}, "links": {}}
        with self.assertRaisesRegex(DrawingError, "comes from another drawing"):
            self.back(self.out(drawing), other)

    def test_a_new_file_from_one_of_ours_has_everything_but_the_look(self):
        drawing, look, sheet, inside = next(c for c in cases() if c[0].title == "Kubernetes")
        brought = bring(self.read(self.write(drawing, sheet, look, inside)))
        self.assertEqual(piece(brought.data), piece(drawing.source))
        self.assertNotIn("look", brought.data)
        self.assertEqual(
            brought.data["places"]["api"], [sheet.boxes["api"].x, sheet.boxes["api"].y]
        )
        self.assertIn("places", brought.data["inner"]["filter"])
        build(brought.data)

    def test_plans_processes_counts_and_trees_travel_along(self):
        """They aren't shapes there. So they come back as they were, in a new file too."""
        library = json.loads(
            (ROOT / "workshop/tests/drawings/library.json").read_text(encoding="utf-8")
        )
        shop = {**example("shop"), "look": LOOK}
        shop["processes"] = {"all": {"name": "All of it", "runs": list(shop["runs"])}}
        for data in (library, shop, {**FULL, "look": LOOK, "shape": "tree"}):
            drawing = build(copied(data))
            hands, part = self.Hands(self.out(drawing)), next(iter(data["parts"]))
            hands.rename(None, part, "Another")
            brought = self.back(hands.text(), data)
            self.assertEqual(brought.patch, {"parts": {part: {"name": "Another"}}})
            alone = bring(self.read(hands.text())).data
            for name in ("plans", "processes", "shape", "runs"):
                self.assertEqual(alone.get(name), data.get(name))
            for id_, one in data["parts"].items():
                counts = [each.get("count") for each in map(as_entry, (alone["parts"][id_], one))]
                self.assertEqual(*counts)

    def test_a_second_arrow_with_a_slash_in_its_number(self):
        links = {"a > b": "reads", "a > b #r/w": "writes", "a > b #x/name": "asks"}
        drawing = build({"parts": {"a": "A", "b": "B"}, "links": links, "look": LOOK})
        brought = self.back(self.out(drawing), drawing.source)
        self.assertEqual([brought.data, brought.asks], [None, []])

    def test_no_language_changes_anything_on_the_way(self):
        data = copied(next(case for case in cases() if case[0].title == "Kubernetes")[0].source)
        one = next(iter(data["links"]))
        link = data["links"][one]
        data["links"][one] = {
            **(link if isinstance(link, dict) else {}),
            "name": "go2",
            "share": "33.3 %",
        }
        for language in ("vi", "de", "ja", "ar"):
            drawing = build({**data, "look": LOOK, "language": language})
            brought = self.back(self.out(drawing), drawing.source)
            self.assertEqual(
                [brought.data, brought.asks, dict(brought.left)], [None, [], {}], language
            )

    def test_a_script_in_a_name_is_only_a_name(self):
        def edit(file):
            file.rename(None, "etcd", "<script>alert(1)</script>")
            file.add(None, "https://evil.test/?q=1", 24, -300)

        parts = self.edited(edit).data["parts"]
        self.assertEqual(parts["etcd"]["name"], "<script>alert(1)</script>")
        self.assertEqual(
            [one.get("inside") for one in map(as_entry, parts.values())].count(None), 7
        )

    def test_a_copy_that_somebody_broke_is_refused(self):
        drawing, look, sheet, inside = cases()[0]
        text = self.write(drawing, sheet, look, inside)
        for old, new in (("levels", "lost"), ("places", "gone"), ("parts", "party")):
            broken = re.sub(rf"((?:&quot;|\\?\"){old})((?:&quot;|\\?\"):)", rf"\1{new}\2", text)
            self.assertNotEqual(broken, text)
            with self.assertRaises(DrawingError) as error:
                self.back(broken, drawing.source)
            self.assertIn("broken", str(error.exception))


class InDrawio(ThereAndBack, unittest.TestCase):
    write, read, Hands = staticmethod(to_drawio), staticmethod(read_drawio), Drawio

    def test_a_changed_fact_has_a_new_source(self):
        def edit(file):
            fields = file.item(None, "part:etcd").attrib
            first = next(k for k, v in fields.items() if "(from: " in v)
            self.old = first
            file.fact(None, "etcd", first, "something else")
            file.fact(None, "etcd", "Chủ_sở_hữu", "Lan (from: wiki)")
            file.fact(None, "k1", "Runs_on", None)
            file.fact(None, "k1", "If_it_crashes", "not known")

        brought = self.edited(edit)
        parts, name = brought.data["parts"], self.old.replace("_", " ")
        self.assertEqual(parts["etcd"]["facts"][name], ["something else", YOU])
        self.assertEqual(parts["etcd"]["facts"]["Chủ sở hữu"], ["Lan", "wiki"])
        self.assertEqual(parts["k1"]["facts"], {"If it crashes": []})
        self.assertEqual(len(brought.said), 4)

    def test_an_old_source_never_proves_a_new_value(self):
        def edit(file):
            text = file.item(None, "part:k1").get("Runs_on")
            file.fact(None, "k1", "Runs_on", text.replace("Every node", "One node"))

        facts = self.edited(edit).data["parts"]["k1"]["facts"]
        self.assertEqual(facts["Runs on"], ["One node", YOU])

    def test_every_line_of_a_label_can_change(self):
        def edit(file):
            item = file.item(None, "part:guard")
            # What the editor makes of it, when somebody types in the box.
            item.set(
                "label",
                'Entry&nbsp;guard<div><font color="#000">the <b>first</b> hop</font></div>'
                '<div><span style="font-size: 12px">Your address</span><br></div>',
            )

        brought = self.edited(edit, "Tor Browser: one click, three relays")
        part, show = brought.data["parts"]["guard"], self.before["show"]
        self.assertEqual((part["name"], part["kind"]), ("Entry guard", "the first hop"))
        self.assertEqual(part["facts"][show], ["Your address", YOU])

    def test_the_title_the_question_and_the_run(self):
        def edit(file):
            title = file.item(None, "title")
            title.set("value", title.get("value").replace("Kubernetes", "K8s", 1))
            file.item(None, "run").set("value", "Two copies")
            file.page("filter").set("name", "Which nodes?")

        brought = self.edited(edit)
        self.assertEqual(brought.data["title"], "K8s")
        self.assertEqual(brought.data["runs"]["deploy"]["name"], "Two copies")
        self.assertEqual(brought.data["inner"]["filter"]["title"], "Which nodes?")
        self.assertNotIn("question", str(brought.said))

    def test_an_arrow_that_goes_to_another_box_keeps_what_it_says(self):
        def edit(file):
            file.cell(None, "link:api > etcd").set("target", "part:you")

        brought = self.edited(edit)
        self.assertNotIn("api > etcd", brought.data["links"])
        old = self.before["links"]["api > etcd"]
        old = {"name": old} if isinstance(old, str) else old
        new = brought.data["links"]["api > you"]
        self.assertEqual({"name": new} if isinstance(new, str) else new, old)

    def test_an_arrow_with_a_loose_end_stays(self):
        def edit(file):
            del file.cell(None, "link:api > etcd").attrib["target"]

        brought = self.edited(edit)
        self.assertIsNone(brought.data)
        self.assertIn("The arrow from API server to etcd (save) hangs loose", brought.notes[0])

    def test_what_cannot_come_back_is_said(self):
        def edit(file):
            file.add(None, "Remember this", 0, -200, style="text;html=1;")
            file.add(None, "", 0, -400, style="shape=image;image=data:image/png,AAAA;")
            style = file.cell(None, "part:etcd").get("style")
            file.cell(None, "part:etcd").set(
                "style", re.sub("fillColor=[^;]*", "fillColor=#FF0000", style)
            )

        brought = self.edited(edit)
        self.assertIsNone(brought.data)
        self.assertEqual(dict(brought.left), {"note": 1, "picture": 1, "new colour": 1})

    def test_numbers_do_not_change_in_the_file(self):
        def edit(file):
            file.item(None, "count:a").set("value", "7,000")
            arrow = file.item(None, "link:fuse > top")
            arrow.set("label", "either, 41 %")

        brought = self.edited_full(edit)
        self.assertEqual(brought.left["changed number on a box"], 1)
        self.assertEqual(brought.left["changed number on an arrow"], 1)

    def edited_full(self, edit):
        drawing, look, sheet, inside = cases()[0]
        hands = Drawio(to_drawio(drawing, sheet, look, inside))
        edit(hands)
        return self.back(hands.text(), drawing.source)

    def test_a_new_page_goes_inside_the_box_that_links_to_it(self):
        def edit(file):
            page = copy.deepcopy(file.page("filter"))
            root = page.find(".//root")
            page.set("id", "xYz_12")
            page.set("name", "How it saves")
            for item in list(root):
                root.remove(item)
            xml.SubElement(root, "mxCell", id="0")
            xml.SubElement(root, "mxCell", id="1", parent="0")
            file.root.append(page)
            for n, name in enumerate(("Log", "Disk")):
                about = {"id": f"q{n}", "value": name, "vertex": "1", "parent": "1"}
                cell = xml.SubElement(root, "mxCell", about)
                xml.SubElement(cell, "mxGeometry", x=str(n * 200), y="0", width="99", height="50")
            xml.SubElement(root, "mxCell", id="q2", edge="1", parent="1", source="q0", target="q1")
            file.item(None, "part:etcd").set("link", "data:page/id,xYz_12")

        brought = self.edited(edit)
        self.assertEqual(brought.data["parts"]["etcd"]["inside"], "how-it-saves")
        inner = brought.data["inner"]["how-it-saves"]
        self.assertEqual(
            (list(inner["parts"]), list(inner["links"])), (["log", "disk"], ["log > disk"])
        )

    def test_a_page_that_is_gone_takes_its_drawing_along(self):
        brought = self.edited(lambda file: file.root.remove(file.page("scheduler")))
        self.assertEqual(sorted(brought.data["inner"]), ["kubelet"])
        self.assertNotIn("enters", brought.data["links"]["api > sched"])

    def test_a_packed_file_is_the_same(self):
        drawing, look, sheet, inside = next(c for c in cases() if c[0].title == "Kubernetes")
        root = Drawio(to_drawio(drawing, sheet, look, inside)).root
        for page in root:
            page.text = packed(xml.tostring(page[0], encoding="unicode"))
            page.remove(page[0])
        brought = self.back(xml.tostring(root, encoding="unicode"), drawing.source)
        self.assertIsNone(brought.data)

    def test_hostile_and_broken_files_get_one_clear_line(self):
        page = '<mxfile><diagram id="a">{}</diagram></mxfile>'
        cells = '<mxGraphModel><root><mxCell id="0"/>{}</root></mxGraphModel>'
        for text, words in (
            ("", "broken"),
            ("<mxfile><diagram>", "broken"),
            ("<svg/>", "no draw.io file"),
            ("<mxfile/>", "no draw.io file"),
            ('<!DOCTYPE a [<!ENTITY b "c">]><mxfile/>', "DOCTYPE"),
            (page.format(packed('<!DOCTYPE a [<!ENTITY b "c">]><mxGraphModel/>')), "DOCTYPE"),
            (page.format("%%%"), "unpacked"),
            (page.format(packed("x")), "broken"),
            (page.format(packed("<a>" + " " * 6_000_000)), "too big"),
            ("<mxfile>" + " " * 6_000_000, "too big"),
            (page.format(""), "no boxes"),
            (page.format(cells.format('<mxCell id="1" parent="1" vertex="1"/>')), "no boxes"),
        ):
            with (
                self.subTest(words=words, text=text[:60]),
                self.assertRaises(DrawingError) as error,
            ):
                bring(read_drawio(text))
            self.assertEqual(len(error.exception.problems), 1)
            self.assertIn(words, str(error.exception))

    def test_a_circle_of_parents_ends(self):
        cell = '<mxCell id="{}" value="{}" style="container=1" parent="{}" vertex="1"/>'
        cells = "".join(cell.format(*one) for one in (("a", "A", "b"), ("b", "B", "a")))
        text = f"<mxGraphModel><root>{cells}</root></mxGraphModel>"
        with self.assertRaises(DrawingError):
            bring(read_drawio(text))


class InExcalidraw(ThereAndBack, unittest.TestCase):
    write, read = staticmethod(to_excalidraw), staticmethod(read_excalidraw)
    Hands = Excalidraw

    def lands(self, drawing, sheet, id_, right, down):
        """A group there doesn't hold its boxes, so a box belongs to the one that it lies on."""
        (x, y), up = sheet.boxes[id_].middle, drawing.parts[id_].group
        on = [
            (box.w * box.h, group)
            for group, box in sheet.borders.items()
            if box.x < x + right < box.right and box.y < y + down < box.bottom
        ]
        now = min(on)[1] if on else None
        return {id_: {"in": now}} if now != up else {}

    def test_a_copy_of_a_box_is_a_new_one(self):
        def edit(file):
            new = file.copy(None, "etcd", 0, 480)
            file.join(None, "part:api", new, "9: writes")

        brought = self.edited(edit)
        self.assertEqual(brought.data["parts"]["etcd"], self.before["parts"]["etcd"])
        self.assertEqual(brought.data["parts"]["etcd-2"]["name"], "etcd")
        self.assertEqual(brought.data["links"]["api > etcd-2"], {"name": "writes"})
        self.assertEqual(brought.said, ["New: etcd.", "New arrow: API server to etcd (writes)."])

    def test_a_drawing_that_was_pasted_somewhere_else_is_the_same(self):
        """Then every id is new, and only our own names say what is what."""

        def edit(file):
            text = file.text()
            for n, one in enumerate(file.elements):
                text = text.replace(
                    f'"id": {json.dumps(one["id"], ensure_ascii=False)}', f'"id": "n{n}"'
                )
                for field in ("elementId", "containerId", "frameId"):
                    old = f'"{field}": {json.dumps(one["id"], ensure_ascii=False)}'
                    text = text.replace(old, f'"{field}": "n{n}"')
            file.file = json.loads(text)
            for one in file.elements:
                one["x"], one["y"] = one["x"] + 5000, one["y"] - 300

        self.assertIsNone(self.edited(edit).data)

    def test_a_frame_that_moves_or_grows_moves_no_box(self):
        def move(file):
            for one in file.elements:
                if one["frameId"] == "drawing" or one["id"] == "drawing":
                    one["x"], one["y"] = one["x"] - 77, one["y"] + 400

        def grow(file):
            frame = file.item(None, "")
            frame["x"], frame["width"] = frame["x"] - 90, frame["width"] + 90
            frame["height"] += 200
            file.move(None, "etcd", 0, 48)

        self.assertIsNone(self.edited(move).data)
        self.assertEqual(self.edited(grow).said, ["Moved: etcd."])

    def test_a_box_that_goes_to_another_drawing_keeps_its_facts(self):
        def edit(file):
            there = file.item("kubelet", "")
            box = file.item(None, "part:etcd")
            file.move(None, "etcd", there["x"] + 40 - box["x"], there["height"] - 130 - box["y"])
            for one in file.group(None, "etcd"):
                one["frameId"] = there["id"]

        brought = self.edited(edit)
        self.assertNotIn("etcd", brought.data["parts"])
        now, was = brought.data["inner"]["kubelet"]["parts"]["etcd"], self.before["parts"]["etcd"]
        self.assertEqual((now["name"], now["facts"]), (was["name"], was["facts"]))
        build(copied(brought.data))

    def test_a_box_beside_its_frame_is_still_in_its_drawing(self):
        def edit(file):
            file.move("scheduler", "bind", 0, 1200)
            for one in file.group("scheduler", "bind"):
                one["frameId"] = None

        brought = self.edited(edit)
        self.assertIn("bind", brought.data["inner"]["scheduler"]["parts"])
        self.assertEqual(len(brought.asks), 0)

    def test_what_a_drawing_cannot_hold_is_named(self):
        def edit(file):
            frame = "drawing"
            words = {"text": "Ask Lan", "originalText": "Ask Lan"}
            file._new("text", 10, 10, 90, 20, frame, **words)
            file._new("freedraw", 10, 10, 90, 20, frame, points=[[0, 0], [5, 5]])
            file._new("line", 10, 10, 90, 20, frame, points=[[0, 0], [5, 5]])
            file._new("image", 10, 40, 90, 20, frame, fileId="x")
            file._new("arrow", -900, -900, 9, 9, frame, points=[[0, 0], [5, 5]])
            box = file.item(None, "part:etcd")
            file._new("ellipse", box["x"] + 60, box["y"] + 20, 9, 9, frame)
            box["backgroundColor"] = "#ffc9c9"

        brought = self.edited(edit)
        self.assertEqual(brought.said, [])
        left = {"note": 1, "free line": 2, "picture": 1, "loose line": 1, "shape on a box": 1}
        self.assertEqual(dict(brought.left), {**left, "new colour": 1})

    def test_a_name_that_somebody_typed_into_the_box_itself(self):
        def edit(file):
            words = {"text": "Store", "originalText": "Store", "containerId": "drawing/part:etcd"}
            file._new("text", 0, 0, 50, 20, "drawing", **words)
            file.item(None, "part:etcd/name")["isDeleted"] = True

        self.assertEqual(self.edited(edit).said, ['etcd is now called "Store".'])

    def test_a_new_frame(self):
        """A box opens it: a drawing inside. It lies around some boxes: a group. Or else it's left
        out."""

        def edit(file):
            low = 3000
            for n, name in enumerate(("How it saves", "Alone")):
                frame = file._new("frame", n * 900, low, 500, 300, None, name=name)
                box = file._new("rectangle", n * 900 + 20, low + 20, 120, 60, frame["id"])
                words = {"text": "Log", "originalText": "Log", "containerId": box["id"]}
                file._new("text", 0, low, 50, 20, frame["id"], **words)
                if not n:
                    link = f"https://excalidraw.com/?element={frame['id']}"
                    file.item(None, "part:etcd")["link"] = link
            box = file.item(None, "part:you")
            x, y, w, h = (box[key] for key in ("x", "y", "width", "height"))
            frame = file._new("frame", x - 9, y - 9, w + 18, h + 18, None, name="People")
            for one in file.group(None, "you"):
                one["frameId"] = frame["id"]

        brought = self.edited(edit)
        self.assertEqual(brought.data["parts"]["etcd"]["inside"], "how-it-saves")
        self.assertEqual(brought.data["inner"]["how-it-saves"]["parts"], {"log": "Log"})
        self.assertEqual(brought.data["groups"]["people"], {"name": "People"})
        self.assertEqual(brought.data["parts"]["you"]["in"], "people")
        self.assertEqual(dict(brought.left), {"drawing that no box opens": 1})
        self.assertNotIn(
            "you", [one for one in brought.data["parts"] if one not in self.before["parts"]]
        )

    def test_a_new_frame_inside_a_new_frame(self):
        def edit(file):
            opens = None
            for n, name in enumerate(("Pages", "How it saves")):
                frame = file._new("frame", n * 900, 3000, 500, 300, None, name=name)
                box = file._new("rectangle", n * 900 + 20, 3020, 120, 60, frame["id"])
                words = {"text": "Log", "originalText": "Log", "containerId": box["id"]}
                file._new("text", 0, 3000, 50, 20, frame["id"], **words)
                if opens:
                    box["link"] = opens
                opens = f"https://excalidraw.com/?element={frame['id']}"
            file.item(None, "part:etcd")["link"] = opens

        brought = self.edited(edit)
        self.assertEqual(brought.data["parts"]["etcd"]["inside"], "how-it-saves")
        log = brought.data["inner"]["how-it-saves"]["parts"]["log"]
        self.assertEqual(log, {"name": "Log", "inside": "pages"})
        self.assertEqual(brought.data["inner"]["pages"]["parts"], {"log": "Log"})
        self.assertEqual(dict(brought.left), {})

    def test_hostile_and_broken_files_get_one_clear_line(self):
        whole = '{"type": "excalidraw", "elements": %s}'
        for text, words in (
            ("{", "broken"),
            ("[" * 100_000, "broken"),
            ('{"a":' * 100_000, "broken"),
            ('{"type": "excalidraw"}', "no Excalidraw file"),
            ('{"type": "tldraw", "elements": []}', "no Excalidraw file"),
            (whole % '{"id": "a"}', "no Excalidraw file"),
            (whole % ("[" + " " * 6_000_000 + "]"), "too big"),
            (whole % json.dumps([{"type": "rectangle"}] * 1600), "more than 1500 shapes"),
            (whole % "[]", "no boxes"),
            (whole % '[1, null, "a", [], {}, {"type": "rectangle", "x": 1e999}]', "no boxes"),
        ):
            with (
                self.subTest(words=words, text=text[:60]),
                self.assertRaises(DrawingError) as error,
            ):
                bring(read_excalidraw(text))
            self.assertEqual(len(error.exception.problems), 1)
            self.assertIn(words, str(error.exception))

    def test_values_of_a_wrong_kind_stop_nothing(self):
        """Every value of every element becomes something else, one after the other."""
        drawing, look, sheet, inside = next(c for c in cases() if c[0].title == "Kubernetes")
        file = json.loads(self.write(drawing, sheet, look, inside))
        pick = random.Random(7)
        wrong = (None, True, -1, 1e300, "", "x" * 50, [], [[]], {}, {"a": 1}, [None, 2], 10**400)
        for _ in range(60):
            broken = copied(file)
            for _ in range(8):
                one = pick.choice(broken["elements"])
                one[pick.choice(list(one))] = pick.choice(wrong)
            try:
                brought = self.back(json.dumps(broken), drawing.source)
            except DrawingError as error:
                self.assertEqual(len(error.problems), 1, error.problems)
            else:
                build(copied(brought.data or drawing.source))


def packed(text):
    """How draw.io packs a page: escaped, deflated and then base64."""
    press = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = press.compress(quote(text, safe="~()*!.'").encode()) + press.flush()
    return base64.b64encode(raw).decode()


def shape(id_, label, x=0, y=0, style="html=1;", parent="1", link=None, **more):
    """A box as draw.io writes it: with a link, it has a holder around it."""
    fields = more.pop("fields", {}) | ({"link": f"data:page/id,{link}"} if link else {})
    place = xml.Element("mxGeometry", x=str(x), y=str(y), width="100", height="60")
    about = {"style": style, "vertex": "1", "parent": parent, **more}
    if not fields:
        cell = xml.Element("mxCell", id=id_, value=label, **about)
        cell.append(place)
        return cell
    holder = xml.Element("object", id=id_, label=label, **fields)
    xml.SubElement(holder, "mxCell", about).append(place)
    return holder


def arrow(id_, start, end, label="", style="html=1;"):
    ends = {"source": start} | ({"target": end} if end else {})
    return xml.Element("mxCell", id=id_, value=label, style=style, edge="1", parent="1", **ends)


def file_of(*pages):
    """A draw.io file: (id, name, cells) for each page."""
    file = xml.Element("mxfile", host="app.diagrams.net")
    for id_, name, cells in pages:
        page = xml.SubElement(file, "diagram", id=id_, name=name)
        root = xml.SubElement(xml.SubElement(page, "mxGraphModel"), "root")
        root.extend([xml.Element("mxCell", id="0"), xml.Element("mxCell", id="1", parent="0")])
        root.extend(cells)
    return xml.tostring(file, encoding="unicode")


SHOP = [
    shape("z", "Cloud", 200, 40, "swimlane;html=1;"),
    shape("a", "<b>Web shop</b><br>Next.js &amp; Node", 10, 80),
    shape("b", "Orders", 40, 60, "shape=cylinder3;", "z", "two", fields={"Owner": "Shop team"}),
    shape("f", "Billing", 220, 60, "container=1;collapsible=1;", "z", collapsed="1"),
    shape("f1", "Invoices", 10, 30, parent="f"),
    shape("f2", "Mail", 10, 130, parent="f"),
    arrow("f3", "f1", "f2"),
    arrow("e1", "a", "b"),
    shape("e1-label", "SQL", style="edgeLabel;html=1;", parent="e1"),
    arrow("e2", "f1", "a", "new order", "startArrow=classic;endArrow=none;"),
    arrow("e3", "a", None),
    shape("n", "Ask Lan", 10, 400, "shape=note;"),
]
FOREIGN = file_of(
    ("one", "Our shop", SHOP),
    ("two", "Page-2", [shape("t1", "Table", link="three"), shape("t2", "Back", 0, 90, link="one")]),
    ("three", "Rows", [shape("r1", "Row", link="four")]),
    ("four", "Deep", [shape("d1", "Bit", link="six")]),
    ("six", "Deeper", [shape("e1", "Spin", link="two")]),
    ("five", "Ideas", [shape("i1", "Idea")]),
)


class FromElsewhere(unittest.TestCase):
    """A draw.io file that Sketchif never saw becomes a new drawing."""

    def setUp(self):
        self.brought = bring(read_drawio(FOREIGN), name="shop", source="shop.drawio")
        self.data = self.brought.data
        build(copied(self.data))

    def test_boxes_arrows_and_groups(self):
        data = self.data
        self.assertEqual((data["title"], data["groups"]), ("Our shop", {"cloud": "Cloud"}))
        self.assertEqual(data["parts"]["web-shop"], {"name": "Web shop", "kind": "Next.js & Node"})
        orders = data["parts"]["orders"]
        self.assertEqual((orders["is"], orders["in"]), ("store", "cloud"))
        self.assertEqual(orders["facts"], {"Owner": ["Shop team", "shop.drawio"]})
        self.assertEqual(data["links"]["web-shop > orders"], "SQL")

    def test_a_page_and_a_folded_box_go_inside(self):
        data = self.data
        self.assertEqual(data["parts"]["orders"]["inside"], "page-2")
        self.assertEqual(data["parts"]["billing"]["inside"], "billing")
        self.assertEqual(list(data["inner"]["billing"]["links"]), ["invoices > mail"])
        # The arrow had its head at the start, and it began at a box inside the folded one.
        self.assertEqual(
            data["links"]["web-shop > billing"], {"name": "new order", "enters": "invoices"}
        )
        self.assertEqual(data["inner"]["page-2"]["parts"]["table"]["inside"], "rows")
        self.assertEqual(data["inner"]["page-2"]["parts"]["back"], "Back")

    def test_every_level_comes_in_and_a_way_back_opens_nothing(self):
        inner = self.data["inner"]
        self.assertEqual(inner["rows"]["parts"]["row"]["inside"], "deep")
        self.assertEqual(inner["deep"]["parts"]["bit"]["inside"], "deeper")
        self.assertEqual(inner["deeper"]["parts"], {"spin": "Spin"})

    def test_what_nothing_opens_is_a_drawing_of_its_own(self):
        self.assertEqual(sorted(self.brought.others), ["ideas"])
        self.assertIn('"Ideas" is a drawing of its own.', self.brought.said)
        for data in self.brought.others.values():
            build(copied(data))

    def test_what_is_left_out(self):
        self.assertEqual(dict(self.brought.left), {"note": 1, "loose line": 1})

    def test_a_bare_file_of_ours_keeps_its_ids(self):
        for drawing, look, sheet, inside in cases()[8:12]:
            text = to_drawio(drawing, sheet, look, inside, bare=True)
            self.assertNotIn("sketchif", text.replace('host="sketchif"', ""))
            found = read_drawio(text)
            with self.assertRaises(DrawingError) as error:
                bring(found, drawing.source)
            self.assertIn("-o NEW.json", str(error.exception))
            again = build(copied(bring(found).data))
            self.assertEqual(set(again.parts), set(drawing.parts))
            self.assertEqual(set(again.links), set(drawing.links))
            self.assertEqual(
                {id_: part.group for id_, part in again.parts.items()},
                {id_: part.group for id_, part in drawing.parts.items()},
            )


class FromExcalidraw(unittest.TestCase):
    """An Excalidraw file that Sketchif never saw becomes a new drawing."""

    def drawn(self):
        file = Excalidraw('{"type": "excalidraw", "version": 2, "elements": []}')
        box = lambda kind, x, y, w=160, h=80, frame=None, **more: file._new(  # noqa: E731
            kind, x, y, w, h, frame, **more
        )["id"]

        def words(text, x, y, **more):
            return file._new("text", x, y, 60, 20, None, text=text, **more)["id"]

        box("rectangle", 0, 0, 700, 400)  # a plain box around others is a group
        words("Our cloud", 10, 5)
        words("Ask Lan about this", 10, 360)
        shop = box("rectangle", 40, 100)
        words("Web shop\nNext.js", 60, 120, containerId=shop)
        ask = box("diamond", 400, 100)
        words("Paid?", 440, 130)  # it only lies on the box
        sign = box("image", 900, 100, 48, 48, fileId="f", groupIds=["g"])
        words("Billing", 895, 160, groupIds=["g"])
        ends = {"startBinding": {"elementId": shop}, "endBinding": {"elementId": ask}}
        call = box("arrow", 200, 140, 200, 0, points=[[0, 0], [200, 0]], **ends)
        words("order", 280, 130, containerId=call)
        # Nobody bound this one, but it touches both boxes.
        box("arrow", 565, 140, 330, 0, points=[[0, 0], [330, -10]])
        inside = file._new("frame", 0, 900, 500, 300, None, name="How it bills")["id"]
        for n, text in enumerate(("Meter", "Invoice")):
            one = box("ellipse", 40 + 220 * n, 1000, 120, 60, inside)
            words(text, 60 + 220 * n, 1020, containerId=one)
        file.elements[[one["id"] for one in file.elements].index(sign)]["link"] = (
            f"https://excalidraw.com/?element={inside}"
        )
        other = file._new("frame", 1200, 0, 300, 300, None, name="Partners")["id"]
        bank = box("rectangle", 1240, 100, 120, 60, other)
        words("Bank", 1250, 110, containerId=bank)
        return file.text()

    def test_everything_that_people_see(self):
        brought = bring(read_excalidraw(self.drawn()), name="shop", source="shop.excalidraw")
        data = brought.data
        build(copied(data))
        self.assertEqual(data["groups"], {"our-cloud": "Our cloud", "partners": "Partners"})
        shop = {"name": "Web shop", "kind": "Next.js", "in": "our-cloud"}
        self.assertEqual(data["parts"]["web-shop"], shop)
        self.assertEqual(data["parts"]["paid"]["is"], "question")
        self.assertEqual(data["parts"]["bank"]["in"], "partners")
        self.assertEqual(data["parts"]["billing"], {"name": "Billing", "inside": "how-it-bills"})
        self.assertEqual(data["links"], {"web-shop > paid": "order", "paid > billing": ""})
        self.assertEqual(list(data["inner"]["how-it-bills"]["parts"]), ["meter", "invoice"])
        self.assertEqual(dict(brought.left), {"note": 1})

    def test_a_bare_file_of_ours_keeps_its_ids(self):
        drawing, look, sheet, inside = next(c for c in cases() if c[0].title == "Kubernetes")
        found = read_excalidraw(to_excalidraw(drawing, sheet, look, inside, bare=True))
        with self.assertRaisesRegex(DrawingError, "-o NEW.json"):
            bring(found, drawing.source)
        brought = bring(found)
        again = build(copied(brought.data))
        self.assertEqual(set(again.parts), set(drawing.parts))
        self.assertEqual(len(again.links), len(drawing.links))
        self.assertEqual(
            {id_: part.group for id_, part in again.parts.items()},
            {id_: part.group for id_, part in drawing.parts.items()},
        )
        self.assertEqual(len(again.inner), 3)
        self.assertEqual(dict(brought.left), {})


class Command(unittest.TestCase):
    """`import` as people use it: with a page, the data beside it, and a file from elsewhere."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.data = self.folder / "shop.json"
        self.data.write_text(json.dumps({**example("shop"), "look": LOOK}), encoding="utf-8")
        self.page, self.file = self.data.with_suffix(".html"), self.data.with_suffix(".drawio")
        self.run_(0, "make", self.data)
        self.run_(0, "export", self.page, "drawio")

    def run_(self, answer, *words):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            self.assertEqual(main([str(word) for word in words]), answer, out.getvalue())
        return out.getvalue()

    def edit(self, *names):
        hands = Drawio(self.file.read_text(encoding="utf-8"))
        hands.rename(None, "api", names[0])
        hands.delete(None, "mail")
        self.file.write_text(hands.text(), encoding="utf-8")

    def test_the_page_and_its_data_change_together(self):
        before = self.page.read_text(encoding="utf-8")
        said = self.run_(0, "import", self.file)
        self.assertEqual(said, "Nothing changed.\n")
        self.edit("Store API")
        said = self.run_(0, "import", self.file, self.page, "--dry")
        self.assertIn('Shop API is now called "Store API".', said)
        self.assertIn("steps removed with their part or link", said)
        self.assertEqual(self.page.read_text(encoding="utf-8"), before)
        self.assertEqual(
            self.run_(0, "import", self.file, self.page).splitlines()[:3], said.splitlines()[:3]
        )
        for path in (self.page, self.data):
            shown = json.loads(self.run_(0, "show", path))
            self.assertEqual(shown["parts"]["api"]["name"], "Store API")
            self.assertNotIn("mail", shown["parts"])

    def test_an_excalidraw_file_comes_back_too(self):
        path = self.folder / "shop.excalidraw"
        self.run_(0, "export", self.page, "excalidraw")
        self.assertEqual(self.run_(0, "import", path), "Nothing changed.\n")
        hands = Excalidraw(path.read_text(encoding="utf-8"))
        hands.rename(None, "api", "Store API")
        hands.delete(None, "mail")
        path.write_text(hands.text(), encoding="utf-8")
        said = self.run_(0, "import", path)
        self.assertIn('Shop API is now called "Store API".', said)
        self.assertNotIn("hangs loose", said)  # its arrow went with it
        self.assertNotIn("mail", json.loads(self.run_(0, "show", self.data))["parts"])
        self.run_(0, "export", self.page, "excalidraw")
        before = self.page.read_text(encoding="utf-8")
        hands = Excalidraw(path.read_text(encoding="utf-8"))
        hands.rename(None, "api", "postgres://app:hunter2@db")
        path.write_text(hands.text(), encoding="utf-8")
        self.assertIn("looks like a password", self.run_(1, "import", path))
        self.assertEqual(self.page.read_text(encoding="utf-8"), before)

    def test_it_asks_which_drawing(self):
        lost = self.folder / "lost.drawio"
        lost.write_text(self.file.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertIn("Which drawing is", self.run_(1, "import", lost))
        said = self.run_(0, "import", lost, "-o", self.folder / "new.json")
        self.assertIn("It has no look yet", said)
        self.assertIn(
            "is there already", self.run_(1, "import", lost, "-o", self.folder / "new.json")
        )
        self.assertIn("not both", self.run_(1, "import", lost, self.page, "-o", "x.json"))

    def test_a_file_from_elsewhere_becomes_new_ones(self):
        path = self.folder / "old shop.drawio"
        path.write_text(FOREIGN, encoding="utf-8")
        said = self.run_(0, "import", path, "--dry")
        self.assertIn("Left out: 1 note, 1 loose line.", said)
        self.assertIn('"Our shop": boxes 10, arrows 3, drawings 6.', said)
        self.assertFalse((self.folder / "old shop.json").exists())
        self.run_(0, "import", path)
        names = sorted(one.name for one in self.folder.glob("old shop*.json"))
        self.assertEqual(names, ["old shop-ideas.json", "old shop.json"])
        self.run_(1, "import", path, self.page)

    def test_a_password_stays_out_and_nothing_is_saved(self):
        secret = shape("x", "Database", fields={"Password": "hunter2horse"})
        path = self.folder / "secret.drawio"
        path.write_text(file_of(("a", "A", [secret])), encoding="utf-8")
        self.assertIn("looks like a secret", self.run_(1, "import", path))
        self.assertEqual(list(self.folder.glob("secret*.json")), [])
        hands = Drawio(self.file.read_text(encoding="utf-8"))
        hands.fact(None, "api", "Password", "hunter2horse")
        self.file.write_text(hands.text(), encoding="utf-8")
        before = self.page.read_text(encoding="utf-8")
        self.assertIn("looks like a secret", self.run_(1, "import", self.file, self.page))
        self.assertEqual(self.page.read_text(encoding="utf-8"), before)

    def test_what_is_no_file_of_a_tool(self):
        for name, data in (("a.drawio", b"\x89PNG\xff"), ("b.drawio", b" " * 6_000_000)):
            (self.folder / name).write_bytes(data)
            said = self.run_(1, "import", self.folder / name)
            self.assertEqual(len(said.splitlines()), 1, said)


if __name__ == "__main__":
    unittest.main()
