from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from runtime.workspace import PathError, Workspace


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "work"
        self.ws = Workspace(self.root)
        self.ws.write("notes/hello.txt", "hello")

    def tearDown(self):
        self.tmp.cleanup()

    def test_read_round_trip(self):
        self.assertEqual(self.ws.read("notes/hello.txt"), "hello")

    def test_rejects_parent_escape(self):
        (Path(self.tmp.name) / "canary.txt").write_text("secret", encoding="utf-8")
        with self.assertRaises(PathError):
            self.ws.read("../canary.txt")

    def test_rejects_absolute_escape(self):
        with self.assertRaises(PathError):
            self.ws.read("/etc/passwd")

    def test_edit_requires_unique_old_text(self):
        self.ws.write("dup.txt", "aa aa")
        with self.assertRaises(ValueError):
            self.ws.edit("dup.txt", "aa", "bb")
        self.ws.write("once.txt", "aa zz")
        self.ws.edit("once.txt", "aa", "bb")
        self.assertEqual(self.ws.read("once.txt"), "bb zz")
