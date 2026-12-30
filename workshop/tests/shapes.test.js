// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
global.Rules = require("../../skills/sketchif/assets/rules.js");
global.Views = require("../../skills/sketchif/assets/views.js");
global.Skin = require("../../skills/sketchif/assets/skin.js");
const Shapes = global.Shapes = require("../../skills/sketchif/assets/shapes.js");
const Wear = require("../../skills/sketchif/assets/wear.js"), { choices: CHOICES } = Rules;

const SCRIPTS = path.join(__dirname, "../../skills/sketchif/scripts");
const python = (code, value) => JSON.parse(execFileSync("python3", ["-c", `import json,sys\nsys.path.insert(0, sys.argv[1])\nvalue = json.loads(sys.stdin.read())\n${code}`, SCRIPTS], { encoding: "utf8", input: JSON.stringify(value), maxBuffer: 1e8 }));

// The same numbers in every run, so that a wrong shape can be drawn again.
let seed = 7;
const any = (list) => { seed = (seed * 48271) % 2147483647; return list[seed % list.length]; };
const some = (low, high) => low + any([0, 1, 2, 3, 4, 5, 6, 7, 8]) * (high - low) / 8;

const ICONS = { gear: "M4 4h16v16h-16z", own: { copy: "data:image/png;base64,iVBORw0KGgo=" }, "two words": { letters: "Tw" }, short: {} };
const cases = Array.from({ length: 600 }, () => {
  const side = any(CHOICES.side), shape = Rules.strips.includes(side) ? "round" : any(CHOICES.shape);
  return {
    look: { side, shape, edge: any(CHOICES.edge), number: any(CHOICES.number), run: any(CHOICES.run), logos: any(CHOICES.logos), colour: any(CHOICES.colour), corner: some(0, 28), line: any([0, 0.8, 1, 1.5, 2, 3, 4]), bend: some(0, 24), head: any([0.6, 0.8, 1, 1.2]), fills: any([[], ["#FFE100"], ["#114488", "#FF8800", "#00AA77"]]), groups: any([[], ["#AA3300", "#0077AA"]]) },
    part: { mark: any(Rules.roles), outside: any([false, false, true]), group: any([null, "one", "two"]), icon: any([null, "gear", "own", "two words", "short"]), icons: any([[], ["own", "gear"]]), colour: any([null, null, 0, 1, 5, "#1F55D6", "#FDE68A"]) },
    box: { x: any([0, -40, 17, 230]), y: any([0, 12, 310]), w: any([128, 176, 231]), h: any([48, 64, 72, 110]) },
    way: any([[[0, 0], [90, 0]], [[0, 0], [0, 50], [120, 50], [120, 200]], [[40, 80], [40, 60], [30, 60], [30, 9]]]), main: any([true, false]), back: any([true, false]),
  };
});

const LOOK = require("./look.json");
const DRAW = `
import re
from engine.look import full_look
from engine.model import build
from engine.paint import _pen, draw_link, dressed
from engine.place import Box
from engine.shapes import body, stamp
from types import SimpleNamespace as Any
out = []
for one in value["cases"]:
    part = one["part"]
    drawing = build({"groups": {"one": "One", "two": "Two"}, "look": {"icons": value["icons"]}, "parts": {"a": "A", "p": {
        "name": "P", **({"is": part["mark"]}), "outside": part["outside"],
        **({"in": part["group"]} if part["group"] else {}), **({"icon": part["icon"]} if part["icon"] else {}), "icons": part["icons"], "colour": part["colour"]}}})
    look = full_look({**value["look"], **one["look"], "icons": value["icons"]}, drawing.groups)
    ink, box = {name: f"[{name}]" for name in look["day"]}, Box(**one["box"])
    own, number = dressed(drawing, drawing.parts["p"], look, ink), {"one": 0, "two": 1}.get(part["group"])
    line = [tuple(p) for p in one["way"]]
    link = Any(key="a > p", waits=True)
    said = draw_link(link, line, _pen(look, ink, one["main"]), one["main"], one["back"], True, look, ink)
    find = lambda name: next(iter(re.findall(f'class="{name}" d="([^"]*)"', said)), "")
    out.append([body(drawing.parts["p"], number, box, look, own, "[ground]"), stamp(5, 6, 10, look, ink),
                *map(find, ("line", "head", "tail", "stub out", "stub into")), re.search('class="line"[^>]* stroke-width="([^"]*)"', said)[1]])
print(json.dumps([sorted(ink), out]))`;

