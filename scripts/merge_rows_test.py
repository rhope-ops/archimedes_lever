#!/usr/bin/env python3
"""Self-test of scripts/merge_rows.py: the merge cases of docs/DECISIONS.md and one real git merge in a temporary repo.

Run: python3 scripts/merge_rows_test.py
Input: none. Output: one line "MERGE-ROWS TEST PASS (n cases)", or a FAIL line per failed case; exit 0 only when all pass.
Prevents: a merge driver that conflicts on two top-row additions, brings back an edited row, or that git never calls
Network: none.
Writes: temporary files and one temporary git repo only.
Credentials: none.
"""
import contextlib
import importlib.util
import io
import os
import random
import subprocess
import sys
import tempfile

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)

HERE = os.path.dirname(os.path.abspath(__file__))
DRIVER = os.path.join(HERE, "merge_rows.py")
HEAD = "| Date | Decision |\n|---|---|\n"
ROW_X = "| 2026-11-01 | X |\n"
ROW_Y = "| 2026-11-02 | Y |\n"
failures = []
_SPEC = importlib.util.spec_from_file_location("merge_rows_driver", DRIVER)
DRIVER_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(DRIVER_MODULE)


def run_driver(base, ours, theirs, real=True):
    """Run the driver on three texts.

    Args:
        base: the base file text.
        ours: our file text.
        theirs: their file text.
        real: True runs the driver as a subprocess (the real command line); False calls main() in this process.

    Returns:
        (exit code, merged text, stderr).
    """
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, text in (("base", base), ("ours", ours), ("theirs", theirs)):
            paths.append(os.path.join(tmp, name))
            with open(paths[-1], "w", encoding="utf-8", errors="surrogateescape", newline="") as handle:
                handle.write(text)
        if real:
            done = subprocess.run([sys.executable, DRIVER, *paths], capture_output=True, text=True, check=False)
            code, err = done.returncode, done.stderr
        else:
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                code = DRIVER_MODULE.main([DRIVER, *paths])
            err = buf.getvalue()
        with open(paths[1], encoding="utf-8", errors="surrogateescape", newline="") as handle:
            return code, handle.read(), err


def check(name, ok, detail=""):
    """Record a failure line when `ok` is false."""
    if not ok:
        failures.append("FAIL  %s %s" % (name, detail))


def case_both_add_top_row():
    """(a) Both sides add a different top row: both rows stay, no conflict."""
    base = HEAD + ROW_X
    code, out, _ = run_driver(base, HEAD + "| A |\n" + ROW_X, HEAD + "| B |\n" + ROW_X)
    check("both add a top row", code == 0 and "| A |\n" in out and "| B |\n" in out and out.count(ROW_X) == 1, repr(out))
    check("  header first", out.startswith(HEAD), repr(out))


def case_theirs_edits_ours_adds():
    """(b) Theirs edits row X, ours adds a top row: new row and edited X, old X gone (theirs' row goes after the row before it in theirs: the header)."""
    base = HEAD + ROW_X + ROW_Y
    code, out, _ = run_driver(base, HEAD + "| A |\n" + ROW_X + ROW_Y, HEAD + "| X2 |\n" + ROW_Y)
    check("edit and add", code == 0 and out == HEAD + "| X2 |\n| A |\n" + ROW_Y, repr(out))
    # an insert inside a run of rows that theirs edited is not a conflict (replay of merge f798bde)
    rows = "| 1 |\n| 2 |\n| 3 |\n"
    code, out, _ = run_driver(HEAD + rows, HEAD + "| 1 |\n| A |\n| 2 |\n| 3 |\n", HEAD + "| 1b |\n| 2b |\n| 3b |\n")
    check("insert inside an edited run", code == 0 and "| A |\n" in out and "| 2b |\n" in out and "| 2 |\n" not in out, repr(out))


def case_theirs_removes():
    """(c) Theirs removes a row: it is gone; a row that ours also removed stays removed once."""
    base = HEAD + ROW_X + ROW_Y
    code, out, _ = run_driver(base, base, HEAD + ROW_Y)
    check("theirs removes", code == 0 and out == HEAD + ROW_Y, repr(out))
    code, out, _ = run_driver(base, HEAD + ROW_Y, HEAD + ROW_Y)
    check("both remove", code == 0 and out == HEAD + ROW_Y, repr(out))


