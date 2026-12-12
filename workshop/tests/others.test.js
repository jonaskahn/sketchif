// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
//
// A page writes the same files for other tools as the script, letter by letter.
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const ROOT = path.join(__dirname, "..", ".."), ASSETS = path.join(ROOT, "skills/sketchif/assets");
const load = (name) => require(path.join(ASSETS, `${name}.js`));
global.Rules = load("rules");
global.say = load("words");
global.Views = load("views");
global.Shapes = load("shapes");
global.Skin = load("skin");
global.Runs = load("runs");
global.Wear = load("wear");
const Others = load("others"), Doors = load("doors");

/** Every example in its own look, by day and by night, and some drawings with everything in looks that differ a lot. */
const python = (code) => JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path[:0] = [${JSON.stringify(path.join(ROOT, "skills/sketchif/scripts"))}, ${JSON.stringify(path.join(ROOT, "workshop"))}]
from engine.compose import compose
from formats.drawio import to_drawio
from formats.excalidraw import to_excalidraw
from formats.mermaid import to_markdown, to_mermaid
from formats.scene import scenes
from tests.exports import cases
${code}`], { encoding: "utf8", maxBuffer: 1e9 }));

const cases = python(`
out = []
for drawing, look, sheet, inside in cases():
    levels = scenes(drawing, sheet, [its for _, its in inside.values()])
    out.append({
        "look": look, "ink": look["day"],
        "levels": [{"id": id_, "source": one.source, "scene": its} for id_, (one, its) in levels.items()],
        "mermaid": to_markdown([drawing, *drawing.inner.values()], look) if inside else to_mermaid(drawing, look),
        "drawio": to_drawio(drawing, sheet, look, inside),
        "excalidraw": to_excalidraw(drawing, sheet, look, inside),
    })
print(json.dumps(out))`);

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

/** The first place where two long texts differ. The whole ones would fill the screen. */
function same(ours, theirs, name) {
  if (ours === theirs) return;
  const at = [...theirs].findIndex((char, i) => char !== ours[i]);
  assert.fail(`${name}, at ${at}:\n  page:   ${ours.slice(at - 60, at + 80)}\n  script: ${theirs.slice(at - 60, at + 80)}`);
}

for (const kind of ["mermaid", "drawio", "excalidraw"]) {
  test(`the page and the script write the same ${kind} file`, () => {
    for (const one of cases) same(Others[kind](one.levels, one.look, one.ink), one[kind], one.levels[0].source.title);
  });
}
