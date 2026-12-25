// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const fs = require("node:fs");
const { ROOT, ASSETS, load, python, systems } = require("./code.js");

const [first, last] = systems("0:18");

// Every real drawing with its places, and made-up ones in which somebody has moved some boxes. Some of
// them are trees with counts and causes, and some are for people who read from right to left.
const SHEETS = `
import random
from dataclasses import replace
from pathlib import Path
from engine.arrange import arrangements
from engine.compose import compose
from engine.model import build
from engine.nest import levels
from engine.place import SIZES, Box, borders_ok
from engine.tree import Tree
from engine.words import speaking
from tests.support import random_nested, random_system
from tests.test_trees import random_causes, random_tree
root, first, last, language = Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
flat = lambda b: [b.x, b.y, b.w, b.h]
out = []
def add(name, one, boxes):
    places = {k: [b.x, b.y] for k, b in boxes.items()}
    sheet = compose(replace(one, places=places, sizes=SIZES))
    fresh = None
    if one.shape == "tree" and language == "en":
        found = Tree(replace(one, places={})).boxes()
        fresh = found and {k: flat(b) for k, b in found.items()}
    out.append({"name": name, "source": {**one.source, "places": places, "sizes": SIZES}, "fresh": fresh, "tree": one.shape == "tree",
        "boxes": {k: flat(b) for k, b in sheet.boxes.items()}, "borders": [[k, flat(b)] for k, b in sheet.borders.items()],
        "lines": sheet.lines, "labels": {k: flat(b) for k, b in sheet.labels.items()}, "keys": sheet.keys,
        "bundles": [sorted(b) for b in sheet.bundles], "frame": flat(sheet.frame)})
def moved(one, boxes, pick):
    for _ in range(6):
        id_ = pick.choice(list(boxes))
        b = boxes[id_]
        now = Box(b.x + 12 * pick.randint(-12, 12), b.y + 12 * pick.randint(-12, 12), b.w, b.h)
        after = {**boxes, id_: now}
        if not any(now.grow(24).hits(o) for k, o in boxes.items() if k != id_) and borders_ok(one, after):
            boxes = after
    return boxes
with speaking(language):
    for path in [*sorted(root.glob("examples/*.json")), *sorted(root.glob("workshop/tests/drawings/*.json")), *sorted(root.glob("workshop/tests/small/*.json"))]:
        data = json.loads(path.read_text("utf-8"))
        if data.get("language", "en") != language:
            continue
        for i, one in enumerate(levels(build(data))):
            add(f"{path.name} {i}", one, compose(one).boxes)
    for seed in range(first, last):
        for one in levels(build({**(random_nested(seed) if seed % 3 == 0 else random_system(seed)), "language": language})):
            add(f"system {seed}", one, moved(one, arrangements(one, 1, 1)[0], random.Random(seed)))
        data = {**(random_causes(seed) if seed % 4 > 1 else random_tree(seed, seed % 3)), "language": language}
        level = Tree(build(data)).level
        if seed % 5 > 2:  # groups that take whole rows, or only the lower part of a branch
            data["groups"] = {"up": "Upper", "low": "Lower part of it"}
            for id_, n in level.items():
                data["parts"][id_]["in"] = "up" if n < 2 else "low"
        elif seed % 5 == 2:
            data["groups"] = {"own": "A group of its own"}
            end = max(level, key=level.get)
            for id_ in [end, *(key.split(" > ")[0] for key in data["links"] if key.endswith(f"> {end}"))][: seed % 2 + 1]:
                data["parts"][id_]["in"] = "own"
        one = build(data)
        if seed % 2:
            add(f"system {seed} as a tree", one, moved(one, compose(one).boxes, random.Random(seed)))
        else:
            add(f"system {seed} as a tree", one, compose(one).boxes)
print(json.dumps(out))`;
load();
const sheets = python(SHEETS, { args: [ROOT, first, last, "en"] });
const plain = (map) => Object.fromEntries(map), flat = ({ x, y, w, h }) => [x, y, w, h], table = (map) => plain([...map].map(([id, one]) => [id, flat(one)]));

function same(one) {
  const drawing = Sheet.open(one.source), boxes = Sheet.boxes(drawing), sheet = Sheet.fill(drawing, boxes);
  assert.deepEqual(table(boxes), one.boxes, `the boxes of ${one.name}`);
  assert.deepEqual([...sheet.borders].map(([id, b]) => [id, flat(b)]), one.borders, `the borders of ${one.name}`);
  assert.deepEqual(plain(sheet.lines), one.lines, `the arrows of ${one.name}`);
  assert.deepEqual(table(sheet.labels), one.labels, `the words of ${one.name}`);
  assert.deepEqual(plain(sheet.keys), one.keys, `the letters of ${one.name}`);
  assert.deepEqual(sheet.bundles.map((keys) => [...keys].sort()), one.bundles, `the bundles of ${one.name}`);
  assert.deepEqual(flat(Sheet.frame(sheet)), one.frame, `the paper of ${one.name}`);
  return sheet;
}

