/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * A look is data. This file checks it, works out the colours that follow, and fits it to a place. */
const Skin = (() => {
  "use strict";
  const HEX = /^#[0-9a-f]{6}$/i, PATH = /^[MmLlHhVvCcSsQqTtAaZz0-9\s,.eE+-]+$/, FONT = /^[\w\s,'-]+$/;
  const COLOURS = ["page", "zone", "box", "ink", "quiet", "line", "rim", "signal"];
  const RULES = [["ink", "page", 4.5], ["ink", "box", 4.5], ["ink", "zone", 4.5], ["quiet", "page", 4.5], ["quiet", "box", 4.5],
    ["quiet", "zone", 4.5], ["line", "page", 3]];
  const SIX = [0, 1, 2, 3, 4, 5], INKS = [...COLOURS, "tile0", "tile1", "tile2", ...["fill", "zone"].flatMap((name) => SIX.map((n) => name + n))];
  /** The words that a field may have, as in `look.py`. */
  const CHOICES = {
    colour: ["role", "group", "part"], logos: ["real", "none"], shape: ["round", "cut", "leaf", "scoop", "pill"],
    edge: ["line", "double", "block", "none", "shadow", "corners", "hand", "offset", "under"],
    side: ["solid", "soft", "open", "badge", "plain", "none"], ground: ["fill", "line", "dash", "none"],
    run: ["line", "rail"], number: ["round", "square"], bar: ["page", "ink"],
  };
  const RANGES = { corner: [0, 28], line: [0, 4], pace: [200, 1500], bend: [0, 24], head: [0.6, 1.2] };

  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const mix = (one, two, part) => "#" + rgb(one).map((a, i) => Math.round(a + (rgb(two)[i] - a) * part).toString(16).padStart(2, "0")).join("").toUpperCase();
  const bright = (hex) => rgb(hex).map((c) => c / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((sum, c, i) => sum + c * [0.2126, 0.7152, 0.0722][i], 0);
  const contrast = (one, two) => {
    const [dark, light] = [bright(one), bright(two)].sort((a, b) => a - b);
    return (light + 0.05) / (dark + 0.05);
  };

  /** Why this look can't be used, in plain words. An empty list means that it's fine. */
  function problems(look) {
    const found = [];
    for (const time of ["day", "night"]) {
      const c = look?.[time] || {};
      const bad = COLOURS.filter((name) => !HEX.test(c[name] ?? ""));
      bad.forEach((name) => found.push(`${time}: "${name}" must look like #1A2B3C.`));
      if (bad.length) continue;
      for (const [front, back, least] of RULES) {
        if (back === "box" && look.fills?.length) continue;
        const now = contrast(c[front], c[back]);
        if (now < least) found.push(`${time}: ${front} on ${back} has contrast ${now.toFixed(1)}. It needs ${least}.`);
      }
    }
    for (const [name, [low, top]] of Object.entries(RANGES)) {
      if (typeof look?.[name] !== "number" || look[name] < low || look[name] > top) found.push(`"${name}" must be a number from ${low} to ${top}.`);
    }
    for (const [name, words] of Object.entries(CHOICES)) {
      if (!words.includes(look?.[name])) found.push(`"${name}" is ${words.map((word) => `"${word}"`).join(" or ")}.`);
    }
    if (look?.shape !== "round" && ["solid", "soft", "open"].includes(look?.side)) found.push('A "shape" needs "side": "badge", "plain" or "none".');
    const { size = 26, weight = 700, names = "text" } = look?.font || {};
    if (!(size >= 20 && size <= 60)) found.push('The "size" of the title must be a number from 20 to 60.');
    if (!(weight >= 300 && weight <= 900)) found.push('The "weight" of the font must be a number from 300 to 900.');
    if (!["text", "title"].includes(names)) found.push('"names" of the font is "text" or "title".');
    for (const name of ["title", "text"]) if (!FONT.test(look?.font?.[name] ?? "")) found.push(`The font for "${name}" may only hold names, commas and single quotes.`);
    const shapes = Array.isArray(look?.sign) ? look.sign : [];
    if (typeof look?.sign?.icon === "string") { /* a logo of the drawing */ } else if (!shapes.length || shapes.length > 6 || shapes.some((one) => !INKS.includes(one?.[0]))) found.push(`"sign" needs one to six shapes, each [colour, path]. Colours: ${INKS.join(", ")}.`);
    const paths = [["paper", look?.paper?.path, look?.paper], ["rider", look?.rider?.path, true], ...shapes.map((one) => ["sign", one?.[1], true])];
    for (const [name, path, asked] of paths) {
      if (asked && (typeof path !== "string" || !PATH.test(path) || path.length > 1500)) found.push(`"${name}" must be one plain SVG path with fewer than 1500 characters.`);
    }
    for (const name of ["groups", "fills", "zones"]) if (!Array.isArray(look?.[name]) || look[name].some((one) => !HEX.test(one))) found.push(`Every colour in "${name}" must look like #1A2B3C.`);
    if (look?.paper && !(look.paper.size >= 8 && look.paper.size <= 200)) found.push('"paper" needs a "size" from 8 to 200.');
    if (look?.paper && !(look.paper.strong > 0 && look.paper.strong <= 0.2)) found.push('"strong" of the paper goes up to 0.2, so that words stay clear.');
    return found;
  }

  /** All colours for one time of the day, with those that follow from the eight. */
  function colours(look, time, count) {
    const c = { ...look[time] }, weak = (back) => Math.min(contrast(c.ink, back), contrast(c.quiet, back)) < 4.5;
    c.pale = mix(c.page, c.ink, 0.12);
    c.on = contrast(c.page, c.signal) >= contrast(c.ink, c.signal) ? c.page : c.ink;
    c.alarm = contrast(c.signal, c.box) >= 4.5 ? c.signal : c.ink;
    c.soft = soft(c, c.line);
    // The buttons and panels of the page. A dark page can have light boxes, and then white words
    // would stand on them.
    c.board = [c.box, mix(c.page, c.ink, 0.08)].find((back) => !weak(back)) || c.page;
    // A bright signal gets a dark edge. So every hue is free, and people still see the run.
    c.case = contrast(c.signal, c.page) >= 3 ? "" : c.ink;
    c.tip = c.case || c.signal;
    c.paper = mix(c.page, c.ink, look.paper?.strong ?? 0);
    for (let n = 0; n < count; n += 1) {
      const own = look.groups[n % look.groups.length];
      c[`zone${n}`] = own ? mix(c.page, own, time === "day" ? 0.13 : 0.24) : c.zone;
      c[`tile${n}`] = own ? readable(own, c.page) : c.ink;
      c[`soft${n}`] = own ? soft(c, own) : c.soft;
      // A group may not make its own words weak, so the tint gives way.
      for (let part = 0.2; own && weak(c[`zone${n}`]) && part <= 1; part += 0.2) c[`zone${n}`] = mix(c[`zone${n}`], c.page, part);
      if (look.zones.length) c[`zone${n}`] = look.zones[n % look.zones.length];
    }
    look.fills.forEach((fill, n) => {
      const word = wordsOn(fill, c), hush = mix(word, fill, 0.2);
      Object.assign(c, { [`fill${n}`]: fill, [`word${n}`]: word, [`hush${n}`]: contrast(hush, fill) >= 4.5 ? hush : word });
    });
    // What only the page needs: the ground of each lane, and the words on the grounds.
    c.say = look.zones.length ? wordsOn(c.page, c) : c.ink;
    for (const n of SIX) {
      c[`lane${n}`] = look.zones[n % look.zones.length] || c.zone;
      c[`say${n}`] = look.zones.length ? wordsOn(c[`lane${n}`], c) : c.ink;
    }
    return c;
  }

  /** The colour of the words on a strong colour: the first one that people read with ease. */
  function wordsOn(ground, c) {
    const ways = [c.ink, c.page, mix(c.page, "#000000", 0.72), "#FFFFFF", "#000000"];
    return ways.find((one) => contrast(one, ground) >= 5.5) || ways.reduce((best, one) => (contrast(one, ground) > contrast(best, ground) ? one : best));
  }
  /** A pale side. Words can stand on it too, because a store is that colour as a whole. */
  function soft(c, own) {
    for (let step = 0; step < 8; step += 1) {
      const now = mix(c.box, own, Math.max(0, 0.24 - step / 33));
      if (Math.min(contrast(c.ink, now), contrast(c.quiet, now)) >= 4.5) return now;
    }
    return c.box;
  }

  /** The same hue, dark or light enough for words in the colour of the page. */
  function readable(colour, page) {
    const end = bright(page) > 0.3 ? "#000000" : "#FFFFFF";
    let now = colour;
    for (let part = 0; part < 1 && contrast(now, page) < 6.4; part += 0.05) now = mix(colour, end, part);
    return now;
  }

  /** One colour is new. The others follow it where people couldn't read them any more. Returns the
   *  whole set and the names of the colours that had to change. */
  function steady(look, time, changes) {
    const c = { ...look[time], ...changes }, own = Object.keys(changes), changed = new Set(), filled = look.fills.length > 0;
    const put = (name, value) => { if (c[name] !== value && !own.includes(name)) { c[name] = value; changed.add(name); } };
    const end = contrast(c.page, "#000000") > contrast(c.page, "#FFFFFF") ? "#000000" : "#FFFFFF";
    const until = (one, backs, least) => {
      for (let part = 0; part <= 1; part += 0.05) { const now = mix(one, end, part); if (backs.every((back) => contrast(now, back) >= least)) return now; }
      return null;
    };
    if (own.includes("page")) { put("zone", mix(c.page, c.ink, 0.06)); put("rim", mix(c.page, end, 0.35)); }
    // A box that is light on a dark page leaves no colour for the words, so the box follows.
    if (!filled && !until(end, [c.box], 4.5)) put("box", mix(c.page, end === "#000000" ? "#FFFFFF" : end, end === "#000000" ? 0.6 : 0.08));
    if (!until(end, [c.zone], 4.5)) put("zone", mix(c.page, end, 0.05));
    const under = filled ? [c.page, c.zone] : [c.page, c.zone, c.box];
    // Words that have to change anyway become strong ones.
    for (const [name, strong] of [["ink", 9], ["quiet", 5.5]]) {
      if (under.some((back) => contrast(c[name], back) < 4.5)) put(name, until(c[name], under, strong) || end);
    }
    put("line", until(c.line, [c.page], 3) || end);
    return { colours: c, changed: [...changed] };
  }

  /* ---------- who and where: rules, not a new theme ---------- */

  const lin = (hex) => rgb(hex).map((c) => c / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  /** What people with a colour deficiency see. After Machado, Oliveira and Fernandes, 2009. */
  const EYES = {
    protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]],
    grey: [[0.2126, 0.7152, 0.0722], [0.2126, 0.7152, 0.0722], [0.2126, 0.7152, 0.0722]],
  };
  const lab = ([r, g, b]) => {
    const [x, y, z] = [(0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883]
      .map((t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116));
    return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
  };
  const seenBy = (hex, eye) => { const c = lin(hex); return lab(EYES[eye].map((row) => Math.min(1, Math.max(0, row.reduce((sum, part, i) => sum + part * c[i], 0))))); };
  /** How different two colours look for these eyes. Under 20 they are easy to mix up. */
  const apart = (one, two, eye) => { const a = seenBy(one, eye), b = seenBy(two, eye); return Math.hypot(...a.map((v, i) => v - b[i])); };
  const blind = (c) => Math.min(apart(c.signal, c.line, "protan"), apart(c.signal, c.line, "deutan"));

  /** `words` and `lines` are contrasts. `wash` is light that falls on the picture: 1/6 of white
   *  leaves about 7 to 1 between white and black, which is a weak projector in a bright room. */
  const PLACES = {
    desk: {},
    room: { time: "day", words: 6, lines: 3, wash: 1 / 6, thick: 1.35, flat: true, big: 1.35 },
    call: { time: "day", words: 6, lines: 3.5, thick: 1.3, flat: true, big: 1.35 },
    wall: { time: "night", words: 6, lines: 3.5, thick: 1.25, flat: true, big: 1.35, soft: 13.5 },
    sun: { time: "day", words: 7, lines: 4.5, wash: 1 / 6, thick: 1.25, flat: true, big: 1.15 },
    print: { time: "day", words: 7, lines: 4.5, thick: 1.1, flat: true, white: true, grey: true },
  };
  const washed = (one, two, by) => { const [dark, light] = [bright(one), bright(two)].sort((a, b) => a - b); return (light + by) / (dark + by); };

  /** The same theme for another place. Hues, fonts, sign and edge stay. Light, strength and width change. */
  function suit(look, where = "desk") {
    const place = PLACES[where], next = structuredClone(look), changed = [];
    if (place.flat) delete next.paper;
    if (place.white) {
      next.outline = true;
      // Ink costs money, so on paper a strong colour becomes a pale one.
      for (const name of ["fills", "zones"]) next[name] = look[name].map((one) => mix(one, "#FFFFFF", 0.78));
    }
    if (place.thick) next.line = Math.min(4, Math.max(1.75, +(look.line * place.thick).toFixed(2)));
    for (const time of ["day", "night"]) {
      const c = next[time], end = (back) => (bright(back) > 0.18 ? "#000000" : "#FFFFFF");
      const push = (name, backs, least, way = 0) => {
        const good = (now) => backs.every((back) => contrast(now, c[back]) >= least && (!place.wash || time === "night" || washed(now, c[back], place.wash) >= Math.min(4.5, least)));
        const before = c[name];
        for (let part = 0.04; !good(c[name]) && part <= 1; part += 0.04) c[name] = mix(before, end(c[backs[0]]), part);
        if (c[name] !== before) changed.push(`${time} ${name}`);
      };
      if (place.white && time === "day") Object.assign(c, { page: "#FFFFFF", zone: "#FFFFFF", box: "#FFFFFF" });
      // Too much light on the picture: a strong page has to get paler before words can win.
      if (place.wash && time === "day") for (const name of ["page", "zone", "box"]) { const own = c[name]; for (let part = 0.05; washed("#000000", c[name], place.wash) < 5.1 && part <= 1; part += 0.05) c[name] = mix(own, "#FFFFFF", part); }
      // With a colour for each box, the words on it follow from that colour.
      const under = look.fills.length ? ["page", "zone"] : ["page", "zone", "box"];
      push("ink", under, place.words || 4.5);
      push("quiet", under, place.words || 4.5);
      push("line", ["page", "zone"], place.lines || 3);
      // A bright run has a dark edge, so it can stay as it is.
      if (contrast(c.signal, c.page) >= 3) push("signal", under, place.lines || 3);
      if (place.white && time === "day") push("rim", ["page"], 2.2);
      if (place.soft && time === "night") { const ink = c.ink; for (let part = 0.02; contrast(c.ink, c.page) > place.soft && part < 0.3; part += 0.02) c.ink = mix(ink, c.page, part); }
      if (divide(c, place)) changed.push(`${time} line`);
    }
    return { look: next, time: place.time, big: place.big || 1, words: place.words || 4.5, changed: [...new Set(changed)] };
  }

  /** The main run has to differ from the other arrows, also for colour-blind eyes and in grey. */
  function divide(c, place) {
    const cased = contrast(c.signal, c.page) < 3, least = place.lines || 3, fine = (now) => ["page", "zone"].every((back) => contrast(now, c[back]) >= least);
    const good = () => blind(c) >= 20 && (!place.grey || apart(c.signal, c.line, "grey") >= 20);
    if (good()) return false;
    const { line, signal } = c, end = bright(c.page) > 0.18 ? "#000000" : "#FFFFFF";
    // First the other arrows step back a little. Then the signal colour gets stronger.
    for (let part = 0; part <= (cased ? 0 : 0.75); part += 0.05) {
      const one = mix(signal, end, part);
      if (!cased && !["page", "zone", "box"].every((back) => contrast(one, c[back]) >= least)) continue;
      for (let back = 0; back <= 0.8; back += 0.05) {
        for (const to of [c.page, end]) {
          const other = mix(line, to, back);
          if (!fine(other)) continue;
          Object.assign(c, { line: other, signal: one });
          if (good()) return true;
        }
      }
    }
    Object.assign(c, { line, signal });
    return false;
  }

  /* ---------- things that an AI does by habit ---------- */

  const HABIT = /^['"]?(Inter|Roboto|Poppins|Montserrat|Space Grotesk|Outfit|Sora|Manrope|DM Sans|Plus Jakarta Sans|Geist|Fraunces|Instrument Serif|Playfair Display)\b/i;
  const hue = (hex) => {
    const [r, g, b] = rgb(hex).map((c) => c / 255), top = Math.max(r, g, b), low = Math.min(r, g, b), d = top - low;
    const h = !d ? 0 : top === r ? ((g - b) / d + 6) % 6 : top === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return { h: h * 60, s: top ? d / top : 0, l: bright(hex) };
  };
  // Older Safari versions stop at a "not before" in a pattern, so these are two questions.
  const serif = (font) => /serif\s*$/i.test(font) && !/sans-serif\s*$/i.test(font);
  /** Keys of the words for what looks like nobody chose it. An empty list is good. */
  function habits(look, from) {
    const found = [], page = hue(look.day.page), signal = hue(look.day.signal), first = look.font.title.split(",")[0].replace(/['"]/g, "");
    if ((from || []).filter((one) => String(one).trim().length > 2).length < 2) found.push(["a_from"]);
    if (signal.h > 240 && signal.h < 292 && signal.s > 0.35) found.push(["a_violet"]);
    if (page.l > 0.75 && page.h > 25 && page.h < 65 && page.s > 0.03 && signal.h > 8 && signal.h < 30 && serif(look.font.title)) found.push(["a_cream"]);
    if (look.fills.length + look.zones.length < 3 && page.l < 0.03 && signal.s > 0.75 && signal.l > 0.3) found.push(["a_neon"]);
    if (HABIT.test(look.font.title)) found.push(["a_font", first]);
    return found;
  }

  /** The numbers that the Theme card shows. */
  function measured(look, time) {
    const c = look[time], words = Math.min(...["ink", "quiet"].flatMap((front) => ["page", "zone", "box"].map((back) => contrast(c[front], c[back]))));
    return { words, blind: blind(c), grey: apart(c.signal, c.line, "grey") };
  }

  return { problems, colours, contrast, mix, wordsOn, steady, suit, habits, measured, PLACES, COLOURS, CHOICES };
})();
if (typeof module === "object") module.exports = Skin;
