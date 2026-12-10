"""The command line of scripts/drift.py, tested as a process.

What it proves: after a sync drift.py reports no drift; after one synced file changes it names that file; --strict exits 1.
Inputs:  none (each case builds a temporary git repo and runs the script
         by its command line, never by import).
Outputs: unittest results.
Run:     python3 -m unittest discover -s scripts -p 'drift_cli_test.py'
Network: none (the baseline is this checkout, a local folder).
Writes: temporary folders only.
Credentials: none.
"""
import tempfile
import unittest
from pathlib import Path

from sync_test import KIT, new_repo, py, run, sync  # the shared CLI test helpers


class DriftCli(unittest.TestCase):
    def setUp(self):
        """Make a temporary git repo and sync the kit into it; keep the file that the tests edit."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name)
        self.target = self.path / "scripts/session_checkin.sh"
        new_repo(self.path)
        self.assertEqual(sync(self.path).returncode, 0)

    def drift(self, *extra):
        """Run drift.py on the project against the kit, with these extra arguments."""
        return py("drift.py", "--project", str(self.path), "--baseline", str(KIT), "--owner", "the administrator", *extra,
                  cwd=self.path)

    def test_no_drift_after_sync(self):
        """Prove: no drift after sync."""
        p = self.drift("--strict")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("DRIFT: 0 of", p.stdout)

    def test_edited_file_is_reported(self):
        """Prove: edited file is reported."""
        with open(self.target, "a") as f:
            f.write("# local edit\n")
        p = self.drift()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("DRIFT: 0 of", p.stdout)
        line = [ln for ln in p.stdout.splitlines() if "scripts/session_checkin.sh" in ln]
        self.assertEqual(len(line), 1, p.stdout)
        self.assertIn("differs", line[0])

    def test_strict_exits_1_on_drift(self):
        """Prove: strict exits 1 on drift."""
        self.target.write_text("changed\n")
        self.assertEqual(self.drift("--strict").returncode, 1)

    def test_drift_never_writes(self):
        """Prove: drift never writes."""
        self.target.write_text("changed\n")
        run(["git", "add", "-A"], self.path)
        before = (run(["git", "status", "--short"], self.path).stdout, (self.path / ".check.lock").read_text())
        self.drift()
        after = (run(["git", "status", "--short"], self.path).stdout, (self.path / ".check.lock").read_text())
        self.assertEqual(before, after)

    def test_locks_matrix(self):
        """Prove: --locks reports sibling lock/workflow/card status and exits 1 under --strict when unclean."""
        with tempfile.TemporaryDirectory() as fleet_dir:
            fleet = Path(fleet_dir)
            app = fleet / "demo"
            app.mkdir()
            new_repo(app)
            self.assertEqual(sync(app).returncode, 0)
            (app / "scripts/anax.lock.json").write_text(
                '{"repo":"rhope-ops/anax","commit":"' + ("a" * 40) + '","files":[{"path":"tools/anax_app.py","sha256":"' + ("b" * 64) + '"}]}\n',
                encoding="utf-8",
            )
            (app / ".github/workflows/extra.yml").write_text("jobs:\n  t:\n    steps:\n      - uses: actions/checkout@main\n", encoding="utf-8")
            p_bad = py("drift.py", "--locks", "--fleet-root", str(fleet), "--baseline", str(KIT), "--strict", cwd=KIT)
            self.assertEqual(p_bad.returncode, 1, p_bad.stdout + p_bad.stderr)
            self.assertIn("unpinned(1)", p_bad.stdout)
            self.assertIn("FLEET LOCKS: 0/1 clean", p_bad.stdout)
            (app / ".github/workflows/extra.yml").write_text(
                "jobs:\n  t:\n    uses: rhope-ops/archimedes_lever/.github/workflows/reusable-check.yml@v1.2.0\n",
                encoding="utf-8",
            )
            p_pin = py("drift.py", "--locks", "--fleet-root", str(fleet), "--baseline", str(KIT), cwd=KIT)
            self.assertEqual(p_pin.returncode, 0, p_pin.stdout + p_pin.stderr)
            self.assertIn("pinned", p_pin.stdout)
            self.assertNotIn("unpinned", p_pin.stdout)
            # The kit minor tag vX.Y is a valid pin too (release.yml moves it to each tested patch, 2026-12-10).
            (app / ".github/workflows/extra.yml").write_text(
                "jobs:\n  t:\n    uses: rhope-ops/archimedes_lever/.github/workflows/reusable-check.yml@v1.13\n",
                encoding="utf-8",
            )
            p_minor = py("drift.py", "--locks", "--fleet-root", str(fleet), "--baseline", str(KIT), cwd=KIT)
            self.assertEqual(p_minor.returncode, 0, p_minor.stdout + p_minor.stderr)
            self.assertNotIn("unpinned", p_minor.stdout)


if __name__ == "__main__":
    unittest.main()
