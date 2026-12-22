#!/usr/bin/env python3
"""Pull-request guard (the Administrator, 2026-12-07): two light checks that reusable-pr-guard.yml runs on each pull request.
    PR-SIZE      the non-generated diff (lines added + lines removed, base...head) is at most --max (default MAX_LINES)
                 unless the pull request has the label LARGE_LABEL. Generated paths (DEFAULT_EXCLUDES plus --exclude)
                 do not count; a binary file with a BINARY_EXTS extension (images, PDF, fonts) counts 0. The diff reads
                 no .gitattributes, and any other file git calls binary counts every line of both sides, so a "-diff"
                 entry or a NUL byte cannot make text lines count as 0. Why: a small diff gets a real review; a large one gets a skim.
                 The label counts only when an approver added it: reusable-pr-guard.yml reads the label's "labeled"
                 event and drops the label from --labels when its actor is not in the input large_change_approvers
                 (default rhope-ops), because anyone with triage access can add a label.
    PR-ACCEPT    the pull-request text has a "## Acceptance criteria" section (any heading level) with at least one
                 line of real content: not blank, not an HTML comment, not an empty "- [ ]" box, not the template's
                 placeholder ("<criterion>").
    PR-REVIEW    the pull-request text has a line "Review: ..." that states a finding count ("0 findings", "3 findings,
                 3 fixed"). "pending" and the template's "<who reviewed>" placeholder do not count (weekly review harvest,
                 approved by the Administrator 2026-12-07). Why: a merge says what the review found, not only that one ran.
Usage:
    python3 scripts/pr_guard.py --size --base <sha> --head <sha> [--max 400] [--exclude GLOB]... [--labels "a,b"]
    python3 scripts/pr_guard.py --body-env PR_BODY     the pull-request text from an environment variable (no shell quoting)
    python3 scripts/pr_guard.py --review-env PR_BODY   PR-REVIEW on the same text
    python3 scripts/pr_guard.py --test                 self-test in a temporary repo
Prevents: a pull request too large to review well, or one with no stated acceptance criteria
Network: none (local git only).
Writes: none.
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_instructions import glob_regex  # noqa: E402 - the kit's one path-glob helper ("**" spans folders)

MAX_LINES = 400  # the Administrator, 2026-12-07: "~400 changed lines"
LARGE_LABEL = "large-change"
# Generated or vendored paths: paste bundles, lock files and build output (the Administrator, 2026-12-07).
DEFAULT_EXCLUDES = ["paste/**", "**/paste/**", "*.lock", "**/*.lock", "dist/**", "**/dist/**",
                    "package-lock.json", "**/package-lock.json"]
# File types that git calls binary and that count 0 lines (Neon review of #396: a screenshot must not trip PR-SIZE).
BINARY_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".bmp", ".pdf", ".zip", ".woff", ".woff2", ".ttf", ".otf"}
RE_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(?P<title>.+?)\s*#*\s*$")
RE_EMPTY_BOX = re.compile(r"^\s*[-*]\s*\[[ xX]?\]\s*$")
RE_PLACEHOLDER = re.compile(r"<[^<>]*criterion[^<>]*>", re.I)
RE_REVIEW = re.compile(r"^\s*(?:[-*]\s*)?(?:\**Review:\**|\**Review\**:)\s*(?P<text>.*?)\s*$", re.I | re.M)
RE_FINDINGS = re.compile(r"\b(\d+|no|zero)\s+(?:\w+\s+)?findings?\b", re.I)


def changed_lines(base: str, head: str, excludes: list[str], cwd: str = ".") -> tuple[int, list[str]]:
    """Count the changed lines of base...head that are not excluded.

    Args:
        base: base commit.
        head: head commit.
        excludes: globs of paths that do not count.
        cwd: the repository folder.

    Returns:
        (counted lines, the excluded paths).
    """
    # The repo's own .gitattributes must not hide lines: a "-diff" entry makes numstat print "-", so the attributes
    # are read from the empty tree (git 2.40+ --attr-source).
    empty = subprocess.run(["git", "hash-object", "-t", "tree", "--stdin"], input="", capture_output=True, text=True,
                           check=True, cwd=cwd).stdout.strip()
    res = subprocess.run(["git", f"--attr-source={empty}", "diff", "--numstat", "-z", "--no-renames", f"{base}...{head}"],
                         capture_output=True, text=True, check=True, cwd=cwd, encoding="utf-8", errors="replace")
    merge_base = subprocess.run(["git", "merge-base", base, head], capture_output=True, text=True, check=True,
                                cwd=cwd).stdout.strip()

    def blob_lines(rev: str, path: str) -> int:
        """Return the line count of path at rev (0 when the file is not there)."""
        out = subprocess.run(["git", "cat-file", "-p", f"{rev}:{path}"], capture_output=True, cwd=cwd)
        return len(out.stdout.splitlines()) if out.returncode == 0 else 0

    pats = [glob_regex(g) for g in excludes]
    total, skipped = 0, []
    for entry in res.stdout.split("\0"):
        parts = entry.split("\t")
        if len(parts) != 3:
            continue
        added, removed, path = parts
        if any(p.match(path) for p in pats):
            skipped.append(path)
            continue
        if added == "-":
            # git calls the file binary ("-"; --text does not change numstat on git 2.43). A known binary type
            # (BINARY_EXTS) counts 0; any other file (a NUL byte in a text file) counts all lines of both sides.
            if pathlib.PurePosixPath(path).suffix.lower() not in BINARY_EXTS:
                total += blob_lines(merge_base, path) + blob_lines(head, path)
            continue
        total += (int(added) if added.isdigit() else 0) + (int(removed) if removed.isdigit() else 0)
    return total, skipped


def acceptance_section(body: str) -> list[str]:
    """Return the real content lines of the body's "Acceptance criteria" section (empty when missing or unfilled).

    Args:
        body: the pull-request text.

    Returns:
        The lines that count as filled-in criteria.
    """
    text = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    lines, inside = [], False
    for line in text.splitlines():
        m = RE_HEADING.match(line)
        if m:
            inside = m.group("title").strip().lower().startswith("acceptance criteria")
            continue
        if inside and line.strip() and not RE_EMPTY_BOX.match(line) and not RE_PLACEHOLDER.search(line):
            lines.append(line.strip())
    return lines


def review_line(body: str) -> str:
    """Return the "Review:" line text of a pull-request body when it states a finding count, else "".

    Args:
        body: the pull-request text.

    Returns:
        The text after "Review:", or "" when the line is missing, a placeholder, or has no finding count.
    """
    text = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    for m in RE_REVIEW.finditer(text):
        if RE_FINDINGS.search(m.group("text")) and "<" not in m.group("text"):
            return m.group("text")
    return ""


def check_review(body: str) -> int:
    """Run PR-REVIEW on a pull-request text and print the result; returns the exit code."""
    found = review_line(body)
    if found:
        print(f"PR-REVIEW PASS: Review: {found}")
        return 0
    print('PR-REVIEW FAIL: the pull-request text needs a line "Review: <who>, <N> findings (<M> fixed)" '
          '("0 findings" is fine; "pending" is not)')
    return 1


def check_size(args: argparse.Namespace) -> int:
    """Run PR-SIZE and print the result.

    Args:
        args: the parsed arguments (base, head, max, exclude, labels).

    Returns:
        Exit code 0 when within the cap or labelled, else 1.
    """
    total, skipped = changed_lines(args.base, args.head, DEFAULT_EXCLUDES + args.exclude)
    labels = {x.strip() for x in (args.labels or "").split(",") if x.strip()}
    note = f" ({len(skipped)} generated path(s) not counted)" if skipped else ""
    if total <= args.max:
        print(f"PR-SIZE PASS: {total} changed lines, cap {args.max}{note}")
        return 0
    if LARGE_LABEL in labels:
        print(f"PR-SIZE PASS: {total} changed lines over the cap {args.max}, label {LARGE_LABEL}{note}")
        return 0
    print(f"PR-SIZE FAIL: {total} changed lines, cap {args.max}{note}. Split the change into a stack of smaller pull "
          f"requests, or ask the Administrator for the label {LARGE_LABEL}.")
    return 1


def check_body(body: str) -> int:
    """Run PR-ACCEPT on a pull-request text and print the result; returns the exit code."""
    found = acceptance_section(body)
    if found:
        print(f"PR-ACCEPT PASS: {len(found)} acceptance criteria line(s)")
        return 0
    print("PR-ACCEPT FAIL: the pull-request text needs a '## Acceptance criteria' section with at least one filled-in "
          "line (.github/pull_request_template.md)")
    return 1


def _git(cwd: str, *args: str) -> str:
    """Run git in cwd and return its stripped output."""
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True, cwd=cwd).stdout.strip()


def _size_case(tmp: str) -> list[tuple[str, bool]]:
    """Build a temp repo: 3-line change, 4-line "-diff" change, 5-line paste, a PNG and a 3-line NUL .txt; test the counts.

    Args:
        tmp: an empty folder.

    Returns:
        (label, passed) tuples.
    """
    _git(tmp, "init", "-q")
    for key, value in (("user.email", "t@example.invalid"), ("user.name", "t"), ("core.autocrlf", "false")):
        _git(tmp, "config", key, value)
    pathlib.Path(tmp, "a.txt").write_text("x\n", encoding="ascii")
    # Review of #396: a "-diff" attribute must not hide text lines from the count (attributes from the empty tree).
    pathlib.Path(tmp, ".gitattributes").write_text("hidden.txt -diff\n", encoding="ascii")
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-qm", "base")
    base = _git(tmp, "rev-parse", "HEAD")
    pathlib.Path(tmp, "a.txt").write_text("y\nz\n", encoding="ascii")
    pathlib.Path(tmp, "hidden.txt").write_text("1\n2\n3\n4\n", encoding="ascii")
    pathlib.Path(tmp, "paste").mkdir()
    pathlib.Path(tmp, "paste", "app.txt").write_text("1\n2\n3\n4\n5\n", encoding="ascii")
    # Neon review of #396: a screenshot (binary, many 0x0A bytes) counts 0; a NUL byte does not hide a .txt file's lines.
    pathlib.Path(tmp, "shot.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00" + b"\n" * 50)
    pathlib.Path(tmp, "smuggle.txt").write_bytes(b"\x00\n1\n2\n")
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-qm", "change")
    head = _git(tmp, "rev-parse", "HEAD")
    total, skipped = changed_lines(base, head, DEFAULT_EXCLUDES, cwd=tmp)
    every, _ = changed_lines(base, head, [], cwd=tmp)
    return [("size counts non-generated lines only", total == 10 and skipped == ["paste/app.txt"]),
            ("size without excludes counts the paste too", every == 15)]


def self_test() -> int:
    """Run the self-test cases.

    Returns:
        Exit code 0 when every case passes, else 1.
    """
    # a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)
    filled = "## Summary\nx\n\n## Acceptance criteria\n- [x] The guard fails a PR over 400 lines.\n\n## DoD\n- [ ] y\n"
    template = "## Acceptance criteria\n<!-- what must be true -->\n- [ ] <criterion>\n- [ ]\n\n## Definition of Done\n- [x] z\n"
    cases = [
        ("a filled section passes", bool(acceptance_section(filled))),
        ("the unfilled template fails", not acceptance_section(template)),
        ("no section fails", not acceptance_section("## Summary\nall good\n")),
        ("other sections do not count", not acceptance_section("## Acceptance criteria\n\n## Notes\nmany notes\n")),
        ("a ### heading and prose count", bool(acceptance_section("### Acceptance Criteria\nThe page loads in 2 s.\n"))),
        ("an empty body fails", not acceptance_section("")),
        ("Review with a count passes", bool(review_line("x\n\nReview: fresh reviewer, 3 findings (3 fixed)\n"))),
        ("Review with 0 findings passes", bool(review_line("Review: cross-lab, 0 findings"))),
        ("Review in bold with the colon after passes", bool(review_line("**Review**: 0 findings"))),
        ("Review pending fails", not review_line("Review: pending")),
        ("Review placeholder fails", not review_line("Review: <who reviewed, or \"pending\">")),
        ("Review without a count fails", not review_line("Review: looks fine to me")),
        ("no Review line fails", not review_line("## Summary\nx\n")),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        cases += _size_case(tmp)
    failed = 0
    for label, ok in cases:
        failed += not ok
        print(("ok   " if ok else "FAIL ") + label)
    print("PR GUARD TEST PASS" if not failed else "PR GUARD TEST FAIL")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run PR-SIZE, PR-ACCEPT or the self-test.

    Args:
        argv: the command-line arguments (None: sys.argv).

    Returns:
        Exit code 0 on pass, 1 on a failed check, 2 on a usage error.
    """
    parser = argparse.ArgumentParser(description="Pull-request guard: diff size and acceptance criteria")
    parser.add_argument("--size", action="store_true", help="check the diff size of base...head")
    parser.add_argument("--base", help="base commit")
    parser.add_argument("--head", help="head commit")
    parser.add_argument("--max", type=int, default=MAX_LINES, help="most changed lines without the label")
    parser.add_argument("--exclude", action="append", default=[], help="a glob that does not count (repeatable)")
    parser.add_argument("--labels", default="", help="the pull request's labels, comma-separated")
    parser.add_argument("--body-env", help="the environment variable that holds the pull-request text")
    parser.add_argument("--review-env", help="the environment variable that holds the pull-request text (PR-REVIEW)")
    parser.add_argument("--test", action="store_true", help="run the self-test")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    if args.size:
        if not (args.base and args.head):
            parser.error("--size needs --base and --head")
        return check_size(args)
    if args.review_env:
        return check_review(os.environ.get(args.review_env, ""))
    if args.body_env:
        return check_body(os.environ.get(args.body_env, ""))
    parser.error("give --size, --body-env or --test")
    return 2


if __name__ == "__main__":
    sys.exit(main())
