/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Break a text into lines, as `text.py` does it. The page needs this for words that it writes itself,
 * because it knows the real width of the reader's font. Chinese and Japanese have no spaces, so there
 * a line can end after nearly every sign, and `rules.js` has the exceptions. */
const Lines = (() => {
  "use strict";
  const { closes, opens } = Rules.breaks, EAST = new RegExp(`[${Rules.breaks.east}]`), FIRST = "\u2068", LAST = "\u2069", GOES_ON = "\u200f", SOFT = "\u00ad";

  /** Every piece that stays in one line, and what stands before it: [words, a space or nothing]. */
  function pieces(text) {
    return text.split(/\s+/).filter(Boolean).flatMap((whole) => {
      const signs = [...whole], out = [["", " "]];
      signs.forEach((sign, n) => {
        const before = signs[n - 1], ends = n && (EAST.test(before) || EAST.test(sign)) && !opens.includes(before) && !closes.includes(sign);
        if (ends) out.push([sign, ""]); else out.at(-1)[0] += sign;
      });
      return out;
    });
  }
  /** Some pieces as one text again. */
  const joined = (some) => some.map(([words, space]) => space + words).join("").trim();

  /** The first piece of a word, with a hyphen that people see. */
  const ended = (piece) => `${piece.replace(/[-\u00ad]+$/, "")}-`;

  /** Lines that fit into this room. `wide` measures one. A very long word is cut too, at a soft hyphen when it has one. */
  function wrap(text, room, wide) {
    const lines = [""];
    const put = (word, space) => {
      const longer = `${lines.at(-1)}${space}${word}`.trim();
      if (lines.at(-1) && wide(longer) > room) lines.push(word); else lines[lines.length - 1] = longer;
    };
    for (let [word, space] of pieces(text)) {
      while (word && wide(word) > room) {
        const signs = [...word], start = (n) => signs.slice(0, n).join("");
        let cut = signs.length;
        while (cut && (signs[cut - 1] !== SOFT || wide(ended(start(cut))) > room)) cut -= 1;
        if (cut) put(ended(start(cut)), space);
        else { cut = signs.length; while (cut > 1 && wide(start(cut)) > room) cut -= 1; put(start(cut), space); }
        word = signs.slice(cut).join(""); space = " ";
      }
      if (word) put(word, space);
    }
    return closed(lines, say.whole(text) !== text);
  }
  /** Words that go their own way in a sentence can lie in two lines. Each line then has both invisible signs.
   *  And a line that begins with such words still belongs to its sentence, if the sentence isn't one of its `own` way. */
  function closed(lines, own) {
    let inside = 0;
    return lines.map((line) => {
      const start = FIRST.repeat(inside);
      inside = Math.max(0, inside + line.split(FIRST).length - line.split(LAST).length);
      const now = `${start}${line}${LAST.repeat(inside)}`;
      return own || say.whole(now) === now ? now : `${GOES_ON}${now}`;
    });
  }

  return { pieces, joined, wrap };
})();
if (typeof module === "object") module.exports = Lines;
