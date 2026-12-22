#!/usr/bin/env python3
"""Check that only a release changes KIT_VERSION or docs/CHANGELOG.md (kit only).

Usage:
    python3 scripts/release_guard.py [FOLDER]   # check a repo against origin/main (scripts/check.sh "release guard")
    python3 scripts/release_guard.py --test     # self-test; prints RELEASE GUARD TEST PASS

Inputs: the git diff from the merge base of HEAD and origin/main to the working tree, and the files in docs/changes/.
The check is on only in a repo that has the folder docs/changes/ (the kit); elsewhere it prints a SKIP line and exits 0.
Rule (2026-12-01, docs/DECISIONS.md; deliver skill release.md "Change notes"): a kit pull request that is not a release does not change
KIT_VERSION or docs/CHANGELOG.md; it adds a note in docs/changes/. A release collects every note into one CHANGELOG row,
sets KIT_VERSION and deletes the notes.
Checks: when KIT_VERSION or docs/CHANGELOG.md differs from the merge base, the same diff deletes at least one note
(docs/changes/*.md other than README.md) and no note is left.
Tag mode (`--tag vX.Y.Z`, run before the tag exists or on the tagged commit; refuses a release; one pace exemption below):
  Three refusals: the fleet test record, a skill that was not compared with its plugin copy (scripts/plugin_skills.py),
  and the pace. Pace: a tag whose commit is less than 7 days after the
  commit of the newest lower patch tag needs a non-empty "extra_release" in the fleet test record: the Administrator's
  words and time ("at most one kit release a week", deliver skill release.md "Release"; the Administrator, 2026-12-10).
  Pace exemption, a PATCH release for a CI or guard fix (the Administrator, 2026-12-16; ci_fix_reason): the version is
  X.Y.(Z+1) of the highest lower tag vX.Y.Z, an ancestor; every docs/changes note blob in the trees of base..tag says
  exactly PATCH on line 1; every changed file is a release record, or a file of CI_FIX_FILES or a workflow other than
  release.yml, changed and not added. Git proves it; any git error refuses. The fleet test record is still required.
  Fleet test record: `docs/releases/<version>-fleet-test.json` must exist at the tagged commit (the tag, else HEAD):
     {"version": "X.Y.Z", "commit_tested": "<sha>", "apps": {"anax": "pass", "archon": "pass", "ion": "pass", "kanon": "pass",
      "schima": "pass", "nomos": "pass", "poros": "pass", "chrysos": "pass"}}
     version equals the tag version, every app equals "pass" for a run at commit_tested ("frozen" is allowed for nomos, poros and chrysos
     only; the words "carried over" are refused), an optional "deviations" list names scratch-clone changes, and commit_tested is the tagged
     commit or its parent (the release PR writes the record after the candidate was tested), or an ancestor of the tagged commit whose
     files differ from it only under docs/releases/ (a release PR merged with a merge commit while main did not move).
     Schema: docs/releases/fleet-test.schema.json.
Outputs: one line per finding, then `RELEASE GUARD PASS` (exit 0) or `RELEASE GUARD FAIL: <n> findings` (exit 1).
Prevents: two sessions in parallel that pick the same version (2026-12-01: PR 299 took 23.0.0 while another branch also
planned 23.0.0 and had to move to 24.0.0 in a 14-file merge conflict).
Network: none (reads the local origin/main ref).
Writes: nothing (the self-test: temporary folders).
Credentials: none.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import plugin_skills  # noqa: E402 - scripts/plugin_skills.py

FLEET_APPS = ("anax", "archon", "ion", "kanon", "schima", "nomos", "poros", "chrysos")
FROZEN_APPS = ("nomos", "poros", "chrysos")   # no work on them (the Administrator, 26-12-08): "frozen" is allowed for these three only
KIT_TAG_RE = re.compile(r"(?:kit-)?v(\d+\.\d+\.\d+)")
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
    out += check_pace(root, ver, commit, rec)
    tested = rec.get("commit_tested")
    ok_commits = {commit, git(root, "rev-parse", "--verify", "-q", f"{commit}^")} - {""}
    full = git(root, "rev-parse", "--verify", "-q", f"{tested}^{{commit}}") if isinstance(tested, str) and tested else ""
    if not full or (full not in ok_commits and not same_tree_but_records(root, full, commit)):
        out.append("fleet record: commit_tested must be the tagged commit or its parent, or an ancestor whose files equal the "
                   "tagged commit's apart from docs/releases/")
    return out


PACE_DAYS = 7
# The CI and guard files a PATCH release may change and still skip the pace (DEC 2026-12-16 item 3): these existing
# files only, never added (code review, 2026-12-17: a name pattern let new code in). The release guard and release.yml
# are left out: a fast release never changes the check that lets it be fast.
CI_FIX_FILES = frozenset(
    ["scripts/git-hooks/pre-commit", "scripts/git-hooks/pre-push", "scripts/check.sh", "scripts/check_sh_test.sh",
     "scripts/check_content.py", "scripts/check_content_scan.py", "scripts/check_content_test.py"]
    + [f"scripts/{n}.py" for n in ("agy_pretool_guard", "agy_stop_guard", "fleet_guard", "nipr_guard", "pr_guard",
                                   "preview_guard", "skill_slice_guard", "worker_guard")]
    + [f"scripts/{n}_test.py" for n in ("agy_pretool_guard", "agy_stop_guard", "fleet_guard", "preview_guard",
                                        "skill_slice_guard")])
CI_FIX_WORKFLOW = re.compile(r"\.github/workflows/(?!release\.yml$)[^/]+\.yml")   # changed, never added
# Release records: may be added or deleted.
CI_FIX_RECORDS = re.compile(r"(?:docs/changes/[^/]+|docs/releases/[^/]+|docs/reviews/.+|docs/CHANGELOG\.md|KIT_VERSION"
                            r"|toolchain\.json)")


def _ci_fix_path_ok(status, rel):
    """True when one changed file (git diff status letter, path) is allowed in a PATCH CI-fix release."""
    if CI_FIX_RECORDS.fullmatch(rel):
        return True
    return status == "M" and (rel in CI_FIX_FILES or bool(CI_FIX_WORKFLOW.fullmatch(rel)))


def _git_rc(root, *args):
    """Run git in root and return (exit code, stdout); a caller treats a non-zero code as a refusal."""
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
    return r.returncode, r.stdout


def ci_fix_reason(root, ver, commit):
    """Return None when the tag is a PATCH release for a CI or guard fix (exempt from the pace), else the reason it is not.

    Args:
        root: the repo folder.
        ver: the version being tagged ("X.Y.Z").
        commit: the full sha of the tagged commit.

    Returns:
        None, or a short reason string.
    """
    want = _semver(ver)
    if not want or want[2] == 0:
        return "not a PATCH version"
    rc, out = _git_rc(root, "for-each-ref", "--format=%(refname:short)", "refs/tags")
    if rc:
        return "git could not list the tags"
    lower = [v for v in (_semver(m.group(1)) for m in (re.fullmatch(r"v(\d+\.\d+\.\d+)", t.strip()) for t in out.splitlines()) if m)
             if v < want]
    if not lower or max(lower) != (want[0], want[1], want[2] - 1):
        return "the version is not the PATCH after the highest lower tag"
    base_tag = "v%d.%d.%d" % max(lower)
    rc, base = _git_rc(root, "rev-parse", "--verify", "-q", f"{base_tag}^{{commit}}")
    base = base.strip()
    if rc or not base or subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", base, commit],
                                        capture_output=True, check=False).returncode:
        return f"{base_tag} is not an ancestor of the tagged commit"
    rc, out = _git_rc(root, "diff", "--no-renames", "--name-status", "-z", base, commit, "--")
    parts = out.split("\0")
    pairs = list(zip(parts[0:-1:2], parts[1::2], strict=False))   # -z: "<status>\0<path>\0" for each file
    if rc or not pairs:
        return "git could not list the changed files"
    other = [rel for status, rel in pairs if not _ci_fix_path_ok(status[:1], rel)]
    if other:
        return f"a file outside the CI and guard files changed or was added: {other[0]}"
    rc, out = _git_rc(root, "rev-list", f"{base}..{commit}")
    if rc:
        return "git could not list the commits"
    blobs = set()
    for c in out.split():
        rc, tree = _git_rc(root, "ls-tree", "-r", "-z", c, "--", f"{NOTES}/")
        if rc:
            return "git could not read a tree"
        for line in tree.split("\0"):   # -z: a path with non-ASCII text or a quote is not quoted
            meta, _, rel = line.partition("\t")
            if is_note(rel):
                blobs.add(meta.split()[2])
    if not blobs:
        return "no change note in the release"
    for b in sorted(blobs):
        rc, text = _git_rc(root, "cat-file", "-p", b)
        if rc or text.splitlines()[:1] != ["PATCH"]:
            return "a change note is not PATCH on line 1"
    return None


def check_pace(root, ver, commit, rec):
    """Refuse a second kit release within PACE_DAYS days unless the record names the Administrator's request.

    Args:
        root: the repo folder.
        ver: the version being tagged ("X.Y.Z").
        commit: the full sha of the tagged commit.
        rec: the parsed fleet test record.

    Returns:
        A list with one finding string, or an empty list.
    """
    extra = rec.get("extra_release")
    if isinstance(extra, str) and extra.strip():
        return []
    want = _semver(ver)
    newest = None
    for line in git(root, "for-each-ref", "--format=%(refname:short)", "refs/tags").splitlines():
        m = re.fullmatch(r"v(\d+\.\d+\.\d+)", line.strip())
        if not m or _semver(m.group(1)) >= want:
            continue
        t = git(root, "log", "-1", "--format=%ct", f"{line.strip()}^{{commit}}")
        if t.isdigit() and (newest is None or int(t) > newest[1]):
            newest = (line.strip(), int(t))
    now = git(root, "log", "-1", "--format=%ct", commit)
    if newest and now.isdigit() and int(now) - newest[1] < PACE_DAYS * 86400:
        why = ci_fix_reason(root, ver, commit)
        if why is None:
            return []
        return [f"release pace: {newest[0]} is less than {PACE_DAYS} days older than this release. A second release in the "
                "same week needs \"extra_release\" in the fleet test record: the Administrator's own words and their time; "
                f"no PATCH CI-fix exemption ({why})"]
    return []


def same_tree_but_records(root, tested, commit):
    """Return True when tested is an ancestor of commit and the two differ only in files under docs/releases/.

    A release pull request tests its head, adds the record in one more commit, and merges with a merge commit: the
    tagged commit is then not the tested commit or its parent, but its files are the tested files plus the record.
    When main moved before the merge, other files differ and this returns False (2026-12-10, tag on merge).

    Args:
        root: the repo folder.
        tested: the full sha of commit_tested.
        commit: the full sha of the tagged commit.

    Returns:
        True or False.
    """
    if subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", tested, commit], capture_output=True).returncode:
        return False
    r = subprocess.run(["git", "-C", str(root), "diff", "--no-renames", "--name-only", tested, commit], capture_output=True, text=True)
    if r.returncode:   # a failed diff is never "no difference"
        return False
    return all(c.startswith("docs/releases/") for c in r.stdout.splitlines())


def check_tag(root, tag):
    """Run the tag refusals (fleet test record; skills compared with the plugin); return the findings list."""
    commit = git(root, "rev-parse", "--verify", "-q", f"{tag}^{{commit}}") or git(root, "rev-parse", "HEAD")
    return check_fleet_record(root, tag) + plugin_skills.findings(root, commit)


def workflow_findings(root):
    """Return findings when the release guard step of .github/workflows/release.yml may not fail the release.

    The step that runs `release_guard.py --tag` must not set `continue-on-error` (decision 14b, 2026-12-09, kept on
    2026-12-10 for the fleet test record: no skip). A repo without that workflow gives no finding.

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
            return ["release.yml: the release guard step has continue-on-error; a missing or failing fleet test record must fail the release (no skip)"]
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
    ap.add_argument("--tag", help="refuse a release of this tag (vX.Y.Z or kit-vX.Y.Z) without a passing fleet test record")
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


