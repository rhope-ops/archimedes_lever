"""The command line of scripts/sync_baseline.py and scripts/sync_merge.py, tested as a process, plus shared CLI test helpers.

What it proves: a sync into an empty repo brings the kit files and the kit lock, a second sync changes nothing,
--owner swaps the role word, ApplyOwner tests the role swap function itself (by import, no repo), and SyncMergeCli
tests settings, .gitignore, and Arcs table merges (plus invalid settings.json refusal).
Inputs:  none (each CLI case runs the script by its command line in a temporary git repo; the cases that start from
         one synced project share one sync per class and copy it when they change it).
Outputs: unittest results.
Run:     python3 -m unittest discover -s scripts -p 'sync_test.py'
Network: none (the baseline is this checkout, a local folder).
Writes: temporary folders only.
Credentials: none.
"""
import fnmatch
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "scripts"))
import check_blocks  # noqa: E402
import sync_merge  # noqa: E402

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)
TABLE = ("# D\n\n## Decisions\n\nNewest first.\n\n| Date | Decision | By |\n|---|---|---|\n"
         "| 2026-11-22 | Newest row | the Administrator |\n| 2026-11-21 | Older row | the Administrator |\n")
GIT = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]


def run(args, cwd):
    """Run a command in cwd; return the finished process (text output, no exception on a non-zero exit)."""
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)


def py(script, *args, cwd):
    """Run a kit script by its command line."""
    return run([sys.executable, str(KIT / "scripts" / script), *args], cwd)


def new_repo(path):
    """Make a temporary git repo with one empty commit."""
    run(["git", "init", "-q", "-b", "main"], path)
    # No automatic maintenance: "git commit" starts it, and it can write in .git while a test copies the repo.
    run(["git", "config", "maintenance.auto", "false"], path)
    run(["git", "config", "gc.auto", "0"], path)
    run(GIT + ["commit", "-q", "--allow-empty", "-m", "init"], path)


def sync(path, *extra):
    """Sync the kit (this worktree) into the repo at path: starter tier, role owner, with --apply."""
    return py("sync_baseline.py", "--baseline", str(KIT), "--name", "Demo", "--repo", "org/demo", "--purpose", "A demo.",
              "--timezone", "UTC", "--owner", "the administrator", "--tier", "starter", *extra, "--apply", cwd=path)


def commit_all(path):
    """Commit what the test wrote (a sync refuses a project with uncommitted changes)."""
    run(["git", "add", "-A"], path)
    run(GIT + ["commit", "-q", "-m", "project files"], path)


class SyncBaselineCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Sync the kit into one empty repo and commit the result, once for the class (speed: one sync, not one per
        case). A case that only reads it uses it as it is; a case that changes it works on its own copy."""
        cls._shared = tempfile.TemporaryDirectory()
        cls.synced = Path(cls._shared.name) / "synced"
        cls.synced.mkdir()
        new_repo(cls.synced)
        cls.first_sync = sync(cls.synced)
        commit_all(cls.synced)

    @classmethod
    def tearDownClass(cls):
        """Delete the shared synced repo."""
        cls._shared.cleanup()

    def setUp(self):
        """Make an empty temporary git repo."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name)
        new_repo(self.path)

    def test_dry_run_writes_nothing(self):
        """Prove: dry run writes nothing."""
        p = py("sync_baseline.py", "--baseline", str(KIT), "--name", "Demo", "--repo", "org/demo", "--purpose", "A demo.",
               "--timezone", "UTC", "--owner", "the administrator", "--tier", "starter", cwd=self.path)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(run(["git", "status", "--short"], self.path).stdout, "")

    def test_apply_brings_kit_files_and_lock(self):
        """Prove: apply brings kit files and lock (the shared synced repo; read only)."""
        p = self.first_sync
        self.assertEqual(p.returncode, 0, p.stderr)
        for rel in ("AGENTS.md", "CLAUDE.md", "scripts/check.sh", "scripts/check_lock.py", ".claude/settings.json",
                    ".claude/skills/deliver/SKILL.md", ".gitignore", ".check.lock"):
            self.assertTrue((self.synced / rel).is_file(), rel)
        lock = json.loads((self.synced / ".check.lock").read_text())
        self.assertIn("scripts/check.sh", lock["files"])
        self.assertIn("version", lock)
        self.assertIn("- Owner: the administrator", (self.synced / "AGENTS.md").read_text())
        ph = py("check_blocks.py", "--placeholders", cwd=self.synced)
        self.assertEqual(ph.returncode, 0, ph.stdout + ph.stderr)

    def test_second_run_changes_nothing(self):
        """Prove: second run changes nothing."""
        self.synced_and_committed()
        run(["git", "add", "-A"], self.path)
        before = (self.path / ".check.lock").read_text()
        p = sync(self.path)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("No changes", p.stdout)
        self.assertEqual((self.path / ".check.lock").read_text(), before)

    def test_kit_only_leftover_is_named_for_deletion(self):
        """Prove: a sync never copies a kit-only file and names a leftover copy for deletion by hand."""
        self.synced_and_committed()
        self.assertFalse((self.path / "scripts/synced_hooks_test.py").exists())
        (self.path / "scripts/check_sh_test.sh").write_text("# an old copy\n")
        commit_all(self.path)
        p = sync(self.path)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("kit-only (they need the sync tools); delete them by hand: scripts/check_sh_test.sh", p.stdout)
        self.assertEqual((self.path / "scripts/check_sh_test.sh").read_text(), "# an old copy\n")

    def tree_hashes(self):
        """Map each file of the project (not .git) to its hash."""
        return {str(f.relative_to(self.path)): hashlib.sha256(f.read_bytes()).hexdigest()
                for f in sorted(self.path.rglob("*")) if f.is_file() and ".git" not in f.relative_to(self.path).parts}

    def test_edited_kit_file_stops_the_sync(self):
        """Prove: one edited kit file stops the sync with exit 2, names the file, and writes nothing."""
        self.synced_and_committed()
        (self.path / "scripts/check_lock.py").write_text("# local edit\n")
        run(["git", "add", "-A"], self.path)
        run(GIT + ["commit", "-q", "-m", "edit"], self.path)
        before = self.tree_hashes()
        p = sync(self.path)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("scripts/check_lock.py", p.stdout)
        self.assertIn("scripts/check.local.sh", p.stdout)
        self.assertEqual(self.tree_hashes(), before)

    def synced_and_committed(self, *extra):
        """Sync the kit into the repo and commit the result. With no extra option: a copy of the shared synced repo
        (the same sync, made once in setUpClass); self.path then names the copy."""
        if not extra:
            self.assertEqual(self.first_sync.returncode, 0)
            self.path = Path(self._tmp.name) / "copy"
            shutil.copytree(self.synced, self.path, symlinks=True)
            return
        self.assertEqual(sync(self.path, *extra).returncode, 0)
        self.commit_all("sync")

    def commit_all(self, msg):
        """Commit every change of the repo."""
        run(["git", "add", "-A"], self.path)
        run(GIT + ["commit", "-q", "-m", msg], self.path)

    def relocked(self):
        """Sync, edit scripts/check.sh, relock it as an override and commit; return the edited text."""
        self.synced_and_committed()
        with (self.path / "scripts/check.sh").open("a") as f:
            f.write("# local\n")
        p = py("check_lock.py", "--relock", "scripts/check.sh", "--project", str(self.path), cwd=self.path)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.commit_all("relock")
        return (self.path / "scripts/check.sh").read_text()

    def test_relocked_override_is_kept_by_the_sync(self):
        """Prove: an override unchanged since its relock is kept: the sync passes, leaves the file and keeps the override."""
        text = self.relocked()
        p = sync(self.path)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Kept 1 project override(s) unchanged since their relock: scripts/check.sh", p.stdout)
        self.assertEqual((self.path / "scripts/check.sh").read_text(), text)
        lock = json.loads((self.path / ".check.lock").read_text())
        self.assertEqual(lock["overrides"], ["scripts/check.sh"])
        self.assertEqual(lock["files"]["scripts/check.sh"], hashlib.sha256((self.path / "scripts/check.sh").read_bytes()).hexdigest())

    def test_override_edited_after_relock_stops_the_sync(self):
        """Prove: an override edited after its relock stops the sync (exit 2): nothing written, lock unchanged."""
        self.relocked()
        with (self.path / "scripts/check.sh").open("a") as f:
            f.write("# later edit\n")
        self.commit_all("later edit")
        before = self.tree_hashes()
        p = sync(self.path)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("scripts/check.sh", p.stdout)
        self.assertEqual(self.tree_hashes(), before)

    def test_unreadable_lock_is_said(self):
        """Prove: a lock that cannot be read does not stop the sync, and one line says the edits were not checked."""
        self.synced_and_committed()
        (self.path / ".check.lock").write_text("[]")
        self.commit_all("break the lock")
        p = sync(self.path)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("could not be read", p.stdout)

    def test_edit_of_a_file_this_sync_does_not_write_is_no_stop(self):
        """Prove: an edited advanced file (full tier) does not stop a --tier starter sync that never writes it."""
        self.synced_and_committed("--tier", "full")
        (self.path / ".claude/agents/worker.md").write_text("# local\n")
        self.commit_all("edit worker")
        p = sync(self.path, "--tier", "starter")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual((self.path / ".claude/agents/worker.md").read_text(), "# local\n")

    def test_edit_of_the_kit_part_of_agents_md_says_project_rules(self):
        """Prove: an edit in the kit part of AGENTS.md stops the sync and points to "Project rules", not to a PROJECT.md."""
        self.synced_and_committed()
        text = (self.path / "AGENTS.md").read_text()
        (self.path / "AGENTS.md").write_text(text.replace("## Defaults\n", "## Defaults\n\n- A local rule.\n", 1))
        self.commit_all("edit AGENTS.md")
        p = sync(self.path)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("AGENTS.md (kit sections)", p.stdout)
        self.assertIn('AGENTS.md "Project rules"', p.stdout)
        self.assertNotIn("PROJECT.md", p.stdout)

    def advice_line(self, out, rel):
        """The line of the sync output that names this file."""
        return next(line for line in out.splitlines() if line.strip().startswith(rel))

    def test_each_file_gets_its_own_way_forward(self):
        """Prove: an edited kit part of AGENTS.md, kit skill and kit script each get their own way forward."""
        self.synced_and_committed()
        text = (self.path / "AGENTS.md").read_text()
        (self.path / "AGENTS.md").write_text(text.replace("## Defaults\n", "## Defaults\n\n- A local rule.\n", 1))
        with (self.path / ".claude/skills/deliver/SKILL.md").open("a") as f:
            f.write("# local\n")
        with (self.path / "scripts/check.sh").open("a") as f:
            f.write("# local\n")
        self.commit_all("edit three")
        p = sync(self.path)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        rules = self.advice_line(p.stdout, "AGENTS.md (kit sections)")
        skill = self.advice_line(p.stdout, ".claude/skills/deliver/SKILL.md")
        script = self.advice_line(p.stdout, "scripts/check.sh")
        self.assertIn('AGENTS.md "Project rules"', rules)
        self.assertNotIn("PROJECT.md", rules)
        self.assertIn("PROJECT.md", skill)
        self.assertIn("scripts/check.local.sh", script)
        self.assertIn(".check", script)
        self.assertNotIn("PROJECT.md", script)

    def test_null_overrides_is_an_unreadable_lock(self):
        """Prove: a lock with "overrides": null is said as unreadable and does not crash the sync."""
        self.synced_and_committed()
        lock = json.loads((self.path / ".check.lock").read_text())
        lock["overrides"] = None
        (self.path / ".check.lock").write_text(json.dumps(lock))
        self.commit_all("null overrides")
        p = sync(self.path)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("could not be read", p.stdout)

    def test_unlocked_kit_file_that_differs_stops_the_sync(self):
        """Prove: a kit file that is not in the lock, exists with other text, and will be written stops the sync (exit 2, nothing written)."""
        self.synced_and_committed()
        lock = json.loads((self.path / ".check.lock").read_text())
        del lock["files"]["scripts/stop_check.py"]
        (self.path / ".check.lock").write_text(json.dumps(lock))
        (self.path / "scripts/stop_check.py").write_text("# mine\n")
        self.commit_all("unlocked and different")
        before = self.tree_hashes()
        p = sync(self.path)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("scripts/stop_check.py", p.stdout)
        self.assertEqual(self.tree_hashes(), before)

    def test_unlocked_kit_file_that_matches_is_no_stop(self):
        """Prove: a kit file that is not in the lock but has the kit's text is no stop."""
        self.synced_and_committed()
        lock = json.loads((self.path / ".check.lock").read_text())
        del lock["files"]["scripts/stop_check.py"]
        (self.path / ".check.lock").write_text(json.dumps(lock))
        self.commit_all("unlocked and equal")
        self.assertEqual(sync(self.path).returncode, 0)

    def unlock(self, rel):
        """Drop one file from the lock of the project, and commit."""
        lock = json.loads((self.path / ".check.lock").read_text())
        del lock["files"][rel]
        (self.path / ".check.lock").write_text(json.dumps(lock))
        self.commit_all("unlock " + rel)

    def test_unchanged_older_kit_copy_is_no_stop(self):
        """Prove: a file that is an earlier kit version, with no project change, is replaced and does not stop the sync."""
        old = {".claude/skills/audit/SKILL.md": "8ad5448"}
        for sha in old.values():
            if run(["git", "merge-base", "--is-ancestor", sha, "HEAD"], KIT).returncode != 0:
                self.skipTest("the kit history has no " + sha)
        self.synced_and_committed("--tier", "full")
        self.synced_and_committed("--tier", "starter")
        for rel, sha in old.items():
            shown = subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=KIT, capture_output=True, check=True)
            (self.path / rel).write_bytes(shown.stdout)
        self.commit_all("older kit copies")
        p = sync(self.path, "--tier", "full")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for rel, sha in old.items():
            shown = subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=KIT, capture_output=True, check=True)
            self.assertNotEqual((self.path / rel).read_bytes(), shown.stdout, rel + " is updated")
        self.commit_all("synced")
        self.assertIn("No changes", sync(self.path, "--tier", "full").stdout)

    def test_unlocked_file_with_other_line_ends_is_no_stop(self):
        """Prove: an unlocked kit file that differs from the kit's only by CRLF line ends is no stop, as with a locked file."""
        self.synced_and_committed()
        path = self.path / "scripts/stop_check.py"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.unlock("scripts/stop_check.py")
        p = sync(self.path)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_unlocked_file_and_a_baseline_with_no_history_stops_with_advice(self):
        """Prove: with no git history in the baseline, a differing unlocked file stops, and the advice names the delete."""
        self.synced_and_committed()
        self.unlock("scripts/stop_check.py")
        (self.path / "scripts/stop_check.py").write_text("# mine\n")
        self.commit_all("edit")
        with tempfile.TemporaryDirectory() as plain:
            copy = Path(plain) / "kit"
            shutil.copytree(KIT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "worktrees"))
            p = py("sync_baseline.py", "--baseline", str(copy), "--name", "Demo", "--repo", "org/demo", "--purpose", "A demo.",
                   "--timezone", "UTC", "--owner", "the administrator", "--tier", "starter", "--apply", cwd=self.path)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        line = self.advice_line(p.stdout, "scripts/stop_check.py")
        self.assertIn("delete", line)
        self.assertIn("scripts/check.local.sh", line)
        self.assertNotIn("PROJECT.md", line)

    def test_relock_with_null_overrides_is_an_unreadable_lock(self):
        """Prove: --relock on a lock with "overrides": null says the lock is not readable and exits 1, with no traceback."""
        self.synced_and_committed()
        lock = json.loads((self.path / ".check.lock").read_text())
        lock["overrides"] = None
        (self.path / ".check.lock").write_text(json.dumps(lock))
        p = py("check_lock.py", "--relock", "scripts/check.sh", "--project", str(self.path), cwd=self.path)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("not readable", p.stdout)
        self.assertNotIn("Traceback", p.stderr)

    def test_project_without_a_lock_is_synced_as_before(self):
        """Prove: a project with no .check.lock is not stopped (nothing to compare with): the first sync writes the lock."""
        self.assertFalse((self.path / ".check.lock").exists())
        self.assertEqual(sync(self.path).returncode, 0)
        self.assertTrue((self.path / ".check.lock").is_file())

    def test_owner_role_replaces_the_owner_word(self):
        """Prove: owner role replaces the Administrator word (the shared synced repo; read only)."""
        self.assertEqual(self.first_sync.returncode, 0)
        text = (self.synced / ".claude/skills/deliver/SKILL.md").read_text()
        self.assertIn("the administrator", text)
        self.assertNotIn("the Administrator", text)

    def test_bad_owner_name_is_refused(self):
        """Prove: bad owner name is refused."""
        p = sync(self.path, "--owner", "bad;name")
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse((self.path / ".check.lock").exists())

    def commit_file(self, rel, text):
        """Write one file into the temporary repo and commit it (the sync needs a clean tree)."""
        (self.path / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.path / rel).write_text(text)
        run(["git", "add", "-A"], self.path)
        run(GIT + ["commit", "-q", "-m", "setup"], self.path)

    def test_sync_full_tier_adds_the_decisions_marker(self):
        """Prove: a full-tier sync writes the marker into docs/DECISIONS.md, and a second sync changes nothing."""
        self.commit_file("docs/DECISIONS.md", TABLE)
        p = sync(self.path, "--tier", "full")
        self.assertEqual(p.returncode, 0, p.stderr)
        text = (self.path / "docs/DECISIONS.md").read_text()
        self.assertIn("<!-- approval-quote-exempt-from: Newest row -->", text)
        run(["git", "add", "-A"], self.path)
        self.assertIn("No changes", sync(self.path, "--tier", "full").stdout)

    def test_sync_starter_tier_leaves_decisions_alone(self):
        """Prove: a starter project has no T6 check, so its docs/DECISIONS.md is not changed."""
        self.commit_file("docs/DECISIONS.md", TABLE)
        self.assertEqual(sync(self.path).returncode, 0)
        self.assertEqual((self.path / "docs/DECISIONS.md").read_text(), TABLE)

    def test_dod_group_off_by_default(self):
        """Prove: with no `dod-security: on` line, the sync adds no DoD file (fleet v2 DEC 4: ICF-Source; the shared
        synced repo; read only)."""
        self.assertEqual(self.first_sync.returncode, 0)
        for rel in ("SECURITY.md", ".github/dependabot.yml", ".github/workflows/security.yml"):
            self.assertFalse((self.synced / rel).exists(), rel)

    def test_dod_group_on_adds_missing_files_only(self):
        """Prove: `dod-security: on` adds the missing DoD files, keeps a project's own copy, and locks none."""
        self.commit_file(".check", "dod-security: on\n")
        self.commit_file(".github/workflows/security.yml", "name: own scan\n")
        p = sync(self.path)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue((self.path / "SECURITY.md").is_file())
        self.assertTrue((self.path / ".github/dependabot.yml").is_file())
        self.assertEqual((self.path / ".github/workflows/security.yml").read_text(), "name: own scan\n")
        lock = json.loads((self.path / ".check.lock").read_text())
        for rel in ("SECURITY.md", ".github/dependabot.yml", ".github/workflows/security.yml"):
            self.assertNotIn(rel, lock["files"])
        self.assertIn(".github/workflows/security.yml: kept; it differs from the kit's file", p.stdout)

    def test_dod_copy_of_an_earlier_kit_version_is_replaced(self):
        """Prove: a DoD copy equal to an earlier kit version is replaced; an edited copy is kept with a note."""
        sys.path.insert(0, str(KIT / "scripts"))
        from sync_baseline import dod_files
        base = self.path / "kit"
        base.mkdir()
        new_repo(base)
        for text in ("v1\n", "v2\n"):
            (base / "a.yml").write_text(text)
            (base / "b.yml").write_text(text)
            run(["git", "add", "-A"], base)
            run(GIT + ["commit", "-q", "-m", text], base)
        root = self.path / "proj"
        root.mkdir()
        (root / ".check").write_text("dod-security: on\n")
        (root / "a.yml").write_text("v1\n")
        (root / "b.yml").write_text("v1 tuned\n")
        new, notes = dod_files(base, root, ["a.yml", "b.yml", "c.yml"])
        self.assertEqual(new, {"a.yml": "v2\n"})
        self.assertEqual(len(notes), 2, notes)
        self.assertIn("a.yml: the project's copy is an earlier kit version", notes[0])
        self.assertIn("b.yml: kept; it differs from the kit's file (this project changed it)", notes[1])
        (root / "a.yml").write_text("v2\n")
        self.assertEqual(dod_files(base, root, ["a.yml"]), ({}, []), "the kit's own text: no change, no note")
        (root / ".check").write_text("dod-security: off\n")
        self.assertEqual(dod_files(base, root, ["a.yml", "c.yml"]), ({}, []), "the key off: nothing")

    def test_mode_cached_writes_mode_and_skips_untracked_scripts(self):
        """Prove: --mode cached writes mode=cached in .check.lock, skips untracked scripts, and hashes them from base."""
        p = sync(self.path, "--mode", "cached")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        lock = json.loads((self.path / ".check.lock").read_text())
        self.assertEqual(lock.get("mode"), "cached")
        self.assertTrue((self.path / "scripts/kit").is_file())
        self.assertTrue((self.path / "scripts/check.sh").is_file())
        self.assertFalse((self.path / "scripts/check_lock.py").exists())
        self.assertIn("scripts/check_lock.py", lock["files"])
        # LEV-1: the SessionStart hook calls these before any kit install, so a cached project keeps them in git.
        self.assertTrue((self.path / "scripts/checkin_clones.sh").is_file())
        self.assertTrue((self.path / "scripts/session_checkin.sh").is_file())

    def test_pylintrc_reported_as_leftover_moved_file(self):
        """Prove: .pylintrc is no longer copied and an existing .pylintrc is reported as a leftover moved file."""
        self.commit_file(".pylintrc", "[MAIN]\n")
        p = sync(self.path)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn(".pylintrc", p.stdout)
        lock = json.loads((self.path / ".check.lock").read_text())
        self.assertNotIn(".pylintrc", lock["files"])


