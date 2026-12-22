#!/usr/bin/env python3
"""PS 5.1 types: finds .NET types that Windows PowerShell 5.1 does not load by itself.

PowerShell 7 (the dev machine and the Linux CI) loads System.IO.Compression.FileSystem, Windows Forms and similar
assemblies on first use; Windows PowerShell 5.1 (the gov device and the ps51 runner) does not, and stops with "Unable to
find type". This check fails a file that uses such a type with no `Add-Type -AssemblyName <assembly>` (or an assembly
Load call) in the file itself or in a file it imports or dot-sources (one level). A built paste .txt is one file, so its
own Add-Type lines count. A test file `*.Tests.ps1` also counts the Add-Type lines of the `Run-Tests.ps1` in its folder
or a parent folder, and of the files that runner names (not other test files). Numbered parts (`NN-*.ps1`) in engine/ps/ (the
Anax parts that the build joins into one paste; BUNDLE_DIRS) are one bundle, as their built paste is: an Add-Type in any
part counts for every part. An import resolves as written; else a bare name only in src/, src/app/ or tests/ (as in
Ion), and a name with folders only where the file's path ends with those folders (never for a drive path).
Limits (heuristic, as in Ion): order is not checked (an Add-Type later in the file or bundle counts); an Add-Type whose
assembly name is in a variable or a splat is not seen (a false FAIL names the line: write the names as literals).
Moved from Ion `scripts/check_ps51_types.py` (added after the 2026-12-15 ps51 failure) into the kit so every fleet repo
runs it (plan docs/plans/2026-12-17-ci-load.md K8; audit anax #462 row 18).
Files read: every tracked or new (not ignored) *.ps1 and *.psm1 in the repository, so engine/, src/, tools/, tests/ and
scripts/ are all in; and the paste *.txt files that fleet_guard's paste_globs name. There is no setting that narrows this list.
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

import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fleet_guard  # noqa: E402 - scripts/fleet_guard.py: the paste list (paste_globs) and its glob matcher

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

# Type names: full (System.X, Microsoft.X) or short, as PowerShell adds "System." itself ([IO.Compression.ZipFile],
# [Windows.Forms.Form], [Drawing.Color]); an array or generic suffix ([System.Drawing.Color[]]) also counts. Any case.
SHORT_ROOTS = r"(?:IO|Windows|Drawing|Web|Security)"
TYPE_NAME = r"((?:System\.|Microsoft\.|" + SHORT_ROOTS + r"\.)[A-Za-z0-9_.]*[A-Za-z0-9_])"
TYPE_RE = re.compile(r"\[" + TYPE_NAME + r"(?:\[[^\]]*\])?\]", re.I)
NEW_OBJECT_RE = re.compile(r"New-Object\s+(?:-TypeName\s*:?\s*)?['\"]?" + TYPE_NAME, re.I)
# Add-Type with -AssemblyName (or -AN), any position, with ":" or a space, a list or @(...) of literal names.
ADD_TYPE_RE = re.compile(r"Add-Type\b[^\n;|]*?-A(?:ssemblyName|N)\b\s*:?\s*(?:@\(\s*)?([A-Za-z0-9_., '\"]+)", re.I)
LOAD_RE = re.compile(r"(?:Load(?:WithPartialName)?)\(\s*['\"]([A-Za-z0-9_.]+)", re.I)
IMPORT_LINE_RE = re.compile(r"^.*(?:Import-Module|^\s*\.\s).*$", re.I | re.M)
NAME_RE = re.compile(r"['\"]?((?:\$PSScriptRoot)?[A-Za-z0-9_.\\/-]+\.psm?1)\b", re.I)
RUNNER_NAME = "Run-Tests.ps1"
PART_RE = re.compile(r"^[0-9]{2}-[^/]+\.ps1$", re.I)
# Folders whose numbered parts a build joins into one paste (Anax engine/anax_build.py ENGINE_PARTS). Only these.
BUNDLE_DIRS = ("engine/ps",)


def full_name(type_name: str) -> str:
    """The type name as PowerShell resolves it: "System." added to a short name, case kept for the message."""
    low = type_name.lower()
    return type_name if low.startswith(("system.", "microsoft.")) else "System." + type_name


def needed_assembly(type_name: str) -> str | None:
    type_name = full_name(type_name).lower()
    if type_name in {t.lower() for t in IN_SYSTEM_DLL}:
        return None
    best = None
    for prefix, asm in ASSEMBLIES.items():
        prefix = prefix.lower()
        hit = type_name == prefix or (prefix.endswith(".") and type_name.startswith(prefix))
        if hit and (best is None or len(prefix) > len(best[0])):
            best = (prefix, asm)
    return best[1] if best else None


def _cut_line_comment(line: str) -> str:
    """The line without its # comment; a # inside a quoted string is not a comment."""
    quote = ""
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1].isspace() or line[i - 1] == ";"):
            return line[:i]
    return line


