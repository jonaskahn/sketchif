/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The shapes of a look, as text. The Python side has the same ones in `shapes.py`, `dress.py` and
 * `paint.py`, and a test compares both letter by letter. So a page can wear every look. */
const Shapes = (() => {
  "use strict";
  const TILE = 48, BAR = 12, SHIFT = 5, SIDE = 6, RAIL = 2.2, SMALL = 0.6, BIG = 15, NORMAL = 13;
  const DASH = ` stroke-dasharray="${Rules.dash.outside}"`, GLYPHS = Rules.glyphs;

  const g = (n) => String(Number(Number(n).toPrecision(6)));
  const safe = (text) => String(text).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#x27;");
  const text = (x, y, size, weight, colour, words, anchor = "start", font = "", fit = null) =>
    `<text x="${g(x)}" y="${g(y)}" font-size="${size}" font-weight="${weight}" fill="${colour}"${anchor === "start" ? "" : ` text-anchor="${anchor}"`}${font ? ` font-family="${safe(font)}"` : ""}${fit ? ` data-fit="${fit[0]} ${g(fit[1])}"` : ""}>${safe(words)}</text>`;
  const four = ({ x, y, w, h }) => [[x, y, 1, 1], [x + w, y, -1, 1], [x + w, y + h, -1, -1], [x, y + h, 1, -1]];

  /** The way around a box. Every shape stays inside the same box, so a look moves nothing. */
  function outline(box, round, shape = "round") {
    const { x, y, w, h } = box, c = shape === "pill" ? (h < 90 ? h / 2 : 36) : Math.min(round, w / 2, h / 2);
    if (!c) return `M${g(x)} ${g(y)}H${g(x + w)}V${g(y + h)}H${g(x)}Z`;
    let out = "";
    four(box).forEach(([a, b, across, down], n) => {
      const ends = [[a, b + c * down], [a + c * across, b]], [one, two] = n % 2 ? ends.reverse() : ends;
      out += `${n ? "L" : "M"}${g(one[0])} ${g(one[1])}`;
      if (shape === "cut") out += `L${g(two[0])} ${g(two[1])}`;
      else if (shape === "leaf" && n % 2) out += `L${g(a)} ${g(b)}L${g(two[0])} ${g(two[1])}`;
      else out += `A${g(c)} ${g(c)} 0 0 ${shape === "scoop" ? 0 : 1} ${g(two[0])} ${g(two[1])}`;
    });
    return `${out}Z`;
  }

  const block = (box, round, colour, shape) => {
    const side = `<path class="lip" d="${outline({ x: box.x - 1, y: box.y + 5, w: box.w + 2, h: box.h + SIDE - 5 }, round, shape)}" `;
    return `${side}fill="${colour}"/>${side}fill="#000000" fill-opacity="0.28"/>`;
  };
  const shadow = (box, round) => [6, 4, 2, 0.5].map((far) =>
    `<rect x="${g(box.x - far)}" y="${g(box.y - far + 4)}" width="${g(box.w + 2 * far)}" height="${g(box.h + 2 * far)}" rx="${g(round + far)}" fill="#000000" fill-opacity="0.035"/>`).join("");
  function corners(box, round, colour, wide) {
    const way = four(box).map(([a, b, side, down]) => `M${g(a)} ${g(b + 13 * down)}V${g(b)}H${g(a + 13 * side)}`).join("");
    return `<rect x="${g(box.x)}" y="${g(box.y)}" width="${g(box.w)}" height="${g(box.h)}" fill="none" stroke="${colour}" stroke-width="0.6" stroke-opacity="0.55"/>`
      + `<path d="${way}" fill="none" stroke="${colour}" stroke-width="${g(Math.max(1.5, wide * 1.25))}"/>`;
  }
  /** Two loose lines around the box, like a pencil. The same box always gets the same lines. */
  function hand(box, round, colour, wide) {
    const { x, y } = box, right = x + box.w, low = y + box.h, mid = (x + right) / 2, half = (y + low) / 2, c = Math.min(round, 10), f = (n) => n.toFixed(1);
    const out = [0, 1].map((turn) => {
      const rest = (n) => ((n % 11) + 11) % 11, a = Array.from({ length: 12 }, (_, n) => (rest(Math.round(x) * 7 + Math.round(y) * 13 + turn * 31 + n * 17) / 10 - 0.5) * 3.2);
      return `M${f(x + c + a[0])} ${f(y + a[1])}Q${f(mid)} ${f(y + a[2])} ${f(right - c)} ${f(y + a[3])}`
        + `Q${f(right)} ${f(y)} ${f(right + a[4])} ${f(y + c)}Q${f(right + a[5])} ${f(half)} ${f(right + a[6])} ${f(low - c)}`
        + `Q${f(right)} ${f(low)} ${f(right - c)} ${f(low + a[7])}Q${f(mid)} ${f(low + a[8])} ${f(x + c)} ${f(low + a[9])}`
        + `Q${f(x)} ${f(low)} ${f(x + a[10])} ${f(low - c)}Q${f(x + a[11])} ${f(half)} ${f(x + a[0])} ${f(y + c)}Q${f(x)} ${f(y)} ${f(x + c + 5)} ${f(y + a[2])}`;
    });
    return `<path d="${out.join("")}" fill="none" stroke="${colour}" stroke-width="${g(Math.max(0.8, wide * 0.7))}" stroke-linecap="round"/>`;
  }
  /** A thin line inside the edge. `top` is the room that a bar needs. */
  function second(box, round, top, colour, shape = "round") {
    const inner = { x: box.x + 4, y: box.y + 4 + top, w: box.w - 8, h: box.h - 8 - top };
    return `<path d="${outline(inner, shape === "cut" || shape === "scoop" ? round : Math.max(0, round - 4), shape)}" fill="none" stroke="${colour}" stroke-width="0.8"/>`;
  }

  /** A box with the edge of the look, and nothing inside it: what lies under its words, and over. */
  function frame(box, round, fill, edge, look, wide = look.line, dash = "", kind = "box") {
    if (dash) wide = Math.max(1, wide);
    const how = look.edge, under = how === "shadow" && !dash ? shadow(box, round) : "", drawn = !dash && { corners, hand }[how];
    const own = !dash && ["none", "shadow", "corners", "hand", "offset", "under"].includes(how) ? "none" : edge;
    const line = `fill="none" stroke="${edge}" stroke-width="${g(wide)}"`, way = outline(box, round, look.shape);
    let over = drawn ? drawn(box, round, edge, wide) : "", at = box;
    if (how === "offset" && !dash) {
      at = { ...box, x: box.x + SHIFT, y: box.y + SHIFT };
      over = `<path class="edge" d="${way}" ${line}/>`;
    } else if (how === "under" && !dash) over = `<path class="edge" d="M${g(box.x)} ${g(box.y + box.h)}H${g(box.x + box.w)}" ${line}/>`;
    const plate = look.shape === "round" ? `rect x="${g(at.x)}" y="${g(at.y)}" width="${g(at.w)}" height="${g(at.h)}" rx="${g(round)}"` : `path d="${outline(at, round, look.shape)}"`;
    return [`${under}<${plate} class="${kind}" fill="${fill}" stroke="${own}" stroke-width="${g(wide)}"${dash}/>`, over];
  }

  /** The ground of a step number. */
  function stamp(x, y, r, look, ink) {
    const rim = ink.case ? ` stroke="${ink.case}" stroke-width="1.5"` : "";
    if (look.number !== "square") return `<circle cx="${g(x)}" cy="${g(y)}" r="${g(r)}" fill="${ink.signal}"${rim}/>`;
    const half = r - 0.5;
    return `<rect x="${g(x - half)}" y="${g(y - half)}" width="${g(2 * half)}" height="${g(2 * half)}" rx="${g(Math.min(3, look.corner / 3))}" fill="${ink.signal}"${rim}/>`;
  }

  const upright = (x, top, bottom, colour, wide, dash = "") => `<path d="M${g(x)} ${g(top)}V${g(bottom)}" stroke="${colour}" stroke-width="${wide}"${dash}/>`;
  const level = (left, right, y, colour, wide) => `<path d="M${g(left)} ${g(y)}H${g(right)}" stroke="${colour}" stroke-width="${wide}"/>`;
  const side = (x, y, h, c, colour) => `<path class="tile" d="M${g(x + c)} ${g(y)}H${g(x + TILE)}V${g(y + h)}H${g(x + c)}A${g(c)} ${g(c)} 0 0 1 ${g(x)} ${g(y + h - c)}V${g(y + c)}A${g(c)} ${g(c)} 0 0 1 ${g(x + c)} ${g(y)}Z" fill="${colour}"/>`;
  /** The bar of a screen follows the round corner, also when the corner is bigger than the bar. */
  function bar(x, y, w, c, colour) {
    const into = c > BAR ? c - Math.sqrt(c * c - (c - BAR) ** 2) : 0, down = c > BAR ? BAR : c;
    return `<path class="tile" d="M${g(x + into)} ${g(y + BAR)}${c < BAR ? `V${g(y + c)}` : ""}A${g(c)} ${g(c)} 0 0 1 ${g(x + c)} ${g(y)}H${g(x + w - c)}A${g(c)} ${g(c)} 0 0 1 ${g(x + w - into)} ${g(y + down)}V${g(y + BAR)}Z" fill="${colour}"/>`;
  }

  /* ---------- the sign on a part ---------- */
  /** An icon of a pack can have a grid of its own, or filled shapes: "fill 0 0 256 256: M40 …". `pack.py` writes it so. */
  const SHAPE = /^(fill|evenodd|line) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)(?: (\d+(?:\.\d+)?))?: ([^]+)$/;
  function ownShape([, kind, left, top, wide, high, pen, d], x, y, colour, size) {
    const [a, b, w, h] = [left, top, wide, high].map(Number), scale = 24 * size / Math.max(w, h);
    const how = kind === "line" ? `fill="none" stroke="${colour}" stroke-width="${g(pen || 1)}" stroke-linecap="round" stroke-linejoin="round"` : `fill="${colour}"${kind === "evenodd" ? ' fill-rule="evenodd"' : ""}`;
    return `<path class="mark" transform="translate(${g(x - (a + w / 2) * scale)} ${g(y - (b + h / 2) * scale)}) scale(${g(scale)})" d="${d}" ${how}/>`;
  }
  const lineIcon = (path, x, y, colour, size) => (SHAPE.test(path) ? ownShape(SHAPE.exec(path), x, y, colour, size) : strokes(path, x, y, colour, size));
  const strokes = (path, x, y, colour, size) => `<path class="mark" transform="translate(${g(x - 12 * size)} ${g(y - 12 * size)}) scale(${size})" d="${path}" fill="none" stroke="${colour}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`;
  /** The letters that stand for a product: its own ones, or the start of its name. */
  function letters(name, icon) {
    const words = name.match(/[^\W_]+/g) || ["?"], short = words.length > 1 ? words.slice(0, 3).map((word) => word[0]).join("") : words[0].slice(0, 2);
    return String(icon.letters || short[0].toUpperCase() + short.slice(1).toLowerCase());
  }
  /** The icon that a part shows in this look: a logo, letters, a line, or nothing for its role. */
  function chosen(part, look) {
    const own = look.icons[part.icon];
    if (look.logos !== "none" || typeof own !== "object") return own;
    return (part.icons || []).map((name) => look.icons[name]).find((one) => typeof one === "string");
  }
  function mark(part, x, y, look, colour) {
    const icon = chosen(part, look), role = GLYPHS[part.mark];
    if (icon && typeof icon === "object") {
      if (icon.copy) return `<rect class="plate" x="${g(x - 18)}" y="${g(y - 18)}" width="36" height="36" rx="8" fill="#FFFFFF"/><image x="${g(x - 14)}" y="${g(y - 14)}" width="28" height="28" href="${safe(icon.copy)}"/>`;
      const short = letters(part.icon, icon);
      return text(x, y + 1, short.length < 3 ? 21 : 16, 800, colour, short, "middle") + lineIcon(role, x, y + 18, colour, 0.62);
    }
    return lineIcon(icon || role, x, y, colour, 1);
  }

  /** The box of a part with its sign. `number` is the place of its group, or null. */
  function body(part, number, box, look, ink, ground) {
    const { x, y, w, h } = box, out = [], away = part.outside;
    let edge = ink.edge || ink.ink, wide = look.line;
    if (["badge", "plain", "none"].includes(look.side)) return badge(part, box, look, ink, ground, edge);
    const solid = look.side === "solid", store = part.mark === "store", strong = ink[`tile${number}`] || edge;
    const tile = solid ? strong : look.side === "open" ? ink.box : ink[`soft${number}`] || ink.soft;
    if (!solid) edge = strong;
    const round = part.mark === "person" ? Math.max(24, look.corner) : look.corner;
    if (look.edge === "block" && !away) { edge = strong; wide = 2; out.push(block(box, round, strong)); }
    let [base, over] = frame(box, round, away ? ground : store ? tile : ink.box, edge, look, wide, away ? DASH : "");
    out.push(base);
    let glyph = solid ? ink.page : strong, top = 0;
    if (away) { glyph = ink.ink; out.push(upright(x + TILE, y + 1, y + h - 1, edge, 1.5, DASH)); }
    else if (store) {
      out.push(upright(x + TILE, y + 12, y + h - 12, solid ? ink.pale : ink.rim, 1.25));
      if (!solid) for (const at of [5, h - 5]) out.push(level(x + round / 2 + 6, x + w - round / 2 - 6, y + at, strong, 1.25));
    } else if (part.mark === "screen") {
      glyph = ink.ink; top = BAR;
      out.push(bar(x, y, w, round, tile));
      if (!solid) out.push(level(x, x + w, y + BAR, ink.rim, 1));
    } else {
      out.push(side(x, y, h, round, tile));
      if (look.side === "open") out.push(upright(x + TILE, y + 12, y + h - 12, ink.rim, 1));
    }
    if (look.edge === "double" && !away) out.push(second(box, round, top, ink.rim));
    if (part.mark === "queue" && !away) for (let i = 0; i < 3; i += 1) out.push(upright(x + w - 10 - i * 7, y + 1, y + h - 1, edge, 2.5));
    if (!solid && !away && ["line", "double", "block"].includes(look.edge)) over = `<rect class="edge" x="${g(x)}" y="${g(y)}" width="${g(w)}" height="${g(h)}" rx="${g(round)}" fill="none" stroke="${edge}" stroke-width="${g(wide)}"/>`;
    return out.join("") + over + mark(part, x + TILE / 2, y + top / 2 + h / 2, look, glyph);
  }

  /** A plain box with its sign in a disc, alone, or not there. */
  function badge(part, box, look, ink, ground, edge) {
    const away = part.outside, person = part.mark === "person" && look.side === "badge" && look.shape === "round" && look.corner;
    const round = Math.min(person ? Math.max(24, look.corner) : look.corner, box.h / 2);
    const under = look.edge === "block" && !away ? block(box, round, edge, look.shape) : "";
    let [base, over] = frame(box, round, away ? ground : ink.box, edge, look, undefined, away ? DASH : "");
    if (look.edge === "double" && !away) over = second(box, round, 0, ink.rim, look.shape);
    if (look.side === "none") return under + base + over;
    const x = box.x + TILE / 2 + 3, y = box.y + box.h / 2, icon = chosen(part, look);
    if (look.side === "plain" || (icon && typeof icon === "object")) return under + base + over + mark(part, x + 2, y, look, ink.ink);
    const r = Math.min(17, box.h / 2 - 8);
    const disc = look.number === "square"
      ? `<rect x="${g(x - r)}" y="${g(y - r)}" width="${g(2 * r)}" height="${g(2 * r)}" rx="${g(look.corner / 3)}" fill="${ink.ink}"/>`
      : `<circle cx="${g(x)}" cy="${g(y)}" r="${g(r)}" fill="${ink.ink}"/>`;
    return under + base + disc + lineIcon(icon || GLYPHS[part.mark], x, y, away ? ground : ink.box, 0.8) + over;
  }

  /* ---------- the legend ---------- */
  /** The place of the colour that all parts of this role have, or -1. */
  const tint = (role, look) => (look.fills.length && look.colour === "role" ? Rules.roles.indexOf(role) % look.fills.length : -1);
  function shaped({ mark: role, outside }, look) {
    const strip = Rules.strips.includes(look.side), n = tint(role, look);
    if (role === "person") { if ((strip || (look.side === "badge" && look.shape === "round" && look.corner)) && look.corner < 24) return true; }
    else if (strip && !["door", "question"].includes(role) && !outside) return true;
    return n > 0 && !outside && look.fills[n] !== look.fills[0];
  }
  const signed = (part, look) => { const icon = chosen(part, look); return typeof icon !== "string" && !icon?.copy; };
  /** Which roles need a word in the legend: their shape in this look, or their small picture. */
  function told(parts, look) {
    return Object.fromEntries(Rules.told.flatMap((role) => {
      const own = parts.filter((part) => part.mark === role);
      return own.some((part) => shaped(part, look)) ? [[role, "shape"]] : look.side !== "none" && own.some((part) => signed(part, look)) ? [[role, "sign"]] : [];
    }));
  }
  /** A small picture of a role, 28 wide, with its middle at `y`. */
  function small(role, how, x, y, look, ink) {
    if (how === "sign") return lineIcon(GLYPHS[role], x + 14, y, ink.ink, 0.8);
    const solid = look.side === "solid", strip = Rules.strips.includes(look.side), n = tint(role, look), line = ink.ink, dark = solid && role === "store";
    const round = role === "person" ? 9 : Math.min(5, look.corner / 3);
    let out = `<rect x="${g(x)}" y="${g(y - 9)}" width="28" height="18" rx="${g(round)}" fill="${dark ? line : n < 0 ? ink.box : ink[`fill${n}`]}" stroke="${line}" stroke-width="1.5"/>`;
    if (dark) out += upright(x + 9, y - 5, y + 5, ink.pale, 1.25);
    else if (strip && role === "store") out += [-5.5, 5.5].map((at) => level(x + 5, x + 23, y + at, line, 1.25)).join("");
    else if (strip && role === "queue") out += [0, 1, 2].map((i) => upright(x + 24 - 4 * i, y - 8, y + 8, line, 1.5)).join("");
    else if (strip && role === "screen") out += solid ? level(x, x + 28, y - 7, line, 4) : level(x, x + 28, y - 5, line, 1.25);
    return out;
  }

  /** The colours that a look gives out to all boxes. With `"own"`, only parts that ask for one have a colour. */
  const spread = (look) => (look.colour === "own" ? [] : look.fills);
  /** The colours of one part, when the look has a colour for each role, group or part, or when this part has one of its own. */
  function dressed(part, look, ink, order) {
    const mine = part.colour ?? null;
    if (typeof mine === "string" && !part.outside) {
      // A colour of its own: its words are white or black, whichever people read better, by day and by night.
      const word = Skin.contrast(mine, "#FFFFFF") >= Skin.contrast(mine, "#000000") ? "#FFFFFF" : "#000000";
      const out = { ...ink, edge: ink.ink, box: mine, ink: word, quiet: word, alarm: word };
      if (part.mark !== "store") return out;
      // A store is one block, so its colour goes over the whole of it, not only the strip.
      const block = Object.fromEntries(Object.entries(out).filter(([name]) => !/^(tile|soft)/.test(name)));
      return { ...block, soft: mine, ...(filled(part, look) ? { edge: mine, ink: mine, page: word, pale: word } : {}) };
    }
    const list = { role: Rules.roles, group: [...order.groups, null], part: order.parts }[look.colour];
    if (!look.fills.length || part.outside || (mine === null && !list)) return ink;
    const n = (mine ?? list.indexOf({ role: part.mark, group: part.group ?? null, part: part.id }[look.colour])) % look.fills.length;
    return { ...ink, edge: ink.ink, box: ink[`fill${n}`], ink: ink[`word${n}`], quiet: ink[`hush${n}`], alarm: ink[`word${n}`] };
  }
  /** A store is one dark block, so its words need light colours. In other looks it isn't. */
  const filled = (part, look) => look.side === "solid" && part.mark === "store" && !part.outside;

  /* ---------- arrows ---------- */
  function pen(look, main) {
    const grow = Math.min(1.4, Math.max(1, look.line / 2)) * look.head, tenth = (n) => Number(n.toFixed(1));
    return main ? { wide: Math.max(1, look.line) * 1.75, far: tenth((look.run === "rail" ? BIG * 1.4 : BIG) * grow) } : { wide: Math.max(1, look.line * 0.875), far: tenth(NORMAL * grow) };
  }
  function toward(here, there, far) {
    const dx = there[0] - here[0], dy = there[1] - here[1], long = Math.abs(dx) + Math.abs(dy), step = long ? Math.min(far, long / 2) / long : 0;
    return [here[0] + dx * step, here[1] + dy * step];
  }
  const head = (tip, before, far) => {
    const dx = Math.sign(before[0] - tip[0]), dy = Math.sign(before[1] - tip[1]), x = tip[0] + far * dx, y = tip[1] + far * dy, half = far * 0.57;
    return `M${tip[0]} ${tip[1]}L${g(x + half * dy)} ${g(y + half * dx)}L${g(x - half * dy)} ${g(y - half * dx)}Z`;
  };
  /** All ways of one arrow through these points: its line, its heads and what is under them. */
  function arrow(line, look, main, back) {
    const { wide, far } = pen(look, main), start = back ? toward(line[0], line[1], far * SMALL) : line[0], tip = line.at(-1), last = line.at(-2), neck = toward(tip, last, far);
    let way = `M${g(start[0])} ${g(start[1])}`;
    for (let i = 1; i < line.length - 1; i += 1) {
      const a = toward(line[i], line[i - 1], look.bend), b = toward(line[i], line[i + 1], look.bend);
      way += `L${g(a[0])} ${g(a[1])}Q${line[i][0]} ${line[i][1]} ${g(b[0])} ${g(b[1])}`;
    }
    way += `L${g(neck[0])} ${g(neck[1])}`;
    const stub = (one, two) => `M${g(one[0])} ${g(one[1])}L${g(two[0])} ${g(two[1])}`;
    return { way, wide: main && look.run === "rail" ? wide * RAIL : wide, thin: wide, head: head(tip, last, far), tail: back ? head(line[0], line[1], far * SMALL) : "", out: stub(line[0], start), into: stub(tip, neck) };
  }

  /** A line through these points with round corners, like the arrow to the next step in the lanes. */
  function bent(points, bend) {
    let out = `M${g(points[0][0])} ${g(points[0][1])}`;
    for (let i = 1; i < points.length - 1; i += 1) {
      const here = points[i], sides = [points[i - 1], points[i + 1]];
      const round = Math.min(bend, ...sides.map((p) => Math.max(Math.abs(p[0] - here[0]), Math.abs(p[1] - here[1])) / 2));
      const [a, b] = sides.map((p) => here.map((n, axis) => n + round * Math.sign(p[axis] - n)));
      out += `L${g(a[0])} ${g(a[1])}${round ? `Q${g(here[0])} ${g(here[1])} ${g(b[0])} ${g(b[1])}` : ""}`;
    }
    return `${out}L${g(points.at(-1)[0])} ${g(points.at(-1)[1])}`;
  }

  /** A small drawing in a drawing: this part holds one. */
  const holds = (x, y, ink) => `<g class="extra holds"><rect x="${g(x - 11)}" y="${g(y - 11)}" width="22" height="22" rx="5" fill="${ink.ink}" stroke="${ink.page}" stroke-width="3" paint-order="stroke"/>`
    + `<rect x="${g(x - 6.5)}" y="${g(y - 6.5)}" width="13" height="13" rx="2" fill="none" stroke="${ink.page}" stroke-width="1.6"/>`
    + `<rect x="${g(x - 2.6)}" y="${g(y - 2.6)}" width="5.2" height="5.2" rx="1" fill="${ink.page}"/></g>`;

  /** The sign of a box that needs causes, hanging at (x, y): all together, one is enough, or a number. */
  function gate(kind, words, x, y, look, ink) {
    const way = kind === "all" ? `M${g(x - 17)} ${g(y + 28)}V${g(y + 16)}A17 16 0 0 1 ${g(x + 17)} ${g(y + 16)}V${g(y + 28)}Z`
      : `M${g(x)} ${g(y)}C${g(x + 10)} ${g(y + 4)} ${g(x + 17)} ${g(y + 13)} ${g(x + 17)} ${g(y + 28)}Q${g(x)} ${g(y + 21)} ${g(x - 17)} ${g(y + 28)}C${g(x - 17)} ${g(y + 13)} ${g(x - 10)} ${g(y + 4)} ${g(x)} ${g(y)}Z`;
    return `<g class="gate"><path d="${way}" fill="${ink.box}" stroke="${ink.ink}" stroke-width="${g(Math.max(1.25, Math.min(2, look.line)))}" stroke-linejoin="round"/>${words ? text(x, y + 20, 11, 700, ink.ink, words, "middle") : ""}</g>`;
  }

  /** How far the darker side of a box hides an arrow that comes from below. */
  const hidden = (edge, away, bottom, tip, before) => (edge === "block" && !away && tip === bottom && before > tip ? SIDE : 0);
  /** The line of an area that has a line and no colour: a group, a row or a lane. */
  const rule = (look) => (look.ground === "fill" || look.ground === "none" ? "" : ` stroke="var(--rim)" stroke-width="1.25"${look.ground === "dash" ? ' stroke-dasharray="3 5" stroke-linecap="round"' : ""}`);

  return { BAR, RAIL, GLYPHS, SHAPE, g, safe, text, outline, block, shadow, frame, second, told, small, stamp, mark, body, bent, holds, gate, spread, dressed, filled, arrow, hidden, rule };
})();
if (typeof module === "object") module.exports = Shapes;
