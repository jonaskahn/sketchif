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

from engine.look import OF_THE_DRAWING, full_look, look_for_page, with_moves
from engine.model import AUDIENCE, DrawingError
from engine.paint import paint
from engine.rules import RULES
from engine.views import VIEWS, several, things, views_of
from engine.words import ENGLISH, in_its_words, is_rtl, language, say, words_of

from .scene import scenes

ASSETS = Path(__file__).parents[2] / "assets"
DATA = re.compile(r'<script type="application/json" id="drawing">(.*?)</script>', re.S)
EDITS = re.compile(r'<script type="application/json" id="edits">(.*?)</script>', re.S)
WORN = re.compile(r'<script type="application/json" id="looks">(.*?)</script>', re.S)
SCRIPTS = (
    "rules",
    "words",
    "lines",
    "mirror",
    "buttons",
    "controls",
    "shapes",
    "rider",
    "skin",
    "views",
    "causes",
    "wear",
    "plan",
    "camera",
    "tips",
    "save",
    "others",
    "film",
    "runs",
    "flow",
    "change",
    "nest",
    "doors",
    "motion",
    "viewer",
    "around",
    "inside",
    "list",
    "timing",
    "paste",
    "keep",
    "card",
    "credits",
    "export",
    "page",
)
# The editor draws every view again in the page, so it needs the page's own copy of the drawing code.
# They stand behind the file that they are named with, and `"edit": false` leaves all of them out.
EDITOR = {
    "nest": ("text", "counts"),
    "doors": (
        *("model", "place", "route", "label", "tree", "sheet", "paint", "steps", "lanes"),
        *("weave", "process"),
    ),
    "motion": ("scene", "redraw", "guard", "gaps", "acts"),
    "export": ("edit", "keys", "editcard", "rail", "hands"),
}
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


@in_its_words
def to_page(drawing, sheet, inside=()):
    """Write the page. `inside` has the sheets of the smaller drawings. The SVG uses the page's
    colours, and the page puts the rest of the look on it, because people can choose another one
    there."""
    edit = may_edit(drawing)
    first = full_look({**BARE, "icons": drawing.look.get("icons") or {}}, drawing.groups)
    sheets, levels = _sheets(drawing, sheet, first), ""
    if drawing.inner:
        small = zip(drawing.inner.items(), inside, strict=True)
        waiting = "".join(_level(id_, one, its, first) for (id_, one), its in small)
        levels = f'<div id="levels" hidden>{waiting}</div>'
    names = [one for name in SCRIPTS for one in (name, *(EDITOR.get(name, ()) if edit else ()))]
    scripts = "\n".join(_script(name) for name in names)
    styles = ("viewer", "edit") if edit else ("viewer",)
    css = "".join((ASSETS / f"{name}.css").read_text(encoding="utf-8") for name in styles)
    return f"""<!doctype html>
<html lang="{language()}"{' dir="rtl"' if is_rtl() else ""} data-time="day">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(drawing.title)}</title>
<style>
{css}</style>
</head>
<body>
{_head(drawing)}
{_stage(sheets)}{levels}
{_bar()}
{_parts()}
<div id="tip" role="tooltip" hidden></div>
{_card(drawing)}
{_exporter()}{'<section id="editor" hidden></section>' if edit else ""}
<noscript>{say("no_script")}</noscript>
<script type="application/json" id="drawing">{_json(drawing.source)}</script>
<script type="application/json" id="looks">{_json(_looks(drawing))}</script>
<script type="application/json" id="scenes">{_json(_scenes(drawing, sheet, inside))}</script>
<script>
{scripts}
</script>
</body>
</html>
"""


def may_edit(drawing):
    return drawing.source.get("edit", True) is not False


def _script(name):
    """One file of the page's code. In another language, its words stand in the place of the English
    ones, so a page never carries two languages."""
    text = (ASSETS / f"{name}.js").read_text(encoding="utf-8").strip()
    own = {"rules": {**RULES, "says": {}}, "words": words_of(language())}.get(name)
    if language() == ENGLISH or not own:
        return text
    start, end = text.index("\n{") + 1, text.index("\n};") + 2
    return text[:start] + _json(own) + text[end:]


