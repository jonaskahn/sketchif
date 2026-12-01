# sketchif site

The page and the docs of [sketchif](https://github.com/jonaskahn/sketchif), served by GitHub Pages from this branch.
Plain HTML, CSS and JavaScript. No build step, and nothing is loaded from another server.

```text
index.html           the first page, with the 40 drawings
docs/                how to start, what you can ask, looks, installing
live/                finished sketchif pages that run in the browser
assets/css/site.css  one stylesheet, light and dark
assets/js/           theme.js and site.js
assets/img/          the logo, the drawings in two sizes, and the ten looks of the first one
assets/fonts/        two open fonts with their licences
```

To see it on your computer: `python3 -m http.server -d .` and open http://localhost:8000.

To publish: Settings, Pages, Deploy from a branch, `gh-pages`, folder `/ (root)`.

The drawings show real open-source projects, made from their own docs. The logos of Angular, Git, Kubernetes and
.NET are unchanged files from their owners, under the licences that stand in each picture. All other title signs are
our own and aren't logos.