def strip_comments(text: str) -> str:
    # A <# ... #> block starts only outside a string: at a line start or after a space or ";".
    text = re.sub(r"(?:(?<=^)|(?<=[\s;]))<#.*?#>", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S | re.M)
    return "\n".join(_cut_line_comment(line) for line in text.split("\n"))


def read_ps(path: pathlib.Path) -> str:
    """A PowerShell file as text: UTF-16 (BOM; Windows PowerShell 5.1 Out-File) or UTF-8."""
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    return data.decode("utf-8-sig", errors="replace")


def loaded_in(text: str) -> set[str]:
    names = set()
    for m in ADD_TYPE_RE.finditer(text):
        for part in re.split(r"[,\s]+", m.group(1)):
            part = part.strip("'\" ")
            if part:
                names.add(part.lower())
    names.update(n.lower() for n in LOAD_RE.findall(text))
    return names


def check_text(name: str, text: str, extra_loaded=()) -> list[str]:
    body = strip_comments(text)
    loaded = loaded_in(body) | {e.lower() for e in extra_loaded}
    findings = []
    for lineno, line in enumerate(body.splitlines(), 1):
        for t in TYPE_RE.findall(line) + NEW_OBJECT_RE.findall(line):
            asm = needed_assembly(t)
            if asm and asm.lower() not in loaded:
                findings.append(f"PS51-TYPE {name}:{lineno}: [{t}] needs 'Add-Type -AssemblyName {asm}' "
                                "(Windows PowerShell 5.1 does not load it)")
    return findings


