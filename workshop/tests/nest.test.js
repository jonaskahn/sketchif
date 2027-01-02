// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
global.Rules = require("../../skills/sketchif/assets/rules.js");
global.Runs = require("../../skills/sketchif/assets/runs.js");
const Nest = require("../../skills/sketchif/assets/nest.js");

const SCRIPT = path.join(__dirname, "../../skills/sketchif/scripts/sketchif.py");
const DATA = process.env.DATA || path.join(__dirname, "../../examples/kubernetes.json");
const kube = JSON.parse(fs.readFileSync(DATA, "utf8"));
const main = (places, at = "") => places.get(at).runs.values().next().value;
const ask = (data, off, at = "") => { const places = Nest.open(data); return Nest.walk(places, at, main(places, at), new Set(off)); };

test("the places are paths, and one drawing can be used twice", () => {
  assert.deepEqual([...Nest.open(kube).keys()], ["", "sched", "sched/filter", "k1", "k2"]);
});

test("a stop two levels down stops the big run, and it says where", () => {
  const out = ask(kube, ["sched/filter/good"]);
  assert.equal(out.result, "stops"); assert.equal(out.end, 5);
  assert.equal(out.say, "no node fits, so the Pod waits");
  assert.deepEqual(Nest.bottom(out).map(({ place, end }) => [place.path, end]), [["sched", 1], ["sched/filter", 4]]);
});

test("going on inside is going on outside, and it isn't the same as nothing changed", () => {
  const out = ask(kube, ["sched/score"]);
  assert.equal(out.result, "works differently"); assert.equal(out.end, null); assert.equal(out.skipped.size, 0);
  assert.equal(ask(kube, []).result, "works");
});

test("what nobody knows inside stays unknown outside", () => {
  const out = ask(kube, ["sched/reserve"]);
  assert.equal(out.result, "not known"); assert.equal(out.missing, "reserve"); assert.equal(out.end, 5);
});

test("one of the two kubelets breaks, and the other one still does its work", () => {
  const out = ask(kube, ["k1/reg"]), { steps } = main(Nest.open(kube));
  assert.equal(out.result, "works differently");
  const left = [...out.skipped.keys()].map((i) => steps[i].number);
  assert.deepEqual(left, ["9a", "10a", "11a"]);   // it got its Pod, and then nothing more came
  assert.deepEqual([...ask(kube, ["k1/reg", "k2/reg"]).skipped.keys()].map((i) => steps[i].number), ["9a", "9b", "10a", "10b", "11a", "11b"]);
});

test("the outer box is off: its inside sleeps, and the big run asks only the big data", () => {
  const places = Nest.open(kube), out = ask(kube, ["sched"]);
  assert.equal(out.result, "stops"); assert.equal(out.end, 4); assert.equal(out.say, "the Pods wait without a node");
  assert.equal(Nest.asleep(places, "sched/filter", new Set(["sched"])).path, "sched");
  assert.equal(Nest.asleep(places, "k1", new Set(["sched"])), null);
});

test("an arrow needs its door", () => {
  assert.equal(ask(kube, ["sched/queue"]).end, 4);   // "new Pods" comes in at the queue
  assert.deepEqual([...ask(kube, ["k1/agent"]).skipped.keys()][0], 7);   // so the kubelet never gets its Pod
});

test("a step without a time takes as long as the steps inside", () => {
  const step = main(Nest.open(kube)).steps[5];
  assert.ok(step.summed); assert.equal(step.ms, 1 + 6 + 1 + 6 + 1 + 1 + 15);
});

test("the page and the script agree on every part, at every place", () => {
  const places = Nest.open(kube), file = path.join(__dirname, "../../examples/kubernetes.json");
  for (const place of places.values()) for (const id of place.parts.keys()) {
    const whole = Nest.under(place.path, id), said = execFileSync("python3", ["-B", SCRIPT, "without", file, whole], { encoding: "utf8" }).split("\n");
    for (const { path: at, name, runs } of Nest.trail(places, place.path)) for (const run of runs.values()) {
      const line = said.find((one) => one.startsWith(at ? `Inside ${name}` : run.name) && one.includes(`${run.name}: `));
      const out = Nest.walk(places, at, run, new Set([whole])), slept = Nest.asleep(places, at, new Set([whole]));
      const end = slept || out.end === null ? "" : ` at step ${run.steps[out.end].number}${Nest.bottom(out).map((one) => `, in ${one.place.name} at step ${one.place.runs.get(one.run).steps[one.end].number}`).join("")}`;
      assert.ok(line.includes(`: ${slept ? "stops" : out.result}${end}`), `${whole}: ${line}`);
    }
  }
});

test("a flight goes over the drawing that holds both places", () => {
  assert.equal(Nest.shared("a/b/c", "a/b/d/e"), "a/b");
  assert.equal(Nest.shared("a/b/c", ""), "");
  assert.equal(Nest.shared("a", "a/b/c"), "a");
  assert.equal(Nest.shared("ab/c", "a/c"), "");   // a part of an id is no place
});

test("the box that leads down to a place, over any number of drawings", () => {
  assert.deepEqual(["", "a", "a/b"].map((at) => Nest.below(at, "a/b/c")), ["a", "b", "c"]);
});

