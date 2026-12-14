/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The page around a drawing. Everything is read from the JSON inside the page.
 * A run is a small simulation: switch a part off, and the page shows what still works.
 */
(function (root) {
  "use strict";

  const { TIMES, timeOf, sayTime, open, moments, clock, walk, share, hurry, joined, chain, journey } = Runs;

  /** Start one drawing. `hooks` are what the frame around it does, and `say` has its words.
   *  `end` takes all listeners away, so that the drawing can start again with other times. */
  function start(page, hooks, { source, say, first = "map" }) {
    const $ = (id) => page.getElementById(id), life = new AbortController();
    const on = (node, name, action) => node.addEventListener(name, action, { signal: life.signal });
    const { parts, links, runs } = hooks.open?.(source) || open(source);
    const sheets = [...page.querySelectorAll("#stage > [data-view]:not(.ghost)")];
    const svg = sheets[0].querySelector("svg");
    const heads = sheets.slice(1).flatMap((sheet) => [...sheet.querySelectorAll("[data-part]")]);
    const all = (selector) => [...svg.querySelectorAll(selector)];
    const shapes = new Map(all("[data-part]").map((g) => [g.dataset.part, g]));
    const lines = new Map(all(".link").map((g) => [g.dataset.link, g]));
    const words = new Map(all(".label").map((g) => [g.dataset.link, g]));
    const bridges = all(".bridge");
    const calm = root.matchMedia ? root.matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
    const tree = Causes.open(source);  // what leads to what, when the drawing says what a part needs
    const off = new Set(hooks.off?.() || []), offs = () => hooks.offs?.() || [...off].map((id) => parts.get(id).name);
    const follow1 = (one) => hooks.walk?.(one, off) || walk(one, off);
    let held = null;
    const id0 = runs.keys().next().value;
    let view = first;
    const items = new Map();  // which entry people see, in each view that shows entries of its own table
    let trip = [], turns = [], turnOfStep = [], moves = {}, flowing = "", saying = [], alone = false, turnOf = 0, timing = hooks.timing();
    let chosen = null, run = null, passed = 0, index = -1, playing = false, last = 0, seconds = [], walked = null, gear = null;

    const make = (tag, { textContent, ...props } = {}, ...children) => {
      const node = Object.assign(page.createElement(tag), textContent === undefined ? {} : { textContent: say.whole(textContent) }, props);
      node.append(...children.filter((child) => child !== null && child !== undefined));
      return node;
    };
    const press = (text, icon, action, props = {}) => Buttons.set(make("button", { type: "button", onclick: action, ...props }), text, icon);
    const both = (names) => names.map(say.apart).join(say("and"));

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
      return line ? say("found_in", { x: file, n: line }) : say("from", { x: from });
    }

    function facts(table) {
      const rows = Object.entries(table || {});
      if (!rows.length) return null;
      return make("dl", {}, ...rows.flatMap(([name, value]) => {
        const [text, from, written = text] = Array.isArray(value) ? value : [value];
        const known = text !== null && text !== undefined && text !== "";
        return [
          make("dt", { textContent: name }),
          make("dd", { className: known ? "" : "unknown" }, known ? String(text) : say("unknown"),
            known && from ? make("small", { textContent: origin(String(from), String(written)) }) : null),
        ];
      }));
    }

    function iconNote(part) {
      const icon = source.look?.icons?.[source.parts[part.id].icon];
      if (!icon?.copy) return null;
      return make("p", { className: "note", textContent: [say("icon_from", { x: icon.from }), icon.rule && say(icon.read ? "icon_rule_read" : "icon_rule", { x: icon.rule, d: icon.read })].filter(Boolean).join(" ") });
    }

    function touching(id) {
      const out = [...links.values()].filter((link) => link.start === id);
      const into = [...links.values()].filter((link) => link.end === id);
      const list = (title, found, side) => found.length ? [
        make("h3", { textContent: title }),
        make("ul", {}, ...found.map((link) => make("li", {},
          press(parts.get(link[side]).name, side === "end" ? "to" : "from", () => choose(link[side])),
          link.name ? press(link.name, "link", () => choose(link.key), { className: "words" }) : null))),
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
      if (offs().length && chosen === null) all_on(); else choose(null);
      page.body.classList.remove("open");
    }

    function mark(id) {
      id = hooks.address?.(id) ?? id;
      try { root.history.replaceState(null, "", id ? `#${encodeURIComponent(id).replaceAll("%2F", "/")}` : root.location.pathname + root.location.search); }
      catch { /* a page opened from a file or a frame may refuse this */ }
    }

    function panel() {
      const box = $("panel");
      page.body.classList.toggle("open", chosen !== null || offs().length > 0);
      box.replaceChildren(press(say("close"), "close", close, { className: "close" }));
      if (offs().length) box.append(outage());
      const part = parts.get(chosen), link = links.get(chosen);
      if (part) {
        const isOff = off.has(part.id);
        box.append(make("section", {}, ...[
          make("h2", { textContent: part.name }),
          part.kind || part.outside ? make("p", { className: "kind", textContent: say.list([part.kind, part.outside && say("outside")].filter(Boolean)) }) : null,
          facts({ ...Causes.ofPart(source, part.id, say), ...part.facts }),
          hooks.holds?.(part.id),
          hooks.icons?.(part.id),
          iconNote(part),
          ...touching(part.id),
          make("div", { className: "row" },
            press(say("fwd"), "to", () => follow("out")), press(say("bwd"), "from", () => follow("in"))),
          runs.size || tree.causes.has(part.id) ? press(whatIf(part.id, isOff), "power", () => toggle(part.id), { className: "main" }) : null,
        ].filter(Boolean)));
      } else if (link) {
        box.append(make("section", {}, ...[
          make("h2", { textContent: say("a_to_b", { a: parts.get(link.start).name, b: parts.get(link.end).name }) }),
          link.name && !comes(link) ? make("p", { className: "kind", textContent: link.name }) : null,
          comes(link) ? make("dl", { className: "both" }, sign("in"), make("dt", { textContent: say("asks") }), make("dd", { textContent: link.name || say("unknown") }),
            sign("out"), make("dt", { textContent: say("answers") }), make("dd", { textContent: link.answer || say("answers_open") })) : null,
          link.waits === false ? make("p", { textContent: say("no_wait") }) : null,
          facts({ ...Causes.ofLink(source, link.key, say), ...link.facts }),
          make("div", { className: "row" }, press(parts.get(link.start).name, "from", () => choose(link.start)),
            press(parts.get(link.end).name, "to", () => choose(link.end))),
        ].filter(Boolean)));
      } else if (!offs().length) {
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

    function sentence(one, outcome, names = parts) {
      if (outcome.result === "works") return say("works");
      if (outcome.result === "works differently") return say("differs", { x: say.list([...new Set(changes(outcome))], true) || say("left_out_step") });
      if (outcome.result === "stops") return say("stops_at", { n: one.steps[outcome.end].number, x: deeper(outcome) + why(outcome) });
      return say("not_said", { n: one.steps[outcome.end].number + deeper(outcome), x: missing(outcome, names) });
    }

    /** The steps in the drawings inside that lead to the place where it really broke. */
    const deeper = (outcome) => (outcome.small ? Nest.bottom(outcome).map(({ place, end, run: id }) => say("deeper", { x: place.name, n: place.runs.get(id).steps[end].number })).join("") : "");
    const missing = (outcome, names = parts) => (outcome.small ? Nest.bottom(outcome).at(-1).place.parts : names).get(outcome.missing).name;
    /** What is different, here and in the drawings inside. */
    const changes = (outcome) => [...outcome.skipped.values(), ...(outcome.changed || []).flatMap(changes)].filter(Boolean);
    const why = (outcome) => (outcome.say === null ? `: ${say("nobody")}` : outcome.say ? `: ${outcome.say}` : "");

    /** A part in a tree of causes doesn't stop. It happens. */
    const caused = (id) => tree.causes.has(id), whatIf = (id, isOff) => say(caused(id) ? (isOff ? "take_back" : "what_happens") : isOff ? "on_again" : "what_if");
    /** What the causes that people switched on lead to, at each top that has to do with them. */
    function led() {
      const now = Causes.follow(tree, off), name1 = (id) => parts.get(id).name;
      return Causes.tops(tree).flatMap((top) => {
        const all = [...Causes.below(tree, top)], here = all.filter((id) => off.has(id)), state = now.get(top);
        if (!here.length) return [];
        const by = all.filter((id) => id !== top && now.get(id) === state && tree.causes.get(id).length && !off.has(id)).map(name1);
        const asks = all.filter((id) => now.get(id) === Causes.OPEN && !(id in tree.needs)).map(name1);
        const words = state === Causes.YES ? (by.length ? say("happens_by", { x: both(by) }) : say("happens")) : state === Causes.NO ? say("happens_not") : say("happens_open", { x: both(asks) });
        return [make("li", { className: state }, press(name1(top), "map", () => choose(top)), make("span", { textContent: words }))];
      });
    }

    function outage() {
      const names = both(offs()), only = off.size > 0 && [...off].every(caused);
      const line = (one, outcome, all, action, icon = "play") => make("li", { className: outcome.result.replaceAll(" ", "-") }, press(one.name, icon, action), make("span", { textContent: sentence(one, outcome, all) }));
      return make("section", { className: "outage" }, make("h2", { textContent: say(only ? "when_happens" : "without", { x: names }) }),
        hooks.sleeps?.() || null,
        tree.causes.size ? make("ul", {}, ...led()) : null,
        make("ul", {}, ...[...runs.values()].map((one) => line(one, follow1(one), parts, () => { pick(one.id); play(); }))),
        // The drawings around this one feel it too.
        ...(hooks.around?.() || []).flatMap(({ name: place, parts: all, runs: list, open: go }) => [
          make("h3", { textContent: say("up_there", { x: place }) }), make("ul", {}, ...list.map(([one, outcome]) => line(one, outcome, all, go, "leave")))]),
        press(say(only ? "none_happens" : "all_on"), "power", all_on));
    }

    function all_on() { off.clear(); hooks.allOn?.(); refresh(); }

    function toggle(id) {
      if (!off.delete(id)) off.add(id);
      hooks.switched?.(id, off.has(id));
      refresh();
    }

    function refresh() {
      const now = Causes.follow(tree, off);
      for (const [id, g] of shapes) {
        g.classList.toggle("off", off.has(id) && !caused(id));
        g.classList.toggle("happens", now.get(id) === Causes.YES);
        g.querySelector(".badge")?.remove();
        if (off.has(id)) g.append(badge(g.querySelector(".box"), say(caused(id) ? "yes" : "off")));
        else if (hooks.within?.(id)) g.append(badge(g.querySelector(".box"), say("inside_off", { n: hooks.within(id) })));
        name(id, g);
      }
      for (const g of heads) g.classList.toggle("off", off.has(g.dataset.part));
      if (run) pick(run.id);
      panel();
    }

    function badge(box, words = say("off")) {
      const at = (name) => Number(box.getAttribute(name));
      const g = page.createElementNS(svg.namespaceURI, "g");
      const add = (tag, attributes, text) => {
        const node = page.createElementNS(svg.namespaceURI, tag);
        for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
        if (text) node.textContent = text;
        g.append(node);
      };
      g.setAttribute("class", "badge");
      const wide = words.length > 3 ? 14 + words.length * 6.3 : 34, mine = words.length > 3, far = mine ? 22 + wide : 42, x = say.rtl ? at("x") + far - wide : at("x") + at("width") - far, y = mine ? at("y") + at("height") - 14 : at("y") - 10;  // beside the sign for a drawing inside
      add("rect", { x, y, width: wide, height: 20, rx: 10 });
      add("text", { x: x + wide / 2, y: y + 14, "text-anchor": "middle", "font-size": 12, "font-weight": 700 }, Mirror.line(words));
      return g;
    }

    function name(id, g) {
      const part = parts.get(id);
      g.setAttribute("aria-label", say.list([part.name, part.kind, part.inside && say("holds"), off.has(id) && say(caused(id) ? "is_happening" : "is_off")].filter(Boolean)));
    }

    /* ---------- views ---------- */

    const shown = () => sheets.find((sheet) => !sheet.hidden).querySelector("svg");
    const rows = () => [...shown().querySelectorAll("[data-step]")];

    /** The map, or the chosen run in another view. The Play button works in all of them. */
    function see(name) {
      const there = new Set(sheets.map((sheet) => sheet.dataset.view));
      view = there.has(name) ? name : "map";  // a smaller drawing may have nothing for this view
      for (const sheet of sheets) {
        sheet.hidden = sheet.dataset.view !== view || Boolean(sheet.dataset.run) && sheet.dataset.run !== run?.id;
      }
      const own = sheets.filter((sheet) => sheet.dataset.view === view && sheet.dataset.item), now = own.find((sheet) => sheet.dataset.item === items.get(view)) || own[0];
      for (const sheet of own) sheet.hidden = sheet !== now;
      if (now) items.set(view, now.dataset.item);
      $("run").hidden = !run || Views.of(view).runs === false;
      hooks.views(view, there, own.map(({ dataset }) => ({ id: dataset.item, name: dataset.name })), now?.dataset.item);
      clear();
      times();
      hooks.seen(shown(), view);
      trace(true);
    }

    function trace(scroll) {
      if (run) Views.of(view).trace?.({ svg: shown(), run, runs, index, moment: (i) => turnOfStep[i], off: offs().length > 0, walk: follow1 });
      for (const row of rows()) {
        const n = Number(row.dataset.step), m = turnOfStep[n], dead = m > lastStep();
        row.classList.toggle("now", m === index);
        row.classList.toggle("dead", dead);
        row.classList.toggle("skipped", left(n));
        row.classList.toggle("broken", n === walked.end);
      }
      if (scroll && index >= 0) hooks.row(rows().filter((row) => turnOfStep[row.dataset.step] === index), view, trip[index].flatMap((one) => one.legs));
    }

    /* ---------- runs ---------- */

    function pick(id) {
      halt();
      run = runs.get(id);
      svg.classList.toggle("other", id !== id0);
      walked = follow1(run); held = null;
      arrange();
      passed = 0; index = -1;
      $("runs").value = id;
      hooks.picked();
      $("whole").value = run.seconds || "";
      $("again").checked = Boolean(run.repeat);
      retime();
      Mirror.within(svg, numbers);
      see(view);
      show(-1);
    }

    /** Which steps people see together, and the way of every point. */
    function arrange() {
      turns = moments(run, alone);
      turnOfStep = run.steps.map((_, i) => turns.findIndex((list) => list.includes(i)));
      trip = journey(run, links, walked, turns); moves = {};
      // The bar keeps one height during a run, also when a moment has a line for each way.
      $("say").parentNode.style.setProperty("--ways", Math.max(...turns.map((list) => list.length)));
      hooks.splits?.(run.splits.some((split) => split.kind === "together"), alone);
    }
    /** Steps of a moment that really happen, and those that somebody left out. */
    const left = (i) => walked.skipped.has(i) || walked.late.has(i);

    function retime() {
      // Somebody's own times count, or one speed for everything.
      const { own = true, speed = "medium" } = hooks.speed?.() || {}, whole = own ? run.seconds : undefined;
      const steps = turns.map((list) => joined(list.map((i) => (own ? run.steps[i] : { ...run.steps[i], seconds: undefined }))));
      gear = null;
      seconds = share(steps, whole);
      // A long way with many answers gets the time that people need to follow it.
      const need = whole || calm.matches ? [] : steps.map((_, m) => motion(m, "map").need);
      if (need.length) seconds = seconds.map((time, m) => (steps[m].seconds ? time : Math.max(time, need[m] * 0.75)));
      if (!whole) seconds = hurry(seconds, steps, speed, need);
      const used = seconds.reduce((sum, s) => sum + s, 0);
      $("whole").placeholder = used.toFixed(0);
      $("longer").textContent = whole && used > whole + 0.05 ? say("need", { n: used.toFixed(0) }) : "";
    }

    /** Another speed while the run is somewhere. The moment that people see keeps its plan and only
     *  goes faster or slower, so no point jumps. The next moments have the new times already. */
    function repace() {
      if (!run) return;
      const m = index, at = m < 0 ? 0 : passed - startOf(m), long = seconds[m];
      retime();
      if (m >= 0) {
        if (at > 0 && at < long) { gear = { m, now: seconds[m], rate: long / seconds[m] }; seconds[m] = long; }
        passed = startOf(m) + Math.min(at, seconds[m]);
        $("real").textContent = pace(m);
      }
      times();
    }
    /** How long a moment takes in the chosen speed. */
    const longOf = (m) => (gear?.m === m ? gear.now : seconds[m]);
    function newGear(m) {
      if (!gear || gear.m === m) return;
      if (m > gear.m) passed += gear.now - seconds[gear.m];
      seconds[gear.m] = gear.now; gear = null;
    }

    const lastStep = () => (walked.end === null ? turns.length - 1 : turnOfStep[walked.end]);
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
            const { number } = run.steps[i], small = number.length > 2, g = add(group, "g", { class: "num" }), at = x + (n - (steps.length - 1) / 2) * 22;
            add(g, "circle", { cx: at, cy: y, r: 10, fill: "var(--signal)" });
            add(g, "text", { x: at, y: y + (small ? 3.4 : 4.3), "font-size": small ? 9.5 : 12.48, "font-weight": 700, fill: "var(--on)", "text-anchor": "middle", "data-size": small ? 9.5 : 12 }, number);
          });
        }
      }
      hooks.numbered?.(svg);
      for (const g of svg.querySelectorAll(".num")) {
        const i = run.steps.findIndex((step) => step.number === g.textContent), own = g.closest(".own");
        if (!run.steps[i] || (id0 !== run.id && !own)) continue;
        g.setAttribute("role", "button"); g.setAttribute("aria-label", say("step_n", { n: run.steps[i].number, x: run.steps[i].say }));
        g.onclick = (event) => { event.stopPropagation(); const m = turnOfStep[i]; if (m > lastStep()) return; halt(); jump(m); glimpse(m); };
      }
    }

    function show(m) {
      const list = turns[m];
      newGear(m);
      index = m; flowing = ""; tell([]);
      if (!list || !playing) clear();
      trace(true);
      for (const table of [lines, words, shapes]) for (const g of table.values()) g.classList.remove("now", "been", "back", "in");
      $("stop").disabled = !list;
      $("nth").textContent = list ? `${[...new Set(list.map((i) => run.steps[i].number.replace(alone ? "" : /\D/, "")))].join(", ")} / ${Number.parseInt(run.steps.at(-1).number, 10)}` : "";
      for (const g of shown().querySelectorAll(".time")) g.classList.toggle("now", turnOfStep[g.dataset.time] === m);
      if (!list) {
        light(null);
        $("say").textContent = run.name;
        $("real").textContent = say("hint");
        return;
      }
      const seen = new Set(), used = new Set(), here = (id) => shapes.get(id)?.classList.add("now");
      turns.slice(0, m + 1).forEach((steps, n) => steps.forEach((i) => {
        if (left(i)) return;
        const { needs, link } = run.steps[i];
        needs.forEach((id) => seen.add(id));
        if (link) { used.add(link); lines.get(link)?.classList.add(n === m ? "now" : "been"); }
        if (n === m) needs.forEach(here);
      }));
      const steps = list.map((i) => run.steps[i]);
      for (const step of steps) { step.needs.forEach((id) => seen.add(id)); if (step.link) used.add(step.link); }
      if (view === "map") hooks.step({ parts: [...new Set([...steps.flatMap((step) => step.needs), ...legsOf(m).flatMap((leg) => [leg.from, leg.to])])], links: steps.map((step) => step.link).filter(Boolean) });
      light(seen, used);
      ways(m, calm.matches || !legsOf(m).length ? null : new Map());
      follows();
      tellSteps(list);
      $("real").textContent = pace(m);
    }

    /** One sentence, or one for each way with its number. */
    function tellSteps(list) {
      const said = list.filter((i) => list.length === 1 || !walked.late.has(i));
      if (said.length < 2) $("say").textContent = told(said[0] ?? list[0]);
      else $("say").replaceChildren(...said.map((i) => make("span", { className: "way" }, make("b", { textContent: run.steps[i].number }), ` ${told(i)} `)));
      $("say").classList.toggle("several", said.length > 1);
      $("say").dataset.many = said.length;
    }

    function told(i) {
      const step = run.steps[i];
      if (walked.late.has(i)) return say("too_late");
      if (walked.skipped.has(i)) return say("left_out", { x: walked.skipped.get(i) || step.say });
      if (i !== walked.end) return step.say;
      if (walked.result === "stops") return say("stops_here", { x: deeper(walked) + why(walked) });
      return say("ask_owner", { x: missing(walked) });
    }

    /** Real time: ways that go together count once, as in `runs.py`. A step that is left out takes none. */
    function pace(m) {
      const list = turns[m];
      if (list.includes(walked.end)) return "";
      const taken = { ...run, steps: run.steps.map((step, i) => (walked.skipped.has(i) ? { ...step, ms: walked.lost[step.split]?.has(step.way) ? Infinity : 0 } : step)) };
      const ends = clock(taken), split = run.splits[run.steps[list[0]].split];
      let mine = list.filter((i) => !left(i));
      const first = split?.wait === "first" && mine.find((i) => run.steps[i].way === Runs.ahead(run, run.steps[i].split, walked.lost[run.steps[i].split]));
      if (first !== undefined && first !== false) mine = [first];
      // A moment in which nothing happens has the time of the moment before it.
      const before = turns.slice(0, m).findLast((one) => one.some((i) => !left(i))) || list;
      const done = (mine.length ? mine : before.filter((i) => !left(i))).map((i) => ends[i]);
      const sum = Math.max(0, ...done.map((end) => end.ms)), real = sum ? say(done.every((end) => end.sure) ? "so_far" : "so_far_least", { x: sayTime(sum) }) : say("real_unknown");
      const ms = Math.max(0, ...mine.map((i) => run.steps[i].ms || 0));
      if (!ms) return real;
      const ratio = (longOf(m) * 1000) / ms;
      const speed = ratio >= 1.05 ? say("slower", { n: round(ratio) }) : ratio <= 0.95 ? say("faster", { n: round(1 / ratio) }) : say("same_speed");
      return `${real} ${speed}`;
    }

    const round = (n) => (n < 10 ? Number(n.toFixed(1)) : Math.round(n));

    /* ---------- the moving points ---------- */

    /** The ways that carry something in one moment, without the empty ones. */
    const legsOf = (m) => trip[m].flatMap((track) => track.legs.filter((leg) => leg.kind === "go"));

    /** What the points need to know about the drawing. It depends on the view. */
    function sight(view) {
      const here = shown(), edges = new Map(), long = (step) => {
        const list = turns[turnOfStep[step]] || [], known = list.map((i) => run.steps[i].ms);
        // Ways that go at the same time end one after the other, as in real life.
        return list.length < 2 || known.includes(null) ? 1 : 0.6 + (0.4 * run.steps[step].ms) / Math.max(1, ...known);
      };
      if (view === "map") {
        const edge = (id) => {
          if (!edges.has(id)) {
            const path = page.createElementNS(svg.namespaceURI, "path"), points = [];
            path.setAttribute("d", hooks.edge(shapes.get(id)));
            const all = path.getTotalLength(), count = Math.max(8, Math.round(all / 4));
            for (let n = 0; n < count; n += 1) { const { x, y } = path.getPointAtLength((all * n) / count); points.push({ x, y }); }
            edges.set(id, Motion.line(points));
          }
          return edges.get(id);
        };
        return {
          share: long,
          road(leg) {
            const path = leg.link && lines.get(leg.link)?.querySelector(".line");
            if (!path) return null;
            // The line stops before the head of the arrow, and the point goes on to the edge of the box.
            const all = path.getTotalLength(), own = (length) => { const { x, y } = path.getPointAtLength(leg.back ? all - length : length); return { x, y }; };
            const a = Motion.near(edge(leg.from), own(0)), b = Motion.near(edge(leg.to), own(all)), first = Motion.line([a, own(0)]), last = Motion.line([own(all), b]);
            return { long: first.long + all + last.long, at: (length) => (length < first.long ? first.at(length) : length <= first.long + all ? own(length - first.long) : last.at(length - first.long - all)) };
          },
          glide: (leg, now) => Motion.line([now, Motion.near(edge(leg.to), now)]),
          join: (id, from, to) => Motion.around(edge(id), from, to),
          home: (id) => edge(id).at(0),
        };
      }
      const column = (id) => { const b = here.querySelector(`[data-part="${id}"] .box`);
        // The heads of the steps are a little bigger than on the map.
        return b && (Number(b.getAttribute("x")) + b.getAttribute("width") / 2) * Number(b.closest("[data-scale]")?.dataset.scale || 1);
      };
      const level = (step) => { const row = here.querySelector(`[data-step="${step}"]`), way = (row?.querySelector?.(".line") || row?.querySelector?.(".press"))?.getBBox(); return way ? way.y + way.height / 2 : null; };
      const spot = (id, step) => { const x = column(id), y = level(step); return y === null || !x ? null : { x, y }; };
      return {
        share: long,
        road(leg) {
          const from = spot(leg.from, leg.step), to = spot(leg.to, leg.step);
          if (!from || !to || leg.kind === "walk") return null;
          const side = Math.sign(to.x - from.x);
          return Motion.line([{ ...from, x: from.x + 12 * side }, { ...to, x: to.x - 12 * side }]);
        },
        glide: (leg, now) => { const x = column(leg.to); return Motion.line([now, { x: x ?? now.x, y: now.y }]); },
        // From row to row a point goes down on the line of its part.
        join: (id, from, to) => { const x = column(id) ?? from.x; return Motion.line([from, { x, y: from.y }, { x, y: to.y }, to]); },
        home: (id, leg) => spot(id, leg.step),
        level: (leg) => spot(leg.from, leg.step),
      };
    }

    /** Everything is worked out from the moment alone, so it looks the same after a jump, a pause or
     *  a change of the view. */
    function motion(m, from = view) {
      const key = `${run.id} ${from} ${alone}`;
      if (moves.key !== key) moves = { key, plan: Views.of(from).moves ? Motion.plan(trip, sight(from)) : null };
      return moves.plan?.[m] || { tracks: [], need: 0 };
    }

    /** Where the points are `t` seconds after the moment began, or null when nothing moves. */
    function where(m, t, total) {
      const dots = motion(m).tracks.map((track) => Motion.spot(track, t, total)).filter(Boolean);
      if (!dots.length) return null;
      // Who is ready before the others waits for them, with a quiet ring.
      const busy = dots.some((dot) => dot.kind !== "rest");
      for (const dot of dots) dot.waits = Boolean(dot.ready) && dot.kind === "rest" && (dot.more || busy);
      const state = new Map(dots.map((dot) => [dot.id, dot.go]));
      return { dots, state, mark: [...state].join(" ") };
    }

    const clear = () => $("dots")?.remove();

    /** Put the points there. */
    function move(m, t, total) {
      const now = calm.matches ? null : where(m, t, total);
      if (!now) return clear();
      let layer = $("dots");
      if (!layer) { layer = page.createElementNS(svg.namespaceURI, "g"); layer.id = "dots"; shown().append(layer); }
      const ids = new Set(now.dots.map((dot) => `${dot.id}`));
      for (const node of [...layer.children]) if (!ids.has(node.dataset.id)) node.remove();
      for (const { id, at, turn, clear: seen, ring, waits, empty, kind } of now.dots) {
        let dot = [...layer.children].find((node) => node.dataset.id === `${id}`);
        if (!dot) {
          dot = add(layer, "g", { class: "dot", "data-id": id });
          const same = add(dot, "g", { class: "same" });
          add(same, "circle", { r: 10, opacity: 0 });
          add(same, "g", { class: "rider" }).append(...Rider.nodes(hooks.rider()));
        }
        const [circle, rider] = dot.firstChild.children;
        circle.setAttribute("opacity", ring !== null ? (1 - ring).toFixed(2) : waits ? 0.7 : 0); circle.setAttribute("r", (ring !== null ? 10 + 12 * ring : 13).toFixed(1));
        rider.setAttribute("opacity", (seen * (empty ? 0.5 : 1)).toFixed(2)); rider.setAttribute("transform", `rotate(${hooks.rider().turn ? turn.toFixed(1) : 0})`);
        dot.dataset.way = kind;
        dot.setAttribute("transform", `translate(${at.x.toFixed(2)} ${at.y.toFixed(2)})`);
      }
      flow(m, now.state);
    }

    /** The arrows show the same as the points: the ways that are used now, and their words. */
    function flow(m, state) {
      const mark = `${run.id} ${m} ${[...state].join(" ")}`;
      if (flowing === mark) return;
      flowing = mark;
      const now = current(m, state), keys = new Set(now.map((leg) => leg.link));
      for (const leg of legsOf(m)) {
        const g = lines.get(leg.link), on = keys.has(leg.link);
        g?.classList.toggle("now", on); g?.classList.toggle("been", !on);
        g?.classList.add("lit"); words.get(leg.link)?.classList.add("lit");
      }
      ways(m, state);
      follows();
      tell(now.filter((leg) => leg.back).map((leg) => leg.link));
    }

    /** The way that each point uses now. `state` says for each point the number of that way. */
    const mine = (track) => track.legs.filter((leg) => leg.kind === "go");
    const current = (m, state) => trip[m].map((track) => mine(track)[state.get(track.id) || 0]).filter(Boolean);

    /** Which heads an arrow shows during a run. The arrow in use shows only the way that is used
     *  now. An arrow that still waits for its answer keeps the big head. When the answer is there,
     *  both heads are back. `state` is null when the moment is over. */
    function ways(m, state) {
      const used = new Map(), now = new Map(state ? current(m, state).map((leg) => [leg.link, leg]) : []);
      trip.slice(0, m + 1).forEach((list, n) => list.forEach((track) => mine(track).forEach((leg, k) => {
        if (n < m || !state || k <= (state.get(track.id) || 0)) used.set(leg.link, leg.back ? "both" : "in");
      })));
      for (const [key, g] of lines) {
        const way = now.has(key) ? (now.get(key).back ? "back" : "in") : used.get(key);
        g.classList.toggle("in", way === "in"); g.classList.toggle("back", way === "back");
      }
    }

    /** While the answer comes back, the words on the arrow are the words of the answer. */
    function tell(keys) {
      for (const { text, own, wider } of saying.splice(0)) { text.textContent = own; text.removeAttribute("textLength"); text.removeAttribute("lengthAdjust"); wider?.(0); }
      for (const key of keys) {
        const answer = links.get(key).answer, g = answer && words.get(key), text = g?.querySelector(":scope > text");
        if (!text) continue;
        const own = text.textContent, back = g.querySelector(":scope > rect"), x = Number(back.getAttribute("x")), wide = Number(back.getAttribute("width")), nums = [...g.querySelectorAll(".num")];
        const room = wide - 20 - 22 * nums.length;
        text.textContent = answer;
        // The answer can be longer than the words that go in. Then the label grows to both sides, and its numbers move along.
        const long = widthOf(text), most = room + 110, more = Math.max(0, Math.min(long, most) - room);
        if (most / long < 0.72) { text.textContent = own; continue; }
        const wider = (by) => { back.setAttribute("x", x - by / 2); back.setAttribute("width", wide + by); for (const num of nums) { if (by) num.setAttribute("transform", `translate(${-by / 2} 0)`); else num.removeAttribute("transform"); } };
        if (more) wider(more);
        saying.push({ text, own, wider: more ? wider : null });
        if (long > most) { text.setAttribute("textLength", most); text.setAttribute("lengthAdjust", "spacingAndGlyphs"); }
      }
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
    const timeWords = (i) => (timing === "motion" ? sayTime(Math.round(longOf(turnOfStep[i]) * 10) * 100) : run.steps[i].ms === null ? "?" : sayTime(run.steps[i].ms));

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
        } else {
          const row = here.querySelector(`[data-step="${i}"]`);
          at = row && Views.of(view).time?.(row);
        }
        if (!at) return;
        const g = add(layer, "g", { class: "time", "data-time": i, role: "button", tabindex: 0, "aria-label": `${say("edit_time", { n: step.number })}: ${timeWords(i)}` });
        const own = add(add(g, "g", { class: "size" }), "g", {}), count = view === "map" ? 19 + 6 : 6;
        const back = add(own, "rect", { class: "back", y: -13, height: 26, rx: 13, fill: "var(--board)", stroke: "var(--signal)", "stroke-width": 1.5 });
        const said = add(own, "text", { y: 4.7, "font-size": 13.5, "font-weight": timing === "motion" && !(step.seconds && hooks.speed?.().own !== false) ? 500 : 700, fill: "var(--ink)" }, timeWords(i));
        const pencil = add(own, "path", { class: "pencil", d: PENCIL, fill: "none", stroke: "var(--ink)", "stroke-width": 1.5, "stroke-linejoin": "round" });
        const long = widthOf(said), wide = 3.5 + count + long + 7 + 12 + 9, left = -wide / 2;
        back.setAttribute("x", left); back.setAttribute("width", wide);
        if (view === "map") {
          add(own, "circle", { cx: left + 13, r: 9.5, fill: "var(--signal)" });
          add(own, "text", { x: left + 13, y: 4.2, "font-size": step.number.length > 2 ? 9.5 : 12, "font-weight": 700, fill: "var(--on)", "text-anchor": "middle" }, step.number);
        }
        said.setAttribute("x", left + 3.5 + count);
        pencil.setAttribute("transform", `translate(${left + 10.5 + count + long} -6)`);
        if (at[0].left) at[0].x += (wide / 2) * Mirror.side;
        if (say.rtl) Mirror.turn(own, 0);
        waiting.push({ g, wide, at, link: view === "map" ? step.link : i });
        g.classList.toggle("now", turnOfStep[i] === index);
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
            Mirror.trim(one.g.querySelector(".back"), 17, one.g.querySelector(".size > g"));
          }
          placed.push(now.room);
        }
      }
    }

    /** The steps and the lanes also say how long it took so far. After a change they say it again. */
    function rowTimes() {
      const ends = clock(run), late = (i) => { const { split, way } = run.steps[i]; return run.splits[split]?.wait === "first" && way !== Runs.ahead(run, split); };
      const known = run.steps.map((step) => step.ms).filter((ms) => ms !== null), most = Math.max(...run.steps.map((step, i) => (late(i) ? 0 : step.ms || 0)));
      for (const sheet of sheets.filter((one) => one.dataset.run === run.id)) {
        run.steps.forEach((step, i) => {
          const { ms: sum, sure } = ends[i], slowest = known.length > 1 && !late(i) && step.ms === most && most > Rules.slow * ends.total;
          const first = step.number === "1" || step.split === 0 && !step.at && run.steps[0].split === 0, own = slowest ? say("row_slow", { x: sayTime(step.ms) }) : step.ms === null ? say("row_none") : sayTime(step.ms);
          const text = sum && !first ? say.list([own, say(sure ? "row_sure" : "row_least", { x: sayTime(sum) })]) : own;
          const nodes = [...sheet.querySelectorAll(`[data-step="${i}"] > text[data-size="12"]:not([text-anchor=middle])`)];
          if (!nodes.length) return;
          const { narrow } = Views.of(sheet.dataset.view), parts = [""];
          for (const node of nodes) { node.setAttribute("fill", slowest ? "var(--alarm)" : "var(--quiet)"); node.setAttribute("font-weight", slowest ? 600 : 400); }
          for (const [word, space] of Lines.pieces(text)) {
            const next = `${parts.at(-1)}${space}${word}`.trim();
            nodes[0].textContent = next;
            if (narrow && widthOf(nodes[0]) > narrow && parts.length < nodes.length) parts.push(word); else parts[parts.length - 1] = next;
          }
          nodes.forEach((node, n) => {
            node.textContent = Mirror.line(parts[n] || ""); node.removeAttribute("textLength");
            if (narrow && widthOf(node) > narrow + 2) { node.setAttribute("textLength", narrow + 2); node.setAttribute("lengthAdjust", "spacingAndGlyphs"); }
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
      const m = turnOfStep[i];
      if (m !== index) { passed = startOf(m); show(m); }
      const box = $("pen"), step = run.steps[i], motionTime = timing === "motion", mine = motionTime && step.seconds && hooks.speed?.().own !== false;
      writes = i;
      box.hidden = false; box.classList.remove("wrong");
      box.querySelector("label").textContent = say("step_n", { n: step.number, x: step.say });
      $("pen-why").textContent = say(motionTime ? "time_ex2" : "time_ex");
      const field = $("new-time");
      field.value = motionTime ? (mine ? sayTime(step.seconds * 1000) : "") : step.ms === null ? "" : sayTime(step.ms);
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
      passed = here < 0 ? 0 : startOf(here);
      show(here);
    }

    /** The step is over and nothing moves on: the arrows show both ways again. */
    function rest(i) { tell([]); ways(i, null); follows(); }

    /** A step that people open by hand moves once, so that they see both ways too. */
    function glimpse(i) {
      if (calm.matches || playing || !run || i < 0) return;
      hooks.peek();
      const mine = turnOf += 1, total = Math.min(seconds[i], motion(i).need / 0.94 + 0.2);
      let from = 0;
      const go = (frame) => {
        if (mine !== turnOf || playing || index !== i) return;
        from ||= frame;
        const t = (frame - from) / 1000;
        move(i, Math.min(t, total), total);
        if (t < total) root.requestAnimationFrame(go); else rest(i);
      };
      root.requestAnimationFrame(go);
    }

    function jump(i) {
      if (i < 0 || i > lastStep()) return;
      chosen = null;
      passed = startOf(i);
      show(i);
      panel();
    }

    function play() {
      if (!run) return;
      const again = index < 0 || passed >= startOf(lastStep() + 1) - 0.01, waits = held;
      if (again) { passed = 0; chosen = null; panel(); show(0); }
      held = null;
      if (again || waits === index) { hooks.began(); if (arrives(index)) return; }
      playing = true;
      last = 0;
      hooks.began();
      Buttons.set($("play"), say("pause"), "pause");
      root.requestAnimationFrame(tick);
    }

    /** The run comes to parts that hold a drawing. The frame may stop here and ask, or go inside. */
    function arrives(m) {
      if (!hooks.arrive) return false;
      const list = turns[m].filter((i) => run.steps[i].small && !off.has(run.steps[i].part) && !walked.late.has(i) && (!walked.skipped.has(i) || walked.inside?.has(i)));
      if (!list.length || !hooks.arrive(m, list.map((i) => run.steps[i]))) return false;
      held = m; playing = false; Buttons.set($("play"), say("run"), "play");
      plain(m);
      return true;
    }
    /** What happens inside isn't known yet, so the step says only what it is. */
    function plain(m) { if (walked.small && turns[m].includes(walked.end)) $("say").textContent = run.steps[walked.end].say; }
    /** After a smaller drawing, or past it. Where only that happened, the run goes on with the next moment. */
    const more = (m) => (lastStep() === m && walked.end !== null) || turns[m].some((i) => !left(i) && !run.steps[i].small);
    function goOn(m, seen) {
      held = null;
      const own = !seen || more(m);
      if (m !== index || walked.small) show(m);
      passed = own || m === lastStep() ? startOf(m) : startOf(m + 1);
      if (seen && !own && m === lastStep()) passed = startOf(m + 1) - 0.02;
      last = 0; playing = true; hooks.began(); Buttons.set($("play"), say("pause"), "pause");
      root.requestAnimationFrame(tick);
    }

    function halt() {
      playing = false;
      turnOf += 1;
      tell([]);
      if ($("play")) Buttons.set($("play"), say("run"), "play");
    }

    function tick(frame) {
      if (!playing) return;
      if (last) passed += Math.min(0.25, (frame - last) / 1000) * (gear?.m === index ? gear.rate : 1);
      last = frame;
      if (passed >= startOf(lastStep() + 1)) {
        if (!$("again").checked) { halt(); rest(lastStep()); return hooks.over(); }
        passed = 0;
      }
      let i = 0;
      while (i < lastStep() && passed >= startOf(i + 1)) i += 1;
      if (i !== index) { show(i); passed = Math.max(passed, startOf(i)); if (arrives(i)) return; }
      move(i, passed - startOf(i), seconds[i]);
      root.requestAnimationFrame(tick);
    }

    /* ---------- page ---------- */

    function step(way) {
      if (!run) return;
      halt();
      if (index + way < 0) { passed = 0; show(-1); } else { jump(index + way); glimpse(index); }
    }

    /** Back to the start: nothing runs, no step is open, and people see everything again. */
    function stop() {
      if (!run) return;
      halt();
      passed = 0; chosen = null;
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
      on(row, "click", () => { halt(); jump(turnOfStep[row.dataset.step]); glimpse(index); });
    }
    on(page, "keydown", (event) => {
      if (event.key === "Escape" && !hooks.escape?.(chosen)) choose(null);
      if (event.target.closest?.("input, select, textarea, button, summary, dialog")) return;
      if (event.key === "/") { event.preventDefault(); $("find").focus(); }
      if (event.key === " " && run && !$("run").hidden) { event.preventDefault(); playing ? halt() : play(); }
      if (page.body.classList.contains("present") && ["ArrowRight", "ArrowLeft"].includes(event.key)) step(event.key === "ArrowRight" ? Mirror.side : -Mirror.side);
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
    if (hooks.asked) asked = hooks.asked(asked);
    if (parts.has(asked) || links.has(asked)) choose(asked, true);
    else {
      panel();
      if (run?.start === "auto" && !calm.matches) play();
    }
    if (run && hooks.changed()) { rowTimes(); }
    return { shown, times, about: () => ({ view, items: [...items], run: run?.id, index, chosen, off: [...off] }), see, item(id) { items.set(view, id); see(view); }, goOn, more, plain, panel, repace, mark: () => mark(chosen || ""), momentOf: (i) => turnOfStep[i], get playing() { return playing; }, get walked() { return walked; }, end() { closePen(); playing = false; life.abort(); clear(); },
      back({ run: id, index: i, chosen: one, off: gone = [], items: seen = [] }) { for (const [name, id] of seen) items.set(name, id); if (items.has(view)) see(view); gone.forEach((part) => off.add(part)); if (gone.length || off.size || offs().length) refresh(); if (id && runs.has(id)) { pick(id); if (i >= 0) jump(i); } if (one) choose(one, true); }, pick, play, halt, choose, source, walk: () => run && show(index), trip: () => trip, go(i) { halt(); jump(i); glimpse(i); },
      /** For the film: `pose` puts the drawing in the state of one leg of a step. */
      get seconds() { return seconds; }, get last() { return lastStep(); }, get run() { return run; }, where,
pose(m, state = new Map()) { if (m !== index) show(m); if (state === null) rest(m); else if (trip[m]) flow(m, state); },
      /** Ways that go together can also be shown one after the other. */
      single(yes) {
        const step = (turns[index] || [])[0], on = playing;
        alone = yes; halt(); arrange(); retime(); times();
        if (step === undefined) return show(-1);
        jump(Math.min(turnOfStep[step], lastStep()));
        if (on) play(); else glimpse(index);
      } };
  }

  root.Drawing = { start };
})(window);
