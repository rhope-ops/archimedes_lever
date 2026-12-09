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
Tag mode (`--tag vX.Y.Z`, run before the tag exists or on the tagged commit; refuses a release, no exemptions, a revert PATCH too):
  1. Cadence: another tag `vX.Y.Z` at version >= 1.7.0 (kit-v* and lower versions do not count) was created less than 20 hours before the tag being released
     (the reference time is the tag's own creation date when the tag exists, else now). Dates: `git for-each-ref --sort=-creatordate refs/tags`.
  2. Fleet test record: `docs/releases/<version>-fleet-test.json` must exist at the tagged commit (the tag, else HEAD):
     {"version": "X.Y.Z", "commit_tested": "<sha>", "apps": {"anax": "pass", "archon": "pass", "ion": "pass", "kanon": "pass",
      "schima": "pass", "nomos": "pass", "poros": "pass", "chrysos": "pass"}}
     version equals the tag version, every app equals "pass" for a run at commit_tested ("frozen" is allowed for nomos, poros and chrysos
     only; the words "carried over" are refused), an optional "deviations" list names scratch-clone changes, and commit_tested is the tagged
     commit or its parent (the release PR writes the record after the candidate was tested). Schema: docs/releases/fleet-test.schema.json.
Outputs: one line per finding, then `RELEASE GUARD PASS` (exit 0) or `RELEASE GUARD FAIL: <n> findings` (exit 1).
Prevents: two sessions in parallel that pick the same version (2026-12-01: PR 299 took 23.0.0 while another branch also
planned 23.0.0 and had to move to 24.0.0 in a 14-file merge conflict).
Network: none (reads the local origin/main ref).
Writes: nothing (the self-test: temporary folders).
Credentials: none.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time

MIN_HOURS = 20
FLEET_APPS = ("anax", "archon", "ion", "kanon", "schima", "nomos", "poros", "chrysos")
FROZEN_APPS = ("nomos", "poros", "chrysos")   # no work on them (the Administrator, 26-12-08): "frozen" is allowed for these three only
KIT_TAG_RE = re.compile(r"(?:kit-)?v(\d+\.\d+\.\d+)")
CADENCE_TAG_RE = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
CADENCE_FROM = (1, 7, 0)   # the guard counts from the first release that carries it: only v>=1.7.0 tags start a window
ROOT = pathlib.Path(__file__).resolve().parent.parent
NOTES = "docs/changes"
GUARDED = ("KIT_VERSION", "docs/CHANGELOG.md")
LEVEL_RANK = {"PATCH": 1, "MINOR": 2, "MAJOR": 3}
SYNCED_PREFIXES = ("scripts/", "docs/brand/", ".claude/", ".agents/rules/", "docs/rules/", "docs/templates/app-shell/", "docs/standards/")
SYNCED_EXACT = frozenset({"AGENTS.md"})


def git(root, *args):
    """Run git in root and return its stripped stdout ("" on failure)."""
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return r.stdout.strip() if r.returncode == 0 else ""


def is_note(rel):
    """True for a change note path: docs/changes/<name>.md, not the folder's README.md."""
    p = pathlib.PurePosixPath(rel)
    return str(p.parent) == NOTES and p.suffix == ".md" and p.name != "README.md"


def _semver(text):
    """Parse a strict MAJOR.MINOR.PATCH version string into a 3-tuple, or None."""
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", (text or "").strip())
    return tuple(int(g) for g in m.groups()) if m else None


def _is_synced_kit(rel):
    """True when rel is a synced kit file whose non-release edits require a docs/changes/ note."""
    if rel in SYNCED_EXACT or rel.startswith(SYNCED_PREFIXES):
        return True
    return rel.startswith(".github/workflows/reusable-") and rel.endswith(".yml")


def _highest_note_level(root, base, deleted):
    """Return the highest semver bump level (MAJOR > MINOR > PATCH) declared in deleted notes.

    Args:
        root: the repo folder (a Path).
        base: the merge-base commit hash.
        deleted: list of deleted note paths relative to root.

    Returns:
        One of "MAJOR", "MINOR", or "PATCH".
    """
    best = "PATCH"
    for rel in deleted:
        body = git(root, "show", f"{base}:{rel}")
        m = re.search(r"\b(MAJOR|MINOR|PATCH)\b", body)
        if m and LEVEL_RANK[m.group(1)] > LEVEL_RANK[best]:
            best = m.group(1)
    return best


def _is_v1_reset(old_v, new_v):
    """True only for the one-time approved kit-v1.0.0 version series reset (26.0.0 -> 1.0.0)."""
    return old_v == (26, 0, 0) and new_v == (1, 0, 0)


def _bump_ok(old_v, new_v, level):
    """True when new_v is strictly greater than old_v and satisfies the required semver level.

    Args:
        old_v: base semver tuple (major, minor, patch).
        new_v: new semver tuple (major, minor, patch).
        level: required bump level ("MAJOR", "MINOR", or "PATCH").

    Returns:
        True when the version change is allowed, else False.
    """
    if _is_v1_reset(old_v, new_v):
        return True
    if new_v <= old_v:
        return False
    if level == "MAJOR":
        return new_v[0] > old_v[0]
    if level == "MINOR":
        return new_v[0] > old_v[0] or (new_v[0] == old_v[0] and new_v[1] > old_v[1])
    return True


def _check_release(root, base, changed, touched):
    """Validate a release diff touching KIT_VERSION and/or docs/CHANGELOG.md.

    Args:
        root: the repo folder (a Path).
        base: the merge-base commit hash.
        changed: dict mapping changed repo-relative path to git status letter.
        touched: list of GUARDED paths present in changed.

    Returns:
        A list of finding strings (empty on pass).
    """
    deleted = [r for r, s in changed.items() if s == "D" and is_note(r)]
    left = sorted(str(p.relative_to(root).as_posix()) for p in (root / NOTES).glob("*.md")
                  if is_note(p.relative_to(root).as_posix()))
    new_text = (root / "KIT_VERSION").read_text(encoding="utf-8").strip() if (root / "KIT_VERSION").is_file() else ""
    old_text = git(root, "show", f"{base}:KIT_VERSION")
    old_v, new_v = _semver(old_text), _semver(new_text)
    v1_reset = bool(old_v and new_v and _is_v1_reset(old_v, new_v))
    out = []
    if not deleted and not v1_reset:
        out.append(f"{', '.join(touched)} changed, but no note in {NOTES}/ is deleted: only a release changes them; add a note "
                   f"in {NOTES}/ instead (deliver skill \"Change notes\")")
        return out
    if left:
        out.append(f"release: {len(left)} note(s) left in {NOTES}/ ({', '.join(left)}): a release collects and deletes every note")
    missing = [g for g in GUARDED if g not in touched]
    if missing:
        out.append(f"release: {', '.join(missing)} must be updated together with {', '.join(touched)}")
    if not old_v or not new_v:
        out.append(f"release: invalid semver in KIT_VERSION (base={old_text!r}, new={new_text!r})")
    else:
        need = _highest_note_level(root, base, deleted)
        if not _bump_ok(old_v, new_v, need):
            out.append(f"release: KIT_VERSION {old_text} -> {new_text} does not satisfy highest deleted note level {need}")
    cl = (root / "docs/CHANGELOG.md").read_text(encoding="utf-8") if (root / "docs/CHANGELOG.md").is_file() else ""
    if new_text and not re.search(rf"(?m)^\|\s*{re.escape(new_text)}\s*\|", cl):
        out.append(f"release: docs/CHANGELOG.md has no `| {new_text} |` row")
    tc_path = root / "toolchain.json"
    if tc_path.is_file() and new_text:
        try:
            tc_ver = json.loads(tc_path.read_text(encoding="utf-8")).get("kit_version")
        except (OSError, ValueError):
            tc_ver = None
        if tc_ver != new_text:
            out.append(f"release: toolchain.json kit_version ({tc_ver!r}) does not match KIT_VERSION ({new_text!r})")
    return out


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
    if not base:   # fail closed: with no base the check cannot see a version change
        return None, [f"no merge base with {base_ref}: run `git fetch origin main`, then run the check again"]
    diff = subprocess.run(["git", "diff", "--name-status", "--no-renames", base, "--"], cwd=root, capture_output=True,
                          text=True, check=False)
    if diff.returncode != 0:
        return None, [f"git diff failed: {diff.stderr.strip()}"]
    changed = {}
    for line in diff.stdout.splitlines():
        status, _, rel = line.partition("\t")
        changed[rel] = status[:1]
    touched = [g for g in GUARDED if g in changed]
    if touched:
        return None, _check_release(root, base, changed, touched)
    synced = [r for r in changed if _is_synced_kit(r)]
    if not synced:
        return None, []
    note_changed = any(s in ("A", "M") and is_note(r) for r, s in changed.items())
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "--", NOTES).splitlines()
    if note_changed or any(is_note(u) for u in untracked):
        return None, []
    return None, [f"synced kit file(s) changed without a note in {NOTES}/ ({', '.join(sorted(synced)[:3])}): "
                  f"add a note in {NOTES}/ (deliver skill \"Change notes\")"]