test("the page and the script draw the same shapes, letter by letter", () => {
  const [names, theirs] = python(DRAW, { cases, icons: ICONS, look: LOOK });
  cases.forEach((one, n) => {
    const look = { ...LOOK, ...one.look, icons: ICONS }, ink = {}, part = { id: "p", ...one.part };
    for (const name of [...names, ...look.fills.flatMap((_, i) => [`fill${i}`, `word${i}`, `hush${i}`]), ...(look.groups.length || look.colour === "group" ? ["tile0", "tile1", "soft0", "soft1"] : [])]) ink[name] = `[${name}]`;
    if (!look.groups.length && look.colour !== "group") for (const name of ["tile0", "tile1", "soft0", "soft1"]) delete ink[name];
    const own = Shapes.dressed(part, look, ink, { parts: ["a", "p"], groups: ["one", "two"] }), number = { one: 0, two: 1 }[part.group] ?? null;
    const now = Shapes.arrow(one.way, look, one.main, one.back), stubs = one.back ? [now.out, now.into] : ["", ""];
    const ours = [Shapes.body(part, number, one.box, look, own, "[ground]"), Shapes.stamp(5, 6, 10, look, ink), now.way, now.head, now.tail, ...stubs, Shapes.g(now.wide)];
    assert.deepEqual(ours, theirs[n], JSON.stringify(one));
  });
});

test("the legend names the shapes that a look draws, the same in the page and in a file", () => {
  const list = cases.slice(0, 200).map((one, n) => ({ look: one.look, parts: cases.slice(n, n + 3).map((next) => next.part) }));
  const theirs = python(`from types import SimpleNamespace as Any
from engine.look import full_look
from engine.shapes import small, told
out = []
for one in value["list"]:
    look = full_look({**value["look"], **one["look"], "icons": value["icons"]}, ["one", "two"])
    ink = {name: f"[{name}]" for name in look["day"]}
    now = told([Any(**part) for part in one["parts"]], look)
    out.append([now, [small(role, how, 5, 9.5, look, ink) for role, how in now.items()]])
print(json.dumps(out))`, { list, icons: ICONS, look: LOOK });
  list.forEach((one, n) => {
    const look = { ...LOOK, ...one.look, icons: ICONS }, ink = new Proxy({}, { get: (_, name) => `[${name}]` }), now = Shapes.told(one.parts, look);
    assert.deepEqual([now, Object.entries(now).map(([role, how]) => Shapes.small(role, how, 5, 9.5, look, ink))], theirs[n], JSON.stringify(one));
  });
});

test("an arrow head from below stays in sight, in the page and in a file", () => {
  assert.deepEqual(["line", "double", "block"].map((edge) => Shapes.hidden(edge, false, 96, 96, 109)), [0, 0, python("from engine.dress import SIDE\nprint(SIDE)", 0)]);
  assert.equal(Shapes.hidden("block", true, 96, 96, 109), 0);
  assert.equal(Shapes.hidden("block", false, 96, 0, -13), 0);
});

test("the arrows between the steps in the lanes bend like the look says", () => {
  const ways = [[[10, 5], [10, 40], [242, 40], [242, 70]], [[0, 0], [0, 9], [116, 9], [116, 88], [-116, 88], [-116, 110]], [[5, 5], [5, 45]], [[0, 0], [0, 12], [9, 12], [9, 30]]];
  const said = python("from engine.lanes import _bent\nprint(json.dumps([[_bent(way, bend) for bend in (0, 4, 10, 16)] for way in value]))", ways);
  ways.forEach((way, n) => {
    [0, 4, 10, 16].forEach((bend, i) => {
      assert.equal(Shapes.bent(way, bend), said[n][i]);
      // The page draws the arrow with a bend of 10 first, and makes the one of any other look from it.
      assert.equal(Wear.turned(said[n][2], { bend }), said[n][i]);
    });
  });
});

test("the sign on a box that holds a drawing is the same", () => {
  assert.equal(Shapes.holds(20, 31, { ink: "[ink]", page: "[page]" }), python("from engine.shapes import inside_mark\nprint(json.dumps(inside_mark(20, 31, {'ink': '[ink]', 'page': '[page]'})))", 0));
});

test("the sign of a box that needs causes is the same", () => {
  const looks = [0, 1, 1.5, 4], signs = [["all", ""], ["any", ""], ["some", "2/3"]];
  const theirs = python("from engine.shapes import gate\nprint(json.dumps([gate(kind, words, 30.5, 96, {'line': line}, {'ink': '[ink]', 'box': '[box]'}) for line in value[0] for kind, words in value[1]]))", [looks, signs]);
  assert.deepEqual(looks.flatMap((line) => signs.map(([kind, words]) => Shapes.gate(kind, words, 30.5, 96, { line }, { ink: "[ink]", box: "[box]" }))), theirs);
});
