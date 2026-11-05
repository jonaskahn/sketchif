/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Tooltips: the whole text where a line ends with dots, and the name of a button that only has a
 * sign. The browser's own ones can't follow a look, and they never come on a phone. */
const Tips = (() => {
  "use strict";
  const cut = (node) => node.scrollHeight > node.clientHeight + 2 || node.scrollWidth > node.clientWidth + 2;

  /** What to say about the thing under the pointer: [the thing, the words], or null. */
  function about(target) {
    const clip = target.closest?.("[data-clip]"), pick = target.closest?.("button.select"), sign = target.closest?.("#signs li"), hint = target.closest?.("[data-hint]");
    if (clip) return cut(clip) ? [clip, clip.textContent] : null;
    if (pick && cut(pick.querySelector("span"))) return [pick, pick.querySelector("span").textContent];
    if (sign && cut(sign)) return [sign, sign.textContent];
    if (hint && hint.innerText.trim() !== hint.dataset.hint) return [hint, hint.dataset.hint];
    return null;
  }

  function start() {
    const tip = document.getElementById("tip");
    let now = null, later = 0, finger = false, before = null, pressed = null;
    const mouse = matchMedia("(hover: hover)");
    function hide() { clearTimeout(later); tip.hidden = true; now?.removeAttribute("aria-describedby"); now = null; }
    function show(found, wait) {
      if (!found) return hide();
      if (now === found[0]) return;
      hide();
      [now] = found;
      later = setTimeout(() => {
        (now.closest("dialog") || document.body).append(tip);
        tip.textContent = found[1]; tip.hidden = false;
        now.setAttribute("aria-describedby", "tip");
        const at = now.getBoundingClientRect(), up = at.top - tip.offsetHeight - 8;
        tip.style.left = `${Math.max(12, Math.min(innerWidth - tip.offsetWidth - 12, at.left + Math.min(at.width, 440) / 2 - tip.offsetWidth / 2))}px`;
        tip.style.top = `${up >= 8 ? up : at.bottom + 8}px`;
      }, wait);
    }
    // Every button says what it does. So the words come for a mouse that waits, and not after a press.
    addEventListener("pointerover", (event) => {
      if (event.pointerType !== "mouse" || !mouse.matches) return;
      const found = about(event.target);
      if (found?.[0] !== pressed) pressed = null;
      show(pressed ? null : found, 350);
    });
    addEventListener("focusin", (event) => { if (event.target.matches(":focus-visible")) show(about(event.target), 0); });
    addEventListener("focusout", hide);
    addEventListener("pointerdown", (event) => { finger = event.pointerType !== "mouse"; before = now; pressed = about(event.target)?.[0] || null; hide(); }, true);
    addEventListener("keydown", (event) => { if (event.key === "Escape") hide(); }, true);
    // On a phone a tap shows the whole text, and the next tap closes it.
    addEventListener("click", (event) => { const clip = event.target.closest?.("[data-clip]"); if (clip && finger && before !== clip) show(about(clip), 0); });

    /** Only text with dots at its end is a stop for the Tab key. */
    const clips = document.querySelectorAll("[data-clip]");
    const watch = () => {
      for (const node of clips) { if (cut(node)) node.tabIndex = 0; else node.removeAttribute("tabindex"); }
      if (now?.matches("[data-clip]")) hide();
    };
    const sizes = new ResizeObserver(watch), words = new MutationObserver(watch);
    for (const node of clips) { sizes.observe(node); words.observe(node, { childList: true, characterData: true, subtree: true }); }
  }

  return { start };
})();
