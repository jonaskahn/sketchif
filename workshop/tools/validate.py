#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Check the skill, its plugin files and its evals before they go out.

  validate.py           check this repo
  validate.py FOLDER    check only a skill folder, for example an installed one

It ends with 0 when all is well and 1 when something must be fixed.
"""

import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAME = "sketchif"
REPO = f"https://github.com/jonaskahn/{NAME}.git"
FILE_NAMED_IN_TEXT = re.compile(r"(?<![\w/.-])((?:references|scripts|assets)/[\w./-]+\.\w+)")
OWN_MODULES = {"engine", "formats"}

# What AI apps accept when somebody uploads a skill or a plugin.
LONGEST_DESCRIPTION = 1024
MOST_FILES = 90
LONGEST_GUIDE = 28 * 1024
FILE_TYPES = {".md", ".py", ".js", ".css", ""}


def repo_problems(root):
    """Everything that is wrong in the repo: a list of lines."""
    skill = root / "skills" / NAME
    found = skill_problems(skill) + _plugin_problems(root) + _eval_problems(root)
    if (skill / "LICENSE").read_bytes() != (root / "LICENSE").read_bytes():
        found.append("skills/sketchif/LICENSE isn't the same as LICENSE")
    return found


def skill_problems(skill):
    """What is wrong in one skill folder, wherever it is."""
    start = skill / "SKILL.md"
    if not start.is_file():
        return [f"{skill} has no SKILL.md"]
    return _front_problems(start.read_text(encoding="utf-8")) + _file_problems(skill)


def shipped(skill):
    """The files that belong to the skill, without what Python and macOS leave behind."""
    return [
        path
        for path in sorted(skill.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"
    ]


def _front_problems(text):
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        return ["SKILL.md must start with its name and description between two lines of ---"]
    front = dict(line.split(": ", 1) for line in match[1].splitlines())
    words = front.get("description", "")
    rules = {
        "SKILL.md may only have a name and a description on top": set(front)
        == {"name", "description"},
        f"The name in SKILL.md must be {NAME}": front.get("name") == NAME,
        f"The description is longer than {LONGEST_DESCRIPTION} characters": len(words)
        <= LONGEST_DESCRIPTION,
        'The description must say "Use when"': "Use when" in words,
        'The description must say "Do NOT use"': "Do NOT use" in words,
        'The description has ": " or " #", which breaks YAML': not re.search(r": | #", words),
    }
    return [problem for problem, fine in rules.items() if not fine]


def _file_problems(skill):
    files = shipped(skill)
    found = (
        [f"{len(files)} files, and {MOST_FILES} is the limit"] if len(files) > MOST_FILES else []
    )
    for path in files:
        name = path.relative_to(skill).as_posix()
        if path.suffix not in FILE_TYPES:
            found.append(f"{name}: some apps don't take {path.suffix} files")
        if path.suffix == ".md":
            found += _guide_problems(path, name, skill)
        if path.suffix == ".py":
            found += [
                f"{name}: needs {package}, which isn't in Python" for package in _packages(path)
            ]
    guides = {path.relative_to(skill).as_posix() for path in (skill / "references").glob("*.md")}
    start = (skill / "SKILL.md").read_text(encoding="utf-8")
    return found + [
        f"SKILL.md never names {guide}" for guide in sorted(guides) if guide not in start
    ]


def _guide_problems(path, name, skill):
    text = path.read_text(encoding="utf-8")
    found = [
        f"{name}: names {other}, and there is no such file"
        for other in sorted(set(FILE_NAMED_IN_TEXT.findall(text)))
        if not (skill / other).is_file()
    ]
    if path.stat().st_size > LONGEST_GUIDE:
        found.append(f"{name}: longer than {LONGEST_GUIDE // 1024} KB")
    return found


def _packages(path):
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and not node.level:
            names.add(node.module.split(".")[0])
    return sorted(names - OWN_MODULES - set(sys.stdlib_module_names))


def _plugin_problems(root):
    project = (root / "workshop" / "pyproject.toml").read_text(encoding="utf-8")
    same = {
        key: re.search(rf'^{key} = "(.*)"$', project, re.M)[1]
        for key in ("name", "version", "description")
    }
    plugin = _json(root / ".claude-plugin" / "plugin.json")
    market = _json(root / ".claude-plugin" / "marketplace.json")
    [entry] = market["plugins"]
    found = []
    for where, data in {
        "plugin.json": plugin,
        "marketplace.json": market,
        "its plugin": entry,
    }.items():
        found += [
            f"{where}: {key} differs from pyproject.toml"
            for key in same
            if data.get(key) != same[key]
        ]
        if "icon" in data:
            found.append(f'{where}: claude.ai doesn\'t know "icon"')
    for where, data in {"plugin.json": plugin, "marketplace.json": entry}.items():
        if data.get("skills") != [f"./skills/{NAME}"]:
            found.append(f"{where}: skills must be ./skills/{NAME} alone")
    if entry["source"] != {"source": "url", "url": REPO}:
        found.append(f"marketplace.json: the source must be {REPO}")
    news = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"\n## {same['version']}\n" not in news:
        found.append(f"CHANGELOG.md says nothing about {same['version']}")
    readme = (root / "README.md").read_text(encoding="utf-8")
    if f"version-{same['version']}-" not in readme:
        found.append(f"README.md: the badge must say {same['version']}")
    return found


def _eval_problems(root):
    folder = root / "workshop" / "evals" / NAME
    lines = (folder / "triggers.jsonl").read_text(encoding="utf-8").splitlines()
    answers = [json.loads(line)["should_trigger"] for line in lines]
    found = []
    if min(answers.count(True), answers.count(False)) < 8:
        found.append("triggers.jsonl needs 8 requests for the skill and 8 that aren't")
    for case in _json(folder / "cases.json")["cases"]:
        if "fixture" in case and not (root / case["fixture"]).is_file():
            found.append(f"cases.json: {case['id']} names a missing file")
        if not case["assertions"]:
            found.append(f"cases.json: {case['id']} checks nothing")
    return found


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main(words=None):
    """Print every problem on its own line."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("folder", type=Path, nargs="?")
    asked = parser.parse_args(words)
    found = skill_problems(asked.folder) if asked.folder else repo_problems(ROOT)
    print("\n".join(f"Fix: {line}" for line in found) or "All checks passed.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