test("the page places every arrow and every word exactly like the script", () => {
  let words = 0, moved = 0;
  for (const one of sheets) { words += same(one).labels.size; moved += one.name.startsWith("system"); }
  assert.ok(words > 200 && moved > 20, `${words} words, ${moved} made-up drawings`);
});

test("a tree without places gets the same ones in the page", () => {
  const trees = sheets.filter((one) => one.tree);
  assert.ok(trees.length > 5, `${trees.length} trees`);
  for (const { source, fresh, name } of trees) {
    const found = Sheet.fresh(Sheet.open({ ...source, places: {} }));
    assert.deepEqual(found && table(found), fresh, name);
  }
});

test("it is the same for people who read from right to left", () => {
  load("ar");
  for (const one of python(SHEETS, { args: [ROOT, 0, Math.min(last, 8), "ar"] })) same(one);
  load();
});

test("a quick sheet has every box and arrows that go through none of them", () => {
  for (const { source, name, lines: all } of sheets) {
    const drawing = Sheet.open(source), boxes = Sheet.boxes(drawing), { lines } = Sheet.fill(drawing, boxes, { quick: true });
    assert.ok(lines.size >= Object.keys(all).length * 0.8, name);
    for (const line of lines.values()) for (let i = 1; i < line.length; i += 1) {
      const [a, b] = [line[i - 1], line[i]], piece = Place.around([Place.box(...a, 0, 0), Place.box(...b, 0, 0)]);
      for (const box of boxes.values()) assert.ok(!Place.hits(Place.grow(box, -1), Place.grow(piece, 0.5)), name);
    }
  }
});

test("both sides know the same numbers", () => {
  const read = (file, name) => { const found = new RegExp(`\\b${name} = ([\\d.]+)`).exec(fs.readFileSync(file, "utf8")); assert.ok(found, `${name} in ${file}`); return Number(found[1]); };
  const numbers = python(`
from engine import label, place, route
from engine.compose import TRIES
print(json.dumps({"place.js": {n: getattr(place, n) for n in ("SIZES", "GROUP_PAD", "GROUP_TITLE", "NUMBER", "NAME_SIZE", "KIND_SIZE", "LABEL_SIZE", "TITLE_SIZE", "NAME_LINE", "KIND_LINE", "MARK_ROOM", "PAD", "SCREEN_BAR", "FACT_SIZE", "FACT_LINE", "FACT_GAP", "FACT_LINES", "TEXT_LIMIT", "FACT_LIMIT", "UNIT")},
    "route.js": {n: getattr(route, n) for n in ("STEP", "BEND", "CROSS", "ALONG_BORDER", "TOO_CLOSE", "OFF_CENTRE", "HURRY", "STUB", "WORDS_REACH", "AROUND")},
    "label.js": {n: getattr(label, n) for n in ("TALL", "TIP", "CORNER", "LETTER")}, "sheet.js": {"TRIES": TRIES}}))`);
  for (const [file, all] of Object.entries(numbers)) for (const [name, value] of Object.entries(all)) assert.equal(read(`${ASSETS}/${file}`, name), value, `${name} in ${file}`);
});

const SMALL = { parts: { a: "A", b: "B", c: { name: "C", in: "own" }, d: { name: "D", in: "deep" } }, groups: { own: "Own", deep: { name: "Deep", in: "own" } }, places: { a: [0, 0], b: [240, 0], c: [480, 240], d: [480, 0] } };
test("it finds what lies on what, and a group may hold a group", () => {
  const drawing = Sheet.open(SMALL), boxes = Sheet.boxes(drawing);
  assert.deepEqual([...Sheet.clashes(drawing, boxes)], []);
  boxes.set("b", Place.shift(boxes.get("b"), -60, 0)); assert.deepEqual([...Sheet.clashes(drawing, boxes)], ["near a b"]);
  boxes.set("b", Place.shift(boxes.get("b"), 300, 84)); assert.deepEqual([...Sheet.clashes(drawing, boxes)].sort(), ["near b d", "on b group deep", "on b group own"]);
});

test("the nearest free place is really free, and nobody else moves", () => {
  for (const { source, name } of sheets.slice(-18)) {
    const drawing = Sheet.open(source), boxes = Sheet.boxes(drawing), known = Sheet.clashes(drawing, boxes), [id] = boxes.keys(), other = boxes.get([...boxes.keys()].at(-1));
    const from = [other.x - boxes.get(id).x, other.y - boxes.get(id).y], by = Sheet.free(drawing, boxes, [id], { from, known });
    if (!by) continue;
    const after = new Map(boxes).set(id, Place.shift(boxes.get(id), ...by));
    for (const clash of Sheet.clashes(drawing, after)) assert.ok(known.has(clash), `${name}: ${clash}`);
  }
});