def _pace_selftest():
    """Check the release pace refusal in a temporary repo; return a list of failure strings."""
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@users.noreply.github.com",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@users.noreply.github.com")

        def commit(msg, date):
            e = dict(env, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
            (r / "f.txt").write_text(msg)
            subprocess.run(["git", "-C", tmp, "add", "-A"], check=True, env=e)
            subprocess.run(["git", "-C", tmp, "commit", "-q", "-m", msg], check=True, env=e)
            return git(r, "rev-parse", "HEAD")

        subprocess.run(["git", "init", "-q", tmp], check=True)
        commit("a", "2026-12-01T00:00:00Z")
        subprocess.run(["git", "-C", tmp, "tag", "v1.0.0"], check=True)
        two_days = commit("b", "2026-12-03T00:00:00Z")
        cases = [
            ("pace: 2 days, no extra_release", check_pace(r, "1.1.0", two_days, {}), 1),
            ("pace: 2 days, extra_release given", check_pace(r, "1.1.0", two_days, {"extra_release": "the Administrator, 'yes', 2026-12-03 09:00"}), 0),
            ("pace: 2 days, blank extra_release", check_pace(r, "1.1.0", two_days, {"extra_release": " "}), 1),
            ("pace: a higher tag does not count", check_pace(r, "0.9.0", two_days, {}), 0),
        ]
        eight_days = commit("c", "2026-12-09T00:00:00Z")
        cases.append(("pace: 8 days", check_pace(r, "1.1.0", eight_days, {}), 0))
        for name, got, want in cases:
            if len(got) != want:
                bad.append(f"{name}: want {want} findings, got {len(got)}")
    return bad


def _ci_fix_selftest():
    """Check the PATCH CI-fix pace exemption (ci_fix_reason) in temporary repos; return a list of failure strings."""
    bad = []
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@users.noreply.github.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@users.noreply.github.com", GIT_CONFIG_GLOBAL="/dev/null",
               GIT_CONFIG_NOSYSTEM="1")

    def g(tmp, *args, date="2026-12-03T00:00:00Z"):
        subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True,
                       env=dict(env, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date))

    def commit(tmp, write=(), delete=(), msg="c", date="2026-12-03T00:00:00Z"):
        for rel, text in write:
            q = pathlib.Path(tmp) / rel
            q.parent.mkdir(parents=True, exist_ok=True)
            q.write_text(text)
        for rel in delete:
            (pathlib.Path(tmp) / rel).unlink()
        g(tmp, "add", "-A", date=date)
        g(tmp, "commit", "-q", "--allow-empty", "-m", msg, date=date)

    def base(tmp):
        g(tmp, "init", "-q", "-b", "main")
        commit(tmp, write=[("AGENTS.md", "a\n"), ("scripts/nipr_guard.py", "a\n"), ("scripts/new_app.py", "a\n"),
                           (".claude/x", "a\n"), ("tests/x.py", "a\n"), ("KIT_VERSION", "1.0.0\n"),
                           ("scripts/release_guard.py", "a\n"), (".github/workflows/check.yml", "a\n"),
                           (".github/workflows/release.yml", "a\n"),
                           (f"{NOTES}/README.md", "format\n")], date="2026-12-01T00:00:00Z")
        g(tmp, "tag", "v1.0.0")

    def release(tmp, note="PATCH\nfix\n", extra=(), delete=()):
        commit(tmp, write=[(f"{NOTES}/n.md", note), ("scripts/nipr_guard.py", "b\n"), *extra], delete=delete)
        commit(tmp, write=[("KIT_VERSION", "1.0.1\n"), ("docs/CHANGELOG.md", "| 1.0.1 | fix |\n")], delete=[f"{NOTES}/n.md"])

    def edited(tmp):
        commit(tmp, write=[(f"{NOTES}/n.md", "MINOR\nx\n")])
        release(tmp)

    def merged(tmp):   # MINOR only on the side branch; PATCH before the merge
        g(tmp, "checkout", "-q", "-b", "side")
        commit(tmp, write=[(f"{NOTES}/m.md", "MINOR\nx\n")])
        commit(tmp, write=[(f"{NOTES}/m.md", "PATCH\nx\n")])
        g(tmp, "checkout", "-q", "main")
        g(tmp, "merge", "-q", "--no-ff", "-m", "merge", "side")
        release(tmp, delete=[f"{NOTES}/m.md"])

    def no_ancestor(tmp):   # a valid PATCH release, but on a history without the base tag
        g(tmp, "checkout", "-q", "--orphan", "other")
        release(tmp)

    def quoted(tmp):   # a note name git quotes (non-ASCII), MINOR
        commit(tmp, write=[(f"{NOTES}/\u00e9.md", "MINOR\nx\n")])
        release(tmp, delete=[f"{NOTES}/\u00e9.md"])

    def highest(tmp):
        g(tmp, "tag", "v1.0.1")
        commit(tmp, write=[("scripts/nipr_guard.py", "c\n")], date="2026-12-02T00:00:00Z")
        g(tmp, "tag", "-d", "v1.0.0")
        g(tmp, "tag", "v1.0.0")
        commit(tmp, write=[(f"{NOTES}/n.md", "PATCH\nfix\n")])

    def renamed(tmp):
        g(tmp, "mv", ".claude/x", "scripts/x_guard.py")
        release(tmp)

    cases = [
        ("ci fix: PATCH+1, PATCH note, guard file, 2 days", "1.0.1", release, 0),
        ("ci fix: a MINOR note", "1.0.1", lambda t: release(t, note="MINOR\nx\n"), 1),
        ("ci fix: a note MINOR, then edited to PATCH", "1.0.1", edited, 1),
        ("ci fix: PATCH+2", "1.0.2", release, 1),
        ("ci fix: a MINOR version", "1.1.0", release, 1),
        ("ci fix: AGENTS.md changed", "1.0.1", lambda t: release(t, extra=[("AGENTS.md", "b\n")]), 1),
        ("ci fix: .claude/ changed", "1.0.1", lambda t: release(t, extra=[(".claude/x", "b\n")]), 1),
        ("ci fix: tests/ changed", "1.0.1", lambda t: release(t, extra=[("tests/x.py", "b\n")]), 1),
        ("ci fix: a product script changed", "1.0.1", lambda t: release(t, extra=[("scripts/new_app.py", "b\n")]), 1),
        ("ci fix: a _guard.py in a subfolder", "1.0.1", lambda t: release(t, extra=[("scripts/sub/x_guard.py", "b\n")]), 1),
        ("ci fix: a rename from .claude/ to a guard name", "1.0.1", renamed, 1),
        ("ci fix: no note", "1.0.1", lambda t: commit(t, write=[("scripts/nipr_guard.py", "b\n")]), 1),
        ("ci fix: line 1 is 'PATCH fix'", "1.0.1", lambda t: release(t, note="PATCH fix\n"), 1),
        ("ci fix: a MINOR note from a merge commit", "1.0.1", merged, 1),
        ("ci fix: the base tag is not an ancestor", "1.0.1", no_ancestor, 1),
        ("ci fix: the base is the highest version, not the newest tag", "1.0.2", highest, 0),
        ("ci fix: a MINOR note with a quoted (non-ASCII) name", "1.0.1", quoted, 1),
        ("ci fix: a new file with a guard name", "1.0.1", lambda t: release(t, extra=[("scripts/report_guard.py", "b\n")]), 1),
        ("ci fix: the release guard itself", "1.0.1", lambda t: release(t, extra=[("scripts/release_guard.py", "b\n")]), 1),
        ("ci fix: a new workflow", "1.0.1", lambda t: release(t, extra=[(".github/workflows/new.yml", "b\n")]), 1),
        ("ci fix: a changed workflow", "1.0.1", lambda t: release(t, extra=[(".github/workflows/check.yml", "c\n")]), 0),
        ("ci fix: release.yml", "1.0.1", lambda t: release(t, extra=[(".github/workflows/release.yml", "c\n")]), 1),
    ]
    for name, ver, steps, want in cases:
        with tempfile.TemporaryDirectory() as tmp:
            base(tmp)
            steps(tmp)
            head = git(pathlib.Path(tmp), "rev-parse", "HEAD")
            got = len(check_pace(pathlib.Path(tmp), ver, head, {}))
            if got != want:
                bad.append(f"{name}: want {want} pace findings, got {got} ({ci_fix_reason(pathlib.Path(tmp), ver, head)})")
    with tempfile.TemporaryDirectory() as tmp:
        base(tmp)
        release(tmp)
        bad += _ci_fix_git_errors(pathlib.Path(tmp))
    return bad