def _tag_times(root):
    """Return {tag name: creation time as epoch seconds} for every counted tag (vX.Y.Z at or above CADENCE_FROM)."""
    out = git(root, "for-each-ref", "--sort=-creatordate", "--format=%(refname:short) %(creatordate:unix)", "refs/tags")
    times = {}
    for line in out.splitlines():
        name, _, ts = line.rpartition(" ")
        m = CADENCE_TAG_RE.fullmatch(name)   # v* only; kit-v* and tags below CADENCE_FROM do not count
        if m and tuple(int(g) for g in m.groups()) >= CADENCE_FROM and ts.isdigit():
            times[name] = int(ts)
    return times


def check_cadence(root, tag, now=None):
    """Refuse when another kit tag is younger than MIN_HOURS before the tag being released. No exemptions.

    Args:
        root: the repo folder.
        tag: the tag being released (it may not exist yet).
        now: epoch seconds to use when the tag does not exist yet (None: the current time).

    Returns:
        A list of finding strings (empty on pass).
    """
    times = _tag_times(root)
    ref = times.get(tag, int(now if now is not None else time.time()))
    out = []
    for name, ts in times.items():
        if name == tag:
            continue
        gap = (ref - ts) / 3600
        if gap < MIN_HOURS:
            out.append(f"cadence: tag {name} was created {gap:.1f} h before {tag}: a kit release needs at least {MIN_HOURS} h "
                       f"after the last kit tag (no exemption, a revert PATCH too)")
    return out


