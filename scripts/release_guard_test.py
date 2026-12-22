#!/usr/bin/env python3
"""Test of the tag refusals in scripts/release_guard.py (fleet test record; the cadence was removed 2026-12-10).

Run: python3 -m pytest scripts/release_guard_test.py   (or python3 scripts/release_guard_test.py)
Network: none. Writes: temporary repos only. Credentials: none.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import release_guard as rg  # noqa: E402

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)

APPS = {a: "pass" for a in rg.FLEET_APPS}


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

    def test_recent_tag_refuses_without_extra_release(self):
        """test a kit tag made a minute ago refuses a release whose record has no extra_release (weekly pace, 2026-12-10)."""
        self.tag_at("v1.1.0", int(time.time()) - 60)
        self.release_commit()
        out = rg.check_tag(self.root, "v1.2.0")
        self.assertEqual(len(out), 1)
        self.assertIn("release pace", out[0])

    def test_recent_tag_passes_with_extra_release(self):
        """test a kit tag made a minute ago passes when the record quotes the Administrator's request."""
        self.tag_at("v1.1.0", int(time.time()) - 60)
        self.release_commit({"version": "1.2.0", "commit_tested": self.tested, "apps": dict(APPS),
                             "extra_release": "the Administrator, 'release now', 2026-12-10 07:20"})
        self.assertEqual(rg.check_tag(self.root, "v1.2.0"), [])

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
        for rel in ("docs/rules/rounds.md", "docs/templates/app-shell/shell-runtime.js", "docs/standards/fleet-modules.md"):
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

    def _merged_release(self, main_moves):
        """Build the tag-on-merge shape: a release branch tests C, adds the record in H, merges into main as M."""
        g = ["-c", "commit.gpgsign=false"]
        run(self.root, "checkout", "-q", "-b", "rel")
        (self.root / "KIT_VERSION").write_text("1.2.0")
        run(self.root, "add", "-A")
        run(self.root, *g, "commit", "-q", "-m", "release edits")
        cand = run(self.root, "rev-parse", "HEAD")
        p = self.root / "docs/releases/1.2.0-fleet-test.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"version": "1.2.0", "commit_tested": cand, "apps": dict(APPS)}))
        run(self.root, "add", "-A")
        run(self.root, *g, "commit", "-q", "-m", "record")
        run(self.root, "checkout", "-q", "main")
        if main_moves:
            (self.root / "g").write_text("other work")
            run(self.root, "add", "-A")
            run(self.root, *g, "commit", "-q", "-m", "main moved")
        run(self.root, *g, "merge", "-q", "--no-ff", "--no-edit", "rel")

    def test_record_merge_commit_with_equal_files_passes(self):
        """test a release PR merged with a merge commit passes when main did not move (tag on merge, 2026-12-10)."""
        self._merged_release(main_moves=False)
        self.assertEqual(rg.check_fleet_record(self.root, "v1.2.0"), [])

    def test_record_merge_commit_after_main_moved_refused(self):
        """test a merge commit is refused when main moved between the fleet test and the merge."""
        self._merged_release(main_moves=True)
        out = rg.check_fleet_record(self.root, "v1.2.0")
        self.assertEqual(len(out), 1)
        self.assertIn("commit_tested", out[0])

    def test_record_rename_into_releases_refused(self):
        """test a file moved into docs/releases/ after the fleet test is refused (its old path changed too)."""
        g = ["-c", "commit.gpgsign=false"]
        (self.root / "scripts").mkdir()
        (self.root / "scripts/x").write_text("code")
        run(self.root, "add", "-A")
        run(self.root, *g, "commit", "-q", "-m", "code")
        cand = run(self.root, "rev-parse", "HEAD")
        (self.root / "docs/releases").mkdir(parents=True)
        run(self.root, "mv", "scripts/x", "docs/releases/x")
        (self.root / "docs/releases/pad").write_text("p")
        run(self.root, "add", "-A")
        run(self.root, *g, "commit", "-q", "-m", "move")
        p = self.root / "docs/releases/1.2.0-fleet-test.json"
        p.write_text(json.dumps({"version": "1.2.0", "commit_tested": cand, "apps": dict(APPS)}))
        run(self.root, "add", "-A")
        run(self.root, *g, "commit", "-q", "-m", "record")
        self.assertFalse(rg.same_tree_but_records(self.root, cand, run(self.root, "rev-parse", "HEAD")))
        self.assertEqual(len(rg.check_fleet_record(self.root, "v1.2.0")), 1)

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
    """The release workflow must not soften the release guard step."""

    def test_repo_release_workflow_is_hard(self):
        """test the kit release.yml release guard step has no continue-on-error."""
        self.assertEqual(rg.workflow_findings(rg.ROOT), [])

    def test_soft_step_is_found(self):
        """test a soft release guard step is a finding."""
        text = "      - name: x\n        continue-on-error: true\n        run: python3 scripts/release_guard.py --tag v1\n"
        self.assertEqual(len(rg.step_softened(text)), 1)


if __name__ == "__main__":
    unittest.main()
