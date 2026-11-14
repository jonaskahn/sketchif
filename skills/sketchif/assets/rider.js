/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The running icon: what moves on the arrows. This file measures if it is balanced, puts its middle on
 * the line, and draws it. `rider.py` measures in the same way, and `rider.test.js` compares both. */
const Rider = (() => {
  "use strict";
  const COUNT = { M: 2, L: 2, H: 1, V: 1, C: 6, S: 4, Q: 4, T: 2, A: 7, Z: 0 };
  const NAME = /[\s,]*([a-z])/iy, NUMBER = /[\s,]*([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)/iy, FLAG = /[\s,]*([01])/y;
  const BENDS = 8, ROW = 0.1, PEN = 1;   // points of a curve, height of a row, half of a line's width

  /* ---------- a path as lines and curves ---------- */

  /** An arc as curves. After the SVG standard, appendix "Elliptical arc implementation notes". */
  function arc(x0, y0, [rx, ry, turn, large, sweep, x, y]) {
    [rx, ry] = [Math.abs(rx), Math.abs(ry)];
    if (!rx || !ry || (x0 === x && y0 === y)) return [[x0, y0, x, y, x, y]];
    const phi = (turn * Math.PI) / 180, [cos, sin] = [Math.cos(phi), Math.sin(phi)], [dx, dy] = [(x0 - x) / 2, (y0 - y) / 2];
    const [px, py] = [cos * dx + sin * dy, cos * dy - sin * dx], much = Math.sqrt((px / rx) ** 2 + (py / ry) ** 2);
    if (much > 1) { rx *= much; ry *= much; }
    const under = (rx * py) ** 2 + (ry * px) ** 2, k = (large === sweep ? -1 : 1) * Math.sqrt(Math.max(0, ((rx * ry) ** 2 - under) / under));
    const [qx, qy] = [(k * rx * py) / ry, (-k * ry * px) / rx], cx = cos * qx - sin * qy + (x0 + x) / 2, cy = sin * qx + cos * qy + (y0 + y) / 2;
    const from = Math.atan2((py - qy) / ry, (px - qx) / rx);
    let way = Math.atan2((-py - qy) / ry, (-px - qx) / rx) - from;
    if (sweep && way < 0) way += 2 * Math.PI; else if (!sweep && way > 0) way -= 2 * Math.PI;
    const count = Math.max(1, Math.ceil(Math.abs(way) / (Math.PI / 2) - 1e-9)), step = way / count, far = (4 / 3) * Math.tan(step / 4);
    const put = (u, v) => [cx + cos * rx * u - sin * ry * v, cy + sin * rx * u + cos * ry * v];
    return Array.from({ length: count }, (_, n) => {
      const [a, b] = [from + n * step, from + (n + 1) * step];
      return [...put(Math.cos(a) - far * Math.sin(a), Math.sin(a) + far * Math.cos(a)), ...put(Math.cos(b) + far * Math.sin(b), Math.sin(b) - far * Math.cos(b)), ...put(Math.cos(b), Math.sin(b))];
    });
  }

  /** A path as pieces, each one { at: [x, y], ways, closed }. A way is [x, y], or a curve with six numbers. */
  function read(d) {
    const out = [];
    let i = 0, name = "", last = "", x = 0, y = 0, hx = 0, hy = 0;
    const take = (what) => { what.lastIndex = i; const found = what.exec(d); if (found) i = what.lastIndex; return found?.[1]; };
    for (;;) {
      const next = take(NAME);
      if (next) name = next; else if (name === "M" || name === "m") name = name === "M" ? "L" : "l";
      const key = name.toUpperCase(), own = [];
      if (!(key in COUNT) || (!next && key === "Z")) break;
      for (let n = 0; n < COUNT[key]; n += 1) own.push(Number(take(key === "A" && (n === 3 || n === 4) ? FLAG : NUMBER) ?? NaN));
      if (own.some(Number.isNaN)) break;
      if (name !== key) for (let n = key === "A" ? 5 : 0; n < own.length; n += 1) own[n] += key === "V" || (key !== "H" && (n - (key === "A" ? 5 : 0)) % 2) ? y : x;
      if (key === "M") { out.push({ at: own, ways: [], closed: false }); [x, y] = own; last = key; continue; }
      let piece = out.at(-1);
      if (!piece) break;
      if (key === "Z") { piece.closed = true; [x, y] = piece.at; last = key; continue; }
      if (piece.closed) { piece = { at: [x, y], ways: [], closed: false }; out.push(piece); }
      const mirror = (kinds) => (kinds.includes(last) ? [2 * x - hx, 2 * y - hy] : [x, y]);
      let ways;
      if (key === "H") ways = [[own[0], y]]; else if (key === "V") ways = [[x, own[0]]]; else if (key === "L") ways = [own];
      else if (key === "C") ways = [own]; else if (key === "S") ways = [[...mirror("CS"), ...own]]; else if (key === "A") ways = arc(x, y, own);
      else {
        const [qx, qy] = key === "Q" ? own : mirror("QT"), [ex, ey] = own.slice(-2);
        ways = [[x + (2 / 3) * (qx - x), y + (2 / 3) * (qy - y), ex + (2 / 3) * (qx - ex), ey + (2 / 3) * (qy - ey), ex, ey]];
        [hx, hy] = [qx, qy];
      }
      piece.ways.push(...ways);
      const end = ways.at(-1);
      if (key === "C" || key === "S") [hx, hy] = end.slice(2, 4);
      [x, y] = end.slice(-2); last = key;
    }
    return out;
  }

  /** The pieces after `move`, which gives each point its new place, as the text of a path. */
  function write(pieces, move = (x, y) => [x, y], digits = 2) {
    const pairs = (list) => { const out = []; for (let n = 0; n < list.length; n += 2) out.push(...move(list[n], list[n + 1]).map((one) => Number(one.toFixed(digits)))); return out.join(" "); };
    return pieces.map(({ at, ways, closed }) => `M${pairs(at)}${ways.map((way) => (way.length > 2 ? "C" : "L") + pairs(way)).join("")}${closed ? "z" : ""}`).join("");
  }

  /** The corners of each piece. A curve becomes a few straight steps. */
  const corners = (pieces) => pieces.map(({ at, ways, closed }) => {
    const out = [at];
    for (const way of ways) {
      const [ax, ay] = out.at(-1);
      if (way.length === 2) { out.push(way); continue; }
      const [bx, by, cx, cy, dx, dy] = way;
      for (let n = 1; n <= BENDS; n += 1) {
        const t = n / BENDS, u = 1 - t, [a, b, c, d] = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t];
        out.push([a * ax + b * bx + c * cx + d * dx, a * ay + b * by + c * cy + d * dy]);
      }
    }
    if (closed) out.push(at);
    return out;
  });

  /* ---------- the balance ---------- */

  /** Where the row at height `y` lies inside of the shape: [[from, to], ...], as "evenodd" fills it. */
  function filled(shapes, y) {
    const cuts = [];
    for (const list of shapes) list.forEach(([ax, ay], n) => { const [bx, by] = list[(n + 1) % list.length]; if ((ay <= y) !== (by <= y)) cuts.push(ax + ((y - ay) * (bx - ax)) / (by - ay)); });
    cuts.sort((a, b) => a - b);
    return cuts.flatMap((cut, n) => (n % 2 ? [[cuts[n - 1], cut]] : []));
  }
  /** The same for a drawn line with round ends. */
  function drawn(shapes, y) {
    const found = [];
    for (const list of shapes) for (let n = 0; n < Math.max(1, list.length - 1); n += 1) {
      const [ax, ay] = list[n], [bx, by] = list[n + 1] || list[n], long = Math.hypot(bx - ax, by - ay) || 1, [sx, sy] = [(-(by - ay) / long) * PEN, ((bx - ax) / long) * PEN], ends = [];
      for (const [cx, cy] of [[ax, ay], [bx, by]]) { const left = PEN * PEN - (y - cy) ** 2; if (left > 0) ends.push(cx - Math.sqrt(left), cx + Math.sqrt(left)); }
      ends.push(...filled([[[ax + sx, ay + sy], [bx + sx, by + sy], [bx - sx, by - sy], [ax - sx, ay - sy]]], y).flat());
      if (ends.length) found.push([Math.min(...ends), Math.max(...ends)]);
    }
    found.sort((a, b) => a[0] - b[0]);
    return found.reduce((out, [from, to]) => { const last = out.at(-1); if (last && from <= last[1]) last[1] = Math.max(last[1], to); else out.push([from, to]); return out; }, []);
  }
  const sum = (row) => row.reduce((all, [from, to]) => all + to - from, 0);
  const common = (one, two) => one.reduce((all, [a, b]) => two.reduce((more, [c, d]) => more + Math.max(0, Math.min(b, d) - Math.max(a, c)), all), 0);

  const known = new Map();
  /** The middle of the weight (`x`, `y`), how much is the same left and right (`sides`) and above and
   *  below (`over`), from 0 to 1, and the edges as `box`: [left, top, right, bottom]. */
  function balance({ path, line = false }) {
    const key = `${line} ${path}`;
    if (known.has(key)) return known.get(key);
    const shapes = corners(read(path)), all = shapes.flat(), air = line ? PEN : 0, at = (y) => (line ? drawn : filled)(shapes, y);
    const edge = (n, pick, more) => pick(...all.map((one) => one[n])) + more, box = all.length ? [edge(0, Math.min, -air), edge(1, Math.min, -air), edge(0, Math.max, air), edge(1, Math.max, air)] : [0, 0, 24, 24];
    let mass = 0, x = 0, y = 0, same = 0;
    const rows = Array.from({ length: Math.ceil((box[3] - box[1]) / ROW) }, (_, n) => box[1] + (n + 0.5) * ROW).map((high) => [high, at(high)]);
    for (const [high, row] of rows) { const now = sum(row); mass += now; y += high * now; x += row.reduce((more, [a, b]) => more + (b * b - a * a) / 2, 0); }
    if (mass < 1) { const none = { x: 12, y: 12, sides: 0, over: 0, box }; known.set(key, none); return none; }
    x /= mass; y /= mass;
    for (const [, row] of rows) same += common(row, row.map(([a, b]) => [2 * x - b, 2 * x - a]));
    let both = 0, whole = 0;
    for (let far = ROW / 2; far < Math.max(y - box[1], box[3] - y); far += ROW) { const [up, down] = [at(y - far), at(y + far)]; both += 2 * common(up, down); whole += sum(up) + sum(down); }
    const found = { x, y, sides: same / mass, over: both / whole, box };
    known.set(key, found);
    return found;
  }

  /** What is uneven: null, or the key of its words and how much is the same, in percent. An icon that
   *  turns goes back upside down, so it has to be the same above and below. One that doesn't turn goes
   *  in all four directions with the same picture. */
  function uneven(rider) {
    if (!rider.path) return null;
    const { sides, over } = balance(rider), least = rider.turn ? over : Math.min(sides, over);
    return least >= Rules.balanced ? null : [rider.turn ? "a_turns" : "a_stays", Math.floor(least * 100)];
  }

  /* ---------- draw it ---------- */
  const SVG = "http://www.w3.org/2000/svg";
  const make = (tag, given) => { const node = document.createElementNS(SVG, tag); for (const [name, value] of Object.entries(given)) node.setAttribute(name, value); return node; };
  const middle = (rider) => { const { x, y } = balance(rider); return `translate(${-x.toFixed(2)} ${-y.toFixed(2)})`; };
  /** The nodes of the icon, with its middle at 0 0. The style is under `.dot` in `viewer.css`. */
  function nodes(rider) {
    if (rider.copy) return [make("circle", { class: "halo", r: 12 }), make("image", { x: -12, y: -12, width: 24, height: 24, href: rider.copy }), make("circle", { class: "ring", r: 11.5 })];
    return (rider.line ? ["halo line", "trim line", "body line"] : ["halo", "body"]).map((kind) => make("path", { class: kind, d: rider.path, transform: middle(rider) }));
  }

  /** For the video: { rider, shape } or { rider, image }, when everything is loaded. */
  async function ready(rider) {
    if (!rider.copy) return { rider, shape: new Path2D(rider.path) };
    const image = Object.assign(new Image(), { src: rider.copy });
    await image.decode();
    return { rider, image };
  }
  /** Paint it on a canvas whose 0 0 is the middle of the icon. `c` has the colours. */
  function paint(pen, { rider, shape, image }, c) {
    pen.lineJoin = pen.lineCap = "round";
    if (image) {
      const round = (r) => { pen.beginPath(); pen.arc(0, 0, r, 0, 7); };
      round(12); pen.strokeStyle = c.page; pen.lineWidth = 5; pen.stroke();
      pen.drawImage(image, -12, -12, 24, 24);
      round(11.5); pen.strokeStyle = c.tip; pen.lineWidth = 1.6; pen.stroke();
      return;
    }
    const { x, y } = balance(rider), line = (colour, wide) => { pen.strokeStyle = colour; pen.lineWidth = wide; pen.stroke(shape); };
    pen.translate(-x, -y);
    if (rider.line) { pen.fillStyle = c.page; pen.fill(shape); line(c.page, 7); if (c.case) line(c.case, 3.8); line(c.signal, 2 * PEN); return; }
    pen.fillStyle = c.page; pen.fill(shape); line(c.page, 6.5);
    if (c.case) line(c.case, 1.6);
    pen.fillStyle = c.signal; pen.fill(shape, "evenodd");
  }

  return { read, write, balance, uneven, nodes, ready, paint, filled, corners };
})();
if (typeof module === "object") module.exports = Rider;
