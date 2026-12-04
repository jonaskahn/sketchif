/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * How wide a text will be, and where its lines break. The twin of `text.py`. A browser could measure
 * it, but the page has to give every box the same size as the script. */
const Text = (() => {
  "use strict";
  const WIDTHS = {
    "0.30": "Iijl", "0.35": " !',.:;`t", "0.40": "()/[]\\fr|", "0.50": "-{}", "0.60": '17J^_aceksvxyz"*', "0.65": "#$235689?FLZbdghnopqu",
    "0.70": "+04<=>EPST~", "0.80": "&ABCDGHKNOQRUVXY", "0.90": "mw", "1.00": "M%", "1.05": "@W",
  };
  const KNOWN = new Map(Object.entries(WIDTHS).flatMap(([wide, chars]) => [...chars].map((char) => [char, Number(wide)])));
  const USUAL = 0.8, WIDE = 1.05;
  // Every sign that Unicode calls wide (UAX 11). A browser doesn't say it, so the ranges stand here.
  const WIDE_ONES = "1100-115f 231a-231b 2329-232a 23e9-23ec 23f0 23f3 25fd-25fe 2614-2615 2648-2653 267f 2693 26a1 26aa-26ab 26bd-26be 26c4-26c5 26ce 26d4 26ea 26f2-26f3 26f5 26fa 26fd 2705 270a-270b 2728 274c 274e 2753-2755 2757 2795-2797 27b0 27bf 2b1b-2b1c 2b50 2b55 2e80-303e 3041-3247 3250-4dbf 4e00-a4c6 a960-a97c ac00-d7a3 f900-faff fe10-fe19 fe30-fe6b ff01-ff60 ffe0-ffe6 16fe0-1b2fb 1f004 1f0cf 1f18e 1f191-1f19a 1f200-1f320 1f32d-1f335 1f337-1f37c 1f37e-1f393 1f3a0-1f3ca 1f3cf-1f3d3 1f3e0-1f3f0 1f3f4 1f3f8-1f43e 1f440 1f442-1f4fc 1f4ff-1f53d 1f54b-1f54e 1f550-1f567 1f57a 1f595-1f596 1f5a4 1f5fb-1f64f 1f680-1f6c5 1f6cc 1f6d0-1f6d2 1f6d5-1f6df 1f6eb-1f6ec 1f6f4-1f6fc 1f7e0-1f7f0 1f90c-1f93a 1f93c-1f945 1f947-1f9ff 1fa70-1faf8 20000-3fffd"
    .split(" ").map((range) => range.split("-").map((code) => parseInt(code, 16)));
  // Where a line of Chinese or Japanese can end, and what never begins or ends one: see `text.py`.
  const EAST = /[\u3000-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff01-\uff9f]/;
  const CLOSES = new Set("、。，．・：；？！ー々ゝゞヽヾ〜～」』）】〉》〕］｝…‥”’,.!?:;)}%ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ"), OPENS = new Set("「『（【〈《〔［｛“‘({");
  const SPACE = /(?:[^\S\ufeff]|[\u001c-\u001f\u0085])+/;

  /** A sign that sits on the one before it, like an accent. The order of two such signs is fixed, and
   *  that gives one away: it changes its place with another one. */
  const LAST = "\u0345", sits = (char) => char === LAST || (LAST + char).normalize("NFD") !== LAST + char;
  function measured(char) {
    const code = char.codePointAt(0);
    if (code > 0x2ff && sits(char)) return 0;
    return WIDE_ONES.some(([low, high = low]) => code >= low && code <= high) ? WIDE : USUAL;
  }
  function em(char) {
    if (!KNOWN.has(char)) KNOWN.set(char, measured(char));
    return KNOWN.get(char);
  }

  /** The width of one line in pixels, for common sans-serif fonts in semibold. */
  function width(text, size) {
    let ems = 0;
    for (const char of text.normalize("NFD")) ems += em(char);
    return Math.round(ems * 100) / 100 * size;
  }

  /** One word in pieces that can stand in lines of their own. */
  function pieces(word) {
    const out = [];
    let before = "";
    for (const char of word) {
      const ends = before && (EAST.test(before) || EAST.test(char)) && !OPENS.has(before) && !CLOSES.has(char);
      if (ends || !out.length) out.push(char); else out[out.length - 1] += char;
      before = char;
    }
    return out;
  }

  /** Cut a text into lines that fit the limit. A very long word is cut too. */
  function wrap(text, size, limit) {
    const lines = [];
    let line = "";
    const add = (word, space) => {
      const longer = line ? line + space + word : word;
      if (line && width(longer, size) > limit) { lines.push(line); line = word; } else line = longer;
    };
    for (const whole of text.split(SPACE).filter(Boolean)) {
      let space = " ";
      for (const piece of pieces(whole)) {
        let word = [...piece];
        while (width(word.join(""), size) > limit) {
          let cut = word.length;
          while (cut > 1 && width(word.slice(0, cut).join(""), size) > limit) cut -= 1;
          add(word.slice(0, cut).join(""), space);
          word = word.slice(cut); space = " ";
        }
        if (word.length) add(word.join(""), space);
        space = "";
      }
    }
    return line ? [...lines, line] : lines.length ? lines : [""];
  }

  return { width, wrap };
})();
if (typeof module === "object") module.exports = Text;
