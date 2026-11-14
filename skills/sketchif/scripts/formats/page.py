# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""One HTML file: the drawing in a frame, with its data, its looks and its viewer. It works offline.

The frame is the same for every drawing, and a look only changes how it looks. The page is also
the source. `data_of` takes the JSON out again, so nobody keeps a second file.
"""

import json
import re
from html import escape
from pathlib import Path

from engine.lanes import paint_lanes
from engine.look import full_look, look_for_page, with_moves
from engine.nest import deeper
from engine.paint import paint
from engine.steps import paint_steps

from .drawio import to_drawio
from .mermaid import nodes, to_mermaid

ASSETS = Path(__file__).parents[2] / "assets"
DATA = re.compile(r'<script type="application/json" id="drawing">(.*?)</script>', re.S)
WORN = re.compile(r'<script type="application/json" id="looks">(.*?)</script>', re.S)
SCRIPTS = (
    "rules",
    "words",
    "buttons",
    "controls",
    "shapes",
    "rider",
    "skin",
    "wear",
    "camera",
    "tips",
    "save",
    "film",
    "runs",
    "nest",
    "doors",
    "motion",
    "viewer",
    "inside",
    "timing",
    "paste",
    "keep",
    "card",
    "export",
    "page",
)
# The page draws on this first, and `wear.js` puts the look of the drawing on it before anybody sees
# it. So nothing here is a choice: it's what `wear.js` counts from.
BARE = {
    "day": {"page": "#FFFFFF", "ink": "#000000", "signal": "#000000"},
    "night": {"page": "#FFFFFF", "ink": "#000000", "signal": "#000000"},
    "sign": [["ink", "M0 0h48v48h-48z"]],
    "corner": 12,
    "line": 2,
    "side": "solid",
    "head": 1,
    "colour": "group",
}
PAINT = {"steps": paint_steps, "lanes": paint_lanes}
PLACES = {
    "desk": "On their own screen",
    "room": "Meeting room with a projector",
    "call": "Shared in a video call",
    "wall": "Big screen in a dark room",
    "sun": "On a phone, outside",
    "print": "On paper",
}
READERS = {
    "makers": "People who build it",
    "deciders": "People who decide",
    "new": "People who are new to it",
}


def to_page(drawing, sheet, inside=()):
    """Write the page. `inside` has the sheets of the smaller drawings. The SVG uses the page's
    colours, and the page puts the rest of the look on it, because people can choose another one
    there."""
    first = full_look({**BARE, "icons": drawing.look.get("icons") or {}}, drawing.groups)
    sheets, levels, small = _sheets(drawing, sheet, first), "", {}
    if drawing.inner:
        small = dict(
            zip(drawing.inner, zip(drawing.inner.values(), inside, strict=True), strict=True)
        )
        waiting = "".join(_level(id_, small, first) for id_ in small)
        levels = f'<div id="levels" hidden>{waiting}</div>'
    scripts = "\n".join(
        (ASSETS / f"{name}.js").read_text(encoding="utf-8").strip() for name in SCRIPTS
    )
    return f"""<!doctype html>
<html lang="en" data-time="day">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(drawing.title)}</title>
<style>
{(ASSETS / "viewer.css").read_text(encoding="utf-8")}</style>
</head>
<body>
{_head(drawing)}
{_stage(sheets)}{levels}
{RUN}
<div id="tip" role="tooltip" hidden></div>
{_card(drawing)}
{EXPORT}
<noscript>Turn on JavaScript to press the boxes.</noscript>
<script type="application/json" id="drawing">{_json(drawing.source)}</script>
<script type="application/json" id="looks">{_json(_looks(drawing))}</script>
<script type="application/json" id="as-drawio">{_json(_drawio(drawing, sheet, small))}</script>
<script type="application/json" id="as-mmd">{_json(_mermaid(drawing, drawing.inner))}</script>
<script>
{scripts}
</script>
</body>
</html>
"""


def _sheets(drawing, sheet, look):
    """The map, and the steps and lanes of every run. People see one of them at a time."""
    names = {name: f"var(--{name})" for name in look["day"]}
    sheets = [f'<div data-view="map">{paint(drawing, sheet, look, names)}</div>']
    sheets += [
        f'<div data-view="{view}" data-run="{run.id}" hidden>'
        f"{draw(drawing, run, look, names, f'{view}-{run.id}')}</div>"
        for view, draw in PAINT.items()
        for run in drawing.runs.values()
    ]
    return "".join(sheets)


def _level(id_, small, look):
    """A drawing inside this one. It waits outside of the stage, and its names can't meet others."""
    (drawing, sheet), inner = small[id_], {name: one for name, (one, _) in small.items()}
    below = {name: small[name] for name in deeper(drawing, inner)}
    sheets = _sheets(drawing, sheet, look)
    sheets = re.sub(r'((?: id| for)="|url\(#)', rf"\1{id_}--", sheets)
    sheets = re.sub(
        r'aria-labelledby="(\S+) (\S+)"', rf'aria-labelledby="{id_}--\1 {id_}--\2"', sheets
    )
    kinds = {"as-drawio": _drawio(drawing, sheet, below), "as-mmd": _mermaid(drawing, inner)}
    kept = "".join(
        f'<script type="application/json" data-as="{name}">{_json(value)}</script>'
        for name, value in kinds.items()
    )
    return f'<div data-drawing="{id_}">{sheets}{kept}</div>'


