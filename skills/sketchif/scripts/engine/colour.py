# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What people see of a colour: how bright it is, and how far two of them are apart."""

import math
import re

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
# What eyes with a colour deficiency see, on linear light. The numbers are from Machado, Oliveira
# and Fernandes, "A physiologically-based model for simulation of color vision deficiency", 2009.
EYES = {
    "every": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "protan": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deutan": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.01182, 0.04294, 0.968881),
    ),
    "grey": ((0.2126, 0.7152, 0.0722),) * 3,
}
CLEAR = 20  # under this distance, people can take one colour for the other


def linear(colour):
    """Red, green and blue as light, each from 0 to 1."""
    parts = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]


def brightness(colour):
    """The relative luminance, from 0 to 1."""
    return sum(part * much for part, much in zip(linear(colour), EYES["grey"][0], strict=True))


def contrast(one, two):
    """The WCAG contrast between two colours, from 1 to 21."""
    light, dark = sorted((brightness(one), brightness(two)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def mix(one, two, part):
    """A colour between two others. With `part` 0 it's the first one."""
    pairs = ((int(one[i : i + 2], 16), int(two[i : i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{math.floor(a + (b - a) * part + 0.5):02X}" for a, b in pairs)


def apart(one, two, eye):
    """How different two colours look to these eyes. 100 is black and white."""
    return math.dist(_lab(one, eye), _lab(two, eye))


def strength(colour):
    """How strong a colour is. Grey is 0, tinted paper about 5, and a bright poster 60."""
    return math.hypot(*_lab(colour, "every")[1:])


def _lab(colour, eye):
    light = linear(colour)
    r, g, b = (
        min(1, max(0, sum(much * part for much, part in zip(row, light, strict=True))))
        for row in EYES[eye]
    )
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    x, y, z = (t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in (x, y, z))
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def oklch(light, chroma, hue):
    """A colour that looks as light as `light` says, whatever its hue."""
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    x = (light + 0.3963377774 * a + 0.2158037573 * b) ** 3
    y = (light - 0.1055613458 * a - 0.0638541728 * b) ** 3
    z = (light - 0.0894841775 * a - 1.291485548 * b) ** 3
    parts = (
        4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z,
        -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
        -0.0041960863 * x - 0.7034186147 * y + 1.707614701 * z,
    )
    screen = (12.92 * p if p <= 0.0031308 else 1.055 * p ** (1 / 2.4) - 0.055 for p in parts)
    return "#" + "".join(f"{round(255 * min(1, max(0, p))):02X}" for p in screen)
