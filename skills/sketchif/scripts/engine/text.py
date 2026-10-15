# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""How wide a text will be. Python can't ask the browser, so this errs on the wide side."""

import unicodedata

WIDTHS = {
    0.30: "Iijl",
    0.35: " !',.:;`t",
    0.40: "()/[]\\fr|",
    0.50: "-{}",
    0.60: '17J^_aceksvxyz"*',
    0.65: "#$235689?FLZbdghnopqu",
    0.70: "+04<=>EPST~",
    0.80: "&ABCDGHKNOQRUVXY",
    0.90: "mw",
    1.00: "M%",
    1.05: "@W",
}
WIDTH_OF = {char: width for width, chars in WIDTHS.items() for char in chars}


def width(text, size):
    """The width of one line in pixels, for common sans-serif fonts in semibold."""
    ems = sum(_em(char) for char in unicodedata.normalize("NFD", text))
    return (
        round(ems, 2) * size
    )  # since Python 3.12 `sum` adds in another way, and nobody should see it


def wrap(text, size, limit):
    """Cut a text into lines that fit the limit. A very long word is cut too."""
    lines, line = [], ""
    for word in _words(text, size, limit):
        longer = f"{line} {word}".strip()
        if line and width(longer, size) > limit:
            lines.append(line)
            line = word
        else:
            line = longer
    return [*lines, line] if line else lines or [""]


def _em(char):
    if unicodedata.combining(char):
        return 0
    if char in WIDTH_OF:
        return WIDTH_OF[char]
    return 1.05 if unicodedata.east_asian_width(char) in "WF" else 0.80


def _words(text, size, limit):
    for word in text.split():
        while width(word, size) > limit:
            cut = next((n for n in range(len(word), 1, -1) if width(word[:n], size) <= limit), 1)
            yield word[:cut]
            word = word[cut:]
        if word:
            yield word
