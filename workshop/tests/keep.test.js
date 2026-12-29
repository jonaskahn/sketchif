// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
//
// Two people change the same drawing, one on its page and one in its file. Nothing gets lost without a word.
"use strict";

const assert = require("node:assert");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync, spawnSync } = require("node:child_process");
const { test } = require("node:test");
const { ROOT, load, python } = require("./code.js");
const { start, sorted, dice, edit } = require("./people.js");

load("en", ["Rider", "Skin", "Paste", "Keep"]);
const SCRIPT = path.join(ROOT, "skills/sketchif/scripts/sketchif.py"), TIMES = Number(process.env.TIMES || 200);
const S = (...words) => { const { status, stdout, stderr } = spawnSync("python3", [SCRIPT, ...words], { encoding: "utf8" }); return { status, said: stdout + stderr }; };

/** What one of them does in a few steps: the new data. */
function work(data, roll) {
  for (let n = 2 + roll.upTo(5); n; n -= 1) { const [name, way, picked, more] = edit(data, roll, null); if (name !== "paste" && name !== "pack") ({ data } = Acts.run(name, data, way, picked, more)); }
  return data;
}
/** Every single value, by its place. A list counts as one. */
function values(data, place = "", out = new Map()) {
  for (const [key, one] of Object.entries(data)) { const at = `${place}/${key}`; if (one && typeof one === "object" && !Array.isArray(one) && Object.keys(one).length) values(one, at, out); else out.set(at, sorted(one)); }
  return out;
}

test(`${TIMES} times, both change the same drawing: the page and the script join it the same way, and every change is there or has a name`, () => {
  const all = [], systems = start(300, 340);
  for (let n = 0; n < TIMES; n += 1) {
    const roll = dice(9000 + n), before = systems[n % systems.length], page = work(before, roll), file = work(before, roll), edits = Keep.edits(before, page);
    if (!edits) continue;
    const { data, clashes } = Change.join(file, edits), mine = Change.join(file, edits, true).data;
    if (!clashes.length) {
      const [old, hers, his, now] = [before, page, file, data].map((one) => values(one));
      for (const [at, value] of now) assert.ok([hers, his].some((one) => one.get(at) === value) || value === "{}" || /\/(steps|runs)$/.test(at), `${n}: nobody wrote ${at} = ${value}`);
      // What the page has new is in the result. What isn't there went with something that the file side took away.
      for (const [at, value] of hers) if (old.get(at) !== value && now.get(at) !== value) assert.ok(!his.has(at) || /\/(steps|runs|links|places|processes|plans|inner|inside|leaves|enters)\b/.test(at), `${n}: ${at} is lost`);
    }
    all.push({ file, edits, page, clashes: clashes.length, data: sorted(Change.copy(data)), mine: sorted(mine) });
  }
  const wrong = python(`
import copy
from engine.join import join
out = []
bare = lambda one: json.dumps(one, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
for n, one in enumerate(json.load(sys.stdin)):
    for prefer, name in ((None, "data"), ("page", "mine")):
        done = join(copy.deepcopy(one["file"]), one["edits"], {}, prefer)
        if not prefer and len(done.clashes) != one["clashes"]:
            out.append([n, "clashes", len(done.clashes), one["clashes"]])
        elif bare(done.data) != one[name]:
            out.append([n, name])
print(json.dumps(out))`, { input: JSON.stringify(all) });
  assert.deepEqual(wrong.slice(0, 5), [], `${wrong.length} of ${all.length}`);
  const many = all.filter((one) => one.clashes).length;
  assert.ok(many > TIMES / 20 && many < TIMES * 0.95, `${many} clashes`);
});

