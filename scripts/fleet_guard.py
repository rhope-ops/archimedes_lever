#!/usr/bin/env python3
"""Fleet guard: the one shared check that every fleet repo runs in pre-commit (scripts/git-hooks/pre-commit) and in CI
(scripts/check.sh "fleet guard"). It turns the fleet's written PowerShell rules into code (the Administrator, 2026-12-07).

The rules (each finding starts with its code):
    FG-HEADER  every .ps1/.psm1 and every generated paste .txt has the header block in its first HEADER_SCAN_LINES lines:
               the marking line MARKING, the line DUTIES and a "License:" line with text after it.
    FG-ASCII   pure ASCII (every byte < 0x80, so no UTF-8 BOM either) in .ps1/.psm1/.psd1, paste .txt and the app sources
               that a build embeds in a paste (config "ascii_globs"). Why: Windows PowerShell 5.1 reads a file without a
               BOM as Windows-1252, so the UTF-8 bytes of one curly quote or dash turn into several characters, and the
               bytes 0x91-0x94 among them become the smart quotes U+2018-U+201D, which PowerShell treats as real quote
               marks: a string ends early and the script fails to parse or runs different code.
    NIPR-*     the NIPR banned patterns of scripts/nipr_guard.py (recon, port and name probes, elevation, execution
               policy, AMSI/Defender tampering, encoded commands, base64 payloads, Invoke-Expression, download cradles).
    FG-PARSE   each .ps1/.psm1/.psd1 and paste .txt parses in Windows PowerShell 5.1 (PARSE_COMMAND). Runs only
               where powershell.exe exists (a Windows dev machine); on Linux CI it prints SKIP, and the ps51 workflow
               (reusable-ps51.yml) parses the same files on Windows.
    FG-LESSON  each lesson bullet of docs/LESSONS_LEARNED.md has a "Check:" field that names the guard or test that
               enforces it, or "Check: none (<reason>)".

Per-line allow: FG-ASCII only. A FG-ASCII finding is dropped when its own line has a comment (#, //, /* or <!--)
"guard-allow: FG-ASCII <reason of 10+ characters>" (for example `# guard-allow: FG-ASCII the u-umlaut is the vendor's
product name`). Each use prints an ALLOW line. No other rule has a per-line allow.
The NIPR rules never read the config: exclude_globs and header_exclude_globs cannot take a file out of the NIPR scan
(review of #395 MAJOR 1). scripts/check.sh also keeps its own "nipr guard" step (scripts/nipr_guard.py).

Config (optional): .fleet-guard.json at the repo root, keys (each a list of globs; "**" spans folders):
    "paste_globs"    generated paste bundles (default PASTE_GLOBS)
    "ascii_globs"    more files that must be pure ASCII, such as app HTML/JS embedded in a paste (default ASCII_GLOBS)
    "exclude_globs"  files the guard never reads (default EXCLUDE_GLOBS; a repo's list is added to the default)
    "license"        the License line text that --add-headers writes (default LICENSE_TEXT)
    "header_exclude_globs"  files FG-HEADER skips (default none). Only the public kit sets it (["**"]): kit files carry
                     no header block (the Administrator, 2026-12-07). Private repos and pastes need the full header.
The fleet-wide marking is MARKING, read from scripts/code_standard.py DOD_HEADER_NOTICES: change it there only.

Usage:
    python3 scripts/fleet_guard.py                 scan the tracked files
    python3 scripts/fleet_guard.py --staged        scan the files staged for commit (the pre-commit hook)
    python3 scripts/fleet_guard.py --only lessons  run one rule group: header, ascii, nipr, parse or lessons
    python3 scripts/fleet_guard.py --add-headers   add the header block to each .ps1/.psm1 that has none (paste .txt
                                                   files are generated: fix their build script instead)
    python3 scripts/fleet_guard.py --test          self-test in temporary folders
Prevents: a PowerShell file or paste without the marking header, with non-ASCII bytes that PS 5.1 misreads, with a NIPR
banned pattern, or that PS 5.1 cannot parse; a lesson with no named check
Network: none.
Writes: none; --add-headers rewrites the .ps1/.psm1 files that lack the header.
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nipr_guard  # noqa: E402 - scripts/nipr_guard.py: the one home of the NIPR banned patterns
from check_instructions import glob_regex  # noqa: E402 - the kit's one path-glob helper ("**" spans folders)
from code_standard import DOD_HEADER_NOTICES  # noqa: E402 - the one home of the DoD header lines (rule C1 T3)

ROOT = pathlib.Path(__file__).resolve().parent.parent
# The fleet-wide marking, duties and License lines live in scripts/code_standard.py DOD_HEADER_NOTICES (its T3 DoD
# header check reads the same tuple): change the marking there only (the Administrator, 2026-12-07).
MARKING, DUTIES = DOD_HEADER_NOTICES[0], DOD_HEADER_NOTICES[1]
LICENSE_TEXT = DOD_HEADER_NOTICES[2].split("License:", 1)[1].strip()  # what --add-headers writes after "License:"
RE_LICENSE = re.compile(r"License:\s*\S")
HEADER_SCAN_LINES = 40  # the header block sits at the top; 40 lines leaves room for a shebang and #Requires lines
CONFIG = ".fleet-guard.json"
PS_SUFFIXES = {".ps1", ".psm1"}
ASCII_PS_SUFFIXES = {".ps1", ".psm1", ".psd1"}
# The paste folders of reusable-ps51.yml (input paste_dir: paste, scripts/gov/paste) and any other paste/ folder.
PASTE_GLOBS = ["**/paste/*.txt"]
# App sources a build embeds in a paste (schima app/, ion src/app/, anax engine/admin/src/).
ASCII_GLOBS = ["app/**/*.html", "app/**/*.js", "app/**/*.css", "**/src/**/*.html", "**/src/**/*.js", "**/src/**/*.css"]
# Never read: third-party copies, archives, reference material and fake modules for tests.
EXCLUDE_GLOBS = [".git/**", "node_modules/**", "ref/**", "archive/**", "**/fake-pnp/**"]
LESSONS = "docs/LESSONS_LEARNED.md"
RE_CHECK_FIELD = re.compile(r"\bCheck:\s*\S")
# The Windows PowerShell 5.1 parser, run as -Command text (not a .ps1 file, so the machine's execution policy never
# needs a change: AGENTS.md hard rule 5). It only parses: no file is run, dot-sourced or imported. The list of
# repo-relative paths comes in the environment variable FG_PARSE_LIST (a file, one path per line).
PARSE_COMMAND = (
    "$ErrorActionPreference = 'Stop'; "
    "if ($PSVersionTable.PSVersion.Major -ne 5) { Write-Output ('FG-PARSE needs Windows PowerShell 5.1, not ' + $PSVersionTable.PSVersion); exit 1 }; "
    "$bad = 0; "
    "foreach ($rel in @(Get-Content -LiteralPath $env:FG_PARSE_LIST | Where-Object { $_.Trim() })) { "
    "$errs = $null; $toks = $null; "
    "$null = [System.Management.Automation.Language.Parser]::ParseFile((Join-Path (Get-Location).Path $rel), [ref]$toks, [ref]$errs); "
    "foreach ($e in @($errs)) { Write-Output ('{0}:{1}: FG-PARSE {2}' -f $rel, $e.Extent.StartLineNumber, $e.Message); $bad = 1 } }; "
    "exit $bad"
)
GROUPS = ("header", "ascii", "nipr", "parse", "lessons")
# The FG-ASCII per-line allow: a comment marker with a reason; it never applies to another rule.
RE_ASCII_ALLOW = re.compile(r"(?:#|//|/\*|<!--)\s*guard-allow:\s*FG-ASCII\s+(?P<reason>\S.{9,})")



def matches(rel: str, globs: list[str]) -> bool:
    """True when the repo-relative POSIX path matches any glob."""
    return any(glob_regex(g).match(rel) for g in globs)


def load_config(root: pathlib.Path) -> dict:
    """Read .fleet-guard.json over the defaults.

    Args:
        root: repository root.

    Returns:
        Dict with paste_globs, ascii_globs, exclude_globs (default plus repo), header_exclude_globs and license.

    Raises:
        ValueError: when the file is not a JSON object or a key is unknown (a typo must not relax the guard).
    """
    cfg = {"paste_globs": list(PASTE_GLOBS), "ascii_globs": list(ASCII_GLOBS), "exclude_globs": list(EXCLUDE_GLOBS),
           "header_exclude_globs": [], "license": LICENSE_TEXT}
    path = root / CONFIG
    if not path.is_file():
        return cfg
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) - set(cfg):
        raise ValueError(f"{CONFIG}: a JSON object with only the keys {sorted(cfg)}")
    for key in ("paste_globs", "ascii_globs", "header_exclude_globs"):
        if key in data:
            cfg[key] = [str(g) for g in data[key]]
    cfg["exclude_globs"] += [str(g) for g in data.get("exclude_globs", [])]
    cfg["license"] = str(data.get("license", LICENSE_TEXT))
    return cfg


def kinds(rel: str, cfg: dict) -> set[str]:
    """Return the rule groups that apply to one path.

    Args:
        rel: repo-relative POSIX path.
        cfg: the config from load_config.

    Returns:
        A subset of {"header", "ascii", "nipr", "parse"}; an excluded path keeps "nipr" when nipr_guard scans it.
    """
    # NIPR first, before any config glob: no config entry can take a file out of the NIPR scan.
    out: set[str] = {"nipr"} if nipr_guard.should_scan(rel) else set()
    if matches(rel, cfg["exclude_globs"]):
        return out
    suffix = pathlib.PurePosixPath(rel).suffix.lower()
    paste = suffix == ".txt" and matches(rel, cfg["paste_globs"])
    if suffix in PS_SUFFIXES or paste:
        out |= {"ascii", "parse"} if matches(rel, cfg["header_exclude_globs"]) else {"header", "ascii", "parse"}
    if suffix in ASCII_PS_SUFFIXES:
        out |= {"ascii", "parse"}
    if matches(rel, cfg["ascii_globs"]):
        out.add("ascii")
    return out


def check_header(rel: str, text: str) -> list[str]:
    """Return FG-HEADER findings: the marking, duties and License lines must all be in the first lines.

    Args:
        rel: repo-relative path.
        text: the file's text.

    Returns:
        One finding that names each missing line, or an empty list.
    """
    top = text.splitlines()[:HEADER_SCAN_LINES]
    missing = []
    if not any(MARKING in line for line in top):
        missing.append("the marking line")
    if not any(DUTIES in line for line in top):
        missing.append("the official-duties line")
    if not any(RE_LICENSE.search(line) for line in top):
        missing.append("a 'License:' line")
    if not missing:
        return []
    return [f"{rel}:1: FG-HEADER missing {', '.join(missing)} in the first {HEADER_SCAN_LINES} lines "
            "(python3 scripts/fleet_guard.py --add-headers; a paste: fix its build script)"]


def check_ascii(rel: str, data: bytes) -> tuple[list[str], list[str]]:
    """Return (FG-ASCII findings, ALLOW lines): one finding for each line with a byte of 0x80 or more.

    Args:
        rel: repo-relative path.
        data: the file's bytes.

    Returns:
        Findings "path:line:col: FG-ASCII ..." and ALLOW notes for lines with a guard-allow marker.
    """
    findings: list[str] = []
    allowed: list[str] = []
    for idx, raw in enumerate(data.split(b"\n")):
        col = next((i for i, b in enumerate(raw) if b >= 0x80), -1)
        if col < 0:
            continue
        line = raw.decode("utf-8", errors="replace")
        marker = RE_ASCII_ALLOW.search(line)
        if marker:
            allowed.append(f"ALLOW {rel}:{idx + 1}: FG-ASCII ({marker.group('reason').strip()})")
            continue
        what = "a UTF-8 BOM" if idx == 0 and raw.startswith(b"\xef\xbb\xbf") else f"byte 0x{raw[col]:02X}"
        findings.append(f"{rel}:{idx + 1}:{col + 1}: FG-ASCII {what}: use plain ASCII (PS 5.1 reads BOM-less UTF-8 as Windows-1252)")
    return findings, allowed


def check_lessons(root: pathlib.Path) -> list[str]:
    """Return FG-LESSON findings: each top-level lesson bullet of docs/LESSONS_LEARNED.md needs a "Check:" field.

    Args:
        root: repository root.

    Returns:
        One finding for each bullet ("- " at the line start, with its indented continuation lines) with no field.
    """
    path = root / LESSONS
    if not path.is_file():
        return []
    findings: list[str] = []
    bullets: list[tuple[int, str]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if line.startswith("- "):
            bullets.append((idx + 1, line))
        elif bullets and line.startswith("  ") and line.strip():
            bullets[-1] = (bullets[-1][0], bullets[-1][1] + " " + line.strip())
    for lineno, text in bullets:
        if not RE_CHECK_FIELD.search(text):
            findings.append(f"{LESSONS}:{lineno}: FG-LESSON lesson has no 'Check:' field "
                            "(name the guard or test that enforces it, or 'Check: none (<reason>)')")
    return findings


def run_parse(root: pathlib.Path, rels: list[str]) -> tuple[list[str], str]:
    """Parse the files in Windows PowerShell 5.1 (PARSE_COMMAND).

    Args:
        root: repository root.
        rels: repo-relative paths to parse.

    Returns:
        (FG-PARSE findings, a SKIP line or "").
    """
    if not rels:
        return [], ""
    exe = shutil.which("powershell.exe") or shutil.which("powershell")
    if not exe:
        return [], "SKIP  FG-PARSE: no Windows PowerShell 5.1 here (the ps51 workflow parses these files on Windows)"
    with tempfile.NamedTemporaryFile("w", suffix=".lst", delete=False, encoding="ascii", errors="replace") as fh:
        fh.write("\n".join(rels))
        listing = fh.name
    try:
        env = dict(os.environ, FG_PARSE_LIST=listing)
        res = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-Command", PARSE_COMMAND],
                             capture_output=True, text=True, check=False, cwd=root, env=env)
    finally:
        pathlib.Path(listing).unlink(missing_ok=True)
    findings = [line.strip() for line in res.stdout.splitlines() if "FG-PARSE" in line]
    if res.returncode != 0 and not findings:
        findings.append(f"FG-PARSE the parser did not run (exit {res.returncode}): {res.stderr.strip()[:200]}")
    return findings, ""


def git_files(root: pathlib.Path, staged: bool) -> list[str]:
    """Return the tracked files, or with staged=True the added, copied, modified or renamed files staged for commit."""
    cmd = ["git", "-C", str(root), "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR"] if staged \
        else ["git", "-C", str(root), "ls-files", "-z"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return [p for p in res.stdout.split("\0") if p]


def read_bytes(root: pathlib.Path, rel: str, staged: bool) -> bytes | None:
    """Return a file's bytes: the staged copy (git show :path) with staged=True, else the work tree copy."""
    if staged:
        res = subprocess.run(["git", "-C", str(root), "show", f":{rel}"], capture_output=True, check=False)
        return res.stdout if res.returncode == 0 else None
    path = root / rel
    return path.read_bytes() if path.is_file() else None