/** A shop: its payment holds a check, and the check holds a score. */
const PAID = {
  parts: { app: "App", pay: { name: "Payment", inside: "pay" }, mail: "Mail" },
  links: { "app > pay": { name: "order", answer: "paid", enters: "desk" }, "pay > mail": { name: "receipt", leaves: "check" } },
  inner: {
    pay: { parts: { desk: "Desk", check: { name: "Check", inside: "check" } }, links: { "desk > check": { name: "look", enters: "gate" } }, runs: { r: { steps: [{ on: "desk > check", say: "One." }] } } },
    check: { parts: { gate: "Gate", score: "Score" }, links: { "gate > score": "file" }, runs: { r: { steps: [{ on: "gate > score", say: "Two." }] } } },
  },
};

test("a tag names the part beside the box, and the one that reaches it from further out", () => {
  const places = Nest.open(PAID), tags = (path) => Nest.doors(places, path);
  assert.deepEqual(tags(""), []);
  assert.deepEqual(tags("pay").map(({ door, other, beyond }) => [door, other, beyond]), [["desk", "App", null], ["check", "Mail", null]]);
  assert.deepEqual([tags("pay")[0].in, tags("pay")[0].out, tags("pay")[1].in], [true, true, false]);   // the app waits for its answer
  // Mail is two levels out. Its arrow begins at the very box that holds this drawing, so it goes on inside.
  assert.deepEqual(tags("pay/check"), [{ door: "gate", other: "Desk", beyond: "App", in: true, out: false }, { door: "score", other: "Mail", beyond: null, in: false, out: true }]);
});

test("two senders from further out are too many for one tag", () => {
  const data = structuredClone(PAID);
  data.parts.web = "Web"; data.links["web > pay"] = { name: "order", enters: "desk" };
  assert.equal(Nest.doors(Nest.open(data), "pay/check")[0].beyond, null);
});

/* ---------- the same system, once nested and once flat, has to give the same answer ---------- */

/** Small numbers that look random and are the same every time. */
const dice = (seed) => () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };

function madeUp(seed) {
  const next = dice(seed + 1), pick = (list) => list[Math.floor(next() * list.length)];
  const level = (depth, name) => {
    const size = 3 + Math.floor(next() * 3), ids = Array.from({ length: size }, (_, i) => `${name}${i}`), parts = {}, links = {}, steps = [], inner = {};
    ids.forEach((id) => { parts[id] = { name: id }; });
    for (let i = 0; i + 1 < size; i += 1) {
      const key = `${ids[i]} > ${ids[i + 1]}`, without = {};
      links[key] = "x";
      for (const id of [ids[i], ids[i + 1]]) if (next() < 0.75) without[id] = pick(["stop: a", "go on: b", "go on: c"]);
      steps.push({ on: key, say: "One.", without });
      if (depth < 2 && next() < 0.6) {
        const holds = `${ids[i + 1]}in`, small = level(depth + 1, `${ids[i + 1]}x`);
        parts[ids[i + 1]].inside = holds;
        Object.assign(inner, small.inner, { [holds]: { parts: small.parts, links: small.links, runs: small.runs } });
        steps.push({ on: ids[i + 1], say: "Two.", run: "r" });   // the big step itself says nothing, so the inside decides
      }
    }
    return { parts, links, inner, runs: { r: { steps } } };
  };
  return level(0, "p");
}
/** Every small run written out in the place of its step. */
function flatOf(data) {
  const parts = {}, links = {}, whole = (at, id) => (at ? `${at}/${id}` : id);
  const steps = (drawing, at) => {
    for (const id of Object.keys(drawing.parts)) parts[whole(at, id)] = id;
    for (const key of Object.keys(drawing.links)) links[key.split(" > ").map((id) => whole(at, id)).join(" > ")] = "x";
    return drawing.runs.r.steps.flatMap((step) => {
      const holds = !step.on.includes(" ") && drawing.parts[step.on].inside;
      if (holds) return steps(data.inner[holds], whole(at, step.on));
      return [{ ...step, on: step.on.split(" > ").map((id) => whole(at, id)).join(" > "), without: Object.fromEntries(Object.entries(step.without).map(([id, text]) => [whole(at, id), text])) }];
    });
  };
  const all = steps(data, "");
  return { parts, links, runs: { r: { steps: all } } };
}

test("nested and flat agree, for each part and for pairs, in made-up systems", () => {
  let asked = 0, deep = 0;
  const seen = {};
  for (let seed = 0; seed < Number(process.env.SYSTEMS || 300); seed += 1) {
    const data = madeUp(seed), places = Nest.open(data), flat = Runs.open(flatOf(data)), run = main(places), long = flat.runs.get("r");
    const ids = [...flat.parts.keys()], first = new Set([...places.values()].slice(1).map((place) => Nest.under(place.path, place.runs.get("r").steps[0].needs[0])));
    // The part that begins a small run is the door. Flat, nobody begins anything there, so the words differ.
    const holds = new Set([...places.keys()]), plain = ids.filter((id) => !first.has(id) && !holds.has(id));
    const next = dice(seed + 7), pairs = Array.from({ length: 4 }, () => [plain[Math.floor(next() * plain.length)], plain[Math.floor(next() * plain.length)]]);
    for (const off of [...plain.map((id) => [id]), ...pairs]) {
      const a = Nest.walk(places, "", run, new Set(off)), b = Runs.walk(long, new Set(off));
      assert.equal(a.result, b.result, `${seed}: ${off}`);
      if (a.result === "stops") assert.equal(a.say, b.say, `${seed}: ${off}`);
      asked += 1; seen[a.result] = (seen[a.result] || 0) + 1;
      if (off.some((id) => id.split("/").length === 3)) deep += 1;
    }
  }
  assert.ok(deep > 100);
  if (process.env.TELL) console.log({ asked, deep, ...seen });
});
