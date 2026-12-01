#!/usr/bin/env python3
"""Check that only a release changes KIT_VERSION or docs/CHANGELOG.md (kit only).

Usage:
    python3 scripts/release_guard.py [FOLDER]   # check a repo against origin/main (scripts/check.sh "release guard")
    python3 scripts/release_guard.py --test     # self-test; prints RELEASE GUARD TEST PASS

Inputs: the git diff from the merge base of HEAD and origin/main to the working tree, and the files in docs/changes/.
The check is on only in a repo that has the folder docs/changes/ (the kit); elsewhere it prints a SKIP line and exits 0.
Rule (2026-12-01, docs/DECISIONS.md; deliver skill "Change notes"): a kit pull request that is not a release does not change
KIT_VERSION or docs/CHANGELOG.md; it adds a note in docs/changes/. A release collects every note into one CHANGELOG row,
sets KIT_VERSION and deletes the notes.
Checks: when KIT_VERSION or docs/CHANGELOG.md differs from the merge base, the same diff deletes at least one note
(docs/changes/*.md other than README.md) and no note is left.
Outputs: one line per finding, then `RELEASE GUARD PASS` (exit 0) or `RELEASE GUARD FAIL: <n> findings` (exit 1).
Prevents: two sessions in parallel that pick the same version (2026-12-01: PR 299 took 23.0.0 while another branch also
planned 23.0.0 and had to move to 24.0.0 in a 14-file merge conflict).
Network: none (reads the local origin/main ref).
Writes: nothing (the self-test: temporary folders).
Credentials: none.
"""
import argparse
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
NOTES = "docs/changes"
GUARDED = ("KIT_VERSION", "docs/CHANGELOG.md")


def git(root, *args):
    """Run git in root and return its stripped stdout ("" on failure)."""
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return r.stdout.strip() if r.returncode == 0 else ""


def is_note(rel):
    """True for a change note path: docs/changes/<name>.md, not the folder's README.md."""
    p = pathlib.PurePosixPath(rel)
    return str(p.parent) == NOTES and p.suffix == ".md" and p.name != "README.md"


def findings(root, base_ref="origin/main"):
    """Return (skip_reason or None, list of finding texts) for the repo in root.

    Args:
        root: the repo folder (a Path).
        base_ref: the ref to compare with (its merge base with HEAD).

    Returns:
        (None, findings) when the check ran; (reason, []) when it is skipped.
    """
    if not (root / NOTES).is_dir():
        return f"no {NOTES}/ folder (the check is for the kit)", []
    base = git(root, "merge-base", "HEAD", base_ref)
    if not base:
        return f"no merge base with {base_ref}", []
    changed = {}
    for line in git(root, "diff", "--name-status", "--no-renames", base, "--").splitlines():
        status, _, rel = line.partition("\t")
        changed[rel] = status[:1]
    touched = [g for g in GUARDED if g in changed]
    if not touched:
        return None, []
    deleted = [r for r, s in changed.items() if s == "D" and is_note(r)]
    left = sorted(str(p.relative_to(root).as_posix()) for p in (root / NOTES).glob("*.md") if is_note(p.relative_to(root).as_posix()))
    out = []
    if not deleted:
        out.append(f"{', '.join(touched)} changed, but no note in {NOTES}/ is deleted: only a release changes them; add a note "
                   f"in {NOTES}/ instead (deliver skill \"Change notes\")")
    elif left:
        out.append(f"release: {len(left)} note(s) left in {NOTES}/ ({', '.join(left)}): a release collects and deletes every note")
    return None, out


def main(argv=None):
    """Run the check on a folder and print the result; return the exit code."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", nargs="?", default=str(ROOT))
    ap.add_argument("--test", action="store_true", help="run the self-test")
    args = ap.parse_args(argv)
    if args.test:
        return selftest()
    skip, found = findings(pathlib.Path(args.folder).resolve())
    if skip:
        print(f"SKIP  release guard: {skip}")
        return 0
    for f in found:
        print(f)
    print(f"RELEASE GUARD FAIL: {len(found)} findings" if found else "RELEASE GUARD PASS")
    return 1 if found else 0


def selftest():
    """Build temporary repos for each case and check the result; print RELEASE GUARD TEST PASS."""
    def repo(tmp):
        root = pathlib.Path(tmp)
        for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.invalid"], ["config", "user.name", "t"]):
            git(root, *a)
        (root / NOTES).mkdir(parents=True)
        (root / NOTES / "README.md").write_text("format\n")
        (root / "KIT_VERSION").write_text("1.0.0\n")
        (root / "docs/CHANGELOG.md").write_text("| 1.0.0 | first |\n")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "base")
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        return root

    def commit(root, write=(), delete=()):
        for rel, text in write:
            (root / rel).write_text(text)
        for rel in delete:
            (root / rel).unlink()
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "change")

    cases = []
    with tempfile.TemporaryDirectory() as t:   # a branch that adds a note only: pass
        r = repo(t)
        commit(r, write=[(f"{NOTES}/a.md", "MINOR\nx\n")])
        cases.append(("note only", findings(r), 0))
    with tempfile.TemporaryDirectory() as t:   # a branch that bumps the version itself: fail
        r = repo(t)
        commit(r, write=[("KIT_VERSION", "2.0.0\n"), (f"{NOTES}/a.md", "MINOR\nx\n")])
        cases.append(("bump with no release", findings(r), 1))
    with tempfile.TemporaryDirectory() as t:   # a release that collects every note: pass
        r = repo(t)
        commit(r, write=[(f"{NOTES}/a.md", "MINOR\nx\n"), (f"{NOTES}/b.md", "PATCH\ny\n")])
        git(r, "update-ref", "refs/remotes/origin/main", "HEAD")
        commit(r, write=[("KIT_VERSION", "1.1.0\n"), ("docs/CHANGELOG.md", "| 1.1.0 | x, y |\n| 1.0.0 | first |\n")],
               delete=[f"{NOTES}/a.md", f"{NOTES}/b.md"])
        cases.append(("full release", findings(r), 0))
    with tempfile.TemporaryDirectory() as t:   # a release that leaves a note: fail
        r = repo(t)
        commit(r, write=[(f"{NOTES}/a.md", "MINOR\nx\n"), (f"{NOTES}/b.md", "PATCH\ny\n")])
        git(r, "update-ref", "refs/remotes/origin/main", "HEAD")
        commit(r, write=[("docs/CHANGELOG.md", "| 1.1.0 | x |\n")], delete=[f"{NOTES}/a.md"])
        cases.append(("release leaves a note", findings(r), 1))
    with tempfile.TemporaryDirectory() as t:   # a project (no docs/changes/): skip
        r = repo(t)
        (r / NOTES / "README.md").unlink()
        (r / NOTES).rmdir()
        cases.append(("no notes folder", findings(r), None))
    bad = []
    for name, (skip, found), want in cases:
        got = None if skip else len(found)
        if got != want:
            bad.append(f"{name}: want {want} findings, got {got} ({skip or found})")
    for b in bad:
        print(f"FAIL  {b}")
    print("RELEASE GUARD TEST FAIL" if bad else "RELEASE GUARD TEST PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
