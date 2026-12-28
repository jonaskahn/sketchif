/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Whose icons and fonts these are, with the licence and the whole notice. A quiet line names them on the page and
 * in the editor, and a press shows all. The page works offline, so for another pack it writes the words for the AI. */
const Credits = (() => {
  "use strict";
  function make(tag, { attributes = {}, ...props } = {}, ...children) {
    const node = Object.assign(document.createElement(tag), props);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    node.append(...children.flat().filter(Boolean));
    return node;
  }
  const icons = (data) => [data, ...Object.values(data.inner || {})].flatMap((one) => Object.values(one.parts || {})).flatMap((part) => [part?.icon, ...(part?.icons || [])]).filter(Boolean);
  const packOf = (name) => String(name).split("/").slice(0, -1).join("/");

  /** Everything in this drawing that somebody else made: [{ kind, name, by, licence, from, notice, n }]. */
  function of(data) {
    const { icons: own = {}, packs = {}, fonts = {} } = data.look || {}, used = new Set(icons(data).filter((name) => name in own)), out = [];
    for (const [id, pack] of Object.entries(packs)) { const n = [...used].filter((name) => packOf(name) === id).length; if (n) out.push({ kind: "icons", id, n, ...pack, name: pack.name || id }); }
    for (const name of [...used, data.look?.sign?.icon].filter(Boolean)) { const one = own[name]; if (one?.copy && one.from) out.push({ kind: "logo", name, licence: one.rule, from: one.from, notice: one.credit }); }
    for (const [name, font] of Object.entries(fonts)) out.push({ kind: "font", name, licence: font.rule || font.licence, from: font.from, notice: font.credit || font.notice });
    return out;
  }
  const some = (data) => of(data).length > 0;
  /** The quiet line: "Icons: Lucide". */
  const line = (data) => { const all = of(data), packs = all.filter((one) => one.kind === "icons"); return packs.length ? say("credit_icons", { x: say.list(packs.map((one) => one.name)) }) : say("credits"); };

  function start(app) {
    const { say } = app, box = make("dialog", { id: "credits", className: "side", attributes: { "aria-labelledby": "credits-t" } });
    document.body.append(box);
    const close = () => { if (box.open) box.close(); };
    box.addEventListener("click", (event) => { if (event.target === box) close(); });
    const head = (words) => { const shut = Buttons.set(make("button", { className: "x" }), say("close"), "close"); return make("form", { method: "dialog" }, make("h2", { id: "credits-t", tabIndex: -1, autofocus: true, textContent: words }), shut); };
    const row = (word, words) => (words ? [make("dt", { textContent: say(word) }), make("dd", { textContent: words })] : []);
    app.openCredits = () => {
      const data = app.newest || app.data;
      box.replaceChildren(head(say("credits")), ...of(data).map((one) => make("section", {},
        make("h3", { textContent: one.kind === "icons" ? say("credit_pack", { x: one.name, n: one.n }) : one.name }),
        make("dl", {}, ...row("credit_by", one.by), ...row("credit_licence", one.licence), ...row("credit_from", one.from)), one.notice ? make("p", { className: "notice", textContent: one.notice }) : null)));
      box.showModal();
    };
    /** For a pack that isn't in the file: the words that bring it. */
    app.askPack = (name) => {
      const text = say("pack_words", { x: name, t: app.data.title || app.name }), copy = Buttons.set(make("button", { type: "button", className: "main" }), say("copy"), "copy"), told = make("p", { attributes: { role: "status" } }), words = make("p", { id: "pack-text", textContent: text });
      copy.addEventListener("click", async () => { try { await navigator.clipboard.writeText(text); told.textContent = say("copied"); } catch { getSelection().selectAllChildren(words); } });
      box.replaceChildren(head(say("pack_from", { x: name })), make("p", { textContent: say("pack_why") }), words, make("div", { className: "row" }, copy), told);
      box.showModal();
    };
  }

  /** In the list of signs on the page: one quiet line that opens all of it. */
  const entry = (app) => (some(app.data) ? make("li", { className: "credit" }, make("button", { type: "button", textContent: line(app.data), onclick: () => app.openCredits() })) : null);

  /** In the card of a box: the packs that the file has, and a field for another one. */
  function packs(ed) {
    const { make, press, app } = ed, { say } = app, all = Object.entries(ed.data.look?.packs || {}), used = new Set(icons(ed.data).map(packOf)), now = all.find(([id]) => used.has(id));
    ed.fields.pack = (name, node) => { node.value = ""; if (name) app.askPack(name); };
    return make("div", { className: "pack" }, make("h3", {}, make("span", { textContent: say("edit_pack") }), now?.[1].licence ? make("small", { textContent: now[1].licence }) : null),
      all.length ? make("div", { className: "choose-one", attributes: { role: "group", "aria-label": say("edit_pack") } }, ...all.map(([id, one]) => press(`pack-${id}`, one.name || id, null, () => ed.do("pack", { pack: id }, { keep: true }), { pressed: id === now?.[0] }))) : null,
      make("textarea", { f: "pack", rows: 1, className: "quiet-field new-field", value: "", spellcheck: false, autocomplete: "off", placeholder: say("edit_other_pack"), attributes: { "aria-label": say("edit_other_pack"), "data-was": "" } }));
  }

  return { of, some, line, entry, start, packs, packOf };
})();
if (typeof module === "object") module.exports = Credits;
