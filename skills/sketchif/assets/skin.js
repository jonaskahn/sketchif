/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * A look is data. This file checks it, works out the colours that follow, and puts it on a
 * drawing that already has its places. No part ever moves because of a look. */
const Skin = (() => {
  "use strict";
  const SVG = "http://www.w3.org/2000/svg";
  const HEX = /^#[0-9a-f]{6}$/i, PATH = /^[MmLlHhVvCcSsQqTtAaZz0-9\s,.eE+-]+$/, FONT = /^[\w\s,'-]+$/;
  const COLOURS = ["page", "zone", "box", "ink", "quiet", "line", "rim", "signal"];
  const RULES = [["ink", "page", 4.5], ["ink", "box", 4.5], ["ink", "zone", 4.5], ["quiet", "page", 4.5], ["quiet", "box", 4.5],
    ["quiet", "zone", 4.5], ["line", "page", 3], ["signal", "page", 3], ["signal", "box", 3]];
  const INKS = [...COLOURS, "tile0", "tile1", "tile2"], TILE = 48, BAR = 12;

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
        const now = contrast(c[front], c[back]);
        if (now < least) found.push(`${time}: ${front} on ${back} has contrast ${now.toFixed(1)}. It needs ${least}.`);
      }
    }
    for (const [name, top] of [["corner", 28], ["line", 4]]) {
      if (typeof look?.[name] !== "number" || look[name] < 0 || look[name] > top) found.push(`"${name}" must be a number from 0 to ${top}.`);
    }
    if (typeof look?.pace !== "number" || look.pace < 200 || look.pace > 1500) found.push('"pace" must be from 200 to 1500 milliseconds.');
    if (!["line", "double", "block"].includes(look?.edge)) found.push('"edge" is "line", "double" or "block".');
    if (!["page", "ink"].includes(look?.bar)) found.push('"bar" is "page" or "ink".');
    for (const name of ["title", "text"]) if (!FONT.test(look?.font?.[name] ?? "")) found.push(`The font for "${name}" may only hold names, commas and single quotes.`);
    const shapes = Array.isArray(look?.sign) ? look.sign : [];
    if (!shapes.length || shapes.length > 6 || shapes.some((one) => !INKS.includes(one?.[0]))) found.push(`"sign" needs one to six shapes, each [colour, path]. Colours: ${INKS.join(", ")}.`);
    const paths = [["paper", look?.paper?.path, look?.paper], ["rider", look?.rider?.path, true], ...shapes.map((one) => ["sign", one?.[1], true])];
    for (const [name, path, asked] of paths) {
      if (asked && (typeof path !== "string" || !PATH.test(path) || path.length > 1500)) found.push(`"${name}" must be one plain SVG path with fewer than 1500 characters.`);
    }
    if ((look?.groups || []).some((one) => !HEX.test(one))) found.push('Every colour in "groups" must look like #1A2B3C.');
    if (look?.paper && !(look.paper.size >= 8 && look.paper.size <= 200)) found.push('"paper" needs a "size" from 8 to 200.');
    if (look?.paper && !(look.paper.strong > 0 && look.paper.strong <= 0.2)) found.push('"strong" of the paper goes up to 0.2, so that words stay clear.');
    return found;
  }

  /** All colours for one time of the day, with those that follow from the eight. */
  function colours(look, time, count) {
    const c = { ...look[time] };
    c.pale = mix(c.page, c.ink, 0.12);
    c.on = contrast(c.page, c.signal) >= contrast(c.ink, c.signal) ? c.page : c.ink;
    c.alarm = contrast(c.signal, c.box) >= 4.5 ? c.signal : c.ink;
    c.paper = mix(c.page, c.ink, look.paper?.strong ?? 0);
    for (let n = 0; n < count; n += 1) {
      const own = look.groups?.[n % look.groups.length];
      c[`zone${n}`] = own ? mix(c.page, own, time === "day" ? 0.13 : 0.24) : c.zone;
      c[`tile${n}`] = own ? readable(own, c.page) : c.ink;
      // A group may not make its own words weak, so the tint gives way.
      for (let part = 0.2; own && contrast(c.quiet, c[`zone${n}`]) < 4.5 && part <= 1; part += 0.2) c[`zone${n}`] = mix(c[`zone${n}`], c.page, part);
    }
    return c;
  }

  /** The same hue, dark or light enough for words in the colour of the page. */
  function readable(colour, page) {
    const end = bright(page) > 0.3 ? "#000000" : "#FFFFFF";
    let now = colour;
    for (let part = 0; part < 1 && contrast(now, page) < 6.4; part += 0.05) now = mix(colour, end, part);
    return now;
  }

  const make = (tag, attributes, words) => {
    const node = document.createElementNS(SVG, tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (words !== undefined) node.textContent = words;
    return node;
  };
  const num = (node, name) => Number(node.getAttribute(name));
  const frame = (box) => ({ x: num(box, "x"), y: num(box, "y"), w: num(box, "width"), h: num(box, "height") });

  let pen = null;
  const wide = (words, size, weight, font) => { pen ??= document.createElement("canvas").getContext("2d"); pen.font = `${weight} ${size}px ${font}`; return pen.measureText(words).width; };

  /** Put a look on one SVG. It can run again and again on the same one. */
  function wear(svg, look, source, say = {}) {
    svg.querySelectorAll(".extra").forEach((node) => node.remove());
    svg.setAttribute("font-family", look.font.text);
    paper(svg, look);
    title(svg, look);
    for (const g of svg.querySelectorAll(".group")) {
      const [back, square] = g.querySelectorAll("rect");
      back.setAttribute("rx", Math.round(look.corner * 1.4));
      square.setAttribute("rx", Math.min(5.5, look.corner / 4));
      back.setAttribute("stroke", look.outline ? "var(--rim)" : "none"); back.setAttribute("stroke-width", 1.5);
      g.querySelector("text").setAttribute("font-family", look.font.title);
    }
    for (const line of svg.querySelectorAll(".link .line, .bridge .line, .link .stub")) {
      line.setAttribute("stroke-width", line.parentNode.classList.contains("main") ? look.line * 1.75 : Math.max(1, look.line * 0.875));
    }
    for (const line of svg.querySelectorAll(".row > path.line")) line.setAttribute("stroke-width", look.line * 1.75);
    // Thick lines need bigger heads. Both grow together, so the small one stays the small one.
    const grow = Math.min(1.4, Math.max(1, look.line / 2));
    for (const head of svg.querySelectorAll(".link [data-tip]")) {
      const [x, y] = head.dataset.tip.split(" ").map(Number);
      head.setAttribute("transform", `translate(${x} ${y + under(svg, look, head, y)}) scale(${grow}) translate(${-x} ${-y})`);
    }
    for (const box of svg.querySelectorAll(".row > rect:first-child:not(.press)")) { box.setAttribute("rx", look.corner); box.setAttribute("stroke-width", look.line); }
    const size = fit(svg, look);
    for (const g of svg.querySelectorAll(".part")) part(g, look, size, source, say);
    for (const g of svg.querySelectorAll(".label:not(:has(.nums))")) {
      const own = g.querySelectorAll(".num");
      if (own.length) { const nums = make("g", { class: "nums" }); own[0].before(nums); nums.append(...own); }
      const back = g.querySelector("rect"), first = own[0]?.querySelector("circle"), end = own[own.length - 1]?.querySelector("circle");
      if (own.length) g.style.setProperty("--aside", `${num(back, "x") + num(back, "width") / 2 - (num(first, "cx") + num(end, "cx")) / 2}px`);
    }
    if (svg.parentNode.dataset.view === "map") plates(svg, look, source);
  }

  /** The darker side of a box hides what comes from below. So there a head ends under that side. */
  const SIDE = 6;
  const hidden = (edge, away, bottom, tip, base) => (edge === "block" && !away && tip === bottom && base > tip ? SIDE : 0);
  function under(svg, look, head, y) {
    const [from, to] = head.parentNode.dataset.link.split(" #")[0].split(" > "), id = head.classList.contains("tail") ? from : to;
    const box = svg.querySelector(`[data-part="${id}"] .box`), b = frame(box), base = Number(/L[-\d.]+ ([-\d.]+)/.exec(head.getAttribute("d"))[1]);
    return hidden(look.edge, box.hasAttribute("stroke-dasharray"), b.y + b.h, y, base);
  }

  /** The names that stay on the map from far away. They keep their size on the screen. */
  function plates(svg, look, source) {
    const all = make("g", { class: "extra plates", "pointer-events": "none" });
    const add = (name, b, big, halo, font) => {
      const t = make("text", { x: b.x + b.w / 2, y: b.y + b.h / 2, "text-anchor": "middle", "dominant-baseline": "central", "font-weight": 700, "font-family": font, fill: "var(--ink)" }, name);
      t.style.cssText = `--big:${big};--halo:${halo};--room:${Math.round((b.w * 0.94) / wide(name, 1, 700, font))}px`;
      all.append(t);
    };
    for (const g of svg.querySelectorAll(".group")) {
      const back = g.querySelector("rect");
      add(g.querySelector("text").textContent, frame(back), 18, back.getAttribute("fill"), look.font.title);
    }
    for (const g of svg.querySelectorAll(".part")) {
      const about = source.parts[g.dataset.part];
      if (!about.in) { const b = frame(g.querySelector(".box")); add(typeof about === "string" ? about : about.name || g.dataset.part, { ...b, x: b.x - b.w * 0.2, w: b.w * 1.4 }, 13, "var(--page)", look.font.text); }
    }
    svg.append(all);
  }

  function paper(svg, look) {
    const page = svg.querySelector("rect.page"), { x, y, w, h } = frame(page);
    page.dataset.full ??= [x, y, w, h].join(" ");
    if (!look.paper) return;
    const id = `paper-${svg.parentNode.dataset.view}-${svg.parentNode.dataset.run || ""}`, size = look.paper.size;
    const pattern = make("pattern", { id, width: size, height: size, patternUnits: "userSpaceOnUse" });
    pattern.append(make("path", { d: look.paper.path, fill: "none", stroke: "var(--paper)", "stroke-width": look.paper.wide, "stroke-linecap": "round" }));
    const defs = make("defs", { class: "extra" });
    defs.append(pattern);
    page.before(defs);
    page.after(make("rect", { class: "extra paper", x, y, width: w, height: h, fill: `url(#${id})`, "pointer-events": "none" }));
  }

  function title(svg, look) {
    const g = svg.querySelector("g.title");
    g.querySelector(".sign").replaceChildren(...sign(look));
    g.querySelectorAll('text[font-weight="700"]').forEach((t) => t.setAttribute("font-family", look.font.title));
  }

  /** The shapes of the sign. `flip` swaps two colours, for a dark head of the page. */
  const sign = (look, flip = {}) => look.sign.map(([colour, d]) => make("path", { d, fill: `var(--${flip[colour] || colour})` }));

  /** One size for all words, so that the widest word of this font still fits in its box. */
  function fit(svg, look) {
    let size = 1.04;
    for (const g of svg.querySelectorAll(".part")) {
      const box = frame(g.querySelector(".box")), room = box.w - 60 - (g.querySelectorAll('path[stroke-width="2.5"]:not(.extra *)').length ? 36 : 14);
      for (const t of g.querySelectorAll(":scope > text:not([text-anchor])")) {
        size = Math.min(size, room / wide(t.textContent, base(t), t.getAttribute("font-weight"), look.font.text));
      }
    }
    for (const t of svg.querySelectorAll(".label > text")) {
      const back = t.parentNode.querySelector("rect"), used = 21 * t.parentNode.querySelectorAll(".num").length;
      size = Math.min(size, (num(back, "width") - 8 - used) / wide(t.textContent, base(t), t.getAttribute("font-weight"), look.font.text));
    }
    size = Math.max(0.8, size);
    for (const t of svg.querySelectorAll("text:not(.extra *):not(.title *)")) {
      if (base(t) <= 15) t.setAttribute("font-size", (base(t) * size).toFixed(2));
    }
    return size;
  }
  const base = (t) => Number(t.dataset.size ??= t.getAttribute("font-size"));

  /** The box of a part: corner, frame, side, and the words for three distances. */
  function part(g, look, size, source, say) {
    const box = g.querySelector(".box"), b = frame(box), tile = g.querySelector(".tile"), away = box.hasAttribute("stroke-dasharray");
    const person = (box.dataset.person ??= String(num(box, "rx") >= 24)) === "true";
    const round = person ? Math.max(24, look.corner) : look.corner, c = Math.min(round, b.h / 2);
    const fill = tile ? tile.getAttribute("fill") : box.getAttribute("fill");
    const own = away ? "var(--ink)" : fill;
    box.setAttribute("rx", c);
    box.setAttribute("stroke-width", look.edge === "block" && !away ? 2 : look.line);
    box.setAttribute("stroke", look.edge === "block" ? own : "var(--ink)");
    if (tile) {
      tile.dataset.bar ??= String(/^M[\d.-]+ [\d.-]+V/.test(tile.getAttribute("d")));
      tile.setAttribute("d", tile.dataset.bar === "true" ? top(b, c) : side(b, c));
    }
    if (look.edge === "block" && !away) {
      box.before(make("rect", { class: "extra lip", x: b.x - 1, y: b.y + 5, width: b.w + 2, height: b.h + SIDE - 5, rx: c, fill: own }));
      box.before(make("rect", { class: "extra lip", x: b.x - 1, y: b.y + 5, width: b.w + 2, height: b.h + SIDE - 5, rx: c, fill: "#000000", "fill-opacity": 0.28 }));
    }
    if (look.edge === "double" && !away) {
      const down = tile?.dataset.bar === "true" ? BAR : 0;
      const inner = make("rect", { class: "extra", x: b.x + 4, y: b.y + 4 + down, width: b.w - 8, height: b.h - 8 - down, rx: Math.max(0, c - 4), fill: "none", stroke: "var(--rim)", "stroke-width": 0.8, "pointer-events": "none" });
      (tile || box).after(inner);
    }
    if (g.closest('[data-view="map"]')) words(g, b, look, size, source?.parts?.[g.dataset.part], say);
  }

  const side = (b, c) => `M${b.x + c} ${b.y}H${b.x + TILE}V${b.y + b.h}H${b.x + c}A${c} ${c} 0 0 1 ${b.x} ${b.y + b.h - c}V${b.y + c}A${c} ${c} 0 0 1 ${b.x + c} ${b.y}Z`;
  /** The bar of a screen follows the round corner, also when the corner is bigger than the bar. */
  const top = (b, c) => {
    const in_ = c > BAR ? c - Math.sqrt(c * c - (c - BAR) ** 2) : 0, down = c > BAR ? BAR : c;
    return `M${b.x + in_} ${b.y + BAR}${c < BAR ? `V${b.y + c}` : ""}A${c} ${c} 0 0 1 ${b.x + c} ${b.y}H${b.x + b.w - c}A${c} ${c} 0 0 1 ${b.x + b.w - in_} ${b.y + down}V${b.y + BAR}Z`;
  };

  /** From further away only the name stays, as big as the box allows. Close up, all facts are there. */
  function words(g, b, look, size, about, say) {
    const own = [...g.querySelectorAll(":scope > text:not([text-anchor])")];
    own.forEach((t) => t.classList.add("plain-words"));
    const names = own.filter((t) => base(t) === 15), others = own.filter((t) => base(t) !== 15);
    const queue = g.querySelectorAll(':scope > path[stroke-width="2.5"]').length ? 28 : 0;
    const x = b.x + 60, room = b.w - 60 - (look.edge === "double" ? 18 : 15) - queue, up = g.querySelector(".tile")?.dataset.bar === "true" ? BAR : 0;
    const strong = names[0].getAttribute("fill"), quiet = others[0]?.getAttribute("fill") || strong, middle = b.y + up + (b.h - up) / 2;

    const text = names.map((t) => t.textContent).join(" ");
    const lines = wrap(text, 24, room, look), big = Math.min(24, ...lines.map((line) => 24 * room / wide(line, 24, 700, look.font.text)));
    const far = make("g", { class: "extra far-words" });
    lines.forEach((line, i) => far.append(make("text", { x, y: (middle + big * 0.36 + (i - (lines.length - 1) / 2) * big * 1.08).toFixed(1), "font-size": big.toFixed(1), "font-weight": 700, fill: strong }, line)));
    g.append(far);

    const facts = Object.entries(about?.facts || {}).map(([name, value]) => {
      const known = Array.isArray(value) ? value[0] : value;
      return [name, known === undefined || known === null || known === "" ? say.unknown || "not known" : String(known)];
    });
    const rows = [[text, 12, 700, strong, 13], ...(about?.kind ? [[about.kind, 9, 400, quiet, 14]] : []), ...facts.map(([name, value]) => [[name, value], 8.6, 600, strong, 11.5])];
    const high = rows.reduce((sum, row) => sum + row[4], 0), near = make("g", { class: "extra near-words" });
    let y = middle - high / 2 - 3;
    for (const [line, px, weight, fill, tall] of rows) {
      y += tall;
      const said = Array.isArray(line) ? line.join(" ") : line, now = Math.min(px, px * room / wide(said, px, weight, look.font.text));
      const t = make("text", { x, y: y.toFixed(1), "font-size": now.toFixed(2), "font-weight": weight, fill }, Array.isArray(line) ? undefined : line);
      if (Array.isArray(line)) {
        t.append(make("tspan", { "font-weight": 400, fill: quiet }, `${line[0]} `), make("tspan", {}, line[1]));
      }
      near.append(t);
    }
    g.append(near);
  }

  function wrap(text, size, room, look) {
    const all = text.split(" ");
    if (all.length < 2 || wide(text, size, 700, look.font.text) <= room) return [text];
    let best = [text], least = Infinity;
    for (let i = 1; i < all.length; i += 1) {
      const pair = [all.slice(0, i).join(" "), all.slice(i).join(" ")], widest = Math.max(...pair.map((line) => wide(line, size, 700, look.font.text)));
      if (widest < least) { least = widest; best = pair; }
    }
    return best;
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
    if (place.white) next.outline = true;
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
      push("ink", ["page", "zone", "box"], place.words || 4.5);
      push("quiet", ["page", "zone", "box"], place.words || 4.5);
      push("line", ["page", "zone"], place.lines || 3);
      push("signal", ["page", "zone", "box"], place.lines || 3);
      if (place.white && time === "day") push("rim", ["page"], 2.2);
      if (place.soft && time === "night") { const ink = c.ink; for (let part = 0.02; contrast(c.ink, c.page) > place.soft && part < 0.3; part += 0.02) c.ink = mix(ink, c.page, part); }
      if (divide(c, place)) changed.push(`${time} line`);
    }
    return { look: next, time: place.time, big: place.big || 1, words: place.words || 4.5, changed: [...new Set(changed)] };
  }

  /** The main run has to differ from the other arrows, also for colour-blind eyes and in grey. */
  function divide(c, place) {
    const least = place.lines || 3, fine = (now) => ["page", "zone"].every((back) => contrast(now, c[back]) >= least);
    const good = () => blind(c) >= 20 && (!place.grey || apart(c.signal, c.line, "grey") >= 20);
    if (good()) return false;
    const { line, signal } = c, end = bright(c.page) > 0.18 ? "#000000" : "#FFFFFF";
    // First the other arrows step back a little. Then the signal colour gets stronger.
    for (let part = 0; part <= 0.75; part += 0.05) {
      const one = mix(signal, end, part);
      if (!["page", "zone", "box"].every((back) => contrast(one, c[back]) >= least)) continue;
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
    if (page.l < 0.03 && signal.s > 0.75 && signal.l > 0.3) found.push(["a_neon"]);
    if (HABIT.test(look.font.title)) found.push(["a_font", first]);
    return found;
  }

  /** The numbers that the Theme card shows. */
  function measured(look, time) {
    const c = look[time], words = Math.min(...["ink", "quiet"].flatMap((front) => ["page", "zone", "box"].map((back) => contrast(c[front], c[back]))));
    return { words, blind: blind(c), grey: apart(c.signal, c.line, "grey") };
  }

  return { problems, hidden, colours, contrast, mix, wear, sign, make, frame, wide, suit, habits, measured, PLACES };
})();
if (typeof module === "object") module.exports = Skin;
