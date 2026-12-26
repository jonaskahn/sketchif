/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The map as SVG, after somebody changed it in the page. The twin of `paint.py` and `legend.py`, letter by
 * letter. It draws only the plain form that the script writes into a page, and `wear.js` puts the look on. */
const Paint = (() => {
  "use strict";
  const { g, safe, rule } = Shapes, { box, GROUP_PAD, NAME_SIZE, KIND_SIZE, LABEL_SIZE, NAME_LINE, KIND_LINE, FACT_SIZE, FACT_LINE, FACT_GAP, MARK_ROOM, SCREEN_BAR } = Place;
  const WAIT = ` stroke-dasharray="${Rules.dash.wait}"`, EDGE = 36, LINE = 32, TITLE = 26, ASK = 15, WORDS = 13, EDGE_TAIL = 22;
  const FATES = [["stops", "draw_stops"], ["works differently", "draw_changes"], ["not known", "draw_nobody_said"]];
  const FONT = "system-ui, 'Segoe UI', Arial, sans-serif";

  /** What every page is drawn with before its look is on: see `BARE` in `page.py`. `groups` says how many
   *  groups have a colour of their own, and `icons` are the ones of the look. */
  const bare = (icons = {}) => ({ corner: 12, line: 2, shape: "round", edge: "line", side: "solid", ground: "fill", run: "line", number: "round", bend: 10, head: 1, fills: [], zones: [], colour: "group", logos: "real", sign: [["ink", "M0 0h48v48h-48z"]], icons });
  const ink = Object.fromEntries(["zone", "box", "rim", "page", "ink", "signal", "quiet", "line", "soft", "case", "tip", "pale", "on", "alarm"].map((name) => [name, `var(--${name})`]));
  const inks = (groups) => Object.assign({ ...ink }, ...Array.from({ length: groups }, (_, n) => ({ [`zone${n}`]: `var(--zone${n})`, [`tile${n}`]: `var(--tile${n})`, [`soft${n}`]: `var(--soft${n})` })));

  const text = (x, y, size, weight, colour, words, { anchor = "start", font = "", fit } = {}) => Shapes.text(x, y, size, weight, colour, words, anchor, font, fit);
  const numberOn = (x, y, number) => { const size = number.length < 3 ? 12 : 9.5; return text(x, y + (size === 12 ? 4.3 : 3.4), size, 700, ink.on, number, { anchor: "middle" }); };
  const rect = (one, fill, round = 0, more = "") => `<rect x="${g(one.x)}" y="${g(one.y)}" width="${g(one.w)}" height="${g(one.h)}" rx="${round}" fill="${fill}"${more}/>`;
  const thin = (way, colour, wide, dash = "") => `<path class="case" d="${way}" fill="none" stroke="${ink.case}" stroke-width="${g(wide + 3)}"${dash}/>`;

  /* ---------- the whole picture ---------- */

  /** The map of one drawing. `own` has what belongs to the whole page: the icons of the look, how many groups
   *  have a colour, and the other looks, whose signs wait hidden in the legend. */
  function map(drawing, shown, own = {}) {
    const sheet = say.rtl ? across(shown) : shown, look = bare(own.icons), colours = inks(own.groups ?? drawing.groups.size), ground = new Ground(drawing, sheet, colours), { numbers, answers, fates } = drawing, ask = drawing.source.question || "";
    const frame = Sheet.frame(sheet), [head, above] = title(drawing.title, ask, frame, look), [foot, below] = legend(drawing, sheet, frame, look, own.looks || []);
    const inner = box(frame.x, frame.y, frame.w, frame.h + below), full = box(frame.x, frame.y - above, frame.w, frame.h + above + below), { lines } = sheet;
    return [
      start(inner, full, look, "map", drawing.title, describe(drawing), iconsOf(drawing)),
      `<g class="title" display="none"${again(drawing.title, ask, frame)}>${head}</g><g class="legend">${foot}</g>`,
      '<g class="groups">', ...[...sheet.borders].map(([id, one]) => group(drawing.groups.get(id), one, ground)),
      '</g><g class="links">', ...[...lines.keys()].sort((a, b) => numbers.has(a) - numbers.has(b)).map((key) => arrow(drawing.links.get(key), lines.get(key), look, numbers.has(key), answers.has(key))),
      ...crossings(lines).map(([one, two, at]) => bridge(sheet, numbers, ground, look, one, two, at)),
      '</g><g class="labels">', ...[...sheet.labels].map(([key, one]) => label(drawing.links.get(key), one, ground, sheet.keys.get(key), numbers.get(key) || [], look)),
      '</g><g class="parts">', ...[...sheet.boxes].map(([id, one]) => part(drawing, drawing.parts.get(id), one, look, ground.ink, ground, fates.get(id), true)),
      "</g></svg>",
    ].join("");
  }
  /** The same boxes, arrows and words in the mirror, on the same paper. */
  function across(sheet) {
    const frame = Sheet.frame(sheet), middle = 2 * frame.x + frame.w, all = (table) => new Map([...table].map(([key, one]) => [key, box(middle - one.x - one.w, one.y, one.w, one.h)]));
    return { ...sheet, boxes: all(sheet.boxes), borders: all(sheet.borders), labels: all(sheet.labels), lines: new Map([...sheet.lines].map(([key, line]) => [key, line.map(([x, y]) => [middle - x, y])])) };
  }
  const iconsOf = (drawing, some) => [...drawing.parts.values()].filter((one) => !some || some.includes(one.id)).map((one) => one.icon);

  /** The start of a picture. `full` is the part that a saved file shows, with the title. */
  function start(shown, full, look, id, name, said, icons) {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${g(shown.x)} ${g(shown.y)} ${g(shown.w)} ${g(shown.h)}" width="${g(shown.w)}" height="${g(shown.h)}" data-full="${g(full.x)} ${g(full.y)} ${g(full.w)} ${g(full.h)}" `
      + `${say.language === "en" ? "" : `lang="${say.language}" xml:lang="${say.language}" `}${say.rtl ? 'direction="ltr" ' : ""}role="img" aria-labelledby="${id}-t ${id}-d" font-family="${safe(FONT)}"><title id="${id}-t">${safe(name)}</title><desc id="${id}-d">${safe(said)}</desc>`
      + `<rect class="page" x="${g(full.x)}" y="${g(full.y)}" width="${g(full.w)}" height="${g(full.h)}" fill="${ink.page}"/><g class="credit">${text(full.right - 14, full.bottom - 12, 10, 400, ink.quiet, credits(look, icons), { anchor: "end" })}</g>`;
  }
  /** The words that the owners of the logos in this picture ask for. */
  const credits = ({ icons }, shown) => [...new Set(Object.keys(icons).filter((name) => shown.includes(name)).map((name) => icons[name]?.credit).filter(Boolean))].join(" | ").replace(/\.? \| /g, ". ");
  /** What a page needs to set the title again, when another look has bigger letters. */
  const again = (name, question, frame) => ` data-name="${safe(name)}" data-ask="${safe(question)}" data-y="${g(frame.y)}"`;

  /** The drawing in words, for people who can't see it. */
  function describe({ parts, links }) {
    const names = new Map([...parts].map(([id, one]) => [id, one.tally ? `${one.name} (${one.tally.words})` : one.name]));
    const all = [...links.values()].map((link) => say("a_to_b", { a: names.get(link.start), b: names.get(link.end) }) + (link.words ? ` (${link.words})` : ""));
    return say.sentences([say("draw_parts", { n: names.size, x: say.list([...names.values()]) }), say("draw_links", { n: all.length, x: say.list(all, true) })]);
  }

  /** The colour behind a point. A group inside a group is light again, so both can be seen. */
  class Ground {
    constructor(drawing, sheet, colours) {
      const depth = (id) => (id ? 1 + depth(drawing.groups.get(id).group) : 0);
      this.ink = colours; this.fill = new Map(); this.areas = [];
      if (!sheet) return;
      [...drawing.groups.keys()].forEach((id, n) => this.fill.set(id, depth(id) % 2 ? colours[`zone${n}`] || colours.zone : colours.page));
      this.areas = [...sheet.borders.keys()].sort((a, b) => depth(a) - depth(b)).map((id) => [sheet.borders.get(id), this.fill.get(id)]);
    }
    at([x, y]) { return this.areas.filter(([one]) => one.x < x && x < one.right && one.y < y && y < one.bottom).at(-1)?.[1] || ink.page; }
    /** A patch that hides a line and looks like the ground, also across a group's border. */
    under(one, round = 3) {
      const first = this.areas.findLastIndex(([area]) => area.x <= one.x && one.right <= area.right && area.y <= one.y && one.bottom <= area.bottom), out = [rect(one, first < 0 ? ink.page : this.areas[first][1], round)];
      for (const [area, own] of this.areas.slice(first + 1)) {
        const x = Math.max(one.x, area.x), y = Math.max(one.y, area.y), right = Math.min(one.right, area.right), bottom = Math.min(one.bottom, area.bottom);
        if (x < right && y < bottom) out.push(rect(box(x, y, right - x, bottom - y), own));
      }
      return out.join("");
    }
  }

  function group({ id, name }, one, ground) {
    const x = one.x + GROUP_PAD, y = one.y + Place.TITLE_TOP;
    return `<g class="group" data-group="${id}">${rect(one, ground.fill.get(id), 17)}<rect x="${x}" y="${y}" width="11" height="11" rx="3" fill="${ink.ink}"/>`
      + `${text(x + 19, y + 11, Place.TITLE_SIZE, 700, ink.ink, name, { font: FONT, fit: ["group", one.right - x - 24] })}</g>`;
  }

  /* ---------- arrows ---------- */

  /** An arrow. The big head is where something goes in. A small one at the start says that an answer comes back. */
  function arrow(link, line, look, main, back) {
    const colour = main ? ink.signal : ink.line, { way, wide, head, tail, out, into } = Shapes.arrow(line, look, main, back), dash = link.waits ? "" : WAIT, tip = line.at(-1);
    const top = (name, d, [x, y]) => `<path class="${name}" d="${d}" data-tip="${x} ${y}" fill="${colour}" stroke="${main ? ink.tip : colour}" stroke-width="1.5" stroke-linejoin="round"/>`;
    const stub = (name, d) => `<path class="stub ${name}" d="${d}" stroke="${colour}" stroke-width="${g(wide)}" opacity="0"/>`;
    return `<g class="link${main ? " main" : ""}" data-link="${safe(link.key)}" data-way="${line.map(([x, y]) => `${g(x)},${g(y)}`).join(" ")}">${main ? thin(way, colour, wide, dash) : ""}<path class="line" d="${way}" `
      + `fill="none" stroke="${colour}" stroke-width="${g(wide)}"${dash}/>${top("head", head, tip)}${back ? top("tail", tail, line[0]) + stub("out", out) + stub("into", into) : ""}</g>`;
  }
  /** Every place where two arrows cross: [[link, other link, [x, y]]]. */
  function crossings(lines) {
    const flat = new Map(), upright = new Map(), keys = [...lines.keys()], out = [];
    for (const [key, line] of lines) {
      flat.set(key, []); upright.set(key, []);
      for (let i = 1; i < line.length; i += 1) {
        const a = line[i - 1], b = line[i], level = a[1] === b[1], ends = level ? [a[0], b[0]] : [a[1], b[1]];
        (level ? flat : upright).get(key).push([a[level ? 1 : 0], Math.min(...ends), Math.max(...ends)]);
      }
    }
    keys.forEach((one, i) => { for (const two of keys.slice(i + 1)) for (const [level, stand] of [[one, two], [two, one]]) for (const [y, left, right] of flat.get(level)) for (const [x, top, bottom] of upright.get(stand)) if (left < x && x < right && top < y && y < bottom) out.push([one, two, [x, y]]); });
    return out;
  }
  /** Where two arrows cross, the main run goes over the other one. Or else the upright one. */
  function bridge(sheet, numbers, ground, look, one, two, [x, y]) {
    const line = sheet.lines.get(one), stands = line.some((b, i) => i && line[i - 1][0] === x && b[0] === x && Math.min(line[i - 1][1], b[1]) < y && y < Math.max(line[i - 1][1], b[1]));
    const upright = stands ? one : two, over = numbers.has(one) === numbers.has(two) ? upright : numbers.has(one) ? one : two, main = numbers.has(over), wide = main ? 3.5 : 1.75, gap = wide / 2 + 4;
    const [patch, way] = over === upright ? [box(x - gap, y - 4, 2 * gap, 8), `M${x} ${y - 5}V${y + 5}`] : [box(x - 4, y - gap, 8, 2 * gap), `M${x - 5} ${y}H${x + 5}`];
    return `<g class="bridge${main ? " main" : ""}" data-link="${safe(over)}">${ground.under(patch, 0)}<path class="line" d="${way}" stroke="${main ? ink.signal : ink.line}" stroke-width="${g(wide)}"/></g>`;
  }
  /** The words on an arrow, after the numbers of its steps in the main run. */
  function label(link, one, ground, letter, steps, look) {
    const y = one.y + one.h / 2, out = [`<g class="label" data-link="${safe(link.key)}">${ground.under(one)}`];
    let left = one.x + 10 + (letter || link.words ? 0 : 2);
    for (const n of steps) { out.push(`<g class="num">${Shapes.stamp(left + 9, y, 10, look, ink)}${numberOn(left + 9, y, n)}</g>`); left += Place.NUMBER; }
    const x = (left + one.right - 10) / 2;
    if (letter) out.push(`<circle cx="${g(x)}" cy="${g(y)}" r="10" fill="${ink.page}" stroke="${ink.line}" stroke-width="1.5"/>`);
    if (letter || link.words) out.push(text(x, y + 4.5, LABEL_SIZE, letter ? 700 : steps.length ? 600 : 400, ink.ink, letter || link.words, { anchor: "middle", fit: letter ? null : ["label", one.right - 9 - left] }));
    return `${out.join("")}</g>`;
  }

  /* ---------- boxes ---------- */

  /** The box of a part with its words. `below`: there is room under it for the sign of what it needs. */
  function part(drawing, one, at, look, colours, ground, fate, below = false) {
    const { names, kinds, fact } = Place.words(one, drawing.show), order = [...drawing.groups.keys()].indexOf(one.group), number = order < 0 ? null : order, dark = Shapes.filled(one, look);
    const bold = dark ? ink.page : ink.ink, quiet = dark ? ink.pale : ink.quiet, screen = one.mark === "screen" && !one.outside ? SCREEN_BAR : 0, tall = names.length * NAME_LINE + kinds.length * KIND_LINE + (fact.length ? FACT_GAP + fact.length * FACT_LINE : 0);
    const [right, reasons] = Counts.room(one), low = reasons && at.h - Place.high(one, drawing.show), x = at.x + MARK_ROOM, tail = one.mark === "queue" && !one.outside, room = at.w - right - MARK_ROOM - (tail ? 36 : 14);
    let y = at.y + screen + (at.h - low - screen - tall) / 2;
    const out = [`<g class="part" data-part="${one.id}"${right || low ? ` data-taken="${g(right)} ${g(low)}"` : ""}>`, Shapes.body(one, number, at, look, colours, ground.at(at.middle))];
    names.forEach((line, i) => out.push(text(x, y + i * NAME_LINE + 14, NAME_SIZE, 700, bold, line, { fit: ["name", room] })));
    y += names.length * NAME_LINE;
    kinds.forEach((line, i) => out.push(text(x, y + i * KIND_LINE + 12, KIND_SIZE, 400, quiet, line, { fit: ["kind", room] })));
    y += kinds.length * KIND_LINE + FACT_GAP;
    const known = one.facts.some((each) => each.name === drawing.show && each.value), gap = dark ? bold : ink.alarm;
    fact.forEach((line, i) => out.push(text(x, y + i * FACT_LINE + 12, FACT_SIZE, 600, known ? bold : gap, line, { fit: ["fact", room] })));
    if (one.tally) {
      const size = Counts.size(one), sure = one.tally.number !== null, edge = at.right - (tail ? EDGE_TAIL : 0);
      out.push(`<g class="tally">${text(edge - Counts.EDGE, at.y + screen + (at.h - low - screen) / 2 + size * 0.36, size, sure ? 700 : 600, sure ? bold : gap, one.tally.words, { anchor: "end" })}</g>`);
    }
    if (low) out.push(why(one, at, low, bold, quiet, gap));
    if (fate && fate !== "works") out.push(fateMark(at.right - 4, at.y + 4, fate));
    const sign = below && Causes.sign(drawing.causes, one.id);
    if (sign) out.push(Shapes.gate(...sign, at.middle[0], at.bottom, look, ink));
    if (one.inside) out.push(Shapes.holds(at.right - 5, at.bottom - 4, ink));
    return `${out.join("")}</g>`;
  }

  /** Why people left here: a thin line, and the numbers in front of their reasons. */
  function why(one, at, below, colour, quiet, gap) {
    const x = at.x + MARK_ROOM, first = x + Counts.column(one), right = at.right - 14, top = at.bottom - below, out = [`<path d="M${g(x)} ${g(top - 1)}H${g(right)}" stroke="${ink.rim}" stroke-width="1"/>`];
    Counts.rows(one).forEach(([number, words], n) => {
      const low = top + Counts.GAP / 2 + n * Counts.REASON_LINE + 8, from = first + (first > x ? Counts.BETWEEN : 0);
      if (number) out.push(text(first, low, Counts.REASON_SIZE, 700, colour, number, { anchor: "end" }));
      out.push(text(from, low, Counts.REASON_SIZE, 400, one.reasons?.size ? quiet : gap, words, { fit: one.reasons?.size ? ["reason", right - from] : null }));
    });
    return `<g class="reasons">${out.join("")}</g>`;
  }
  /** What the main run does without a part: it stops, it goes on but changes, or nobody knows. */
  function fateMark(x, y, result) {
    const out = `<g class="fate ${result.replace(" ", "-")}"><circle cx="${g(x)}" cy="${g(y)}" r="13.5" fill="${ink.page}"/>`;
    if (result === "stops") return `${out}<circle cx="${g(x)}" cy="${g(y)}" r="10.5" fill="${ink.signal}" stroke="${ink.tip}" stroke-width="1"/><rect x="${g(x - 4)}" y="${g(y - 4)}" width="8" height="8" fill="${ink.on}"/></g>`;
    if (result === "not known") return `${out}<circle cx="${g(x)}" cy="${g(y)}" r="10" fill="${ink.page}" stroke="${ink.tip}" stroke-width="2"/>${text(x, y + 5, 14, 700, ink.tip, say("unknown_sign"), { anchor: "middle" })}</g>`;
    return `${out}<circle cx="${g(x)}" cy="${g(y)}" r="10" fill="${ink.page}" stroke="${ink.ink}" stroke-width="2"/><path d="M${g(x - 3)} ${g(y - 4.5)}L${g(x + 5)} ${g(y)}L${g(x - 3)} ${g(y + 4.5)}Z" fill="${ink.ink}"/></g>`;
  }

  /* ---------- the title and the legend ---------- */

  /** The title and the question above a frame: [svg, height]. */
  function title(name, question, frame, look) {
    const room = frame.w - 2 * EDGE - 60, names = Text.wrap(name, TITLE, room), asks = question ? Text.wrap(question, ASK, room) : [], high = Place.round(EDGE + Math.max(44, 31 * names.length + 21 * asks.length) - 6);
    const x = frame.x + EDGE, y = frame.y - high + EDGE;
    return [`<g class="sign" transform="translate(${x} ${y}) scale(0.9167)"><path d="M0 0h48v48h-48z" fill="${ink.ink}"/></g>`
      + names.map((line, i) => text(x + 60, y + 31 * 0.72 + 31 * i, TITLE, 700, ink.ink, line, { font: FONT, fit: ["title", room] })).join("")
      + asks.map((line, i) => text(x + 60, y + 31 * names.length + 13 + 21 * i, ASK, 400, ink.quiet, line, { fit: ["ask", room] })).join(""), high];
  }

  /** Only the signs that this drawing uses, and the words that had no room: [svg, height]. */
  function legend(drawing, sheet, frame, look, looks) {
    const wide = frame.w, signs = signsOf(drawing, look, looks), names = lost(drawing, sheet, wide - 2 * EDGE), left = frame.x + EDGE, right = frame.right - EDGE, top = frame.bottom;
    if (!signs.length && !names.length) return ["", 0];
    const out = [`<path d="M${left} ${top}H${right}" stroke="${ink.rim}" stroke-width="1.5"/>`];
    let x = left, y = top + LINE;
    for (const [room, draw, words, role, hidden] of signs) {
      const far = room + Text.width(words, WORDS);
      if (x > left && x + far > right) { x = left; y += LINE; }
      const own = draw(x, y) + text(x + room, y + 4.5, WORDS, 400, ink.quiet, words, { fit: ["sign", far - room + 10] });
      out.push(role ? `<g class="role" data-role="${role}" data-at="${g(x)} ${g(y)}"${hidden ? ' display="none"' : ""}>${own}</g>` : own);
      x += Place.round(far + 24);
    }
    y += signs.length ? LINE : 0;
    names.forEach((line, i) => out.push(text(left, y + 4.5 + 20 * i, LABEL_SIZE, 400, ink.ink, line, { fit: ["key", wide - 2 * EDGE] })));
    return [out.join(""), y + 20 * names.length + 4 - top];
  }
  function signsOf(drawing, look, looks) {
    const { main, parts, links, numbers, answers, fates, causes } = drawing, all = [...parts.values()], out = [];
    const line = (colour, wide, dash = "") => (x, y) => `${colour === ink.signal ? thin(`M${x} ${y}h30`, colour, wide, dash) : ""}<path d="M${x} ${y}h30" stroke="${colour}" stroke-width="${g(wide)}"${dash}/>`;
    if (main && numbers.size) out.push([40, line(ink.signal, 3.5), main.name]);
    if (main?.splits.some((split) => split.kind === "together")) out.push([54, (x, y) => ["2a", "2b"].map((number, n) => Shapes.stamp(x + 10 + 22 * n, y, 10, look, ink) + numberOn(x + 10 + 22 * n, y, number)).join(""), say("draw_same_number")]);
    if (answers.size) out.push([43, (x, y) => `<path d="M${x + 6} ${y}h15" stroke="${ink.line}" stroke-width="1.75"/><path d="M${x + 33} ${y}l-13 -7.4v14.8Z" fill="${ink.line}"/><path d="M${x} ${y}l7.8 -4.4v8.8Z" fill="${ink.line}"/>`, say("draw_answer")]);
    if ([...links.values()].some((link) => !link.waits)) out.push([40, line(ink.line, 1.75, WAIT), say("draw_sends")]);
    if (all.some((one) => one.inside)) out.push([34, (x, y) => Shapes.holds(x + 12, y, ink), say("draw_holds")]);
    if (all.some((one) => one.outside)) out.push([38, (x, y) => `<rect x="${x}" y="${y - 9}" width="28" height="18" rx="5" fill="none" stroke="${ink.ink}" stroke-width="1.5" stroke-dasharray="${Rules.dash.outside}"/>`, say("draw_not_ours")]);
    for (const [kind, short, words] of Causes.signs(causes, say)) out.push([44, (x, y) => Shapes.gate(kind, short, x + 17, y - 15, look, ink), words]);
    const now = Shapes.told(all, look), seen = new Set(fates.values());
    for (const [role, how] of Object.entries(now)) out.push([38, (x, y) => Shapes.small(role, how, x, y, look, ink), say(`draw_is_${role}`), role, false]);
    let first = say("draw_without_this");
    for (const [result, key] of FATES) {
      if (!seen.has(result)) continue;
      const before = first, room = 32 + (before ? Text.width(before, WORDS) + 12 : 0);
      out.push([room, (x, y) => (before ? text(x, y + 4.5, WORDS, 700, ink.ink, before, { fit: ["sign", room - 36] }) : "") + fateMark(x + room - 19, y, result), say(key)]);
      first = "";
    }
    const later = new Set(looks.flatMap((one) => Object.keys(Shapes.told(all, one))));
    for (const role of Rules.told) if (later.has(role) && !now[role]) out.push([38, () => "", say(`draw_is_${role}`), role, true]);
    return out;
  }
  function lost(drawing, sheet, room) {
    return [...sheet.keys].flatMap(([key, letter]) => {
      const link = drawing.links.get(key), ends = say("a_to_b", { a: drawing.parts.get(link.start).name, b: drawing.parts.get(link.end).name }), steps = sheet.labels.has(key) ? [] : (drawing.numbers.get(key) || []).map((n) => say("draw_step", { n }));
      const said = say.list([link.words, ...steps].filter(Boolean));
      return said ? Text.wrap(`${letter || ends}: ${said}`, LABEL_SIZE, room) : [];
    });
  }

  /** What the other views draw with: the same signs, and the same paper. */
  return { EDGE, WORDS, FONT, WAIT, ink, inks, bare, text, numberOn, thin, rect, map, part, Ground, start, again, title, iconsOf, fateMark };
})();
if (typeof module === "object") module.exports = Paint;
