# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Is the running icon balanced? It moves on the arrows, so people see at once when it leans.

The page puts the middle of its weight on the line by itself. What it can't repair is a shape with
two different sides, and this file measures that. `rider.js` measures in the same way.
"""

import re
from html import escape
from math import atan2, ceil, cos, floor, hypot, pi, radians, sin, sqrt, tan

from .rules import RULES
from .shapes import text

COUNT = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
NAME = re.compile(r"[\s,]*([A-Za-z])")
NUMBER = re.compile(r"[\s,]*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)")
FLAG = re.compile(r"[\s,]*([01])")
BENDS, ROW, PEN = 8, 0.1, 1.2  # points of a curve, height of a row, half of a line's width


def uneven(rider):
    """What is uneven: None, or the key of its words and how much is the same, in percent.

    An icon that turns goes back upside down, so it has to be the same above and below. One that
    doesn't turn goes in all four directions with the same picture."""
    if "path" not in rider:
        return None
    _, _, sides, over = balance(rider["path"], rider.get("line", False))
    least = over if rider.get("turn") else min(sides, over)
    if least >= RULES["balanced"]:
        return None
    return ("a_turns" if rider.get("turn") else "a_stays"), floor(least * 100)


def riders(look):
    """A picture of the running icons: big, and as people see them, on arrows to all four sides."""
    ink, out = look["day"], []
    for n, rider in enumerate((look["rider"], *look["riders"])):
        y = 60 + 150 * n
        out.append(_on_line(rider, 100, y, 0, 4, ink))
        out += [_on_line(rider, 260 + 90 * k, y, 90 * k, 1.1, ink) for k in range(4)]
        name = rider.get("name") or f"Icon {n + 1}"
        out.append(text(100, y + 78, 15, 700, ink["ink"], name, "middle"))
    high = 150 * len(look["riders"]) + 160
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 {high}" width="600" '
        f'height="{high}" font-family="{escape(look["font"]["text"])}">'
        f'<rect width="600" height="{high}" fill="{ink["page"]}"/>{"".join(out)}</svg>'
    )


def _on_line(rider, x, y, way, size, ink):
    """One icon with its middle on its arrow, which goes to the right, down, back or up."""
    back = 0 if rider.get("turn") else -way
    half = 24 * size if size > 2 else 34
    wide = 2.5 * max(1, size / 2)
    line = f'<path d="M{-half:g} 0H{half:g}" stroke="{ink["signal"]}" stroke-width="{wide:g}"/>'
    if "copy" in rider:
        shape = f'<image x="-12" y="-12" width="24" height="24" href="{escape(rider["copy"])}"/>'
    else:
        cx, cy = balance(rider["path"], rider.get("line", False))[:2]
        fill, pen = ("none", 2 * PEN) if rider.get("line") else (ink["signal"], 0)
        d = f'd="{escape(rider["path"])}" transform="translate({-cx:.2f} {-cy:.2f})"'
        shape = (
            f'<path {d} fill="{"none" if rider.get("line") else ink["page"]}" '
            f'stroke="{ink["page"]}" stroke-width="6.5"/><path {d} '
            f'fill="{fill}" fill-rule="evenodd" stroke="{ink["signal"]}" stroke-width="{pen:g}"/>'
        )
    return (
        f'<g transform="translate({x} {y}) rotate({way})">{line}'
        f'<g transform="rotate({back}) scale({size:g})">{shape}</g></g>'
    )


def balance(path, line=False):
    """The middle of the weight (x, y), and how much is the same left and right, and above and
    below, from 0 to 1."""
    shapes, air = _corners(path), PEN if line else 0
    ys = [y for shape in shapes for _, y in shape] or [0]
    top, low = min(ys) - air, max(ys) + air
    row = _drawn if line else _filled
    heights = [top + (n + 0.5) * ROW for n in range(ceil((low - top) / ROW))]
    rows = [(y, row(shapes, y)) for y in heights]
    mass = sum(_long(spans) for _, spans in rows)
    if mass < 1:
        return 12, 12, 0, 0
    x = sum((b * b - a * a) / 2 for _, spans in rows for a, b in spans) / mass
    y = sum(high * _long(spans) for high, spans in rows) / mass
    same = sum(_common(spans, [(2 * x - b, 2 * x - a) for a, b in spans]) for _, spans in rows)
    both, whole, far = 0, 0, ROW / 2
    while far < max(y - top, low - y):
        up, down = row(shapes, y - far), row(shapes, y + far)
        both += 2 * _common(up, down)
        whole += _long(up) + _long(down)
        far += ROW
    return x, y, same / mass, both / whole


def _filled(shapes, y):
    """Where the row at height y lies inside of the shape, as "evenodd" fills it."""
    cuts = []
    for shape in shapes:
        for (ax, ay), (bx, by) in zip(shape, [*shape[1:], shape[0]], strict=True):
            if (ay <= y) != (by <= y):
                cuts.append(ax + (y - ay) * (bx - ax) / (by - ay))
    cuts.sort()
    return list(zip(cuts[::2], cuts[1::2], strict=False))


