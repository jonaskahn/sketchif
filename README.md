# sketchif site

The page and the docs of [sketchif](https://github.com/jonaskahn/sketchif), served by GitHub Pages from this branch.
Plain HTML, CSS and JavaScript. Nothing is loaded from another server.

```text
index.html           the first page: thirteen drawings on one line, and each one runs
showcase.html        twenty drawings as cards, with two filters: the subject, and how deep it goes
404.html             for the addresses of earlier drawings
docs/                how to start, what you can ask, looks, installing
live/                the twenty drawings as finished sketchif pages, and two examples that the docs use
assets/css/site.css  one stylesheet, light and dark
assets/js/           theme.js and site.js, which draws the line
assets/img/          the logo and the pictures of the drawings
assets/fonts/        open fonts with their licences
stamp.py             writes the version of each style and script file into the links
```

To see it on your computer: `python3 -m http.server -d .` and open http://localhost:8000.

After a change in `assets/css` or `assets/js`, run `python3 stamp.py`. Browsers keep old files for a while, and new HTML with an
old stylesheet looks broken. With a new mark in the link, they take the new file at once.

To publish: Settings, Pages, Deploy from a branch, `gh-pages`, folder `/ (root)`.

Ten drawings show open-source projects, five show cases from a bank, and five are mindmaps of ways to work. Each fact names the page
that it comes from. The data is inside each page: press Export there to save it. "Levels" says how many times you can go into a box:
none, one or two in most of them, and four in Chromium.
`live/jitsi.html` and `live/jellyfin.html` are made from `examples/` on the main branch, and its docs link to them.

To make a drawing again with a newer sketchif, take its data and its places out of the page: `sketchif.py make live/kafka.html`.

The signs beside the titles are our own and aren't logos. All icons are from Lucide (ISC), and its notice is inside each page.
The fonts are open, under the SIL Open Font License.