def _looks(drawing):
    """Every look that people can choose, the first one in front."""
    looks = [
        {"id": "#first", "look": look_for_page(drawing.look, drawing.groups)},
        *(
            {"id": id_, "look": look_for_page(with_moves(look, drawing), drawing.groups)}
            for id_, look in drawing.looks.items()
        ),
    ]
    file = re.sub(r"[^\w]+", "-", drawing.title.lower()).strip("-_") or "drawing"
    # `alone`: no part of these looks comes from a default. Before 0.12 there was one.
    return {"file": file, "audience": drawing.audience, "looks": looks, "alone": 1}


def _drawio(drawing, sheet, small):
    """draw.io needs real colours. So each one gets a stand-in, and the page puts the colour of
    the chosen look there: [stand-in, level, kind, name, id]."""
    look, stand = full_look(drawing.look, drawing.groups), {}

    def code(*of):
        return stand.setdefault(of, f"#0{len(stand) + 257:04X}0")

    def own(level, kind, id_):
        return {name: code(level, kind, name, id_) for name in ("edge", "box", "ink")}

    look = {**look, "day": {name: code(None, name) for name in look["day"]}}
    text = to_drawio(drawing, sheet, look, own, small)
    return {"text": text, "stand": [[code, *of] for of, code in stand.items()]}


def _mermaid(drawing, inner):
    """The page adds the colours of the chosen look: [node, level, part] says where each belongs."""
    own = [[node, level, part.id] for node, level, _, part in nodes(drawing, inner)]
    return {"text": to_mermaid(drawing, inner=inner), "own": own}


def _head(drawing):
    views = ""
    if drawing.runs:
        views = "".join(
            f'<button type="button" data-view="{view.lower()}" data-icon="{view.lower()}" '
            f'aria-pressed="false">{view}</button>'
            for view in ("Map", "Steps", "Lanes")
        )
        views = f'<div id="views" role="group" aria-label="View">{views}</div>'
    question = f"<p data-clip>{escape(drawing.question)}</p>" if drawing.question else ""
    return f"""<header id="head">
<svg id="sign" viewBox="0 0 48 48" aria-hidden="true"></svg>
<div class="name"><h1 data-clip>{escape(drawing.title)}</h1>{question}</div>
{views}
<div class="tools">
<div class="field"><input id="find" type="text" autocomplete="off" spellcheck="false" placeholder="Find a part" aria-label="Find a part"></div>
<button type="button" id="light" data-icon="night">Night</button>
{PRESENT if drawing.runs else ""}
<button type="button" id="theme" data-icon="theme" aria-expanded="false" aria-controls="card">Theme</button>
<button type="button" id="export" data-icon="export">Export</button>
</div>
</header>"""


PRESENT = """<button type="button" id="show" data-icon="show">Present</button>"""


def _stage(sheets):
    return f"""<main>
<div id="stage" tabindex="0" aria-label="Drawing. Double-click a box to go close, and the empty paper to see everything. Plus, minus and 0 do it too.">{sheets}</div>
<nav id="trail" aria-label="Where you are" hidden></nav>
<aside id="panel" aria-live="polite" aria-label="Facts"></aside>
<svg id="small" aria-hidden="true"></svg>
<details id="signs" open><summary data-icon="info">Signs</summary><ul></ul></details>
<div id="zoom" role="group" aria-label="Zoom">
<button type="button" id="out" aria-label="Zoom out" data-hint="Zoom out (−)" data-icon="less"></button>
<output id="much" aria-label="Zoom">100%</output>
<button type="button" id="in" aria-label="Zoom in" data-hint="Zoom in (+)" data-icon="more"></button>
<button type="button" id="fit" data-hint="See everything (0)" data-icon="fit">Fit</button>
</div>
<button type="button" id="again-follow" data-icon="aim" hidden>Follow the run again</button>
<form id="pen" hidden><label for="new-time"></label>
<div class="row"><input id="new-time" type="text" autocomplete="off" spellcheck="false" aria-describedby="pen-why"><button class="main" data-icon="save">Save</button></div>
<p id="pen-why" aria-live="polite"></p></form>
<div id="into" role="dialog" aria-labelledby="into-t" hidden></div>
</main>"""


