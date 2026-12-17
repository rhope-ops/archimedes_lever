#!/usr/bin/env python3
"""PS 5.1 types: finds .NET types that Windows PowerShell 5.1 does not load by itself.

PowerShell 7 (the dev machine and the Linux CI) loads System.IO.Compression.FileSystem, Windows Forms and similar
assemblies on first use; Windows PowerShell 5.1 (the gov device and the ps51 runner) does not, and stops with "Unable to
find type". This check fails a file that uses such a type with no `Add-Type -AssemblyName <assembly>` (or an assembly
Load call) in the file itself or in a file it imports or dot-sources (one level). A built paste .txt is one file, so its
own Add-Type lines count. A test file `*.Tests.ps1` also counts the Add-Type lines of the `Run-Tests.ps1` in its folder
or a parent folder, and of the files that runner names (not other test files). Numbered parts (`NN-*.ps1`, two digits,
in one folder, such as the Anax engine/ps/ parts that the build joins into one paste) are one bundle, as their built
paste is: an Add-Type in any part counts for every part.
Moved from Ion `scripts/check_ps51_types.py` (added after the 2026-12-15 ps51 failure) into the kit so every fleet repo
runs it (plan docs/plans/2026-12-17-ci-load.md K8; audit anax #462 row 18).
Files read: every tracked or new (not ignored) *.ps1 and *.psm1 in the repository, so engine/, src/, tools/, tests/ and
scripts/ are all in; and the *.txt files under a folder named paste/. There is no setting that narrows this list.
Finding: "PS51-TYPE <file>:<line>: [<type>] needs 'Add-Type -AssemblyName <assembly>' ..."; exit code 1 on a finding.
Usage:
    python3 scripts/check_ps51_types.py           check this repository
    python3 scripts/check_ps51_types.py --test    self-test
Prevents: a gov script that passes under pwsh 7 and fails on Windows PowerShell 5.1 with "Unable to find type"
Network: none.
Writes: none.
Credentials: none.
Run: scripts/check.sh runs it in both lanes where the repository has PowerShell files, and its self-test.
"""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

# Type name prefix -> the assembly Windows PowerShell 5.1 needs loaded. Longest prefix wins.
ASSEMBLIES = {
    "System.IO.Compression.ZipFile": "System.IO.Compression.FileSystem",
    "System.IO.Compression.ZipFileExtensions": "System.IO.Compression.FileSystem",
    "System.IO.Compression.": "System.IO.Compression",
    "System.Windows.Forms.": "System.Windows.Forms",
    "System.Drawing.": "System.Drawing",
    "System.Web.": "System.Web",
    "System.Web.Script.": "System.Web.Extensions",   # JavaScriptSerializer
    "Microsoft.VisualBasic.": "Microsoft.VisualBasic",
    "System.Security.Cryptography.ProtectedData": "System.Security",
    "System.Windows.Markup.": "PresentationFramework",
    "System.Windows.Controls.": "PresentationFramework",
}
# System.IO.Compression.DeflateStream and GZipStream live in System.dll, which 5.1 always loads.
IN_SYSTEM_DLL = {"System.IO.Compression.DeflateStream", "System.IO.Compression.GZipStream",
                 "System.IO.Compression.CompressionMode"}

TYPE_RE = re.compile(r"\[((?:System|Microsoft)\.[A-Za-z0-9_.]+)\]")
NEW_OBJECT_RE = re.compile(r"New-Object\s+(?:-TypeName\s+)?['\"]?((?:System|Microsoft)\.[A-Za-z0-9_.]+)", re.I)
ADD_TYPE_RE = re.compile(r"Add-Type\s+-AssemblyName\s+([A-Za-z0-9_., '\"]+)", re.I)
LOAD_RE = re.compile(r"(?:Load(?:WithPartialName)?)\(\s*['\"]([A-Za-z0-9_.]+)", re.I)
IMPORT_LINE_RE = re.compile(r"^.*(?:Import-Module|^\s*\.\s).*$", re.I | re.M)
NAME_RE = re.compile(r"['\"]?([A-Za-z0-9_.\\/-]+\.psm?1)\b", re.I)
RUNNER_NAME = "Run-Tests.ps1"
PART_RE = re.compile(r"^[0-9]{2}-[^/]+\.ps1$", re.I)


