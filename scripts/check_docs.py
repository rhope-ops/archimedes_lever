#!/usr/bin/env python3
"""Check the Markdown files: each link inside the repo leads to a file, and each new plan has a Status line.

Usage:
    python3 scripts/check_docs.py           check this repository
    python3 scripts/check_docs.py --test    self-test in temporary folders
Rules (each finding starts with its code):
    DOC-LINK    a relative link or picture in a tracked .md file leads to a file or folder that is not in the repo. Not read: code
                blocks, `code`, web addresses, links to a heading of the same page, and a link with a placeholder (< or {).
    DOC-STATUS  a plan (docs/plans/*.md) has no line "Status: <word>" in its first 12 lines. The words: STATUS_WORDS.
Old and new: a finding that the merge base with origin/main has too is old. Old findings print as one WARN line; a new one FAILs.
A link whose target this change deletes or moves is new. With no merge base every finding is new.
In a project, a finding in a file that .check.lock names is a WARN: the kit corrects it. In the kit, a Markdown file that the sync
copies (COPY_FILES of scripts/sync_baseline.py) may link only to a file that each project tracks: a copied file outside scripts/ (a
project in cached mode does not track the kit scripts). So its links are good in each project too, not only here.
Outputs: one line for each new finding, one WARN line, then the result line; exit 0 or 1.
Prevents: a link in the docs that leads to nothing after a move, and a plan of which nobody can tell if it is done.
Network: none (reads the local origin/main ref).
Writes: none (the self-test: temporary folders).
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import posixpath
import re
import subprocess
import sys
import tempfile
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_instructions import fence_marks  # noqa: E402 - the one reader of fenced code blocks

STATUS_WORDS = ("draft", "approved", "in work", "paused", "done", "dropped", "replaced")
STATUS = re.compile(r"(?i)^[\s*_>-]*status[*_]*\s*:[\s*_]*(?:" + "|".join(STATUS_WORDS) + r")\b")
STATUS_LINES = 12
# `code` ends in its own paragraph, list item, heading or table row.
CODE = re.compile(r"(`+)(?!`)(?:(?!\n[ \t>]*(?:\n|[-*+] |\d+[.)] |#|\|)).)+?(?<!`)\1(?!`)", re.S)
LINK = re.compile(r"\]\(\s*(?:<([^>\n]*)>|([^)\s]+))(?:\s+[\"'][^\n]*?[\"'])?\s*\)|^\s{0,3}\[[^\]\n]+\]:\s*(\S+)"
                  r"|<(?:a|img|source)\b[^>]*?\b(?:href|src|srcset)=[\"']([^\"'\s]+)", re.M | re.I)
OUTSIDE = re.compile(r"[A-Za-z][\w+.-]*:|#|//")


def git(root, *args):
    """Run git in root; return (exit code, output)."""
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


def names(listing):
    """The files of a -z listing and each folder that holds one."""
    files = set(filter(None, listing.split("\0")))
    return files | {"."} | {"/".join(f.split("/")[:n]) for f in files for n in range(1, f.count("/") + 1)}


def links(text):
    """Each (line number, link) of a Markdown text that points into the repo.
    Args:
        text: the text of the file.
    Returns:
        A list of (line, link as written).
    """
    def blank(m):
        """The same number of lines, with no text."""
        return "\n" * m.group(0).count("\n")
    lines = text.splitlines()
    text = CODE.sub(blank, "\n".join("" if mark else line for line, mark in zip(lines, fence_marks(lines), strict=True)))
    out = []
    for m in LINK.finditer(text):
        url = next(g for g in m.groups() if g is not None)
        if url and not OUTSIDE.match(url) and not re.search(r"[<{]", url):
            out.append((text.count("\n", 0, m.start()) + 1, url))
    return out


def target(rel, url):
    """The repo path that a link in the file rel leads to."""
    path = urllib.parse.unquote(re.split(r"[?#]", url)[0])
    return posixpath.normpath(path.lstrip("/") if path.startswith("/") else posixpath.join(posixpath.dirname(rel), path))


def has_status(text):
    """True when one of the first STATUS_LINES lines is a Status line."""
    return any(STATUS.match(line) for line in text.splitlines()[:STATUS_LINES])


def locked(root):
    """The file names in .check.lock; an empty set in a repo with no lock."""
    try:
        return set(json.loads((root / ".check.lock").read_text(encoding="utf-8"))["files"])
    except FileNotFoundError:
        return set()


def copied(root):
    """The files that the kit's sync copies to a project; an empty set in a repo that is not the kit."""
    if not (root / "scripts/sync_baseline.py").is_file():
        return set()
    sys.path.insert(0, str(root / "scripts"))
    from sync_baseline import COPY_FILES
    return set(COPY_FILES)