def _sheets(drawing, sheet, look):
    """The map, and the steps and lanes of every run. People see one of them at a time."""
    names = {name: f"var(--{name})" for name in look["day"]}
    sheets = [f'<div data-view="map">{paint(drawing, sheet, look, names)}</div>']
    sheets += [
        f'<div data-view="{view}" {_which(own, id_, one)} hidden>'
        f"{own.paint(drawing, one, look, names, f'{view}-{id_}')}</div>"
        for view, own in VIEWS.items()
        for id_, one in things(drawing, view).items()
    ]
    return "".join(sheets)


def _which(view, id_, one):
    if view.table == "runs":
        return f'data-run="{escape(id_)}"'
    return f'data-item="{escape(id_)}" data-name="{escape(one.name)}"'


def _level(id_, drawing, sheet, look):
    """A drawing inside this one. It waits outside of the stage, and its names can't meet others."""
    sheets = _sheets(drawing, sheet, look)
    sheets = re.sub(r'((?: id| for)="|url\(#)', rf"\1{id_}--", sheets)
    sheets = re.sub(
        r'aria-labelledby="(\S+) (\S+)"', rf'aria-labelledby="{id_}--\1 {id_}--\2"', sheets
    )
    return f'<div data-drawing="{id_}">{sheets}</div>'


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


def _scenes(drawing, sheet, inside):
    """What each map shows, for the files that the page writes itself: {id, or "": scene}."""
    return {id_ or "": its for id_, (_, its) in scenes(drawing, sheet, inside).items()}


def _head(drawing):
    views, edit = "", may_edit(drawing)
    # After an edit, a drawing can have its first run. So its buttons are there, and wait.
    if there := views_of(drawing) or edit:
        there = VIEWS if edit else there
        views = "".join(
            f'<button type="button" data-view="{view}" data-icon="{view}" '
            f'aria-pressed="false">{say(f"view_{view}")}</button>'
            for view in ("map", *there)
        )
        views = f'<div id="views" role="group" aria-label="{say("view")}">{views}</div>'
        views += '<select id="items"></select>' if edit or several(drawing) else ""
    question = f"<p data-clip>{escape(drawing.question)}</p>" if drawing.question else ""
    return f"""<header id="head">
<div class="first">
<button type="button" id="list" data-icon="list" data-opens="parts" data-hint="{say("find")} (/)" aria-expanded="false" aria-controls="parts">{say("parts")}</button>
<svg id="sign" viewBox="0 0 48 48" aria-hidden="true"></svg>
<button type="button" id="way" data-icon="route" aria-expanded="false" aria-controls="trail" hidden></button>
<div class="name"><h1 data-clip>{escape(drawing.title)}</h1>{question}</div>
</div>
<div class="mid">{views}</div>
<div class="tools">
{_present(not drawing.runs) if drawing.runs or edit else ""}
<button type="button" id="theme" data-icon="theme" data-hint="{say("theme")}" aria-expanded="false" aria-controls="card">{say("theme")}</button>
<button type="button" id="export" data-icon="export" data-hint="{say("export")}">{say("export")}</button>
{f'<button type="button" id="edit" data-icon="pencil">{say("edit")}</button>' if edit else ""}
</div>
</header>"""


def _present(hidden):
    wait = " hidden" if hidden else ""
    return f'<button type="button" id="show" data-icon="show" data-hint="{say("present")}"{wait}>{say("present")}</button>'


