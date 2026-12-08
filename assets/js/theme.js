/* SPDX-License-Identifier: GPL-3.0-only */
/* The choice of the reader comes first, then the setting of the computer. */
(() => {
  let own = null;
  try { own = localStorage.getItem("sketchif-theme"); } catch { /* no storage: the setting counts */ }
  document.documentElement.dataset.theme = own || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
})();
