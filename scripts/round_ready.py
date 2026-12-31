#!/usr/bin/env python3
"""Say if every test ran, green, on the exact files that main has now. Run it before you call a round ready.

A pull request can run only the tests of the parts that it changes (scripts/docs_only.sh --parts), and two pull requests can meet on main
for the first time. So a green pull request does not prove the version that a person gets. The proof is one of these:
  1. a green run of main-checks on this commit of main (at night, or started by hand);
  2. the newest runs of the merged pull request are green, and its ps51 run left no test out and tested exactly the files that main has.
The last step of a full run has the Git tree that it tested in its name, so a run of other files is no proof.
A commit with only documents (scripts/docs_only.sh says which) needs no new run: the commit before it counts.

Usage:
    python3 scripts/round_ready.py          # in the app's repository; prints ROUND READY PASS or FAIL
    python3 scripts/round_ready.py --test   # self-test; prints ROUND READY TEST PASS
Outputs: one line, exit 0 for PASS, exit 1 for FAIL, for no answer of GitHub or for a Git error.
Prevents: a round on a version that no full run tested.
Network: github.com (git fetch of main), api.github.com (gh api, read only).
Writes: the fetched commits in .git (the self-test: a temporary folder).
Credentials: the sign-in of gh and git. It prints none.
"""
import itertools
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
MARK = "Every test file ran"   # the step of reusable-ps51.yml; docs_only_ci_test.py compares the name
LIMIT = 30                     # commits with only documents
RED = "red"


