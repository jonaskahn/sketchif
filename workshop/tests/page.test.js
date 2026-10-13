// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");

const ASSETS = path.join(__dirname, "../../skills/sketchif/assets");
const load = (name) => require(path.join(ASSETS, `${name}.js`));
const say = load("words"), Camera = load("camera"), Timing = load("timing");
const files = fs.readdirSync(ASSETS).filter((name) => name.endsWith(".js"));

test("every word that the page asks for is there", () => {
  const read = (name) => fs.readFileSync(path.join(ASSETS, name), "utf8"), words = read("words.js");
  for (const name of files) {
    for (const [, key] of read(name).matchAll(/\bsay\("(\w+)"/g)) assert.ok(words.includes(`    ${key}: `), `${name}: ${key}`);
  }
  const all = files.filter((name) => name !== "words.js").map(read).join("");
  for (const [, key] of words.matchAll(/^    (\w+): "/gm)) assert.ok(all.includes(`"${key}"`) || /^d_/.test(key), `nobody says ${key}`);
  assert.equal(say("step_n", { n: 2, x: "Pay." }), "Step 2: Pay.");
});

test("no control and no tooltip is left to the browser's own style", () => {
  const page = fs.readFileSync(path.join(ASSETS, "../scripts/formats/page.py"), "utf8");
  assert.doesNotMatch(page, /<datalist|\stitle="|type="(range|color|date|search)"/);
  const styled = ["controls", "card", "page"].map((name) => fs.readFileSync(path.join(ASSETS, `${name}.js`), "utf8")).join("");
  for (const [, id] of page.matchAll(/<select id="(\w+)"/g)) assert.ok(styled.includes(`Controls.select($("${id}")`), id);
});

test("a flight ends where it should, and goes up on a long way", () => {
  const way = Camera.flight([0, 0, 400], [4000, 0, 400]);
  const [x, , w] = way.at(1);
  assert.ok(Math.abs(x - 4000) < 0.01 && Math.abs(w - 400) < 0.01);
  assert.ok(way.at(0.5)[2] > 800);
  assert.deepEqual(Camera.flight([0, 0, 400], [0, 0, 200]).at(1).map(Math.round), [0, 0, 200]);
});

test("the view stays when people can already read the part", () => {
  const free = { w: 1000, h: 600 }, now = { x: 0, y: 0, k: 1 };
  assert.equal(Camera.aim({ x: -50, y: -50, w: 100, h: 100 }, {}, now, free), null);
  assert.equal(Camera.aim({ x: 900, y: 0, w: 100, h: 100 }, {}, now, free).x, 950);
  assert.equal(Camera.aim({ x: Infinity, y: 0, w: 1, h: 1 }, {}, now, free), null);
});

test("a long list begins at its top, in a size that people can read", () => {
  const home = { x: 0, y: 0, w: 900, h: 9000 }, free = { w: 1000, h: 600 };
  const { k, y } = Camera.first(home, free, "steps");
  assert.ok(k >= 0.75);
  assert.equal(y - free.h / k / 2, 0);
  assert.ok(Camera.first(home, free, "map").k < 0.1);
});

test("names stay from far, and facts come close up", () => {
  assert.deepEqual([0.2, 0.6, 1, 2].map((k) => Camera.level(k, "map", 0.8)), ["far", "mid", "", "near"]);
  assert.equal(Camera.level(0.2, "steps", 0.8), "");
});

test("own times go on top of the data, and the data stays as it was", () => {
  const source = { runs: { a: { steps: [{ takes: "1 s" }, { takes: "2 s" }] } } };
  const next = Timing.withTimes(source, { a: { 0: { takes: "3 s" }, 1: { takes: undefined }, whole: { seconds: 9 } } });
  assert.deepEqual(next.runs.a, { steps: [{ takes: "3 s" }, {}], seconds: 9 });
  assert.equal(source.runs.a.steps[0].takes, "1 s");
});