class Repo:
    """The PowerShell files of one repository and a by-name index for import lookups."""

    def __init__(self, root: pathlib.Path, rels: list[str]):
        # Resolved once: resolve() below gives real paths, so an alias root (a Windows 8.3 short name such as
        # RUNNER~1, or a linked folder) would not be "in written.parents" (Windows smoke, 2026-12-19).
        self.root = root.resolve()
        root = self.root
        self.paths = [root / r for r in rels]
        self.by_name: dict[str, list[pathlib.Path]] = {}
        for p in self.paths:
            if p.suffix.lower() in (".ps1", ".psm1"):
                self.by_name.setdefault(p.name.lower(), []).append(p)
        self.parts: dict[pathlib.Path, list[pathlib.Path]] = {}
        for p in self.paths:
            if self.is_part(p):
                self.parts.setdefault(p.parent, []).append(p)

    def is_part(self, p: pathlib.Path) -> bool:
        """A numbered part of a folder that a build joins into one paste (BUNDLE_DIRS only)."""
        return bool(PART_RE.match(p.name)) and p.parent.relative_to(self.root).as_posix() in BUNDLE_DIRS

    def resolve(self, src: pathlib.Path, ref: str) -> pathlib.Path | None:
        """A file from an import line: the path as written (relative to the importer), else the same name next to the
        importer, else the one file of that name in the repo."""
        ref = re.sub(r"(?i)\$PSScriptRoot[\\/]?", "", ref.replace("\\", "/"))
        written = (src.parent / ref).resolve()
        if written.is_file() and self.root in written.parents:
            return written
        name = ref.split("/")[-1]
        cand = src.parent / name
        if cand.is_file():
            return cand
        if re.match(r"^(?:[A-Za-z]:)?/", ref):
            return None  # a drive or absolute path outside the repo: never matched by name
        want = [x.lower() for x in ref.split("/") if x not in ("", ".", "..")]
        if len(want) == 1:  # a bare or ./ name: only Ion's folders, as before (src, src/app, tests)
            for base in (self.root / "src", self.root / "src" / "app", self.root / "tests"):
                if (base / name).is_file():
                    return base / name
            return None
        # A name with folders: the one file of that name whose path ends with those folders (".", ".." ignored).
        hits = [h for h in self.by_name.get(name.lower(), [])
                if [x.lower() for x in h.relative_to(self.root).parts[-len(want):]] == want]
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

    def runners_for(self, p: pathlib.Path) -> list[pathlib.Path]:
        """The nearest Run-Tests.ps1 in the folder or a parent, and tests/Run-Tests.ps1 for a file under tests/."""
        out: list[pathlib.Path] = []
        for folder in p.parents:
            cand = folder / RUNNER_NAME
            if cand.is_file():
                out.append(cand)
                break
            if folder == self.root:
                break
        top = self.root / "tests" / RUNNER_NAME
        if top.is_file() and (self.root / "tests") in p.parents and top not in out:
            out.append(top)
        return out

    def check_file(self, p: pathlib.Path) -> list[str]:
        text = read_ps(p)
        extra: set[str] = set()
        if p.suffix.lower() != ".txt":
            extra = loaded_by(self.imported(p, strip_comments(text)))
            if self.is_part(p):
                extra |= loaded_by(self.parts.get(p.parent, []))
            for runner in self.runners_for(p) if p.name.lower().endswith(".tests.ps1") else []:
                rtext = strip_comments(read_ps(runner))
                # Other test files do not count: their order and group change, so their Add-Type may run later or elsewhere.
                ctx = {d for d in self.imported(runner, rtext, all_names=True) if not d.name.lower().endswith(".tests.ps1")}
                extra |= loaded_in(rtext) | loaded_by(ctx)
        return check_text(p.relative_to(self.root).as_posix(), text, extra)


def loaded_by(paths) -> set[str]:
    names: set[str] = set()
    for d in paths:
        names |= loaded_in(strip_comments(read_ps(d)))
    return names


def repo_files(root: pathlib.Path) -> list[str]:
    paste_globs = fleet_guard.load_config(root)["paste_globs"]  # the fleet guard's paste list (.fleet-guard.json)
    out = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", "ls-files", "--cached", "--others",
                          "--exclude-standard"], capture_output=True, text=True, check=True).stdout.splitlines()
    return sorted({n for n in out if (root / n).is_file() and (n.lower().endswith((".ps1", ".psm1"))
                   or (n.lower().endswith(".txt") and (fleet_guard.matches(n, paste_globs)
                                                       or "paste" in pathlib.PurePosixPath(n).parts[:-1])))})


def scan(root: pathlib.Path) -> tuple[list[str], int]:
    repo = Repo(root, repo_files(root))
    return [f for p in repo.paths for f in repo.check_file(p)], len(repo.paths)


