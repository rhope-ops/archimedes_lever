#!/usr/bin/env python3
"""Check that the README links each gov-device paste script as one .txt link, and that no step file links another.

Usage:
    python3 scripts/readme_script_check.py [FOLDER]   # check a repo (scripts/check.sh "readme scripts"); default: this repo
    python3 scripts/readme_script_check.py --test     # self-test; prints README SCRIPTS TEST PASS

Inputs: `.check` of the repo, README.md, go.md (when it exists) and the files that the `audit-instructions:` lines of
`.check` name. The check is on only when `.check` has a line `readme-scripts: <N>` (N is 1 or more); with no such line it
prints a SKIP line and exits 0.
Rule (2026-12-01, updated 2026-12-03, docs/DECISIONS.md): the README front page links each gov paste script as either a raw
`https://raw.githubusercontent.com/<owner>/<repo>/<ref>/<path>.txt` link (public repos) or a relative repo-root `.txt` link
such as `paste/Ion-script.txt` (private repos where raw.githubusercontent.com returns 404), and that link is the latest
working version of the script (a version in testing counts). A repo has N such links (1 unless its project sets another
count). go.md and the other step files never link a `.txt` script that the README does not link.
Checks: (1) README.md holds N distinct `.txt` script paths (rejecting `..` traversal or backslashes); (2) each `.txt` script
link in go.md and in the `audit-instructions:` files (Markdown and HTML only; not README.md) is a path of the README;
(3) each path of the README that names this repo (the `origin` remote; all of them when there is no remote) exists in the
working tree; (4) with N = 1, the README holds the standard block (the Administrator, 2026-12-01, from Kanon): the line
`[**Open the script**](<script .txt link>)`, one empty line, then the line in BLOCK_TEXT.
Outputs: one line per finding as `file:line: text`, then `README SCRIPTS PASS` (exit 0) or `README SCRIPTS FAIL: <n> findings` (exit 1).
Prevents: a README that lists old scripts, or a current round that only go.md links (2026-12-01: ion README had 4 .txt links
and the current round was linked only from go.md; schima had 3); a script block in other words than Kanon's (2026-12-01: ion,
schima and archon each had their own wording, and the Administrator asked for the same block more than once).
Network: none.
Writes: nothing (the self-test: temporary folders).
Credentials: none.
"""
import argparse
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = re.compile(r"^\s*readme-scripts\s*:\s*(.*?)\s*$")
INSTRUCTIONS = re.compile(r"^\s*audit-instructions\s*:\s*(\S+)\s*$")
# A raw link: owner, repo, ref (one folder name), then the path of a .txt file (a query or fragment is not part of it).
RAW = re.compile(r"https://raw\.githubusercontent\.com/([^/\s\"'<>()\[\]]+)/([^/\s\"'<>()\[\]]+)/([^/\s\"'<>()\[\]]+)/"
                 r"([^\s\"'<>()\[\]?#]+?\.txt)", re.IGNORECASE)
# A relative repo-root Markdown or HTML href link to a .txt file (private repos where raw.githubusercontent.com returns 404).
REL = re.compile(
    r"(?:\]\(|href=[\"'])(?![a-zA-Z][a-zA-Z0-9+.-]*:|//|/)([^\s\"'<>()\[\]?#]+?\.txt)(?:[?#][^)\"'\s]*)?[\)\"']",
    re.IGNORECASE,
)
STEP_SUFFIXES = (".md", ".markdown", ".html", ".htm")
BLOCK_LINK = re.compile(
    r"^\[\*\*Open the script\*\*\]\(((?:https://raw\.githubusercontent\.com/|(?![a-zA-Z][a-zA-Z0-9+.-]*:|//|/))[^\s()]+?\.txt)\)$"
)
BLOCK_TEXT = "The steps to run it are at the top of the script. For the step-by-step test round, open [go.md](go.md)."


def _is_unsafe_rel(rel):
    """Return True when a relative path contains `..` traversal segments or backslashes."""
    return "\\" in rel or ".." in pathlib.PurePosixPath(rel).parts


def _strip_dot_slash(rel):
    """Strip only literal leading `./` prefixes without touching `..` or dot-prefixed filenames."""
    while rel.startswith("./"):
        rel = rel[2:]
    return rel


