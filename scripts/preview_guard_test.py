#!/usr/bin/env python3
"""Self-test of scripts/preview_guard.py: run the hook as Claude Code does (JSON on stdin) on sample files.

Run: python3 scripts/preview_guard_test.py
Input: none. Output: the unittest result; the exit code is 0 when every case passes.
Prevents: a guard that blocks a report it should allow, or lets a text render of a screen go as a preview
Network: none.
Writes: temporary files only.
Credentials: none.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview_guard.py")
DRAWING = "┌──┐\n│ Save │\n└──┘\n"  # a small box: 3 lines


def run_hook(payload):
    """Run the guard with a payload (a dict, dumped as JSON, or raw text); return (exit code, stderr)."""
    text = payload if isinstance(payload, str) else json.dumps(payload)
    r = subprocess.run([sys.executable, GUARD], input=text, capture_output=True, text=True)
    return r.returncode, r.stderr


def send(*files):
    """The hook JSON of one SendUserFile call."""
    return {"tool_name": "SendUserFile", "tool_input": {"files": list(files)}}


class PreviewGuardTest(unittest.TestCase):
    """Block a text file that is a preview; allow everything else."""

    def setUp(self):
        """Make a temporary folder for the sample files."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = self._tmp.name

    def make(self, name, text="x\n"):
        """Write a sample file; return its path."""
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_blocks_a_text_drawing(self):
        """A .txt with three lines of box characters exits 2 with the message and the path."""
        path = self.make("screen.txt", DRAWING)
        code, err = run_hook(send(path))
        self.assertEqual(code, 2)
        self.assertEqual(err, "A preview or mockup goes to the Administrator as an Artifact (HTML page), not a text file: "
                         + path + ". Build the page and publish it with the Artifact tool (where-to-save).\n")

    def test_blocks_by_name(self):
        """A file name with preview or mockup (any case) in a .txt, .md or .log file exits 2."""
        for name in ("mods-preview.txt", "Mockup-v2.md", "PREVIEW.log"):
            self.assertEqual(run_hook(send(self.make(name)))[0], 2, name)

    def test_allows_other_files(self):
        """A plain report, a short drawing, a .png named preview and a missing file exit 0."""
        self.assertEqual(run_hook(send(self.make("report.md", "# Report\nAll checks passed.\n")))[0], 0)
        self.assertEqual(run_hook(send(self.make("two.txt", "│ a │\n│ b │\n")))[0], 0)
        self.assertEqual(run_hook(send(self.make("preview.png", DRAWING)))[0], 0)
        self.assertEqual(run_hook(send(os.path.join(self.dir, "preview-missing.txt")))[0], 0)

    def test_one_bad_file_blocks_the_call(self):
        """A list with a good and a bad file exits 2."""
        self.assertEqual(run_hook(send(self.make("report.md"), self.make("ui-mockup.txt")))[0], 2)

    def test_bad_input_is_allowed(self):
        """Input that is not a SendUserFile call or not JSON never blocks."""
        self.assertEqual(run_hook("not json"), (0, "preview guard: error JSONDecodeError; allowed\n"))  # visible, not blocked
        for payload in ("[]", {"tool_input": {}}, {"tool_input": {"files": "a.txt"}},
                        {"tool_input": {"files": [5, None]}}, {"tool_input": []}):
            self.assertEqual(run_hook(payload), (0, ""), payload)


if __name__ == "__main__":
    unittest.main()
