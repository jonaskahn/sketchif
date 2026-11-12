// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const Doors = require("../../skills/sketchif/assets/doors.js");

// The smaller drawings of made-up systems, as the script lays them out, with the doors of the big one.
// `make test.wide` checks more of them.
const [first, last] = (process.env.SYSTEMS || "0:24").split(":").map(Number);
const PYTHON = `
import json, sys
sys.path[:0] = [sys.argv[1], sys.argv[2]]
from engine.compose import compose
from engine.model import build
from tests.support import random_nested
box = lambda b: {"x": b.x, "y": b.y, "w": b.w, "h": b.h}
out = []
for seed in range(int(sys.argv[3]), int(sys.argv[4])):
    big = build(random_nested(seed))
    small, sheet = big.inner["small"], compose(big.inner["small"])
    doors = [(link.enters or link.leaves, big.parts[link.end if link.leaves else link.start].name) for link in big.links.values() if link.enters or link.leaves]
    out.append({"boxes": {id_: box(b) for id_, b in sheet.boxes.items()}, "zones": [box(b) for b in sheet.borders.values()], "labels": [box(b) for b in sheet.labels.values()], "ways": list(sheet.lines.values()), "doors": doors})
print(json.dumps(out))`;
const ROOT = path.join(__dirname, "../..");
const systems = JSON.parse(execFileSync("python3", ["-B", "-c", PYTHON, path.join(ROOT, "skills/sketchif/scripts"), path.join(ROOT, "workshop"), first, last], { encoding: "utf8", maxBuffer: 1e9 }));

test("no tag at a door lies on another tag, a box, an arrow, words or the edge of a group", () => {
  let many = 0;
  systems.forEach((one, n) => {
    const boxes = Object.values(one.boxes), wants = one.doors.map(([part, name]) => ({ box: one.boxes[part], w: 26 + 6.4 * (name.length + 5) }));
    const tags = Doors.place(wants, { ...one, boxes });
    assert.equal(tags.length, wants.length);
    many += tags.length;
    tags.forEach((tag, i) => {
      for (const other of [...boxes, ...one.labels, ...tags.slice(i + 1)]) assert.ok(!Doors.meet(tag, other), `system ${first + n}, tag ${i}`);
      for (const way of one.ways) for (let k = 1; k < way.length; k += 1) {
        const [a, b] = [way[k - 1], way[k]];
        assert.ok(!Doors.meet(tag, { x: Math.min(a[0], b[0]), y: Math.min(a[1], b[1]), w: Math.abs(a[0] - b[0]), h: Math.abs(a[1] - b[1]) }), `system ${first + n}, tag ${i} on an arrow`);
      }
      for (const zone of one.zones) if (Doors.meet(tag, zone)) assert.ok(tag.x >= zone.x && tag.y >= zone.y && tag.x + tag.w <= zone.x + zone.w && tag.y + tag.h <= zone.y + zone.h, `system ${first + n}, tag ${i} on an edge`);
    });
  });
  assert.ok(many > systems.length);
});

test("a tag stays at its box: under it, or at the next free side", () => {
  const box = { x: 0, y: 0, w: 200, h: 80 }, room = { boxes: [box], ways: [], labels: [] };
  const [alone] = Doors.place([{ box, w: 90 }], room);
  assert.deepEqual(alone, { x: 0, y: 87, w: 90, h: 22 });
  const [one, two] = Doors.place([{ box, w: 90 }, { box, w: 90 }], room);
  assert.deepEqual([one.y, two.y], [87, -29]);
  const [moved] = Doors.place([{ box, w: 90 }], { ...room, ways: [[[100, 80], [100, 300]], [[20, 80], [20, 300]]] });
  assert.ok(moved.x + 90 < 18 || moved.x > 102 || moved.y < 0, JSON.stringify(moved));
});