def git(*args):
    """Return the output of one git command; a git error raises.

    Args:
        *args: the words of the command.

    Returns:
        the output without the last line end.
    """
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def github(path):
    """Return the answer of the GitHub API for this repository.

    Args:
        path: the path after repos/OWNER/NAME/.

    Returns:
        the JSON value.
    """
    out = subprocess.run(["gh", "api", "repos/{owner}/{repo}/" + path], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def green_run(ask, sha, names, tree):
    """Return the address of the run that proves the files of tree, RED, or "". It reads the runs of each workflow from the newest back.

    Args:
        ask: the function that asks GitHub (github).
        sha: the commit that the runs name as their head.
        names: the workflows that must be green; one of their jobs has the step MARK with the tree that it tested.
        tree: the Git tree that must have been tested. A pull request tests a merge with main, not the files of its head.

    Returns:
        the address of the run, RED when a newest run is not green (also one that still runs), or "" for no proof.
    """
    runs = sorted(ask(f"actions/runs?head_sha={sha}&per_page=100")["workflow_runs"], key=lambda r: r["run_started_at"], reverse=True)
    of = {name: [r for r in runs if r["name"] == name] for name in names}
    if any(rows and rows[0]["conclusion"] != "success" for rows in of.values()):
        return RED
    for row in itertools.chain(*of.values()) if all(of.values()) else ():
        if row["conclusion"] != "success":   # an older run counts only when nothing after it was red
            break
        jobs = ask(f"actions/runs/{row['id']}/jobs?per_page=100")["jobs"]
        if any(s["name"] == f"{MARK} {tree}" and s["conclusion"] == "success" for j in jobs for s in j["steps"]):
            return row["html_url"]
    return ""


def only_documents(old, new):
    """True when the change from commit old to commit new has only documents.

    Args:
        old: a commit.
        new: a later commit.

    Returns:
        True or False.
    """
    done = subprocess.run(["bash", str(HERE / "docs_only.sh"), old, new], capture_output=True, text=True, check=False)
    return done.stdout.strip() == "true"


def proof(ask, commit, names, merged):
    """Return the address of the run that proves commit, RED, or "". A commit with only documents passes the question to its first parent.

    Args:
        ask: the function that asks GitHub.
        commit: the commit to prove.
        names: the workflows that must be green on it.
        merged: True for a commit of main: then the pull request that it merged can be the proof.

    Returns:
        the address of a run, RED when a run on the way is not green, or "" for no proof.
    """
    for _ in range(LIMIT):
        tree = git("rev-parse", commit + "^{tree}")
        found = green_run(ask, commit, names, tree)
        parents = git("rev-list", "--parents", "-n", "1", commit).split()[1:]
        if not found and merged and len(parents) == 2:
            pull = ("ps51", "local-checks")
            same = tree == git("rev-parse", parents[1] + "^{tree}")
            found = proof(ask, parents[1], pull, False) if same else green_run(ask, parents[1], pull, tree)
        if found or not parents or not only_documents(parents[0], commit):
            return found
        commit = parents[0]
    return ""


def main():
    """Print the answer for main of this repository.

    Returns:
        the exit code.
    """
    try:
        git("fetch", "-q", "origin", "main")
        sha = git("rev-parse", "FETCH_HEAD")
        found = proof(github, sha, ("main-checks",), True)
    except (subprocess.CalledProcessError, ValueError, KeyError) as error:
        print(f"ROUND READY FAIL: no answer from git or GitHub: {(getattr(error, 'stderr', '') or str(error)).strip()[:200]}")
        return 1
    if found and found != RED:
        print(f"ROUND READY PASS: every test ran, green, on the files of main {sha[:8]}: {found}")
        return 0
    why = "the newest check run is not green, or still runs," if found else "no green full run"
    print(f"ROUND READY FAIL: {why} on the files of main {sha[:8]}. Start main-checks on main by hand, wait until it is green, "
          "then run this again.")
    return 1


FULL, PART, OTHER = "full", "part", "other"   # a full run, a run of some parts, a full run that tested other files than its commit has
BOTH = (("ps51", FULL), ("local-checks", PART))
# One case: its name, the commits on main before the merge, the file that the pull request changes after its run.
# Then: the file that main changes after the merge, the runs, and the wanted answer.
# A run: its workflow, its steps, and its result when that is not "success". A later run in the list is the newer one.
CASES = [
    ("a full pull request, main has its files", 0, None, None, {"pr": BOTH}, True),
    ("a pull request of some parts", 0, None, None, {"pr": (("ps51", PART), ("local-checks", PART))}, False),
    ("a full ps51 run, local-checks red", 0, None, None, {"pr": BOTH[:1]}, False),
    ("main had one more commit", 1, None, None, {"pr": BOTH}, False),
    ("main had one more commit, and the pull request ran after it", 1, None, None, {"pr": (("ps51", "main"), ("local-checks", PART))}, True),
    ("the pull request ran with a commit of main that is gone now", 0, None, None, {"pr": (("ps51", OTHER), ("local-checks", PART))}, False),
    ("a full night, then a night that had nothing to do", 1, None, None, {"main": (("main-checks", FULL), ("main-checks", PART))}, True),
    ("a full night, a red one, then one that had nothing to do", 1, None, None,
     {"main": (("main-checks", FULL), ("main-checks", FULL, "failure"), ("main-checks", PART))}, False),
    ("main had one more commit, then a night run", 1, None, None, {"pr": BOTH, "main": (("main-checks", FULL),)}, True),
    ("a main-checks run that tested nothing", 1, None, None, {"main": (("main-checks", PART),)}, False),
    ("a document after the full run of the pull request", 0, "docs/a.md", None, {"run": BOTH}, True),
    ("code after the full run of the pull request", 0, "x.py", None, {"run": BOTH}, False),
    ("a document on main after the merge", 0, None, "docs/a.md", {"pr": BOTH}, True),
    ("go.md on main after the merge", 0, None, "go.md", {"pr": BOTH}, True),
    ("code on main after the merge", 0, None, "x.py", {"pr": BOTH}, False),
    ("go.md on main, and main-checks is red there", 0, None, "go.md", {"pr": BOTH, "last": (("main-checks", FULL, "failure"),)}, False),
    ("a full pull request, and main-checks is red after it", 0, None, None, {"pr": BOTH, "main": (("main-checks", FULL, "failure"),)}, False),
    ("a green run, then a red one of the same commit", 0, None, None, {"pr": (*BOTH, ("local-checks", PART, "failure"))}, False),
    ("a red run, then a green one of the same commit", 0, None, None, {"pr": (("ps51", FULL, "failure"), *BOTH)}, True),
    ("a night run that still runs", 1, None, None, {"main": (("main-checks", FULL, None),)}, False),
    ("no run at all", 0, None, None, {}, False),
]


def self_test():
    """Build small repositories and compare the answer with the wanted one.

    Returns:
        the exit code.
    """
    for name in git("rev-parse", "--local-env-vars").split():   # a Git hook sets GIT_DIR: with it the test would change the real repo
        os.environ.pop(name, None)
    bad, here = 0, os.getcwd()
    who = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")

    def commit(path):
        """Change one file and commit it; returns the commit."""
        pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("line\n")
        git("add", "-A")
        git(*who, "commit", "-q", "-m", path)
        return git("rev-parse", "HEAD")

    for label, moved, later, after, runs, want in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                git("init", "-q", "-b", "main")
                for path in ("x.py", "docs/a.md", "go.md"):
                    commit(path)
                git("checkout", "-q", "-b", "work")
                at = {"run": commit("y.py")}
                if later:
                    commit(later)
                at["pr"] = git("rev-parse", "HEAD")
                git("checkout", "-q", "main")
                if moved:
                    commit("z.py")
                git(*who, "merge", "-q", "--no-ff", "-m", "merge", "work")
                at["main"] = git("rev-parse", "HEAD")
                if after:
                    at["last"] = commit(after)
                trees = {k: git("rev-parse", v + "^{tree}") for k, v in at.items()} | {OTHER: "0" * 40}
                table = [(at[k], *run, "success")[:4] for k, v in runs.items() for run in v]

                def ask(path, table=table, trees=trees):
                    """Answer as GitHub does, from the table."""
                    if "head_sha=" in path:
                        sha = path.split("head_sha=")[1].split("&")[0]
                        return {"workflow_runs": [{"id": i, "name": n, "html_url": f"run {i}", "run_started_at": i,
                                                   "conclusion": end} for i, (c, n, _, end) in enumerate(table) if c == sha]}
                    sha, _, kind, _ = table[int(path.split("/")[2])]
                    tree = trees.get(kind) or git("rev-parse", sha + "^{tree}")
                    return {"jobs": [{"steps": [{"name": f"{MARK} {tree}", "conclusion": "skipped" if kind == PART else "success"}]}]}
                got = proof(ask, git("rev-parse", "HEAD"), ("main-checks",), True) not in ("", RED)
            finally:
                os.chdir(here)
        bad += got != want
        print(f"{'ok  ' if got == want else 'FAIL'} {label}: ready={got} (want {want})")
    print("ROUND READY TEST " + ("FAIL" if bad else "PASS"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(self_test() if sys.argv[1:] == ["--test"] else main())