def case_same_row_edited_differently():
    """(d) Both sides edit the same row differently: exit 1, markers, both versions in the file."""
    base = HEAD + ROW_X + ROW_Y
    code, out, err = run_driver(base, HEAD + "| X-ours |\n" + ROW_Y, HEAD + "| X-theirs |\n" + ROW_Y)
    want = HEAD + "<<<<<<< ours\n| X-ours |\n=======\n| X-theirs |\n>>>>>>> theirs\n" + ROW_Y
    check("conflict exit", code == 1, repr(code))
    check("  markers", out == want, repr(out))
    check("  stderr", "conflict" in err, repr(err))
    code, out, _ = run_driver(base, HEAD + ROW_Y, HEAD + "| X-theirs |\n" + ROW_Y)  # ours removed, theirs edited
    check("remove against edit", code == 1 and "| X-theirs |\n" in out and "<<<<<<< ours\n" in out, repr(out))


def case_identical_changes():
    """(e) Both sides add the same row, or make the same edit: one copy, no conflict."""
    base = HEAD + ROW_X
    code, out, _ = run_driver(base, HEAD + "| A |\n" + ROW_X, HEAD + "| A |\n" + ROW_X)
    check("same added row", code == 0 and out == HEAD + "| A |\n" + ROW_X, repr(out))
    code, out, _ = run_driver(base, HEAD + "| X2 |\n", HEAD + "| X2 |\n")
    check("same edit", code == 0 and out == HEAD + "| X2 |\n", repr(out))


def case_chain_and_edge():
    """New lines anchored on new lines stay in order; a missing trailing newline is kept; an empty ours takes theirs."""
    base = HEAD + ROW_X
    code, out, _ = run_driver(base, base, HEAD + "| N1 |\n| N2 |\n" + ROW_X)
    check("chain of new rows", code == 0 and out == HEAD + "| N1 |\n| N2 |\n" + ROW_X, repr(out))
    code, out, _ = run_driver(base, HEAD + "| A |\n" + ROW_X.rstrip("\n"), base)
    check("no trailing newline kept", code == 0 and out == HEAD + "| A |\n" + ROW_X.rstrip("\n"), repr(out))
    code, out, _ = run_driver("", "", "| T |\n")
    check("empty base and ours", code == 0 and out == "| T |\n", repr(out))
    code, out, _ = run_driver(base, base.replace("X", "Ä"), base)
    check("utf-8", code == 0 and "Ä" in out, repr(out))


def case_review_crashes():
    """(review 2026-12-01) A hunk with no safe place, and one ours hunk against two theirs hunks: one whole-file conflict."""
    rows = ["| r%d |\n" % i for i in range(5)]
    base = HEAD + "".join(rows)
    ours = HEAD + rows[1] + rows[0] + rows[3] + rows[2] + rows[4]
    theirs = HEAD + rows[0] + "| r1T |\n| r3T |\n| new |\n" + rows[4]
    code, out, err = run_driver(base, ours, theirs)
    check("unplaced hunk", code == 1 and "<<<<<<<" in out and "| r1T |" in out and "Traceback" not in err, repr(err))
    for name, ours_t, theirs_t in (("one hunk, two theirs hunks", "A1\nB1\nC1\n", "A2\nB\nC2\n"),
                                   ("two hunks, one theirs hunk", "A1\nB\nC1\n", "A2\nB2\nC2\n"),
                                   ("nested search", "X\nB\nY\n", "Y2\nY\nZ\n")):
        code, out, err = run_driver("A\nB\nC\n", ours_t, theirs_t)
        check(name, code == 1 and out.count("<<<<<<<") == 1 and out.count(">>>>>>>") == 1, repr(out))
    code, out, err = run_driver("A\n", b"A\n\xff\n".decode("utf-8", "surrogateescape"), "B\n")
    check("non-UTF-8 byte", code == 0 and "\udcff" in out and "Traceback" not in err, repr((code, out, err)))
    code, out, err = run_driver("Title\n=======\n| r1 |\n", "Title\n=======\n| a |\n| r1 |\n", "Title\n=======\n| b |\n| r1 |\n")
    check("a real ======= row is not a marker", code == 0 and "| a |" in out and "| b |" in out, repr((code, out, err)))


