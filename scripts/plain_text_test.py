#!/usr/bin/env python3
"""The self-test of scripts/plain_text.py: a good and a bad text for each reader and each rule, and old against new text.

Usage: python3 scripts/plain_text.py --test
Outputs: one line for each case, then the result line; exit 0 or 1.
Prevents: a check of the text that reads nothing, or that fails on old text.
Network: none.
Writes: temporary folders only.
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

import plain_text

LONG = "The app shows " + "one more word and " * 7 + "stops."           # 32 words
ORDER = "Click the button that " + "is on the left side and " * 3 + "is blue."   # 24 words: too long for an instruction only
ASIDE = "The value (which is " + "a long text " * 4 + "here) is good and it is short: this " + "is a new part " * 3 + ".\n"
JSON_TEXT = {"note": LONG}


def git(root, *args):
    """Run one Git command in the test repo.

    Args:
        root: the test repo.
        args: the arguments.
    """
    who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", str(root), *who, *args], check=True, capture_output=True)


def put(root, files, base=False):
    """Write files; with base, commit them and make them the state of origin/main.

    Args:
        root: the test repo.
        files: {path: text, or None to delete the file}.
        base: True to commit.
    """
    for path, text in files.items():
        if text is None:
            (root / path).unlink()
            continue
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    if base:
        git(root, "add", "-A")
        git(root, "commit", "-q", "--allow-empty", "-m", "base")
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")


READER_CASES = [   # path, good text, bad text, the rule of the one finding
    ("README.md", f"{LONG[:60]}.\n", LONG, "long"),
    ("README.md", "# Steps\n\nRead this.\n\n- Click **Start** now.\n", f"- {ORDER}\n", "long"),
    ("README.md", ASIDE, f"| A | {LONG} |\n", "long"),
    ("README.md", f"| A | {'; '.join([LONG[:60]] * 6)} |\n", f"| A | It is short; {LONG} |\n", "long"),   # items of a cell
    ("README.md", "The owner's file is good. He said \"I don't know this one. It's fine.\"\n", "The app doesn’t start now.\n", "contraction"),
    ("README.md", "```\nIt doesn't matter here now.\n```\n<!-- It doesn't matter here. -->\n", "> It's not a good text.\n", "contraction"),
    ("go.md", "1. Click **A**.\n2. Click **B**.\n", "1. Click **A**, click **B**, click **C**, and click **D**.\n", "actions"),
    ("go.md", "1. The first fact.\n2. The second fact.\n", "1. The fact.\n2. The second.\n3. The third.\n\n1. Click **A**. Go on.\n", "filler"),
    ("README.md", "```\n~~~\nIt doesn't matter here now.\n```\n", "```x```\n\nIt's not a good text.\n", "contraction"),   # one line is no block
    ("README.md", "~~~\n```\n~~~\n", "```\n~~~\n```\n\nIt's not a good text.\n", "contraction"),   # only its own mark closes a block
    ("docs/guide.md", "It is short.\n", LONG, "long"),
    ("scripts/paste_bundles.json", '{"guide": ["1. Click New."], "_doc": "It doesn\'t count here."}',
     json.dumps({"guide": ["1. Click A, click B, click C, and click D."]}), "actions"),
    ("scripts/paste_bundles.json", '{"note": "It is good."}', json.dumps(JSON_TEXT), "long"),
    ("app/src/a.manifest.json", '{"body": "It is good."}', '{"body": "It doesn\\u2019t start now."}', "contraction"),
    ("app/src/a.body.html", "<p>It is good.</p><script>it doesn't count here</script>", f"<div><p>{LONG}</p></div>", "long"),
    ("app/src/a.body.html", '<p>The <b>Start</b> button is good.</p>', "<p>The app doesn&#39;t start.</p>", "contraction"),
    ("app/src/a.body.html", '<input title="Your name here">', '<input placeholder="The app doesn&rsquo;t start.">', "contraction"),
    ("scripts/gov/A.ps1", "# It doesn't count in a comment.\n$x = 'It is a good text.'\n", "Write-Host 'The app doesn''t start now.'\n", "contraction"),
    ("scripts/gov/A.ps1", '$x = "The file $($f.Name) is good."\n', f'throw "{LONG}"\n', "long"),
    ("scripts/gov/A.ps1", "$x = ' a = b. '\n", "$x = ' The app doesn''t start {name} now; close it. '\n", "contraction"),
    ("scripts/gov/A.ps1", "$x = @'\nIt is good.\nIt is short.\n'@\n", f"$x = @'\nGood day.\n\n{LONG.replace(' ', chr(10), 1)}\n'@\n", "long"),
    ("app/src/a.js", "// It is `not\nconst a = `It is good.\nIt is short.`;\n", f"const a = `Good day.\n\n{LONG}`;\n", "long"),
    ("app/src/a.js", "const b = a / 2; const c = `It is good.\nIt is ok.`;\n", f"const b = x.replace(/`/g, '');\nconst a = `Good day.\n\n{LONG}`;\n", "long"),
    ("app/src/a.js", "const f = (a, b) => a / b;\n", f"const f = x => /`/.test(x);\nconst a = `Good day.\n\n{LONG}`;\n", "long"),
    ("app/src/a.js", "return a / 2;\n", f"return /`/.test(x);\nconst a = `Good day.\n\n{LONG}`;\n", "long"),
    ("app/src/a.js", "const a = `<p>\nIt is good.</p>`;\n", f"const a = `<p>\n{LONG}</p>`;\n", "long"),
    ("app/src/a.js", "// It doesn't count here.\nconst a = 'It is a good text.';\n", "say('The app doesn\\'t start now.');\n", "contraction"),
    ("flow/solution/defs/a.json", '{"Body": "<p>It is good.</p>", "expression": "it doesn\'t count here"}',
     json.dumps({"Body": f"<p>Hello.</p><p>{LONG}</p>"}), "long"),
    ("schemas/templates/a.json", '{"subject": "It is good"}', '{"body": "The app doesn\'t start now."}', "contraction"),
]


def reader_cases(root, ok):
    """A new file with the bad text gives exactly 1 finding of its rule, and with the good text none.

    Args:
        root: the test repo.
        ok: the function that records one result.
    """
    for path, good, bad, rule in READER_CASES:
        put(root, {path: good})
        fail = plain_text.check(root)["fail"]
        ok(f"{path}: good text passes ({rule})", fail == [])
        put(root, {path: bad})
        fail = plain_text.check(root)["fail"]
        ok(f"{path}: bad text gives 1 finding ({rule})", len(fail) == 1 and fail[0].startswith(path + ":") and f": {rule}: " in fail[0])
        put(root, {path: None})


def old_cases(root, ok):
    """Old text warns, also when it moves; changed text fails.

    Args:
        root: the test repo.
        ok: the function that records one result.
    """
    def result():
        """(the number of new findings, the number of old ones)."""
        got = plain_text.check(root)
        return len(got["fail"]), sum(got["old"].values())
    old = LONG.replace("shows", "2.4.0 of 2026-12-01 shows")
    put(root, {"docs/a.md": f"# A\n\n{old}\n", "docs/b.md": f"{ORDER}\n"}, base=True)
    ok("old text warns", result() == (0, 2))
    put(root, {"docs/m.md": f"\ufeff{LONG}\n"}, base=True)
    put(root, {"docs/m.md": f"\ufeff{LONG}\n\nA new line.\n"})
    ok("old text after a byte-order mark warns", result() == (0, 3))
    put(root, {"docs/m.md": None}, base=True)
    put(root, {"docs/a.md": f"# A\n\nA new line.\n\n{old}\n"})
    ok("old text that moves in its file warns", result() == (0, 2))
    put(root, {"docs/a.md": f"# A\n\n{old.replace('2.4.0', '3.0.0').replace('12-01', '12-22')}\n"})
    ok("only a version and a date changed: warns", result() == (0, 2))
    put(root, {"docs/a.md": "# A\n\n" + old.replace(" more ", "\nmore ", 3) + "\n"})
    ok("only the line breaks changed: warns", result() == (0, 2))
    put(root, {"docs/a.md": f"# A\n\n{old.replace('stops', 'ends')}\n"})
    ok("a changed sentence fails", result() == (1, 1))
    put(root, {"docs/a.md": None, "docs/c.md": f"{old}\n"})
    ok("a renamed file with old text: no new finding", result() == (0, 2))
    put(root, {"docs/c.md": None, "docs/a.md": f"# A\n\n{old}\n", "docs/s.md": "- Click **A**, click **B**, click **C**, click **D**.\n"}, base=True)
    put(root, {"docs/d.md": f"{LONG}\n"})
    ok("the same words in a new file fail", result()[0] == 1)
    put(root, {"docs/d.md": None})


def other_cases(root, ok):
    """Quote marks, files that cannot be read, kit files, no merge base, and the exit code.

    Args:
        root: the test repo.
        ok: the function that records one result.
    """
    def code():
        """The exit code of the whole check."""
        with contextlib.redirect_stdout(io.StringIO()):
            return plain_text.run(root)
    put(root, {"docs/q.md": f"<!-- quote: DAFMAN 90-161 para 1.2 -->\n{LONG}\n<!-- /quote -->\n",
               "scripts/gov/Q.ps1": f"$x = '{LONG}'  # quote: AFI 33-332 para 2\n"})
    got = plain_text.check(root)
    ok("a quote with a source passes, and the marks are counted", got["fail"] == [] and got["marks"] == 2)
    put(root, {"docs/q.md": f"<!-- quote: -->\n{LONG}\n<!-- /quote -->\n"})
    ok("a quote mark with no source fails", len(plain_text.check(root)["fail"]) == 1 and code() == 1)
    put(root, {"docs/q.md": None, "scripts/gov/Q.ps1": None, "app/src/x.manifest.json": "{"})
    ok("a JSON file that cannot be read fails", "cannot be read" in "".join(plain_text.check(root)["fail"]) and code() == 1)
    put(root, {"app/src/x.manifest.json": None, "docs/k.md": LONG, ".check.lock": '{"files": {"docs/k.md": "0"}}'})
    ok("a file that the kit owns is not read", plain_text.check(root)["fail"] == [] and code() == 0)
    put(root, {".check.lock": None, "docs/k.md": None, "docs/plans/p.md": LONG, "tests/t.md": LONG, "paste/a.manifest.json": json.dumps(JSON_TEXT)})
    ok("history, tests and paste/ are not read", plain_text.check(root)["fail"] == [])
    put(root, {"docs/new.md": "The app was started by a person, via the button.\n"})
    got = plain_text.check(root)
    ok("passive voice and a word with a simpler one only warn", got["fail"] == [] and got["warn"]["passive"] >= 1 and got["warn"]["word"] >= 1)
    put(root, {"docs/new.md": "The app starts.\n"}, base=True)
    put(root, {"docs/new.md": "The app doesn't start.\n"})   # only git diff knows that this text is new
    real = plain_text.subprocess.run
    for part in ("diff", "ls-files"):
        def broken(args, *rest, part=part, **more):
            """Git that fails for one command."""
            return real(["git", "no-such-command"] if part in args else args, *rest, **more)
        with mock.patch.object(plain_text.subprocess, "run", side_effect=broken):
            ok(f"an error of git {part} fails", code() == 1)
    with tempfile.TemporaryDirectory() as empty, contextlib.redirect_stdout(io.StringIO()):
        none = plain_text.run(Path(empty))
    ok("a folder with no Git fails", none == 1)
    git(root, "update-ref", "-d", "refs/remotes/origin/main")
    put(root, {"docs/new.md": LONG})
    was = os.environ.pop("CI", None)
    ok("no merge base on a person's computer: warns", code() == 0)
    os.environ["CI"] = "true"
    ok("no merge base in CI: fails", code() == 1)
    os.environ.pop("CI")
    if was is not None:
        os.environ["CI"] = was


def run():
    """Run all cases.

    Returns:
        The exit code: 0 pass, 1 fail.
    """
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)   # with the variables of a Git hook, the test repo below is the real repo
    failed = []

    def ok(label, good):
        """Record one result. Args: label: the case; good: True when it is right."""
        print(("ok    " if good else "FAIL  ") + label)
        if not good:
            failed.append(label)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        git(root, "init", "-q")
        put(root, {".check": "preset: kit\n"}, base=True)
        for cases in (reader_cases, old_cases, other_cases):
            cases(root, ok)
    print("PLAIN TEXT TEST " + (f"FAIL: {len(failed)}" if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run())
