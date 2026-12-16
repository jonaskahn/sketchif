# sketchif site

The page and the docs of [sketchif](https://github.com/jonaskahn/sketchif), served by GitHub Pages from this branch.
Plain HTML, CSS and JavaScript. No build step, and nothing is loaded from another server.

```text
index.html           the first page: ten drawings on one line, and each one runs
showcase.html        twenty drawings as cards, with two filters
docs/                how to start, what you can ask, looks, installing
live/                the twenty drawings as finished sketchif pages
assets/css/site.css  one stylesheet, light and dark
assets/js/           theme.js and site.js, which draws the line
assets/img/          the logo and the pictures of the drawings
assets/fonts/        open fonts with their licences
```

To see it on your computer: `python3 -m http.server -d .` and open http://localhost:8000.

To publish: Settings, Pages, Deploy from a branch, `gh-pages`, folder `/ (root)`.

The drawings show real open-source projects, made from their own docs. Ten of them have their data in `examples/` on the
main branch. The other ten have it inside the page: press Export there to save it. "Simple" means up to ten boxes, with
the boxes of the smaller drawings.

Most signs beside the titles are our own and aren't logos. Four are: the Git logo by Jason Long (CC BY 3.0), Klipper
(GPL-3.0), OpenTripPlanner by Kate Chanba (LGPL-3.0) and evcc (MIT). Most icons in the ten new drawings are from Lucide (ISC).
The fonts are open, under the SIL Open Font License.
