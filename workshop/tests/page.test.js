// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");

const ASSETS = path.join(__dirname, "../../skills/sketchif/assets");
const load = (name) => require(path.join(ASSETS, `${name}.js`));
global.Rules = load("rules");
global.Runs = load("runs");
global.Views = load("views");
const say = load("words"), Camera = load("camera"), Film = load("film"), Timing = load("timing");
const files = fs.readdirSync(ASSETS).filter((name) => name.endsWith(".js"));

test("a video needs no logo, and it waits for the one that is there", async () => {
  global.Image = class { decode() { this.ready = true; return Promise.resolve(); } };
  assert.equal(await Film.signOf(""), null);
  assert.equal(await Film.signOf(undefined), null);
  const own = await Film.signOf("data:image/svg+xml,x");
  assert.ok(own.ready && own.src.startsWith("data:"));
  delete global.Image;
});

test("every word that the page asks for is there", () => {
  const read = (name) => fs.readFileSync(path.join(ASSETS, name), "utf8"), words = read("words.js"), known = (key) => words.includes(`\n  "${key}": `) || key in Rules.says;
  for (const name of files) {
    for (const [, key] of read(name).matchAll(/\bsay\("(\w+)"/g)) assert.ok(known(key), `${name}: ${key}`);
  }
  const script = ["engine", "formats"].flatMap((folder) => fs.readdirSync(path.join(ASSETS, "../scripts", folder)).filter((name) => name.endsWith(".py")).map((name) => read(`../scripts/${folder}/${name}`))).join("");
  for (const [, key] of script.matchAll(/\bsay\("(\w+)"/g)) assert.ok(known(key), key);
  const all = files.filter((name) => name !== "words.js").map(read).join("") + script;
  for (const [, key] of words.matchAll(/^  "(\w+)": "/gm)) assert.ok(all.includes(`"${key}"`) || /^([dgnpw]|sp|act|edit_(new|in)|view|who|where|draw|time|role|field|needs|diff|red|board)_/.test(key), `nobody says ${key}`);
  // The words that the script says too: `skin.js` or the script has to use each of them.
  const both = read("skin.js") + ["look", "taste", "rider"].map((name) => read(`../scripts/engine/${name}.py`)).join("");
  for (const key of Object.keys(Rules.says)) assert.ok(both.includes(`"${key}"`) || /^l_(size|weight)$/.test(key), `nobody says ${key}`);
  assert.equal(say("l_range", { x: "corner", a: 0, b: 28 }), '"corner" must be a number from 0 to 28.');
  assert.equal(say("step_n", { n: 2, x: "Pay." }), "Step 2: Pay.");
});

test("no control and no tooltip is left to the browser's own style", () => {
  const page = fs.readFileSync(path.join(ASSETS, "../scripts/formats/page.py"), "utf8");
  assert.doesNotMatch(page, /<datalist|\stitle="|type="(range|color|date|search)"/);
  const styled = ["controls", "card", "page", "inside"].map((name) => fs.readFileSync(path.join(ASSETS, `${name}.js`), "utf8")).join("");
  for (const [, id] of page.matchAll(/<select id="(\w+)"/g)) assert.ok(styled.includes(`Controls.select($("${id}")`), id);
});

test("every button of the page has a sign, and every sign is there", () => {
  const read = (name) => fs.readFileSync(path.join(ASSETS, name), "utf8"), page = read("../scripts/formats/page.py"), { SIGNS } = load("buttons");
  for (const [tag] of page.matchAll(/<(?:button|summary)\b[^>]*>/g)) {
    const name = /data-icon="([^"]+)"/.exec(tag)?.[1];
    assert.ok(name, tag);
    if (!name.includes("{")) assert.ok(SIGNS[name], name);
  }
  for (const view of ["map", "steps", "lanes"]) assert.ok(SIGNS[view]);
  const code = files.map(read).join("");
  for (const [, name] of code.matchAll(/press\((?:say\([^()]*(?:\([^()]*\))?[^()]*\)|[\w.()[\]]+), "(\w+)"/g)) assert.ok(SIGNS[name], name);
  for (const [name, d] of Object.entries(SIGNS)) {
    assert.match(d, /^M[\d\s.a-zA-Z-]+$/, name);
    assert.ok(code.includes(`"${name}"`) || page.includes(`data-icon="${name}"`) || ["map", "steps", "lanes"].includes(name) || /^role-/.test(name), `nobody uses ${name}`);
  }
});

test("a pasted icon meets the same rules as an icon file", () => {
  const page = fs.readFileSync(path.join(ASSETS, "paste.js"), "utf8"), script = fs.readFileSync(path.join(ASSETS, "../scripts/engine/picture.py"), "utf8");
  assert.ok(page.includes("SHAPES = new Set(Rules.iconShapes)") && script.includes('SHAPES = set(RULES["iconShapes"])'));
  assert.ok(page.includes("MOST = Rules.iconKb * 1024") && script.includes('MOST = RULES["iconKb"] * 1024'));
  for (const one of ["import", "javascript:", "expression", "url"]) assert.ok(page.includes(one) && script.includes(one));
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

test("every view opens as a whole, in the middle", () => {
  const free = { w: 1000, h: 600 };
  for (const home of [{ x: 0, y: -14, w: 900, h: 9000 }, { x: 40, y: 0, w: 5000, h: 300 }, { x: -20, y: -20, w: 100, h: 80 }]) {
    const { x, y, k } = Camera.all(home, free);
    assert.deepEqual([x, y], [home.x + home.w / 2, home.y + home.h / 2]);
    assert.ok(home.w * k <= free.w + 1e-6 && home.h * k <= free.h + 1e-6 && k <= 1.5);
  }
});

test("a film of a long list begins at its top, in a size that people can read", () => {
  const home = { x: 0, y: 0, w: 900, h: 9000 }, free = { w: 1000, h: 600 };
  const { k, y } = Camera.first(home, free, "steps");
  assert.ok(k >= 0.75);
  const wide = { x: 0, y: 0, w: 1500, h: 700 };  // the steps have bigger words, so they can be further away
  assert.ok(Camera.first(wide, free, "steps").k < 0.7);
  assert.ok(Camera.first(wide, free, "lanes").k >= 0.75);
  assert.equal(y - free.h / k / 2, 0);
  assert.ok(Camera.first(home, free, "map").k < 0.1);
});

test("names stay from far, and facts come close up", () => {
  assert.deepEqual([0.2, 0.6, 1, 2].map((k) => Camera.level(k, "map", 0.8)), ["far", "mid", "", "near"]);
  assert.equal(Camera.level(0.2, "steps", 0.8), "");
});

test("a video file has its parts in order, and points at its pictures", async () => {
  const chunks = [0, 1, 2].map((frame) => ({ data: new Uint8Array([1, 2, 3, frame]), key: frame === 0, frame }));
  const bytes = Buffer.from(await Film.mp4({ chunks, w: 1920, h: 1080, about: [1, 100, 0, 40] }).arrayBuffer()), names = [];
  for (let at = 0; at < bytes.length; at += bytes.readUInt32BE(at)) names.push(bytes.toString("latin1", at + 4, at + 8));
  assert.deepEqual(names, ["ftyp", "moov", "mdat"]);
  const start = bytes.readUInt32BE(bytes.indexOf("stco") + 12);
  assert.deepEqual([...bytes.subarray(start, start + 4)], [1, 2, 3, 0]);
});

test("own times go on top of the data, and the data stays as it was", () => {
  const source = { runs: { a: { steps: [{ takes: "1 s" }, { takes: "2 s" }] } } };
  const next = Timing.withTimes(source, { a: { 0: { takes: "3 s" }, 1: { takes: undefined }, whole: { seconds: 9 } } });
  assert.deepEqual(next.runs.a, { steps: [{ takes: "3 s" }, {}], seconds: 9 });
  assert.equal(source.runs.a.steps[0].takes, "1 s");
});
