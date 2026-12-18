// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const ASSETS = path.join(__dirname, "../../skills/sketchif/assets"), SCRIPTS = path.join(ASSETS, "../scripts");
global.Rules = require(path.join(ASSETS, "rules.js"));
global.say = require(path.join(ASSETS, "words.js"));
const Lines = require(path.join(ASSETS, "lines.js")), Mirror = require(path.join(ASSETS, "mirror.js")), Runs = require(path.join(ASSETS, "runs.js"));
const python = (code) => JSON.parse(execFileSync("python3", ["-c", `import json,sys\nsys.path.insert(0, sys.argv[1])\nsys.dont_write_bytecode = True\n${code}`, SCRIPTS], { encoding: "utf8", maxBuffer: 1e8 }));
const LANGUAGES = ["en", "vi", "de", "ja", "ar"];

test("the script chooses the form after a number as the browser does", () => {
  const said = python(`from engine.words import plural, speaking
out = {}
for name in ${JSON.stringify(LANGUAGES)}:
    with speaking(name):
        out[name] = [plural(n / 2) for n in range(700)]
print(json.dumps(out))`);
  for (const name of LANGUAGES) {
    const rules = new Intl.PluralRules(name);
    said[name].forEach((form, n) => assert.equal(form, rules.select(n / 2), `${name} ${n / 2}`));
  }
});

test("the page breaks lines where the script breaks them, and no line begins with a wrong sign", () => {
  const said = python(`import random
from engine.text import _em, width, wrap
from engine.words import speaking
pick, texts = random.Random(5), ["", "a", "x" * 60, "Bestell-\\u00adwarte\\u00adschlange", "Das Erstattungs\\u00adsystem zahlt", "注文、在庫。「確認」", "\\u2068Shop API\\u2069 و\\u2068the Orders database\\u2069"]
signs = "注文データベースを確認する。、「」（）ー っゃ12 AB、API x-y"
texts += ["".join(pick.choice(signs) for _ in range(pick.randint(1, 60))) for _ in range(300)]
texts += [" ".join(pick.choice(("Shop", "API", "a", "supercalifragilistic", "を", "確認。")) for _ in range(9)) for _ in range(60)]
texts += [" ".join(pick.choice(("طلب", "المتجر", "API", "PayWay.", "(v2)", "\u2068Shop API\u2069", "16", "و")) for _ in range(9)) for _ in range(60)]
out = []
for name in ("en", "ar"):
    with speaking(name):
        out.append([[t, room, wrap(t, 15, room)] for t in texts for room in (40, 95, 200)] + [{c: _em(c) for c in "-\u200f".join(texts)}])
print(json.dumps(out))`);
  for (const [n, name] of ["en", "ar"].entries()) speaking(name, () => {
    const ems = said[n].pop(), wide = (line) => (Math.round([...line].reduce((sum, sign) => sum + ems[sign], 0) * 100) / 100) * 15;
    for (const [text, room, want] of said[n]) assert.deepEqual(Lines.wrap(text, room, wide), want, `${text} in ${room}`);
  });
  const real = "お客様が「注文番号」を送信すると、サービス（本番）が受け取ります。";
  for (let room = 4; room < 20; room += 1) for (const line of Lines.wrap(real, room, (one) => one.length)) assert.doesNotMatch(line, /^[、。」）ー]|[「（]$/);
  // The end of a verb is never alone in the last line.
  assert.deepEqual(Lines.wrap("案件を記録します。", 7, (one) => one.length), ["案件を記録し", "ます。"]);
  // In a sentence from right to left, a line that begins with a Latin name still keeps its full stop at the left.
  speaking("ar", () => assert.deepEqual(Lines.wrap("تطلب الواجهة المبلغ من PayWay.", 12, (one) => one.length), ["تطلب الواجهة", "المبلغ من", "\u200fPayWay."]));
  // A soft hyphen only shows where a word is cut, and never beside another one.
  assert.deepEqual(Lines.wrap("Bestell-\u00adwarte\u00adschlange", 15, (one) => one.length), ["Bestell-warte-", "schlange"].map((one) => one.replace("-w", "-\u00adw")));
  assert.deepEqual(Lines.wrap("Bestell-\u00adwarteschlange", 14, (one) => one.length), ["Bestell-", "warteschlange"]);
});

/** The words of a page in one language, as the page has them. */
const spoken = Object.fromEntries(LANGUAGES.map((name) => {
  const text = python(`from engine.words import speaking
from formats.page import _script
with speaking("${name}"):
    print(json.dumps(_script("words")))`), one = { exports: {} };
  new Function("module", "Rules", text)(one, name === "en" ? Rules : { ...Rules, says: {} });
  return [name, one.exports];
}));
/** Do something while the page speaks this language. */
function speaking(name, action) {
  const before = global.say;
  global.say = spoken[name];
  try { return action(); } finally { global.say = before; }
}