def needed_assembly(type_name: str) -> str | None:
    if type_name in IN_SYSTEM_DLL:
        return None
    best = None
    for prefix, asm in ASSEMBLIES.items():
        hit = type_name == prefix or (prefix.endswith(".") and type_name.startswith(prefix))
        if hit and (best is None or len(prefix) > len(best[0])):
            best = (prefix, asm)
    return best[1] if best else None


def strip_comments(text: str) -> str:
    text = re.sub(r"<#.*?#>", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    return re.sub(r"(?m)(^|\s)#.*$", r"\1", text)


def loaded_in(text: str) -> set[str]:
    names = set()
    for m in ADD_TYPE_RE.finditer(text):
        for part in re.split(r"[,\s]+", m.group(1)):
            part = part.strip("'\" ")
            if part:
                names.add(part)
    names.update(LOAD_RE.findall(text))
    return names


def check_text(name: str, text: str, extra_loaded=()) -> list[str]:
    body = strip_comments(text)
    loaded = loaded_in(body) | set(extra_loaded)
    findings = []
    for lineno, line in enumerate(body.splitlines(), 1):
        for t in TYPE_RE.findall(line) + NEW_OBJECT_RE.findall(line):
            asm = needed_assembly(t)
            if asm and asm not in loaded:
                findings.append(f"PS51-TYPE {name}:{lineno}: [{t}] needs 'Add-Type -AssemblyName {asm}' "
                                "(Windows PowerShell 5.1 does not load it)")
    return findings


class Repo:
    """The PowerShell files of one repository and a by-name index for import lookups."""

    def __init__(self, root: pathlib.Path, rels: list[str]):
        self.root = root
        self.paths = [root / r for r in rels]
        self.by_name: dict[str, list[pathlib.Path]] = {}
        for p in self.paths:
            if p.suffix.lower() in (".ps1", ".psm1"):
                self.by_name.setdefault(p.name.lower(), []).append(p)
        self.parts: dict[pathlib.Path, list[pathlib.Path]] = {}
        for p in self.paths:
            if PART_RE.match(p.name):
                self.parts.setdefault(p.parent, []).append(p)

    def resolve(self, src: pathlib.Path, ref: str) -> pathlib.Path | None:
        """A file name from an import line: next to the importer first, else the one file of that name in the repo."""
        name = ref.replace("\\", "/").split("/")[-1]
        cand = src.parent / name
        if cand.is_file():
            return cand
        hits = self.by_name.get(name.lower(), [])
        return hits[0] if len(hits) == 1 else None

    def imported(self, p: pathlib.Path, text: str, all_names: bool = False) -> set[pathlib.Path]:
        """Files that p imports or dot-sources (one level). all_names: every quoted *.ps1/*.psm1 name counts."""
        lines = [text] if all_names else IMPORT_LINE_RE.findall(text)
        deps = set()
        for line in lines:
            for ref in NAME_RE.findall(line):
                dep = self.resolve(p, ref)
                if dep and dep != p:
                    deps.add(dep)
        return deps

    def runner_for(self, p: pathlib.Path) -> pathlib.Path | None:
        for folder in p.parents:
            cand = folder / RUNNER_NAME
            if cand.is_file():
                return cand
            if folder == self.root:
                return None
        return None

    def check_file(self, p: pathlib.Path) -> list[str]:
        text = p.read_text(encoding="utf-8", errors="replace")
        extra: set[str] = set()
        if p.suffix.lower() != ".txt":
            extra = loaded_by(self.imported(p, strip_comments(text)))
            if PART_RE.match(p.name):
                extra |= loaded_by(self.parts.get(p.parent, []))
            runner = self.runner_for(p) if p.name.endswith(".Tests.ps1") else None
            if runner:
                rtext = strip_comments(runner.read_text(encoding="utf-8", errors="replace"))
                # Other test files do not count: their order and group change, so their Add-Type may run later or elsewhere.
                ctx = {d for d in self.imported(runner, rtext, all_names=True) if not d.name.endswith(".Tests.ps1")}
                extra |= loaded_in(rtext) | loaded_by(ctx)
        return check_text(p.relative_to(self.root).as_posix(), text, extra)


def loaded_by(paths) -> set[str]:
    names: set[str] = set()
    for d in paths:
        names |= loaded_in(strip_comments(d.read_text(encoding="utf-8", errors="replace")))
    return names


def repo_files(root: pathlib.Path) -> list[str]:
    out = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", "ls-files", "--cached", "--others",
                          "--exclude-standard"], capture_output=True, text=True, check=True).stdout.splitlines()
    return sorted({n for n in out if (root / n).is_file() and (n.lower().endswith((".ps1", ".psm1"))
                   or (n.lower().endswith(".txt") and "paste" in pathlib.PurePosixPath(n).parts[:-1]))})


