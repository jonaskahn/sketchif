/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * A look is data. This file checks it with the rules of `rules.js`, works out the colours that follow, and fits it to a place. */
const Skin = (() => {
  "use strict";
  const HEX = /^#[0-9a-f]{6}$/i, PATH = /^\s*[Mm][MmLlHhVvCcSsQqTtAaZz0-9\s,.eE+-]*$/, FONT = /^[\w\s,'-]+$/, COPY = /^data:image\/(?:svg\+xml|png);base64,[A-Za-z0-9+/]+={0,2}$/;
  const SIX = [0, 1, 2, 3, 4, 5], INKS = [...Rules.colours, "tile0", "tile1", "tile2", ...["fill", "zone"].flatMap((name) => SIX.map((n) => name + n))];

  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const mix = (one, two, part) => "#" + rgb(one).map((a, i) => Math.round(a + (rgb(two)[i] - a) * part).toString(16).padStart(2, "0")).join("").toUpperCase();
  const bright = (hex) => rgb(hex).map((c) => c / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((sum, c, i) => sum + c * [0.2126, 0.7152, 0.0722][i], 0);
  const contrast = (one, two) => {
    const [dark, light] = [bright(one), bright(two)].sort((a, b) => a - b);
    return (light + 0.05) / (dark + 0.05);
  };

  const isCopy = (value) => typeof value === "string" && COPY.test(value);
  const between = (value, [low, high]) => typeof value === "number" && value >= low && value <= high;
  const words = (value, most = 80) => typeof value === "string" && value.length <= most;
  const quoted = (list) => list.map((one) => `"${one}"`).join(" or ");
  const listed = (value, good) => Array.isArray(value) && value.every(good);

  /** Why this look can't be used: keys of words and their values, the same as `look_problems` in
   *  `look.py`. An empty list means that it's fine. */
  function problems(look) {
    const found = [], add = (key, values = {}) => found.push([key, values]);
    for (const time of ["day", "night"]) {
      const c = look?.[time] || {}, bad = [...new Set([...Rules.colours, ...Object.keys(c)])].filter((name) => !Rules.colours.includes(name) || !HEX.test(c[name] ?? ""));
      bad.forEach((name) => add("l_colour", { t: time, x: name }));
      if (bad.length) continue;
      for (const [front, back, least] of Rules.contrast) {
        if (back === "box" && look.colour !== "own" && look.fills?.length) continue;
        const now = contrast(c[front], c[back]);
        if (now < least) add("l_weak", { t: time, a: front, b: back, n: now.toFixed(1), m: least });
      }
    }
    const { size = 26, weight = 700, names = "text", ...fonts } = look?.font || {};
    for (const [name, value] of [["size", size], ["weight", weight]]) if (!between(value, Rules.font[name])) add(`l_${name}`, { a: Rules.font[name][0], b: Rules.font[name][1] });
    if (!Rules.font.names.includes(names)) add("l_names");
    if (!["title", "text", ...Object.keys(fonts)].every((name) => typeof fonts[name] === "string" && FONT.test(fonts[name]))) add("l_font");
    if (typeof (look?.why ?? "") !== "string" || (look?.why ?? "").length > 160) add("l_why");
    if (!words(look?.name) || !listed(look?.from, (one) => words(one))) add("l_name");
    for (const [name, range] of Object.entries(Rules.ranges)) if (!between(look?.[name], range)) add("l_range", { x: name, a: range[0], b: range[1] });
    for (const [name, choices] of Object.entries(Rules.choices)) if (!choices.includes(look?.[name])) add("l_choice", { x: name, y: quoted(choices) });
    if (look?.shape !== "round" && Rules.strips.includes(look?.side)) add("l_side");
    for (const name of ["groups", "fills", "zones"]) if (!listed(look?.[name], (one) => HEX.test(one))) add("l_list", { x: name });
    return [...found, ...shapeProblems(look || {})];
  }
  function shapeProblems({ sign, rider, riders, paper }) {
    const found = [], add = (key, values = {}) => found.push([key, values]);
    const path = (name, value, x = `"${name}"`) => {
      const n = Rules.grids[name];
      if (typeof value !== "string" || !PATH.test(value)) add("l_path", { x });
      else if (value.length > Rules.longest) add("l_path_long", { x, n: Rules.longest });
      else if ((value.match(/-?(?:\d+\.?\d*|\.\d+)/g) || []).some((one) => Math.abs(one) > n)) add("l_path_out", { x, n });
    };
    // A sign with an icon is a logo of the drawing. The script looks for its file.
    if (typeof sign?.icon !== "string") {
      if (!Array.isArray(sign) || sign.length > Rules.mostShapes) add("l_sign", { n: Rules.mostShapes });
      else for (const one of sign) {
        if (!Array.isArray(one) || ![2, 3].includes(one.length) || !INKS.includes(one[0])) add("l_sign_one", { x: INKS.join(", ") });
        else if (one.length === 3 && !between(one[2], Rules.pen)) add("l_sign_pen", { a: Rules.pen[0], b: Rules.pen[1] });
        else path("sign", one[1]);
      }
    }
    // A page from an older version has no list of others.
    const others = riders ?? [], most = Rules.mostRiders, good = Array.isArray(others) && others.length <= most;
    if (!good) add("l_riders", { n: most });
    [rider, ...(good ? others : [])].forEach((one, n) => {
      const x = n ? `"riders" ${n}` : '"rider"';
      if (!one || typeof one !== "object" || Array.isArray(one) || ["turn", "line"].some((name) => typeof (one[name] ?? false) !== "boolean") || ["name", "why", "from"].some((name) => !words(one[name] ?? "", name === "why" ? 160 : 80))) add("l_rider", { x });
      else if ("copy" in one) { if (!isCopy(one.copy)) add("l_rider_copy", { x }); } else path("rider", one.path, x);
    });
    if (paper === null || paper === undefined) return found;
    if (typeof paper !== "object" || Array.isArray(paper)) { add("l_paper"); return found; }
    path("paper", paper.path);
    for (const [name, range] of Object.entries(Rules.paper)) if (!between(paper[name], range)) add("l_paper_n", { x: name, a: range[0], b: range[1] });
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
    const c = { ...look[time], ...changes }, own = Object.keys(changes), changed = new Set(), filled = Shapes.spread(look).length > 0;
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
  const lab = ([r, g, b]) => {
    const [x, y, z] = [(0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883]
      .map((t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116));
    return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
  };
  const seenBy = (hex, eye) => { const c = lin(hex); return lab(Rules.eyes[eye].map((row) => Math.min(1, Math.max(0, row.reduce((sum, part, i) => sum + part * c[i], 0))))); };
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
      const push = (name, backs, least) => {
        const good = (now) => backs.every((back) => contrast(now, c[back]) >= least && (!place.wash || time === "night" || washed(now, c[back], place.wash) >= Math.min(4.5, least)));
        const before = c[name];
        for (let part = 0.04; !good(c[name]) && part <= 1; part += 0.04) c[name] = mix(before, end(c[backs[0]]), part);
        if (c[name] !== before) changed.push(`${time} ${name}`);
      };
      if (place.white && time === "day") Object.assign(c, { page: "#FFFFFF", zone: "#FFFFFF", box: "#FFFFFF" });
      // Too much light on the picture: a strong page has to get paler before words can win.
      if (place.wash && time === "day") for (const name of ["page", "zone", "box"]) { const own = c[name]; for (let part = 0.05; washed("#000000", c[name], place.wash) < 5.1 && part <= 1; part += 0.05) c[name] = mix(own, "#FFFFFF", part); }
      // With a colour for each box, the words on it follow from that colour.
      const under = Shapes.spread(look).length ? ["page", "zone"] : ["page", "zone", "box"];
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
    const good = () => blind(c) >= Rules.clear && (!place.grey || apart(c.signal, c.line, "grey") >= Rules.clear);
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

  /** How strong a colour is. Grey is 0, tinted paper about 5, and a bright poster 60. */
  const strength = (hex) => { const [, a, b] = seenBy(hex, "every"); return Math.hypot(a, b); };
  const hue = (hex) => {
    const [r, g, b] = rgb(hex).map((c) => c / 255), top = Math.max(r, g, b), low = Math.min(r, g, b), d = top - low;
    const h = !d ? 0 : top === r ? ((g - b) / d + 6) % 6 : top === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return { h: h * 60, s: top ? d / top : 0, l: bright(hex) };
  };
  /** What makes a drawing noisy, and what looks as if nobody chose it: keys of words and their
   *  values, the same as in `taste.py`. An empty list is good. */
  const habits = (look) => [...loud(look), ...usual(look)];
  function loud(look) {
    const { page, poster, box } = Rules.strong, [boxes, groups] = [look.fills, look.zones].map((all) => new Set(all.filter((one) => strength(one) > box))), said = {}, found = [];
    for (const time of ["day", "night"]) {
      const under = strength(look[time].page), run = strength(look[time].signal);
      if (under > poster) said.a_page ??= time;
      else if (under > page && boxes.size && run > box) said.a_all ??= time;
    }
    for (const [key, t] of Object.entries(said)) found.push([key, { t }]);
    if (boxes.size > 2) found.push(["a_boxes", { n: boxes.size }]);
    if (groups.size > 1) found.push(["a_groups", { n: groups.size }]);
    return found;
  }
  function usual(look) {
    const found = [], add = (key, values = {}) => found.push([key, values]), page = hue(look.day.page), signal = hue(look.day.signal), first = look.font.title.split(",")[0].replace(/^['"\s]+|['"\s]+$/g, "");
    if ((look.from || []).filter((one) => String(one).trim().length > 2).length < 2) add("a_from");
    const bare = [["title font", look.font.title !== Rules.noFont], ["sign", look.sign.icon || look.sign.length], ["running icon", look.rider.path !== Rules.dot]].filter(([, there]) => !there);
    if (bare.length) add("a_bare", { x: bare.map(([name]) => name).join(" and no ") });
    if (signal.h > 240 && signal.h < 292 && signal.s > 0.35) add("a_violet");
    if (page.l > 0.75 && page.h > 25 && page.h < 65 && page.s > 0.03 && signal.h > 8 && signal.h < 30) add("a_cream");
    if (look.fills.length + look.zones.length < 3 && page.l < 0.03 && signal.s > 0.75 && signal.l > 0.3) add("a_neon");
    if (Rules.everywhere.includes(first.toLowerCase())) add("a_font", { x: first });
    // Who may not use one habit takes the next one. These are the next ones.
    if (signal.h > 150 && signal.h < 196 && signal.s > 0.35 && strength(look.day.page) < Rules.strong.page) add("a_teal");
    if (look.line >= 2 && ["block", "offset"].includes(look.edge)) add("a_poster");
    // Red, black and Futura: together they are the same poster in every business. One alone is fine.
    const { fonts, words: three } = Rules.bauhaus, title = look.font.title.toLowerCase(), seen = [
      fonts.some((name) => title.includes(name)), (signal.h < 14 || signal.h > 345) && signal.s > 0.7, hue(look.day.ink).l < 0.02 && (look.line >= 2 || look.side === "solid"),
    ];
    if (seen.filter(Boolean).length > 1) add("a_bauhaus", { x: three.filter((_, n) => seen[n]).join(", ") });
    if (look.edge === "under") add("a_under");
    if (look.side === "badge" && (look.logos === "none" || !Object.values(look.icons || {}).some((one) => typeof one === "object"))) add("a_badge");
    if ([...["page", "zone", "box"].map((name) => look.day[name]), ...look.fills, ...look.zones].every((one) => strength(one) < Rules.strong.grey)) add("a_grey");
    [look.rider, ...(look.riders || [])].forEach((rider, n) => { const wrong = Rider.uneven(rider); if (wrong) add(wrong[0], { n: wrong[1], x: `"${rider.name || n + 1}"` }); });
    return found;
  }

  /** The numbers that the Theme card shows. */
  function measured(look, time) {
    const c = look[time], words = Math.min(...["ink", "quiet"].flatMap((front) => ["page", "zone", "box"].map((back) => contrast(c[front], c[back]))));
    return { words, blind: blind(c), grey: apart(c.signal, c.line, "grey") };
  }

  /** The colours of the groups when a look has none: the same ones as in `look.py`. They share the circle of hues. */
  const hues = (count) => Array.from({ length: count }, (_, n) => oklch(0.55, 0.1, 70 + 250 * (count > 1 ? n / (count - 1) : 0.6)));
  function oklch(light, chroma, hue) {
    const turn = (hue * Math.PI) / 180, a = chroma * Math.cos(turn), b = chroma * Math.sin(turn);
    const x = (light + 0.3963377774 * a + 0.2158037573 * b) ** 3, y = (light - 0.1055613458 * a - 0.0638541728 * b) ** 3, z = (light - 0.0894841775 * a - 1.291485548 * b) ** 3;
    return `#${[4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z, -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z, -0.0041960863 * x - 0.7034186147 * y + 1.707614701 * z]
      .map((part) => Math.round(255 * Math.min(1, Math.max(0, part <= 0.0031308 ? 12.92 * part : 1.055 * part ** (1 / 2.4) - 0.055))).toString(16).padStart(2, "0")).join("").toUpperCase()}`;
  }

  /** A look with every field, as the script puts it into a page (`look_for_page`). `count` is how many groups
   *  the drawing has. */
  function full(given, count) {
    const look = { ...Rules.plain, name: "Own look", from: [], font: { title: Rules.noFont, text: Rules.noFont } }, known = [...Object.keys(look), "day", "night"];
    for (const [key, value] of Object.entries(given || {})) if (known.includes(key) && value !== null && value !== undefined) look[key] = value;
    look.font = typeof look.font === "string" ? { title: look.font, text: look.font } : { title: Rules.noFont, text: Rules.noFont, ...look.font };
    const day = allEight(given?.day || {}), night = allEight({ ...afterDark(day), ...given?.night }), only = (c) => Object.fromEntries(Rules.colours.map((name) => [name, c[name]]));
    if (look.colour === "group" && !look.groups.length) look.groups = hues(count);
    return { ...look, day: only(day), night: only(night) };
  }
  const READY = ["page", "ink", "signal"], ready = (c) => READY.every((name) => HEX.test(String(c[name])));
  /** Paper, ink and signal are enough. The other five lie between the paper and the ink. */
  function allEight(own) {
    if (!ready(own)) return own;
    const { page, ink } = own, light = contrast(page, "#000000") > contrast(page, "#FFFFFF");
    const done = { zone: mix(page, ink, 0.06), box: mix(page, "#FFFFFF", light ? 0.7 : 0.07), rim: mix(ink, page, 0.6), ...own }, grounds = ["page", "zone", "box"].map((name) => done[name]).filter((one) => HEX.test(String(one)));
    for (const [name, least, most, where] of [["quiet", 4.6, 0.35, grounds], ["line", 3.2, 0.5, [page]]]) {
      if (name in done) continue;
      done[name] = ink;
      for (let step = 0; step <= Math.round(most * 40); step += 1) { const tone = mix(ink, page, most - step / 40); if (where.every((back) => contrast(tone, back) >= least)) { done[name] = tone; break; } }
    }
    return done;
  }
  /** The same idea in the dark: the ink becomes the paper, and the signal gets lighter. */
  function afterDark(day) {
    if (!ready(day)) return {};
    const { page, ink } = day;
    if (contrast(page, "#FFFFFF") > contrast(page, "#000000")) return day;
    const dark = mix(ink, "#000000", 0.5), signal = Array.from({ length: 20 }, (_, step) => mix(day.signal, "#FFFFFF", step / 20)).find((one) => contrast(one, dark) >= 5.5) || ink;
    return { page: dark, ink: mix(page, "#FFFFFF", 0.3), signal };
  }

  return { problems, hues, full, colours, contrast, mix, wordsOn, steady, suit, habits, measured, PLACES };
})();
if (typeof module === "object") module.exports = Skin;