def read_settings(root):
    """Read the two kinds of `.check` lines this check uses.

    Args:
        root: the repo folder.

    Returns:
        (count, relative_only, globs): count is the N of `readme-scripts: <N> [relative]` or None when missing;
        relative_only is True when `relative` is set (private repos: forbid raw.githubusercontent.com links);
        globs are the `audit-instructions:` values. Raises ValueError for invalid or repeated `readme-scripts:` lines.
    """
    count, rel_only, globs = None, False, []
    path = root / ".check"
    for line in (path.read_text(encoding="utf-8").splitlines() if path.is_file() else []):
        key, step = KEY.match(line), INSTRUCTIONS.match(line)
        if key:
            parts = key.group(1).split()
            if count is not None or not parts or len(parts) > 2 or not parts[0].isdigit() or int(parts[0]) < 1:
                raise ValueError(".check: `readme-scripts:` takes `<N>` or `<N> relative` (N >= 1)")
            if len(parts) == 2 and parts[1].lower() != "relative":
                raise ValueError(".check: `readme-scripts:` optional second word must be `relative`")
            count, rel_only = int(parts[0]), (len(parts) == 2)
        elif step:
            globs.append(step.group(1))
    return count, rel_only, globs


def raw_links(path, repo=None):
    """Return the .txt script links of a file as (line, link, kind) tuples.

    Args:
        path: Markdown or HTML file to scan for raw URLs and relative repo-root `.txt` links.
        repo: Optional `owner/repo` prefix used for relative links (defaults to `local/repo`).

    Returns:
        A list of `(line_number, "owner/repo/relpath", kind)` tuples (`kind` in `raw`, `rel`, `unsafe`).
    """
    prefix = repo or "local/repo"
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        out += [(n, "%s/%s/%s" % (m.group(1), m.group(2), m.group(4)), "raw") for m in RAW.finditer(line)]
        for m in REL.finditer(line):
            raw_rel = m.group(1)
            if _is_unsafe_rel(raw_rel):
                out.append((n, "%s/%s" % (prefix, raw_rel), "unsafe"))
            else:
                out.append((n, "%s/%s" % (prefix, _strip_dot_slash(raw_rel)), "rel"))
    return out


def this_repo(root):
    """Return `owner/repo` of the `origin` remote, or None when there is none (the self-test, a clone with no remote)."""
    res = subprocess.run(["git", "-C", str(root), "remote", "get-url", "origin"], capture_output=True, text=True, check=False)
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", res.stdout.strip())
    return m.group(1) if m else None


def step_files(root, globs):
    """Return the step files to read: go.md and the files of the `audit-instructions:` globs, without README.md.

    Args:
        root: the repo folder.
        globs: the `audit-instructions:` values.

    Returns:
        A sorted list of paths: Markdown and HTML files only.
    """
    found = {root / "go.md"} if (root / "go.md").is_file() else set()
    for pattern in globs:
        found.update(p for p in root.glob(pattern) if p.is_file())
    readme = root / "README.md"
    return sorted(p for p in found if p != readme and p.suffix.lower() in STEP_SUFFIXES)


def block_findings(readme, rel_only=False):
    """Return findings when the README does not hold the standard script block (check 4).

    Args:
        readme: the path of README.md.
        rel_only: True when `.check` requires relative repo-root `.txt` links (forbidding `raw.githubusercontent.com`).

    Returns:
        A list of `README.md:line: text` findings; empty when the block is there.
    """
    lines = readme.read_text(encoding="utf-8", errors="replace").splitlines()
    for n, line in enumerate(lines):
        m = BLOCK_LINK.match(line.strip())
        if m:
            target = m.group(1)
            if rel_only and target.lower().startswith("https://"):
                return ["README.md:%d: raw.githubusercontent.com link forbidden by `readme-scripts: ... relative`; "
                        "use a relative repo-root .txt path" % (n + 1)]
            if not target.lower().startswith("https://") and _is_unsafe_rel(target):
                return ["README.md:%d: unsafe relative script path %s (no `..` or backslashes)" % (n + 1, target)]
            if lines[n + 1:n + 3] == ["", BLOCK_TEXT]:
                return []
            return ["README.md:%d: after the Open the script line, put one empty line, then exactly: %s" % (n + 1, BLOCK_TEXT)]
    return ["README.md:1: no standard script block: put the line [**Open the script**](<script .txt link>), one empty line, "
            "then: %s" % BLOCK_TEXT]


