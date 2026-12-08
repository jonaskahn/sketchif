// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
//
// What the files for other tools have in common with the page.
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const ROOT = path.join(__dirname, "..", ".."), ASSETS = path.join(ROOT, "skills/sketchif/assets");
const load = (name) => require(path.join(ASSETS, `${name}.js`));
const Doors = load("doors");

const python = (code) => JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path[:0] = [${JSON.stringify(path.join(ROOT, "skills/sketchif/scripts"))}, ${JSON.stringify(path.join(ROOT, "workshop"))}]
from engine.compose import compose
${code}`], { encoding: "utf8", maxBuffer: 1e9 }));

test("the tags of a smaller drawing stand where the page puts them", () => {
  const theirs = python(`
from engine.place import title_box
from formats.doors import _placed, middle
from tests.exports import big
out = []
for n, drawing in enumerate(big()):
    sheet, box = compose(drawing), lambda b: {"x": b.x, "y": b.y, "w": b.w, "h": b.h}
    wants = [(b, 60 + 17 * i) for i, b in enumerate(sheet.boxes.values())]
    names = {id_: title_box(b, drawing.groups[id_].name) for id_, b in sheet.borders.items()}
    out.append({
        "wants": [{"box": list(sheet.boxes).index(id_), "w": w} for id_, (_, w) in zip(sheet.boxes, wants)],
        "room": {
            "boxes": list(map(box, sheet.boxes.values())), "zones": list(map(box, sheet.borders.values())),
            "labels": list(map(box, sheet.labels.values())), "ways": list(sheet.lines.values()),
            "numbers": [dict(zip("xy", middle(line))) for key, line in sheet.lines.items() if key not in sheet.labels],
            "titles": [{"x": b.x + 19, "y": b.y + 11, "w": b.w - 19} for b in names.values()],
        },
        "spots": list(map(box, _placed(wants, drawing, sheet))),
    })
print(json.dumps(out))`);
  for (const { wants, room, spots } of theirs) {
    const ours = Doors.place(wants.map(({ box, w }) => ({ box: room.boxes[box], w })), room);
    ours.forEach((spot, n) => assert.deepEqual(spot, spots[n]));
  }
});