test("edits on a page go into the data beside it, and a clash saves nothing", () => {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), "sketchif-")), [data, page] = ["json", "html"].map((ending) => path.join(folder, `k.${ending}`)), json = () => JSON.parse(fs.readFileSync(data, "utf8"));
  fs.copyFileSync(path.join(ROOT, "examples/kubernetes.json"), data);
  assert.equal(S("make", data).status, 0);
  const fresh = fs.readFileSync(page, "utf8"), before = Keep.read(fresh).data;
  let now = Acts.run("set", before, [], { parts: ["etcd"], groups: [], links: [] }, { name: "</script> $& store" }).data;
  now = Acts.run("add", now, [], {}, { name: "Cache", at: [900, 900], from: "etcd" }).data;
  const { text, clashes } = Keep.written(fresh, Keep.edits(before, now));
  assert.deepEqual(clashes, []);
  assert.ok(!text.includes("</script> $&"), "words can't close the script");
  assert.deepEqual(Keep.read(text), { data: now, first: before });
  assert.ok(Keep.ours(text, { file: "kubernetes" }, before) && !Keep.ours(text, { file: "another" }, before) && !Keep.ours("<html>", { file: "kubernetes" }, before));
  // A second write goes on from there, and the way back still goes to the beginning.
  const later = Acts.run("title", now, [], {}, { name: "Later" }).data, twice = Keep.written(text, Keep.edits(now, later)).text;
  assert.deepEqual(Keep.read(twice), { data: later, first: before });
  assert.equal(twice.split('id="edits"').length, 2);
  assert.equal(Keep.written(twice, Keep.edits(later, before)).text, fresh, "all taken back: the page is as it was");

  fs.writeFileSync(page, text);
  fs.writeFileSync(data, JSON.stringify({ ...json(), title: "By the agent" }));
  const made = S("make", data);
  assert.match(made.said, /^Took \d+ changes that people made on/);
  assert.equal(made.status, 0);
  assert.deepEqual([json().title, json().parts.etcd.name, "cache" in json().parts], ["By the agent", "</script> $& store", true]);
  assert.ok(!fs.readFileSync(page, "utf8").includes('id="edits"'));

  fs.writeFileSync(page, text);
  fs.writeFileSync(data, JSON.stringify({ ...json(), parts: { ...json().parts, etcd: { ...json().parts.etcd, name: "Agent store" } } }));
  const kept = fs.readFileSync(data, "utf8");
  for (const words of [["make", data], ["change", data, '{"title": "x"}'], ["change", page, '{"title": "x"}']]) {
    const { status, said } = S(...words);
    assert.equal(status, 1);
    assert.match(said, /parts > etcd > name: the page has "<\/script> \$& store", .* has "Agent store", and before it was "etcd"/);
    assert.match(said, /--prefer page or --prefer data/);
    assert.equal(fs.readFileSync(data, "utf8"), kept);
    assert.equal(fs.readFileSync(page, "utf8"), text);
  }
  assert.equal(S("make", data, "--prefer", "data").status, 0);
  assert.equal(json().parts.etcd.name, "Agent store");
  fs.writeFileSync(page, text);
  assert.equal(S("make", data, "--prefer", "page").status, 0);
  assert.equal(json().parts.etcd.name, "</script> $& store");
  fs.rmSync(folder, { recursive: true });
});

test("what nobody else changed is never a clash: a group around groups, and a box that held a drawing", () => {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), "sketchif-")), [data, page] = ["json", "html"].map((ending) => path.join(folder, `k.${ending}`)), json = () => JSON.parse(fs.readFileSync(data, "utf8"));
  const none = { parts: [], groups: [], links: [] }, acts = {
    group: ["group", { ...none, groups: ["control", "n1"] }, { name: "Around" }, (now) => assert.deepEqual([now.groups.control.in, now.groups.n1.in, now.groups.around], ["around", "around", "Around"])],
    remove: ["remove", { ...none, parts: ["sched"] }, {}, (now) => assert.ok(!("sched" in now.parts) && !("scheduler" in now.inner))],
    hollow: ["hollow", { ...none, parts: ["sched"] }, {}, (now) => assert.ok("sched" in now.parts && !("scheduler" in now.inner))],
  };
  for (const [name, picked, more, check] of Object.values(acts)) {
    fs.rmSync(page, { force: true });
    fs.copyFileSync(path.join(ROOT, "examples/kubernetes.json"), data);
    assert.equal(S("make", data).status, 0);
    const fresh = fs.readFileSync(page, "utf8"), before = Keep.read(fresh).data, now = Acts.run(name, before, [], picked, more).data, { text, clashes } = Keep.written(fresh, Keep.edits(before, now));
    assert.deepEqual(clashes, [], name);
    check(Keep.read(text).data);
    fs.writeFileSync(page, text);
    const { status, said } = S("make", data);
    assert.equal(status, 0, `${name}: ${said}`);
    check(json());
  }
  fs.rmSync(folder, { recursive: true });
});

