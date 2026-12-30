"""Checks the notebook."""
import tempfile
import unittest
from pathlib import Path

from memory import Memory


class Notebook(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "memory.sqlite"
        self.memory = Memory(self.file)
        self.first = self.memory.start_study("gold", {})

    def test_notes_survive_a_restart(self):
        self.memory.note(self.first, "verdict", "wild days", "supported", {"gain": 0.1})
        again = Memory(self.file).notes(kind="verdict")
        self.assertEqual((again[0]["title"], again[0]["record"]), ("wild days", {"gain": 0.1}))

    def test_recall_gives_only_the_few_notes_that_fit(self):
        for number in range(50):
            self.memory.note(self.first, "verdict", f"momentum {number}", "momentum in stocks was rejected")
        self.memory.note(self.first, "verdict", "wild days in gold", "wild days follow wild days, supported")
        found = self.memory.recall("are wild days in gold followed by momentum", limit=3)
        self.assertEqual(len(found), 3)
        self.assertEqual(found[0]["title"], "wild days in gold")

    def test_nothing_that_fits_gives_nothing(self):
        self.memory.note(self.first, "verdict", "momentum", "rejected")
        self.assertEqual(self.memory.recall("volcano"), [])

    def test_can_leave_out_the_current_study(self):
        second = self.memory.start_study("gold again", {})
        self.memory.note(self.first, "problem", "old gap", "gap tool failed")
        self.memory.note(second, "problem", "new gap", "gap tool failed")
        self.assertEqual([n["title"] for n in self.memory.recall("gap tool", before_study=second)], ["old gap"])


if __name__ == "__main__":
    unittest.main()
