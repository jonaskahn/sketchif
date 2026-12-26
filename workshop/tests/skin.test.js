// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
global.Rules = require("../../skills/sketchif/assets/rules.js");
global.Shapes = require("../../skills/sketchif/assets/shapes.js");
global.Rider = require("../../skills/sketchif/assets/rider.js");
const say = require("../../skills/sketchif/assets/words.js"), Skin = require("../../skills/sketchif/assets/skin.js");

const SCRIPTS = path.join(__dirname, "../../skills/sketchif/scripts");
/** Ask the Python side, so that both sides always say the same. */
const python = (code, value) => JSON.parse(execFileSync("python3", ["-c", `import json,sys\nsys.path.insert(0, sys.argv[1])\nvalue = json.loads(sys.argv[2])\n${code}`, SCRIPTS, JSON.stringify(value)], { encoding: "utf8" }));

const GREEN = { page: "#F1F5EE", zone: "#E0E9DD", box: "#FCFDFA", ink: "#12352B", quiet: "#47605A", line: "#608174", rim: "#86A093", signal: "#94193B" };
const LOOK = { ...require("./look.json"), line: 1 };
const LOOKS = {
  plain: LOOK, few: { day: { page: "#FFF7E6", ink: "#3A2412", signal: "#0A6B4F" } },
  bank: { from: ["banknote", "wax seal"], day: GREEN, font: "Georgia, serif", edge: "double", paper: { size: 64, path: "M0 32h64", wide: 1, strong: 0.1 } },
  weak: { from: ["fog", "rain"], day: { ...GREEN, line: "#5F8A3C", signal: "#A8472F" }, groups: ["#FFE100", "#2A6FDB"] },
  usual: { day: { page: "#FAF6EE", ink: "#2A2018", signal: "#B5532F" }, font: { title: "'Playfair Display', serif" } },
};
const looks = python("from engine.look import look_for_page\nprint(json.dumps({k: look_for_page(v, 'abc') for k, v in value.items()}))", LOOKS);

test("the page and the script see the same colours", () => {
  const said = python(`from engine.look import full_look\nfrom engine.colour import apart
print(json.dumps({k: [{t: full_look(v, 'abc')[t] for t in ('day', 'night')}, min(apart(full_look(v)['day']['signal'], full_look(v)['day']['line'], e) for e in ('protan', 'deutan'))] for k, v in value.items()}))`, LOOKS);
  for (const [name, look] of Object.entries(looks)) {
    for (const time of ["day", "night"]) {
      const ours = Skin.colours(look, time, 3), theirs = said[name][0][time];
      for (const key of Object.keys(theirs)) assert.equal(ours[key].toUpperCase(), theirs[key].toUpperCase(), `${name} ${time} ${key}`);
    }
    assert.ok(Math.abs(Skin.measured(look, "day").blind - said[name][1]) < 0.01);
  }
});

test("the page and the script warn about the same things in the same words", () => {
  const quiet = { ...LOOK.day, page: "#F4F1EA", zone: "#ECE7DC", signal: "#0F8A80" }, own = (look) => ({ ...LOOK, ...look, day: { ...LOOK.day, ...look.day }, night: { ...LOOK.night, ...look.night } }), warn = {
    ...LOOKS, teal: { from: ["pool", "tile"], day: quiet }, poster: own({ line: 3, edge: "block" }), under: own({ edge: "under" }), badge: own({ side: "badge" }),
    bauhaus: own({ day: { ink: "#111111", signal: "#D0021B" }, font: "Futura, sans-serif", side: "solid" }), red: own({ day: { signal: "#D0021B" } }),
    grey: own({ day: { page: "#F4F4F4", zone: "#EAEAEA", box: "#FFFFFF" } }),
    loud: own({ day: { page: "#FFD400" }, night: { page: "#3B0764", signal: "#FF9A5C" }, fills: ["#E11D48", "#2563EB", "#16A34A"], zones: ["#F97316", "#7C3AED"] }),
    all: own({ day: { page: "#FFE9B0" }, fills: ["#E11D48"] }),
    violet: own({ from: [], day: { signal: "#7C3AED" }, font: "Inter, sans-serif" }), neon: { day: { page: "#0B0B0B", ink: "#FFFFFF", signal: "#39FF14" } },
    leans: { ...LOOK, rider: { name: "Nozzle", path: "M6 3h12v7l-6 9-6-9z" }, riders: [{ path: "M4 12h14l-8-8z", turn: true }, { path: "M4 5h13l4 7-4 7h-13z", turn: true }] },
  };
  const said = python(`from engine.look import full_look, look_for_page\nfrom engine.taste import habits, loud
print(json.dumps({k: [look_for_page(v, ''), [*loud(full_look(v)), *habits(full_look(v))]] for k, v in value.items()}))`, warn), all = new Set();
  for (const [name, [look, lines]] of Object.entries(said)) {
    const ours = Skin.habits(look);
    ours.forEach(([key]) => all.add(key));
    assert.deepEqual(ours.map(([key, values]) => say(key, values)), lines, name);
  }
  assert.deepEqual([...all].sort(), Object.keys(Rules.says).filter((key) => key.startsWith("a_")).sort(), "every warning is tried once");
});

