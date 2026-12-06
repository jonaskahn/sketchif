// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const Guard = require("../../skills/sketchif/assets/guard.js");

const ROOT = path.join(__dirname, "../..");
const python = (code, input) => JSON.parse(execFileSync("python3", ["-B", "-c", `import json, sys\nsys.path[:0] = sys.argv[1:3]\n${code}`, path.join(ROOT, "skills/sketchif/scripts"), path.join(ROOT, "workshop")], { encoding: "utf8", input }));

test("both sides find the same secrets", () => {
  const key = ["sk", "live", "9aF3kQ7zLm2XvB8nR4tY6wPc"].join("_"), texts = ["Order service", "Đặt hàng", key, `eyJ${"abcdefgh"}.abcdefghij.x`, "postgres://app:hunter2@db/shop", "-----BEGIN PRIVATE KEY-----", "5bc04f2a9d3e4b5c6d7e8f90a1b2c3d4e5f60718", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "QWERT12345YUIOP67890", "internationalization2024", "Tr0ub4dor&3", "https://example.org/a/b"];
  const old = python("from tests.test_secrets import FINE, SECRET, with_fact\nprint(json.dumps([with_fact(*one) for one in (*FINE, *SECRET)]))");
  const datas = old.concat(texts.flatMap((text) => [{ title: text }, { parts: { a: { name: "A", facts: { "api key": [text, "app.yml:12"] } } } }, { parts: { a: { facts: { "db password": text } } } }, { look: { icon: text } }]));
  const found = python(`
from engine.secrets import secrets
print(json.dumps([[line.split(" looks like ")[0] for line in secrets(data)] for data in json.load(sys.stdin)]))`, JSON.stringify(datas));
  assert.ok(found.filter((one) => one.length).length > 15);
  datas.forEach((data, i) => assert.deepEqual(Guard.find(data).map((one) => one.path || "A name"), found[i], JSON.stringify(data)));
});