RUN = """<section id="run" aria-label="Run" hidden>
<div class="line-one">
<button type="button" id="play" class="main" data-icon="play">Run</button>
<button type="button" id="stop" data-hint="Stop the run and show everything" data-icon="stop" disabled>Stop</button>
<button type="button" id="back" data-hint="Step back" data-icon="back">Back</button>
<button type="button" id="next" data-hint="Next step" data-icon="next">Next</button>
<span id="nth"></span>
<div class="saying"><p id="say" aria-live="polite" data-clip></p></div>
<div id="turns" role="group" aria-label="Ways that go at the same time" hidden><button type="button" data-turns="together" data-icon="together" data-hint="Show them at the same time">At once</button><button type="button" data-turns="alone" data-icon="alone" data-hint="Show one way after the other">One by one</button></div>
<select id="runs"></select>
<select id="dive"><option value="ask">Ask me each time</option><option value="always">Always go inside</option><option value="pass">Always pass by</option><option value="manual" data-more="Asks once for each box and remembers">Manual</option><option value="reset" hidden>Reset every box</option></select>
<details id="timing"><summary data-icon="clock">Timing</summary><div class="menu">
<div id="kinds" role="group" aria-label="Timing"><button type="button" data-kind="real" data-icon="clock">Real time</button><button type="button" data-kind="motion" data-icon="motion">Motion time</button></div>
<p><span id="kind-why"></span> Press a time to change it.</p>
<div class="for-motion"><div id="speeds" role="group" aria-label="Speed"><button type="button" data-speed="slow" data-icon="slow">Slow</button><button type="button" data-speed="medium" data-icon="medium">Medium</button><button type="button" data-speed="fast" data-icon="fast">Fast</button><button type="button" data-speed="faster" data-icon="faster">Faster</button><button type="button" data-speed="fastest" data-icon="fastest">Fastest</button><button type="button" data-speed="manual" data-icon="pencil">Manual</button></div>
<p id="speed-why" aria-live="polite"></p></div>
<div class="for-motion for-manual"><label for="whole">Whole run, in seconds</label><input type="number" id="whole" min="1" max="3600" step="1"></div>
<label class="tick"><input type="checkbox" id="again"> Repeat</label>
<label class="tick"><input type="checkbox" id="follow" checked> The view follows the run</label>
<span id="longer"></span>
<button type="button" id="put-back" data-icon="undo" hidden>Put all times back</button></div></details>
<button type="button" id="leave" data-icon="leave" hidden>Leave</button>
</div>
<p id="real" data-clip></p>
</section>"""


def _card(drawing):
    def options(names, chosen):
        return "".join(
            f'<option value="{value}"{" selected" if value == chosen else ""}>{name}</option>'
            for value, name in names.items()
        )

    return f"""<dialog id="card" class="side" aria-labelledby="card-t">
<form method="dialog"><h2 id="card-t" tabindex="-1" autofocus>Theme</h2><button class="x" data-icon="close">Close</button></form>
<div class="pair">
<div><label for="who">Who sees it?</label><select id="who">{options(READERS, drawing.audience["who"])}</select></div>
<div><label for="where">Where do they see it?</label><select id="where">{options(PLACES, drawing.audience["where"])}</select></div>
</div>
<p id="place-why" class="soft"></p>
<h3>Themes</h3>
<div id="themes" role="group" aria-label="Theme"></div>
<button type="button" id="own-back" data-icon="undo" hidden>Put this theme back</button>
<fieldset><legend>Light</legend>
<label class="tick"><input type="radio" name="light" value="day"> Day</label>
<label class="tick"><input type="radio" name="light" value="night"> Night</label></fieldset>
<h3>Colours</h3>
<div class="pair"><div id="mix"><label for="palette">All colours of</label><select id="palette"></select></div></div>
<div id="inks" role="group" aria-label="Colours"></div>
<p id="inks-why" class="soft" role="status"></p>
<h3>Icons</h3>
<div class="pair"><div><label for="stand">Where they stand</label><select id="stand"></select></div></div>
<fieldset id="logos" hidden><legend>Style</legend>
<label class="tick"><input type="radio" name="logos" value="real"> Real ones</label>
<label class="tick"><input type="radio" name="logos" value="none"> One style</label></fieldset>
<h3>Running icon</h3>
<p class="soft">It moves on the arrows during a run. The line goes through its middle.</p>
<div id="riders" role="group" aria-label="Running icon"></div>
<label class="tick" id="rider-turns" hidden><input type="checkbox"> It turns with the arrow</label>
<div id="rider-own"></div>
<h3>Ask for a new one</h3>
<label for="context" class="soft">What is it for? One sentence is enough. You get the words for your AI, and sketchif makes the theme.</label>
<textarea id="context" rows="2" maxlength="400" placeholder="The help desk of a flower market. Sellers see it at 4 in the morning."></textarea>
<div class="row"><button type="button" id="make" data-icon="pencil">Write the request</button></div>
<p id="made" role="status"></p>
<div id="ask" hidden><p id="ask-text"></p><button type="button" id="ask-copy" class="main" data-icon="copy">Copy</button></div>
<h3>What the page checks</h3>
<ul id="checks"></ul>
<button type="button" id="data-open" data-icon="data">See its data</button>
</dialog>
<dialog id="look-data" class="side" aria-labelledby="look-data-t">
<form method="dialog"><h2 id="look-data-t">This is the whole theme</h2><button class="x" data-icon="close">Close</button></form>
<label for="json" class="soft">Change something, for example corner or a colour, and watch the page. Export saves it.</label>
<textarea id="json" spellcheck="false" rows="16"></textarea>
<ul id="wrong" aria-live="polite"></ul>
<div class="row"><button type="button" id="undo" data-icon="undo">Undo my changes</button></div>
</dialog>"""