def case_fuzz():
    """Random edits (5 real command-line runs, the rest in-process).

    A clean exit keeps each new row once, every unchanged base row, no removed or edited row; else markers balance.
    """
    rng = random.Random(20261201)
    for n in range(300):
        base = ["| b%d |" % i for i in range(rng.randint(0, 6))]
        sides = []
        for tag in ("o", "t"):
            side = list(base)
            for k in range(rng.randint(0, 3)):
                op, at = rng.choice("aer"), rng.randint(0, len(side))
                if op == "a":
                    side.insert(at, "| %s%d-%d |" % (tag, n, k))
                elif side and at < len(side):
                    side[at:at + 1] = ["| %s%d-%d |" % (tag, n, k)] if op == "e" else []
            if rng.random() < 0.2:
                rng.shuffle(side)
            sides.append(side)
        ours, theirs = sides
        code, out, err = run_driver("".join(row + "\n" for row in base), "".join(row + "\n" for row in ours),
                                    "".join(row + "\n" for row in theirs), real=n < 5)
        lines = out.splitlines()
        new = [row for row in ours + theirs if row not in base]
        stale = [row for row in base if (row not in ours or row not in theirs) and row in lines]   # a removed or edited row came back
        lost = [row for row in base if row in ours and row in theirs and row not in lines and "<<<<<<<" not in out]
        marks = [row[:7] for row in lines if row[:7] in ("<<<<<<<", "=======", ">>>>>>>")]
        balanced = marks == ["<<<<<<<", "=======", ">>>>>>>"] * (len(marks) // 3) and len(marks) % 3 == 0
        ok = (code == 0 and all(lines.count(row) == 1 for row in new) and not stale and not lost and not marks) \
            or (code == 1 and marks and balanced)
        check("fuzz %d" % n, ok and "Traceback" not in err, repr((base, ours, theirs, out, err[-200:])))


def git(repo, *args, env=None):
    """Run git in `repo` with the host config off; return the completed process."""
    full = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", **(env or {}))
    return subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                          capture_output=True, text=True, check=False, env=full)


def commit_rows(repo, message, text):
    """Write docs/DECISIONS.md in `repo` and commit it."""
    with open(os.path.join(repo, "docs", "DECISIONS.md"), "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def case_real_git_merge():
    """(f) A real git merge: two branches add a different top row; git calls the driver and the merge is clean."""
    with tempfile.TemporaryDirectory() as repo:
        git(repo, "init", "-q", "-b", "main")
        os.makedirs(os.path.join(repo, "docs"))
        with open(os.path.join(repo, ".gitattributes"), "w", encoding="utf-8") as handle:
            handle.write("docs/DECISIONS.md merge=rows\n")
        git(repo, "config", "merge.rows.driver", "%s %s %%O %%A %%B" % (sys.executable, DRIVER))
        commit_rows(repo, "base", HEAD + ROW_X)
        git(repo, "checkout", "-q", "-b", "one")
        commit_rows(repo, "one", HEAD + "| A |\n" + ROW_X)
        git(repo, "checkout", "-q", "main")
        git(repo, "checkout", "-q", "-b", "two")
        commit_rows(repo, "two", HEAD + "| B |\n" + ROW_X)
        done = git(repo, "merge", "--no-edit", "one")
        with open(os.path.join(repo, "docs", "DECISIONS.md"), encoding="utf-8") as handle:
            merged = handle.read()
        check("git merge clean", done.returncode == 0, done.stdout + done.stderr)
        check("  both rows", "| A |\n" in merged and "| B |\n" in merged and "<<<<" not in merged, repr(merged))
        # The same merge without the driver config conflicts, so the pass above proves git called the driver.
        git(repo, "config", "--unset", "merge.rows.driver")
        git(repo, "checkout", "-q", "-b", "three", "main")
        commit_rows(repo, "three", HEAD + "| C |\n" + ROW_X)
        plain = git(repo, "merge", "--no-edit", "one")
        check("without the driver git conflicts", plain.returncode != 0, plain.stdout)


def main():
    """Run every case and print one PASS line or the FAIL lines.

    Returns:
        The exit code: 0 when all cases pass.
    """
    cases = [case_both_add_top_row, case_theirs_edits_ours_adds, case_theirs_removes, case_same_row_edited_differently,
             case_identical_changes, case_chain_and_edge, case_real_git_merge, case_review_crashes, case_fuzz]
    for case in cases:
        case()
    if failures:
        print("\n".join(failures))
        print("MERGE-ROWS TEST FAIL (%d)" % len(failures))
        return 1
    print("MERGE-ROWS TEST PASS (%d cases)" % len(cases))
    return 0


if __name__ == "__main__":
    sys.exit(main())