def scan_file(rel: str, data: bytes, want: set[str]) -> tuple[list[str], list[str]]:
    """Run the text rules (header, ascii, nipr) in want on one file.

    Args:
        rel: repo-relative path.
        data: the file's bytes.
        want: the rule groups to run on it.

    Returns:
        (findings, ALLOW lines).
    """
    findings: list[str] = []
    allowed: list[str] = []
    text = data.decode("utf-8", errors="replace")
    if "header" in want:
        findings += check_header(rel, text)
    if "ascii" in want:
        found, notes = check_ascii(rel, data)
        findings += found
        allowed += notes
    if "nipr" in want:
        findings += nipr_guard.scan_text(rel, text)
    return findings, allowed


def scan(root: pathlib.Path, staged: bool = False, only: str | None = None) -> tuple[list[str], list[str]]:
    """Scan a repo and return (findings, notes); the notes are the ALLOW and SKIP lines.

    Args:
        root: repository root.
        staged: scan the staged files only (the pre-commit hook).
        only: one rule group of GROUPS, or None for all.

    Returns:
        (findings, notes).
    """
    cfg = load_config(root)
    groups = {only} if only else set(GROUPS)
    findings: list[str] = []
    notes: list[str] = []
    to_parse: list[str] = []
    for rel in git_files(root, staged):
        want = kinds(rel, cfg) & groups
        if not want:
            continue
        data = read_bytes(root, rel, staged)
        if data is None:
            continue
        found, allowed = scan_file(rel, data, want)
        findings += found
        notes += allowed
        if "parse" in want:
            to_parse.append(rel)
    if "parse" in groups:
        found, skip = run_parse(root, to_parse)
        findings += found
        notes += [skip] if skip else []
    if "lessons" in groups:
        findings += check_lessons(root)
    return findings, notes


