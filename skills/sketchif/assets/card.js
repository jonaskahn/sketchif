/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The Theme card, beside the drawing, so that people see what changes. It chooses a look, fits it
 * to the readers and the place, and writes the request for a new one. */
const Card = (() => {
  "use strict";
  const element = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
  /** The JSON with one line for each colour set and each shape, so that people can read it. */
  const asText = (look) => JSON.stringify(look, null, 2).replace(/\{\n\s+("page"[\s\S]*?)\n\s+\}/g, (_, all) => `{ ${all.replace(/\n\s+/g, " ")} }`)
    .replace(/\[\n\s+("[^"]*"),\n\s+("[^"]*")\n\s+\]/g, "[$1, $2]");

  function start(app) {
    const { $, say, state } = app, card = $("card"), data = $("look-data"), body = document.body;
    const who = Controls.select($("who"), say("who"), "person"), where = Controls.select($("where"), say("where"), "screen");

    /* ---------- what the card shows ---------- */
    app.worn = () => {
      $("themes").replaceChildren(...app.looks.map((one) => {
        const { id } = one, look = app.edited[id] || one.look, c = Skin.colours(look, state.time, app.count), svg = Wear.make("svg", { viewBox: "0 0 48 48", "aria-hidden": "true" });
        svg.append(...Wear.sign(look, {}, (name) => c[name] || c.ink));
        const chip = element("span", { className: "chip" }, svg), button = element("button", { type: "button", onclick: () => choose(id) }, chip, element("span", {}, element("b", { textContent: look.name }), element("small", { textContent: look.why || say.list(look.from) })), ...(look.why ? [element("em", { textContent: say("best") })] : []));
        chip.style.background = c.page; chip.style.borderColor = c.rim;
        button.dataset.theme = id;
        button.setAttribute("aria-pressed", String(id === state.theme));
        return button;
      }));
      card.querySelector(`input[name="light"][value="${state.time}"]`).checked = true;
      $("place-why").textContent = say(`d_${state.where}`);
      colours(); places(); shapes(); runners();
      checks();
    };

    /** The script checks a look too, and both sides use the same small words in it. A page in another language says its own ones. */
    const OWN_WORDS = say.forms("look_words"), named = (value) => (typeof value === "string" && Object.keys(OWN_WORDS).length ? say.list(value.split(/, | and no /).map((word) => OWN_WORDS[word] ?? word)) : value);
    function checks() {
      const { look, suited, raw } = app, now = Skin.measured(look, state.time), list = [];
      const add = (good, text) => {
        const svg = Wear.make("svg", { viewBox: "0 0 16 16", "aria-hidden": "true" });
        svg.append(Wear.make("path", { d: good ? "M3 8.5l3.2 3.2L13 5" : "M8 3v6.5M8 12.6v.1" }));
        list.push(element("li", { className: good ? "good" : "look-at" }, svg, element("span", { textContent: text })));
      };
      add(now.words >= suited.words - 0.05, say("c_words", { n: Math.floor(now.words * 10) / 10, m: suited.words }));
      add(now.blind >= 19.5, say(now.blind >= 19.5 ? "c_blind" : "c_blind_bad"));
      if (state.where === "print" || now.grey >= 20) add(now.grey >= 19.5, say(now.grey >= 19.5 ? "c_grey" : "c_grey_bad"));
      const habits = Skin.habits({ ...raw, riders: [] });
      habits.forEach(([key, values]) => { const text = say(key, Object.fromEntries(Object.entries(values).map(([name, value]) => [name, named(value)]))); add(false, text[0].toUpperCase() + text.slice(1)); });
      if (!habits.length) add(true, say("c_own", { x: say.list(raw.from) }));
      $("checks").replaceChildren(...list);
    }

    /* ---------- colours and icons of one's own ---------- */
    /** The chosen look with something else in it. The one from the file stays as it was. While people edit, it's a
     *  change of the drawing like every other one. */
    const editing = () => app.edit?.on;
    function other(more) {
      if (editing()) { app.edit.do("look", { theme: state.theme, ...more }, { keep: true }); return; }
      app.edited[state.theme] = { ...app.raw, ...more };
      app.wear(); app.dress();
    }
    /** With a dark strip, a store is dark as a whole. Without it, the store needs that colour in the list. */
    const asSeen = ({ fills, side, colour, day }, next) => (!fills.length || side !== "solid" || next.side === "solid" || colour !== "role" ? fills
      : Rules.roles.slice(0, Rules.mostFills).map((role, n) => (role === "store" ? day.ink : fills[n % fills.length])));
    const palette = Controls.select($("palette"), say("mix_of"), "drop"), stand = Controls.select($("stand"), say("stand"), "part");
    const MIXED = ["day", "night", "fills", "zones", "groups", "colour"];
    $("palette").addEventListener("change", () => {
      const from = app.looks.find((one) => one.id === $("palette").value).look;
      $("inks-why").textContent = "";
      other({ ...Object.fromEntries(MIXED.map((name) => [name, from[name]])), fills: asSeen(from, app.raw) });
    });
    $("stand").addEventListener("change", () => other({ side: $("stand").value }));
    for (const one of card.querySelectorAll('input[name="logos"]')) one.addEventListener("change", () => other({ logos: one.value }));
    $("own-back").addEventListener("click", () => { delete app.edited[state.theme]; $("inks-why").textContent = ""; choose(state.theme); $("card-t").focus(); });

    /** Lines, corners, how arrows turn, the paper, and which boxes have a colour. The editor has these, because they
     *  change the drawing for everybody. */
    const GRID = 48, PAPERS = { plain: null, dots: { size: GRID, path: "M24 24h.01", wide: 4, strong: 0.14 }, grid: { size: GRID, path: "M24 0v48M0 24h48", wide: 1, strong: 0.08 } };
    const SHAPES = [["edit_lines", "line", [[1, "edit_thin"], [1.75, "edit_medium"], [2.75, "edit_thick"]]], ["edit_corners", "corner", [[2, "edit_sharp"], [9, "edit_soft"], [18, "edit_round"]]], ["edit_bends", "bend", [[0, "edit_sharp"], [12, "edit_soft"], [24, "edit_round"]]]];
    function shapes() {
      const box = $("shapes");
      if (!box) return;
      box.hidden = !editing();
      if (!editing()) return box.replaceChildren();
      const { raw } = app, held = document.activeElement?.dataset?.shape, near = (list, now) => list.reduce((best, [value]) => (Math.abs(value - now) < Math.abs(best - now) ? value : best), list[0][0]);
      const row = (word, name, list, now, take) => {
        const buttons = element("div", { className: "choose-one" }, ...list.map(([value, text]) => { const button = element("button", { type: "button", textContent: say(text), onclick: () => take(value) }); button.dataset.shape = `${name} ${value}`; button.setAttribute("aria-pressed", String(value === now)); return button; }));
        buttons.setAttribute("role", "group"); buttons.setAttribute("aria-label", say(word));
        return [element("h3", { textContent: say(word) }), buttons];
      };
      const paper = Object.keys(PAPERS).find((name) => JSON.stringify(PAPERS[name]) === JSON.stringify(raw.paper || null)), fills = raw.fills.length ? raw.fills : EditCard.dyes(raw);
      box.replaceChildren(...SHAPES.flatMap(([word, name, list]) => row(word, name, list, near(list, raw[name]), (value) => other({ [name]: value }))),
        ...row("edit_paper", "paper", Object.keys(PAPERS).map((name) => [name, `edit_${name}`]), paper, (name) => other({ paper: PAPERS[name] })),
        ...row("edit_boxes", "colour", [["own", "edit_plain"], ["role", "edit_by_role"], ["group", "edit_by_group"]], raw.fills.length ? raw.colour : "own", (colour) => other({ colour, fills })));
      return box.querySelector(`[data-shape="${held}"]`)?.focus();
    }

    const option = (value, text, chosen) => element("option", { value, textContent: text, selected: chosen });
    function places() {
      const { raw } = app, own = Object.values(app.source.look?.icons || {}).some((icon) => typeof icon === "object");
      const same = app.looks.find((one) => MIXED.every((name) => JSON.stringify(name === "fills" ? asSeen(one.look, raw) : one.look[name]) === JSON.stringify(raw[name])));
      $("mix").hidden = app.looks.length < 2;
      $("palette").replaceChildren(...(same ? [] : [option("", say("mix_own"), true)]), ...app.looks.map(({ id, look }) => option(id, look.name, id === same?.id)));
      // Only a plain box has room for a strip.
      $("stand").replaceChildren(...Rules.choices.side.filter((side) => raw.shape === "round" || !Rules.strips.includes(side)).map((side) => option(side, say(`p_${side}`), side === raw.side)));
      palette.sync(); stand.sync();
      $("logos").hidden = !own;
      card.querySelector(`input[name="logos"][value="${raw.logos}"]`).checked = true;
      $("own-back").hidden = !app.edited[state.theme];
    }

    function colours() {
      const { raw } = app, { time } = state, rows = [["page", say("i_page")], ...(Shapes.spread(raw).length ? [] : [["box", say("i_box")]]), ["ink", say("i_ink")], ["signal", say("i_signal")]];
      const list = [...rows.map(([name, text]) => [text, raw[time][name], (value) => {
        const next = Skin.steady(raw, time, { [name]: value });
        $("inks-why").textContent = next.changed.length ? say("i_moved", { x: say.list(next.changed.map((one) => say(`n_${one}`))) }) : say("i_same");
        other({ [time]: next.colours });
      }]), ...raw.fills.map((fill, n) => [say("i_fill", { n: n + 1 }), fill, (value) => {
        $("inks-why").textContent = say("i_same");
        other({ fills: raw.fills.map((one, i) => (i === n ? value : one)) });
      }])];
      if ($("inks").contains(document.activeElement)) return void list.forEach(([, value], n) => {
        const [swatch, field] = $("inks").children[n].querySelectorAll(".ink-chip, input");
        swatch.style.background = value; if (field !== document.activeElement) field.value = value;
      });
      $("inks").replaceChildren(...list.map(([text, value, take], n) => {
        const field = element("input", { type: "text", id: `ink-${n}`, value, maxLength: 7, spellcheck: false, autocomplete: "off" }), swatch = element("button", { type: "button", className: "ink-chip" });
        swatch.style.background = value;
        swatch.setAttribute("aria-label", say("pick_for", { x: text }));
        swatch.setAttribute("aria-haspopup", "dialog");
        swatch.addEventListener("click", () => Controls.colour(swatch, field.value, take, text));
        field.addEventListener("change", () => {
          const colour = `#${field.value.trim().replace(/^#/, "").toUpperCase()}`, good = /^#[0-9A-F]{6}$/.test(colour);
          field.setAttribute("aria-invalid", String(!good));
          if (good) take(colour); else $("inks-why").textContent = say("i_bad");
        });
        return element("label", { htmlFor: field.id }, element("span", { textContent: text }), swatch, field);
      }));
    }

    /** The icons that one part can have: the native one first, then the others, then its role. */
    app.icons = (id) => {
      const given = app.source.look?.icons || {}, own = app.first[id], part = app.source.parts[id], names = [...new Set([own?.icon, ...(own?.icons || []), part.icon, ...(part.icons || [])])].filter((name) => given[name]);
      const more = [adding(id), app.kept(), ...(app.look.side === "none" ? [element("p", { className: "small", textContent: say("no_icons") })] : [])];
      if (!names.length) return element("div", {}, element("h3", { textContent: say("its_icon") }), ...more);
      const now = part.icon, box = element("div", { className: "picks" });
      box.setAttribute("role", "group"); box.setAttribute("aria-label", say("its_icon"));
      box.append(...[...names, undefined].map((name) => {
        const svg = Wear.make("svg", { viewBox: "4 4 40 40", "aria-hidden": "true" }), button = element("button", { type: "button" }), about = { ...Wear.whole(app.source, id), icon: name, icons: [] };
        svg.innerHTML = Shapes.mark(about, 24, 24, { ...app.look, icons: given, logos: "real" }, "var(--ink)");
        button.append(svg);
        const called = name?.startsWith(OWN) ? say("own_icon", { n: name.slice(OWN.length) }) : name || say("i_role");
        button.dataset.hint = called; button.setAttribute("aria-label", called);
        button.setAttribute("aria-pressed", String(name === (given[now] ? now : undefined)));
        button.addEventListener("click", () => wear(id, name, names));
        return button;
      }));
      return element("div", {}, element("h3", { textContent: say("its_icon") }), box, ...more);
    };
    function wear(id, name, names) {
      const part = app.source.parts[id];
      part.icons = names.filter((one) => one !== name);
      if (name) part.icon = name; else delete part.icon;
      if (!part.icons.length) delete part.icons;
      app.newest = app.data; app.changed();
      app.dress(); app.drawing.choose(id, true);
      $("panel").querySelector(".picks [aria-pressed=true]")?.focus();
    }
    /** A button that opens a field for an SVG of one's own. `take` gets the text, and says what is wrong. */
    function pasting(id, take) {
      const field = element("textarea", { id, rows: 4, spellcheck: false, autocomplete: "off", placeholder: "<svg viewBox=\"0 0 24 24\">...</svg>" }), told = element("p", { className: "small" });
      const form = element("div", { className: "own-svg", hidden: true }, element("label", { htmlFor: field.id, textContent: say("paste_here") }), field, told);
      const open = Buttons.set(element("button", { type: "button", onclick: () => { form.hidden = !form.hidden; open.setAttribute("aria-expanded", String(!form.hidden)); if (!form.hidden) { form.scrollIntoView({ block: "nearest" }); field.focus({ preventScroll: true }); } } }), say("add_svg"), "more");
      open.setAttribute("aria-expanded", "false"); told.setAttribute("role", "status");
      field.addEventListener("input", async () => {
        const text = field.value, why = await take(text);
        if (text !== field.value) return;   // people went on typing
        told.textContent = why ? say(...why) : ""; field.setAttribute("aria-invalid", String(Boolean(why && text.trim())));
        if (why) told.scrollIntoView({ block: "nearest" });
      });
      return element("div", { className: "add-icon" }, open, form);
    }
    /** An SVG for a part. It wears it at once. */
    const OWN = "own-";
    function adding(id) {
      return pasting("own-svg", (text) => {
        const { icon, why } = Paste.read(text);
        if (!icon) return why;
        const icons = { ...app.data.look?.icons }, name = Object.keys(icons).find((one) => one.startsWith(OWN) && JSON.stringify(icons[one]) === JSON.stringify(icon)) || `${OWN}${Object.keys(icons).filter((one) => one.startsWith(OWN)).length + 1}`;
        icons[name] = icon;
        // Every drawing of the page can wear it, and the files get it too.
        app.data.look = { ...app.data.look, icons }; app.source.look = { ...app.source.look, icons }; Wear.use(app.data.look);
        const part = app.source.parts[id], first = app.first[id];
        wear(id, name, [...new Set([first?.icon, ...(first?.icons || []), part.icon, ...(part.icons || []), name])].filter((one) => icons[one]));
        return null;
      });
    }

    /* ---------- the running icon ---------- */
    /** All that people can choose: the recommended one, those of the drawing and of this theme, and their own ones. */
    const place = (rider) => (rider.why ? 0 : rider.from === Paste.FROM ? 2 : 1);
    const runs = () => Keep.choices(app.looks[0].look, app.edited[state.theme] || app.looks.find((one) => one.id === state.theme).look).sort((a, b) => place(a) - place(b));
    function runners() {
      const now = app.raw.rider, all = runs(), box = $("riders"), held = [...box.children].indexOf(document.activeElement);
      box.replaceChildren(...all.map((rider, n) => {
        const svg = Wear.make("svg", { viewBox: "0 0 96 32", "aria-hidden": "true" }), dot = Wear.make("g", { class: "dot", transform: "translate(48 16)" }), button = element("button", { type: "button", onclick: () => run(rider) });
        dot.append(...Rider.nodes(rider));
        svg.append(Wear.make("path", { class: "way", d: "M0 16H96" }), dot);
        button.append(svg, element("span", { textContent: rider.name || say(all.length > 1 ? "rider_n" : "rider_one", { n: n + 1 }) }), ...(rider.why ? [element("small", { textContent: say("best") })] : []));
        if (rider.why) button.dataset.hint = rider.why;
        button.setAttribute("aria-pressed", String(Keep.same(rider, now)));
        return button;
      }));
      box.children[held]?.focus({ preventScroll: true });
      // Only an icon of one's own needs the question. The others come with their answer.
      const own = now.from === Paste.FROM && now.path, even = own && ["sides", "over"].every((side) => Rider.balance(now)[side] >= Rules.balanced);
      $("rider-turns").hidden = !own || even; $("rider-turns").firstChild.checked = Boolean(now.turn);
    }
    function run(rider, without = null) {
      if (!editing()) { app.ride(rider, without); return; }
      const riders = Keep.choices(app.looks[0].look).filter((one) => !Keep.same(one, rider) && !(without && Keep.same(one, without))).slice(-Rules.mostRiders);
      app.edit.do("rider", { rider, riders }, { keep: true });
    }
    /** An icon that looks up has to look ahead before it can turn with the arrow. */
    $("rider-turns").firstChild.addEventListener("change", (event) => {
      const now = app.raw.rider, turn = event.target.checked, { sides, over } = Rider.balance(now), up = turn && sides >= Rules.balanced && over < Rules.balanced;
      const next = { ...now, turn, path: up ? Paste.ahead(now.path) : now.path }, back = !turn && turned.get(now.path);
      if (up) turned.set(next.path, now.path);
      if (back) next.path = back;
      run(next, now);
    });
    const turned = new Map();
    $("rider-own").replaceChildren(pasting("own-rider", async (text) => {
      const { rider, why } = await Paste.rider(text);
      if (!rider) return why;
      const there = runs().find((one) => Keep.same(one, rider)), mine = there || { name: say("own_icon", { n: runs().filter((one) => one.from === Paste.FROM).length + 1 }), ...rider };
      run(mine);
      return null;
    }), app.kept());

    /* ---------- choose ---------- */
    function choose(id) {
      // In the editor, a theme becomes the one of the drawing.
      if (editing() && id !== "#first") { app.edit.do("choose", { theme: id }, { keep: true }); return; }
      state.theme = id;
      $("json").value = asText(app.raw);
      $("wrong").replaceChildren();
      app.wear(); app.dress();
    }
    $("who").value = state.who; who.sync();
    $("who").addEventListener("change", () => { state.who = $("who").value; app.camera.draw(); });
    $("where").value = state.where; where.sync();
    $("where").addEventListener("change", () => {
      state.where = $("where").value;
      state.time = Skin.PLACES[state.where].time || state.time;
      app.wear(); app.dress();
      if (app.whole()) app.camera.fit();
    });
    for (const one of card.querySelectorAll('input[name="light"]')) one.addEventListener("change", () => app.light(one.value));

    /* ---------- a new one: a page has no AI inside, so it writes the request ---------- */
    $("make").addEventListener("click", () => {
      const context = $("context").value.trim(), text = (id) => $(id).selectedOptions[0].textContent;
      $("made").textContent = context ? "" : say("write_first");
      $("ask").hidden = !context;
      if (!context) return $("context").focus();
      $("ask-text").textContent = say("ask_text", { t: app.source.title || app.name, x: /[.!?]$/.test(context) ? context : `${context}.`, who: text("who"), where: text("where") });
      $("ask").scrollIntoView({ block: "nearest" });
    });
    $("ask-copy").addEventListener("click", async () => {
      try { await navigator.clipboard.writeText($("ask-text").textContent); $("made").textContent = say("copied"); }
      catch { getSelection().selectAllChildren($("ask-text")); }
    });

    /* ---------- the look as data ---------- */
    $("json").addEventListener("input", () => {
      let next, wrong;
      try { next = JSON.parse($("json").value); wrong = Skin.problems(next).map(([key, values]) => say(key, values)); } catch { wrong = [say("no_json")]; }
      $("wrong").replaceChildren(...wrong.map((text) => element("li", { textContent: text })));
      if (wrong.length) return;
      if (editing()) { other(next); return; }
      app.edited[state.theme] = next;
      app.wear(); app.dress();
    });
    $("undo").addEventListener("click", () => { delete app.edited[state.theme]; choose(state.theme); });
    $("data-open").addEventListener("click", () => { open(false); $("json").value = asText(app.raw); data.show(); });

    /* ---------- open and close ---------- */
    function open(on) {
      if (on === card.open) return;
      // The Theme card and the card of what is picked stand at the same side, so only one of them is open.
      if (on && editing()) app.edit.clear();
      app.keeping(() => {
        const over = !editing() && getComputedStyle(body).getPropertyValue("--over").trim() === "1";
        const top = editing() ? 76 : Math.round(over ? $("head").getBoundingClientRect().bottom + 4 : $("stage").getBoundingClientRect().top + 12);
        if (on) { if (!editing()) app.drawing.choose(null, true); if ($("timing")) $("timing").open = false; data.close(); card.style.setProperty("--top", `${top}px`); card.show(); } else card.close();
        app.side = on ? 404 : $("timing")?.open ? 292 : 0;
        $("theme").setAttribute("aria-expanded", String(on));
        body.classList.toggle("beside", on);
        if (!on) Controls.hideColour();
      });
      if (editing()) app.edit.draw();
    }
    app.openCard = open; app.cardOpen = () => card.open;
    app.closeCard = () => { data.close(); open(false); };
    $("theme").addEventListener("click", () => open(!card.open));
    for (const dialog of [card, data]) dialog.querySelector(".x").addEventListener("click", (event) => { event.preventDefault(); if (dialog === card) open(false); else dialog.close(); });
    addEventListener("keydown", (event) => { if (event.key === "Escape") app.closeCard(); });
    app.worn();
  }

  return { start };
})();
