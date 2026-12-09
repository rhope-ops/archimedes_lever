#!/usr/bin/env python3
"""Test of the tag refusals in scripts/release_guard.py (cadence and fleet test record).

Run: python3 -m pytest scripts/release_guard_test.py   (or python3 scripts/release_guard_test.py)
Network: none. Writes: temporary repos only. Credentials: none.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import release_guard as rg  # noqa: E402

APPS = {a: "pass" for a in rg.FLEET_APPS}
HOUR = 3600


def run(root, *args, env=None):
    """Run git in root; return stripped stdout."""
    e = dict(os.environ, **(env or {}))
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True, env=e).stdout.strip()


class TagGuardTest(unittest.TestCase):
    """Each case builds a temporary repo with one prior tag and a release commit."""

    def setUp(self):
        """setUp."""
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = pathlib.Path(self._t.name)
        for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.invalid"], ["config", "user.name", "t"]):
            run(self.root, *a)
        (self.root / "f").write_text("a")
        run(self.root, "add", "-A")
        run(self.root, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "base")
        self.tested = run(self.root, "rev-parse", "HEAD")

    def tag_at(self, name, epoch):
        """Create an annotated tag whose creation date is epoch."""
        d = f"@{epoch} +0000"
        run(self.root, "-c", "tag.gpgsign=false", "tag", "-a", name, "-m", name, env={"GIT_COMMITTER_DATE": d})

    def release_commit(self, record="ok"):
        """Commit the fleet record on top of the tested commit.

        Args:
            record: "ok" for a passing record, a dict for a custom record, or None for no record.

        Returns:
            None.
        """
        if record == "ok":
            record = {"version": "1.2.0", "commit_tested": self.tested, "apps": dict(APPS)}
        if record is not None:
            p = self.root / "docs/releases/1.2.0-fleet-test.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(record))
        (self.root / "f").write_text("b")
        run(self.root, "add", "-A")
        run(self.root, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "release")

    def test_cadence_3h_refused(self):
        """test cadence 3h refused."""
        self.tag_at("v1.7.0", 1_000_000)
        out = rg.check_cadence(self.root, "v1.7.1", now=1_000_000 + 3 * HOUR)
        self.assertEqual(len(out), 1)
        self.assertIn("3.0 h", out[0])

    def test_cadence_3h_refused_existing_tag(self):
        """test cadence 3h refused existing tag."""
        self.tag_at("v1.7.0", 1_000_000)
        self.tag_at("v1.7.1", 1_000_000 + 3 * HOUR)
        self.assertEqual(len(rg.check_cadence(self.root, "v1.7.1")), 1)

    def test_cadence_25h_allowed(self):
        """test cadence 25h allowed."""
        self.tag_at("v1.7.0", 1_000_000)
        self.assertEqual(rg.check_cadence(self.root, "v1.7.1", now=1_000_000 + 25 * HOUR), [])

    def test_cadence_older_tag_does_not_count(self):
        """test cadence older tag does not count."""
        self.tag_at("v1.6.0", 1_000_000)
        self.assertEqual(rg.check_cadence(self.root, "v1.7.0", now=1_000_000 + 3 * HOUR), [])

    def test_cadence_kit_prefix_does_not_count(self):
        """test cadence kit prefix does not count."""
        self.tag_at("kit-v1.7.0", 1_000_000)
        self.assertEqual(rg.check_cadence(self.root, "v1.7.1", now=1_000_000 + HOUR), [])

    def test_record_ok(self):
        """test record ok."""
        self.release_commit()
        self.assertEqual(rg.check_fleet_record(self.root, "v1.2.0"), [])

    def test_record_missing_refused(self):
        """test record missing refused."""
        self.release_commit(None)
        out = rg.check_fleet_record(self.root, "v1.2.0")
        self.assertEqual(len(out), 1)
        self.assertIn("missing", out[0])

    def test_record_one_fail_refused(self):
        """test record one fail refused."""
        apps = dict(APPS, ion="fail")
        self.release_commit({"version": "1.2.0", "commit_tested": self.tested, "apps": apps})
        out = rg.check_fleet_record(self.root, "v1.2.0")
        self.assertEqual(len(out), 1)
        self.assertIn("ion", out[0])

    def test_record_frozen_app_allowed_only_for_frozen_apps(self):
        """frozen is accepted for nomos, poros and chrysos, refused for the others and for "carried over" text."""
        self.release_commit({"version": "1.2.0", "commit_tested": self.tested, "apps": dict(APPS, nomos="frozen", poros="frozen")})
        self.assertEqual(rg.check_fleet_record(self.root, "v1.2.0"), [])
        for apps in (dict(APPS, anax="frozen"), dict(APPS, nomos="carried over from 1.8.0")):
            self.release_commit({"version": "1.2.0", "commit_tested": self.tested, "apps": apps})
            self.assertTrue(any("not \"pass\"" in line for line in rg.check_fleet_record(self.root, "v1.2.0")), apps)

    def test_rules_templates_and_standards_are_synced_files(self):
        """An edit in docs/rules, docs/templates/app-shell or docs/standards needs a change note like a script."""
        for rel in ("docs/rules/rounds.md", "docs/templates/app-shell/shell-runtime.js", "docs/standards/app-ui-standard.md"):
            self.assertTrue(rel.startswith(rg.SYNCED_PREFIXES), rel)

    def test_record_missing_app_refused(self):
        """test record missing app refused."""
        apps = {k: v for k, v in APPS.items() if k != "poros"}
        self.release_commit({"version": "1.2.0", "commit_tested": self.tested, "apps": apps})
        self.assertEqual(len(rg.check_fleet_record(self.root, "v1.2.0")), 1)

    def test_record_wrong_commit_refused(self):
        """test record wrong commit refused."""
        self.release_commit({"version": "1.2.0", "commit_tested": "0" * 40, "apps": dict(APPS)})
        self.assertEqual(len(rg.check_fleet_record(self.root, "v1.2.0")), 1)

    def test_record_commit_tested_may_be_tagged_commit(self):
        """test record commit tested may be tagged commit."""
        self.release_commit(None)
        head = run(self.root, "rev-parse", "HEAD")
        p = self.root / "docs/releases/1.2.0-fleet-test.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"version": "1.2.0", "commit_tested": head, "apps": dict(APPS)}))
        run(self.root, "add", "-A")
        run(self.root, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "record")
        # the record's commit_tested is now the parent of the tagged (HEAD) commit
        self.assertEqual(rg.check_fleet_record(self.root, "v1.2.0"), [])

    def test_record_frozen_allowed_for_the_three_only(self):
        """test record frozen allowed for nomos, poros and chrysos only."""
        apps = dict(APPS, nomos="frozen", poros="frozen", chrysos="frozen")
        self.release_commit({"version": "1.2.0", "commit_tested": self.tested, "apps": apps})
        self.assertEqual(rg.check_fleet_record(self.root, "v1.2.0"), [])

    def test_record_frozen_refused_for_an_active_app(self):
        """test record frozen refused for an active app."""
        apps = dict(APPS, ion="frozen")
        self.release_commit({"version": "1.2.0", "commit_tested": self.tested, "apps": apps})
        out = rg.check_fleet_record(self.root, "v1.2.0")
        self.assertEqual(len(out), 1)
        self.assertIn("ion", out[0])

    def test_record_carried_over_text_refused(self):
        """test record carried over text refused."""
        rec = {"version": "1.2.0", "commit_tested": self.tested, "apps": dict(APPS), "notes": ["poros: carried over from 1.1.0"]}
        self.release_commit(rec)
        out = rg.check_fleet_record(self.root, "v1.2.0")
        self.assertEqual(len(out), 1)
        self.assertIn("carried over", out[0])

    def test_record_deviations_must_be_strings(self):
        """test record deviations must be a list of strings."""
        rec = {"version": "1.2.0", "commit_tested": self.tested, "apps": dict(APPS), "deviations": [1]}
        self.release_commit(rec)
        self.assertEqual(len(rg.check_fleet_record(self.root, "v1.2.0")), 1)


class ReleaseWorkflowTest(unittest.TestCase):
    """The release workflow must not soften the cadence step."""

    def test_repo_release_workflow_is_hard(self):
        """test the kit release.yml cadence step has no continue-on-error."""
        self.assertEqual(rg.workflow_findings(rg.ROOT), [])

    def test_soft_step_is_found(self):
        """test a soft cadence step is a finding."""
        text = "      - name: x\n        continue-on-error: true\n        run: python3 scripts/release_guard.py --tag v1\n"
        self.assertEqual(len(rg.step_softened(text)), 1)


if __name__ == "__main__":
    unittest.main()
