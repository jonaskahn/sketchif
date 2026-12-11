/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Files for other tools, in the look that people see: draw.io and Mermaid. The script writes
 * the same ones (`worn.py`, `drawio.py`, `mermaid.py`), and a test compares
 * them letter by letter. `scene.py` puts what a map shows into the page, once and without colours. */
const Others = (() => {
  "use strict";
  const { g } = Shapes, STRIPS = Rules.strips;
  const line = (text) => String(text ?? "").trim().split(/\s+/u).join(" ");
  const whole = (n) => Math.floor(n + 0.5);
  /** The data as the script reads it: every part, group and link in its full form, by id. */
  function opened({ id, source, scene }) {
    const { links, runs } = Runs.open(source), groups = new Map(Object.entries(source.groups || {}).map(([key, one]) => [key, { name: key, ...(typeof one === "string" ? { name: one } : one) }]));
    const parts = new Map(Object.keys(source.parts).map((key) => [key, { ...Wear.whole(source, key), inside: source.parts[key].inside }]));
    return { id, source, scene, links, runs, groups, parts, title: source.title || "Untitled", order: { parts: [...parts.keys()], groups: [...groups.keys()] } };
  }
  const run = (one) => one.runs.values().next().value;
  /** All drawings of a page, the big one first. A smaller one without a title has the name of the box that holds it. */
  function all(levels) {
    const out = levels.map(opened);
    for (const one of out.slice(1)) one.title = one.source.title || out.flatMap(({ parts }) => [...parts.values()]).find((part) => part.inside === one.id)?.name || one.id;
    return out;
  }

  /* ---------- a look on the boxes ---------- */
  const AIR = 8;
  /** The colours of one map. The shapes of a box are the ones of the page, taken apart: its fill and its
   *  edge become a shape of the other tool, and what lies over it a small picture. */
  function worn(one, look, c) {
    const ground = (id) => {
      let depth = 0;
      for (let up = id ?? null; up !== null; up = one.groups.get(up).in ?? null) depth += 1;
      return look.ground !== "fill" || !(depth % 2) ? c.page : c[`zone${one.order.groups.indexOf(id)}`] || c.zone;
    };
    const title = (id) => (look.zones.length ? Skin.wordsOn(ground(id), c) : c.ink);
    function part(id, box = { x: 0, y: 0, w: 168, h: 72 }) {
      const about = one.parts.get(id), own = Shapes.dressed(about, look, c, one.order), n = one.order.groups.indexOf(about.group);
      const [, behind, form, pen, over] = /^(.*?)<(?:rect|path) ([^>]*)class="box" ([^>]*)\/>(.*)$/s.exec(Shapes.body(about, n < 0 ? null : n, box, look, own, ground(about.group)));
      const said = Object.fromEntries([...`${form}${pen}`.matchAll(/([\w-]+)="([^"]*)"/g)].map(([, name, value]) => [name, value])), dark = Shapes.filled(about, look);
      const LOGO = /<image x="([^"]*)" y="([^"]*)"[^>]*\/>/, LETTERS = /<text x="([^"]*)" y="([^"]*)" font-size="([^"]*)" [^>]*fill="([^"]*)"[^>]*>([^<]*)<\/text>/;
      return {
        fill: said.fill, edge: said.stroke, line: Number(said["stroke-width"]), round: Number(said.rx || 0), dash: about.outside, behind, over: over.replace(LOGO, "").replace(LETTERS, ""),
        ink: dark ? c.page : own.ink, quiet: dark ? c.pale : own.quiet, alarm: dark ? c.page : own.alarm, strong: own.edge || c.ink,
        logo: LOGO.exec(over)?.slice(1, 3).map(Number), letters: LETTERS.exec(over)?.slice(1).map((value, i) => (i < 3 ? Number(value) : value)), icon: look.icons[about.icon],
      };
    }
    return { ground, title, part };
  }
  const base64 = (text) => btoa(Array.from(new TextEncoder().encode(text), (byte) => String.fromCharCode(byte)).join(""));
  /** Some shapes as a closed picture, with a little air around the box. */
  function picture(shapes, box, air = AIR) {
    const [x, y, w, h] = [box.x - air, box.y - air, box.w + 2 * air, box.h + 2 * air].map(g);
    return `data:image/svg+xml;base64,${base64(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="${x} ${y} ${w} ${h}">${shapes}</svg>`)}`;
  }
  /** The sign of the look, or the logo that stands for it. */
  function signOf(look, c) {
    if (look.sign.icon) return look.icons[look.sign.icon].copy;
    const pen = (colour, wide) => (wide ? `fill="none" stroke="${colour}" stroke-width="${g(wide)}" stroke-linecap="round" stroke-linejoin="round"` : `fill="${colour}"`);
    return look.sign.length ? picture(`<g class="sign" transform="translate(0 0) scale(1.0000)">${look.sign.map(([colour, d, wide]) => `<path d="${Shapes.safe(d)}" ${pen(c[colour] || c.ink, wide)}/>`).join("")}</g>`, { x: 0, y: 0, w: 48, h: 48 }, 0) : "";
  }
  /** The step numbers of the main run in front of the name of an arrow, like "1, 5: HTTPS". */
  const label = ({ steps = [], words }) => [steps.join(", "), words].filter(Boolean).join(": ");

  /* ---------- Mermaid ---------- */
  const SHAPES = { work: ['["', '"]'], screen: ['[/"', '"/]'], door: ['{{"', '"}}'], queue: ['[["', '"]]'], store: ['[("', '")]'], person: ['(["', '"])'], question: ['{"', '"}'] };
  const KEPT = /^(end|graph|flowchart|subgraph|style|linkstyle|classdef|class|click|call|href|direction|default|interpolate|accdescr|acctitle)\b/i;
  const safe = (text) => [...line(text)].map((char) => ({ "#": "#35;", '"': "#quot;", "<": "#lt;", ">": "#gt;", "`": "#96;" }[char] || char)).join("");
  function flowchart(one, look, c) {
    const names = new Map(), taken = new Set(), name = (id) => names.get(id), wear = worn(one, look, c), full = new Set(), out = [];
    for (const key of [...one.order.parts, ...one.order.groups.map((id) => `group ${id}`)]) {
      let now = key.replace(/^group /, "").replace(/-(?=-|$)/g, "_").replace(/[^A-Za-z0-9_-]/g, "_");
      if (KEPT.test(now)) now = `the_${now}`;
      while (taken.has(now)) now += "_";
      taken.add(now); names.set(key, now);
    }
    for (const part of one.parts.values()) for (let up = part.group; up !== null; up = one.groups.get(up).in ?? null) full.add(up);
    const words = (part) => {
      const { fact = [], tally, why = [], sign } = one.scene.parts[part.id], [kind, much = ""] = sign || [], [n, m] = much.split("/");
      return [part.name, part.kind, ...fact, tally?.[0], ...why.map((row) => row.filter(Boolean).join(" ")), sign && say(`draw_needs_${kind}`, { n, m })].filter(Boolean).map(safe).join("<br>");
    };
    const scope = (group, pad) => {
      for (const part of one.parts.values()) if (part.group === group) out.push(`${pad}${name(part.id)}${SHAPES[part.mark][0]}${words(part)}${SHAPES[part.mark][1]}`);
      for (const [id, about] of one.groups) if ((about.in ?? null) === group && full.has(id)) { out.push(`${pad}subgraph ${name(`group ${id}`)}["${safe(about.name)}"]`); scope(id, `${pad}  `); out.push(`${pad}end`); }
    };
    scope(null, "  ");
    const keys = [...one.links.keys()], shown = one.scene.links;
    for (const link of one.links.values()) {
      const said = label(shown[link.key]), arrow = `${shown[link.key].back ? "<" : ""}${link.waits === false ? "-.->" : "-->"}`;
      out.push(`  ${name(link.start)} ${arrow}${said ? `|"${safe(said)}"|` : ""} ${name(link.end)}`);
    }
    for (const id of one.order.parts) {
      const own = wear.part(id), edge = ["none", "shadow"].includes(look.edge) && !own.dash ? "none" : own.strong;
      out.push(`  style ${name(id)} fill:${own.fill},color:${own.ink},stroke:${edge},stroke-width:${g(Math.max(1, own.line))}px${own.dash ? ",stroke-dasharray:6 4" : ""}`);
    }
    for (const id of one.order.groups) if (full.has(id)) out.push(`  style ${name(`group ${id}`)} fill:${wear.ground(id)},color:${wear.title(id)},stroke:${["line", "dash"].includes(look.ground) ? c.rim : "none"}`);
    const main = keys.map((key, n) => (shown[key].steps ? n : null)).filter((n) => n !== null);
    if (main.length) out.push(`  linkStyle ${main.join(",")} stroke:${c.tip},stroke-width:${g(Math.max(1, look.line) * 1.75)}px`);
    const colours = { background: c.page, primaryColor: c.box, primaryTextColor: c.ink, primaryBorderColor: c.ink, lineColor: c.line, clusterBkg: c.zone, clusterBorder: c.rim, edgeLabelBackground: c.page, titleColor: c.ink, fontFamily: look.font.text };
    const theme = ["---", "config:", "  theme: base", "  flowchart:", "    curve: linear", "  themeVariables:", ...Object.entries(colours).map(([key, value]) => `    ${key}: "${value}"`), "---"];
    return `${[...theme, "flowchart LR", ...out].join("\n")}\n`;
  }
  /** One drawing is plain Mermaid. With smaller ones inside, it's a text for a README, with a block for each. */
  function mermaid(levels, look, c) {
    const [first, ...rest] = all(levels), block = (one) => `\`\`\`mermaid\n${flowchart(one, look, c)}\`\`\``;
    if (!rest.length) return flowchart(first, look, c);
    return `${[`## ${line(first.title)}`, "", block(first), ...rest.flatMap((one) => ["", `### ${line(one.title)}`, "", block(one)])].join("\n")}\n`;
  }

  /* ---------- draw.io ---------- */
  const TAGS = { in: "M7 11h10M13 7l4 4-4 4", out: "M7 11h10M13 7l4 4-4 4", both: "M7 11h10M10 7.5L6.500 11l3.500 3.500M14 7.5l3.500 3.500-3.500 3.500" };
  const OWN = ["id", "label", "placeholders", "placeholder", "tooltip", "link", "linktarget", "tags", "note", "enters", "leaves", "answer"];
  const FIRST = "A-Z_a-z\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02ff\\u0370-\\u037d\\u037f-\\u1fff\\u200c\\u200d\\u2070-\\u218f\\u2c00-\\u2fef\\u3001-\\ud7ff\\uf900-\\ufdcf\\ufdf0-\\ufffd\\u{10000}-\\u{effff}";
  const START = new RegExp(`^[${FIRST}]`, "u"), STRANGE = new RegExp(`[^${FIRST}0-9\\u00b7\\u0300-\\u036f\\u203f\\u2040]`, "gu");
  const quoted = (value) => String(typeof value === "number" ? g(value) : value).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]/g, "")
    .replace(/[&<>"\n\r\t]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "\n": "&#10;", "\r": "&#13;", "\t": "&#9;" })[char]);
  const tag = (name, fields, inner = "") => `<${name}${Object.entries(fields).map(([key, value]) => ` ${key}="${quoted(value)}"`).join("")}${inner ? `>${inner}</${name}>` : "/>"}`;
  const html = (text) => line(text).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
  const family = (font) => font.split(",").map((name) => name.trim().replace(/^['"]+|['"]+$/g, "")).join(",");
  const div = ({ text, colour, size, weight, font }) => `<div style="font-size:${g(size)}px;font-weight:${weight};font-family:${font.split(",").map((name) => (/[^\p{L}\p{N}_]/u.test(name) && name !== "sans-serif" ? `'${name}'` : name)).join(",")};color:${colour}">${html(text)}</div>`;
  const styled = (style) => Object.entries(style).map(([name, value]) => (value === null ? `${name};` : `${name}=${typeof value === "number" ? g(value) : value};`)).join("");
  const letters = (font, size, colour, weight) => ({ fontFamily: font, fontSize: size, fontColor: colour, fontStyle: weight >= 600 ? 1 : 0 });
  // In a draw.io style, ";" ends a value. So its data addresses have no ";base64".
  const image = (address) => ({ shape: "image", imageAspect: 0, image: address.replace(";base64", "") });
  const pageId = (id) => (id === null ? "drawing" : `in-${id}`), cell = (id, text, style, at, more = {}) => ({ id, text, style, at, parent: "1", ...more }), inGroup = (id) => (id === null ? "1" : `group:${id}`);
  const factsOf = (facts) => Object.entries(facts || {}).map(([name, value]) => { const [known, source] = Array.isArray(value) ? value : [value]; return { name, value: known === null || known === undefined || known === "" ? null : String(known), source: source ? String(source) : null }; });
  const saidFact = ({ value, source }) => (source ? say("out_from", { x: value || say("unknown"), y: source }) : value || say("unknown"));
  function factNames(facts, taken = {}) {
    const out = {};
    for (const fact of factsOf(facts)) {
      let name = fact.name.replace(STRANGE, "_").replace(/^_+|_+$/g, "") || "fact";
      if (!START.test(name) || OWN.includes(name.toLowerCase()) || name.startsWith("sketchif")) name = `fact_${name}`;
      while (name in out || name in taken) name += "_";
      out[name] = saidFact(fact);
    }
    return out;
  }
  /** What happens on each arrow in the main run: {link: {step_1: words}}. */
  function spoken(one) {
    const out = {};
    for (const step of run(one)?.steps || []) if (step.link) (out[step.link] ??= {})[`step_${step.number}`] = `${step.say}${step.takes ? ` (${step.takes})` : ""}`;
    return out;
  }
  const HIDDEN = ["places", "sizes", "look", "looks", "checked"];
  const bare = (data) => Object.fromEntries(Object.entries(data).filter(([name]) => !HIDDEN.includes(name)).map(([name, value]) => [name, name === "inner" ? Object.fromEntries(Object.entries(value).map(([id, one]) => [id, bare(one)])) : value]));
  /** What an import has to know: the data without its look, and where each box stood in the file and in
   *  which colours. */
  function copyOf(drawings, look, c) {
    const levels = Object.fromEntries(drawings.map((one) => {
      const wear = worn(one, look, c), parts = Object.entries(one.scene.parts), pick = (value) => Object.fromEntries(parts.map(([id, about]) => [id, value(id, about)]).filter(([, now]) => now !== undefined));
      return [one.id ?? "", { from: one.scene.frame.slice(0, 2), places: pick((id, { at }) => at.slice(0, 2)), fills: pick((id) => wear.part(id).fill), facts: pick((id, { fact }) => fact?.join(" ")) }];
    }));
    return { sketchif: 1, data: bare(drawings[0].source), levels, says: { unknown: say("unknown"), from: say("out_from", { x: "{x}", y: "{y}" }) } };
  }

  /** Everything that stands in one drawing, the lowest first, as in `cells.py`: shapes, words, pictures and
   *  arrows. A place is counted from the corner of the `parent`, and `more` are the lines below the first words. */
  function cells(one, drawings, look, c) {
    const { scene } = one, { parts, links, groups, frame } = scene, wear = worn(one, look, c), title = family(look.font.title), text = family(look.font.text), out = [];
    const at = (x, y, group = null) => (group === null ? [x - frame[0], y - frame[1]] : [x - groups[group][0], y - groups[group][1]]);
    const strip = STRIPS.includes(look.side), upOf = (id) => one.groups.get(id).in ?? null;
    const size = look.font.size || 26, ask = line(one.source.question), high = whole(size * 1.2) + 26, sign = signOf(look, c), left = 36 + (sign ? high + 4 : 0);
    if (sign) out.push(cell("sign", "", image(sign), [36, -high, high - 6, high - 6]));
    out.push(cell("title", line(one.title), { ...letters(title, size, c.ink, look.font.weight || 700), align: "left", verticalAlign: "top", html: 1 }, [left, -high, Math.max(600, frame[2] - left), high], { more: ask ? [{ text: ask, rows: [ask], colour: c.quiet, size: 15, weight: 400, font: text }] : [] }));
    drawings.filter((other) => one.id !== null && [...other.parts.values()].some((part) => part.inside === one.id)).forEach((other, n) => {
      const id = pageId(other.id);
      out.push(cell(`up:${id}`, `← ${say("up_to", { x: line(other.title) })}`, { ...letters(text, 13, c.ink, 600), align: "left", html: 0 }, [36 + n * 240, -high - 36, 228, 24], { opens: id }));
    });

    for (const [id, [x, y, w, h]] of Object.entries(groups)) {
      const up = upOf(id), tone = wear.title(id), lined = ["line", "dash"].includes(look.ground);
      out.push(cell(`group:${id}`, line(one.groups.get(id).name), {
        rounded: 1, absoluteArcSize: 1, arcSize: 2 * whole(look.corner * 1.4), container: 1, collapsible: 0, recursiveResize: 0, fillColor: look.ground === "fill" ? wear.ground(id) : "none", strokeColor: lined ? c.rim : "none", strokeWidth: 1.25,
        ...(look.ground === "dash" ? { dashed: 1, dashPattern: "3 5" } : {}), whiteSpace: "wrap", ...letters(title, 14, tone, 700), align: "left", verticalAlign: "top", html: 0, spacing: 0, spacingLeft: 43, spacingRight: 5, spacingTop: 7,
      }, [...at(x, y, up), w, h], { parent: inGroup(up) }), cell(`dot:${id}`, "", { rounded: 1, absoluteArcSize: 1, arcSize: 2 * Math.min(5.5, look.corner / 4), fillColor: tone, strokeColor: "none", part: 1 }, [24, 9, 11, 11], { parent: `group:${id}` }));
    }

    // The arrows come before the boxes, so that no arrow hides the sign under a box.
    const says = spoken(one);
    for (const [key, about] of Object.entries(links)) {
      const link = one.links.get(key), main = Boolean(about.steps), [from, to] = [link.start, link.end].map((id) => { const way = []; for (let up = one.parts.get(id).group; up !== null; up = upOf(up)) way.push(up); return way; });
      const up = from.find((id) => to.includes(id)) ?? null, wide = Math.max(1, look.line) * (main ? 1.75 : 0.875), head = (main ? 15 : 13) * (Math.min(1.4, Math.max(1, look.line / 2)) * look.head);
      const touch = (name, [x, y, w, h], point) => ({ [`${name}X`]: Number(((point[0] - x) / w).toFixed(6)), [`${name}Y`]: Number(((point[1] - y) / h).toFixed(6)), [`${name}Dx`]: 0, [`${name}Dy`]: 0, [`${name}Perimeter`]: 0 });
      const sight = (id, [x, y], [, before]) => [x, y + Shapes.hidden(look.edge, one.parts.get(id).outside, parts[id].at[1] + parts[id].at[3], y, before)];
      const way = [sight(link.start, about.way[0], about.way[1]), ...about.way.slice(1, -1), sight(link.end, about.way.at(-1), about.way.at(-2))];
      const door = (end, id) => line(drawings.find((small) => small.id === one.parts.get(end).inside).parts.get(id).name), steps = says[key] || {};
      const fields = { ...(link.leaves ? { leaves: door(link.start, link.leaves) } : {}), ...(link.enters ? { enters: door(link.end, link.enters) } : {}), ...(link.answer ? { answer: link.answer } : {}), ...steps, ...factNames(link.facts, steps) };
      const style = {
        edgeStyle: "orthogonalEdgeStyle", rounded: look.bend > 0 ? 1 : 0, arcSize: look.bend * 2, orthogonalLoop: 1, jettySize: "auto", html: 0, endArrow: "block", endFill: 1, endSize: whole(Math.max(3, head - wide)),
        startArrow: about.back ? "block" : "none", startFill: 1, startSize: whole(Math.max(2, head * 0.6 - wide)), dashed: link.waits === false ? 1 : 0, dashPattern: Rules.dash.wait, strokeColor: main ? c.tip : c.line, strokeWidth: wide,
        ...letters(text, 12.5, c.ink, main ? 600 : 400), labelBackgroundColor: wear.ground(about.on), ...touch("exit", parts[link.start].at, way[0]), ...touch("entry", parts[link.end].at, way.at(-1)),
      };
      out.push({ id: `link:${key}`, text: label(about), style, start: `part:${link.start}`, end: `part:${link.end}`, way: way.map((point) => at(...point, up)), spot: spot(way, about.label), wide: about.label?.[2] || 0, parent: inGroup(up), fields });
    }

    for (const [id, about] of Object.entries(parts)) {
      const part = one.parts.get(id), [x, y, w, h] = about.at, box = { x, y, w, h }, own1 = wear.part(id, box), home = `part:${id}`, [right, low] = about.room || [0, 0], fact = about.fact?.join(" ");
      const bar = strip && part.mark === "screen" && !part.outside ? 12 : 0, tail = strip && part.mark === "queue" && !part.outside ? 22 : 0, middle = look.side === "none" && !right, start = look.side === "none" ? 20 : 60;
      const form = { cut: "octagon2", scoop: "plaque", leaf: "diag_round_rect" }[look.shape], block = look.edge === "block";
      const outline = form ? { shape: `mxgraph.basic.${form}`, dx: look.corner / 2 } : look.shape === "pill" ? { rounded: 1, absoluteArcSize: 1, arcSize: h < 90 ? h : 72 } : { rounded: own1.round > 0 ? 1 : 0, absoluteArcSize: 1, arcSize: 2 * own1.round };
      const shadow = own1.behind ? { shadow: 1, shadowColor: block ? Skin.mix(own1.strong, "#000000", 0.28) : "#000000", shadowOffsetX: 0, shadowOffsetY: block ? 6 : 4, shadowBlur: block ? 0 : 8, shadowOpacity: block ? 100 : 12 } : {};
      const over = own1.over + (low ? `<path d="M${g(x + start)} ${g(y + h - low - 1)}H${g(x + w - 14)}" stroke="${c.rim}" stroke-width="1"/>` : ""), more = [];
      if (part.kind) more.push({ text: line(part.kind), rows: about.kind, colour: own1.quiet, size: 12.5, weight: 400, font: text });
      if (fact) more.push({ text: fact, rows: about.fact, colour: about.gap ? own1.alarm : own1.ink, size: 12, weight: 600, font: text });
      out.push(cell(home, line(part.name), {
          ...outline, fillColor: own1.fill, strokeColor: own1.edge, strokeWidth: own1.line, ...(own1.dash ? { dashed: 1, dashPattern: Rules.dash.outside } : {}), ...shadow, whiteSpace: "wrap", html: 1,
          ...letters(look.font.names === "title" ? title : text, 15, own1.ink, 700), align: middle ? "center" : "left", verticalAlign: "middle", spacing: 0, spacingLeft: middle ? 14 : start, spacingRight: right + 14 + tail, spacingTop: bar, spacingBottom: low,
        }, [...at(x, y, part.group), w, h], { parent: inGroup(part.group), fields: factNames(part.facts), rows: about.name, more, opens: part.inside ? pageId(part.inside) : null, dress: { ...own1, over } }));
      if (over) out.push(cell(`mark:${id}`, "", { ...image(picture(over, box)), part: 1 }, [-8, -8, w + 16, h + 16], { parent: home }));
      if (own1.logo) out.push(cell(`icon:${id}`, "", { ...image(own1.icon.copy), part: 1 }, [own1.logo[0] - x, own1.logo[1] - y, 28, 28], { parent: home }));
      if (own1.letters) { const [a, b, big, colour, short] = own1.letters; out.push(cell(`icon:${id}`, short, { ...letters(text, big, colour, 800), html: 0, part: 1 }, [a - x - 24, b - y - 18, 48, 24], { parent: home })); }
      if (about.tally) { const [much, big, open] = about.tally; out.push(cell(`count:${id}`, much, { ...letters(text, big, open ? own1.alarm : own1.ink, open ? 600 : 700), align: "right", html: 0, part: 1 }, [w - 16 - tail - right, (h - low + bar) / 2 - 12, right, 24], { parent: home })); }
      if (low) {
        const { why, first = 0 } = about, rows = (n) => ({ parent: home, column: why.map((row) => row[n]) }), tall = why.length * 18, top = h - low + 3, next = start + first + (first ? 8 : 0);
        const known = Object.entries(one.source.links).some(([key, link]) => key.split(" #")[0].endsWith(` > ${id}`) && link.why && Object.keys(link.why).length);
        if (first) out.push(cell(`why:${id}`, "", { ...letters(text, 12.5, own1.ink, 700), align: "right", verticalAlign: "top", html: 1, part: 1 }, [start - 4, top, first + 4, tall], rows(0)));
        out.push(cell(`reasons:${id}`, "", { ...letters(text, 12.5, known ? own1.quiet : own1.alarm, 400), align: "left", verticalAlign: "top", html: 1, part: 1 }, [next, top, w - next - 8, tall], rows(1)));
      }
      if (about.sign) out.push(cell(`gate:${id}`, "", { ...image(picture(`<g font-family="Arial, sans-serif">${Shapes.gate(...about.sign, 17, 0, look, c)}</g>`, { x: 0, y: 0, w: 34, h: 28 }, 2)), part: 1 }, [w / 2 - 19, h - 2, 38, 32], { parent: home }));
      if (part.inside) out.push(cell(`holds:${id}`, "", { ...image(picture(Shapes.holds(11, 11, c), { x: 0, y: 0, w: 22, h: 22 }, 2)), part: 1 }, [w - 18, h - 17, 26, 26], { parent: home }));
    }

    scene.doors.forEach((door, n) => {
      const [x, y, w, h] = door.at, [a, b] = parts[door.part].at, home = `part:${door.part}`;
      const style = { rounded: 1, absoluteArcSize: 1, arcSize: 22, fillColor: c.page, strokeColor: c.line, strokeWidth: 1.25, dashed: 1, dashPattern: "4 3", ...letters(text, 11.5, c.ink, 600), align: "left", spacing: 0, spacingLeft: 22, html: 0, part: 1 };
      out.push(cell(`door:${n}`, door.words, style, [x - a, y - b, w, h], { parent: home, opens: pageId(door.up) }),
        cell(`way:${n}`, "", { ...image(picture(arrow(door, c), { x: 0, y: 0, w: 22, h: 22 }, 0)), part: 1 }, [x - a, y - b, 22, 22], { parent: home }));
    });
    if (run(one) && Object.values(links).some(({ steps }) => steps)) {
      out.push(cell("line", "", image(picture(thick(look, c), { x: 0, y: 0, w: 30, h: 12 }, 0)), [36, frame[3], 30, 12]),
        cell("run", line(run(one).name), { ...letters(text, 12.5, c.quiet, 400), align: "left", html: 0 }, [75, frame[3] - 6, 480, 24]));
    }
    return out;
  }
  const arrow = ({ way }, c) => `<path d="${TAGS[way]}" fill="none" stroke="${c.ink}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>`;
  const thick = (look, c) => `<path d="M0 6H30" stroke="${c.tip}" stroke-width="${g(Math.max(1, look.line) * 1.75)}"/>`;
  /** Where the words of an arrow stand: from -1 at its start to 1 at its end, and how far beside it. */
  function spot(way, box) {
    if (!box) return [0, 0, 0];
    const x = box[0] + box[2] / 2, y = box[1] + box[3] / 2, between = (n, a, b) => Math.min(Math.max(n, Math.min(a, b)), Math.max(a, b));
    let best = null, gone = 0;
    way.slice(1).forEach(([p, q], n) => {
      const [a, b] = way[n], near = [between(x, a, p), between(y, b, q)], far = Math.abs(near[0] - x) + Math.abs(near[1] - y);
      if (!best || far < best[0]) best = [far, gone + Math.abs(near[0] - a) + Math.abs(near[1] - b), x - near[0], y - near[1]];
      gone += Math.abs(p - a) + Math.abs(q - b);
    });
    return [Number((gone ? (2 * best[1]) / gone - 1 : 0).toFixed(4)), best[2], best[3]];
  }
  /** The words of a shape: the first ones in its own letters, and the lines below in theirs. */
  const labelOf = ({ text, style, column, more = [] }) => (column ? `<div style="line-height:18px">${column.map(html).join("<br>")}</div>` : (style.html ? html(text) : text) + (more.length ? `\n${more.map(div).join("")}` : ""));
  /** A shape. One with a link or with fields has a holder around it. Words alone would get a blue box from draw.io. */
  function shape(one) {
    const { id, at: [x, y, width, height], parent, opens, fields } = one, style = "shape" in one.style || "fillColor" in one.style ? one.style : { text: null, fillColor: "none", strokeColor: "none", ...one.style };
    const place = tag("mxGeometry", { x, y, width, height, as: "geometry" }), about = { style: styled(style), vertex: 1, parent }, own = /^(part|group):/.test(id);
    if (!opens && !own) return tag("mxCell", { id, value: labelOf(one), ...about }, place);
    return tag(own ? "object" : "UserObject", { id, label: labelOf(one), ...(opens ? { link: `data:page/id,${opens}` } : {}), ...fields }, tag("mxCell", about, place));
  }
  function edge({ id, text, style, start, end, way, spot: [where, right, down], parent, fields }) {
    const points = way.slice(1, -1).map(([x, y]) => tag("mxPoint", { x, y })).join("");
    const inner = (points ? tag("Array", { as: "points" }, points) : "") + (right || down ? tag("mxPoint", { x: right, y: down, as: "offset" }) : "");
    return tag("object", { id, label: text, ...fields }, tag("mxCell", { style: styled(style), edge: 1, parent, source: start, target: end }, tag("mxGeometry", { ...(where ? { x: where } : {}), relative: 1, as: "geometry" }, inner)));
  }
  function drawio(levels, look, c) {
    const drawings = all(levels), copy = JSON.stringify(copyOf(drawings, look, c));
    const pages = drawings.map((one) => {
      const own = tag("UserObject", { id: "0", label: "", sketchif_level: one.id ?? "", ...(one.id === null ? { sketchif: copy } : {}) }, tag("mxCell", {}));
      const inner = cells(one, drawings, look, c).map((each) => (each.way ? edge : shape)(each)), root = ["", "<root>", own, tag("mxCell", { id: "1", parent: "0" }), ...inner, "</root>", ""].join("\n");
      const model = { grid: 1, gridSize: 12, guides: 1, tooltips: 1, connect: 1, arrows: 1, fold: 1, page: 0, background: c.page, adaptiveColors: "none" };
      return `${tag("diagram", { id: pageId(one.id), name: [...line(one.title)].slice(0, 60).join("") }, tag("mxGraphModel", model, root))}\n`;
    });
    return `<mxfile host="sketchif">\n${pages.join("")}</mxfile>\n`;
  }

  return { drawio, mermaid };
})();
if (typeof module === "object") module.exports = Others;
