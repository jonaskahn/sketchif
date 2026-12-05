// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const ASSETS = path.join(__dirname, "../../skills/sketchif/assets"), ROOT = path.join(__dirname, "../..");
global.Rules = require(`${ASSETS}/rules.js`);
global.say = require(`${ASSETS}/words.js`);
for (const name of ["Runs", "Text", "Place", "Route", "Label", "Sheet"]) global[name] = require(`${ASSETS}/${name.toLowerCase()}.js`);

// `make test.wide` checks more of them.
const [first, last] = (process.env.SYSTEMS || "0:18").split(":").map(Number);
const python = (code, ...args) => JSON.parse(execFileSync("python3", ["-B", "-c", `import json, sys\nsys.path[:0] = sys.argv[1:3]\n${code}`, path.join(ROOT, "skills/sketchif/scripts"), path.join(ROOT, "workshop"), ...args], { encoding: "utf8", maxBuffer: 1e9 }));

// Every real drawing with its places, and made-up ones in which somebody has moved some boxes.
const SHEETS = `
import random
from pathlib import Path
from engine.arrange import arrangements
from engine.compose import TRIES, _fill, _with_letters
from engine.model import build
from engine.nest import levels
from engine.place import Box, borders_ok
from tests.support import random_nested, random_system
root, first, last = Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
box = lambda b: [b.x, b.y, b.w, b.h]
out = []
def add(name, one, boxes):
    lost, sheet = _fill(one, boxes, TRIES)
    sheet = _with_letters(one, sheet)
    out.append({"name": name, "source": {**one.source, "places": {k: [b.x, b.y] for k, b in boxes.items()}},
        "boxes": {k: box(b) for k, b in boxes.items()}, "borders": [[k, box(b)] for k, b in sheet.borders.items()],
        "lines": sheet.lines, "labels": {k: box(b) for k, b in sheet.labels.items()}, "keys": sheet.keys})
def moved(one, boxes, pick):
    for _ in range(6):
        id_ = pick.choice(list(boxes))
        b = boxes[id_]
        now = Box(b.x + 12 * pick.randint(-12, 12), b.y + 12 * pick.randint(-12, 12), b.w, b.h)
        after = {**boxes, id_: now}
        if not any(now.grow(24).hits(o) for k, o in boxes.items() if k != id_) and borders_ok(one, after):
            boxes = after
    return boxes
for path in [*sorted(root.glob("examples/*.json")), *sorted(root.glob("workshop/tests/drawings/*.json")), *sorted(root.glob("workshop/tests/small/*.json"))]:
    data = json.loads(path.read_text("utf-8"))
    for i, one in enumerate(levels(build(data))):
        if one.shape != "tree":
            add(f"{path.name} {i}", one, arrangements(one, 0, 1)[0])
for seed in range(first, last):
    for one in levels(build(random_nested(seed) if seed % 3 == 0 else random_system(seed))):
        add(f"system {seed}", one, moved(one, arrangements(one, 1, 1)[0], random.Random(seed)))
print(json.dumps(out))`;
const sheets = python(SHEETS, ROOT, first, last);
const plain = (map) => Object.fromEntries(map), flat = ({ x, y, w, h }) => [x, y, w, h];

test("the page places every arrow and every word exactly like the script", () => {
  let words = 0, moved = 0;
  for (const one of sheets) {
    const drawing = Sheet.open(one.source), boxes = Sheet.boxes(drawing), sheet = Sheet.fill(drawing, boxes);
    assert.deepEqual(plain([...boxes].map(([id, b]) => [id, flat(b)])), one.boxes, `the boxes of ${one.name}`);
    assert.deepEqual([...sheet.borders].map(([id, b]) => [id, flat(b)]), one.borders, `the borders of ${one.name}`);
    assert.deepEqual(plain(sheet.lines), one.lines, `the arrows of ${one.name}`);
    assert.deepEqual(plain([...sheet.labels].map(([key, b]) => [key, flat(b)])), one.labels, `the words of ${one.name}`);
    assert.deepEqual(plain(sheet.keys), one.keys, `the letters of ${one.name}`);
    words += sheet.labels.size; moved += one.name.startsWith("system");
  }
  assert.ok(words > 200 && moved > 20, `${words} words, ${moved} made-up drawings`);
});

test("a quick sheet has every box and arrows that go through none of them", () => {
  for (const { source, name } of sheets) {
    const drawing = Sheet.open(source), boxes = Sheet.boxes(drawing), { lines } = Sheet.fill(drawing, boxes, { quick: true });
    assert.ok(lines.size >= drawing.links.size * 0.8, name);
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
