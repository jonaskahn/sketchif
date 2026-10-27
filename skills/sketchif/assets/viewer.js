/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The page around a drawing. Everything is read from the JSON inside the page.
 * A run is a small simulation: switch a part off, and the page shows what still works.
 */
(function (root) {
  "use strict";

  const TIMES = { ms: 1, s: 1e3, min: 6e4, h: 36e5, day: 864e5, week: 6048e5, month: 2592e6 };
  const SHORTEST = 2, SLOW = 0.4;

  const entry = (value) => (typeof value === "string" ? { name: value } : value || {});

  /** Milliseconds for "40 ms" or "2 days", or null when nobody knows. */
  function timeOf(text) {
    const found = /^(\d+(?:\.\d+)?)\s*(ms|s|min|h|day|week|month)s?$/.exec(String(text ?? "").trim());
    return found ? Number(found[1]) * TIMES[found[2]] : null;
  }

  /** A short text for a time in milliseconds. */
  function sayTime(ms) {
    const [unit, size] = Object.entries(TIMES).reverse().find(([, size]) => ms >= size) || ["ms", 1];
    const count = Number((ms / size).toFixed(ms / size < 10 ? 1 : 0));
    return `${count} ${unit}${size >= TIMES.day && count !== 1 ? "s" : ""}`;
  }

  /** The full form of the drawing that the page needs. */
  function open(data) {
    const parts = new Map(), links = new Map(), runs = new Map();
    for (const [id, value] of Object.entries(data.parts || {})) parts.set(id, { id, name: id, ...entry(value) });
    for (const [key, value] of Object.entries(data.links || {})) {
      const [start, end] = key.split(" #")[0].split(" > ");
      links.set(key, { key, start, end, name: "", ...entry(value) });
    }
    for (const [id, value] of Object.entries(data.runs || {})) {
      runs.set(id, { id, name: id, ...value, steps: value.steps.map((step) => openStep(step)) });
    }
    return { parts, links, runs };
  }

  function openStep(raw) {
    const found = /^(\S+) ([<>]) (\S+?)( #\S+)?$/.exec(raw.on);
    const step = { ...raw, ms: timeOf(raw.takes), without: raw.without || {} };
    if (!found) return { ...step, part: raw.on, needs: [raw.on] };
    const [, a, way, b, extra = ""] = found;
    return { ...step, link: `${a} > ${b}${extra}`, back: way === "<", needs: way === "<" ? [b, a] : [a, b] };
  }

  /** Follow a run while some parts are off. It says "not known" instead of guessing. */
  function walk(run, off) {
    const skipped = new Map(), leftOut = new Set();
    for (const [index, step] of run.steps.entries()) {
      const broken = step.needs.filter((id) => off.has(id));
      if (!broken.length) continue;
      if (!index && off.has(step.needs[0]) && !(step.needs[0] in step.without)) {
        return { result: "stops", skipped, end: index, say: null };
      }
      const [doer] = step.needs;
      if (off.has(doer) && leftOut.has(doer) && !(doer in step.without)) {
        skipped.set(index, "");
        continue;
      }
      const missing = broken.find((id) => !(id in step.without));
      if (missing) return { result: "not known", skipped, end: index, missing };
      const answers = broken.map((id) => /^(stop|go on)(?::\s*([\s\S]+))?$/.exec(step.without[id]));
      const stop = answers.find((answer) => answer[1] === "stop");
      if (stop) return { result: "stops", skipped, end: index, say: stop[2] || "" };
      skipped.set(index, answers[0][2] || "");
      broken.forEach((id) => leftOut.add(id));
    }
    return { result: skipped.size ? "works differently" : "works", skipped, end: null };
  }

  /**
   * Seconds on the screen for each step. Fixed steps keep their time. With a total, the
   * other steps share the rest, and a step that is slow in real life stays longer.
   */
  function share(steps, total) {
    const reading = steps.map((step) => Math.max(SHORTEST, 1.5 + step.say.split(/\s+/).length / 3));
    if (!total) return steps.map((step, i) => step.seconds || reading[i]);
    const loose = steps.map((step, i) => i).filter((i) => !steps[i].seconds);
    const fixed = steps.reduce((sum, step) => sum + (step.seconds || 0), 0);
    const spare = Math.max(0, total - fixed - loose.length * SHORTEST);
    const real = loose.reduce((sum, i) => sum + (steps[i].ms || 0), 0);
    const words = loose.reduce((sum, i) => sum + reading[i], 0);
    return steps.map((step, i) =>
      step.seconds || SHORTEST + spare * (real ? (step.ms || 0) / real : reading[i] / words));
  }

  /**
   * The way of the moving thing, as legs for each step: in, and back with the answer.
   * It remembers who still waits for an answer. Before the next step begins somewhere else, the
   * open answers come back one after the other, the newest one first.
   */
  function journey(run, links, walked) {
    const { steps } = run, out = steps.map(() => []), open = [];
    const live = (n) => steps[n].link && !walked.skipped.has(n) && n !== walked.end && (walked.end === null || n < walked.end);
    steps.forEach((step, i) => {
      if (!live(i)) return;
      const [from, to] = step.needs, link = links.get(step.link);
      let next = i + 1;
      while (next < steps.length && !live(next)) next += 1;
      const start = next < steps.length ? steps[next].needs[0] : null;
      let at = to;
      if (step.back) {
        out[i].push({ link: step.link, back: true, from, to });
        while (open.length && open.pop().link !== step.link);
      } else {
        const told = steps.findIndex((one, n) => n > i && one.back && one.link === step.link) > 0;
        out[i].push({ link: step.link, back: false, from, to });
        if (link.waits === false) { if (start !== to) { out[i][0].gone = true; at = from; } }
        else if (link.answer || told) open.push({ link: step.link, from, to, told });
      }
      while (open.length && at !== start) {
        const top = open[open.length - 1];
        if (top.told || top.to !== at) break;
        open.pop();
        out[i].push({ link: top.link, back: true, from: top.to, to: top.from });
        at = top.from;
      }
    });
    return out;
  }

  /** Every part that can be reached by following the arrows one way. */
  function chain(links, id, way) {
    const found = new Set([id]), waiting = [id];
    const [from, to] = way === "out" ? ["start", "end"] : ["end", "start"];
    while (waiting.length) {
      const here = waiting.pop();
      for (const link of links.values()) {
        if (link[from] === here && !found.has(link[to])) { found.add(link[to]); waiting.push(link[to]); }
      }
    }
    return found;
  }

  /** Start one drawing. `hooks` are what the frame around it does, and `say` has its words.
   *  `end` takes all listeners away, so that the drawing can start again with other times. */
  function start(page, hooks, { source, say, first = "map" }) {
    const $ = (id) => page.getElementById(id), life = new AbortController();
    const on = (node, name, action) => node.addEventListener(name, action, { signal: life.signal });
    const { parts, links, runs } = open(source);
    const svg = page.querySelector("#stage svg");
    const sheets = [...page.querySelectorAll("#stage > [data-view]")];
    const heads = sheets.slice(1).flatMap((sheet) => [...sheet.querySelectorAll("[data-part]")]);
    const all = (selector) => [...svg.querySelectorAll(selector)];
    const shapes = new Map(all("[data-part]").map((g) => [g.dataset.part, g]));
    const lines = new Map(all(".link").map((g) => [g.dataset.link, g]));
    const words = new Map(all(".label").map((g) => [g.dataset.link, g]));
    const bridges = all(".bridge");
    const small = root.matchMedia ? root.matchMedia("(max-width: 900px)") : { matches: false };
    const calm = root.matchMedia ? root.matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
    const off = new Set();
    const id0 = runs.keys().next().value;
    let view = first;
    let trip = [], moves = {}, flowing = "", told1 = null, turnOf = 0, timing = hooks.timing();
    let chosen = null, run = null, clock = 0, index = -1, playing = false, last = 0, seconds = [], walked = null;

    const make = (tag, props = {}, ...children) => {
      const node = Object.assign(page.createElement(tag), props);
      node.append(...children.filter((child) => child !== null && child !== undefined));
      return node;
    };
    const press = (text, action, props = {}) => make("button", { type: "button", textContent: text, onclick: action, ...props });

    function light(partIds, linkKeys) {
      svg.classList.toggle("quiet", Boolean(partIds));
      for (const [id, g] of shapes) g.classList.toggle("lit", Boolean(partIds?.has(id)));
      for (const table of [lines, words]) {
        for (const [key, g] of table) g.classList.toggle("lit", Boolean(linkKeys?.has(key)));
      }
      follows();
    }

    /** A bridge is a small piece of its arrow, so it always looks the same. */
    function follows() {
      for (const g of bridges) g.setAttribute("class", lines.get(g.dataset.link).getAttribute("class").replace("link", "bridge"));
    }

    /** Finding the words in a file is less than a proof, so the page never says "true". */
    function origin(from, text) {
      const line = source.checked?.[`${from}\n${text}`];
      if (line === undefined) return say("from", { x: from });
      const file = from.replace(/:\d+(-\d+)?$/, "");
      return line ? `found in ${file}, line ${line}` : say("from", { x: from });
    }

    function facts(table) {
      const rows = Object.entries(table || {});
      if (!rows.length) return null;
      return make("dl", {}, ...rows.flatMap(([name, value]) => {
        const [text, from] = Array.isArray(value) ? value : [value];
        const known = text !== null && text !== undefined && text !== "";
        return [
          make("dt", { textContent: name }),
          make("dd", { className: known ? "" : "unknown" }, known ? String(text) : say("unknown"),
            known && from ? make("small", { textContent: origin(String(from), String(text)) }) : null),
        ];
      }));
    }

    function iconNote(part) {
      const icon = source.look?.icons?.[source.parts[part.id].icon];
      if (!icon?.copy) return null;
      return make("p", { className: "note", textContent: `Icon from ${icon.from}. ${icon.rule}${icon.read ? `, read ${icon.read}` : ""}.` });
    }

    function touching(id) {
      const out = [...links.values()].filter((link) => link.start === id);
      const into = [...links.values()].filter((link) => link.end === id);
      const list = (title, found, side) => found.length ? [
        make("h3", { textContent: title }),
        make("ul", {}, ...found.map((link) => make("li", {},
          press(parts.get(link[side]).name, () => choose(link[side])),
          link.name ? press(link.name, () => choose(link.key), { className: "words" }) : null))),
      ] : [];
      return [...list(say("goes_to"), out, "end"), ...list(say("comes_from"), into, "start")];
    }

    function follow(way) {
      const found = chain(links, chosen, way);
      light(found, new Set([...links.values()].filter((l) => found.has(l.start) && found.has(l.end)).map((l) => l.key)));
    }

    function choose(id, quietly) {
      chosen = id;
      if (id === null) {
        if (!run || index < 0) light(null);
        if (!quietly) mark("");
        return panel();
      }
      halt();
      hooks.hand();
      const link = links.get(id);
      const near = link ? [link] : [...links.values()].filter((l) => l.start === id || l.end === id);
      light(new Set([...(link ? [] : [id]), ...near.flatMap((l) => [l.start, l.end])]), new Set(near.map((l) => l.key)));
      if (!quietly) mark(id);
      panel();
      if (view === "map") hooks.pressed(link ? { parts: [link.start, link.end], link: id } : { parts: [id] });
    }

    /** On a phone the facts slide up from below. Closing them also switches everything on again. */
    function close() {
      if (off.size && chosen === null) { off.clear(); refresh(); } else choose(null);
      page.body.classList.remove("open");
    }

    function mark(id) {
      try { root.history.replaceState(null, "", id ? `#${encodeURIComponent(id)}` : root.location.pathname + root.location.search); }
      catch { /* a page opened from a file or a frame may refuse this */ }
    }

    function panel() {
      const box = $("panel");
      page.body.classList.toggle("open", chosen !== null || off.size > 0);
      box.replaceChildren(press(say("close"), close, { className: "close" }));
      if (off.size) box.append(outage());
      const part = parts.get(chosen), link = links.get(chosen);
      if (part) {
        const isOff = off.has(part.id);
        box.append(make("section", {}, ...[
          make("h2", { textContent: part.name }),
          part.kind || part.outside ? make("p", { className: "kind", textContent: [part.kind, part.outside && say("outside")].filter(Boolean).join(", ") }) : null,
          facts(part.facts),
          hooks.icons?.(part.id),
          iconNote(part),
          ...touching(part.id),
          make("div", { className: "row" },
            press(say("fwd"), () => follow("out")), press(say("bwd"), () => follow("in"))),
          runs.size ? press(say(isOff ? "on_again" : "what_if"), () => toggle(part.id), { className: "main" }) : null,
        ].filter(Boolean)));
      } else if (link) {
        box.append(make("section", {}, ...[
          make("h2", { textContent: say("a_to_b", { a: parts.get(link.start).name, b: parts.get(link.end).name }) }),
          link.name && !comes(link) ? make("p", { className: "kind", textContent: link.name }) : null,
          comes(link) ? make("dl", { className: "both" }, sign("in"), make("dt", { textContent: say("asks") }), make("dd", { textContent: link.name || say("unknown") }),
            sign("out"), make("dt", { textContent: say("answers") }), make("dd", { textContent: link.answer || say("answers_open") })) : null,
          link.waits === false ? make("p", { textContent: say("no_wait") }) : null,
          facts(link.facts),
          make("div", { className: "row" }, press(parts.get(link.start).name, () => choose(link.start)),
            press(parts.get(link.end).name, () => choose(link.end))),
        ].filter(Boolean)));
      } else if (!off.size) {
        box.append(make("section", {}, make("h2", { textContent: say("press_any") }),
          make("p", { textContent: say("see_facts") })));
      }
    }

    /** Something comes back on this link: the data names it, or a step walks back. */
    const comes = (link) => Boolean(link.answer) || [...runs.values()].some((one) => one.steps.some((step) => step.back && step.link === link.key));
    const sign = (way) => {
      const node = page.createElementNS(svg.namespaceURI, "svg"), draw = (d, filled) => { const p = page.createElementNS(svg.namespaceURI, "path"); p.setAttribute("d", d); p.setAttribute("class", filled ? "full" : "open"); node.append(p); };
      node.setAttribute("viewBox", "0 0 30 16"); node.setAttribute("aria-hidden", "true");
      if (way === "in") { draw("M1 8h14"); draw("M29 8l-14-7.5v15z", true); } else { draw("M29 8H9"); draw("M1 8l8-4.6v9.2z", true); }
      return node;
    };

    function sentence(one, outcome) {
      if (outcome.result === "works") return say("works");
      if (outcome.result === "works differently") return say("differs", { x: [...outcome.skipped.values()].filter(Boolean).join("; ") || say("left_out_step") });
      if (outcome.result === "stops") return say("stops_at", { n: outcome.end + 1, x: why(outcome) });
      return say("not_said", { n: outcome.end + 1, x: parts.get(outcome.missing).name });
    }

    const why = (outcome) => (outcome.say === null ? `: ${say("nobody")}` : outcome.say ? `: ${outcome.say}` : "");

    function outage() {
      const names = [...off].map((id) => parts.get(id).name).join(say("and"));
      return make("section", { className: "outage" }, make("h2", { textContent: say("without", { x: names }) }),
        make("ul", {}, ...[...runs.values()].map((one) => {
          const outcome = walk(one, off);
          return make("li", { className: outcome.result.replaceAll(" ", "-") },
            press(one.name, () => { pick(one.id); play(); }), make("span", { textContent: sentence(one, outcome) }));
        })),
        press(say("all_on"), () => { off.clear(); refresh(); }));
    }

    function toggle(id) {
      if (!off.delete(id)) off.add(id);
      refresh();
    }

    function refresh() {
      for (const [id, g] of shapes) {
        g.classList.toggle("off", off.has(id));
        g.querySelector(".badge")?.remove();
        if (off.has(id)) g.append(badge(g.querySelector(".box")));
        name(id, g);
      }
      for (const g of heads) g.classList.toggle("off", off.has(g.dataset.part));
      if (run) pick(run.id);
      panel();
    }

    function badge(box) {
      const at = (name) => Number(box.getAttribute(name));
      const g = page.createElementNS(svg.namespaceURI, "g");
      const add = (tag, attributes, text) => {
        const node = page.createElementNS(svg.namespaceURI, tag);
        for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
        if (text) node.textContent = text;
        g.append(node);
      };
      g.setAttribute("class", "badge");
      add("rect", { x: at("x") + at("width") - 42, y: at("y") - 10, width: 34, height: 20, rx: 10 });
      add("text", { x: at("x") + at("width") - 25, y: at("y") + 4, "text-anchor": "middle", "font-size": 12, "font-weight": 700 }, say("off"));
      return g;
    }

    function name(id, g) {
      const part = parts.get(id);
      g.setAttribute("aria-label", [part.name, part.kind, off.has(id) && say("is_off")].filter(Boolean).join(", "));
    }

    /* ---------- views ---------- */

    const shown = () => sheets.find((sheet) => !sheet.hidden).querySelector("svg");
    const rows = () => [...shown().querySelectorAll("[data-step]")];

    /** The map, or the chosen run in another view. The Play button works in all of them. */
    function see(name) {
      view = name;
      for (const sheet of sheets) {
        sheet.hidden = sheet.dataset.view !== view || Boolean(sheet.dataset.run) && sheet.dataset.run !== run?.id;
      }
      hooks.views(view);
      $("dot")?.remove();
      times();
      hooks.seen(shown(), view);
      trace(true);
    }

    function trace(scroll) {
      for (const row of rows()) {
        const n = Number(row.dataset.step), dead = n > lastStep();
        row.classList.toggle("now", n === index);
        row.classList.toggle("dead", dead);
        row.classList.toggle("skipped", walked.skipped.has(n));
        row.classList.toggle("broken", n === walked.end);
        if (n === index && scroll) hooks.row(row, view, trip[n]);
      }
    }

    /* ---------- runs ---------- */

    function pick(id) {
      halt();
      run = runs.get(id);
      svg.classList.toggle("other", id !== id0);
      walked = walk(run, off);
      trip = journey(run, links, walked); moves = {};
      clock = 0; index = -1;
      $("runs").value = id;
      hooks.picked();
      $("whole").value = run.seconds || "";
      $("again").checked = Boolean(run.repeat);
      retime();
      numbers();
      see(view);
      show(-1);
    }

    function retime() {
      seconds = share(run.steps, run.seconds);
      const used = seconds.reduce((sum, s) => sum + s, 0);
      $("whole").placeholder = used.toFixed(0);
      $("longer").textContent = run.seconds && used > run.seconds + 0.05 ? say("need", { n: used.toFixed(0) }) : "";
    }

    const lastStep = () => walked.end ?? run.steps.length - 1;
    const startOf = (i) => seconds.slice(0, i).reduce((sum, s) => sum + s, 0);

    /** The numbers on the lines belong to the chosen run. A press on one opens its step. */
    function numbers() {
      svg.querySelectorAll(".own").forEach((node) => node.remove());
      for (const g of lines.values()) g.classList.remove("mine");
      if (id0 !== run.id) {
        const places = new Map();
        run.steps.forEach((step, i) => { if (step.link) places.set(step.link, [...(places.get(step.link) || []), i]); });
        for (const [key, steps] of places) {
          const label = words.get(key), box = label?.querySelector("rect"), path = lines.get(key)?.querySelector(".line"), half = path?.getPointAtLength(path.getTotalLength() / 2);
          if (!box && !half) continue;
          let y = box ? +box.getAttribute("y") + box.getAttribute("height") / 2 : half.y, wide = 22 * steps.length;
          // The numbers of the first run have a place of their own next to the words, so these take it.
          const old = [...(label?.querySelectorAll(":scope > .nums:not(.own) .num > text") || [])].at(-1), text = label?.querySelector(":scope > text");
          let x = old && text ? +old.getAttribute("x") + 11 - wide / 2 : box && text ? +box.getAttribute("x") - wide / 2 + 4 : box ? +box.getAttribute("x") + box.getAttribute("width") / 2 : half.x;
          const tight = [...shapes.values()].some((g) => { const b = g.querySelector(".box").getBBox(); return x + wide / 2 > b.x && x - wide / 2 < b.x + b.width && y + 10 > b.y && y - 10 < b.y + b.height; });
          if (tight && box) { x = +box.getAttribute("x") + box.getAttribute("width") / 2; y -= 21; }
          const into = label || add(svg, "g", { class: "label own lit", "data-link": key }), group = add(into, "g", { class: "nums own" });
          lines.get(key)?.classList.add("mine");
          group.style.setProperty("--aside", `${(box ? +box.getAttribute("x") + box.getAttribute("width") / 2 : half.x) - x}px`); if (tight) group.style.setProperty("--down", "21px");
          steps.forEach((i, n) => {
            const g = add(group, "g", { class: "num" }), at = x + (n - (steps.length - 1) / 2) * 22;
            add(g, "circle", { cx: at, cy: y, r: 10, fill: "var(--signal)" });
            add(g, "text", { x: at, y: y + 4.3, "font-size": 12.48, "font-weight": 700, fill: "var(--on)", "text-anchor": "middle", "data-size": 12 }, i + 1);
          });
        }
      }
      hooks.numbered?.(svg);
      for (const g of svg.querySelectorAll(".num")) {
        const i = Number(g.textContent) - 1, own = g.closest(".own");
        if (!run.steps[i] || (id0 !== run.id && !own)) continue;
        g.setAttribute("role", "button"); g.setAttribute("aria-label", say("step_n", { n: i + 1, x: run.steps[i].say }));
        g.onclick = (event) => { event.stopPropagation(); if (i > lastStep()) return; halt(); jump(i); glimpse(i); };
      }
    }

    function show(i) {
      const step = run.steps[i];
      index = i; flowing = ""; tell(null);
      $("dot")?.remove();
      trace(true);
      for (const table of [lines, words, shapes]) for (const g of table.values()) g.classList.remove("now", "been", "back", "in");
      $("stop").disabled = !step;
      $("nth").textContent = step ? `${i + 1} / ${run.steps.length}` : "";
      for (const g of shown().querySelectorAll(".time")) g.classList.toggle("now", Number(g.dataset.time) === i);
      if (!step) {
        light(null);
        $("say").textContent = run.name;
        $("real").textContent = say("hint");
        return;
      }
      const seen = new Set(), used = new Set();
      run.steps.slice(0, i + 1).forEach((old, n) => {
        if (walked.skipped.has(n)) return;
        old.needs.forEach((id) => seen.add(id));
        if (old.link) { used.add(old.link); const g = lines.get(old.link); g?.classList.add(n === i ? "now" : "been"); }
        if (n === i) old.needs.forEach((id) => shapes.get(id)?.classList.add("now"));
      });
      step.needs.forEach((id) => seen.add(id));
      if (step.link) used.add(step.link);
      if (view === "map") hooks.step({ parts: [...new Set([...step.needs, ...trip[i].flatMap((leg) => [leg.from, leg.to])])], link: step.link });
      light(seen, used);
      ways(i, calm.matches || !trip[i].length ? null : 0);
      follows();
      $("say").textContent = told(step, i);
      $("real").textContent = pace(step, i);
    }

    function told(step, i) {
      if (walked.skipped.has(i)) return say("left_out", { x: walked.skipped.get(i) || step.say });
      if (i !== walked.end) return step.say;
      if (walked.result === "stops") return say("stops_here", { x: why(walked) });
      return say("ask_owner", { x: parts.get(walked.missing).name });
    }

    function pace(step, i) {
      if (i === walked.end) return "";
      const past = run.steps.slice(0, i + 1).filter((_, n) => !walked.skipped.has(n));
      const sum = past.reduce((all, one) => all + (one.ms || 0), 0);
      const open = past.some((one) => one.ms === null);
      const real = sum ? say(open ? "so_far_least" : "so_far", { x: sayTime(sum) }) : say("real_unknown");
      if (!step.ms || walked.skipped.has(i)) return real;
      const ratio = (seconds[i] * 1000) / step.ms;
      const speed = ratio >= 1.05 ? say("slower", { n: round(ratio) }) : ratio <= 0.95 ? say("faster", { n: round(1 / ratio) }) : say("same_speed");
      return `${real} ${speed}`;
    }

    const round = (n) => (n < 10 ? Number(n.toFixed(1)) : Math.round(n));

    /** What the moving thing does in one step: it comes from where it was, goes in, waits for
     *  the answer, and brings it back. Its size on the screen never changes. Everything is worked out from the step alone, so it
     *  looks the same after a jump, a pause or a change of the view. */
    function motion(i) {
      const key = `${run.id} ${view} ${i}`;
      if (moves.key === key) return moves;
      const here = shown(), column = (id) => { const b = here.querySelector(`[data-part="${id}"] .box`);
        // The heads of the steps are a little bigger than on the map.
        return b && (Number(b.getAttribute("x")) + b.getAttribute("width") / 2) * Number(b.closest("[data-scale]")?.dataset.scale || 1);
      };
      const angle = (a, b) => (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI;
      /** One leg as a path that can be asked for any point between 0 and 1. */
      const road = (leg, row) => {
        if (view === "map") {
          const path = lines.get(leg.link)?.querySelector(".line");
          if (!path) return null;
          const long = path.getTotalLength(), at = (t) => path.getPointAtLength(long * (leg.back ? 1 - t : t));
          return { long, at, turn: (t) => angle(at(Math.max(0, t - 0.02)), at(Math.min(1, t + 0.02))) };
        }
        const line = view === "steps" && here.querySelector(`[data-step="${row}"] .line`)?.getBBox();
        const from = line && column(leg.from), to = line && column(leg.to);
        if (!line || from === undefined || to === undefined) return null;
        const y = line.y + line.height / 2, side = Math.sign(to - from), a = from + 12 * side, b = to - 12 * side;
        return { long: Math.abs(b - a), at: (t) => ({ x: a + (b - a) * t, y }), turn: () => (side > 0 ? 0 : 180) };
      };
      const parts = [];
      let end = null;
      for (let n = i - 1; n >= 0 && !end; n -= 1) {
        const leg = trip[n].at(-1), way = leg && road(leg, n);
        if (way) end = leg.gone ? "gone" : { ...spot(way.at(1)), turn: way.turn(1) };
      }
      if (end === "gone") end = null;
      for (const [n, leg] of trip[i].entries()) {
        const way = road(leg, i);
        if (!way) continue;
        const first = { ...spot(way.at(0)), turn: way.turn(0) };
        if (end) {
          const far = Math.hypot(first.x - end.x, first.y - end.y), a = end;
          if (far > 3) parts.push({ kind: "hop", long: Math.min(0.8, Math.max(0.3, far / 220)), a, b: first, n: Math.max(0, n - 1) });
          else if (leg.back) parts.push({ kind: "wait", long: 0.4, a, b: first, n: Math.max(0, n - 1) });
        }
        parts.push({ kind: "go", long: Math.min(1.7, Math.max(0.7, way.long / 200)) * (leg.back ? 0.9 : 1), way, leg, n, appear: !end });
        end = { ...spot(way.at(1)), turn: way.turn(1) };
        if (leg.gone) { parts.push({ kind: "gone", long: 0.35, a: end, b: end, n }); end = null; }
      }
      moves = { key, parts, need: parts.reduce((sum, one) => sum + one.long, 0), end };
      return moves;
    }
    const spot = ({ x, y }) => ({ x, y });
    const ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2);

    /** Where the moving thing is `t` seconds after the step began, or null when nothing moves. */
    function where(i, t, total) {
      if (i === walked.end || walked.skipped.has(i)) return null;
      const { parts, need } = motion(i);
      if (!parts.length) return null;
      // Not enough time: everything goes faster. Time to spare: it waits where the work is done.
      const room = total * 0.94, fast = Math.max(1, need / room), spare = Math.max(0, room - need);
      const resting = parts.find((one) => one.kind === "wait");
      let left = t * fast, now = parts[parts.length - 1], way = 1, worked = 0;
      for (const one of parts) {
        const long = one.long + (one === resting ? spare : 0);
        if (left < long) {
          now = one;
          if (one === resting) { worked = Math.min(left, spare); way = Math.max(0, left - spare) / one.long; } else way = left / long;
          break;
        }
        left -= long;
      }
      const s = ease(Math.min(1, way)), blend = (a, b) => a + (b - a) * s;
      let at, turn, clear = 1, ring = null;
      if (now.kind === "go") {
        at = now.way.at(s); turn = now.way.turn(s);
        if (now.appear) clear = Math.min(1, way * 6);
      } else {
        const { a, b } = now, round = ((b.turn - a.turn + 540) % 360) - 180;
        at = { x: blend(a.x, b.x), y: blend(a.y, b.y) }; turn = a.turn + round * s;
        // While the other side works, a ring goes out from it.
        if (now.kind === "wait") ring = ((worked + way * now.long) / 0.8) % 1;
        if (now.kind === "gone") clear = 1 - s;
      }
      return { at, turn, clear, ring, n: now.n, kind: now.kind, leg: now.leg };
    }

    /** Put the moving thing there. */
    function move(i, t, total) {
      const now = calm.matches ? null : where(i, t, total);
      if (!now) return;
      const { at, turn, clear, ring } = now;
      let dot = $("dot");
      if (!dot) {
        dot = page.createElementNS(svg.namespaceURI, "g");
        dot.id = "dot";
        const same = add(dot, "g", { class: "same" });
        add(same, "circle", { r: 10, opacity: 0 });
        add(add(same, "g", {}), "path", { d: hooks.rider().path, transform: "translate(-12 -12)" });
        shown().append(dot);
      }
      const [circle, rider] = dot.firstChild.children;
      circle.setAttribute("opacity", ring === null ? 0 : (1 - ring).toFixed(2)); circle.setAttribute("r", (10 + 12 * (ring || 0)).toFixed(1));
      rider.setAttribute("opacity", clear.toFixed(2)); rider.setAttribute("transform", `rotate(${hooks.rider().turn ? turn : 0})`);
      dot.dataset.way = now.kind === "go" ? (now.leg.back ? "back" : "in") : now.kind;
      dot.setAttribute("transform", `translate(${at.x} ${at.y})`);
      if (now.leg) flow(i, now.leg);
    }

    /** The arrow shows the same as the moving thing: the way that is used now, and its words. */
    function flow(i, leg) {
      const mark = `${run.id} ${i} ${trip[i].indexOf(leg)}`;
      if (flowing === mark) return;
      flowing = mark;
      for (const one of trip[i]) {
        const g = lines.get(one.link), on = one.link === leg.link;
        g?.classList.toggle("now", on); g?.classList.toggle("been", !on);
        g?.classList.add("lit"); words.get(one.link)?.classList.add("lit");
      }
      ways(i, trip[i].indexOf(leg));
      follows();
      tell(leg.back ? leg.link : null);
    }

    /** Which heads an arrow shows during a run. The arrow in use shows only the way that is used
     *  now. An arrow that still waits for its answer keeps the big head. When the answer is there,
     *  both heads are back. `leg` is the leg that moves now, or null when the step is over. */
    function ways(i, leg) {
      const used = new Map();
      trip.slice(0, i + 1).forEach((legs, n) => legs.forEach((one, k) => {
        if (n < i || leg === null || k <= leg) used.set(one.link, one.back ? "both" : "in");
      }));
      const now = leg === null ? null : trip[i][leg];
      for (const [key, g] of lines) {
        const way = key === now?.link ? (now.back ? "back" : "in") : used.get(key);
        g.classList.toggle("in", way === "in"); g.classList.toggle("back", way === "back");
      }
    }

    /** While the answer comes back, the words on the arrow are the words of the answer. */
    function tell(key) {
      if (told1) { told1.text.textContent = told1.own; told1.text.removeAttribute("textLength"); told1.text.removeAttribute("lengthAdjust"); told1 = null; }
      const answer = key && links.get(key).answer, g = answer && words.get(key), text = g?.querySelector(":scope > text");
      if (!text) return;
      const own = text.textContent, room = Number(g.querySelector("rect").getAttribute("width")) - 12 - 21 * g.querySelectorAll(".num").length;
      text.textContent = answer;
      const long = widthOf(text);
      told1 = { text, own };
      if (long > room) { if (room / long < 0.72) return tell(null); text.setAttribute("textLength", room); text.setAttribute("lengthAdjust", "spacingAndGlyphs"); }
    }

    /** How wide the words are, also while the zoom hides them. */
    const ruler = page.createElement("canvas").getContext("2d");
    function widthOf(text) {
      ruler.font = `${text.getAttribute("font-weight") || 400} ${text.getAttribute("font-size")}px ${root.getComputedStyle(text).fontFamily}`;
      return ruler.measureText(text.textContent).width;
    }

    /* ---------- times on the lines ---------- */

    const PENCIL = "M1.5 10.5l.6-2.6 6.2-6.2 2 2-6.2 6.2zM7 3l2 2";
    const add = (into, name, given, text) => {
      const node = page.createElementNS(svg.namespaceURI, name);
      for (const [key, value] of Object.entries(given)) node.setAttribute(key, value);
      if (text !== undefined) node.textContent = text;
      into.append(node);
      return node;
    };
    const timeWords = (i) => (timing === "motion" ? sayTime(Math.round(seconds[i] * 10) * 100) : run.steps[i].ms === null ? "?" : sayTime(run.steps[i].ms));

    /** With Timing open, every line of the run shows its time in place of its words. */
    function times(kind = timing) {
      timing = kind;
      page.body.classList.toggle("timing", Boolean(timing)); page.body.classList.toggle("timing-motion", timing === "motion");
      for (const sheet of sheets) { sheet.querySelector(".times")?.remove(); sheet.querySelector("svg").classList.remove("timed"); }
      if (!run) return;
      if (!timing) return;
      const here = shown(), layer = add(here, "g", { class: "times" }), waiting = [];
      const boxes = view === "map" ? [...shapes.values()].map((g) => g.querySelector(".box").getBBox()) : [], titles = all(".group > text, .part .fate").map((node) => node.getBBox());
      here.classList.add("timed");
      run.steps.forEach((step, i) => {
        let at = null;
        if (view === "map") {
          if (!step.link) return;
          const label = words.get(step.link)?.querySelector("rect"), path = lines.get(step.link)?.querySelector(".line");
          const middle = label ? { x: +label.getAttribute("x") + label.getAttribute("width") / 2, y: +label.getAttribute("y") + label.getAttribute("height") / 2 } : path?.getPointAtLength(path.getTotalLength() / 2);
          if (!middle) return;
          const long = path?.getTotalLength(), along = path ? [0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8].map((t) => path.getPointAtLength(long * t)) : [];
          at = [middle, ...along].flatMap((p) => [[0, 0], [0, -14], [0, 14], [0, -27], [0, 27], [-40, 0], [40, 0], [-60, 0], [60, 0], [-50, 14], [50, 14], [-50, -14], [50, -14]].map(([dx, dy]) => ({ x: p.x + dx, y: p.y + dy, off: Math.hypot(p.x - middle.x, p.y - middle.y) + Math.abs(dx) * 4 + Math.abs(dy) * 1.5 })));
        } else if (view === "lanes") {
          const texts = [...here.querySelectorAll(`[data-step="${i}"] > text[data-size="12"]:not([text-anchor=middle])`)];
          if (!texts.length) return;
          texts.forEach((text) => text.classList.add("row-words"));
          at = [{ x: +texts[0].getAttribute("x") - 3, y: +texts[0].getAttribute("y") - 1, off: 0, left: true }];
        } else {
          const row = here.querySelector(`[data-step="${i}"]`), line = row?.querySelector(".line")?.getBBox();
          for (const text of row?.querySelectorAll(".patch + text") || []) { text.classList.add("row-words"); text.previousElementSibling.classList.add("row-words"); }
          if (line) at = [{ x: line.x + line.width / 2, y: line.y + line.height / 2, off: 0 }];
        }
        if (!at) return;
        const g = add(layer, "g", { class: "time", "data-time": i, role: "button", tabindex: 0, "aria-label": `${say("edit_time", { n: i + 1 })}: ${timeWords(i)}` });
        const own = add(add(g, "g", { class: "size" }), "g", {}), count = view === "map" ? 19 + 6 : 6;
        const back = add(own, "rect", { class: "back", y: -13, height: 26, rx: 13, fill: "var(--board)", stroke: "var(--signal)", "stroke-width": 1.5 });
        const said = add(own, "text", { y: 4.7, "font-size": 13.5, "font-weight": timing === "motion" && !step.seconds ? 500 : 700, fill: "var(--ink)" }, timeWords(i));
        const pencil = add(own, "path", { class: "pencil", d: PENCIL, fill: "none", stroke: "var(--ink)", "stroke-width": 1.5, "stroke-linejoin": "round" });
        const long = widthOf(said), wide = 3.5 + count + long + 7 + 12 + 9, left = -wide / 2;
        back.setAttribute("x", left); back.setAttribute("width", wide);
        if (view === "map") {
          add(own, "circle", { cx: left + 13, r: 9.5, fill: "var(--signal)" });
          add(own, "text", { x: left + 13, y: 4.2, "font-size": 12, "font-weight": 700, fill: "var(--on)", "text-anchor": "middle" }, i + 1);
        }
        said.setAttribute("x", left + 3.5 + count);
        pencil.setAttribute("transform", `translate(${left + 10.5 + count + long} -6)`);
        if (at[0].left) at[0].x += wide / 2;
        waiting.push({ g, wide, at, link: view === "map" ? step.link : i });
        g.classList.toggle("now", i === index);
        const press = (event) => { event.stopPropagation(); event.preventDefault(); pen(i, g.querySelector(".back")); };
        on(g, "click", press);
        on(g, "keydown", (event) => { if (event.key === "Enter" || event.key === " ") press(event); });
      });
      settle(waiting, boxes, titles);
    }

    /** Every time takes the place on its line where it covers least. From far a time is 1.6 times
     *  as big, so it gets that much room. Two times on one line look for their places together. */
    function settle(waiting, boxes, titles) {
      const placed = [], room = (one, spot) => ({ x: spot.x - one.wide * 0.8, y: spot.y - 21.5, width: one.wide * 1.6, height: 43 });
      const hit = (a, b) => Math.max(0, Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y));
      for (const one of waiting) {
        one.at = one.at.map((spot) => ({ ...spot, room: room(one, spot) }));
        for (const spot of one.at) spot.bad = spot.off + boxes.reduce((sum, box) => sum + hit(spot.room, box), 0) + titles.reduce((sum, box) => sum + hit(spot.room, box), 0) / 3;
      }
      for (const link of new Set(waiting.map((one) => one.link))) {
        const [first, ...others] = waiting.filter((one) => one.link === link), cost = (spot) => spot.bad + placed.reduce((sum, box) => sum + 2 * hit(spot.room, box), 0);
        const least = (list, how) => list.reduce((best, spot) => { const now = how(spot); return now < best.now ? { spot, now } : best; }, { spot: list[0], now: Infinity });
        const near = (spot) => (others[0] ? least(others[0].at, (two) => cost(two) + 2 * hit(spot.room, two.room)) : { now: 0 });
        const start = least(first.at, (spot) => cost(spot) + near(spot).now).spot;
        for (const [one, spot] of [[first, start], ...others.map((one) => [one, null])]) {
          const now = spot || least(one.at, cost).spot;
          one.g.setAttribute("transform", `translate(${now.x} ${now.y})`);
          // On a very short line there is no room for the pencil. The whole time is a button anyway.
          if (boxes.reduce((sum, box) => sum + hit(now.room, box), 0) > 260) {
            one.g.querySelector(".pencil").remove();
            const back = one.g.querySelector(".back"); back.setAttribute("width", one.wide - 17);
            one.g.querySelector(".size > g").setAttribute("transform", "translate(8.5 0)");
          }
          placed.push(now.room);
        }
      }
    }

    /** The steps and the lanes also say how long it took so far. After a change they say it again. */
    function rowTimes() {
      const known = run.steps.map((step) => step.ms).filter((ms) => ms !== null), most = Math.max(...known), all = known.reduce((sum, ms) => sum + ms, 0);
      for (const sheet of sheets.filter((one) => one.dataset.run === run.id)) {
        let sum = 0, sure = true;
        run.steps.forEach((step, i) => {
          if (step.ms === null) sure = false; else sum += step.ms;
          const slowest = known.length > 1 && step.ms === most && most > SLOW * all;
          const text = (slowest ? say("row_slow", { x: sayTime(step.ms) }) : step.ms === null ? say("row_none") : sayTime(step.ms)) + (sum && i ? `, ${say(sure ? "row_sure" : "row_least", { x: sayTime(sum) })}` : "");
          const nodes = [...sheet.querySelectorAll(`[data-step="${i}"] > text[data-size="12"]:not([text-anchor=middle])`)];
          if (!nodes.length) return;
          const lanes = sheet.dataset.view === "lanes", parts = [""];
          for (const node of nodes) { node.setAttribute("fill", slowest ? "var(--alarm)" : "var(--quiet)"); node.setAttribute("font-weight", slowest ? 600 : 400); }
          for (const word of text.split(" ")) {
            const next = parts.at(-1) ? `${parts.at(-1)} ${word}` : word;
            nodes[0].textContent = next;
            if (lanes && widthOf(nodes[0]) > 178 && parts.length < nodes.length) parts.push(word); else parts[parts.length - 1] = next;
          }
          nodes.forEach((node, n) => {
            node.textContent = parts[n] || ""; node.removeAttribute("textLength");
            if (lanes && widthOf(node) > 180) { node.setAttribute("textLength", 180); node.setAttribute("lengthAdjust", "spacingAndGlyphs"); }
          });
        });
      }
    }

    /** "1,8 s" is fine too. It gives "" for nothing and null for what it can't read. */
    function readTime(text) {
      const typed = text.trim().replace(/(\d),(\d)/, "$1.$2").toLowerCase();
      if (!typed) return "";
      const [, n, word] = /^(\d+(?:\.\d+)?)\s*(\S*?)\.?$/.exec(typed) || [];
      if (!(Number(n) > 0)) return null;
      const unit = !word ? (timing === "motion" ? "s" : "ms") : Object.keys(TIMES).find((one) => word === one || word === `${one}s`);
      if (!unit) return null;
      const kept = `${Number(n)} ${unit}${TIMES[unit] >= TIMES.day && Number(n) !== 1 ? "s" : ""}`;
      return timeOf(kept) === null ? null : kept;
    }

    let writes = null;
    function pen(i, near) {
      halt(); chosen = null; panel();
      if (i !== index) { clock = startOf(i); show(i); }
      const box = $("pen"), step = run.steps[i], motionTime = timing === "motion";
      writes = i;
      box.hidden = false; box.classList.remove("wrong");
      box.querySelector("label").textContent = say("step_n", { n: i + 1, x: step.say });
      $("pen-why").textContent = say(motionTime ? "time_ex2" : "time_ex");
      const field = $("new-time");
      field.value = motionTime ? (step.seconds ? sayTime(step.seconds * 1000) : "") : step.ms === null ? "" : sayTime(step.ms);
      field.placeholder = motionTime ? `${say("auto")}: ${timeWords(i)}` : say("unknown");
      const home = box.offsetParent.getBoundingClientRect(), at = near.getBoundingClientRect(), up = at.top - home.top - box.offsetHeight - 8, low = at.bottom - home.top + 8;
      box.style.left = `${Math.min(home.width - box.offsetWidth - 12, Math.max(12, at.left + at.width / 2 - home.left - box.offsetWidth / 2))}px`;
      box.style.top = `${low + box.offsetHeight < home.height - 8 ? low : Math.max(8, Math.min(up, home.height - box.offsetHeight - 12))}px`;
      field.focus(); field.select();
    }
    function closePen(back) {
      if (writes === null) return;
      const i = writes;
      writes = null; $("pen").hidden = true;
      if (back) shown().querySelector(`[data-time="${i}"]`)?.focus({ preventScroll: true });
    }
    function write() {
      const i = writes, step = run.steps[i], kept = readTime($("new-time").value);
      if (kept === null || (timing === "motion" && kept && timeOf(kept) > 36e5)) { $("pen").classList.add("wrong"); $("pen-why").textContent = say("time_bad"); $("new-time").focus(); return; }
      if (timing === "motion") step.seconds = kept ? Math.max(0.5, timeOf(kept) / 1000) : undefined;
      else { step.takes = kept || undefined; step.ms = timeOf(kept); }
      hooks.timed(run.id, i, timing === "motion" ? { seconds: step.seconds } : { takes: step.takes });
      closePen(true);
      again();
    }
    /** After a change of a time: the same step, with everything that depends on it. */
    function again() {
      const here = index;
      retime(); rowTimes(); times(); moves = {};
      clock = here < 0 ? 0 : startOf(here);
      show(here);
    }

    /** The step is over and nothing moves on: the arrows show both ways again. */
    function rest(i) { tell(null); ways(i, null); follows(); }

    /** A step that people open by hand moves once, so that they see both ways too. */
    function glimpse(i) {
      if (calm.matches || playing || !run || i < 0) return;
      hooks.peek();
      const mine = turnOf += 1, total = Math.min(seconds[i], motion(i).need / 0.94 + 0.2);
      let from = 0;
      const go = (now) => {
        if (mine !== turnOf || playing || index !== i) return;
        from ||= now;
        const t = (now - from) / 1000;
        move(i, Math.min(t, total), total);
        if (t < total) root.requestAnimationFrame(go); else rest(i);
      };
      root.requestAnimationFrame(go);
    }

    function jump(i) {
      if (i < 0 || i > lastStep()) return;
      chosen = null;
      clock = startOf(i);
      show(i);
      panel();
    }

    function play() {
      if (!run) return;
      if (index < 0 || clock >= startOf(lastStep() + 1) - 0.01) { clock = 0; chosen = null; panel(); show(0); }
      playing = true;
      last = 0;
      hooks.began();
      $("play").textContent = say("pause");
      root.requestAnimationFrame(tick);
    }

    function halt() {
      playing = false;
      turnOf += 1;
      tell(null);
      if ($("play")) $("play").textContent = say("run");
    }

    function tick(now) {
      if (!playing) return;
      if (last) clock += Math.min(0.25, (now - last) / 1000);
      last = now;
      if (clock >= startOf(lastStep() + 1)) {
        if (!$("again").checked) { halt(); rest(lastStep()); return hooks.over(); }
        clock = 0;
      }
      let i = 0;
      while (i < lastStep() && clock >= startOf(i + 1)) i += 1;
      if (i !== index) show(i);
      move(i, clock - startOf(i), seconds[i]);
      root.requestAnimationFrame(tick);
    }

    /* ---------- page ---------- */

    function step(way) {
      if (!run) return;
      halt();
      if (index + way < 0) { clock = 0; show(-1); } else { jump(index + way); glimpse(index); }
    }

    /** Back to the start: nothing runs, no step is open, and people see everything again. */
    function stop() {
      if (!run) return;
      halt();
      clock = 0; chosen = null;
      show(-1); panel();
      hooks.stopped();
      $("play").focus({ preventScroll: true });
    }

    function nearest(id, dx, dy) {
      const box = (key) => {
        const rect = shapes.get(key).querySelector(".box"), at = (name) => Number(rect.getAttribute(name));
        return [at("x") + at("width") / 2, at("y") + at("height") / 2];
      };
      const [x, y] = box(id);
      let best = null, least = Infinity;
      for (const key of shapes.keys()) {
        const [a, b] = box(key), ahead = (a - x) * dx + (b - y) * dy, aside = Math.abs((a - x) * dy) + Math.abs((b - y) * dx);
        if (key !== id && ahead > 0 && ahead + 2 * aside < least) { best = key; least = ahead + 2 * aside; }
      }
      return best;
    }

    for (const [id, g] of shapes) {
      g.setAttribute("tabindex", "0");
      g.setAttribute("role", "button");
      name(id, g);
      on(g, "click", (event) => { event.stopPropagation(); choose(chosen === id ? null : id); });
      on(g, "keydown", (event) => {
        const way = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1] }[event.key];
        if (event.key === "Enter" || event.key === " ") choose(chosen === id ? null : id);
        else if (way) { const next = nearest(id, ...way); if (next) shapes.get(next).focus(); }
        else return;
        event.preventDefault();
        event.stopPropagation();
      });
    }
    for (const table of [lines, words]) {
      for (const [key, g] of table) on(g, "click", (event) => { event.stopPropagation(); choose(chosen === key ? null : key); });
    }
    on(svg, "click", () => choose(null));
    for (const g of heads) on(g, "click", () => choose(chosen === g.dataset.part ? null : g.dataset.part));
    for (const row of sheets.slice(1).flatMap((sheet) => [...sheet.querySelectorAll("[data-step]")])) {
      on(row, "click", () => { halt(); jump(Number(row.dataset.step)); glimpse(index); });
    }
    on(page, "keydown", (event) => {
      if (event.key === "Escape") choose(null);
      if (event.target.closest?.("input, select, textarea, button, summary, dialog")) return;
      if (event.key === "/") { event.preventDefault(); $("find").focus(); }
      if (event.key === " " && run) { event.preventDefault(); playing ? halt() : play(); }
      if (page.body.classList.contains("present") && event.key === "ArrowRight") step(1);
      if (page.body.classList.contains("present") && event.key === "ArrowLeft") step(-1);
    });
    if (runs.size) {
      $("run").hidden = false;
      $("runs").replaceChildren(...[...runs.values()].map((one) => make("option", { value: one.id, textContent: one.name })));
      on($("runs"), "change", () => pick($("runs").value));
      on($("play"), "click", () => (playing ? halt() : play()));
      on($("stop"), "click", stop);
      on($("back"), "click", () => step(-1));
      on($("next"), "click", () => step(1));
      const typed = (input, set) => on(input, "change", () => {
        const value = Number(input.value);
        set(input.value !== "" && value > 0 ? Math.min(value, 3600) : undefined);
        again();
      });
      typed($("whole"), (value) => { run.seconds = value; hooks.timed(run.id, "whole", { seconds: value }); });
      on($("pen"), "submit", (event) => { event.preventDefault(); write(); });
      on($("pen"), "keydown", (event) => { if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); closePen(true); } });
      on(page, "pointerdown", (event) => { if (writes !== null && !$("pen").contains(event.target)) closePen(); });
      pick(([...runs.values()].find((one) => one.start === "auto") || runs.values().next().value).id);
    }
    else { $("run").hidden = true; see(view); }
    let asked = "";
    try { asked = decodeURIComponent(root.location.hash.slice(1)); } catch { /* a broken link opens the whole drawing */ }
    if (parts.has(asked) || links.has(asked)) choose(asked, true);
    else {
      panel();
      if (run?.start === "auto" && !calm.matches) play();
    }
    if (run && hooks.changed()) { rowTimes(); }
    return { shown, times, about: () => ({ view, run: run?.id, index, chosen, off: [...off] }), see, end() { closePen(); playing = false; life.abort(); $("dot")?.remove(); },
      back({ run: id, index: i, chosen: one, off: gone = [] }) { gone.forEach((part) => off.add(part)); if (gone.length) refresh(); if (id && runs.has(id)) { pick(id); if (i >= 0) jump(i); } if (one) choose(one, true); }, pick, play, halt, choose, source, walk: () => run && show(index), trip: () => trip, go(i) { halt(); jump(i); glimpse(i); },
      /** For the film: `pose` puts the drawing in the state of one leg of a step. */
      get seconds() { return seconds; }, get last() { return lastStep(); }, get run() { return run; }, where,
      pose(i, n = 0) { if (i !== index) show(i); if (n === null) rest(i); else if (trip[i]?.[n]) flow(i, trip[i][n]); }, replay: () => { $("dot")?.remove(); } };
  }

  const api = { timeOf, sayTime, open, walk, share, chain, journey };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Drawing = { start };
})(typeof window === "object" ? window : globalThis);