def header_block(license_text: str) -> str:
    """Return the header block as PowerShell "#" comment lines (--add-headers writes only .ps1 and .psm1 files)."""
    return f"# {MARKING}\n# {DUTIES}\n# License: {license_text}\n"


def add_headers(root: pathlib.Path) -> list[str]:
    """Add the header block to the top of each tracked .ps1/.psm1 that lacks it (after a shebang line, if any).

    Args:
        root: repository root.

    Returns:
        The repo-relative paths it changed.
    """
    cfg = load_config(root)
    changed: list[str] = []
    for rel in git_files(root, staged=False):
        suffix = pathlib.PurePosixPath(rel).suffix.lower()
        if suffix not in PS_SUFFIXES or "header" not in kinds(rel, cfg):
            continue
        path = root / rel
        data = path.read_bytes()
        if not check_header(rel, data.decode("utf-8", errors="replace")):
            continue
        bom = data.startswith(b"\xef\xbb\xbf")
        body = data[3:] if bom else data
        # Keep a BOM when the file has other non-ASCII bytes: without it PS 5.1 would read them as Windows-1252.
        keep_bom = bom and any(b >= 0x80 for b in body)
        newline = b"\r\n" if b"\r\n" in body[:2000] else b"\n"
        block = header_block(cfg["license"]).encode("ascii").replace(b"\n", newline)
        first, sep, rest = body.partition(newline)
        new = first + sep + block + rest if first.startswith(b"#!") else block + body
        path.write_bytes((b"\xef\xbb\xbf" if keep_bom else b"") + new)
        changed.append(rel)
    return changed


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
        ("a guard-allow string is no FG-ASCII allow", {"a.ps1": head + b"$m = 'caf\xc3\xa9 guard-" + b"allow: FG-ASCII some reason here'\n"},
         "FG-ASCII"),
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