def _stage(sheets):
    return f"""<main>
<div id="stage" tabindex="0" aria-label="{say("stage")}">{sheets}</div>
<nav id="trail" aria-label="{say("where_now")}" hidden></nav>
<aside id="panel" aria-live="polite" aria-label="{say("facts")}"{_unread()}></aside>
<svg id="small" aria-hidden="true"></svg>
<details id="signs" open><summary data-icon="info">{say("signs")}</summary><ul></ul></details>
<div id="zoom" role="group" aria-label="{say("zoom")}">
<button type="button" id="light" data-icon="night">{say("night")}</button>
<button type="button" id="out" aria-label="{say("zoom_out")}" data-hint="{say("zoom_out_key")}" data-icon="less"></button>
<output id="much" aria-label="{say("zoom")}">{say("zoom_now", n=100)}</output>
<button type="button" id="in" aria-label="{say("zoom_in")}" data-hint="{say("zoom_in_key")}" data-icon="more"></button>
<button type="button" id="fit" data-hint="{say("fit_key")}" aria-label="{say("fit")}" data-icon="fit"></button>
</div>
<button type="button" id="again-follow" data-icon="aim" hidden>{say("follow_again")}</button>
<form id="pen" hidden><label for="new-time"></label>
<div class="row"><input id="new-time" type="text" autocomplete="off" spellcheck="false" aria-describedby="pen-why"><button class="main" data-icon="save">{say("save")}</button></div>
<p id="pen-why" aria-live="polite"></p></form>
<div id="into" role="dialog" aria-labelledby="into-t" hidden></div>
</main>"""


def _unread():
    """The panel says at its end when nobody who grew up with the language has read its words."""
    return "" if words_of(language())["read"] else f' data-note="{say("unread")}"'


def _bar():
    return f"""<section id="run" aria-label="{say("run")}" hidden>
<div class="line-one">
<button type="button" id="play" class="main" data-icon="play">{say("run")}</button>
<select id="runs"></select>
<button type="button" id="back" data-hint="{say("back_why")}" data-icon="back">{say("back")}</button>
<button type="button" id="next" data-hint="{say("next_why")}" data-icon="next">{say("next")}</button>
<button type="button" id="stop" data-hint="{say("stop_why")}" data-icon="stop" disabled>{say("stop")}</button>
</div>
<div class="caption"><div class="saying"><p id="say" aria-live="polite" data-clip></p><p id="real" data-clip></p></div>
<div class="choices"><div id="turns" role="group" aria-label="{say("turns")}" hidden><button type="button" data-turns="together" data-icon="together" data-hint="{say("at_once_why")}">{say("at_once")}</button><button type="button" data-turns="alone" data-icon="alone" data-hint="{say("by_one_why")}">{say("by_one")}</button></div>
<select id="dive"><option value="ask">{say("dive_ask")}</option><option value="always">{say("dive_always")}</option><option value="pass">{say("dive_pass")}</option><option value="manual" data-more="{say("dive_manual_why")}">{say("manual")}</option><option value="reset" hidden>{say("dive_all_back")}</option></select></div></div>
<div class="ends">
<details id="timing"><summary data-icon="clock">{say("timing")}</summary><div class="menu">
<div id="kinds" role="group" aria-label="{say("timing")}"><button type="button" data-kind="real" data-icon="clock">{say("real_time")}</button><button type="button" data-kind="motion" data-icon="motion">{say("motion_time")}</button></div>
<p><span id="kind-why"></span> {say("press_time")}</p>
<div class="for-motion"><div id="speeds" role="group" aria-label="{say("speed")}"><button type="button" data-speed="slow" data-icon="slow">{say("sp_slow")}</button><button type="button" data-speed="medium" data-icon="medium">{say("sp_medium")}</button><button type="button" data-speed="fast" data-icon="fast">{say("sp_fast")}</button><button type="button" data-speed="faster" data-icon="faster">{say("sp_faster")}</button><button type="button" data-speed="fastest" data-icon="fastest">{say("sp_fastest")}</button><button type="button" data-speed="manual" data-icon="pencil">{say("manual")}</button></div>
<p id="speed-why" aria-live="polite"></p></div>
<div class="for-motion for-manual"><label for="whole">{say("whole")}</label><input type="number" id="whole" min="1" max="3600" step="1"></div>
<label class="tick"><input type="checkbox" id="again"> {say("repeat")}</label>
<label class="tick"><input type="checkbox" id="follow" checked> {say("follows")}</label>
<span id="longer"></span>
<button type="button" id="put-back" data-icon="undo" hidden>{say("times_back")}</button></div></details>
<button type="button" id="leave" data-icon="leave" hidden>{say("leave")}</button>
</div>
</section>"""


