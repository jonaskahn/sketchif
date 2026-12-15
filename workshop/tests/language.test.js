// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const ASSETS = path.join(__dirname, "../../skills/sketchif/assets"), SCRIPTS = path.join(ASSETS, "../scripts");
global.Rules = require(path.join(ASSETS, "rules.js"));
const Lines = require(path.join(ASSETS, "lines.js"));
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
pick, texts = random.Random(5), ["", "a", "x" * 60, "Bestell-\\u00adwarte\\u00adschlange", "Das Erstattungs\\u00adsystem zahlt", "注文、在庫。「確認」", "\\u2068Shop API\\u2069 و\\u2068the Orders database\\u2069"]
signs = "注文データベースを確認する。、「」（）ー っゃ12 AB、API x-y"
texts += ["".join(pick.choice(signs) for _ in range(pick.randint(1, 60))) for _ in range(300)]
texts += [" ".join(pick.choice(("Shop", "API", "a", "supercalifragilistic", "を", "確認。")) for _ in range(9)) for _ in range(60)]
print(json.dumps([[t, room, wrap(t, 15, room)] for t in texts for room in (40, 95, 200)] + [{c: _em(c) for c in "-".join(texts)}]))`);
  const ems = said.pop(), wide = (line) => (Math.round([...line].reduce((sum, sign) => sum + ems[sign], 0) * 100) / 100) * 15;
  for (const [text, room, want] of said) {
    assert.deepEqual(Lines.wrap(text, room, wide), want, `${text} in ${room}`);
  }
  const real = "お客様が「注文番号」を送信すると、サービス（本番）が受け取ります。";
  for (let room = 4; room < 20; room += 1) for (const line of Lines.wrap(real, room, (one) => one.length)) assert.doesNotMatch(line, /^[、。」）ー]|[「（]$/);
  // A soft hyphen only shows where a word is cut, and never beside another one.
  assert.deepEqual(Lines.wrap("Bestell-\u00adwarte\u00adschlange", 15, (one) => one.length), ["Bestell-warte-", "schlange"].map((one) => one.replace("-w", "-\u00adw")));
  assert.deepEqual(Lines.wrap("Bestell-\u00adwarteschlange", 14, (one) => one.length), ["Bestell-", "warteschlange"]);
});