def check(root, synced=None):
    """Compare the Markdown files with the merge base.
    Args:
        root: the repo root.
        synced: the files that the sync copies (None: read them with copied).
    Returns:
        (list of new findings, number of old links, number of old plans, number of findings in kit files).
    """
    root = pathlib.Path(root)
    code, listing = git(root, "ls-files", "-z")
    if code:
        raise ValueError("git ls-files failed: this is not a git repo")
    kit = locked(root)
    tracked = {f for f in listing.split("\0") if f and (root / f).is_file()}
    here = names("\0".join(tracked))
    synced = copied(root) if synced is None else synced
    in_apps = names("\0".join(f for f in synced if not f.startswith("scripts/")))
    code, base = git(root, "merge-base", "HEAD", "origin/main")
    base = base.strip() if code == 0 else ""
    before = names(git(root, "ls-tree", "-r", "-z", "--name-only", base)[1]) if base else set()
    new, old_links, old_plans, in_kit = [], 0, 0, 0
    for rel in sorted(f for f in tracked if f.lower().endswith(".md")):
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        dead = [(n, u, target(rel, u)) for n, u in links(text) if target(rel, u) not in here]
        if rel in synced:
            new += [f"DOC-LINK {rel}:{n}: `{u}` is dead in a project (the sync does not put {target(rel, u)} there): write the name as `code`"
                    for n, u in links(text) if target(rel, u) in here and target(rel, u) not in in_apps]
        if rel in kit:
            in_kit += len(dead)
            continue
        if dead:
            was = {u for _n, u in links(git(root, "show", f"{base}:{rel}")[1])} if rel in before else set()
            for n, url, path in dead:
                if url in was and path not in before:
                    old_links += 1
                else:
                    new.append(f"DOC-LINK {rel}:{n}: `{url}` leads to nothing (no {path} in this repo): correct or remove the link")
        if posixpath.dirname(rel) == "docs/plans" and posixpath.basename(rel) != "README.md" and not has_status(text):
            if rel in before and not has_status(git(root, "show", f"{base}:{rel}")[1]):
                old_plans += 1
            else:
                new.append(f"DOC-STATUS {rel}: no line `Status: <word>` in the first {STATUS_LINES} lines (words: {', '.join(STATUS_WORDS)})")
    return new, old_links, old_plans, in_kit


def run(root):
    """Check root and print the result.

    Args:
        root: the repo folder.

    Returns:
        The exit code: 0 pass, 1 fail.
    """
    try:
        new, old_links, old_plans, in_kit = check(root)
    except (ValueError, KeyError, TypeError) as e:
        print(f"FAIL  the docs cannot be checked: {e}")
        return 1
    for line in new:
        print("FAIL  " + line)
    if old_links or old_plans or in_kit:
        print(f"WARN  old findings: {old_links} dead links, {old_plans} plans with no Status line; dead links in kit files: {in_kit}")
    print(f"CHECK DOCS {'FAIL' if new else 'PASS'} (new findings: {len(new)})")
    return 1 if new else 0