def check(root):
    """Run every check on the repo.

    Args:
        root: the repo folder.

    Returns:
        (count, findings): count is the N of `.check` (None: the check is off); findings are `file:line: text` lines.
    """
    count, rel_only, globs = read_settings(root)
    if count is None:
        return None, []
    readme = root / "README.md"
    if not readme.is_file():
        return count, ["README.md:1: missing: the README links the paste scripts"]
    repo = this_repo(root)
    links = raw_links(readme, repo)
    safe_links = [(n, link) for n, link, kind in links if kind != "unsafe"]
    allowed = {link for _, link in safe_links}
    out = ["README.md:%d: unsafe relative .txt script link %s (no `..` or backslashes)"
           % (n, link.split("/", 2)[2]) for n, link, kind in links if kind == "unsafe"]
    if rel_only:
        out += ["README.md:%d: raw.githubusercontent.com .txt link %s breaks on private repos (HTTP 404); use a relative path"
                % (n, link.split("/", 2)[2]) for n, link, kind in links if kind == "raw"]
    if len({link for _, link, _ in links}) != count:
        out.append("README.md:%d: %d distinct .txt script links, the rule is %d: link only the latest working script of each paste"
                   % (links[0][0] if links else 1, len({link for _, link, _ in links}), count))
    if count == 1:
        out += block_findings(readme, rel_only)
    for n, link in safe_links:
        owner, name, rel = link.split("/", 2)
        if (repo is None or ("%s/%s" % (owner, name)).lower() == repo.lower()) and not (root / rel).is_file():
            out.append("README.md:%d: %s is linked but is not in the repo" % (n, rel))
    for path in step_files(root, globs):
        rel_path = path.relative_to(root).as_posix()
        for n, link, kind in raw_links(path, repo):
            if kind == "unsafe":
                out.append("%s:%d: unsafe relative .txt script link %s (no `..` or backslashes)"
                           % (rel_path, n, link.split("/", 2)[2]))
            elif rel_only and kind == "raw":
                out.append("%s:%d: raw.githubusercontent.com .txt link %s breaks on private repos (HTTP 404); use a relative path"
                           % (rel_path, n, link.split("/", 2)[2]))
            elif link not in allowed:
                out.append("%s:%d: .txt script link %s is not on the README: link it there, or remove it here"
                           % (rel_path, n, link.split("/", 2)[2]))
    return count, out


def make_repo(root, check_text, files):
    """Write a sample repo into a folder (self-test helper).

    Args:
        root: the folder.
        check_text: the text of `.check`.
        files: a dict of relative path to text.
    """
    (root / ".check").write_text(check_text, encoding="utf-8")
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")


def _test_relative(run):
    """Run relative-link, traversal, HTML href, and rejected-URL self-test cases.

    Args:
        run: Helper callable `(name, check_text, files) -> (count, findings)`.

    Returns:
        A list of boolean pass/fail outcomes for each relative-link test case.
    """
    rel_block = "[**Open the script**](paste/Sample-script.txt)\n\n%s\n" % BLOCK_TEXT
    cases = [
        run("rel-pass", "readme-scripts: 1\n",
            {"README.md": rel_block, "paste/Sample-script.txt": "x",
             "go.md": "Open [the script](./paste/Sample-script.txt)\n"})[1] == [],
    ]
    found = run("rel-missing", "readme-scripts: 1\n", {"README.md": rel_block})[1]
    cases.append(len(found) == 1 and "not in the repo" in found[0])
    found = run("rel-step", "readme-scripts: 1\n",
                {"README.md": rel_block, "paste/Sample-script.txt": "x", "paste/Old.txt": "x",
                 "go.md": "Open [old](paste/Old.txt)\n"})[1]
    cases.append(len(found) == 1 and found[0].startswith("go.md:1:"))
    found = run("rel-trav-readme", "readme-scripts: 1\n",
                {"README.md": rel_block.replace("paste/", "../paste/"), "paste/Sample-script.txt": "x"})[1]
    cases.append(any("unsafe relative" in f for f in found))
    found = run("rel-trav-go", "readme-scripts: 1\n",
                {"README.md": rel_block, "paste/Sample-script.txt": "x",
                 "go.md": "Open [old](paste/../Old.txt)\n"})[1]
    cases.append(len(found) == 1 and "unsafe relative" in found[0])
    found = run("rel-html", "readme-scripts: 1\naudit-instructions: docs/*.html\n",
                {"README.md": rel_block, "paste/Sample-script.txt": "x", "paste/Old.txt": "x",
                 "docs/a.html": '<a href="paste/Old.txt">old</a>\n'})[1]
    cases.append(len(found) == 1 and found[0].startswith("docs/a.html:1:"))
    for bad_name, bad_target in (("nonraw", "https://github.com/o/r/blob/main/a.txt"),
                                 ("abs", "/paste/a.txt"), ("proto", "//example.com/a.txt")):
        found = run("bad-" + bad_name, "readme-scripts: 1\n",
                    {"README.md": "[**Open the script**](%s)\n\n%s\n" % (bad_target, BLOCK_TEXT)})[1]
        cases.append(any("0 distinct" in f for f in found) and any("no standard script block" in f for f in found))
    raw_url = "https://raw.githubusercontent.com/example-org/sample/main/paste/Sample-script.txt"
    cases.append(run("relonly-pass", "readme-scripts: 1 relative\n",
                     {"README.md": rel_block, "paste/Sample-script.txt": "x",
                      "go.md": "Open [the script](paste/Sample-script.txt)\n"})[1] == [])
    found = run("relonly-raw-readme", "readme-scripts: 1 relative\n",
                {"README.md": "[**Open the script**](%s)\n\n%s\n" % (raw_url, BLOCK_TEXT),
                 "paste/Sample-script.txt": "x"})[1]
    cases.append(any("raw.githubusercontent.com" in f for f in found))
    found = run("relonly-raw-go", "readme-scripts: 1 relative\n",
                {"README.md": rel_block, "paste/Sample-script.txt": "x", "go.md": "See %s\n" % raw_url})[1]
    cases.append(len(found) == 1 and "raw.githubusercontent.com" in found[0])
    try:
        run("relonly-badmode", "readme-scripts: 1 bogus\n", {"README.md": rel_block})
        cases.append(False)
    except ValueError:
        cases.append(True)
    return cases


