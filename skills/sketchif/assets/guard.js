/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Find secrets before they get into a drawing, because people send drawings around. The twin of
 * `secrets.py`. It says where a secret is and never repeats it. */
const Guard = (() => {
  "use strict";
  const SHAPES = [
    ["key", /-----BEGIN [A-Z ]*PRIVATE KEY/], ["signed", /(?:^|[^\p{L}\p{N}_])eyJ[\p{L}\p{N}_-]{8,}\.[\p{L}\p{N}_-]{8,}\./u],
    ["address", /(?:^|[^\p{L}\p{N}_])[a-z][a-z0-9+.-]*:\/\/[^\s/:@]*:[^\s/@]+@/iu],
  ];
  const NAME = /(?:^|[^\p{L}\p{N}_])(pass(word|wd|phrase|code)?|secret|(api|access) ?key|token|pin)(?![\p{L}\p{N}_])/iu;
  const PIECE = /[A-Za-z0-9+=]{16,}/g, MIXED = 3.4, SKIPPED = ["places", "sizes", "look", "looks", "checked"];

  /** Every place that looks like a secret: [{ path, what }]. An icon's own data is never one. */
  function find(data) {
    const found = new Map();
    const walk = (value, path) => {
      if (Array.isArray(value)) value.forEach((inner, i) => walk(inner, i && path.at(-2) === "facts" ? [] : path));   // a fact, and then its source
      else if (value && typeof value === "object") for (const [key, inner] of Object.entries(value)) { walk(key, path); walk(inner, [...path, key]); }
      else if (typeof value === "string") {
        const what = kind(path, value), one = { path: path.join(" > "), what };
        if (what) found.set(`${one.path} ${what}`, one);
      }
    };
    walk(Object.fromEntries(Object.entries(data).filter(([key]) => !SKIPPED.includes(key))), []);
    return [...found.values()];
  }

  function kind(path, text) {
    const shape = SHAPES.find(([, form]) => form.test(text));
    if (shape) return shape[0];
    if ((text.match(PIECE) || []).some(random)) return "random";
    const named = path.slice(0, -1).includes("facts") && NAME.test(path.at(-1).replace(/[_-]/g, " "));
    return named && /^(?=.*\d)(?=.*[A-Za-z])\S{8,}$/.test(text) ? "named" : "";
  }

  /** True for a long word that nobody would write: letters and digits mixed without a plan. A commit
   *  and a checksum look the same in every tool, so plain hex words are fine. */
  function random(word) {
    if (/^(?:[0-9a-f]+|[0-9A-F]+|\d+|[A-Za-z+=]+)$/.test(word)) return false;
    const counts = new Map(), digit = (char) => /\d/.test(char), letter = (char) => /[A-Za-z]/.test(char), chars = [...word];
    for (const char of chars) counts.set(char, (counts.get(char) || 0) + 1);
    const switches = chars.filter((char, i) => i && ((digit(char) && letter(chars[i - 1])) || (letter(char) && digit(chars[i - 1])))).length;
    const mixed = -[...counts.values()].reduce((sum, n) => sum + n / word.length * Math.log2(n / word.length), 0);
    return mixed >= MIXED && (switches > 2 || (/[A-Z]/.test(word) && !/[a-z]/.test(word)));
  }

  return { find };
})();
if (typeof module === "object") module.exports = Guard;
