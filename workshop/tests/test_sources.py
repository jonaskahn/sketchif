# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import shutil
import tempfile
import unittest
from pathlib import Path

from engine.model import build
from engine.sources import CANNOT, ELSEWHERE, FOUND, NO_FILE, NOT_THERE, look_up

README = """# Shop

The API belongs to the **Shop team**.
It listens on port 8080 and runs on 13 servers.
Database: `ORDERS_DB`
"""


class LookUp(unittest.TestCase):
    def setUp(self):
        self.top = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.top)
        self.folder = self.top / "project"
        (self.folder / "deploy").mkdir(parents=True)
        (self.folder / "README.md").write_text(README, encoding="utf-8")
        (self.folder / "deploy" / "Dockerfile").write_text("EXPOSE 8080\n")
        (self.folder / "photo.bin").write_bytes(b"8080\0")
        (self.top / "private.txt").write_text("8080")

    def check(self, value, source):
        data = {"parts": {"api": {"name": "API", "facts": {"Fact": [value, source]}}}}
        [proof] = look_up(build(data), self.folder)
        return proof.result, proof.line

    def test_words_are_found(self):
        self.assertEqual(self.check("shop team", "README.md"), (FOUND, 3))
        self.assertEqual(self.check("Shop team", "README.md:3"), (FOUND, 3))
        self.assertEqual(self.check(8080, "README.md:2-4"), (FOUND, 4))
        self.assertEqual(self.check("orders_db", "README.md"), (FOUND, 5))
        self.assertEqual(self.check("8080", "deploy/Dockerfile"), (FOUND, 1))

    def test_a_date_is_found_as_people_write_it(self):
        ways = (
            *("2027-01-11", "11 January 2027", "11th Jan. 2027", "January 11, 2027", "11.01.2027"),
            *("11. Januar 2027", "2027年1月11日", "11 tháng 1, 2027"),
        )
        for way in ways:
            (self.folder / "plan.md").write_text(f"# Plan\n\nWe move on {way}.\n", encoding="utf-8")
            self.assertEqual(self.check("2027-01-11", "plan.md"), (FOUND, 3), way)
        for other in ("12 January 2027", "11 June 2027", "111.01.2027", "01/11/2027"):
            (self.folder / "plan.md").write_text(f"We move on {other}.\n", encoding="utf-8")
            self.assertEqual(self.check("2027-01-11", "plan.md")[0], NOT_THERE, other)

    def test_a_wrong_line_is_said(self):
        self.assertEqual(self.check("Shop team", "README.md:1"), (ELSEWHERE, 3))
        self.assertEqual(self.check("Shop team", "README.md:999"), (ELSEWHERE, 3))

    def test_a_piece_of_a_word_is_not_enough(self):
        self.assertEqual(self.check("3 servers", "README.md"), (NOT_THERE, None))
        self.assertEqual(self.check("808", "README.md"), (NOT_THERE, None))

    def test_a_file_that_is_not_there(self):
        self.assertEqual(self.check("8080", "docs/ports.md"), (NO_FILE, None))
        self.assertEqual(self.check("8080", "Makefile:3"), (NO_FILE, None))

    def test_people_and_pages_are_not_files(self):
        for source in ("you said", "chat with Mai", "https://example.com/a.html", "photo.bin", "."):
            self.assertEqual(self.check("8080", source), (CANNOT, None), source)

    def test_nothing_outside_the_folder_is_read(self):
        (self.folder / "way-out.txt").symlink_to(self.top / "private.txt")
        for source in ("../private.txt", str(self.top / "private.txt"), "way-out.txt"):
            self.assertEqual(self.check("8080", source), (CANNOT, None), source)

    def test_gaps_and_guesses_without_a_source_are_left_out(self):
        facts = {"Owner": None, "Port": "8080"}
        data = {"parts": {"api": {"name": "API", "facts": facts}}}
        self.assertEqual(look_up(build(data), self.folder), [])


if __name__ == "__main__":
    unittest.main()