def scan(root: pathlib.Path) -> tuple[list[str], int]:
    repo = Repo(root, repo_files(root))
    return [f for p in repo.paths for f in repo.check_file(p)], len(repo.paths)


def self_test() -> int:
    import tempfile
    bad = "$z = [System.IO.Compression.ZipFile]::OpenRead($p)\n"
    good = "Add-Type -AssemblyName System.IO.Compression.FileSystem\n" + bad
    cases = [
        (len(check_text("t", bad)) == 1, "ZipFile without Add-Type is a finding"),
        (check_text("t", good) == [], "ZipFile with Add-Type passes"),
        (check_text("t", "Add-Type -AssemblyName System.IO.Compression\n" + bad) != [],
         "System.IO.Compression alone does not cover ZipFile"),
        (check_text("t", "$m = [System.IO.Compression.CompressionMode]::Decompress\n") == [], "CompressionMode is in System.dll"),
        (check_text("t", "# [System.Windows.Forms.MessageBox]\n") == [], "a comment is not a use"),
        (len(check_text("t", "[System.Windows.Forms.MessageBox]::Show('x')\n")) == 1, "Forms without Add-Type is a finding"),
        (check_text("t", "Add-Type -AssemblyName System.Windows.Forms, System.Drawing\n[System.Drawing.Color]::Red\n") == [],
         "a list of assemblies in one Add-Type counts"),
        (check_text("t", bad, {"System.IO.Compression.FileSystem"}) == [], "an imported file's Add-Type counts"),
        (len(check_text("t", "$a = New-Object System.IO.Compression.ZipArchive($s)\n")) == 1,
         "New-Object of a type with no Add-Type is a finding"),
        (check_text("t", "Add-Type -AssemblyName System.IO.Compression\n$a = New-Object -TypeName "
                    "'System.IO.Compression.ZipArchive'\n") == [], "New-Object with Add-Type passes"),
    ]
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        files = {
            "engine/Lib.psm1": "Add-Type -AssemblyName System.Drawing\n",
            "engine/Uses.ps1": "Import-Module \"$PSScriptRoot/Lib.psm1\"\n[System.Drawing.Color]::Red\n",
            "engine/Bad.ps1": "[System.Windows.Forms.MessageBox]::Show('x')\n",
            "tools/Far.ps1": ". ./Helper.ps1\n[System.Web.HttpUtility]::UrlEncode('a')\n",
            "lib/Helper.ps1": "Add-Type -AssemblyName System.Web\n",
            "tests/Run-Tests.ps1": "Add-Type -AssemblyName System.IO.Compression.FileSystem\n",
            "tests/unit/A.Tests.ps1": bad,
            "tests/unit/B.ps1": bad,
            "paste/App.txt": bad,
            "docs/notes.txt": bad,
            "engine/ps/01-base.ps1": "function F { [System.Drawing.Color]::Red }\n",
            "engine/ps/09-start.ps1": "Add-Type -AssemblyName System.Drawing\n",
            "engine/ps/10-x.ps1": "[System.Windows.Forms.Clipboard]::Clear()\n",
        }
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        found, n = scan(root)
        got = sorted(f.split(":")[0].split(" ")[1] for f in found)
        want = ["engine/Bad.ps1", "engine/ps/10-x.ps1", "paste/App.txt", "tests/unit/B.ps1"]
        cases.append((got == want, f"repo scan: engine/ is read; imports by name, the runner and bundle parts count; got {got}"))
        cases.append((n == 12, f"repo scan reads 12 files (not docs/notes.txt); got {n}"))
    failed = [msg for ok, msg in cases if not ok]
    for msg in failed:
        print("FAIL  self-test: " + msg)
    print(f"PS51-TYPES SELF-TEST {'FAIL' if failed else 'PASS'}: passed={len(cases) - len(failed)} failed={len(failed)}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--test" in argv:
        return self_test()
    root = pathlib.Path(argv[0] if argv else ".").resolve()
    findings, n = scan(root)
    for f in findings:
        print("FAIL  " + f)
    print(f"PS51-TYPES files={n} findings={len(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
