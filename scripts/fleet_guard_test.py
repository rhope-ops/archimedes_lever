#!/usr/bin/env python3
"""Self-test of scripts/fleet_guard.py: each rule, the config, --add-headers and FG-PARSE, in temporary git repos.

Each text case runs twice: in staged mode (the pre-commit hook) and in tracked mode (CI). It includes the review
repros of #395 (2026-12-07): a config glob never takes a file out of the NIPR scan, and a "guard-allow" text in a
string literal is no allow.

Usage: python3 scripts/fleet_guard_test.py (scripts/check.sh selftest "fleet_guard" runs it).
Network: none.
Writes: temporary folders only (removed at the end).
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_instructions import glob_regex  # noqa: E402 - the kit's one path-glob helper
from fleet_guard import CONFIG, DUTIES, LESSONS, MARKING, OLD_MARKING, add_headers, check_header, header_block, move_into_block, scan  # noqa: E402 - the code under test

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)


def _write_repo(tmp: pathlib.Path, files: dict[str, bytes]) -> None:
    """Create a git repo in tmp with the given files staged."""
    subprocess.run(["git", "init", "-q", str(tmp)], check=True)
    subprocess.run(["git", "-C", str(tmp), "config", "core.autocrlf", "false"], check=True)
    for rel, data in files.items():
        (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp / rel).write_bytes(data)
    subprocess.run(["git", "-C", str(tmp), "add", "-A"], check=True)


def _test_cases() -> list[tuple[str, dict[str, bytes], str]]:
    """Build the self-test cases.

    Returns:
        (label, files {path: bytes}, expected code or "" for a clean scan) tuples.
    """
    head = header_block("MIT").encode()
    ok = head + b"Write-Host 'hi'\n"
    smart = b"Write-Host \xe2\x80\x98hi\xe2\x80\x99\n"  # curly quotes U+2018/U+2019 in UTF-8
    allow = b"$n = 'Gr\xc3\xbc\xc3\x9fe'  # guard-" + b"allow: FG-ASCII vendor product name keeps its umlaut\n"
    lesson_ok = b"# L\n\n- **A.** Do x. Check: scripts/a.py.\n- **B.** Do y.\n  More. Check: none (review only).\n"
    lesson_bad = b"# L\n\n- **A.** Do x. Check: scripts/a.py.\n- **B.** Do y.\n"
    return [
        ("clean ps1 passes", {"a.ps1": ok}, ""),
        ("ps1 without header fails", {"a.ps1": b"Write-Host 'hi'\n"}, "FG-HEADER"),
        # The marking move (2026-12-19): the old UNCLASSIFIED line passes for one release; another word fails.
        ("old marking line still passes", {"a.ps1": head.replace(b"UNCONTROLLED.", b"UNCLASSIFIED.") + b"x\n"}, ""),
        ("other marking word fails", {"a.ps1": head.replace(b"UNCONTROLLED.", b"PUBLIC.") + b"x\n"}, "FG-HEADER"),
        ("License line needs text", {"a.ps1": head.replace(b"License: MIT", b"License:") + b"x\n"}, "FG-HEADER"),
        ("paste .txt without header fails", {"paste/app.txt": b"Write-Host 'hi'\n"}, "FG-HEADER"),
        ("a .txt outside paste/ is not a paste", {"notes/readme.txt": b"plain notes \xe2\x80\x94 here\n"}, ""),
        ("smart quotes in ps1 fail", {"a.ps1": head + smart}, "FG-ASCII"),
        ("UTF-8 BOM in psm1 fails", {"m.psm1": b"\xef\xbb\xbf" + head}, "FG-ASCII"),
        ("non-ASCII in app html fails", {"app/index.html": b"<p>caf\xc3\xa9</p>\n"}, "FG-ASCII"),
        ("guard-allow with reason drops FG-ASCII", {"a.ps1": head + allow}, ""),
        ("NIPR pattern in ps1 fails", {"a.ps1": head + b"Invoke-" + b"Expression $x\n"}, "NIPR-5"),
        ("excluded ref/ file is not read", {"ref/old.ps1": b"no header\n"}, ""),
        ("lesson bullets with Check pass", {LESSONS: lesson_ok}, ""),
        ("lesson bullet without Check fails", {LESSONS: lesson_bad}, "FG-LESSON"),
        ("header_exclude_globs skips FG-HEADER only", {"a.ps1": b"Write-Host 'hi'\n",
                                                       CONFIG: b'{"header_exclude_globs": ["**"]}'}, ""),
        ("header_exclude_globs keeps FG-ASCII", {"a.ps1": smart, CONFIG: b'{"header_exclude_globs": ["**"]}'}, "FG-ASCII"),
        ("config exclude_globs drops a file", {"x/b.ps1": b"none\n", CONFIG: b'{"exclude_globs": ["x/**"]}'}, ""),
        # Review of #395 MAJOR 1 (exact repro): a config glob never takes a file out of the NIPR scan.
        ("exclude_globs cannot skip NIPR (review repro)", {"engine/run.ps1": b"powershell.exe -Execution" + b"Policy By" + b"pass\n",
                                                          CONFIG: b'{"exclude_globs": ["engine/**"]}'}, "NIPR-1"),
        ("header_exclude_globs cannot skip NIPR", {"a.ps1": b"Invoke-" + b"Expression $x\n",
                                                   CONFIG: b'{"header_exclude_globs": ["**"]}'}, "NIPR-5"),
        # Re-review of #400 MINOR 1 (repro): a "#" inside a string is no comment, so no allow.
        ("a guard-allow '#' inside a string is no allow", {"a.ps1": head + b"$m = '\xe2\x80\x98x # guard-" + b"allow: FG-ASCII reason text here'\n"},
         "FG-ASCII"),
        ("a guard-allow string is no FG-ASCII allow", {"a.ps1": head + b"$m = 'caf\xc3\xa9 guard-" + b"allow: FG-ASCII some reason here'\n"},
         "FG-ASCII"),
        # Re-review of #395 MINOR 1 (repro): a quote of the other kind inside a string is text, so the allow holds.
        ("a nested quote keeps the allow", {"a.ps1": head + b"$m = 'a\" caf\xc3\xa9' # guard-" + b"allow: FG-ASCII reason text here\n"},
         ""),
        # Re-review of #395 MINOR 2: a marker inside a here-string is string text, so no allow.
        ("a guard-allow inside a here-string is no allow", {"a.ps1": head + b"$m = @'\ncaf\xc3\xa9 # guard-" +
                                                            b"allow: FG-ASCII reason text here\n'@\n"}, "FG-ASCII"),
        ("unknown config key fails closed", {"a.ps1": ok, CONFIG: b'{"exclude": ["x/**"]}'}, "CONFIG"),
    ]


def _run_case(files: dict[str, bytes], staged: bool) -> list[str]:
    """Scan a temporary repo holding files (text rules and lessons; parse is tested on its own).

    Args:
        files: {repo-relative path: bytes}.
        staged: scan in staged mode (else tracked mode).

    Returns:
        The findings, or one "CONFIG ..." line when the config is refused.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        _write_repo(root, files)
        try:
            found: list[str] = []
            for group in ("header", "ascii", "nipr", "lessons"):
                found += scan(root, staged=staged, only=group)[0]
            return found
        except ValueError as err:
            return [f"CONFIG {err}"]


