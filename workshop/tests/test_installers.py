# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from tests.support import ROOT
from validate import skill_problems

# `POWERSHELL=pwsh` tries install.ps1 on macOS and Linux too.
POWERSHELL = os.environ.get("POWERSHELL", "powershell" if os.name == "nt" else "")
KEPT = ("PATH", "SystemRoot", "TEMP", "TMPDIR")


class Installer(unittest.TestCase):
    """The installer of this computer: install.ps1 on Windows, install.sh everywhere else."""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)
        self.project = self.home / "my project"
        self.project.mkdir()

    def install(self, *words, script=ROOT / "install.sh", answer=0, **more):
        if POWERSHELL:
            words = [word.replace("--", "-") for word in words]
            start = [POWERSHELL, "-NoProfile", "-File", str(ROOT / "install.ps1")]
        else:
            start = ["sh", str(script)]
        keep = {key: os.environ[key] for key in KEPT if key in os.environ}
        ran = subprocess.run(
            [*start, *words],
            capture_output=True,
            text=True,
            cwd=self.project,
            env={**keep, "HOME": str(self.home), "USERPROFILE": str(self.home), **more},
            timeout=60,
        )
        said = ran.stdout + ran.stderr
        self.assertEqual(ran.returncode, answer, said)
        # PowerShell breaks long lines anywhere, so the spaces don't count.
        return "".join(said.split())

    def assert_works(self, place):
        skill = place / "sketchif"
        self.assertEqual(skill_problems(skill), [])
        page = self.project / "shop.html"
        command = [sys.executable, "-B", str(skill / "scripts" / "sketchif.py")]
        subprocess.run(
            [*command, "make", str(ROOT / "examples" / "jitsi.json"), "-o", str(page)],
            check=True,
            capture_output=True,
            cwd=self.project,
        )
        self.assertTrue(page.is_file())
        self.assertEqual(
            [p.name for p in place.iterdir() if not p.name.startswith("sketchif-backup-")],
            ["sketchif"],
        )

    def test_it_finds_the_agents(self):
        (self.home / ".claude").mkdir()
        (self.home / ".cursor").mkdir()
        self.install()
        self.assert_works(self.home / ".claude" / "skills")
        self.assert_works(self.home / ".cursor" / "skills")
        self.assertFalse((self.home / ".gemini").exists())

    def test_two_agents_in_one_word(self):
        self.install("--agent", "codex,claude-code")
        self.assert_works(self.home / ".agents" / "skills")
        self.assert_works(self.home / ".claude" / "skills")

    def test_no_agent_means_the_shared_folder(self):
        self.install()
        self.assert_works(self.home / ".config" / "agents" / "skills")

    def test_a_project(self):
        self.install("--target", str(self.project), "--agent", "claude-code")
        self.assert_works(self.project / ".claude" / "skills")
        self.assertFalse((self.home / ".claude").exists())

    def test_an_update_saves_added_files(self):
        place = self.home / ".claude" / "skills"
        self.install("--agent", "claude-code")
        (place / "sketchif" / "references" / "old.md").write_text("old")
        self.install("--agent", "claude-code")
        self.assert_works(place)
        self.assertFalse((place / "sketchif" / "references" / "old.md").exists())
        backups = list(place.glob("sketchif-backup-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "references" / "old.md").read_text(), "old")
        self.assertEqual(list(backups[0].rglob("SKILL.md")), [])

    def test_an_update_keeps_the_installed_edition(self):
        self.install("--agent", "claude-code", "--edition", "core")
        self.install("--agent", "claude-code")
        place = self.home / ".claude" / "skills"
        self.assertFalse((place / "sketchif" / "extras").exists())
        self.assert_works(place)
        self.assertEqual(list(place.glob("sketchif-backup-*")), [])

    def test_uninstall_keeps_added_files_and_saves_edits(self):
        self.install("--agent", "claude-code")
        place = self.home / ".claude" / "skills"
        skill = place / "sketchif"
        (skill / "mine.txt").write_text("mine")
        with (skill / "SKILL.md").open("a") as out:
            out.write("\nMy instructions\n")
        self.install("--agent", "claude-code", "--uninstall", "--yes")
        self.assertEqual([p.name for p in skill.iterdir()], ["mine.txt"])
        self.assertEqual((skill / "mine.txt").read_text(), "mine")
        backups = list(place.glob("sketchif-backup-*"))
        self.assertEqual(len(backups), 1)
        self.assertIn("My instructions", (backups[0] / "SKILL.md.bak").read_text())
        self.assertEqual(list(backups[0].rglob("SKILL.md")), [])

    def test_shared_project_destinations_are_installed_once(self):
        self.install("--project", "--agent", "codex,cursor", "--yes")
        self.assert_works(self.project / ".agents" / "skills")

    @unittest.skipIf(POWERSHELL, "the documented POSIX shell entry point")
    def test_a_piped_script(self):
        archive = self.home / "repo.tar.gz"
        with tarfile.open(archive, "w:gz") as out:
            out.add(ROOT / "skills", "sketchif-main/skills")
        for shell in ("sh", "bash", "dash"):
            if not shutil.which(shell):
                continue
            with self.subTest(shell=shell):
                self.check_piped_script(shell, archive)

    def check_piped_script(self, shell, archive):
        ran = subprocess.run(
            [shell, "-s", "--", "--agent", "codex", "--yes"],
            input=(ROOT / "install.sh").read_text(),
            text=True,
            capture_output=True,
            cwd=self.project,
            env={
                **{key: os.environ[key] for key in KEPT if key in os.environ},
                "HOME": str(self.home),
                "SKETCHIF_URL": archive.as_uri(),
            },
            timeout=60,
        )
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assert_works(self.home / ".agents" / "skills")

    def test_the_editions(self):
        place = self.home / ".claude" / "skills"
        index, core = place / "sketchif" / "extras" / "index.md", ("--edition", "core")
        self.assertIn("Edition:full", self.install("--agent", "claude-code"))
        self.assertTrue(index.is_file())
        self.assert_works(place)
        # Core over full takes the extras away, and full over core brings them back.
        self.assertIn("Edition:core", self.install("--agent", "claude-code", *core))
        self.assertFalse(index.parent.exists())
        self.assert_works(place)
        self.install("--agent", "claude-code", "--edition", "full")
        self.assertTrue(index.is_file())
        said = self.install("--agent", "claude-code", "--edition", "half", answer=1)
        self.assertIn("noeditionhalf", said)
        self.assertTrue(index.is_file())

    def test_a_folder_of_somebody_else_stays(self):
        other = self.home / ".claude" / "skills" / "sketchif"
        other.mkdir(parents=True)
        (other / "mine.txt").write_text("keep me")
        said = self.install("--agent", "claude-code", answer=1)
        self.assertIn("soitstaysasitis", said)
        self.assertEqual([p.name for p in other.iterdir()], ["mine.txt"])

    def test_wrong_words_change_nothing(self):
        self.assertIn("noagentnobody", self.install("--agent", "nobody", answer=1))
        self.install("--branch", "../../other", answer=1)
        self.assertEqual(list(self.home.rglob("sketchif")), [])

    @unittest.skipIf(POWERSHELL, "only install.sh takes another address")
    def test_a_download(self):
        archive, alone = self.home / "repo.tar.gz", self.home / "install.sh"
        shutil.copy(ROOT / "install.sh", alone)
        extras = self.home / ".agents" / "skills" / "sketchif" / "extras"
        for folders in (["skills", "extras"], ["skills"]):  # an old version has no extras
            with tarfile.open(archive, "w:gz") as out:
                for folder in folders:
                    out.add(ROOT / folder, f"sketchif-main/{folder}")
            said = self.install("--agent", "codex", script=alone, SKETCHIF_URL=archive.as_uri())
            self.assertEqual(extras.is_dir(), "extras" in folders)
            self.assertEqual("noextrasyet" in said, "extras" not in folders)
            self.assert_works(self.home / ".agents" / "skills")

    @unittest.skipIf(POWERSHELL, "only install.sh takes another address")
    def test_a_failed_download_keeps_the_old_skill(self):
        self.install("--agent", "codex")
        alone = shutil.copy(ROOT / "install.sh", self.home / "install.sh")
        self.install(
            "--agent", "codex", script=alone, answer=1, SKETCHIF_URL="file:///nothing/here"
        )
        self.assert_works(self.home / ".agents" / "skills")
