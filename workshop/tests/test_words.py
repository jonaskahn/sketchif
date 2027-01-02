# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Whatever a text names has to be there: a command, an option, a section, a file, a field."""

import argparse
import json
import re
import unittest

import sketchif
from engine.model import build
from engine.rules import RULES
from engine.words import WORDS, say
from tests.support import ROOT
from validate import edition_of

SKILL = ROOT / "skills" / "sketchif"
GUIDES = {name: path for name, path in edition_of(ROOT, "full").items() if name.endswith(".md")}
DOCS = {path.relative_to(ROOT).as_posix(): path for path in (ROOT / "docs").glob("*.md")}
TEXTS = {
    name: path.read_text(encoding="utf-8")
    for name, path in {**GUIDES, **DOCS, "README.md": ROOT / "README.md"}.items()
}
CODE = re.compile(r"```\w*\n(.*?)```|(?<!`)`([^`\n]+(?:\n[^`\n]+)?)`(?!`)", re.S)
COMMAND = re.compile(rf"(?:\bS|sketchif\.py|^)\s+({'|'.join(sketchif.COMMANDS)})\b([^|`]*)", re.M)


def pieces(text):
    """The code in a text, in a block or in a line."""
    return [block or line.replace("\n", " ") for block, line in CODE.findall(text)]


def options():
    """What each command really understands: {command: {--option}}."""
    [commands] = [
        one for one in sketchif.arguments()._actions if isinstance(one, argparse._SubParsersAction)
    ]
    return {name: set(one._option_string_actions) for name, one in commands.choices.items()}


class Names(unittest.TestCase):
    def test_every_command_and_option_is_there(self):
        real, seen = options(), 0
        every = set().union(*real.values())
        shell, power = ((ROOT / f"install.{end}").read_text("utf-8") for end in ("sh", "ps1"))
        for name, text in TEXTS.items():
            for piece in pieces(text):
                found = COMMAND.findall(f" {piece}")
                for command, rest in found:
                    seen += 1
                    for option in re.findall(r"(?<![\w-])--?[a-z]+", rest.split("\n")[0]):
                        self.assertIn(option, real[command], f"{name}: {command} {option}")
                for option in re.findall(r"(?<![\w-])--[a-z-]+", "" if found else piece):
                    if name in GUIDES:
                        self.assertIn(option, every, f"{name}: {option}")
                    elif "install" in piece or name == "docs/install.md":
                        self.assertIn(option, shell, f"{name}: {option}")
                for option in re.findall(r"^-([A-Z]\w+)", piece):
                    self.assertRegex(power, rf"\]\s*\${option}\b", f"{name}: -{option}")
        self.assertGreater(seen, 30)

    def test_every_section_that_a_text_names_is_there(self):
        seen = 0
        for name, text in TEXTS.items():
            for section, file in re.findall(r'"([A-Z][^"\n]+)"\s+in\s+`([\w/.-]+\.md)`', text):
                seen += 1
                self.assertIn(f"# {section}\n", GUIDES[file].read_text("utf-8"), f"{name}: {file}")
        self.assertTrue(seen)

    def test_every_link_leads_somewhere(self):
        def anchor(title):
            return re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-")

        for name, text in TEXTS.items():
            folder = {**GUIDES, **DOCS, "README.md": ROOT / "README.md"}[name].parent
            links = re.findall(r"\]\(([^)\s]+)\)|(?:src|href)=\"([^\"]+)\"", text)
            for link in filter(None, (a or b for a, b in links)):
                if re.match(r"\w+:", link):
                    continue
                file, _, part = link.partition("#")
                path = (folder / file).resolve() if file else folder / name.rsplit("/")[-1]
                self.assertTrue(path.exists(), f"{name}: {link}")
                if part:
                    titles = re.findall(r"^#+ (.+)$", path.read_text("utf-8"), re.M)
                    self.assertIn(part, map(anchor, titles), f"{name}: {link}")

    def test_every_field_in_a_table_is_one_that_the_script_reads(self):
        code = "".join(p.read_text("utf-8") for p in (SKILL / "scripts").rglob("*.py"))
        code += json.dumps(RULES)
        for name in ("data", "inside", "look"):
            text = TEXTS[f"references/{name}.md"]
            for row in re.findall(r"^\| (`[^|]+) \|", text, re.M):
                for field in re.findall(r'`"?(\w[\w ]*)"?', row):
                    self.assertIn(f'"{field}"', code, f"{name}.md: {field}")

    def test_the_look_table_knows_every_choice(self):
        look = TEXTS["references/look.md"]
        for name, words in RULES["choices"].items():
            for word in words:
                self.assertRegex(look, rf"[`\"]{word}[`\"]", f"look.md: {name} {word}")

    def test_every_example_can_be_drawn(self):
        seen = 0
        for text in TEXTS.values():
            for block in re.findall(r"```json\n(.*?)```", text, re.S):
                block = block.strip()
                if "{...}" in block:
                    continue
                try:
                    data = json.loads(block)
                except json.JSONDecodeError:
                    data = json.loads(f"{{{block}}}")  # a piece of a bigger object
                if "parts" in data and "links" in data:
                    build(data)
                    seen += 1
        self.assertGreaterEqual(seen, 2)


class OneHome(unittest.TestCase):
    def test_the_page_has_no_words_of_its_own(self):
        page = (SKILL / "scripts" / "formats" / "page.py").read_text("utf-8")
        for said in re.findall(r">([^<>{}\n]*[A-Za-z]{2}[^<>{}\n]*)</", page):
            self.assertIn(said, ("PNG", "SVG", "draw.io", "Excalidraw", "Mermaid"))
        for said in re.findall(r'(?:data-hint|aria-label|placeholder|alt)="([^"]*)', page):
            self.assertRegex(said, r"^\{say\($", said)

    def test_a_value_goes_into_its_place(self):
        self.assertEqual(say("step_n", n=2, x="Pay."), "Step 2: Pay.")
        self.assertEqual(set(RULES["says"]) & set(WORDS), set())


class Maps(unittest.TestCase):
    def test_develop_knows_every_file_of_the_skill(self):
        text = TEXTS["docs/develop.md"]
        files = [*(SKILL / "assets").iterdir(), *(SKILL / "scripts" / "engine").glob("[a-z]*.py")]
        self.assertEqual([path.name for path in files if f"`{path.name}`" not in text], [])
        makefile = (ROOT / "Makefile").read_text("utf-8")
        for target in re.findall(r"^make ([a-z.]+)", text, re.M):
            self.assertRegex(makefile, rf"(?m)^{re.escape(target)}:", target)

    def test_the_number_of_examples_is_true(self):
        words = ("Nine", "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen")
        count = len(list((ROOT / "examples").glob("*.json")))
        self.assertIn(f"{words[count - 9]} drawings of real things", TEXTS["docs/develop.md"])

    def test_the_full_edition_adds_no_list_of_products(self):
        """A guide talks about kinds of things. Products come and go."""
        for name, text in TEXTS.items():
            if name.startswith("extras/"):
                said = re.sub(r"`[^`]+`|```.*?```", "", text, flags=re.S)
                self.assertIsNone(
                    re.search(
                        r"(?i)\b(kafka|redis|postgres\w*|react|django|langchain|aws|azure)\b", said
                    ),
                    name,
                )


if __name__ == "__main__":
    unittest.main()