test("times, dates and big numbers are the same in a picture and on the page", () => {
  const spans = ["1 ms", "40 ms", "1 s", "2 s", "1.5 s", "3 min", "11 min", "2 h", "11 h", "1 day", "2 days", "3 days", "1 week", "2 months", "5 years"], big = [7, 999, 6444, 1234567];
  const said = python(`from engine.runs import say_time
from engine.words import grouped, say, speaking
out = {}
for name in ${JSON.stringify(LANGUAGES)}:
    with speaking(name):
        out[name] = [[say_time(one) for one in ${JSON.stringify(spans.map(Runs.timeOf))}], [grouped(n) for n in ${JSON.stringify(big)}]]
print(json.dumps(out))`);
  for (const name of LANGUAGES) speaking(name, () => {
    assert.deepEqual([spans.map((one) => Runs.sayTime(Runs.timeOf(one))), big.map(spoken[name].grouped)], said[name], name);
    for (const one of spans) assert.equal(Runs.timeOf(Runs.typedTime(Runs.sayTime(Runs.timeOf(one))).join(" ")), Runs.timeOf(one), `${name}: people can type ${one} as they read it`);
    assert.deepEqual(Runs.typedTime(" 2 Days "), ["2", "day"], name);
  });
  const typed = { en: ["1,8 s", "1.8", "s"], vi: ["3 NGÀY", "3", "day"], de: ["2 Wochen", "2", "week"], ja: ["２時間", "2", "h"], ar: ["٣ أيام", "3", "day"] };
  for (const [name, [text, ...want]] of Object.entries(typed)) speaking(name, () => assert.deepEqual(Runs.typedTime(text), want));
  speaking("en", () => assert.deepEqual([Runs.typedTime("7"), Runs.typedTime("soon"), Runs.typedTime("3 apples")], [["7"], null, null]));
});

/** Just enough of a page to turn a picture: a tree of nodes from the text of an SVG. */
function parsed(text) {
  const root = { childNodes: [] }, open = [root];
  for (const [, end, name, values, alone, words] of text.matchAll(/<(\/?)([\w:]+)((?:\s+[\w:-]+="[^"]*")*)\s*(\/?)>|([^<>]+)/g)) {
    if (words !== undefined) { open.at(-1).childNodes.push({ nodeType: 3, data: words }); continue; }
    if (end) { open.pop(); continue; }
    const own = new Map([...values.matchAll(/([\w:-]+)="([^"]*)"/g)].map(([, key, value]) => [key, value.replaceAll("&quot;", '"')]));
    const node = {
      nodeType: 1, localName: name, own, childNodes: [], dataset: { full: own.get("data-full") || own.get("viewBox") },
      getAttribute: (key) => own.get(key) ?? null, setAttribute: (key, value) => own.set(key, String(value)), removeAttribute: (key) => own.delete(key),
    };
    open.at(-1).childNodes.push(node);
    if (!alone) open.push(node);
  }
  return root.childNodes[0];
}
/** Every shape and every line of words, one after the other. Numbers are rounded. */
const flatly = (node) => (node.nodeType === 3 ? [node.data] : [[node.localName, ...[...node.own].filter(([key]) => key !== "direction").sort().map(([key, value]) => `${key}=${value.replace(/-?\d+\.\d+/g, (n) => String(Number(Number(n).toFixed(1)) || 0))}`)].join(" "), ...node.childNodes.flatMap(flatly)]);

test("the page turns a picture as the script does, and back", () => {
  const pictures = python(`from pathlib import Path
from engine.compose import compose
from engine.look import full_look
from engine.mirror import mirrored
from engine.model import build
from engine.paint import paint
from engine.views import VIEWS, things
from engine.words import speaking
root, out = Path(${JSON.stringify(path.join(__dirname, ".."))}), []
look = json.loads((root / "tests/look.json").read_text("utf-8"))
for name in ("small/shop", "drawings/library", "drawings/bank"):
    drawing = build({**json.loads((root / f"tests/{name}.json").read_text("utf-8")), "look": look})
    own = full_look(drawing.look, drawing.groups)
    svgs = [paint(drawing, compose(drawing), own)]
    svgs += [view.paint(drawing, one, own) for key, view in VIEWS.items() for one in things(drawing, key).values()]
    with speaking("ar"):
        out += [[svg, mirrored(svg)] for svg in svgs]
print(json.dumps(out))`);
  assert.ok(pictures.length > 5);
  speaking("ar", () => {
    for (const [plain, want] of pictures) {
      const svg = parsed(plain), before = flatly(parsed(plain)), wanted = parsed(want);
      Mirror.there(svg);
      assert.deepEqual(flatly(svg), flatly(wanted));
      Mirror.back(svg);
      assert.deepEqual(flatly(svg), before);
    }
  });
});
