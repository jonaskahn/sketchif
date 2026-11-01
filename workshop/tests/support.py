# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What the tests share: the repo, small drawings, and made-up systems.

The same seed always gives the same system.
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SMALL = ROOT / "workshop" / "tests" / "small"

NAMES = (
    "API",
    "Orders database",
    "Customer mobile app",
    "Payment service",
    "Search",
    "Staff identity provider",
)
KINDS = ("", "web app", "SQL database", "message queue", "outside payment company")
WORDS = ("HTTPS", "SQL", "Queue", "", "gRPC", "orders.created")


def example(name):
    """The data of one small drawing in `workshop/tests/small/`."""
    return json.loads((SMALL / f"{name}.json").read_text(encoding="utf-8"))


def drawing(name):
    """The data of one bigger drawing in `workshop/tests/drawings/`."""
    path = ROOT / "workshop" / "tests" / "drawings" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def random_system(seed, size=None):
    """A connected system with 6 to 25 parts, some extra links and sometimes groups."""
    pick = random.Random(seed)
    size = size or pick.randint(6, 25)
    parts = {
        f"p{i}": {"name": f"{pick.choice(NAMES)} {i}", "kind": pick.choice(KINDS)}
        for i in range(size)
    }
    links = {
        f"p{pick.randrange(max(0, i - 6), i)} > p{i}": pick.choice(WORDS) for i in range(1, size)
    }
    for _ in range(pick.randint(0, size // 3)):
        a, b = pick.sample(range(size), 2)
        links.setdefault(f"p{a} > p{b}", pick.choice(WORDS))
    data = {"title": f"System {seed}", "parts": parts, "links": links}
    if pick.random() < 0.6:
        count = pick.randint(1, 3)
        data["groups"] = {f"g{i}": f"Network {i}" for i in range(count)}
        if count == 3:
            data["groups"]["g2"] = {"name": "Inner network", "in": "g0"}
        for i in range(size):
            if pick.random() < 0.7:
                parts[f"p{i}"]["in"] = f"g{i * count // size}"
    return data