def self_test():
    """Plant each fault in a temporary repo and see it.

    Returns:
        The exit code: 0 pass, 1 fail.
    """
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)   # with the variables of a Git hook, the test repo below is the real repo
    failed = []

    def ok(label, good):
        """Record one result."""
        print(("ok    " if good else "FAIL  ") + label)
        if not good:
            failed.append(label)

    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)

        def put(rel, text):
            """Write one file and stage it."""
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
            subprocess.run(["git", "-C", d, "add", "-A"], check=True)

        def found():
            """The new findings, as one text."""
            return "\n".join(check(root)[0])

        git(root, "init", "-q")
        put("docs/a b.md", "# A\n")
        put("docs/plans/old.md", "# Plan\n")
        put("docs/x.md", "[gone](gone.md)\n")
        put("docs/w.md", "[a](x.md)\n")
        subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "commit",
                        "-q", "-m", "base"], check=True)
        ok("no merge base: every finding is new", len(check(root)[0]) == 2)
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        ok("the findings of the base are old", check(root) == ([], 1, 1, 0))
        good = ("[a](a%20b.md#top) [b](<a b.md>) [c](/docs) [d](../docs/x.md \"T\") [e](#here) [f](https://example.org/x.md)\n"
                "`[g](no.md)`\n```\n[h](no.md)\n```\n[i](<site>/no.md) [j]({name}.md)\n[k]: x.md\n<img src=\"x.md\">\n")
        put("docs/y.md", good)
        ok("good links, code and placeholders pass", found() == "")
        for bad in ("[a](no.md)", "![a](no.png)", "[a](<no file.md>)", "[a](../no/)", "[k]: no.md", "<img alt=\"\" src=\"no.png\">",
                    "[a](/no.md#top)", "`x` [a](no.md)", "```\ncode\n```\n[a](no.md)", "```x```\n\n[a](no.md)", "```\n~~~\n```\n[a](no.md)",
                    "One ` here.\n\n[a](no.md)\n\nOne ` there.", "- One ` here.\n- [a](no.md) `"):
            put("docs/y.md", bad + "\n")
            ok("a dead link is found: " + bad.replace("\n", " "), "DOC-LINK docs/y.md:" in found())
        put("docs/y.md", "\n\n```\nx\n```\n[a](no.md)\n")
        ok("the finding names the right line", "docs/y.md:6:" in found())
        put("docs/y.md", "[a](x.md)\n")
        (root / "docs/x.md").unlink()
        ok("a link to a file that this change deletes is new", "DOC-LINK docs/y.md:1" in found() and "DOC-LINK docs/w.md:1" in found())
        put("docs/x.md", "[gone](gone.md) [two](two.md)\n")
        ok("a second dead link in a file with an old one is new", "two.md" in found() and "gone.md" not in found())
        _project_cases(root, put, ok)
    print("CHECK DOCS TEST " + (f"FAIL: {len(failed)}" if failed else "PASS"))
    return 1 if failed else 0


def _project_cases(root, put, ok):
    """The cases of a project: links to kit files, copied files, and the Status line of a plan.

    Args:
        root: the temporary repo.
        put: the function that writes and stages one file.
        ok: the function that records one result.
    """
    put("docs/x.md", "[a](a%20b.md)\n")
    put(".check.lock", json.dumps({"files": {"scripts/kit.py": "0", "docs/kit.md": "0"}}))
    put("docs/kit.md", "[gone](gone.md)\n")
    ok("a dead link in a kit file of a project is a WARN", check(root) == ([], 0, 1, 1))
    put("docs/x.md", "[tool](../scripts/kit.py)\n")
    ok("a link to a kit script that the project does not track is dead", "DOC-LINK docs/x.md:1" in "\n".join(check(root)[0]))
    put("scripts/kit.py", "")
    put("docs/x.md", "[tool](../scripts/kit.py) [a](a%20b.md) [y](y.md)\n")
    lines = check(root, {"docs/x.md", "docs/y.md", "scripts/kit.py"})[0]
    ok("a copied file links only to what each project tracks", len(lines) == 2 and "kit.py" in lines[0] and "b.md" in lines[1])
    for text, good_plan in (("# P\n\nStatus: draft\n", True), ("# P\n**Status:** In work, step 2\n", True), ("# P\n- Status: done\n", True),
                            ("# P\nStatus: good\n", False), ("# P\nThe status: done\n", False), ("# P\n" + "\n" * 12 + "Status: done\n", False)):
        put("docs/plans/new.md", text)
        ok(f"a new plan {'passes' if good_plan else 'fails'}: {text.split()[2:5]}", ("DOC-STATUS docs/plans/new.md" in "\n".join(check(root)[0])) != good_plan)
    put(".check.lock", "{")
    ok("a lock that is not JSON fails", run(root) == 1)


def main():
    """Read the command line; return the exit code."""
    ap = argparse.ArgumentParser(description="Check the links and the plans in the Markdown files.")
    ap.add_argument("--test", action="store_true", help="run the self-test")
    if ap.parse_args().test:
        return self_test()
    return run(git(".", "rev-parse", "--show-toplevel")[1].strip() or ".")


if __name__ == "__main__":
    sys.exit(main())
