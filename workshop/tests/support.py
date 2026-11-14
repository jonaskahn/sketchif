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
# The skill has no look of its own, so the tests bring one.
LOOK = json.loads((ROOT / "workshop" / "tests" / "look.json").read_text(encoding="utf-8"))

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


def random_nested(seed):
    """A system where one box holds a smaller one, and arrows go in and out through random doors."""
    pick = random.Random(seed)
    data = random_system(seed, pick.randint(4, 12))
    small = random_system(1000 + seed, pick.randint(3, 14))
    small.pop("title")
    way = list(small["links"])[0]
    small["runs"] = {"in": {"name": "Inside", "steps": [{"on": way, "say": "It goes on."}]}}
    ends = [end for link in data["links"] for end in link.split(" > ")]
    box = max(data["parts"], key=ends.count)
    data["parts"][box]["inside"], data["inner"] = "small", {"small": {"question": "How?", **small}}
    for key, words in data["links"].items():
        start, end = key.split(" > ")
        if box in (start, end):
            door = "leaves" if start == box else "enters"
            data["links"][key] = {"label": words, door: pick.choice(list(small["parts"]))}
    return data
