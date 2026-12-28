/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Save what people see, in the look they see. Everything goes into one closed SVG first. */
const Saver = (() => {
  "use strict";
  const css = () => /\/\*draw\*\/([\s\S]*?)\/\*end\*\//.exec(document.querySelector("style").textContent)[1];

  /** The drawing as text: colours are real values, and its fonts travel inside. */
  function picture({ svg, colours, fonts, all, seen, stage, large = 1, still = null, notes = "" }) {
    const copy = svg.cloneNode(true), inside = [];
    const page = copy.querySelector("rect.page");
    if (all) {
      const [x, y, wide, high] = copy.dataset.full.split(" ").map(Number);
      copy.removeAttribute("class");
      copy.setAttribute("viewBox", copy.dataset.full);
      copy.setAttribute("width", wide); copy.setAttribute("height", high);
      copy.querySelector(".title")?.removeAttribute("display");
      copy.querySelectorAll(".far-words, .near-words, .plates, .badge, #dots, .stuck, .page-only").forEach((node) => node.remove());
      // Only the run needs a dark edge, and only a running arrow shows what is under its heads.
      copy.querySelectorAll(".link:not(.main) .case, .stub").forEach((node) => node.remove());
      copy.querySelectorAll(".heads").forEach((node) => node.removeAttribute("transform"));
      copy.querySelectorAll(".row, .part, .link, .label, .bridge").forEach((node) => node.classList.remove("now", "been", "lit", "dead", "skipped", "broken", "off", "happens", "back", "in"));
      copy.querySelectorAll(".page, .paper").forEach((node) => { for (const [name, value] of Object.entries({ x, y, width: wide, height: high })) node.setAttribute(name, value); });
    } else {
      copy.setAttribute("width", stage.w); copy.setAttribute("height", stage.h);
      copy.querySelectorAll(".page, .paper").forEach((node) => { for (const [name, value] of Object.entries({ x: seen.x, y: seen.y, width: seen.w, height: seen.h })) node.setAttribute(name, value); });
      copy.style.setProperty("--large", large);
      const k = stage.w / seen.w, credit = copy.querySelector(".credit text");
      for (const [name, value] of Object.entries({ x: Mirror.end(seen, 14 / k), y: seen.y + seen.h - 12 / k, "font-size": 10 / k })) credit?.setAttribute(name, value);
      inside.push(css());
    }
    // One picture of a film: the zoom is told, and heads that stay in sight are a picture of their own.
    if (still) {
      copy.classList.remove("far", "mid", "near"); if (still.level) copy.classList.add(still.level);
      copy.style.setProperty("--k", still.k);
      copy.setAttribute("viewBox", `${seen.x} ${seen.y} ${seen.w} ${seen.h}`);
      copy.querySelector("#dots")?.remove();
      const heads = copy.querySelector(".heads");
      heads?.removeAttribute("transform"); heads?.querySelector(".stuck")?.setAttribute("opacity", still.down ? 1 : 0);
      if (still.only === "heads") for (const node of [...copy.children]) { if (node !== heads && node.localName !== "defs") node.remove(); }
      if (still.only === "rest") heads?.remove();
      // On the way into a box, the box loses its words, and the drawing inside has no paper of its own.
      if (still.open) copy.querySelectorAll(`.part[data-part="${still.open}"] > :not(.box, .edge)`).forEach((node) => node.remove());
      if (still.bare) copy.querySelectorAll(".page, .paper").forEach((node) => node.remove());
    }
    // Times on the lines go into the picture without their pencils.
    copy.querySelectorAll(".times .pencil").forEach((node) => { Mirror.trim(node.parentNode.querySelector(".back"), 17, node.parentNode.parentNode); node.remove(); });
    if (all && svg.classList.contains("timed")) copy.querySelectorAll(".label, .row-words").forEach((node) => node.remove());
    if (still) copy.querySelectorAll(".legend, .credit").forEach((node) => node.remove());
    copy.removeAttribute("data-full"); page.removeAttribute("data-full");
    copy.querySelectorAll("*").forEach((node) => ["tabindex", "role", "aria-label", "data-size", "data-fit", "data-taken", "data-tip", "data-group", "data-at", "data-own-fill", "data-own-y", "data-own-d", "data-own-dasharray", "data-way", "data-scale", "data-lane", "data-slow", "data-id"].forEach((a) => node.removeAttribute(a)));
    const words = copy.outerHTML;
    for (const [name, files] of Object.entries(fonts)) {
      if (!words.includes(name)) continue;
      for (const [weight, file, range] of files) inside.push(`@font-face{font-family:'${name}';font-weight:${weight};src:url(${file}) format('woff2')${range ? `;unicode-range:${range}` : ""}}`);
    }
    if (inside.length) { const style = document.createElementNS(svg.namespaceURI, "style"); style.textContent = inside.join("\n"); copy.prepend(style); }
    if (notes) { const said = document.createElementNS(svg.namespaceURI, "metadata"); said.textContent = notes; copy.prepend(said); }
    const text = new XMLSerializer().serializeToString(copy);
    return text.replace(/var\(--([\w-]+)\)/g, (whole, name) => (name in colours ? colours[name] || "none" : whole));
  }

  /** Twice as sharp as the screen, but never bigger than a phone can hold. */
  function png(text) {
    return new Promise((done, fail) => {
      const image = new Image(), url = URL.createObjectURL(new Blob([text], { type: "image/svg+xml" }));
      image.onload = () => setTimeout(() => {
        const sharp = Math.min(2.5, Math.sqrt(16e6 / (image.width * image.height)));
        const paper = Object.assign(document.createElement("canvas"), { width: Math.round(image.width * sharp), height: Math.round(image.height * sharp) });
        paper.getContext("2d").drawImage(image, 0, 0, paper.width, paper.height);
        URL.revokeObjectURL(url);
        paper.toBlob((blob) => (blob ? done(blob) : fail(new Error("no picture"))), "image/png");
      }, 150);
      image.onerror = () => fail(new Error("no picture"));
      image.src = url;
    });
  }

  /** A real file saves by itself. A shared page has to ask the app around it. */
  async function give(blob, name, room) {
    if (room) { await room.save({ filename: name, data: blob }); return; }
    const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  }

  return { picture, png, give };
})();
