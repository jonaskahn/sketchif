# sketchif

A drawing that you can run. Press a part for its facts, follow what the system does, and
switch a part off to see what still works. The name is **sketch** plus **what if**.

It's an Agent Skill: you ask in your own words, the AI writes small JSON, and a script
draws and checks the page.

## Try it

Open [examples/shop.html](examples/shop.html) in a browser. Press **Card company**, then
**What if this stops?**

```sh
python3 skills/sketchif/scripts/sketchif.py make examples/shop.json -o shop.html
python3 skills/sketchif/scripts/sketchif.py without shop.html pay
python3 skills/sketchif/scripts/sketchif.py change shop.html '{"parts":{"queue":{"facts":{"Owner":["Mail team","you said"]}}}}'
python3 skills/sketchif/scripts/sketchif.py export shop.html drawio
```

It needs Python 3.10 or newer. There is nothing to install.

## What you get

- One HTML file that works offline, by day and by night, with a mouse or a keyboard.
- SVG, PNG, draw.io and Mermaid from the same data.
- Updates that keep every box in its place.
- "Not known" where nobody knows, never a guess.

## Read more

- [The idea](docs/idea.md)
- [Milestones, with every industry](docs/milestones.md)
- [The data](skills/sketchif/references/data.md)
- [Looks and icons](skills/sketchif/references/look.md)

## Tests

```sh
python3 -m unittest discover -s workshop/tests -t workshop
node --test workshop/tests/viewer.test.js
cd workshop && SYSTEMS=24:200 python3 -m unittest tests.test_drawing
```

## Licence

GPL-3.0-only. See [LICENSE](LICENSE). Each page that you make contains the viewer, and
the viewer is under this licence too. Your own data and words stay yours.