def _ci_fix_git_errors(root):
    """Check that git errors refuse the CI-fix exemption, in a repo with a valid 1.0.1 release; return failure strings."""
    bad = []
    if ci_fix_reason(root, "1.0.1", "0" * 40) is None:
        bad.append("ci fix: a commit git does not know must refuse")
    real = globals()["_git_rc"]
    try:   # a failed git diff (after the ancestor check) must refuse, not read as "no files"
        globals()["_git_rc"] = lambda r, *a: (1, "M\0scripts/nipr_guard.py\0") if a[:1] == ("diff",) else real(r, *a)
        if ci_fix_reason(root, "1.0.1", git(root, "rev-parse", "HEAD")) != "git could not list the changed files":
            bad.append("ci fix: a failed git diff must refuse")
    finally:
        globals()["_git_rc"] = real
    return bad


def selftest():
    """Build a temporary repo for each case and check the result.

    Returns:
        0 and the line RELEASE GUARD TEST PASS when every case gives the expected result, else 1.
    """
    # a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)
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
    bad += _pace_selftest()
    bad += _ci_fix_selftest()
    soft = "      - name: x\n        continue-on-error: true\n        run: python3 scripts/release_guard.py --tag \"$T\"\n"
    hard = "      - name: x\n        run: python3 scripts/release_guard.py --tag \"$T\"\n"
    other = "      - name: y\n        continue-on-error: true\n        run: echo hi\n"
    for name, text, want in [("workflow: soft guard step", soft, 1), ("workflow: hard guard step", hard, 0),
                             ("workflow: other soft step", other + hard, 0), ("workflow: soft step after hard", hard + soft, 1)]:
        if len(step_softened(text)) != want:
            bad.append(f"{name}: want {want} findings")
    for b in bad:
        print(f"FAIL  {b}")
    print("RELEASE GUARD TEST FAIL" if bad else "RELEASE GUARD TEST PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