def clear_git_env():
    """Clear the Git variables that a hook sets: with them "git init" and "git commit" of the self-test write to the real repo."""
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)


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
        (len(check_text("t", "$z = [IO.Compression.ZipFile]::OpenRead($p)\n")) == 1, "a short type name is a finding"),
        (len(check_text("t", "$c = [System.Drawing.Color[]]@()\n")) == 1, "an array type is a finding"),
        (len(check_text("t", "$z = [system.io.compression.zipfile]::OpenRead($p)\n")) == 1, "a lower-case type is a finding"),
        (len(check_text("t", "$f = New-Object Windows.Forms.Form\n")) == 1, "New-Object with a short name is a finding"),
        (check_text("t", "Add-Type -AssemblyName system.windows.forms\n[System.Windows.Forms.MessageBox]::Show('x')\n") == [],
         "assembly names in any case count"),
        (check_text("t", "Add-Type -AssemblyName @('System.Windows.Forms','System.Drawing')\n[System.Drawing.Color]::Red\n") == [],
         "an @(...) list in Add-Type counts"),
        (check_text("t", "Add-Type -ErrorAction Stop -AssemblyName:System.Drawing\n[System.Drawing.Color]::Red\n") == [],
         "-AssemblyName: after another parameter counts"),
        (len(check_text("t", "Write-Host 'Step #2'; [System.Windows.Forms.MessageBox]::Show('x')\n")) == 1,
         "a # inside a string does not hide the rest of the line"),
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
            "a/Uses2.ps1": "Import-Module \"$PSScriptRoot/../lib2/Common.psm1\"\n[System.Web.HttpUtility]::UrlEncode('x')\n",
            "a/Common.psm1": "Add-Type -AssemblyName System.Web\n",
            "lib2/Common.psm1": "# no Add-Type here\n",
            "paste/sub/P.txt": bad,
            "src/Bare.ps1": ". .\\Helper3.ps1\n[System.Web.HttpUtility]::UrlEncode('x')\n",
            "src/Helper3.ps1": "Add-Type -AssemblyName System.Web\n",
            "tests/unit/Run-Tests.ps1": "# a nested runner with no Add-Type\n",
            "scripts/01-setup.ps1": "[System.Windows.Forms.Clipboard]::Clear()\n",
            "scripts/02-other.ps1": "Add-Type -AssemblyName System.Windows.Forms\n",
            "src/D.ps1": ". C:\\Other\\H2.ps1\n[System.Web.HttpUtility]::UrlEncode('x')\n",
            "tools/dev/H2.ps1": "Add-Type -AssemblyName System.Web\n",
            "src/E.ps1": ". ./helpers/Setup.ps1\n[System.Web.HttpUtility]::UrlEncode('x')\n",
            "scripts/dev/Setup.ps1": "Add-Type -AssemblyName System.Web\n",
        }
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        (root / "tools/Utf16.ps1").write_bytes("[System.Windows.Forms.Clipboard]::Clear()\n".encode("utf-16"))
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        found, n = scan(root)
        got = sorted(f.split(":")[0].split(" ")[1] for f in found)
        alias = pathlib.Path(d + "-alias")  # the same repo through another name for its folder
        try:
            alias.symlink_to(root, target_is_directory=True)
        except OSError:  # Windows without the symlink right: the case above already runs under a short temp path
            same = True
        else:
            try:
                same = sorted(f.split(":")[0].split(" ")[1] for f in scan(alias)[0]) == got
            finally:
                alias.unlink()
        cases.append((same, "repo scan through another name for the root folder (a short or linked path) gives the same findings"))
        want = ["a/Uses2.ps1", "engine/Bad.ps1", "engine/ps/10-x.ps1", "paste/App.txt", "paste/sub/P.txt",
                "scripts/01-setup.ps1", "src/D.ps1", "src/E.ps1", "tests/unit/B.ps1", "tools/Far.ps1", "tools/Utf16.ps1"]
        cases.append((got == want, f"repo scan: engine/ is read; imports as written, by name, the runner and bundle parts count; UTF-16 read; got {got}"))
        cases.append((n == 26, f"repo scan reads 26 files (not docs/notes.txt); got {n}"))
    failed = [msg for ok, msg in cases if not ok]
    for msg in failed:
        print("FAIL  self-test: " + msg)
    print(f"PS51-TYPES SELF-TEST {'FAIL' if failed else 'PASS'}: passed={len(cases) - len(failed)} failed={len(failed)}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    """Run the self-test (--test) or scan one repo for types.

    Args:
        argv: the command line words after the script name; default: those of this process.

    Returns:
        The exit code: 0 with no finding, else 1.
    """
    argv = sys.argv[1:] if argv is None else argv
    if "--test" in argv:
        clear_git_env()
        return self_test()
    root = pathlib.Path(argv[0] if argv else ".").resolve()
    findings, n = scan(root)
    for f in findings:
        print("FAIL  " + f)
    print(f"PS51-TYPES files={n} findings={len(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
