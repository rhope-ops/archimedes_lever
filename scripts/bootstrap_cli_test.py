"""The command line of scripts/bootstrap.sh, tested as a process.

What it proves: in a copy of the kit (tracked files only) in a temporary git repo, bootstrap fills the placeholders,
renames the Administrator word, writes README.md, .check.state.json and .check.lock, deletes the kit-only files and itself, and
leaves a repo whose lock verifies and whose check needs no kit-only script it deleted; it refuses
a wrong argument count, a bad tier and a bad owner name, and changes nothing then. It needs perl and bash, and no network.
Inputs:  none (each case builds a temporary git repo and runs the script by its command line, never by import).
Outputs: unittest results.
Run:     python3 -m unittest discover -s scripts -p 'bootstrap_cli_test.py'
Network: none (the baseline is this checkout, a local folder).
Writes: temporary folders only.
Credentials: none.
"""
import ast
import fnmatch
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from sync_test import GIT, KIT, new_repo, py, run  # the shared CLI test helpers


def kit_copy(path):
    """Copy the tracked files of the kit into path and commit them, as a new project made from the template."""
    names = run(["git", "ls-files", "-z"], KIT).stdout.split("\0")
    for rel in filter(None, names):
        if (KIT / rel).is_file():
            (path / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(KIT / rel, path / rel, follow_symlinks=False)
    new_repo(path)
    run(["git", "add", "-A"], path)
    run(GIT + ["commit", "-q", "-m", "template"], path)


def deleted_scripts(project):
    """The kit's tracked files under scripts/ that the bootstrapped project at project no longer has."""
    names = run(["git", "ls-files", "-z", "scripts"], KIT).stdout.split("\0")
    return {rel for rel in names if rel and not (project / rel).exists()}


def needs_deleted(project, gone):
    """Each place where the project's full check needs a deleted kit-only script: "file: what".

    Two kinds: a self-test that check.sh runs (its file is present, scripts/check.sh "selftest": an absent file is
    skipped, as is a call behind a same-line `[ -f PATH ] &&` for a deleted PATH) and that names a deleted script
    among its dependencies or in its command; and a remaining Python script that imports a deleted module.
    Limit: it trusts the dependency lists of check.sh; the run of check.sh itself in a bootstrapped project is the
    full proof.

    Args:
        project: the bootstrapped project (a Path).
        gone: the repo-relative paths of the kit scripts that bootstrap deleted (deleted_scripts).

    Returns:
        A list of finding lines; empty when the check needs no deleted script.
    """
    found = []
    stems = {Path(g).stem for g in gone if g.endswith(".py")}
    text = (project / "scripts/check.sh").read_text().replace("\\\n", " ")
    for line in text.splitlines():
        m = re.search(r"\bselftest\s+(\S+)\s+(\S+)(.*?)\s--\s(.*)", line.split(" # ")[0])
        if not m or line.lstrip().startswith("#") or "$" in m.group(2) or not (project / m.group(2)).exists():
            continue
        if any(g in gone for g in re.findall(r"\[ -f (\S+) \] &&", line)):
            continue  # a same-line guard skips the call where that file is absent
        for word in (m.group(3) + " " + m.group(4)).split():
            if word in gone:
                found.append(f"scripts/check.sh: self-test {m.group(1)} needs {word}")
    for f in sorted((project / "scripts").glob("*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        top = set(tree.body)
        for node in ast.walk(tree):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            for mod in mods:
                stem = mod.split(".")[0]
                if stem in stems and (node in top or not stem.endswith("_test")):
                    found.append(f"scripts/{f.name}:{node.lineno}: imports {mod}")
    return found


class BootstrapCli(unittest.TestCase):
    def setUp(self):
        """Make a temporary git repo that holds a copy of the kit."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name)
        kit_copy(self.path)

    def boot(self, *args):
        """Run scripts/bootstrap.sh in the project with these arguments."""
        return run(["bash", "scripts/bootstrap.sh", *args], self.path)

    def test_wrong_argument_count_is_refused(self):
        """Prove: wrong argument count is refused."""
        p = self.boot("Only One")
        self.assertEqual(p.returncode, 1)
        self.assertIn("usage:", p.stderr)
        self.assertTrue((self.path / "scripts/bootstrap.sh").exists())

    def test_bad_tier_and_bad_owner_are_refused(self):
        """Prove: bad tier and bad owner are refused."""
        p = self.boot("Demo App", "org/demo", "A demo.", "the administrator", "UTC", "middle")
        self.assertEqual(p.returncode, 1)
        self.assertIn("use starter or full", p.stderr)
        p = self.boot("Demo App", "org/demo", "A demo.", "bad;name")
        self.assertEqual(p.returncode, 1)
        self.assertIn("owner name", p.stderr)
        self.assertTrue((self.path / "scripts/bootstrap.sh").exists())

    def test_bad_time_zone_is_refused(self):
        """Prove: bad time zone is refused."""
        p = self.boot("Demo App", "org/demo", "A demo.", "the administrator", "Mars/Base")
        self.assertEqual(p.returncode, 1)
        self.assertIn("not a known IANA name", p.stderr)

    def starter(self):
        """Run a starter bootstrap with the role owner and return the finished process."""
        return self.boot("Demo App", "org/demo", "A demo.", "the administrator", "UTC", "starter")

    def test_starter_run_fills_template(self):
        """Prove: a starter run fills the placeholders, renames the Administrator word and writes README.md."""
        p = self.starter()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Done.", p.stdout)
        agents = (self.path / "AGENTS.md").read_text()
        for want in ("# Demo App: agent instructions", "- Repo: org/demo", "- Owner: the administrator"):
            self.assertIn(want, agents)
        self.assertNotIn("{{", agents)
        self.assertIn("the administrator", (self.path / ".claude/skills/deliver/SKILL.md").read_text())
        self.assertTrue((self.path / "README.md").read_text().startswith("# Demo App\n\nA demo."))
        readme = (self.path / "README.md").read_text()
        sections = [line for line in readme.splitlines() if line.startswith("### ")]
        self.assertEqual(sections, ["### 🔺 Summary", "### 🔺 How it works", "### 🔺 Limitations", "### 🔺 Safety", "### 🔺 Files"],
                         "the README layout of .claude/skills/deliver/SKILL.md Project identity (7)")
        self.assertIn("> [!NOTE]", readme)
        self.assertIn("> Have concerns?", readme)

    def test_starter_run_removes_kit_files(self):
        """Prove: a starter run deletes the kit-only files and the script itself."""
        self.assertEqual(self.starter().returncode, 0)
        for gone in ("scripts/bootstrap.sh", "scripts/sync_baseline.py", "scripts/drift.py", "KIT_VERSION", "docs/FILES.md", "docs/tools.md",
                     "scripts/sync_test.py", "scripts/synced_hooks_test.py", "scripts/check_sh_test.sh",
                     "scripts/bootstrap_cli_test.py", "docs/threat-model.md",
                     "scripts/kit_package.py", "pyproject.toml", ".github/workflows/release.yml", "docs/reviews/archive-index.md",
                     "docs/fleet.md", "docs/account-skills", "docs/assets",
                     "SECURITY.md", ".github/dependabot.yml", ".github/workflows/security.yml"):  # DoD group: key off
            self.assertFalse((self.path / gone).exists(), gone)

    def test_kit_docs_of_check_sh_are_deleted(self):
        """Prove: each kit file that check.sh kit_doc names (its docs-only full lane then skips the kit-tree self-tests)
        is gone after bootstrap, so no project file and no synced file holds its text."""
        text = (KIT / "scripts/check.sh").read_text()
        body = text[text.index("kit_doc() {"):]
        body = body[:body.index("\n}\n")]
        pats = [p for line in body.splitlines() if line.strip().endswith(") return 0 ;;")
                for p in line.strip().split(")")[0].split("|")]
        self.assertIn("docs/reviews/*", pats)
        names = [n for n in run(["git", "ls-files", "-z"], KIT).stdout.split("\0") if n]
        kit_docs = [n for n in names if n != "docs/reviews/README.md" and any(fnmatch.fnmatchcase(n, p) for p in pats)]
        self.assertTrue(kit_docs)
        self.assertEqual(self.starter().returncode, 0)
        self.assertEqual([n for n in kit_docs if (self.path / n).exists()], [])

    def test_check_needs_no_deleted_kit_script(self):
        """Prove: in both tiers, the project's full check runs no self-test and imports no script that bootstrap deleted."""
        for tier in ("starter", "full"):
            with self.subTest(tier=tier), tempfile.TemporaryDirectory() as d:
                project = Path(d)
                kit_copy(project)
                args = ["Demo App", "org/demo", "A demo.", "the administrator", "UTC", tier]
                p = run(["bash", "scripts/bootstrap.sh", *args], project)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                gone = deleted_scripts(project)
                self.assertIn("scripts/sync_baseline.py", gone)  # the scan has kit-only scripts to look for
                self.assertEqual(needs_deleted(project, gone), [])

    def test_check_self_test_says_kit_only(self):
        """Prove: in a project (no check_sh_test.sh), scripts/check.sh --test says it is kit only and exits 0."""
        self.assertEqual(self.starter().returncode, 0)
        p = run(["bash", "scripts/check.sh", "--test"], self.path)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("kit only", p.stdout)

    def lock_commit(self):
        """The "commit" that .check.lock of the project records."""
        return json.loads((self.path / ".check.lock").read_text())["commit"]

    def test_lock_records_kit_main_in_a_clone_start(self):
        """Prove: in the clone start (docs/FIRST_USE.md step 2: kit-main, then an orphan main), the lock records kit-main."""
        kit_sha = run(["git", "rev-parse", "HEAD"], self.path).stdout.strip()
        run(["git", "branch", "-m", "main", "kit-main"], self.path)
        run(["git", "checkout", "-q", "--orphan", "main"], self.path)
        self.assertEqual(self.starter().returncode, 0)
        self.assertEqual(self.lock_commit(), kit_sha)

    def test_lock_records_unknown_without_kit_history(self):
        """Prove: with no kit-main (a "Use this template" repo), the lock records unknown, not the project's own commit."""
        self.assertEqual(self.starter().returncode, 0)
        self.assertEqual(self.lock_commit(), "unknown")

    def boot_with_kit_commit(self, value):
        """Run a starter bootstrap with KIT_COMMIT set to value; return the finished process."""
        args = ["bash", "scripts/bootstrap.sh", "Demo App", "org/demo", "A demo.", "the administrator", "UTC", "starter"]
        return subprocess.run(args, cwd=self.path, env={**os.environ, "KIT_COMMIT": value}, capture_output=True,
                              text=True, check=False)

    def test_lock_records_a_given_kit_commit(self):
        """Prove: KIT_COMMIT names the kit commit that the lock records (in full)."""
        sha = run(["git", "rev-parse", "HEAD"], self.path).stdout.strip()
        p = self.boot_with_kit_commit(sha[:12])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.lock_commit(), sha)

    def test_bad_kit_commit_stops_before_a_write(self):
        """Prove: a KIT_COMMIT that is not a commit stops bootstrap with a message, and the tree is unchanged."""
        p = self.boot_with_kit_commit("f" * 40)
        self.assertEqual(p.returncode, 1)
        self.assertIn("is not a commit", p.stderr)
        self.assertEqual(run(["git", "status", "--porcelain"], self.path).stdout, "")

    def set_dod(self, value):
        """Add a `dod-security:` line to the template's .check and commit it (bootstrap reads the committed tree)."""
        with open(self.path / ".check", "a") as f:
            f.write(f"dod-security: {value}\n")
        run(["git", "add", "-A"], self.path)
        run(GIT + ["commit", "-q", "-m", "dod"], self.path)

    def test_dod_on_keeps_the_dod_group(self):
        """Prove: with `dod-security: on` the DoD group stays; the kit's threat model still goes."""
        self.set_dod("on")
        self.assertEqual(self.starter().returncode, 0)
        for kept in ("SECURITY.md", ".github/dependabot.yml", ".github/workflows/security.yml"):
            self.assertTrue((self.path / kept).is_file(), kept)
        self.assertFalse((self.path / "docs/threat-model.md").exists())

    def test_dod_typo_stops(self):
        """Prove: a `dod-security:` value other than on or off stops bootstrap with a message, before it says Done."""
        self.set_dod("maybe")
        p = self.starter()
        self.assertEqual(p.returncode, 1)
        self.assertIn("dod-security", p.stderr)
        self.assertNotIn("Done.", p.stdout)
        self.assertEqual(run(["git", "status", "--porcelain"], self.path).stdout, "", "the tree is unchanged, so a rerun works")

    def test_role_word_reaches_every_synced_file(self):
        """Prove: with another role, no kit file keeps the baseline word (a sync right after bootstrap changes nothing)."""
        self.assertEqual(self.starter().returncode, 0)
        left = [str(f.relative_to(self.path)) for f in self.path.rglob("*") if f.is_file() and ".git" not in f.parts and f.suffix != ".pyc"
                and f.name not in ("FIRST_USE.md", "first_use_check.py", "DECISIONS.md")
                and "the Administrator" in f.read_text(errors="replace")]
        self.assertEqual(left, [])

    def test_starter_run_writes_state_and_valid_lock(self):
        """Prove: a starter run writes .check.state.json and a .check.lock that verifies."""
        self.assertEqual(self.starter().returncode, 0)
        state = json.loads((self.path / ".check.state.json").read_text())
        self.assertEqual(state["code_standard"], {"debt": {}})
        v = py("check_lock.py", "--verify", "--project", str(self.path), cwd=self.path)
        self.assertEqual(v.returncode, 0, v.stdout)


if __name__ == "__main__":
    unittest.main()
