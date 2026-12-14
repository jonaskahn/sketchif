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

  return { select, search, number };
})();