def _parts():
    """Every part in one list. It opens beside the drawing."""
    return f"""<aside id="parts" aria-label="{say("parts")}" hidden>
<div class="parts-top"><input id="find" type="text" autocomplete="off" spellcheck="false" placeholder="{say("find")}" aria-label="{say("find")}"><button type="button" class="x" data-icon="close" aria-label="{say("close")}"></button></div>
<div id="parts-list"></div>
</aside>"""


def _card(drawing):
    def options(name):
        return "".join(
            f'<option value="{value}"{" selected" if value == drawing.audience[name] else ""}>'
            f"{say(f'{name}_{value}')}</option>"
            for value in AUDIENCE[name]
        )

    shapes = '<div id="shapes"></div>' if may_edit(drawing) else ""
    return f"""<dialog id="card" class="side" aria-labelledby="card-t">
<form method="dialog"><h2 id="card-t" tabindex="-1" autofocus>{say("theme")}</h2><button class="x" data-icon="close">{say("close")}</button></form>
<div class="pair">
<div><label for="who">{say("who")}</label><select id="who">{options("who")}</select></div>
<div><label for="where">{say("where")}</label><select id="where">{options("where")}</select></div>
</div>
<p id="place-why" class="soft"></p>
<h3>{say("themes")}</h3>
<div id="themes" role="group" aria-label="{say("theme")}"></div>
<button type="button" id="own-back" data-icon="undo" hidden>{say("theme_back")}</button>
<fieldset><legend>{say("light")}</legend>
<label class="tick"><input type="radio" name="light" value="day"> {say("day")}</label>
<label class="tick"><input type="radio" name="light" value="night"> {say("night")}</label></fieldset>
<h3>{say("colours")}</h3>
<div class="pair"><div id="mix"><label for="palette">{say("mix_of")}</label><select id="palette"></select></div></div>
<div id="inks" role="group" aria-label="{say("colours")}"></div>
<p id="inks-why" class="soft" role="status"></p>
{shapes}
<h3>{say("icons")}</h3>
<div class="pair"><div><label for="stand">{say("stand")}</label><select id="stand"></select></div></div>
<fieldset id="logos" hidden><legend>{say("style")}</legend>
<label class="tick"><input type="radio" name="logos" value="real"> {say("real_ones")}</label>
<label class="tick"><input type="radio" name="logos" value="none"> {say("one_style")}</label></fieldset>
<h3>{say("rider")}</h3>
<p class="soft">{say("rider_why")}</p>
<div id="riders" role="group" aria-label="{say("rider")}"></div>
<label class="tick" id="rider-turns" hidden><input type="checkbox"> {say("rider_turns")}</label>
<div id="rider-own"></div>
<h3>{say("ask_new")}</h3>
<label for="context" class="soft">{say("ask_what")}</label>
<textarea id="context" rows="2" maxlength="400" placeholder="{say("ask_like")}"></textarea>
<div class="row"><button type="button" id="make" data-icon="pencil">{say("ask_write")}</button></div>
<p id="made" role="status"></p>
<div id="ask" hidden><p id="ask-text"></p><button type="button" id="ask-copy" class="main" data-icon="copy">{say("copy")}</button></div>
<h3>{say("checks")}</h3>
<ul id="checks"></ul>
<button type="button" id="data-open" data-icon="data">{say("data_see")}</button>
</dialog>
<dialog id="look-data" class="side" aria-labelledby="look-data-t">
<form method="dialog"><h2 id="look-data-t">{say("data_whole")}</h2><button class="x" data-icon="close">{say("close")}</button></form>
<label for="json" class="soft">{say("data_try")}</label>
<textarea id="json" spellcheck="false" rows="16"></textarea>
<ul id="wrong" aria-live="polite"></ul>
<div class="row"><button type="button" id="undo" data-icon="undo">{say("undo")}</button></div>
</dialog>"""