def self_test():
    """Prove each finding and each non-finding in temporary folders with invented data.

    Returns:
        The exit code: 0 when every case passes.
    """
    base = "https://raw.githubusercontent.com/example-org/sample/main/"
    one = "Paste [the script](%sSample-script.txt)\n" % base
    block = "[**Open the script**](%sSample-script.txt)\n\n%s\n" % (base, BLOCK_TEXT)
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        def run(name, check_text, files):
            """Build a sample repo and return the (count, findings) of the check."""
            root = pathlib.Path(tmp) / name
            root.mkdir()
            make_repo(root, check_text, files)
            return check(root)

        cases.append(run("off", "", {"README.md": one * 3})[0] is None)
        count, found = run("pass", "readme-scripts: 1\naudit-instructions: docs/*.md\n",
                           {"README.md": block + one, "Sample-script.txt": "x", "go.md": one, "docs/a.md": "1. Open it.\n"})
        cases.append(count == 1 and found == [])
        found = run("wording", "readme-scripts: 1\n", {"README.md": one, "Sample-script.txt": "x"})[1]
        cases.append(len(found) == 1 and "no standard script block" in found[0])
        found = run("line2", "readme-scripts: 1\n", {"README.md": block.replace("For the step", "For a step"),
                                                      "Sample-script.txt": "x"})[1]
        cases.append(len(found) == 1 and found[0].startswith("README.md:1: after the Open the script line"))
        found = run("many", "readme-scripts: 1\n", {"README.md": block + one.replace("Sample", "Old"), "Sample-script.txt": "x",
                                                    "Old-script.txt": "x"})[1]
        cases.append(len(found) == 1 and "2 distinct" in found[0])
        found = run("step", "readme-scripts: 1\naudit-instructions: docs/*.md\naudit-instructions: docs/*.png\n",
                    {"README.md": block, "Sample-script.txt": "x", "Round-r2.txt": "x",
                     "go.md": '<a href="%sRound-r2.txt?x=1">r2</a>' % base, "docs/a.md": "see %sRound-r2.txt\n" % base,
                     "docs/b.png": "%sRound-r2.txt" % base})[1]
        cases.append(len(found) == 2 and found[0].startswith("docs/a.md:1:") and found[1].startswith("go.md:1:"))
        found = run("missing", "readme-scripts: 1\n", {"README.md": block})[1]
        cases.append(len(found) == 1 and "not in the repo" in found[0])
        cases += _test_relative(run)
        cases.append(run("count2", "readme-scripts: 2\n", {"README.md": one + one.replace("Sample", "Two"),
                                                          "Sample-script.txt": "x", "Two-script.txt": "x"})[1] == [])
        try:
            run("bad", "readme-scripts: 0\n", {"README.md": one})
            cases.append(False)
        except ValueError:
            cases.append(True)
    print("README SCRIPTS TEST %s" % ("PASS" if all(cases) else "FAIL %s" % cases))
    return 0 if all(cases) else 1


def main():
    """Parse the command line and run the chosen step.

    Returns:
        The exit code: 0 on a pass or a skip, 1 on a finding.
    """
    ap = argparse.ArgumentParser(description="Check the .txt script links of the README and the step files.")
    ap.add_argument("folder", nargs="?", default=str(ROOT), help="the repo folder (default: this repo)")
    ap.add_argument("--test", action="store_true", help="run the self-test")
    args = ap.parse_args()
    if args.test:
        return self_test()
    try:
        count, found = check(pathlib.Path(args.folder).resolve())
    except ValueError as err:
        print("README SCRIPTS FAIL: %s" % err)
        return 1
    if count is None:
        print("README SCRIPTS SKIP: .check has no `readme-scripts:` line")
        return 0
    print("\n".join(found + ["README SCRIPTS PASS" if not found else "README SCRIPTS FAIL: %d findings" % len(found)]))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