def _test_staged_lessons() -> bool:
    """--staged FG-LESSON checks only the lesson bullets the commit adds or edits (re-review of #401 MINOR 2).

    Returns:
        True when a new bullet with a field passes, a new bullet without one fails alone, and CI sees all three.
    """
    old = b"# L\n\n- **A.** Old lesson, no field yet.\n- **B.** Another old one.\n"
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        _write_repo(root, {LESSONS: old})
        git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(git + ["commit", "-qm", "base"], check=True)
        (root / LESSONS).write_bytes(old + b"- **C.** New lesson. Check: scripts/a.py.\n")
        subprocess.run(git + ["add", "-A"], check=True)
        good = scan(root, staged=True, only="lessons")[0]
        (root / LESSONS).write_bytes(old + b"- **C.** New lesson with no field.\n")
        subprocess.run(git + ["add", "-A"], check=True)
        bad = scan(root, staged=True, only="lessons")[0]
        tracked = scan(root, staged=False, only="lessons")[0]
    return not good and len(bad) == 1 and ":5:" in bad[0] and len(tracked) == 3


def _test_add_headers() -> bool:
    """--add-headers adds the block below a shebang, keeps CRLF, and a second run changes nothing."""
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        _write_repo(root, {"s.ps1": b"#!/usr/bin/env pwsh\r\nWrite-Host 'x'\r\n", "t.psm1": b"function A { }\n"})
        first = add_headers(root)
        second = add_headers(root)
        text = (root / "s.ps1").read_bytes()
        return (sorted(first) == ["s.ps1", "t.psm1"] and not second and text.startswith(b"#!/usr/bin/env pwsh\r\n# UNCONTROLLED")
                and b"\r\n# License: " in text and not check_header("t.psm1", (root / "t.psm1").read_text()))


def _test_move_old_marking() -> bool:
    """move_into_block also moves a "#" header trio that has the old marking line (the 2026-12-19 marking move).

    Returns:
        True when the case passes.
    """
    old = header_block("MIT").replace(MARKING, OLD_MARKING).encode() + b"<#\n.SYNOPSIS\n  X.\n#>\n"
    moved = move_into_block(old)
    return moved != old and moved.startswith(b"<#\n.NOTES\n  ") and moved.count(b"License: MIT") == 1