def _drawn(shapes, y):
    """The same for a drawn line with round ends."""
    found = []
    for shape in shapes:
        for (ax, ay), (bx, by) in zip(shape, shape[1:] or shape, strict=False):
            long = hypot(bx - ax, by - ay) or 1
            sx, sy = -(by - ay) / long * PEN, (bx - ax) / long * PEN
            ends = []
            for cx, cy in ((ax, ay), (bx, by)):
                left = PEN * PEN - (y - cy) ** 2
                ends += [cx - sqrt(left), cx + sqrt(left)] if left > 0 else []
            sides = [(ax + sx, ay + sy), (bx + sx, by + sy), (bx - sx, by - sy), (ax - sx, ay - sy)]
            ends += [end for span in _filled([sides], y) for end in span]
            if ends:
                found.append((min(ends), max(ends)))
    out = []
    for start, end in sorted(found):
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def _long(spans):
    return sum(b - a for a, b in spans)


def _common(one, two):
    return sum(max(0, min(b, d) - max(a, c)) for a, b in one for c, d in two)


def _corners(path):
    """The corners of each piece of a path. A curve becomes a few straight steps."""
    out, at, name, last = [], 0, "", ""
    x = y = hx = hy = 0.0
    closed = False
    while True:
        if found := NAME.match(path, at):
            name, at = found[1], found.end()
        elif name in "Mm" and name:
            name = "L" if name == "M" else "l"
        key = name.upper()
        if key not in COUNT or (not found and key == "Z"):
            break
        own = []
        for n in range(COUNT[key]):
            number = (FLAG if key == "A" and n in (3, 4) else NUMBER).match(path, at)
            if not number:
                return out
            own.append(float(number[1]))
            at = number.end()
        if name != key:
            first = 5 if key == "A" else 0
            for n in range(first, len(own)):
                own[n] += y if key == "V" or (key != "H" and (n - first) % 2) else x
        if key == "M":
            out.append([(own[0], own[1])])
            (x, y), last, closed = own, key, False
            continue
        if not out:
            break
        if key == "Z":
            x, y = out[-1][0]
            out[-1].append((x, y))
            last, closed = key, True
            continue
        if closed:
            out.append([(x, y)])
            closed = False
        mirror = (2 * x - hx, 2 * y - hy)
        if key in "HVL":
            ways = [(own[0], y) if key == "H" else (x, own[0]) if key == "V" else tuple(own)]
        elif key == "A":
            ways = _arc(x, y, *own)
        elif key in "CS":
            ways = [own if key == "C" else (*(mirror if last in "CS" else (x, y)), *own)]
            hx, hy = ways[0][2:4]
        else:
            hx, hy = own[:2] if key == "Q" else mirror if last in "QT" else (x, y)
            ex, ey = own[-2:]
            near = x + 2 / 3 * (hx - x), y + 2 / 3 * (hy - y)
            ways = [(*near, ex + 2 / 3 * (hx - ex), ey + 2 / 3 * (hy - ey), ex, ey)]
        for way in ways:
            out[-1] += [way] if len(way) == 2 else _curve(x, y, *way)
            x, y = way[-2:]
        last = key
    return out


def _curve(ax, ay, bx, by, cx, cy, dx, dy):
    points = []
    for n in range(1, BENDS + 1):
        t = n / BENDS
        u = 1 - t
        a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        points.append((a * ax + b * bx + c * cx + d * dx, a * ay + b * by + c * cy + d * dy))
    return points


def _arc(x0, y0, rx, ry, turn, large, sweep, x, y):
    """An arc as curves. After the SVG standard, "Elliptical arc implementation notes"."""
    rx, ry = abs(rx), abs(ry)
    if not rx or not ry or (x0, y0) == (x, y):
        return [(x0, y0, x, y, x, y)]
    c, s = cos(radians(turn)), sin(radians(turn))
    dx, dy = (x0 - x) / 2, (y0 - y) / 2
    px, py = c * dx + s * dy, c * dy - s * dx
    much = sqrt((px / rx) ** 2 + (py / ry) ** 2)
    if much > 1:
        rx, ry = rx * much, ry * much
    under = (rx * py) ** 2 + (ry * px) ** 2
    k = (-1 if large == sweep else 1) * sqrt(max(0, ((rx * ry) ** 2 - under) / under))
    qx, qy = k * rx * py / ry, -k * ry * px / rx
    cx, cy = c * qx - s * qy + (x0 + x) / 2, s * qx + c * qy + (y0 + y) / 2
    start = atan2((py - qy) / ry, (px - qx) / rx)
    way = atan2((-py - qy) / ry, (-px - qx) / rx) - start
    if sweep and way < 0:
        way += 2 * pi
    elif not sweep and way > 0:
        way -= 2 * pi
    count = max(1, ceil(abs(way) / (pi / 2) - 1e-9))
    step = way / count
    far = 4 / 3 * tan(step / 4)

    def put(u, v):
        return cx + c * rx * u - s * ry * v, cy + s * rx * u + c * ry * v

    out = []
    for n in range(count):
        a, b = start + n * step, start + (n + 1) * step
        out.append(
            (
                *put(cos(a) - far * sin(a), sin(a) + far * cos(a)),
                *put(cos(b) + far * sin(b), sin(b) - far * cos(b)),
                *put(cos(b), sin(b)),
            )
        )
    return out
