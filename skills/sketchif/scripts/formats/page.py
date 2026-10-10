# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""One HTML file: the finished drawing, its data and a small viewer. It works offline.

The page is also the source. `data_of` takes the JSON out again, so nobody keeps a second file.
"""

import json
import re
from html import escape
from pathlib import Path

from engine.fonts import faces
from engine.lanes import paint_lanes
from engine.paint import paint
from engine.steps import paint_steps

from .drawio import to_drawio
from .mermaid import to_mermaid

ASSETS = Path(__file__).parents[2] / "assets"
DATA = re.compile(r'<script type="application/json" id="drawing">(.*?)</script>', re.S)
VIEWS = (("map", "Map"), ("steps", "Steps"), ("lanes", "Lanes"))
PAINT = {"steps": paint_steps, "lanes": paint_lanes}
SAVES = (
    ("png", "PNG picture"),
    ("svg", "SVG picture"),
    ("drawio", "draw.io file"),
    ("mmd", "Mermaid text"),
    ("json", "The data"),
)


def to_page(drawing, sheet, look):
    """Write the page. The SVG inside it uses the page's colours, so day and night both work."""
    names = {name: f"var(--{name})" for name in look["day"]}
    # A pattern can't take its colour from the page, and the page has the fonts once for all.
    plain = {**look, "paper": None, "fonts": {}}
    svg = paint(drawing, sheet, plain, names)
    saves = "".join(
        f'<button type="button" data-save="{kind}">{text}</button>' for kind, text in SAVES
    )
    sheets, views = [f'<div data-view="map">{svg}</div>'], ""
    if drawing.runs:
        sheets += [
            _run_sheet(view, drawing, run, plain, names)
            for view in PAINT
            for run in drawing.runs.values()
        ]
        views = "".join(
            f'<button type="button" data-view="{view}" aria-pressed="{str(view == "map").lower()}">{name}</button>'
            for view, name in VIEWS
        )
        views = f'<div id="views" role="group" aria-label="View">{views}</div>'
    question = f"<p>{escape(drawing.question)}</p>" if drawing.question else ""
    return f"""<!doctype html>
<html lang="en" data-time="day">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(drawing.title)}</title>
<style>
{_colours(look)}
{(ASSETS / "viewer.css").read_text(encoding="utf-8")}</style>
</head>
<body>
<header>
<div><h1>{escape(drawing.title)}</h1>{question}</div>
<div class="tools">
{views}
<input id="find" type="search" list="names" placeholder="Find a part" aria-label="Find a part"><datalist id="names"></datalist>
<button type="button" id="size" aria-pressed="false">Bigger</button>
<button type="button" id="light">Night</button>
<details><summary>Save</summary><div class="menu">{saves}</div></details>
</div>
</header>
<main>
<div id="stage">{"".join(sheets)}</div>
<aside id="panel" aria-live="polite"><noscript>Turn on JavaScript to press the boxes.</noscript></aside>
</main>
<section id="run" aria-label="Run" hidden>
<div class="line-one">
<button type="button" id="play" class="main">Run</button>
<button type="button" id="back" aria-label="Step back">Back</button>
<button type="button" id="next" aria-label="Next step">Next</button>
<select id="runs" aria-label="What to run"></select>
<label>Whole run <input type="number" id="whole" min="1" max="3600" step="1"> seconds</label>
<label>This step <input type="number" id="one" min="1" max="3600" step="0.5"> seconds</label>
<label><input type="checkbox" id="again"> Repeat</label>
</div>
<p id="say" aria-live="polite"></p>
<div id="strip"></div>
<div class="line-three"><span id="real"></span><span id="longer"></span></div>
</section>
<script type="application/json" id="drawing">{_json(drawing.source)}</script>
<script type="application/json" id="as-drawio">{_json(to_drawio(drawing, sheet, look))}</script>
<script type="application/json" id="as-mmd">{_json(to_mermaid(drawing))}</script>
<script>
{(ASSETS / "viewer.js").read_text(encoding="utf-8")}</script>
</body>
</html>
"""


def _run_sheet(view, drawing, run, look, names):
    """One run in another view. The page shows it when people switch to that view."""
    svg = PAINT[view](drawing, run, look, names, f"{view}-{run.id}")
    wide = re.search(r'width="(\d+)"', svg)[1]
    return f'<div data-view="{view}" data-run="{run.id}" style="--wide:{wide}px" hidden>{svg}</div>'


def data_of(page):
    """The JSON text inside a page, or None when this isn't one of our pages."""
    found = DATA.search(page)
    return found and found[1]


def _json(value):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def _colours(look):
    def block(time):
        return "".join(f"--{name}:{value};" for name, value in look[time].items())

    return (
        f"{faces(look)}:root{{{block('day')}--font:{look['font']['text']};--round:{look['corner']}px;color-scheme:light}}\n"
        f":root[data-time=night]{{{block('night')}color-scheme:dark}}"
    )