def _test_add_headers_block() -> bool:
    """--add-headers writes into an opening "<#" block (code standard C1 reads one header), and moves the "#" lines of
    an earlier run into that block (the v1.4.0 rollout layout), puts ".NOTES" above the v1.4.1 layout; a second run
    changes nothing.

    Returns:
        True when the case passes.
    """
    old = header_block("MIT").encode() + b"<#\n.SYNOPSIS\n  X.\n#>\n$a = 1\n"
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        v141 = b"<#\n  " + MARKING.encode() + b"\n  " + DUTIES.encode() + b"\n  License: MIT\n.SYNOPSIS\n  X.\n#>\n"
        _write_repo(root, {"n.ps1": b"<#\n.SYNOPSIS\n  X.\n#>\n$a = 1\n", "o.ps1": old, "p.ps1": b"<# .SYNOPSIS X. #>\n",
                           "q.ps1": v141})
        first = add_headers(root)
        second = add_headers(root)
        n, o, q = (root / "n.ps1").read_bytes(), (root / "o.ps1").read_bytes(), (root / "q.ps1").read_bytes()
        # ".NOTES" first: text before the first help keyword would make Get-Help drop .SYNOPSIS.
        want = b"<#\n.NOTES\n  UNCONTROLLED"
        return (first == ["n.ps1", "o.ps1", "p.ps1", "q.ps1"] and not second and n.startswith(want) and o.startswith(want)
                and q.startswith(want) and q.count(b".NOTES") == 1
                and b"  License: MIT\n.SYNOPSIS" in o and not check_header("n.ps1", n.decode())
                and (root / "p.ps1").read_bytes().endswith(b"See LICENSE.\n  .SYNOPSIS X. #>\n"))


def _test_parse() -> bool:
    """FG-PARSE finds a 5.1 parse error where powershell.exe exists (else the SKIP line is the expected result)."""
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        _write_repo(root, {"bad.ps1": header_block("MIT").encode() + b"function Get-X {\n", "good.ps1": b"$a = 1\n"})
        findings, notes = scan(root, only="parse")
        if notes:
            print("note " + notes[0])
            return notes[0].startswith("SKIP") and not findings
        return len(findings) == 1 and findings[0].startswith("bad.ps1:")


def _test_staged_parse() -> bool:
    """--staged FG-PARSE parses the staged bytes, not the work tree (Neon review, 2026-12-07: "git add -p" bypass).

    Returns:
        True when the parser gets the staged (bad) bytes while the work tree holds a good copy.
    """
    import fleet_guard  # the module itself, to watch what run_parse gets

    seen: dict[str, bytes] = {}
    real = fleet_guard.run_parse

    def watch(root: pathlib.Path, rels: list[str], staged: dict[str, bytes] | None = None) -> tuple[list[str], str]:
        """Record the staged bytes that scan passes to run_parse; parse nothing."""
        seen.update(staged or {})
        return [], ""

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        bad = header_block("MIT").encode() + b"function Get-X {\n"
        _write_repo(root, {"s.ps1": bad})
        (root / "s.ps1").write_bytes(header_block("MIT").encode() + b"function Get-X { }\n")
        fleet_guard.run_parse = watch
        try:
            scan(root, staged=True, only="parse")
        finally:
            fleet_guard.run_parse = real
    return seen.get("s.ps1") == bad


def self_test() -> int:
    """Run the self-test cases, each in staged and tracked mode.

    Returns:
        Exit code 0 when every case passes, else 1.
    """
    failed = 0
    for label, files, expect in _test_cases():
        for staged in (True, False):
            found = _run_case(files, staged)
            ok = not found if not expect else any(expect in f for f in found)
            failed += not ok
            print(("ok   " if ok else "FAIL ") + label + (" (staged)" if staged else "") + ("" if ok else f": {found}"))
    for label, ok in (("glob ** spans folders", bool(glob_regex("**/paste/*.txt").match("scripts/gov/paste/a.txt"))),
                      ("glob * stays in one folder", not glob_regex("app/*.js").match("app/x/a.js")),
                      ("--staged lessons: only changed bullets", _test_staged_lessons()),
                      ("--add-headers", _test_add_headers()),
                      ("--add-headers into the <# block", _test_add_headers_block()),
                      ("old marking trio moves into the <# block", _test_move_old_marking()),
                      ("FG-PARSE", _test_parse()),
                      ("--staged FG-PARSE reads the staged copy", _test_staged_parse())):
        failed += not ok
        print(("ok   " if ok else "FAIL ") + label)
    print("FLEET GUARD TEST PASS" if not failed else "FLEET GUARD TEST FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(self_test())