def check_fleet_record(root, tag):
    """Refuse unless docs/releases/<version>-fleet-test.json at the tagged commit shows all 8 apps passing.

    Args:
        root: the repo folder.
        tag: the tag being released (a missing tag means HEAD).

    Returns:
        A list of finding strings (empty on pass).
    """
    m = KIT_TAG_RE.fullmatch(tag)
    if not m:
        return [f"fleet record: tag {tag!r} is not v<MAJOR>.<MINOR>.<PATCH> or kit-v<...>"]
    ver = m.group(1)
    commit = git(root, "rev-parse", "--verify", "-q", f"{tag}^{{commit}}") or git(root, "rev-parse", "HEAD")
    rel = f"docs/releases/{ver}-fleet-test.json"
    text = git(root, "show", f"{commit}:{rel}")
    if not text:
        return [f"fleet record: {rel} is missing at the tagged commit: test the candidate on all 8 apps and add the record in the release PR"]
    try:
        rec = json.loads(text)
    except ValueError:
        return [f"fleet record: {rel} is not valid JSON"]
    if not isinstance(rec, dict):
        return [f"fleet record: {rel} must be a JSON object"]
    out = []
    if rec.get("version") != ver:
        out.append(f"fleet record: version {rec.get('version')!r} does not match the tag version {ver!r}")
    apps = rec.get("apps") if isinstance(rec.get("apps"), dict) else {}
    bad = [a for a in FLEET_APPS if apps.get(a) not in (("pass", "frozen") if a in FROZEN_APPS else ("pass",))]
    if bad:
        out.append(f"fleet record: not \"pass\" for: {', '.join(bad)}")
    if "carried over" in text.lower():
        out.append("fleet record: the words 'carried over' are refused: an app result is a run at commit_tested, or frozen for nomos, poros, chrysos")
    if "deviations" in rec and not (isinstance(rec["deviations"], list) and all(isinstance(x, str) for x in rec["deviations"])):
        out.append("fleet record: deviations must be a list of strings")
    tested = rec.get("commit_tested")
    ok_commits = {commit, git(root, "rev-parse", "--verify", "-q", f"{commit}^")} - {""}
    full = git(root, "rev-parse", "--verify", "-q", f"{tested}^{{commit}}") if isinstance(tested, str) and tested else ""
    if not full or full not in ok_commits:
        out.append("fleet record: commit_tested must be the tagged commit or its parent")
    return out


def check_tag(root, tag, now=None):
    """Run both tag refusals (cadence, fleet test record); return the findings list."""
    return check_cadence(root, tag, now) + check_fleet_record(root, tag)


def workflow_findings(root):
    """Return findings when the release cadence step of .github/workflows/release.yml may not fail the release.

    The step that runs `release_guard.py --tag` must not set `continue-on-error` (decision 14b, 2026-12-09:
    one kit tag in 20 hours, no skip). A repo without that workflow gives no finding.

    Args:
        root: the repo folder (a Path).

    Returns:
        A list of finding strings (empty on pass).
    """
    wf = root / ".github" / "workflows" / "release.yml"
    if not wf.is_file():
        return []
    return step_softened(wf.read_text(encoding="utf-8", errors="replace"))


