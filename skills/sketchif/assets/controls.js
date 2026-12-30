/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Controls of the frame. The browser draws selects, suggestions, ticks and number arrows in its
 * own style, so none of them can follow a look. These ones only use the look's variables. */
const Controls = (() => {
  "use strict";
  const make = (tag, props = {}, ...children) => {
    const { attributes = {}, ...rest } = props, node = Object.assign(document.createElement(tag), rest);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    node.append(...children);
    return node;
  };
  const icon = (d, name) => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS(svg.namespaceURI, "path");
    svg.setAttribute("viewBox", "0 0 16 16"); svg.setAttribute("class", name); svg.setAttribute("aria-hidden", "true");
    path.setAttribute("d", d); svg.append(path);
    return svg;
  };
  let count = 0;

  /** An open list under or above its owner. The keyboard stays in the owner. */
  function list(owner, { label, choose, closed = () => {} }) {
    const id = `list-${count += 1}`, box = make("ul", { className: "options", id, popover: "manual", attributes: { role: "listbox", "aria-label": label } });
    let items = [], active = -1;
    owner.after(box);
    owner.setAttribute("aria-haspopup", "listbox"); owner.setAttribute("aria-expanded", "false"); owner.setAttribute("aria-controls", id);

    const open = () => box.matches(":popover-open");
    function place() {
      const at = owner.getBoundingClientRect(), edge = 8, below = innerHeight - at.bottom - edge * 2, above = at.top - edge * 2;
      box.style.minWidth = `${at.width}px`;
      box.style.maxHeight = "none";
      const up = box.offsetHeight > below && above > below;
      box.style.maxHeight = `${Math.min(360, up ? above : below)}px`;
      box.style.left = `${Math.max(edge, Math.min(say.rtl ? at.right - box.offsetWidth : at.left, innerWidth - box.offsetWidth - edge))}px`;
      box.style.top = up ? `${at.top - box.offsetHeight - 6}px` : `${at.bottom + 6}px`;
    }
    function mark(n) {
      active = n;
      items.forEach((item, i) => item.node.classList.toggle("active", i === n));
      if (items[n]) { owner.setAttribute("aria-activedescendant", items[n].node.id); items[n].node.scrollIntoView({ block: "nearest" }); }
      else owner.removeAttribute("aria-activedescendant");
    }
    function show(entries, first, empty) {
      items = entries.map((entry, i) => {
        const node = make("li", { id: `${id}-${i}`, attributes: { role: "option", "aria-selected": String(Boolean(entry.on)) } },
          icon("M3 8.5l3.2 3.2L13 5", "tick-sign"), make("span", {}, entry.name, ...(entry.more ? [make("small", { textContent: entry.more })] : [])));
        node.addEventListener("pointermove", () => { if (active !== i) mark(i); });
        node.addEventListener("click", () => take(i));
        return { ...entry, node };
      });
      box.replaceChildren(...items.map((item) => item.node), ...(items.length ? [] : [make("li", { className: "none", textContent: empty || say("nothing"), attributes: { role: "presentation" } })]));
      if (!open()) box.showPopover();
      owner.setAttribute("aria-expanded", "true");
      place();
      mark(first);
    }
    function hide() {
      if (!open()) return;
      box.hidePopover();
      owner.setAttribute("aria-expanded", "false");
      owner.removeAttribute("aria-activedescendant");
      active = -1;
      closed();
    }
    function take(n) { const item = items[n]; hide(); if (item) choose(item.value); }

    // The press must not take the focus away from the owner.
    box.addEventListener("pointerdown", (event) => event.preventDefault());
    addEventListener("pointerdown", (event) => { if (open() && !box.contains(event.target) && !owner.contains(event.target)) hide(); }, true);
    addEventListener("resize", hide);
    owner.addEventListener("blur", hide);
    return { call: (next) => box.setAttribute("aria-label", next), show, hide, open, take, move: (by) => items.length && mark((active + by + items.length) % items.length), to: (n) => mark(n < 0 ? items.length - 1 : n), find: (test) => { const n = items.findIndex(test); if (n >= 0) mark(n); }, get active() { return active; } };
  }

  /** A select. The real one stays in the page as its memory, so other code works as before. */
  function select(real, name, sign) {
    let label = name;
    const words = make("span"), button = make("button", { type: "button", className: `select ${real.id}`, attributes: { role: "combobox", "aria-label": label } }, ...(sign ? [Buttons.sign(sign)] : []), words, icon("M4 6l4 4 4-4", "chevron"));
    real.hidden = true;
    real.after(button);
    const sync = () => { const one = real.selectedOptions[0]; words.textContent = one?.dataset.short || one?.textContent || ""; };
    const menu = list(button, { label, choose(value) { if (real.value !== value) { real.value = value; real.dispatchEvent(new Event("change")); } sync(); } });
    const show = () => { const all = [...real.options].filter((one) => !one.hidden); menu.show(all.map((one) => ({ value: one.value, name: one.textContent, more: one.dataset.more, on: one.selected })), all.findIndex((one) => one.selected)); };
    let typed = "", timer = 0;
    button.addEventListener("click", () => (menu.open() ? menu.hide() : show()));
    button.addEventListener("keydown", (event) => {
      const { key } = event;
      if (!menu.open()) { if (["ArrowDown", "ArrowUp"].includes(key)) { event.preventDefault(); show(); } return; }
      if (key === "ArrowDown") menu.move(1); else if (key === "ArrowUp") menu.move(-1);
      else if (key === "Home") menu.to(0); else if (key === "End") menu.to(-1);
      else if (key === "Enter" || (key === " " && !typed)) menu.take(menu.active);
      else if (key === "Escape") menu.hide();
      else if (key.length === 1) { typed += key.toLowerCase(); clearTimeout(timer); timer = setTimeout(() => { typed = ""; }, 600); menu.find((one) => one.name.toLowerCase().startsWith(typed)); }
      else return;
      event.preventDefault(); event.stopPropagation();
    });
    sync();
    return { sync, call(next) { label = next; button.setAttribute("aria-label", next); menu.call(next); } };
  }

  /** A search field with its own suggestions. */
  function search(field, { label, all, choose, none }) {
    field.setAttribute("role", "combobox"); field.setAttribute("aria-autocomplete", "list");
    const menu = list(field, { label, choose(value) { field.value = ""; choose(value); } });
    const show = () => {
      const text = field.value.trim().toLowerCase(), found = all().filter((one) => `${one.name} ${one.more || ""}`.toLowerCase().includes(text));
      found.sort((a, b) => b.name.toLowerCase().startsWith(text) - a.name.toLowerCase().startsWith(text));
      menu.show(found, text && found.length ? 0 : -1, none());
    };
    field.addEventListener("input", show);
    field.addEventListener("click", () => { if (!menu.open()) show(); });
    field.addEventListener("keydown", (event) => {
      const { key } = event;
      if (key === "ArrowDown" || key === "ArrowUp") { if (!menu.open()) show(); menu.move(key === "ArrowDown" ? 1 : menu.active < 0 ? 0 : -1); }
      else if (key === "Enter" && menu.open()) menu.take(Math.max(0, menu.active));
      else if (key === "Escape" && menu.open()) menu.hide();
      else return;
      event.preventDefault(); event.stopPropagation();
    });
  }

  /** A number field with its own minus and plus. */
  function number(field) {
    const step = (way) => {
      if (field.disabled) return;
      const by = Number(field.step) || 1, now = Number(field.value || field.placeholder || field.min);
      field.value = String(Math.min(Number(field.max), Math.max(Number(field.min), Math.round((now + way * by) / by) * by)));
      field.dispatchEvent(new Event("change"));
    };
    const less = make("button", { type: "button", onclick: () => step(-1) }, Buttons.sign("less"));
    const more = make("button", { type: "button", onclick: () => step(1) }, Buttons.sign("more"));
    const box = make("span", { className: "number" });
    field.before(box);
    box.append(less, field, more);
    return { call(one, two, label) { less.setAttribute("aria-label", `${one}: ${label}`); more.setAttribute("aria-label", `${two}: ${label}`); } };
  }

  /* ---------- a colour ---------- */
  /** Twelve tones in four strengths, and a row of greys. */
  const TONES = [0, 20, 35, 48, 90, 140, 172, 195, 215, 245, 275, 330];
  const hexOf = (h, s, v) => `#${[5, 3, 1].map((n) => { const k = (n + h / 60) % 6; return Math.round(255 * v * (1 - s * Math.max(0, Math.min(k, 4 - k, 1)))).toString(16).padStart(2, "0"); }).join("")}`.toUpperCase();
  const hsvOf = (hex) => {
    const [r, g, b] = [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16) / 255), v = Math.max(r, g, b), far = v - Math.min(r, g, b);
    const h = !far ? 0 : v === r ? ((g - b) / far + 6) % 6 : v === g ? (b - r) / far + 2 : (r - g) / far + 4;
    return [h * 60, v ? far / v : 0, v];
  };
  const PRESETS = [...[[0.22, 0.98], [0.5, 0.95], [0.78, 0.82], [0.85, 0.5]].flatMap(([s, v]) => TONES.map((h) => hexOf(h, s, v))), ...Array.from({ length: 12 }, (_, n) => hexOf(0, 0, 1 - n / 11))];
  const clamp = (n) => Math.min(1, Math.max(0, n));
  let board = null;

  /** One palette for the whole page. It opens beside what was pressed, and stays until people press somewhere else. */
  function palette() {
    let h = 0, s = 0, v = 0, owner = null, picked = () => {}, now = "";
    const dot = () => make("i", { className: "dot-at" });
    const area = make("div", { className: "shade", tabIndex: 0, attributes: { role: "slider", "aria-label": say("pick_area") } }, dot());
    const hue = make("div", { className: "tone", tabIndex: 0, attributes: { role: "slider", "aria-label": say("pick_hue"), "aria-valuemin": "0", "aria-valuemax": "360" } }, dot());
    const shown = make("i", { className: "now" }), field = make("input", { type: "text", maxLength: 7, spellcheck: false, autocomplete: "off", attributes: { "aria-label": say("pick_hex") } });
    const chips = make("div", { className: "presets", attributes: { role: "group", "aria-label": say("pick_common") } }, ...PRESETS.map((hex) => {
      const chip = make("button", { type: "button", onclick: () => { take(hex); done(); }, attributes: { "aria-label": hex } });
      chip.style.background = hex; chip.dataset.hex = hex;
      return chip;
    }));
    const dropper = typeof window !== "undefined" && window.EyeDropper ? make("button", { type: "button", className: "dropper", textContent: say("pick_screen"), onclick: async () => {
      try { take((await new window.EyeDropper().open()).sRGBHex.toUpperCase()); done(); } catch { /* people let it be */ }
    } }) : null;
    const box = make("div", { className: "colour-board", popover: "manual", attributes: { role: "dialog" } }, area, hue, make("div", { className: "code" }, shown, field), chips, ...(dropper ? [dropper] : []));
    document.body.append(box);

    function draw() {
      const hex = hexOf(h, s, v);
      area.style.setProperty("--tone", hexOf(h, 1, 1));
      area.firstChild.style.left = `${s * 100}%`; area.firstChild.style.top = `${(1 - v) * 100}%`;
      hue.firstChild.style.left = `${(h / 360) * 100}%`;
      area.setAttribute("aria-valuetext", hex); hue.setAttribute("aria-valuenow", String(Math.round(h)));
      shown.style.background = hex;
      if (document.activeElement !== field) field.value = hex;
      field.removeAttribute("aria-invalid");
      for (const chip of chips.children) chip.setAttribute("aria-pressed", String(chip.dataset.hex === hex));
    }
    function take(hex) { [h, s, v] = hsvOf(hex); field.value = hex; draw(); }
    /** Tell the owner, but only of a colour that is new. */
    function done() { const hex = hexOf(h, s, v); if (hex !== now) { now = hex; picked(hex); } }
    function hide() { if (box.matches(":popover-open")) box.hidePopover(); owner = null; }
    /** Pull with a mouse, a finger or a pen. The colour is taken when people let go. */
    function pull(node, to) {
      let held = false;
      const at = (event) => { const r = node.getBoundingClientRect(); to(clamp((event.clientX - r.left) / (r.width || 1)), clamp((event.clientY - r.top) / (r.height || 1))); draw(); };
      node.addEventListener("pointerdown", (event) => { event.preventDefault(); held = true; node.setPointerCapture?.(event.pointerId); node.focus({ preventScroll: true }); at(event); });
      node.addEventListener("pointermove", (event) => { if (held) at(event); });
      for (const end of ["pointerup", "pointercancel"]) node.addEventListener(end, () => { if (held) { held = false; done(); } });
    }
    function arrows(node, by) {
      node.addEventListener("keydown", (event) => {
        const way = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[event.key];
        if (!way) return;
        event.preventDefault(); by(way[0] * (event.shiftKey ? 10 : 1), way[1] * (event.shiftKey ? 10 : 1)); draw(); done();
      });
    }
    pull(area, (x, y) => { s = x; v = 1 - y; });
    pull(hue, (x) => { h = Math.min(359.9, x * 360); });
    arrows(area, (x, y) => { s = clamp(s + x / 100); v = clamp(v + y / 100); });
    arrows(hue, (x, y) => { h = (h + 2 * (x + y) + 360) % 360; });
    field.addEventListener("change", () => {
      const hex = `#${field.value.trim().replace(/^#/, "").toUpperCase()}`;
      if (!/^#[0-9A-F]{6}$/.test(hex)) return field.setAttribute("aria-invalid", "true");
      take(hex); done();
    });
    // Keys that are meant for the palette do nothing to the drawing behind it.
    box.addEventListener("keydown", (event) => {
      event.stopPropagation();
      if (event.key === "Escape") { const back = owner; hide(); back?.focus(); }
    });
    addEventListener("pointerdown", (event) => { if (owner && !box.contains(event.target) && !owner.contains(event.target)) hide(); }, true);
    addEventListener("resize", hide);

    return {
      box, hide,
      open(anchor, value, take_, label) {
        owner = anchor; picked = take_; now = /^#[0-9A-Fa-f]{6}$/.test(value) ? value.toUpperCase() : "#808080";
        box.setAttribute("aria-label", label);
        take(now);
        if (!box.matches(":popover-open")) box.showPopover();
        const at = anchor.getBoundingClientRect(), wide = box.offsetWidth, high = box.offsetHeight;
        // Beside its owner, so that the card and the drawing stay in sight.
        const left = at.left - wide - 12 >= 8 ? at.left - wide - 12 : Math.min(at.right + 12, innerWidth - wide - 8);
        box.style.left = `${Math.max(8, left)}px`;
        box.style.top = `${Math.max(8, Math.min(at.top - 40, innerHeight - high - 8))}px`;
        area.focus({ preventScroll: true });
      },
    };
  }
  const colour = (anchor, value, take, label) => (board ||= palette()).open(anchor, value, take, label);

  const hideColour = () => board?.hide();

  return { select, search, number, colour, hideColour, hexOf, hsvOf };
})();
if (typeof module === "object") module.exports = Controls;