test("the page refuses what the script refuses, in the same words", () => {
  const { plain } = looks, bad = [
    { ...plain, day: { ...plain.day, ink: "#BBBBBB" } }, { ...plain, day: { ...plain.day, page: "red" } }, { ...plain, corner: 90 }, { ...plain, edge: "x" }, { ...plain, pace: 1 },
    { ...plain, sign: [["url(x)", "M0 0h9"]] }, { ...plain, sign: [["ink", "M0 0h9", 9]] }, { ...plain, sign: [["ink", "M0 0h9", 2, 1]] }, { ...plain, sign: Array(7).fill(["ink", "M0 0h9"]) }, { ...plain, sign: [["ink", "M0 0h90"]] }, { ...plain, rider: { path: "x()" } }, { ...plain, rider: { path: "M0 0h30" } }, { ...plain, rider: 3 }, { ...plain, rider: { path: "M0 0h9", name: 4 } }, { ...plain, rider: { copy: "https://a.example/x.svg" } },
    { ...plain, riders: "x" }, { ...plain, riders: [{ path: "M0 0h9" }, { path: "M0 0h90" }] }, { ...plain, riders: Array(9).fill({ path: "M0 0h9" }) },
    { ...plain, rider: { path: `M0 0${"h1".repeat(800)}` } }, { ...plain, font: { title: "a;}", text: "b" } }, { ...plain, font: { title: "a", text: "b", size: 9, weight: 5, names: "x" } },
    { ...plain, paper: { size: 1, path: "M0 0", wide: 1, strong: 0.5 } }, { ...plain, paper: { size: 9, path: "M0 0" } }, { ...plain, paper: "x" }, { ...plain, groups: ["red"] },
    { ...plain, shape: "cut", side: "solid" }, { ...plain, name: 4 }, { ...plain, why: "x".repeat(161) },
  ];
  const said = python("from engine.look import look_problems\nprint(json.dumps([look_problems(v) for v in value]))", [plain, ...bad]);
  const ours = [plain, ...bad].map((look) => Skin.problems(look).map(([key, values]) => say(key, values)));
  assert.deepEqual(ours, said);
  assert.ok(said.slice(1).every((lines) => lines.length));
  assert.deepEqual(said[0], []);
});

test("the words on the buttons and panels stay readable, also when the boxes are light on a dark page", () => {
  const stout = { page: "#2A1206", zone: "#3A1B0B", box: "#FFF6DF", ink: "#FFE9B8", quiet: "#E0BD86", line: "#C99A5B", rim: "#7A4B22", signal: "#FFB52E" };
  const paper = { page: "#FFFFFF", zone: "#F2F2F2", box: "#0B0B0B", ink: "#0B0B0B", quiet: "#555555", line: "#8C8C8C", rim: "#D0D0D0", signal: "#B8F500" };
  for (const day of [stout, paper, GREEN]) {
    const look = python("from engine.look import look_for_page\nprint(json.dumps(look_for_page(value, 'abc')))", { day, night: day, fills: ["#FFF6DF", "#D98A1F"] });
    for (const time of ["day", "night"]) {
      const c = Skin.colours(look, time, 3);
      for (const words of [c.ink, c.quiet]) assert.ok(Skin.contrast(words, c.board) >= 4.5, `${words} on ${c.board}`);
    }
  }
  const css = require("node:fs").readFileSync(path.join(__dirname, "../../skills/sketchif/assets/viewer.css"), "utf8");
  assert.ok(!css.includes("var(--box)"), "a control stands on --board, because words are only checked there");
});

test("every place makes words, lines and the main run strong enough", () => {
  for (const [name, look] of Object.entries(looks)) {
    for (const [where, place] of Object.entries(Skin.PLACES)) {
      const { look: worn } = Skin.suit(look, where), time = place.time || "day", c = worn[time];
      for (const front of ["ink", "quiet"]) for (const back of ["page", "zone", "box"]) assert.ok(Skin.contrast(c[front], c[back]) >= (place.words || 4.5) - 0.01, `${name} ${where} ${front} on ${back}`);
      for (const front of ["line", "signal"]) assert.ok(Skin.contrast(c[front], c.page) >= (place.lines || 3) - 0.01, `${name} ${where} ${front}`);
      const now = Skin.measured(worn, time);
      assert.ok(now.blind >= 19.5, `${name} ${where} blind ${now.blind}`);
      if (place.grey) assert.ok(now.grey >= 19.5, `${name} ${where} grey ${now.grey}`);
      if (place.flat) assert.equal(worn.paper, undefined);
    }
  }
});

test("a place never changes the look itself", () => {
  const before = JSON.stringify(looks.weak);
  Skin.suit(looks.weak, "print");
  assert.equal(JSON.stringify(looks.weak), before);
});