def _test_add_headers() -> bool:
    """--add-headers adds the block below a shebang, keeps CRLF, and a second run changes nothing."""
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        _write_repo(root, {"s.ps1": b"#!/usr/bin/env pwsh\r\nWrite-Host 'x'\r\n", "t.psm1": b"function A { }\n"})
        first = add_headers(root)
        second = add_headers(root)
        text = (root / "s.ps1").read_bytes()
        return (sorted(first) == ["s.ps1", "t.psm1"] and not second and text.startswith(b"#!/usr/bin/env pwsh\r\n# UNCLASSIFIED")
                and b"\r\n# License: " in text and not check_header("t.psm1", (root / "t.psm1").read_text()))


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
                      ("--add-headers", _test_add_headers()),
                      ("FG-PARSE", _test_parse())):
        failed += not ok
        print(("ok   " if ok else "FAIL ") + label)
    print("FLEET GUARD TEST PASS" if not failed else "FLEET GUARD TEST FAIL")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run the scan, --add-headers or the self-test.

    Args:
        argv: the command-line arguments (None: sys.argv).

    Returns:
        Exit code 0 on a clean scan or pass, 1 on findings or a refused config.
    """
    parser = argparse.ArgumentParser(description="Fleet guard: header, ASCII, NIPR patterns, PS 5.1 parse, lessons")
    parser.add_argument("--staged", action="store_true", help="scan the files staged for commit")
    parser.add_argument("--only", choices=GROUPS, help="run one rule group")
    parser.add_argument("--add-headers", action="store_true", help="add the header block to .ps1/.psm1 files that lack it")
    parser.add_argument("--test", action="store_true", help="run the self-test")
    parser.add_argument("--root", type=pathlib.Path, default=ROOT, help="repository root")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    if args.add_headers:
        changed = add_headers(args.root)
        print("\n".join(f"header added: {rel}" for rel in changed) or "header: every .ps1/.psm1 has one")
        return 0
    try:
        findings, notes = scan(args.root, staged=args.staged, only=args.only)
    except ValueError as err:
        print(f"FLEET GUARD FAIL: {err}")
        return 1
    for line in notes + findings:
        print(line)
    print("FLEET GUARD PASS" if not findings else f"FLEET GUARD FAIL ({len(findings)} findings)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