def step_softened(text):
    """Return a one-item findings list when the step that runs `release_guard.py --tag` has `continue-on-error`.

    Args:
        text: the text of the workflow file.

    Returns:
        A list of finding strings (empty on pass).
    """
    steps = re.split(r"(?m)^\s*- (?=name:|uses:|run:)", text)
    for step in steps:
        code = "\n".join(ln for ln in step.splitlines() if not ln.lstrip().startswith("#"))
        if "release_guard.py --tag" in code and re.search(r"(?m)^\s*continue-on-error:\s*(?!false\b)\S", code):
            return ["release.yml: the release cadence step has continue-on-error; the 20-hour cadence must fail the release (no skip)"]
    return []


def main(argv=None):
    """Run the check on a folder and print the result.

    Args:
        argv: the command-line words (None: sys.argv).

    Returns:
        The exit code: 0 for a pass or a skip, 1 for findings.
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", nargs="?", default=str(ROOT))
    ap.add_argument("--test", action="store_true", help="run the self-test")
    ap.add_argument("--tag", help="refuse a release of this tag (vX.Y.Z or kit-vX.Y.Z): cadence and fleet test record")
    args = ap.parse_args(argv)
    if args.tag:
        found = check_tag(pathlib.Path(args.folder).resolve(), args.tag)
        for f in found:
            print(f)
        print(f"RELEASE GUARD FAIL: {len(found)} findings" if found else "RELEASE GUARD PASS (tag)")
        return 1 if found else 0
    if args.test:
        return selftest()
    skip, found = findings(pathlib.Path(args.folder).resolve())
    if skip:
        print(f"SKIP  release guard: {skip}")
        return 0
    found = found + workflow_findings(pathlib.Path(args.folder).resolve())
    for f in found:
        print(f)
    print(f"RELEASE GUARD FAIL: {len(found)} findings" if found else "RELEASE GUARD PASS")
    return 1 if found else 0


def _test_repo(tmp):
    """Make a git repo in tmp with a note folder, KIT_VERSION, CHANGELOG, toolchain.json, and origin/main.

    Args:
        tmp: an empty temporary folder.

    Returns:
        The repo folder (a Path).
    """
    root = pathlib.Path(tmp)
    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.invalid"], ["config", "user.name", "t"]):
        git(root, *a)
    (root / NOTES).mkdir(parents=True)
    (root / NOTES / "README.md").write_text("format\n")
    (root / "KIT_VERSION").write_text("1.0.0\n")
    (root / "docs/CHANGELOG.md").write_text("| 1.0.0 | first |\n")
    (root / "toolchain.json").write_text(json.dumps({"kit_version": "1.0.0"}) + "\n")
    _test_commit(root)
    git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    return root


def _test_commit(root, write=(), delete=()):
    """Write and delete files in root, then commit all changes.

    Args:
        root: the repo folder.
        write: (path, text) pairs to write.
        delete: paths to delete.
    """
    for rel, text in write:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    for rel in delete:
        (root / rel).unlink()
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "change")


def _test_case(steps):
    """Run steps on a new temporary repo and return the check result.

    Args:
        steps: a function that changes the repo (it gets the repo folder).

    Returns:
        None when the check skips, else the number of findings.
    """
    with tempfile.TemporaryDirectory() as t:
        r = _test_repo(t)
        steps(r)
        skip, found = findings(r)
        return None if skip else len(found)


def _two_notes_on_main(r, first_level="MINOR"):
    """Commit two notes and move origin/main to them (the state before a release)."""
    _test_commit(r, write=[(f"{NOTES}/a.md", f"{first_level}\nx\n"), (f"{NOTES}/b.md", "PATCH\ny\n")])
    git(r, "update-ref", "refs/remotes/origin/main", "HEAD")


def _no_notes_folder(r):
    """Remove the note folder (a project, not the kit)."""
    (r / NOTES / "README.md").unlink()
    (r / NOTES).rmdir()


def selftest():
    """Build a temporary repo for each case and check the result.

    Returns:
        0 and the line RELEASE GUARD TEST PASS when every case gives the expected result, else 1.
    """
    rel_ok = [("KIT_VERSION", "1.1.0\n"), ("docs/CHANGELOG.md", "| 1.1.0 | x, y |\n| 1.0.0 | first |\n"),
              ("toolchain.json", json.dumps({"kit_version": "1.1.0"}) + "\n")]
    rel_major = [("KIT_VERSION", "2.0.0\n"), ("docs/CHANGELOG.md", "| 2.0.0 | x, y |\n| 1.0.0 | first |\n"),
                 ("toolchain.json", json.dumps({"kit_version": "2.0.0"}) + "\n")]
    cases = [
        ("note only", lambda r: _test_commit(r, write=[(f"{NOTES}/a.md", "MINOR\nx\n")]), 0),
        ("synced kit edit with note", lambda r: _test_commit(r, write=[("scripts/x.py", "# ok\n"), (f"{NOTES}/a.md", "PATCH\nx\n")]), 0),
        ("synced kit edit without note", lambda r: _test_commit(r, write=[("scripts/x.py", "# ok\n")]), 1),
        ("bump with no release", lambda r: _test_commit(r, write=[("KIT_VERSION", "2.0.0\n"), (f"{NOTES}/a.md", "MINOR\nx\n")]), 1),
        ("full release", lambda r: (_two_notes_on_main(r),
                                    _test_commit(r, write=rel_ok, delete=[f"{NOTES}/a.md", f"{NOTES}/b.md"])), 0),
        ("release leaves a note", lambda r: (_two_notes_on_main(r),
                                             _test_commit(r, write=rel_ok, delete=[f"{NOTES}/a.md"])), 1),
        ("release misses CHANGELOG", lambda r: (_two_notes_on_main(r),
                                                _test_commit(r, write=[rel_ok[0], rel_ok[2]], delete=[f"{NOTES}/a.md", f"{NOTES}/b.md"])), 2),
        ("release wrong semver for MAJOR", lambda r: (_two_notes_on_main(r, "MAJOR"),
                                                      _test_commit(r, write=rel_ok, delete=[f"{NOTES}/a.md", f"{NOTES}/b.md"])), 1),
        ("release valid MAJOR", lambda r: (_two_notes_on_main(r, "MAJOR"),
                                           _test_commit(r, write=rel_major, delete=[f"{NOTES}/a.md", f"{NOTES}/b.md"])), 0),
        ("release stale toolchain.json", lambda r: (_two_notes_on_main(r),
                                                    _test_commit(r, write=rel_ok[:2], delete=[f"{NOTES}/a.md", f"{NOTES}/b.md"])), 1),
        ("one-time 26.0.0 -> 1.0.0 reset", lambda r: (
            _test_commit(r, write=[("KIT_VERSION", "26.0.0\n"), ("toolchain.json", '{"kit_version": "26.0.0"}\n')]),
            git(r, "update-ref", "refs/remotes/origin/main", "HEAD"),
            _test_commit(r, write=[("KIT_VERSION", "1.0.0\n"), ("docs/CHANGELOG.md", "| 1.0.0 | reset |\n"),
                                   ("toolchain.json", '{"kit_version": "1.0.0"}\n')]),
        ), 0),
        ("other downgrade 2.0.0 -> 1.0.0 rejected", lambda r: (
            _test_commit(r, write=[("KIT_VERSION", "2.0.0\n"), ("toolchain.json", '{"kit_version": "2.0.0"}\n')]),
            git(r, "update-ref", "refs/remotes/origin/main", "HEAD"),
            _test_commit(r, write=[("KIT_VERSION", "1.0.0\n"), ("docs/CHANGELOG.md", "| 1.0.0 | bad |\n"),
                                   ("toolchain.json", '{"kit_version": "1.0.0"}\n')]),
        ), 1),
        ("no notes folder", _no_notes_folder, None),
        ("no merge base", lambda r: git(r, "update-ref", "-d", "refs/remotes/origin/main"), 1),
    ]
    bad = [f"{name}: want {want} findings, got {got}" for name, steps, want in cases if (got := _test_case(steps)) != want]
    soft = "      - name: x\n        continue-on-error: true\n        run: python3 scripts/release_guard.py --tag \"$T\"\n"
    hard = "      - name: x\n        run: python3 scripts/release_guard.py --tag \"$T\"\n"
    other = "      - name: y\n        continue-on-error: true\n        run: echo hi\n"
    for name, text, want in [("workflow: soft cadence step", soft, 1), ("workflow: hard cadence step", hard, 0),
                             ("workflow: other soft step", other + hard, 0), ("workflow: soft step after hard", hard + soft, 1)]:
        if len(step_softened(text)) != want:
            bad.append(f"{name}: want {want} findings")
    for b in bad:
        print(f"FAIL  {b}")
    print("RELEASE GUARD TEST FAIL" if bad else "RELEASE GUARD TEST PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
