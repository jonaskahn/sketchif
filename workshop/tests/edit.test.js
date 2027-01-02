// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
//
// The parts of the editor that need no page: its keys, the line of steps, and whose icons a drawing has.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { ASSETS, load } = require("./code.js");

load("en", ["Keys", "Rail", "Credits"]);
const key = (name, more = {}) => Keys.named({ key: name, ...more });

test("no two actions have the same key, and each one has its words", () => {
  const used = Object.values(Keys.FIRST).filter(Boolean);
  assert.equal(new Set(used).size, used.length);
  for (const [second, id] of Object.entries(Keys.ALSO)) { assert.ok(id in Keys.FIRST, id); assert.ok(!used.includes(second), second); }
  const words = fs.readFileSync(path.join(ASSETS, "words.js"), "utf8");
  for (const id of Object.keys(Keys.FIRST)) assert.ok(words.includes(`"act_${id.replace(/-/g, "_")}"`), id);
});

test("a key has one name on every keyboard", () => {
  assert.equal(key("g", { code: "KeyG", ctrlKey: true }), "Ctrl+G");
  assert.equal(key("G", { code: "KeyG", metaKey: true, shiftKey: true }), "Ctrl+Shift+G");
  assert.equal(key("з", { code: "KeyP" }), "P", "a Russian keyboard");
  assert.equal(key("?", { code: "Slash", shiftKey: true }), "?");
  assert.equal(key("@", { code: "Digit2", shiftKey: true }), "Shift+2");
  assert.equal(key("ArrowUp", { ctrlKey: true, shiftKey: true }), "Ctrl+Shift+ArrowUp");
  assert.equal(key("î", { code: "KeyD", altKey: true, shiftKey: true }), "Alt+Shift+D", "a Mac writes signs with Alt");
});

test("another key for an action changes places with the one that had it", () => {
  const { keys, other } = Keys.give(Keys.FIRST, "tool-part", "G");
  assert.deepEqual([keys["tool-part"], keys["tool-group"], other], ["G", "P", "tool-group"]);
  assert.equal(Keys.taker(keys, "G"), "tool-part");
  assert.equal(Keys.taker(keys, "2"), "tool-part", "the second key stays");
  assert.ok(Keys.give(Keys.FIRST, "turn", "Escape").no, "Escape always goes back");
  assert.equal(Keys.taker(Keys.give(Keys.FIRST, "turn", "2").keys, "2"), "turn", "a second key gives way");
});

test("ways that go at the same time stand above each other, and meet again", () => {
  const step = (way, split) => ({ way, split }), steps = [step(), step(0, 7), step(0, 7), step(1, 7), step()], { spots, cols, lanes } = Rail.plan(steps);
  assert.deepEqual(spots.map(({ col, lane, of }) => [col, lane, of]), [[1, 0, 1], [2, 0, 2], [3, 0, 2], [2, 1, 2], [4, 0, 1]]);
  assert.deepEqual([cols, lanes], [4, 2]);
  const d = Rail.way({ spots, cols }, (one) => one.col * 10, (one) => 50 + one.lane * 10, [50, 50]);
  assert.ok(d.startsWith("M10 50H20") && d.includes("M10 50C15 50 15 60 20 60") && d.endsWith("M40 50H50"), d);
});

test("only the packs, logos and fonts that a drawing uses are named", () => {
  const packs = { thin: { name: "Thin", licence: "MIT", notice: "Keep this." }, other: { name: "Other", licence: "MIT" } };
  const icons = { "thin/cpu": "M4 4h16", "thin/van": "M4 4h16", "other/van": "M4 4h16", pay: { copy: "data:x", from: "their site", rule: "Allowed", credit: "By Pay" } };
  const data = { look: { icons, packs }, parts: { a: { icon: "thin/cpu" }, b: "B" }, inner: { deep: { parts: { c: { icon: "pay" } } } } };
  assert.deepEqual(Credits.of(data).map(({ kind, name, n }) => [kind, name, n]), [["icons", "Thin", 1], ["logo", "pay", undefined]]);
  assert.equal(Credits.line(data), "Icons: Thin");
  assert.ok(!Credits.some({ look: {}, parts: { a: "A" } }));
});

test("each paper that the editor offers has its words, in every language", () => {
  const names = [...fs.readFileSync(path.join(ASSETS, "card.js"), "utf8").match(/PAPERS = \{([^;]*)\};/)[1].matchAll(/(\w+): (?:null|\{ size)/g)].map((one) => one[1]);
  assert.deepEqual(names, ["plain", "dots", "grid"]);
  for (const file of ["words.js", "words-vi.js", "words-de.js", "words-ja.js", "words-ar.js"]) {
    const words = fs.readFileSync(path.join(ASSETS, file), "utf8");
    for (const name of names) assert.ok(words.includes(`"edit_${name}"`), `${file}: edit_${name}`);
  }
});

test("an arrow can be written in words", () => {
  const line = { from: "Shop", to: "Database", name: "saves" };
  for (const text of ["Shop > Database: saves", "Shop -> Database: saves", " Shop → Database :saves "]) assert.deepEqual(Keys.inWords(text), line, text);
  assert.deepEqual(Keys.inWords("Shop > Database"), { ...line, name: "" });
  for (const text of ["Shop", "Shop >", "> Database", "a: b", ""]) assert.equal(Keys.inWords(text), null, text);
});
