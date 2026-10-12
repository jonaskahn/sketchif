/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The Export card: a picture, or a file for another tool, all in the look that people see. */
const Export = (() => {
  "use strict";
  // In a frame of another page, the browser may refuse to save files.
  const framed = (() => { try { return self !== top; } catch { return true; } })();

  function start(app) {
    const { $, say, state, camera } = app, card = $("exporter");
    const value = (name) => card.querySelector(`input[name="${name}"]:checked`).value;
    const colours = () => app.colours(value("when"));

    /* ---------- the picture ---------- */
    const picture = (more = {}) => Saver.picture({ svg: app.view, look: app.look, colours: colours(), fonts: app.fonts, all: value("what") === "all", seen: app.seen, stage: { w: $("stage").clientWidth, h: $("stage").clientHeight }, large: app.suited.big, ...more });
    let shown = "";
    function preview() {
      URL.revokeObjectURL(shown);
      const text = picture(), [, w, h] = /width="([\d.]+)" height="([\d.]+)"/.exec(text);
      shown = URL.createObjectURL(new Blob([text], { type: "image/svg+xml" }));
      $("look-first").src = shown;
      $("look-size").textContent = say("size", { x: `${app.raw.name}, ${say(value("when"))}`, w: Math.round(w), h: Math.round(h) });
    }

    /* ---------- files ---------- */
    /** The data as people see it now: their times, their theme, and who sees it where. */
    function data() {
      const { look: first, looks, ...source } = app.source, id = state.theme, next = { ...source, audience: { who: state.who, where: state.where } };
      const given = id === "#first" ? first : looks?.[id], others = { ...looks };
      if (id !== "#first") { delete others[id]; if (first && Object.keys(first).length) others[others.first ? "first-1" : "first"] = first; }
      const kept = { icons: first?.icons, fonts: given?.fonts };
      next.look = app.edited[id] ? { ...app.edited[id], ...kept } : { ...given, icons: first?.icons };
      if (Object.keys(others).length) next.looks = others;
      return JSON.stringify(next, null, 2);
    }
    async function save(kind) {
      const about = app.drawing.about(), all = ["drawio", "mmd", "json", "look"].includes(kind);
      const name = [app.name, all || about.view === "map" ? "" : `${about.run}-${about.view}`].filter(Boolean).join("-"), file = `${name}.${{ look: "look.json" }[kind] || kind}`;
      const text = {
        svg: picture, json: data, look: () => JSON.stringify(app.raw, null, 2),
        drawio: () => { const own = JSON.parse($("as-drawio").textContent); return Saver.drawio(own.text, own.stand, colours()); },
        mmd: () => Saver.mermaid(JSON.parse($("as-mmd").textContent), colours(), app.look),
      }[kind]?.();
      try {
        if (framed && all) {
          await navigator.clipboard.writeText(text);
          $("saved").textContent = say({ drawio: "copied_drawio", mmd: "copied_mmd" }[kind] || "copied_file");
          return;
        }
        Saver.give(kind === "png" ? await Saver.png(picture()) : new Blob([text], { type: kind === "svg" ? "image/svg+xml" : "text/plain" }), file);
        $("saved").textContent = `${say("saved", { x: file })} ${framed ? say("maybe_not") : ""}`.trim();
      } catch { $("saved").textContent = say("save_failed"); }
    }

    /* ---------- the card ---------- */
    $("export").addEventListener("click", () => {
      app.drawing.halt();
      card.querySelector(`input[name="when"][value="${state.time}"]`).checked = true;
      $("saved").textContent = "";
      card.showModal();
      preview();
    });
    for (const input of card.querySelectorAll('input[name="what"], input[name="when"]')) input.addEventListener("change", preview);
    for (const button of card.querySelectorAll("[data-save]")) button.addEventListener("click", () => save(button.dataset.save));
    card.addEventListener("click", (event) => { if (event.target === card) card.close(); });
  }

  return { start };
})();
