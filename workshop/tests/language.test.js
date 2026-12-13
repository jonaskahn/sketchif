// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const SCRIPTS = path.join(__dirname, "../../skills/sketchif/scripts");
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
