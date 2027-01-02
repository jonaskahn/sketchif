/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * What people do with the thing that they picked. A small bar stands next to it with what they do most, and the
 * rest waits in a card at the side, which opens when they ask for it. On a phone there is one sheet for both:
 * low with the first row, and people pull it up. The looks of the whole drawing have their own card. */
const EditCard = (() => {
  "use strict";
  /** Calm colours for single boxes, for a look that has none: ink in paper. */
  const DYES = ["#2F7D4F", "#2B6CB0", "#B7791F", "#0F7C86", "#B0476B", "#7A5C3A"], DYED = 0.24, MANY = 3;
  /** The six tints on the boxes of this look. */
  const dyes = (look) => DYES.map((one) => Skin.mix(look.day.box, one, DYED));

  function start(ed) {
    const { app, make, press, does, box } = ed, { say } = app, card = make("aside", { id: "edit-card", attributes: { "aria-label": say("edit_card") } }), quick = make("div", { id: "edit-quick", hidden: true, attributes: { role: "toolbar", "aria-label": say("edit_card") } });
    box.append(quick, card);
    const line = (icon, words) => make("span", { className: "tip-line" }, icon && Buttons.sign(icon), words);
    const row = (className, ...children) => make("div", { className }, ...children);
    const label = (words, tail) => make("h3", {}, make("span", { textContent: words }), tail ? make("small", { textContent: tail }) : null);

    /** A field that looks like words until people press it. */
    function field(f, called, value, save, { className = "", hint = say("edit_unknown") } = {}) {
      ed.fields[f] = (now) => { if (now.replace(/\s+/g, " ") === (value || "")) return ed.draw(); return save(now.replace(/\s+/g, " ")); };
      return make("textarea", { f, rows: 1, value: value || "", placeholder: hint, spellcheck: false, autocomplete: "off", className: `quiet-field ${className}`, attributes: { "aria-label": called, "data-was": value || "" } });
    }
    ed.field = field;
    /** Some choices side by side. */
    const choose = (called, list) => make("div", { className: "choose-one", attributes: { role: "group", "aria-label": called } }, ...list.map(([id, words, on, action, icon]) => press(id, words, icon, action, { pressed: on, only: Boolean(icon), hint: icon ? words : undefined })));
    /** The first row of the sheet on a phone. A larger screen has the bar next to the thing. */
    const acts = (...list) => !ed.mode.thin ? null : row("acts", ...list.filter(Boolean), does("delete", "bin", { words: say("act_delete"), className: "bad", hint: say("act_delete") }));
    const more = (...ids) => (ed.mode.big ? row("more-acts", ...ids.filter((id) => id && ed.can(id)).map((id) => does(id, null))) : null);

    /** Which group it belongs to, with the way in and the way out. */
    function belongs() {
      const home = ed.outer(), groups = Object.keys(ed.source.groups || {}), mine = ed.sel.groups.flatMap(ed.family), any = groups.some((id) => id !== home && !mine.includes(id));
      if (!home && !any) return null;
      return row("part-of", label(say("edit_belongs"), home ? "" : say("edit_no_home")),
        home && press("outer", ed.group(home).name || home, "ahead", () => { ed.pick({ groups: [home] }); ed.draw(); }, { className: "to-group" }),
        row("pair-of", any && does("into", null, { pressed: ed.goal, words: say("edit_put_into") }), home && does("lift", null, { words: say("edit_take_out") })));
    }
    const lineUp = (n) => (n < 2 ? null : row("line-up", label(say("edit_in_line")), row("signs", ...["left", "middle", "right", "top", "centre", "bottom", "across", "down", "tidy"].map((id) => does(id, id, { only: true })))));
    const units = () => (ed.kind === "group" ? Object.keys(ed.source.groups).filter((id) => ed.upOf(id) === ed.sel.groups[0]).length + Object.keys(ed.source.parts).filter((id) => ed.part(id).in === ed.sel.groups[0]).length : ed.sel.parts.length + ed.sel.groups.length);
    const counted = (groups, parts) => say.list([groups && say("edit_n_groups", { n: groups }), parts && say("edit_n_parts", { n: parts })].filter(Boolean));

    /* ---------- facts ---------- */
    function facts(table) {
      const rows = Object.entries(table || {}).flatMap(([name, value], n) => {
        const [known, from] = [value].flat();
        return [label(name), field(`fact-${n}`, name, known === undefined || known === null ? "" : String(known), (now) => ed.do("fact", { name, value: now || null }, { keep: true })),
          known === undefined || known === null || known === "" ? null : field(`from-${n}`, say("edit_source_of", { x: name }), from, (now) => ed.do("source", { name, source: now }, { keep: true }), { className: "small-field", hint: say("edit_no_source") })];
      });
      const fresh = field("fact-new", say("edit_add_fact"), "", (now) => {
        const at = now.indexOf(":"), name = (at < 0 ? now : now.slice(0, at)).trim();
        return name ? ed.do("fact", { name, value: at < 0 ? "" : now.slice(at + 1).trim() }, { keep: true }) : ed.draw();
      }, { className: "new-field", hint: say("edit_add_fact") });
      return row("facts", ...rows, fresh, make("small", { className: "why", textContent: say("edit_fact_like") }));
    }

    /* ---------- a box ---------- */
    function part() {
      const [id] = ed.sel.parts, one = ed.part(id), set = (fields) => ed.do("set", fields, { keep: true }), role = one.is || "work", inner = ed.data.inner?.[one.inside], deep = ed.path.length > 1;
      const holds = inner && say("edit_holds", { p: say("n_parts", { n: Object.keys(inner.parts || {}).length }), s: say("n_steps", { n: Object.values(inner.runs || {})[0] ? Runs.flat(Object.values(inner.runs)[0].steps).length : 0 }) });
      return [
        row("name", field("name", say("edit_name"), one.name || id, (now) => (now ? ed.do("rename", { name: now }, { keep: true }) : ed.draw()), { className: "big-field", hint: say("edit_name_it") }), field("kind", say("edit_kind"), one.kind, (kind) => set({ kind }), { className: "small-field", hint: say("edit_kind") })),
        acts(press("arrow-from", say("act_tool_arrow"), "arrow", () => { ed.tool = "arrow"; ed.from = id; ed.pick(); ed.tell(say("edit_hint_to")); ed.draw(); }, { hint: say("edit_arrow_from") }), !deep && does("in", "inside", { words: say("edit_inside"), hint: inner ? say("act_in") : say("edit_make_inside") }), does("twice", "twice", { words: say("act_twice") }), ed.mode.big && does("more", "pick", { words: say("edit_more"), pressed: ed.adding })),
        choose(say("edit_card"), [["tab-facts", say("edit_what"), ed.tab === "facts", () => { ed.tab = "facts"; ed.draw(); }], ["tab-look", say("edit_looks"), ed.tab === "look", () => { ed.tab = "look"; ed.draw(); }]]),
        ...(ed.tab === "look" ? clothes(id, one, role) : [
          row("role", label(say("edit_role"), say(`role_${role}`)), choose(say("edit_role"), Rules.roles.map((name) => [`is-${name}`, say(`role_${name}`), name === role, () => set({ is: name }), `role-${name}`])), make("label", { className: "tick" }, outside(one), make("span", { textContent: say("edit_outside") }))),
          ...Gaps.find(ed.seen.drawing).filter((gap) => gap.id === id).map((gap) => make("small", { className: "why", textContent: ed.gap(gap) })),
          facts(one.facts),
          inner && row("holds-this", label(say("edit_inside"), holds), does("hollow", "bin", { className: "bad-line" })),
          belongs(),
          deep && make("small", { className: "why", textContent: say("edit_deepest") }),
          more("group", !deep && "nest", "copy", "cut"),
        ]),
      ];
    }
    function outside(one) {
      ed.fields.outside = (_, node) => ed.do("set", { outside: node.checked }, { keep: true });
      return make("input", { type: "checkbox", f: "outside", checked: Boolean(one.outside), attributes: { "data-on": Boolean(one.outside) ? "1" : undefined } });
    }

    /* ---------- how one box looks ---------- */
    /** The colours that a box can have. */
    function swatches(one) {
      const own = (ed.data.look?.fills || []).length ? ed.data.look.fills : dyes(app.look);
      const swatch = (n) => { const node = press(`colour-${n ?? "none"}`, n === null ? say("edit_no_colour") : say("i_fill", { n: n + 1 }), null, () => dye(n, own), { only: true, pressed: (one.colour ?? null) === n, className: n === null ? "swatch none" : "swatch" }); if (n !== null) node.style.background = own[n]; return node; };
      return row("swatches", swatch(null), ...own.map((_, n) => swatch(n)), custom(one, own));
    }
    function clothes(id, one, role) {
      const icons = ed.data.look?.icons || {}, names = Object.keys(icons).filter((name) => name !== ed.data.look?.sign?.icon), { look } = app;
      const sign = (name) => { const svg = Wear.make("svg", { viewBox: "4 4 40 40", "aria-hidden": "true" }); svg.innerHTML = Shapes.mark({ ...Wear.whole(ed.source, id), mark: role, icon: name, icons: [] }, 24, 24, { ...look, icons, logos: "real" }, "var(--ink)"); return svg; };
      return [
        Credits.packs(ed),
        row("icons", label(say("its_icon"), one.icon ? "" : say("i_role")), look.side === "none" ? make("p", { className: "why", textContent: say("no_icons") }) : null,
          row("icon-grid", ...[null, ...names].map((name) => { const node = press(`icon-${name ?? "role"}`, name ? name.split("/").at(-1).replace(/-/g, " ") : say("i_role"), null, () => ed.do("set", { icon: name }, { keep: true }), { only: true, pressed: (one.icon in icons ? one.icon : null) === name }); node.append(sign(name ?? undefined)); return node; })),
          pasted(id)),
        row("colour", label(say("edit_colour"), one.colour === undefined ? say("edit_of_look") : say("edit_its_own")), swatches(one)),
        row("size", label(say("edit_size")), choose(say("edit_size"), [[undefined, "edit_fits"], ["wide", "edit_wide"], ["large", "edit_large"]].map(([size, word]) => [`size-${size || "fits"}`, say(word), one.size === size, () => ed.do("set", { size: size ?? null }, { keep: true })]))),
      ];
    }
    /** Any colour, from the whole palette. The box keeps it as "#RRGGBB". */
    function custom(one, own) {
      const mine = typeof one.colour === "string", start = mine ? one.colour : own[one.colour ?? 0];
      const node = press("colour-any", say("edit_any_colour"), null, (event) => Controls.colour(event.target.closest(".swatch.any"), start, (hex) => dye(hex, own), say("edit_any_colour")), { only: true, pressed: mine, className: "swatch any", attributes: { "aria-haspopup": "dialog" } });
      node.style.setProperty("--mine", mine ? one.colour : "transparent");
      return node;
    }
    /** One box in a colour of its own. A look without such colours gets six calm ones, and only for boxes that ask. */
    function dye(n, own) {
      const fills = ed.data.look?.fills || [], some = () => Object.values(ed.source.parts).filter((one) => ed.full(one).colour !== undefined).length, before = some();
      if (!ed.do("dye", { colour: n, fills: typeof n === "number" && !fills.length ? own : undefined }, { keep: true })) return;
      if (before < MANY && some() >= MANY) { ed.tell(say("edit_many_colours"), true); ed.draw(); }
    }
    /** An SVG of one's own. It goes through the same checks as on the page. */
    let pasting = false;
    function pasted(id) {
      ed.fields.svg = (text) => {
        if (!text) return ed.draw();
        const { icon, why } = Paste.read(text);
        if (!icon) { ed.tell(say(...why)); return ed.draw(); }
        pasting = false;
        return ed.do("wear", { icon }, { picked: { parts: [id] }, keep: true });
      };
      return row("own-svg", press("paste-svg", say("add_svg"), "more", () => { pasting = !pasting; ed.draw(); if (pasting) ed.focus("svg"); }, { attributes: { "aria-expanded": String(pasting) } }),
        pasting && make("textarea", { f: "svg", rows: 3, spellcheck: false, autocomplete: "off", placeholder: "<svg viewBox=\"0 0 24 24\">...</svg>", attributes: { "aria-label": say("paste_here") } }));
    }

    /* ---------- the other things ---------- */
    function group() {
      const [id] = ed.sel.groups, one = ed.group(id), up = ed.upOf(id), kids = Object.keys(ed.source.groups).filter((other) => ed.upOf(other) === id).length, loose = Object.keys(ed.source.parts).filter((other) => ed.part(other).in === id).length;
      return [
        row("name", label(up ? say("edit_group_in", { x: ed.group(up).name || up }) : say("act_tool_group")), field("name", say("edit_name"), one.name || id, (now) => (now ? ed.do("rename", { name: now }, { keep: true }) : ed.draw()), { className: "big-field", hint: say("edit_name_it") }), make("small", { className: "why", textContent: say("edit_pull_group", { x: counted(kids, loose) }) })),
        acts(does("twice", "twice"), does("ungroup", "ungroup"), ed.mode.big && does("parts", "pick", { words: say("edit_its_parts") })), belongs(), lineUp(units()), more("group", "copy", "cut"),
      ];
    }
    function many() {
      const { parts, groups } = ed.sel;
      return [
        row("name", make("h2", { textContent: counted(groups.length, parts.length) }), ed.adding && make("small", { className: "why", textContent: say("edit_hint_more") })),
        acts(does("group", "group", { words: say("act_tool_group") }), ed.path.length < 2 && does("nest", "inside", { words: say("edit_into_one") }), does("twice", "twice"), ed.mode.big && does("more", "pick", { words: say("edit_more"), pressed: ed.adding })), belongs(), lineUp(units()), more("copy", "cut"),
      ];
    }
    /** An arrow, here or in the drawing around: then it comes in or goes out through the edge. */
    function arrow() {
      const door = ed.kind === "door", source = door ? ed.up : ed.source, key = door ? ed.sel.door : ed.sel.links[0], one = ed.arrow(), [from, to] = ed.ends(key), name = (id) => ed.part(id, source).name || id, { set } = ed;
      const doors = [[to, "enters", "edit_arrives"], [from, "leaves", "edit_begins"]].map(([id, way, word]) => {
        const inner = ed.data.inner?.[ed.part(id, source).inside];
        return inner && row("doors-of", label(say(word, { x: name(id) })), ...Object.keys(inner.parts || {}).map((part) => press(`${way}-${part}`, ed.full(inner.parts[part]).name || part, one[way] === part ? "save" : null, () => set({ [way]: one[way] === part ? null : part }), { pressed: one[way] === part, className: "one-of" })));
      });
      return [
        row("name", label(say("edit_from_to", { a: name(from), b: name(to) })), field("name", say("edit_goes"), one.name, (now) => set({ name: now }), { className: "big-field", hint: say("edit_goes") })),
        acts(door ? press("go-out", say("act_out"), "up", () => ed.go(ed.path.slice(0, -1), { links: [key] }), {}) : does("turn", "turn")),
        row("back", label(say("answers")), field("answer", say("answers"), one.answer, (answer) => set({ answer }), { hint: say("edit_nothing_back") })),
        row("waits", label(say("edit_sender")), choose(say("edit_sender"), [["waits-yes", say("edit_waits"), one.waits !== false, () => set({ waits: true })], ["waits-no", say("edit_no_wait"), one.waits === false, () => set({ waits: false })]])),
        door ? null : facts(one.facts), ...doors,
      ];
    }
    /** One step of the run: what happens, how long it takes, and what happens without each part. */
    function step() {
      const one = ed.steps[ed.step], raw = ed.rawStep(), { set } = ed.stepping, name = (id) => ed.part(id).name || id;
      const seen = new Set(ed.steps.slice(0, ed.step).flatMap((other) => other.needs.filter((id) => other.without?.[id])));
      const without = one.needs.filter((id) => raw.without?.[id] || !seen.has(id)).map((id) => {
        const [, how, why = ""] = /^(stop|go on)(?::\s*([^]+))?$/.exec(raw.without?.[id] || "") || [], put = (now, words) => set({ without: { [id]: words ? `${now}: ${words}` : now } });
        return row("without-it", label(say("without", { x: name(id) })), choose(say("without", { x: name(id) }), [[`stop-${id}`, say("edit_stops"), how === "stop", () => put("stop", why)], [`on-${id}`, say("edit_goes_on"), how === "go on", () => put("go on", why)]]),
          field(`why-${id}`, say("edit_why_without", { x: name(id) }), why, (now) => put(how || "stop", now), { className: "small-field", hint: how ? say("edit_say_why") : say("s_ask") }));
      });
      return [
        row("name", label(say("edit_step", { n: one.number })), field("say", say("edit_say"), raw.say, (now) => (now ? set({ say: now }) : ed.draw()), { className: "big-field", hint: say("edit_say") }), make("small", { className: "why", textContent: one.needs.map(name).join(" → ") })),
        acts(does("earlier", "back", { words: say("edit_earlier"), hint: say("act_earlier") }), does("later", "next", { words: say("edit_later"), hint: say("act_later") }), does("record", "more", { words: say("edit_after") })),
        raw.run ? null : row("takes", label(say("edit_takes")), field("takes", say("edit_takes"), raw.takes, (takes) => set({ takes }), {})),
        ...without,
      ];
    }

    /* ---------- the bar next to what is picked ---------- */
    let unfolded = null, near = "";
    const sign = (id, icon, more = {}) => does(id, icon, { only: true, ...more });
    /** One thing of the bar that opens a second row. */
    const folds = (name, words, icon) => press(`quick-${name}`, words, icon, () => { unfolded = unfolded === name ? null : name; ed.draw(); }, { only: true, pressed: unfolded === name, attributes: { "aria-expanded": String(unfolded === name) } });
    const BAR = {
      part() {
        const [id] = ed.sel.parts, one = ed.part(id), deep = ed.path.length > 1;
        return [press("arrow-from", say("edit_arrow_from"), "arrow", () => { ed.tool = "arrow"; ed.from = id; ed.pick(); ed.tell(say("edit_hint_to")); ed.draw(); }, { only: true }), !deep && sign("in", "inside", { hint: one.inside ? say("act_in") : say("edit_make_inside") }),
          folds("colour", say("edit_colour"), "drop"), folds("role", say("edit_role"), `role-${one.is || "work"}`), sign("twice", "twice"), sign("delete", "bin")];
      },
      many: () => [sign("group", "group"), ed.path.length < 2 && sign("nest", "inside"), folds("line", say("edit_in_line"), "left"), sign("twice", "twice"), sign("delete", "bin")],
      group: () => [sign("rename", "pencil"), sign("parts", "pick"), units() > 1 && folds("line", say("edit_in_line"), "left"), sign("ungroup", "ungroup"), sign("twice", "twice"), sign("delete", "bin")],
      link: () => [sign("rename", "pencil"), sign("turn", "turn"), sign("waits", "clock", { pressed: ed.arrow().waits !== false }), sign("delete", "bin")],
      door: () => [press("go-out", say("act_out"), "up", () => ed.go(ed.path.slice(0, -1), { links: [ed.sel.door] }), { only: true }), sign("waits", "clock", { pressed: ed.arrow().waits !== false }), sign("delete", "bin")],
    };
    const ROWS = {
      colour: () => swatches(ed.part(ed.sel.parts[0])),
      role: () => { const role = ed.part(ed.sel.parts[0]).is || "work"; return row("signs", ...Rules.roles.map((name) => press(`is-${name}`, say(`role_${name}`), `role-${name}`, () => ed.do("set", { is: name }, { keep: true }), { pressed: name === role, only: true }))); },
      line: () => row("signs", ...["left", "middle", "right", "top", "centre", "bottom", "across", "down", "tidy"].map((id) => sign(id, id))),
    };
    /** The bar stands over the thing, or under it when there is no room, and never under the other bars. */
    ed.placeQuick = () => {
      const off = ed.busy || !ed.seen || quick.dataset.off === "1", one = off ? null : spot();
      quick.hidden = !one;
      if (!one) return;
      const { left, right, top, bottom } = ed.room(), a = ed.screen(one.x, one.y), z = ed.screen(one.right ?? one.x + one.w, one.bottom ?? one.y + one.h), w = quick.offsetWidth || 260, h = quick.offsetHeight || 44, air = ed.kind === "part" ? 34 * Math.max(1, ed.view.k) : 14;
      const x = Math.max(left, Math.min((a.x + z.x) / 2 - w / 2, right - w)), over = a.y - air - h, under = z.y + air;
      Object.assign(quick.style, { left: `${Math.round(x)}px`, top: `${Math.round(over >= top ? over : under + h <= bottom ? under : top)}px` });
    };
    function spot() {
      const { sheet } = ed.seen, key = ed.sel.links[0];
      if (key) { const line = sheet.lines.get(key), put = sheet.labels.get(key); if (put || !line) return put || null; const [[ax, ay], [bx, by]] = line.slice(Math.floor((line.length - 1) / 2)); return Place.box((ax + bx) / 2, (ay + by) / 2, 0, 0); }
      if (ed.sel.door) return null;
      const all = ed.chosen();
      return all.length ? Place.around(all) : null;
    }
    ed.panes.push(() => {
      const { thin } = ed.mode, now = ed.kind && `${ed.kind} ${[...ed.sel.parts, ...ed.sel.groups, ...ed.sel.links, ed.sel.door].join()}`, on = !thin && ed.tool === "select" && ed.kind && !ed.menu;
      if (now !== near) { near = now; unfolded = null; }
      quick.dataset.off = on ? "" : "1";
      if (!on) { quick.hidden = true; return; }
      const second = unfolded && ROWS[unfolded]?.();
      quick.hidden = false;
      ed.put(quick, row("quick-row", ...BAR[ed.kind](), sign("details", null, { only: false, words: say("edit_details"), pressed: ed.details })), second && row("quick-more", second));
    });

    const KINDS = { part, group, many, link: arrow, door: arrow };
    ed.panes.push(() => {
      const open = ed.carded, { thin } = ed.mode;
      card.hidden = !open;
      if (!open) return;
      if (!thin) card.style.height = "";
      const what = ed.opened && ed.step !== null ? step() : KINDS[ed.kind](), key = ed.opened ? `step ${ed.step}` : `${ed.kind} ${ed.sel.parts[0] || ed.sel.groups[0] || ed.sel.links[0] || ed.sel.door}`;
      ed.put(card, thin ? row("grip", make("i"), press("sheet", say(ed.sheet === "high" ? "edit_show_less" : "edit_show_all"), ed.sheet === "high" ? "down-way" : "up-way", () => { ed.sheet = ed.sheet === "high" ? "low" : "high"; ed.draw(); }, { only: true }), press("sheet-close", say("close"), "close", shut, { only: true })) : press("card-close", say("close"), "close", () => { if (ed.opened) ed.opened = false; else ed.details = false; ed.draw(); }, { only: true, className: "x" }), ...what.filter(Boolean));
      if (card.dataset.for !== key) { card.dataset.for = key; card.scrollTop = 0; pasting = false; }
      for (const one of card.querySelectorAll("textarea")) { one.style.height = "auto"; if (one.scrollHeight) one.style.height = `${one.scrollHeight + 2}px`; }
      for (const one of card.querySelectorAll("input[type=checkbox]")) one.checked = one.dataset.on === "1";
    });
    card.addEventListener("input", (event) => { const one = event.target; if (one.localName === "textarea") { one.style.height = "auto"; one.style.height = `${one.scrollHeight + 2}px`; } });
    function shut() { if (ed.opened) ed.opened = false; else ed.pick(); ed.adding = false; ed.sheet = "low"; ed.tell(null); ed.draw(); }
    /** Put the cursor into a field of the card. */
    ed.focus = (f) => { const one = card.querySelector(`[data-f="${f}"]`); one?.focus({ preventScroll: true }); one?.select?.(); };

    /* ---------- the sheet of a phone: pull it up, down, or away ---------- */
    let pull = null;
    card.addEventListener("pointerdown", (event) => { if (ed.mode.thin && !event.target.closest("textarea, input") && (event.target.closest(".grip") || ed.sheet === "low" || !card.scrollTop)) pull = { y: event.clientY, high: card.offsetHeight, last: event.clientY, time: event.timeStamp, speed: 0, grip: Boolean(event.target.closest(".grip")) }; });
    addEventListener("pointermove", (event) => {
      if (!pull) return;
      const by = event.clientY - pull.y;
      if (!pull.moved && (Math.abs(by) < 8 || (ed.sheet === "high" && !pull.grip && by < 0))) return;
      pull.moved = true;
      pull.speed = 0.6 * pull.speed + (0.4 * (event.clientY - pull.last)) / Math.max(1, event.timeStamp - pull.time); pull.last = event.clientY; pull.time = event.timeStamp;
      card.style.height = `${Math.max(40, pull.high - by)}px`; card.classList.add("pulled");
    });
    const let_go = () => {
      if (!pull) return;
      const { moved, high, speed } = pull, aim = card.offsetHeight - speed * 180;
      pull = null; card.classList.remove("pulled"); card.style.height = "";
      if (!moved) return;
      // The press at the end of a pull is no press.
      addEventListener("click", (event) => { event.stopPropagation(); event.preventDefault(); }, { capture: true, once: true }); setTimeout(() => dispatchEvent(new Event("pulled")), 0);
      if (aim < high * 0.6 && ed.sheet === "low") return shut();
      ed.sheet = aim > high * (ed.sheet === "low" ? 1.15 : 0.8) ? "high" : "low";
      ed.draw();
    };
    addEventListener("pointerup", let_go); addEventListener("pointercancel", let_go);
  }

  return { start, dyes };
})();
if (typeof module === "object") module.exports = EditCard;