EXPORT = """<dialog id="exporter" aria-labelledby="exporter-t">
<form method="dialog"><h2 id="exporter-t">Export the drawing</h2><button class="x" data-icon="close">Close</button></form>
<div class="two">
<figure><img id="look-first" alt="Preview of the picture"><canvas id="film-now" hidden></canvas><video id="film-done" muted loop playsinline hidden></video><div id="reel" hidden><i></i></div><figcaption id="look-size"></figcaption></figure>
<div class="files">
<fieldset><legend>What</legend>
<label class="tick"><input type="radio" name="what" value="all" checked> The whole drawing</label>
<label class="tick"><input type="radio" name="what" value="screen"> What I see now</label></fieldset>
<fieldset><legend>Colours</legend><div class="ticks">
<label class="tick"><input type="radio" name="when" value="day"> Day</label>
<label class="tick"><input type="radio" name="when" value="night"> Night</label></div></fieldset>
<section><h3>As a picture</h3>
<div class="row"><button type="button" class="main" data-save="png" data-icon="picture">PNG</button><button type="button" data-save="svg" data-icon="vector">SVG</button></div></section>
<section id="as-video"><h3>As a video</h3>
<div class="ticks" role="radiogroup" aria-label="Shape of the video">
<label class="tick"><input type="radio" name="shape" value="wide" checked> Wide</label>
<label class="tick"><input type="radio" name="shape" value="square"> Square</label>
<label class="tick"><input type="radio" name="shape" value="tall"> Tall</label></div>
<label class="tick"><input type="checkbox" id="film-follow" checked> The view follows the run</label>
<p id="film-inside" hidden></p>
<div class="row"><button type="button" id="film" data-icon="video">Make the video</button></div></section>
<section><h3>For draw.io and Mermaid</h3>
<p>Boxes and arrows that you can change there, in your colours and without icons.<span id="levels-too" hidden> The smaller drawings go along.</span></p>
<div class="row"><button type="button" data-save="drawio" data-icon="chart">draw.io</button><button type="button" data-save="mmd" data-icon="route">Mermaid</button></div></section>
</div>
<section class="keep"><h3>Theme and data</h3>
<p>To go on later. The theme is only the look. The data is the whole drawing, with your times, icons and settings.</p>
<div class="row"><button type="button" data-save="look" data-icon="theme">The theme</button><button type="button" data-save="json" data-icon="data">The data</button></div></section>
</div>
<p id="saved" role="status"></p>
</dialog>"""


def data_of(page):
    """The JSON text inside a page, or None when this isn't one of our pages."""
    found = DATA.search(page)
    if not found:
        return None
    try:
        data = json.loads(found[1])
        seen = json.loads(WORN.search(page)[1])
        worn = {one["id"]: one["look"] for one in seen["looks"]}
    except (ValueError, TypeError, KeyError):
        return found[1]  # `parse` says what is wrong, and very old pages have no list of looks
    if not isinstance(data, dict) or "alone" in seen:
        return found[1]
    data["look"] = _as_seen(data.get("look"), worn.get("#first"))
    for id_, look in (data.get("looks") or {}).items():
        data["looks"][id_] = _as_seen(look, worn.get(id_))
    return json.dumps(data, ensure_ascii=False)


def _as_seen(look, worn):
    """A page from before 0.12 may leave parts of its look out, or all of it. What people saw there
    stands in the list of looks, so nothing changes when the page is drawn again."""
    if not isinstance(worn, dict):
        return look
    own = {name: look[name] for name in ("icons", "fonts") if (look or {}).get(name)}
    first = {"side": "solid", "head": 1}  # what every look had in 0.6, before it could choose
    seen = {name: value for name, value in worn.items() if value not in (None, "", [])}
    return {**first, **seen, **own}


def _json(value):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