class PackageData(unittest.TestCase):
    """The kit package holds each scripts/ file that a sync names: a project in cached mode gets its kit scripts from the package."""

    def test_each_synced_script_is_in_the_package(self):
        """pyproject.toml package-data (or .py) matches every scripts/ path of COPY_FILES and ADVANCED_FILES."""
        import sync_baseline
        line = next(x for x in (KIT / "pyproject.toml").read_text(encoding="utf-8").splitlines() if x.startswith("archimedes_kit = ["))
        patterns = ["*.py", *json.loads(line.split("=", 1)[1])]
        names = [f[len("scripts/"):] for f in (*sync_baseline.COPY_FILES, *sync_baseline.ADVANCED_FILES) if f.startswith("scripts/")]
        lost = [n for n in names if not any(p.count("/") == n.count("/") and fnmatch.fnmatch(n, p) for p in patterns)]
        self.assertGreater(len(names), 20)
        self.assertEqual(lost, [], "add these files to package-data in pyproject.toml")


class PluginSkills(unittest.TestCase):
    """skills_mode "plugin" leaves out only the skills that the plugin ships (PLUGIN_SKILLS)."""

    def test_app_ui_skill_has_the_approved_ui_text(self):
        """Prove: the app-ui skill does not tell an agent the old rules of the UI standard (part 8)."""
        text = (Path(__file__).resolve().parents[1] / ".claude/skills/app-ui/SKILL.md").read_text(encoding="utf-8").lower()
        for old in ("no app logo", "sentence case for headings"):
            self.assertNotIn(old, text)

    def test_plugin_mode_drops_only_plugin_skills(self):
        """Prove: delegate and audit sub-files are plugin skills; deliver, app-ui, round and verify are not."""
        import sync_baseline as sb
        for rel in (".claude/skills/delegate/SKILL.md", ".claude/skills/audit/full-audit.md",
                    ".claude/skills/instructions/SKILL.md"):
            self.assertTrue(sb.plugin_skill(rel), rel)
        for rel in (".claude/skills/deliver/SKILL.md", ".claude/skills/app-ui/SKILL.md", ".claude/skills/round/SKILL.md",
                    ".claude/skills/verify/measure.mjs", ".claude/skills/auditx/SKILL.md", "scripts/check.sh"):
            self.assertFalse(sb.plugin_skill(rel), rel)

    def test_every_plugin_skill_is_a_kit_skill(self):
        """Prove: each name in PLUGIN_SKILLS is a skill folder of the kit (a typo would copy nothing less)."""
        import sync_baseline as sb
        for name in sb.PLUGIN_SKILLS:
            self.assertTrue((KIT / ".claude/skills" / name / "SKILL.md").is_file(), name)


