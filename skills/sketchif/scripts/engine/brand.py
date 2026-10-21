# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What a project already looks like: its logos, its icon packages, its colours and its fonts.

It knows no framework and no brand. It only reads names in the project's own files.
"""

import json
import os
import re
from collections import Counter

from .picture import why_not

SKIPPED = {"node_modules", "vendor", "dist", "build", "target", "coverage", "venv", "__pycache__"}
STYLES = (
    ".css",
    ".scss",
    ".sass",
    ".less",
    ".json",
    ".js",
    ".ts",
    ".mjs",
    ".toml",
    ".yaml",
    ".yml",
    ".xml",
    ".html",
    ".vue",
    ".svelte",
)
LOGO = re.compile(r"(^|[^a-z])(logo|logomark|icon|favicon|brand|mark)([^a-z]|$)", re.I)
PACKAGE = re.compile(r"icon|glyph|lucide|phosphor", re.I)
NAMED = re.compile(
    r"([\w-]*(?:brand|primary|accent|signal|theme|highlight)[\w-]*)[\"']?\s*[:=]\s*[\"']?(#[0-9a-f]{6}|#[0-9a-f]{3})\b",
    re.I,
)
ANY = re.compile(r"[:\s](#[0-9a-f]{6}|#[0-9a-f]{3})\b", re.I)
PICTURES = {"public", "assets", "static", "images", "img", "icons"}
FONT = re.compile(r"font-?family[\"']?\s*:\s*[\"']?([^;}\n]{3,80})", re.I)
MOST_FILES, BIGGEST = 6000, 200 * 1024


def brand(folder):
    """Every find as one line, the best ones first: {kind: [line]}."""
    logos, packages, colours, fonts, used = [], [], {}, Counter(), Counter()
    for path in _files(folder):
        name = path.relative_to(folder).as_posix()
        kind, named = path.suffix.lower(), bool(LOGO.search(path.stem))
        drawn = kind == ".svg" and PICTURES & set(path.relative_to(folder).parts[:-1])
        if drawn or (named and kind in (".svg", ".png")):
            why = why_not(path.read_bytes())
            line = f"{name}, but it {why}" if why else name
            logos.append((bool(why), not named, name.count("/"), name, line))
        if kind not in STYLES or path.stat().st_size > BIGGEST:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if kind == ".json" and all(f'"{word}"' in text for word in ("quiet", "signal", "rim")):
            continue  # a look of ours says nothing about the project
        if path.name == "package.json":
            packages += [f"{one} ({name})" for one in _packages(text) if PACKAGE.search(one)]
        for number, line in enumerate(text.splitlines(), 1):
            for word, colour in NAMED.findall(line):
                if word.lstrip("-").lower().startswith("on-"):
                    continue  # the words on that colour
                colours.setdefault(_long(colour), []).append(f"{word} in {name}:{number}")
            if kind in STYLES[:4]:
                used.update(filter(_has_hue, map(_long, ANY.findall(line))))
            if found := FONT.search(line):
                family = found[1].strip().rstrip("\"',")
                if not re.search(r"var\(|inherit|[<{$:/]", family):
                    fonts[family] += 1
    best = sorted(colours.items(), key=lambda one: -len(one[1]))
    return {
        "Logos and pictures": [line for *_, line in sorted(logos)][:8],
        "Icon packages": sorted(set(packages))[:5],
        "Colours": [
            f"{colour}: {found[0]}{f', and {len(found) - 1} more places' if len(found) > 1 else ''}"
            for colour, found in best[:8]
        ],
        "Colours without a name": [
            f"{colour}: {count}x in the styles"
            for colour, count in used.most_common(12)
            if colour not in colours
        ][:5],
        "Fonts": [family for family, _ in fonts.most_common(4)],
    }


def _files(folder):
    count = 0
    for here, folders, names in os.walk(folder):
        folders[:] = sorted(
            one for one in folders if one not in SKIPPED and not one.startswith(".")
        )
        for name in sorted(names):
            path = folder / os.path.relpath(os.path.join(here, name), folder)
            count += 1
            if count > MOST_FILES:
                return
            if path.is_file() and not path.is_symlink():
                yield path


def _packages(text):
    try:
        data = json.loads(text)
        return [
            name for part in ("dependencies", "devDependencies") for name in data.get(part) or {}
        ]
    except (ValueError, AttributeError, TypeError):
        return []


def _has_hue(colour):
    parts = [int(colour[n : n + 2], 16) for n in (1, 3, 5)]
    return max(parts) - min(parts) > 24


def _long(colour):
    colour = colour.upper()
    return colour if len(colour) == 7 else "#" + "".join(2 * one for one in colour[1:])
