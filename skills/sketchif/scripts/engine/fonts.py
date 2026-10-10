# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Open fonts: from the project's files into the drawing, so that a page looks right offline.

Only a font with an open licence can travel. Its source and its licence travel with it.
"""

import re
from base64 import b64decode, b64encode
from binascii import Error as NotBase64
from html import escape

from .files import read_inside

MOST, MOST_TEXT = 150 * 1024, 40 * 1024
WOFF2 = b"wOF2"
START = "data:font/woff2;base64,"
OPEN = re.compile(r"\bOFL\b|Open Font Licen[cs]e|\bApache\b|\bCC0\b|public domain", re.I)
NAME = re.compile(r"^\w[\w -]{0,60}$")
WEIGHT = re.compile(r"^\d{3}( \d{3})?$")
RANGE = re.compile(r"^U\+[0-9A-F?]+(-[0-9A-F]+)?(,\s*U\+[0-9A-F?]+(-[0-9A-F]+)?)*$", re.I)


def bring_fonts(look, folders):
    """The look with a copy of every font file, and what people should know."""
    fonts, said = {}, []
    if not isinstance(look.get("fonts"), dict):
        return look, said
    for name, font in look["fonts"].items():
        if not isinstance(font, dict) or not isinstance(font.get("files"), list):
            fonts[name] = font
            continue
        files = []
        for one in font["files"]:
            one = {"file": one} if isinstance(one, str) else one
            data = read_inside(one["file"], folders) if one.get("file") else None
            if data is not None:
                one = {**one, "copy": START + b64encode(data).decode()}
            elif not one.get("copy"):
                said.append(f"{one.get('file')} isn't there, so people see the next font.")
            files.append(one)
        text = read_inside(font["licence"], folders) if font.get("licence") else None
        if text is not None:
            font = {**font, "text": text.decode("utf-8", "replace")}
        fonts[name] = {**font, "files": files}
    return {**look, "fonts": fonts}, said


def font_problems(look):
    """Why these fonts can't travel in a page. A page can come from anybody."""
    fonts, used, found = look["fonts"], str(look["font"]), []
    if not isinstance(fonts, dict):
        return ['"fonts" must be an object with one entry for each font.']
    for name, font in fonts.items():
        files = font.get("files") if isinstance(font, dict) else None
        if not NAME.match(name) or not isinstance(files, list) or not files:
            found.append(f'Font "{name}" needs a plain name and a list of "files".')
            continue
        if name not in used:
            found.append(f'Font "{name}" is in "fonts", but "font" never uses it.')
        if not font.get("from"):
            found.append(f'Font "{name}" needs "from": where the files come from.')
        if not OPEN.search(str(font.get("rule"))):
            found.append(
                f'Font "{name}" needs "rule": an open licence, like "SIL Open Font License 1.1". '
                "Another font can't travel in a page."
            )
        if len(str(font.get("text") or "")) not in range(200, MOST_TEXT):
            found.append(f'Font "{name}" needs "licence": the file with the text of its licence.')
        found += [f'Font "{name}" {why}' for one in files for why in _file_problems(one)]
    return found


def _file_problems(one):
    if not isinstance(one, dict):
        return ["has a file that is no object."]
    found = []
    if not WEIGHT.match(str(one.get("weight", "400"))):
        found.append('has a "weight" that isn\'t like "400" or "300 700".')
    if "range" in one and not RANGE.match(str(one["range"])):
        found.append('has a "range" that isn\'t like "U+0000-00FF".')
    if "copy" in one:
        found += _copy_problems(str(one["copy"]), one.get("file") or "a file")
    return found


def _copy_problems(copy, name):
    try:
        data = b64decode(copy.removeprefix(START), validate=True)
    except NotBase64:
        data = b""
    if not copy.startswith(START) or not data.startswith(WOFF2):
        return [f"({name}) is no WOFF2 file."]
    if len(data) > MOST:
        return [
            f"({name}) has {len(data) // 1024} KB, and {MOST // 1024} KB is the limit. "
            "Take a file with only the letters that you need."
        ]
    return []


def faces(look):
    """The fonts as style rules, for a file that has to work alone."""
    return "".join(
        f"@font-face{{font-family:'{name}';font-weight:{one.get('weight', '400')};"
        f"src:url({one['copy']}) format('woff2')"
        + (f";unicode-range:{one['range']}" if one.get("range") else "")
        + "}"
        for name, font in look["fonts"].items()
        for one in font["files"]
        if one.get("copy")
    )


def font_notes(look):
    """Whom to thank, inside a file that carries fonts."""
    lines = [f"{name}: {font['rule']}, from {font['from']}" for name, font in look["fonts"].items()]
    return f"<metadata>{escape('. '.join(lines))}</metadata>" if lines else ""