class ApplyOwner(unittest.TestCase):
    """apply_owner follows BASELINE_OWNER (fleet v2 DEC 2): the baseline word is swapped, other words stay."""

    def test_decisions_marker_added_above_the_table(self):
        """Prove: a Decisions table with no marker gets the line with the newest row's Decision cell, above the header row."""
        sys.path.insert(0, str(KIT / "scripts"))
        import sync_baseline as sb
        got = sb.decisions_marker(TABLE)
        self.assertIn("\n<!-- approval-quote-exempt-from: Newest row -->\n\n| Date | Decision | By |\n", got)
        self.assertEqual(sb.decisions_marker(got), got, "a second run changes nothing")
        self.assertEqual(sb.decisions_marker("# D\n\n## Decisions\n\n| Date | Decision | By |\n|---|---|---|\n"),
                         "# D\n\n## Decisions\n\n| Date | Decision | By |\n|---|---|---|\n", "no row: no marker")
        self.assertEqual(sb.decisions_marker("# No table\n"), "# No table\n")
        untitled = TABLE.replace("## Decisions", "Text under the title.")
        self.assertIn("\n<!-- approval-quote-exempt-from: Newest row -->\n\n| Date | Decision | By |\n",
                      sb.decisions_marker(untitled), "no '## Decisions': the Date | Decision | By table gets the marker")
        self.assertEqual(sb.decisions_marker("# D\n\n| Name | Value |\n|---|---|\n| a | b |\n"),
                         "# D\n\n| Name | Value |\n|---|---|\n| a | b |\n", "another table: no marker")
        scope = "# D\n\n| Date | Scope | Decision | Replaces |\n|---|---|---|---|\n| 2026-11-25 | Kit sync | By: the Administrator. New text. | - |\n"
        self.assertIn("\n<!-- approval-quote-exempt-from: By: the Administrator. New text. -->\n\n| Date | Scope |",
                      sb.decisions_marker(scope), "a Date | Scope | Decision table: the marker names the Decision cell")
        empty = "# D\n\n| Date | Decision | By |\n|---|---|---|\n\n| Name | Value |\n|---|---|\n| a | b |\n"
        self.assertEqual(sb.decisions_marker(empty), empty, "an empty Decisions table: no marker from a later table")

    def swap(self, base, text, owner):
        """apply_owner(text, owner) with BASELINE_OWNER set to base for this call."""
        sys.path.insert(0, str(KIT / "scripts"))
        import sync_baseline as sb
        saved, sb.BASELINE_OWNER = sb.BASELINE_OWNER, base
        try:
            return sb.apply_owner(text, owner)
        finally:
            sb.BASELINE_OWNER = saved

    def test_each_baseline_and_role(self):
        """Prove: for the old and the new baseline word, each role word replaces it; near words stay."""
        for base in ("the Administrator", "the Administrator"):
            word = base.split(" ", 1)[1]
            text = f"The {word} decides. Ask the {word}'s OK. The {word}ship and a running {word.lower()}s stay."
            for owner in ("the Administrator", "the Administrator", "the Administrator"):
                got = self.swap(base, text, owner)
                cap = owner[:1].upper() + owner[1:]
                self.assertTrue(got.startswith(f"{cap} decides. Ask {owner}'s OK."), (base, owner, got))
                self.assertIn(f"The {word}ship", got)

    def test_no_owner_rename_preserves_first_use(self):
        """Prove: docs/FIRST_USE.md stays in NO_OWNER_RENAME during sync with custom owners."""
        sys.path.insert(0, str(KIT / "scripts"))
        import sync_baseline as sb
        self.assertIn("docs/FIRST_USE.md", sb.NO_OWNER_RENAME)
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            new_repo(proj)
            p = py("sync_baseline.py", "--baseline", str(KIT), "--name", "Demo", "--repo", "org/demo", "--purpose", "A demo.",
                   "--timezone", "UTC", "--owner", "the administrator", "--tier", "full", "--apply", cwd=proj)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("the Administrator", (proj / "docs/FIRST_USE.md").read_text(encoding="utf-8"))

    def test_marks_stay_and_shell_leftovers_named(self):
        """Prove (kit 2c + Option 3): a sync leaves the app's marks where the Anax page assembler reads them
        (app/src/marks/<mark>/, assets/logo/), copies no app shell, assembler, UI check or UI standards, and names
        an old copy of each for deletion by hand."""
        marks = ("app/src/marks/core/core-usaf-light.svg", "app/src/marks/core/core-usaf.svg", "assets/logo/core-app-blue.svg")
        old = ("scripts/build_app_html.py", "scripts/check_app_ui.py", "docs/templates/app-shell/shell-runtime.js",
               "docs/standards/app-ui-standard.md", "docs/standards/app-layout-rules.md")
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            new_repo(proj)
            for rel in marks + old:
                (proj / rel).parent.mkdir(parents=True, exist_ok=True)
                (proj / rel).write_text("<svg/>\n" if rel.endswith(".svg") else "old\n", encoding="utf-8")
            commit_all(proj)
            p = py("sync_baseline.py", "--baseline", str(KIT), "--name", "Demo", "--repo", "org/demo", "--purpose", "A demo.",
                   "--timezone", "UTC", "--owner", "the administrator", "--tier", "full", "--apply", cwd=proj)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            for rel in marks:
                self.assertEqual((proj / rel).read_text(encoding="utf-8"), "<svg/>\n", rel)
            for rel in old:
                self.assertEqual((proj / rel).read_text(encoding="utf-8"), "old\n", rel)
                self.assertIn(rel, p.stdout)
            for rel in ("scripts/check_app_layout.py", "scripts/check_app_playwright.py", "scripts/ui_shots.py",
                        "docs/templates/app-shell/palette.css"):
                self.assertFalse((proj / rel).exists(), rel)
            lock = json.loads((proj / ".check.lock").read_text(encoding="utf-8"))
            self.assertNotIn("docs/standards/app-ui-standard.md", lock["files"])
            self.assertNotIn("docs/standards/app-layout-rules.md", lock["files"])

    def test_fulcrum_not_synced_and_named_as_leftover(self):
        """Prove (Fulcrum retired, 2026-12-17): a sync copies and locks no Fulcrum file, and names an old copy in an
        app and in Anax for deletion by hand without changing it."""
        fulcrum = ("docs/brand/fulcrum.css", "docs/brand/fulcrum.json")
        for repo in ("org/demo", "rhope-ops/anax"):
            with tempfile.TemporaryDirectory() as tmp:
                proj = Path(tmp)
                new_repo(proj)
                for rel in fulcrum:
                    (proj / rel).parent.mkdir(parents=True, exist_ok=True)
                    (proj / rel).write_text("old\n", encoding="utf-8")
                commit_all(proj)
                p = py("sync_baseline.py", "--baseline", str(KIT), "--name", "Demo", "--repo", repo, "--purpose", "A demo.",
                       "--timezone", "UTC", "--owner", "the administrator", "--tier", "full", "--apply", cwd=proj)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                line = next((ln for ln in p.stdout.splitlines() if ln.startswith("These files moved")), "")
                lock = json.loads((proj / ".check.lock").read_text(encoding="utf-8"))
                for rel in fulcrum:
                    self.assertIn(rel, line, (repo, rel))
                    self.assertEqual((proj / rel).read_text(encoding="utf-8"), "old\n", (repo, rel))
                    self.assertNotIn(rel, lock["files"], (repo, rel))

    def test_unused_files_not_synced(self):
        """Prove (plan 2026-12-17-sync-skip-unused.md): an engine repo (engine/app_html.py and tools/check_app_ui.py)
        with no Schima lock gets no anax_stub.py, anax_warm.py or schima_stub.py (copied, locked, or expected by drift);
        a tracked copy stays synced and locked; a repo with a Schima lock and only engine/app_html.py gets all 3."""
        three = ("scripts/anax_stub.py", "scripts/anax_warm.py", "scripts/schima_stub.py")
        sync = ("sync_baseline.py", "--baseline", str(KIT), "--name", "Demo", "--repo", "org/demo", "--purpose", "A demo.",
                "--timezone", "UTC", "--owner", "the administrator", "--tier", "full", "--apply")
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            new_repo(proj)
            for rel in ("engine/app_html.py", "tools/check_app_ui.py"):
                (proj / rel).parent.mkdir(parents=True, exist_ok=True)
                (proj / rel).write_text("# engine\n", encoding="utf-8")
            commit_all(proj)
            p = py(*sync, cwd=proj)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            lock = json.loads((proj / ".check.lock").read_text(encoding="utf-8"))
            for rel in three:
                self.assertNotIn(rel, lock["files"], rel)
                self.assertFalse((proj / rel).exists(), rel)
            sys.path.insert(0, str(KIT / "scripts"))
            import drift
            rows = {r[1] for r in drift.file_rows(proj, KIT, "full", "the administrator")}
            self.assertFalse(set(three) & rows, "drift expects no file the repo cannot use")
        with tempfile.TemporaryDirectory() as tmp:  # a tracked copy stays synced and locked
            proj = Path(tmp)
            new_repo(proj)
            for rel in ("engine/app_html.py", "tools/check_app_ui.py"):
                (proj / rel).parent.mkdir(parents=True, exist_ok=True)
                (proj / rel).write_text("# engine\n", encoding="utf-8")
            (proj / "scripts").mkdir(exist_ok=True)
            shutil.copy(KIT / "scripts/schima_stub.py", proj / "scripts/schima_stub.py")
            commit_all(proj)
            p = py(*sync, cwd=proj)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            lock = json.loads((proj / ".check.lock").read_text(encoding="utf-8"))
            self.assertIn("scripts/schima_stub.py", lock["files"])
            self.assertNotIn("scripts/anax_stub.py", lock["files"])
            self.assertNotIn("This repo cannot use", p.stdout)  # a tracked copy is not a leftover
        import sync_baseline as sb
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            subprocess.run(["git", "init", "-q", str(proj)], check=True)
            (proj / "engine").mkdir()
            (proj / "engine/app_html.py").write_text("# engine\n", encoding="utf-8")
            (proj / "scripts").mkdir()
            (proj / "scripts/schima.lock.json").write_text("{}", encoding="utf-8")
            self.assertEqual(sb.unused_here(proj), set())
            self.assertTrue(set(three) <= set(sb.tier_files("full", proj)[0]))
            self.assertTrue(set(three) <= set(sb.tier_files("full")[0]))  # no root: the full list (kit, new_app)

    def test_engine_repo_keeps_its_moved_files(self):
        """Prove (Option 3): a sync of rhope-ops/anax does not name the files Anax owns at the same path (the 2 UI
        standards, the 5 app-shell files, ui-before-after.md and the 6 UI-check files of kit v2.2.0) as leftovers, but still names an old
        scripts/ copy of a UI check; a sync of any other repo names all of them."""
        sys.path.insert(0, str(KIT / "scripts"))
        import sync_baseline as sb
        engine = sb.ENGINE_MOVED_FILES
        self.assertEqual(len(engine), 14)
        self.assertTrue(set(engine) <= set(sb.MOVED_FILES))
        stale = "scripts/check_app_ui.py"
        for repo, named in (("rhope-ops/anax", ()), ("org/demo", engine)):
            with tempfile.TemporaryDirectory() as tmp:
                proj = Path(tmp)
                new_repo(proj)
                for rel in (*engine, stale):
                    (proj / rel).parent.mkdir(parents=True, exist_ok=True)
                    (proj / rel).write_text("old\n", encoding="utf-8")
                commit_all(proj)
                p = py("sync_baseline.py", "--baseline", str(KIT), "--name", "Demo", "--repo", repo, "--purpose", "A demo.",
                       "--timezone", "UTC", "--owner", "the administrator", "--tier", "full", cwd=proj)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                line = next((ln for ln in p.stdout.splitlines() if ln.startswith("These files moved")), "")
                self.assertIn(stale, line, repo)
                self.assertEqual("Do not delete before you relock" in p.stdout, bool(named), repo)
                for rel in engine:
                    self.assertEqual(rel in line, rel in named, (repo, rel))


class SyncMergeCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Write a project with its own settings, .gitignore and old Arcs table, commit it and sync it, once for the
        class (speed: one sync, not one per case); the merge cases only read it."""
        cls._shared = tempfile.TemporaryDirectory()
        cls.merged_path = Path(cls._shared.name)
        new_repo(cls.merged_path)
        (cls.merged_path / ".claude").mkdir()
        (cls.merged_path / ".claude/settings.json").write_text(json.dumps(
            {"permissions": {"deny": ["Bash(rm -rf demo:*)"]}, "model": "demo-model"}))
        (cls.merged_path / ".gitignore").write_text("build/\n")
        (cls.merged_path / "docs").mkdir()
        (cls.merged_path / "docs/LOG.md").write_text("# Log\n\n| Arc | Span | Summary | Outcome |\n|---|---|---|---|\n"
                                                       "| A1 | May | Did it | Done |\n")
        commit_all(cls.merged_path)
        cls.merged = sync(cls.merged_path)

    @classmethod
    def tearDownClass(cls):
        """Delete the shared merged repo."""
        cls._shared.cleanup()

    def setUp(self):
        """Make an empty temporary git repo with a .claude folder."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name)
        new_repo(self.path)
        (self.path / ".claude").mkdir()

    def test_merge_settings_keeps_project_parts(self):
        """Prove: the settings keep the project deny rule and setting, and gain the kit deny rules and hooks."""
        self.assertEqual(self.merged.returncode, 0)
        settings = json.loads((self.merged_path / ".claude/settings.json").read_text())
        self.assertIn("Bash(rm -rf demo:*)", settings["permissions"]["deny"])
        self.assertGreater(len(settings["permissions"]["deny"]), 1)
        self.assertEqual(settings["model"], "demo-model")
        self.assertIn("hooks", settings)

    def test_merge_gitignore_puts_kit_lines_first(self):
        """Prove: the kit .gitignore lines go above the project lines, which stay."""
        self.assertEqual(self.merged.returncode, 0)
        ignore = (self.merged_path / ".gitignore").read_text().splitlines()
        self.assertIn("build/", ignore)
        self.assertLess(ignore.index(".env"), ignore.index("build/"))

    def test_merge_arcs_adds_story_columns(self):
        """Prove: an old 4-column Arcs table gets the story columns and keeps its rows."""
        self.assertEqual(self.merged.returncode, 0)
        log = (self.merged_path / "docs/LOG.md").read_text()
        self.assertIn("Problem", log)
        self.assertIn("| A1 | May | Did it | - | - | Done | - |", log)

    def test_invalid_settings_json_is_refused(self):
        """Prove: invalid settings json is refused."""
        (self.path / ".claude/settings.json").write_text("{not json")
        commit_all(self.path)
        p = sync(self.path)
        self.assertEqual(p.returncode, 1)
        self.assertIn("settings.json is not valid JSON", p.stderr)
        self.assertEqual((self.path / ".claude/settings.json").read_text(), "{not json")
        self.assertFalse((self.path / ".check.lock").exists())


    def test_synced_check_lock_passes_gitleaks(self):
        """Prove: a synced .check.lock passes gitleaks with 0 findings, while a real secret in it still fails."""
        if not shutil.which("gitleaks"):
            self.skipTest("gitleaks not installed")
        lock_file = self.merged_path / ".check.lock"
        with tempfile.TemporaryDirectory() as scan_dir:
            scan_lock = Path(scan_dir) / ".check.lock"
            scan_lock.write_text(lock_file.read_text(encoding="utf-8"), encoding="utf-8")
            clean = subprocess.run(["gitleaks", "detect", "--no-git", "--source", ".", "--redact"],
                                   cwd=scan_dir, capture_output=True, text=True)
            self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
            lock = json.loads(scan_lock.read_text(encoding="utf-8"))
            lock["files"]["api_key"] = "ghp_" + "1234567890abcdef" * 2 + "1234"
            scan_lock.write_text(json.dumps(lock, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            dirty = subprocess.run(["gitleaks", "detect", "--no-git", "--source", ".", "--redact"],
                                   cwd=scan_dir, capture_output=True, text=True)
            self.assertEqual(dirty.returncode, 1, "gitleaks must still catch a real secret in .check.lock")

    def test_synced_scripts_within_200_chars(self):
        """Prove: scripts/check.sh and all synced kit scripts have zero lines longer than 200 characters (C4)."""
        long_lines = []
        for rel in sorted(p.relative_to(KIT).as_posix() for p in (KIT / "scripts").rglob("*")
                          if p.is_file() and p.suffix in (".sh", ".py")):
            for lineno, line in enumerate((KIT / rel).read_text(encoding="utf-8").splitlines(), 1):
                if len(line) > 200:
                    long_lines.append(f"{rel}:{lineno} ({len(line)} chars)")
        self.assertEqual(long_lines, [], f"C4 line length > 200: {long_lines}")

    def _assert_fuzz_settings(self, tmp, rng, idx):
        """Check merge_settings, own_part, and merge_lines invariants on one seeded case.

        Args:
            tmp: temporary directory Path for fixture JSON/ignore files.
            rng: seeded random.Random generator.
            idx: integer seed case index.

        Returns:
            Number of deterministic assertion evaluations executed.
        """
        b_deny = rng.sample(check_blocks.DENY, k=rng.randint(1, 3))
        p_deny = [f"Bash(proj_{idx}*)"]
        b_hooks = {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 scripts/check_content.py --hook"}]}]}
        p_hooks = {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "scripts/stop_check.py"}]},
                                  {"matcher": f"M_{idx}", "hooks": [{"type": "command", "command": f"echo {idx}"}]}]}
        bp, pp = tmp / f"sb_{idx}.json", tmp / f"sp_{idx}.json"
        bp.write_text(json.dumps({"permissions": {"deny": b_deny}, "hooks": b_hooks, "sandbox": {"enabled": True}}), encoding="utf-8")
        pp.write_text(json.dumps({"permissions": {"deny": p_deny}, "hooks": p_hooks}), encoding="utf-8")
        sync_merge.REPLACED_HOOKS.clear()
        merged = json.loads(sync_merge.merge_settings(bp, pp))
        self.assertEqual(merged["sandbox"], {"enabled": True})
        self.assertEqual(merged["permissions"]["deny"][:len(check_blocks.DENY)], check_blocks.DENY)
        self.assertIn(f"Bash(proj_{idx}*)", merged["permissions"]["deny"])
        self.assertEqual(sync_merge.changed_matchers(sync_merge.REPLACED_HOOKS, bp), [])
        gb, gp = tmp / f"gb_{idx}", tmp / f"gp_{idx}"
        gb.write_text("*.bak\n\n", encoding="utf-8")
        gp.write_text(f"build_{idx}/\n*.bak\n", encoding="utf-8")
        lines = sync_merge.merge_lines(gb, gp).splitlines()
        self.assertLessEqual(lines.count("*.bak"), 1)
        self.assertIn(f"build_{idx}/", lines)
        return 6

    def _assert_fuzz_markdown(self, rng, idx):
        """Check migrate_arcs and AGENTS.md header/tier/dod helpers on one seeded case.

        Args:
            rng: seeded random.Random generator.
            idx: integer seed case index.

        Returns:
            Number of deterministic assertion evaluations executed.
        """
        arc_in = f"# Log\n\n| Arc | Span | Summary | Outcome |\n| --- | --- | --- | --- |\n| A{idx} | D{idx} | work \\| x | ok |\n"
        arc_out = sync_merge.migrate_arcs(arc_in)
        self.assertIn("| Problem | Turning point | Outcome | Lesson |", arc_out)
        self.assertIn(f"| A{idx} | D{idx} | work \\| x | - | - | ok | - |", arc_out)
        tz = rng.choice(["UTC", "America/Chicago", "Europe/Berlin"])
        tier = rng.choice(["starter", "full", "Full"])
        short = rng.choice(["ShortA", "{{SHORT_NAME}}"])
        ag = (f"# App{idx} One: agent instructions\n- Repo: rhope-ops/app{idx}\n- Purpose: Demo {idx}\n"
              f"- Time zone: {tz}\n- Short name: {short}\n- Tier: {tier}\n```md\n## Fenced\n```\n"
              f"## Rules\n<!-- starter -->\nSTARTER_BODY\n<!-- /starter -->\n<!-- full -->\nFULL_BODY\n<!-- /full -->\n"
              f"<!-- dod -->\nDOD_BODY\n<!-- /dod -->\n## End\nx\n")
        self.assertEqual(sync_merge.find_heading(ag, "## Fenced"), -1)
        self.assertEqual(sync_merge.header_values(ag), (f"App{idx} One", f"rhope-ops/app{idx}", f"Demo {idx}"))
        self.assertTrue(sync_merge.valid_timezone(sync_merge.header_timezone(ag)))
        self.assertEqual(sync_merge.header_short_name(ag, f"App{idx} One"), f"App{idx}" if short.startswith("{{") else short)
        self.assertEqual(sync_merge.header_tier(ag), tier.lower())
        t_out = sync_merge.apply_tier(ag, tier.lower())
        self.assertNotIn(f"<!-- {tier.lower()} -->", t_out)
        self.assertNotIn("STARTER_BODY\n" if tier.lower() == "full" else "FULL_BODY\n", t_out)
        d_out = sync_merge.apply_dod(t_out, idx % 2 == 0)
        self.assertNotIn("<!-- dod -->", d_out)
        if idx % 2 != 0:
            self.assertNotIn("DOD_BODY\n", d_out)
        return 10

    def test_sync_merge_deterministic_fuzz(self):
        """Prove: sync_merge helpers hold behavioral invariants across 1,600 seeded evaluations."""
        rng = random.Random(20261206)
        evals = 0
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            for idx in range(100):
                evals += self._assert_fuzz_settings(tmp, rng, idx)
                evals += self._assert_fuzz_markdown(rng, idx)
        self.assertGreaterEqual(evals, 1000)


if __name__ == "__main__":
    unittest.main()
