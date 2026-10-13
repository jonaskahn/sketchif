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
    const who = Controls.select($("who"), say("who")), where = Controls.select($("where"), say("where"));

    /* ---------- what the card shows ---------- */
    app.worn = () => {
      $("themes").replaceChildren(...app.looks.map((one) => {
        const { id } = one, look = app.edited[id] || one.look, c = Skin.colours(look, state.time, app.count), svg = Skin.make("svg", { viewBox: "0 0 48 48", "aria-hidden": "true" });
        svg.append(...look.sign.map(([colour, d]) => Skin.make("path", { d, fill: c[colour] || c.ink })));
        const chip = element("span", { className: "chip" }, svg), button = element("button", { type: "button", onclick: () => choose(id) }, chip, element("span", {}, element("b", { textContent: look.name }), element("small", { textContent: look.from.join(", ") })));
        chip.style.background = c.page; chip.style.borderColor = c.rim;
        button.dataset.theme = id;
        button.setAttribute("aria-pressed", String(id === state.theme));
        return button;
      }));
      card.querySelector(`input[name="light"][value="${state.time}"]`).checked = true;
      $("place-why").textContent = say(`d_${state.where}`);
      checks();
    };

    function checks() {
      const { look, suited, raw } = app, now = Skin.measured(look, state.time), list = [];
      const add = (good, text) => {
        const svg = Skin.make("svg", { viewBox: "0 0 16 16", "aria-hidden": "true" });
        svg.append(Skin.make("path", { d: good ? "M3 8.5l3.2 3.2L13 5" : "M8 3v6.5M8 12.6v.1" }));
        list.push(element("li", { className: good ? "good" : "look-at" }, svg, element("span", { textContent: text })));
      };
      add(now.words >= suited.words - 0.05, say("c_words", { n: Math.floor(now.words * 10) / 10, m: suited.words }));
      add(now.blind >= 19.5, say(now.blind >= 19.5 ? "c_blind" : "c_blind_bad"));
      if (state.where === "print" || now.grey >= 20) add(now.grey >= 19.5, say(now.grey >= 19.5 ? "c_grey" : "c_grey_bad"));
      const habits = Skin.habits(raw, raw.from);
      habits.forEach(([key, x]) => add(false, say(key, { x })));
      if (!habits.length) add(true, say("c_own", { x: raw.from.join(", ") }));
      $("checks").replaceChildren(...list);
    }

    /* ---------- choose ---------- */
    function choose(id) {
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
      try { next = JSON.parse($("json").value); wrong = Skin.problems(next); } catch { wrong = [say("no_json")]; }
      $("wrong").replaceChildren(...wrong.map((text) => element("li", { textContent: text })));
      if (wrong.length) return;
      app.edited[state.theme] = next;
      app.wear(); app.dress();
    });
    $("undo").addEventListener("click", () => { delete app.edited[state.theme]; choose(state.theme); });
    $("data-open").addEventListener("click", () => { open(false); $("json").value = asText(app.raw); data.show(); });

    /* ---------- open and close ---------- */
    function open(on) {
      if (on === card.open) return;
      app.keeping(() => {
        if (on) { app.drawing.choose(null, true); if ($("timing")) $("timing").open = false; data.close(); card.style.setProperty("--top", `${Math.round($("stage").getBoundingClientRect().top + 12)}px`); card.show(); } else card.close();
        app.side = on ? 404 : $("timing")?.open ? 292 : 0;
        $("theme").setAttribute("aria-expanded", String(on));
        body.classList.toggle("beside", on);
      });
    }
    app.closeCard = () => { data.close(); open(false); };
    $("theme").addEventListener("click", () => open(!card.open));
    for (const dialog of [card, data]) dialog.querySelector(".x").addEventListener("click", (event) => { event.preventDefault(); if (dialog === card) open(false); else dialog.close(); });
    addEventListener("keydown", (event) => { if (event.key === "Escape") app.closeCard(); });
    app.worn();
  }

  return { start };
})();
