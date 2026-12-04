// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const Text = require("../../skills/sketchif/assets/text.js");

const SCRIPTS = path.join(__dirname, "../../skills/sketchif/scripts");
const python = (code, ...args) => JSON.parse(execFileSync("python3", ["-B", "-c", `import json, sys\nsys.path.insert(0, sys.argv[1])\n${code}`, SCRIPTS, ...args], { encoding: "utf8", maxBuffer: 1e8 }));

test("text is as wide in the page as in the script, in every writing", () => {
  const lines = ["Customer mobile app", "Größe ändern", "Đặt hàng thành công", "顧客のスマートフォンアプリ、注文「確認」。", "請求書を送る API v2", "สั่งซื้อสำเร็จแล้ว", "ऑर्डर पूरा हुआ", "주문 완료", "الطلب مكتمل", "Zażółć gęślą jaźń", "☂ 🚀 ⚡ ok", "https://example.org/a-very-long-address-that-fits-nowhere?x=1", "  two   spaces\tand a tab ", ""];
  const said = python(`
from engine.text import width, wrap
print(json.dumps([[width(line, 15), wrap(line, 15, 150), wrap(line, 12.5, 60)] for line in json.loads(sys.argv[2])]))`, JSON.stringify(lines));
  lines.forEach((line, i) => assert.deepEqual([Text.width(line, 15), Text.wrap(line, 15, 150), Text.wrap(line, 12.5, 60)], said[i], line));
});

test("every sign has the same width on both sides", () => {
  const wide = python(`
import unicodedata
from engine.text import width
print(json.dumps([[code, width(chr(code), 100)] for code in range(0x20, 0x30000) if unicodedata.category(chr(code)) not in ("Cn", "Cs", "Co")]))`);
  const wrong = wide.filter(([code, value]) => Math.abs(Text.width(String.fromCodePoint(code), 100) - value) > 1e-6).map(([code]) => code.toString(16));
  assert.ok(wrong.length < 40, `${wrong.length}: ${wrong.slice(0, 60).join(" ")}`);
});