def _exporter():
    return f"""<dialog id="exporter" aria-labelledby="exporter-t">
<form method="dialog"><h2 id="exporter-t">{say("x_title")}</h2><button class="x" data-icon="close">{say("close")}</button></form>
<div class="two">
<figure><img id="look-first" alt="{say("x_preview")}"><canvas id="film-now" hidden></canvas><video id="film-done" muted loop playsinline hidden></video><div id="reel" hidden><i></i></div><figcaption id="look-size"></figcaption></figure>
<div class="files">
<fieldset><legend>{say("x_what")}</legend>
<label class="tick"><input type="radio" name="what" value="all" checked> {say("x_all")}</label>
<label class="tick"><input type="radio" name="what" value="screen"> {say("x_seen")}</label></fieldset>
<fieldset><legend>{say("colours")}</legend><div class="ticks">
<label class="tick"><input type="radio" name="when" value="day"> {say("day")}</label>
<label class="tick"><input type="radio" name="when" value="night"> {say("night")}</label></div></fieldset>
<section><h3>{say("x_picture")}</h3>
<div class="row"><button type="button" class="main" data-save="png" data-icon="picture">PNG</button><button type="button" data-save="svg" data-icon="vector">SVG</button></div></section>
<section id="as-video"><h3>{say("x_video")}</h3>
<div class="ticks" role="radiogroup" aria-label="{say("x_shape")}">
<label class="tick"><input type="radio" name="shape" value="wide" checked> {say("x_wide")}</label>
<label class="tick"><input type="radio" name="shape" value="square"> {say("x_square")}</label>
<label class="tick"><input type="radio" name="shape" value="tall"> {say("x_tall")}</label></div>
<label class="tick"><input type="checkbox" id="film-follow" checked> {say("follows")}</label>
<p id="film-inside" hidden></p>
<div class="row"><button type="button" id="film" data-icon="video">{say("film")}</button></div></section>
<section><h3>{say("x_other")}</h3>
<p>{say("x_other_why")}<span id="levels-too" hidden> {say("x_levels")}</span></p>
<div class="row"><button type="button" data-save="drawio" data-icon="chart">draw.io</button><button type="button" data-save="excalidraw" data-icon="pencil">Excalidraw</button><button type="button" data-save="mmd" data-icon="route">Mermaid</button></div></section>
</div>
<section class="keep"><h3>{say("x_keep")}</h3>
<p>{say("x_keep_why")}</p>
<div class="row"><button type="button" data-save="look" data-icon="theme">{say("x_theme")}</button><button type="button" data-save="json" data-icon="data">{say("x_data")}</button></div></section>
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


def edits_of(page):
    """What people changed on a page since the script drew it: {"patch": …, "was": …}, where `was` is
    the way back. None when nobody did. The data of the page has the changes already."""
    found = EDITS.search(page)
    if not found:
        return None
    try:
        edits = json.loads(found[1])
        if all(isinstance(edits[name], dict) for name in ("patch", "was")):
            return edits
    except (ValueError, TypeError, KeyError):
        pass
    raise DrawingError(["The list of changes in this page is broken, so nobody knows what is new."])


def _as_seen(look, worn):
    """A page from before 0.12 may leave parts of its look out, or all of it. What people saw there
    stands in the list of looks, so nothing changes when the page is drawn again."""
    if not isinstance(worn, dict):
        return look
    own = {name: look[name] for name in OF_THE_DRAWING if (look or {}).get(name)}
    first = {"side": "solid", "head": 1}  # what every look had in 0.6, before it could choose
    seen = {name: value for name, value in worn.items() if value not in (None, "", [])}
    return {**first, **seen, **own}


def _json(value):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