test("two groups never stand in each other", () => {
  const data = (one, two) => ({ parts: { a: { name: "A", in: "one" }, b: { name: "B", in: "two" } }, groups: { one: { name: "One", ...one }, two: { name: "Two", ...two } } });
  const edits = Keep.edits(data({}, {}), data({ in: "two" }, {})), file = data({}, { in: "one" });
  assert.deepEqual(Change.join(file, edits), { data: file, clashes: [["groups", "one", "in"]], lost: [] });
  assert.deepEqual(Change.join(file, edits, true), { data: file, clashes: [], lost: [["groups", "one", "in"]] });
  const said = python(`
from engine.join import join
file, edits = json.load(sys.stdin)
print(json.dumps([[len(one.clashes), one.lost] for one in (join(file, edits, {}), join(file, edits, {}, "page"))]))`, { input: JSON.stringify([file, edits]) });
  assert.deepEqual(said, [[1, []], [0, ["groups > one > in, because the groups would stand in each other"]]]);
});

test("the browser remembers for this drawing, for every tab, and asks when the file has something else", () => {
  const shelf = new Map(), first = { parts: { a: "A", b: "B" } }, put = (data, id, name) => ({ ...data, parts: { ...data.parts, [id]: name } });
  Object.assign(global, { location: { href: "https://example.org/a.html#x" }, localStorage: { getItem: (key) => shelf.get(key) ?? null, setItem: (key, text) => shelf.set(key, text), removeItem: (key) => shelf.delete(key) } });
  try {
    assert.equal(Keep.recall(first), null);
    Keep.remember(Keep.edits(first, put(first, "a", "Mine")), first);
    assert.deepEqual(Keep.recall(first), { data: put(first, "a", "Mine"), clashes: [] });
    // Another tab knows nothing of it and keeps its own.
    const file = require.resolve("../../skills/sketchif/assets/keep.js"); delete require.cache[file]; const other = require(file); other.remember(other.edits(first, put(first, "b", "Other")), first);
    assert.deepEqual(Keep.recall(first).data, { parts: { a: "Mine", b: "Other" } });
    // The file has something else for the same box. Then people choose.
    assert.deepEqual(Keep.recall(put(first, "a", "Agent")).clashes, ["Agent"]);
    // A page without the editor takes no names, and another drawing takes nothing.
    assert.equal(Keep.recall(first, false), null);
    assert.equal(Keep.recall({ parts: { x: "X" } }), null);
    assert.equal(shelf.size, 1);
    // The file has all of it by now.
    assert.equal(Keep.recall({ parts: { a: "Mine", b: "Other" } }), null);
    assert.equal(shelf.size, 0);
  } finally { delete global.location; delete global.localStorage; }
});

test("only data that looks like ours comes out of the browser's memory", () => {
  const good = Keep.read(execFileSync("python3", ["-c", `import sys, json; sys.path.insert(0, sys.argv[1])\nprint('<script type="application/json" id="drawing">' + open(sys.argv[2], encoding="utf-8").read() + "</script>")`, path.dirname(SCRIPT), path.join(ROOT, "examples/kubernetes.json")], { encoding: "utf8" })).data;
  assert.ok(Keep.safe(good));
  const bad = [{ parts: { 'a"><img': "A" } }, { places: { etcd: ['0"/><script>', 1] } }, { links: { 'a"b > etcd': "x" } }, { look: { ...good.look, icons: { x: 'M0 0"/><script>' } } }, { look: { ...good.look, icons: { x: { copy: "javascript:1" } } } }, { look: { ...good.look, rider: { name: "x", path: '"><script>' } } }];
  for (const change of bad) assert.ok(!Keep.safe({ ...good, ...change }), JSON.stringify(change).slice(0, 80));
});
