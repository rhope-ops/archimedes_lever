#!/usr/bin/env python3
"""Enforce fleet-first module reuse (AGENTS.md Default 2, rules FR-1..FR-6).

Usage:
    python3 scripts/check_fleet_reuse.py [ROOT]   # check ROOT (defaults to repo root)
    python3 scripts/check_fleet_reuse.py --test   # run unit tests; prints FLEET REUSE TEST PASS

Prevents: Downstream repos hand-rolling app HTML without app/src manifests, duplicating JS ZIP/CRC32
code, forking HttpListener/ZipArchive/PII maskers in PowerShell, or keeping legacy bundler forks.
Network: none (FR-6 reads the Anax files that scripts/anax_warm.py cached; it fetches nothing).
Writes: none (self-test creates and cleans temporary directories only).
Credentials: none.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import tempfile

KIT_REQUIRED_FILES = (
    "docs/standards/fleet-modules.md",
    "docs/standards/fleet-api.json",
    "scripts/build_teams_card.py",
)

RE_JS_CRC_ZIP = re.compile(r"(?:0x04034b50|0xedb88320\b|crc32Table)", re.I)
RE_PS_HTTPLISTENER = re.compile(r"(?:System\.Net\.HttpListener|New-Object\s+[^\r\n]*HttpListener)", re.I)
RE_PS_ZIP = re.compile(r"(?:(?:System\.)?IO\.Compression\.(?:ZipFile|ZipArchive)|\[Compression\.(?:ZipFile|ZipArchive)\]|ZipArchiveMode)", re.I)
RE_PS_FLOW_ZIP_CTX = re.compile(
    r"(?i)(?:Microsoft\.Flow|Microsoft\.Logic|customizations\.xml|solution\.xml|"
    r"definition\.json|apisMap\.json|connectionsMap\.json|Workflows[/\\]|"
    r"ImportSolution|ExportSolution|FlowPackage|FlowZip|Import\s+solution|Import\s+Package)"
)
# The one exception to the zip rule is an exact file. `.check` names it by its path and the SHA-256 of its text (line ends as LF).
RE_ZIP_READ_LINE = re.compile(r"(?i)^\s*fleet-zip-read\s*:\s*(.*?)\s*$")
RE_ZIP_READ_VALUE = re.compile(r"([0-9a-f]{64}) (scripts/gov/[\w.-]+\.ps1)")
RE_PS_PII_MASKER = re.compile(
    r"(?im)^\s*function\s+(?:ConvertTo-Masked\w*|Mask-Pii\w*|Redact-Pii\w*|New-PiiMasker|Invoke-PiiScrub)\b"
)
RE_PY_FLOW_SCHEMA = re.compile(r"schema\.management\.azure\.com/providers/Microsoft\.Logic", re.I)

MAX_STUB_LINES = 220  # the Administrator, 2026-12-12: "Raise limit to 220" (the stub's release-file fallback)
RE_PS_FUNC_DEF = re.compile(r"(?im)^\s*function\s+([\w-]+)")


def detect_role(root: pathlib.Path) -> str:
    """Classify the repository role as kit, engine, packager, logs, or app.

    Args:
        root: repository root Path to inspect.

    Returns:
        One of 'kit', 'engine', 'packager', 'logs', or 'app'.
    """
    if (root / "docs/KIT_HANDOFF.md").is_file() or (root / "scripts/sync_baseline.py").is_file():
        return "kit"
    if (root / "engine/anax_build.py").is_file() or (root / "engine/lib").is_dir() or (root / "engine/ps").is_dir():
        return "engine"
    if (root / "schima/packager.py").is_file():
        return "packager"
    if (root / "log/LOG.md").is_file() and not (root / "app").exists():
        return "logs"
    return "app"


def _strip_ps_comments(text: str) -> str:
    """Remove PowerShell line comments so prose/notes never trigger runtime checks.

    Args:
        text: raw PowerShell source text.

    Returns:
        Text with single-line `#` comment lines removed.
    """
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


def _check_fr1_html_and_zip(root: pathlib.Path, role: str) -> list[str]:
    """Check FR-1: app HTML has src manifest and domain JS does not fork zip-store.js.

    Args:
        root: repository root Path.
        role: repository role returned by detect_role().

    Returns:
        List of formatted finding strings.
    """
    findings: list[str] = []
    if role not in ("app", "engine", "packager"):
        return findings
    pairs = ((root / "app", root / "app/src"), (root / "engine/admin", root / "engine/admin/src"))
    for html_dir, src_dir in pairs:
        if not html_dir.is_dir():
            continue
        for html_file in sorted(html_dir.glob("*.html")):
            manifest = src_dir / f"{html_file.stem}.manifest.json"
            if not manifest.is_file():
                rel_html = html_file.relative_to(root).as_posix()
                rel_man = manifest.relative_to(root).as_posix()
                findings.append(f"[FR-1] {rel_html}: hand-rolled HTML missing {rel_man} (build with python3 scripts/anax_stub.py html)")
        if src_dir.is_dir():
            for js_file in sorted(src_dir.rglob("*.js")):
                js_text = js_file.read_text(encoding="utf-8", errors="replace")
                if RE_JS_CRC_ZIP.search(js_text):
                    rel_js = js_file.relative_to(root).as_posix()
                    findings.append(f"[FR-1] {rel_js}: duplicates CRC32/ZIP builder; use the shared zip-store.js of the Anax app shell")
    return findings


def _zip_read_files(root: pathlib.Path) -> tuple[set[str], list[str]]:
    """Read the `fleet-zip-read: <SHA-256> <path>` lines of `.check`.

    Args:
        root: repository root Path.

    Returns:
        (the paths whose file has exactly that SHA-256, one FR-2 finding for each line that is not valid or not current).
    """
    exact: set[str] = set()
    findings: list[str] = []
    check = root / ".check"
    for line in check.read_text(encoding="utf-8-sig", errors="replace").splitlines() if check.is_file() else []:
        found = RE_ZIP_READ_LINE.match(line)
        if not found:
            continue
        value = RE_ZIP_READ_VALUE.fullmatch(found.group(1))
        file = root / value.group(2) if value else root
        if value and file.is_file() and hashlib.sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == value.group(1):
            exact.add(value.group(2))
        else:
            findings.append("[FR-2] .check: `fleet-zip-read:` takes the current SHA-256 and the path of one file in scripts/gov; "
                            f"this line does not match a file: {found.group(1)}")
    return exact, findings


def _check_fr2_powershell_forks(root: pathlib.Path, role: str) -> list[str]:
    """Check FR-2: app repos do not fork HttpListener, ZipFile, or PII maskers in PS.

    Args:
        root: repository root Path.
        role: repository role returned by detect_role().

    Returns:
        List of formatted finding strings.
    """
    if role not in ("app", "packager"):
        return []
    exact, findings = _zip_read_files(root)
    # The packager (schima) ships gov-device code too: its scripts/gov is checked (final review, 2026-12-18).
    for base_name in (("scripts/gov",) if role == "packager" else ("scripts", "app", "src")):
        base_dir = root / base_name
        if not base_dir.is_dir():
            continue
        for ps_file in sorted(list(base_dir.rglob("*.ps1")) + list(base_dir.rglob("*.psm1"))):
            rel = ps_file.relative_to(root).as_posix()
            if "/tests/" in f"/{rel}" or rel.startswith("tests/"):
                continue
            code = _strip_ps_comments(ps_file.read_text(encoding="utf-8", errors="replace"))
            if RE_PS_HTTPLISTENER.search(code):
                findings.append(f"[FR-2] {rel}: forks HttpListener; wrap Anax Start-AnaxWebBridge (Anax-WebBridge.ps1)")
            if RE_PS_ZIP.search(code) and RE_PS_FLOW_ZIP_CTX.search(code) and rel in exact:
                findings.append(f"[FR-2-READ] {rel}: reads a flow zip; .check permits this exact file (a warning)")
            elif RE_PS_ZIP.search(code) and RE_PS_FLOW_ZIP_CTX.search(code):
                findings.append(f"[FR-2] {rel}: forks PS ZipArchive/ZipFile; use Anax-FlowZip.ps1 or schima_stub.py")
            if RE_PS_PII_MASKER.search(code):
                findings.append(f"[FR-2] {rel}: defines private PII masker function; use Anax-PnP.ps1 shared masker")
    return findings


def _check_fr3_fr4_bundlers(root: pathlib.Path, role: str) -> list[str]:
    """Check FR-3 & FR-4: no local bundler forks and thin anax/schima stubs only.

    Args:
        root: repository root Path.
        role: repository role returned by detect_role().

    Returns:
        List of formatted finding strings.
    """
    if role not in ("app", "packager"):
        return []
    findings: list[str] = []
    banned = ("scripts/build_paste_bundles.py", "paste/build_paste_bundles.py")
    if role == "app":
        banned = banned + ("scripts/build_flow_package.py",)
    for rel in banned:
        if (root / rel).is_file():
            findings.append(f"[FR-3] {rel}: remove legacy local bundler; use synced anax_stub.py / schima_stub.py")
    for stub_name in ("anax_stub.py", "schima_stub.py"):
        stub_path = root / "scripts" / stub_name
        if not stub_path.is_file():
            continue
        lines = stub_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if len(lines) > MAX_STUB_LINES:
            findings.append(f"[FR-4] scripts/{stub_name}: {len(lines)} lines exceeds thin-stub limit ({MAX_STUB_LINES})")
    if role == "app" and (root / "scripts").is_dir():
        for py_file in sorted((root / "scripts").glob("*.py")):
            if py_file.name.startswith("check_") or py_file.name.endswith("_test.py"):
                continue
            py_text = py_file.read_text(encoding="utf-8", errors="replace")
            if RE_PY_FLOW_SCHEMA.search(py_text):
                rel = py_file.relative_to(root).as_posix()
                findings.append(f"[FR-4] {rel}: hardcodes Logic Apps schema locally; delegate packaging to rhope-ops/schima")
    return findings


def _check_fr5_catalog(root: pathlib.Path, role: str) -> list[str]:
    """Check FR-5: fleet-modules catalog exists and kit shared modules are complete.

    Args:
        root: repository root Path.
        role: repository role returned by detect_role().

    Returns:
        List of formatted finding strings.
    """
    findings: list[str] = []
    if role == "logs":
        return findings
    if not (root / "docs/standards/fleet-modules.md").is_file():
        findings.append("[FR-5] Missing synced docs/standards/fleet-modules.md catalog")
    if role == "kit":
        for rel in KIT_REQUIRED_FILES:
            if not (root / rel).is_file():
                findings.append(f"[FR-5] Kit missing cataloged shared file: {rel}")
    return findings


API_PATH = "docs/standards/fleet-api.json"
LOCK_PATH = "scripts/anax.lock.json"
WARM_CMD = "python3 scripts/anax_warm.py --app-root ."


def _api_source(root: pathlib.Path, role: str) -> tuple[pathlib.Path | None, list[str]]:
    """Find the fleet-api.json that FR-6 reads, and the findings when an app's locked copy is not usable.

    An app with scripts/anax.lock.json reads the locked Anax copy (.anax-cache/<commit>/docs/standards/fleet-api.json,
    checked by SHA-256 against the lock; ANAX_DIR overrides, as in scripts/anax_stub.py). Any other repo reads its own
    docs/standards/fleet-api.json (the kit holds one; an app without a lock has none, so FR-6 finds nothing there).

    Args:
        root: repository root Path.
        role: repository role returned by detect_role().

    Returns:
        (Path to read or None, list of FR-6 findings). A finding means the check cannot run: it fails, it does not skip.
    """
    lock_file = root / LOCK_PATH
    if role != "app" or not lock_file.is_file():
        path = root / API_PATH
        return (path if path.is_file() else None), []
    if os.environ.get("ANAX_DIR"):
        path = pathlib.Path(os.environ["ANAX_DIR"]) / API_PATH
        if path.is_file():
            return path, []
        return None, [f"[FR-6] ANAX_DIR is set but has no {API_PATH}"]
    try:
        lock = json.loads(lock_file.read_text(encoding="utf-8"))
        commit = lock["commit"]
        want = [f.get("sha256") for f in lock["files"] if f.get("path") == API_PATH]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None, [f"[FR-6] {LOCK_PATH} is not a valid Anax lock (repo, commit, files)"]
    if not (isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit)):
        return None, [f"[FR-6] {LOCK_PATH}: commit is not a 40-character SHA"]
    if len(want) != 1 or not (isinstance(want[0], str) and re.fullmatch(r"[0-9a-f]{64}", want[0])):
        return None, [f"[FR-6] {LOCK_PATH} does not list {API_PATH} once with a SHA-256: relock to an Anax engine tag "
                      "that holds it (engine-v88 or later: python3 scripts/anax_stub.py lock <tag>)"]
    path = root / ".anax-cache" / commit / API_PATH
    if not path.is_file():
        return None, [f"[FR-6] no cached {API_PATH} for the locked Anax commit {commit[:12]}: run {WARM_CMD}"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != want[0]:
        return None, [f"[FR-6] .anax-cache/{commit[:12]}.../{API_PATH} has another SHA-256 than {LOCK_PATH}: "
                      f"delete it and run {WARM_CMD}"]
    return path, []


def _shipped_replaces(path: pathlib.Path) -> tuple[list[tuple[str, str]], list[str]]:
    """Read (pattern, anax function) pairs for shipped fleet-api.json entries.

    Args:
        path: the fleet-api.json Path to read (from _api_source).

    Returns:
        (List of (fnmatch pattern, Anax function name), findings). A file that is not valid JSON is a finding.
    """
    try:
        functions = json.loads(path.read_text(encoding="utf-8"))["functions"]
        if not isinstance(functions, list) or not functions:
            raise ValueError("no functions")
        entries = [e for e in functions if isinstance(e, dict)]
    except (OSError, ValueError, KeyError, TypeError):
        return [], [f"[FR-6] {path.name} is not valid JSON with a non-empty functions list: {path}"]
    pairs: list[tuple[str, str]] = []
    for entry in entries:
        if entry.get("status") == "shipped":
            pairs.extend((pat, entry.get("name", "")) for pat in entry.get("replaces", []))
    return pairs, []


def _check_fr6_replaced_functions(root: pathlib.Path, role: str) -> list[str]:
    """Check FR-6: app scripts do not define functions that a shipped Anax function replaces.

    Args:
        root: repository root Path.
        role: repository role returned by detect_role().

    Returns:
        List of formatted finding strings.
    """
    if role != "app":
        return []
    path, findings = _api_source(root, role)
    if path is None:
        return findings
    pairs, findings = _shipped_replaces(path)
    for base_name in ("scripts/gov", "src"):
        base_dir = root / base_name
        if not base_dir.is_dir():
            continue
        for ps_file in sorted(base_dir.rglob("*.ps1")):
            rel = ps_file.relative_to(root).as_posix()
            code = _strip_ps_comments(ps_file.read_text(encoding="utf-8", errors="replace"))
            for name in RE_PS_FUNC_DEF.findall(code):
                if "anax" in name.lower():
                    continue
                for pat, anax_fn in pairs:
                    if fnmatch.fnmatch(name.lower(), pat.lower()):
                        findings.append(f"[FR-6] {rel}: defines {name}; use Anax {anax_fn} (docs/standards/fleet-api.json)")
                        break
    return findings


def scan_repo(root: pathlib.Path) -> tuple[str, list[str]]:
    """Run FR-1..FR-6 reuse checks against root and return (role, findings).

    Args:
        root: repository root Path to validate.

    Returns:
        Tuple of (detected role string, list of finding strings).
    """
    role = detect_role(root)
    findings: list[str] = []
    findings.extend(_check_fr1_html_and_zip(root, role))
    findings.extend(_check_fr2_powershell_forks(root, role))
    findings.extend(_check_fr3_fr4_bundlers(root, role))
    findings.extend(_check_fr5_catalog(root, role))
    findings.extend(_check_fr6_replaced_functions(root, role))
    return role, findings


def _write_tree(root: pathlib.Path, files: dict[str, str]) -> None:
    """Create text files under root from a relative-path mapping."""
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def _assert_findings(findings: list[str], expected_codes: tuple[str, ...], label: str) -> None:
    """Verify findings contain every expected rule code and fail loudly otherwise.

    Args:
        findings: finding strings produced by scan_repo().
        expected_codes: tuple of expected rule tags like ('[FR-1]',).
        label: short test scenario name for failure diagnostics.

    Returns:
        None. Raises AssertionError when an expected code is missing or unexpected count occurs.
    """
    joined = "\n".join(findings)
    for code in expected_codes:
        if code not in joined:
            raise AssertionError(f"{label}: expected {code}, got:\n{joined or '(none)'}")
    if not expected_codes and findings:
        raise AssertionError(f"{label}: expected 0 findings, got:\n{joined}")


def _assert_bad_repos(tmp: pathlib.Path, base: dict[str, str]) -> None:
    """Assert FR-1..FR-6 failure cases catch hand-rolled HTML, PS forks, bundlers, and missing catalog.

    Args:
        tmp: temporary directory root.
        base: baseline files dict containing fleet-modules.md.

    Returns:
        None.
    """
    bad_html = tmp / "bad_html"
    _write_tree(bad_html, {**base, "app/demo.html": "<html></html>", "app/src/bad.js": "const sig = 0x04034b50;"})
    _assert_findings(scan_repo(bad_html)[1], ("[FR-1]",), "hand-rolled HTML + CRC/ZIP")
    bad_ps = tmp / "bad_ps"
    _write_tree(bad_ps, {
        **base,
        "scripts/gov/App.ps1": "$h = [System.Net.HttpListener]::new()\nfunction Mask-Pii($v){}",
    })
    _assert_findings(scan_repo(bad_ps)[1], ("[FR-2]",), "forked HttpListener and PII masker")
    bad_pkg = tmp / "bad_pkg"  # the packager (schima) ships gov code too: its scripts/gov is checked
    _write_tree(bad_pkg, {
        **base,
        "schima/packager.py": "# packager\n",
        "scripts/gov/App.ps1": "$h = [System.Net.HttpListener]::new()",
    })
    _assert_findings(scan_repo(bad_pkg)[1], ("[FR-2]",), "packager: forked HttpListener in scripts/gov")
    bad_zip = tmp / "bad_zip"
    _write_tree(bad_zip, {
        **base,
        "scripts/gov/FlowZip.ps1": "$m = 'Workflows/flow.json'\n"
        "$a = [System.IO.Compression.ZipArchive]::new($s, [System.IO.Compression.ZipArchiveMode]::Create)",
    })
    _assert_findings(scan_repo(bad_zip)[1], ("[FR-2]",), "isolated forked flow ZipArchive")
    bad_zip2 = tmp / "bad_zip2"
    _write_tree(bad_zip2, {
        **base,
        "scripts/gov/FlowZip2.ps1": "$m = 'Workflows/flow.json'\n$a = New-Object System.IO.Compression.ZipArchive($s)\n",
    })
    _assert_findings(scan_repo(bad_zip2)[1], ("[FR-2]",), "forked New-Object ZipArchive flow context")
    bad_zip3 = tmp / "bad_zip3"
    _write_tree(bad_zip3, {
        **base,
        "scripts/gov/FlowZip3.ps1": "$m = 'Workflows/flow.json'\n[IO.Compression.ZipFile]::CreateFromDirectory($d, $z)\n",
    })
    _assert_findings(scan_repo(bad_zip3)[1], ("[FR-2]",), "forked [IO.Compression.ZipFile] flow context")
    _assert_zip_read(tmp, base)
    bad_bundlers = tmp / "bad_bundlers"
    _write_tree(bad_bundlers, {
        **base,
        "scripts/build_paste_bundles.py": "# old\n",
        "scripts/build_flow_package.py": "# old\n",
        "scripts/anax_stub.py": "# line\n" * 190,
        "scripts/custom.py": "URL = 'https://schema.management.azure.com/providers/Microsoft.Logic/workflows'\n",
    })
    _assert_findings(scan_repo(bad_bundlers)[1], ("[FR-3]", "[FR-4]"), "local bundler forks")
    no_cat = tmp / "no_cat"
    _write_tree(no_cat, {"README.md": "# demo\n"})
    _assert_findings(scan_repo(no_cat)[1], ("[FR-5]",), "missing fleet-modules.md")
    _assert_fr6(tmp, base)


def _assert_zip_read(tmp: pathlib.Path, base: dict[str, str]) -> None:
    """Assert that `fleet-zip-read:` permits one exact file, and nothing else.

    Args:
        tmp: temporary directory root.
        base: baseline files dict containing fleet-modules.md.

    Returns:
        None.
    """
    code = "$m = 'Workflows/flow.json'\n$a = New-Object System.IO.Compression.ZipArchive($s)\n"
    sha, path = hashlib.sha256(code.encode()).hexdigest(), "scripts/gov/Zip.ps1"
    line = f"fleet-zip-read: {sha} {path}\n"
    fork, listener = ("[FR-2] " + path + ": forks PS Zip",), "$h = [System.Net.HttpListener]::new()\n"
    more_sha = hashlib.sha256((code + listener).encode()).hexdigest()
    cases = {   # name: (.check, the files, the findings that must be there, the number of findings)
        "exact": (line, {path: code}, ("[FR-2-READ] " + path,), 1),
        "crlf": (line, {path: code.replace("\n", "\r\n")}, ("[FR-2-READ] " + path,), 1),
        "no_line": ("", {path: code}, fork, 1),
        "one_byte": (line, {path: code + " "}, (*fork, "[FR-2] .check"), 2),
        "other_path": (line, {path: code, "scripts/gov/Copy.ps1": code}, ("[FR-2] scripts/gov/Copy.ps1", "[FR-2-READ] " + path), 2),
        "moved": (line, {"scripts/gov/Copy.ps1": code}, ("[FR-2] scripts/gov/Copy.ps1", "[FR-2] .check"), 2),
        "pattern": (f"fleet-zip-read: {sha} scripts/gov/*\n", {path: code}, (*fork, "[FR-2] .check"), 2),
        "outside": (f"fleet-zip-read: {sha} scripts/gov/../gov/Zip.ps1\n", {path: code}, (*fork, "[FR-2] .check"), 2),
        "no_sha": (f"fleet-zip-read: {path}\n", {path: code}, (*fork, "[FR-2] .check"), 2),
        "other_rule": (f"fleet-zip-read: {more_sha} {path}\n", {path: code + listener}, ("[FR-2-READ] " + path, "forks HttpListener"), 2),
    }
    for name, (check, files, want, count) in cases.items():
        folder = tmp / f"zip_{name}"
        _write_tree(folder, {**base, ".check": check})
        for rel, text in files.items():
            (folder / rel).parent.mkdir(parents=True, exist_ok=True)
            (folder / rel).write_bytes(text.encode())
        found = scan_repo(folder)[1]
        _assert_findings(found, want, f"fleet-zip-read: {name}")
        if len(found) != count:
            raise AssertionError(f"fleet-zip-read: {name}: expected {count} findings, got: {found}")


def _assert_fr6(tmp: pathlib.Path, base: dict[str, str]) -> None:
    """Assert FR-6 flags replaced function names and ignores planned entries and comments.

    Args:
        tmp: temporary directory root.
        base: baseline files dict containing fleet-modules.md.

    Returns:
        None.
    """
    api = json.dumps({"functions": [
        {"name": "Start-AnaxWebBridge", "replaces": ["*-WebBridge"], "status": "shipped"},
        {"name": "Invoke-AnaxAppUninstall", "replaces": ["*-Uninstall"], "status": "planned"},
    ]})
    bad_fn = tmp / "bad_fn"
    _write_tree(bad_fn, {**base, "docs/standards/fleet-api.json": api,
                         "scripts/gov/Demo-WebBridge.ps1": "function Start-DemoWebBridge { }\nfunction Start-Demo-WebBridge { }\n"})
    _assert_findings(scan_repo(bad_fn)[1], ("[FR-6]",), "app defines replaced function")
    ok_fn = tmp / "ok_fn"
    _write_tree(ok_fn, {**base, "docs/standards/fleet-api.json": api,
                        "scripts/gov/Demo.ps1": "function Invoke-Demo-Uninstall { }\n# function Start-X-WebBridge\n"})
    _assert_findings(scan_repo(ok_fn)[1], (), "planned entries and comments do not trigger FR-6")
    _assert_fr6_locked(tmp, base, api)


def _locked_app(root: pathlib.Path, base: dict[str, str], api: str, files: dict[str, str], cache: str | None,
                listed: bool = True, sha: str | None = None) -> None:
    """Write an app with scripts/anax.lock.json and, when cache is set, its cached fleet-api.json.

    Args:
        root: the app folder to write.
        base: baseline files dict containing fleet-modules.md.
        api: the fleet-api.json text the lock pins.
        files: the app's own files.
        cache: the cached fleet-api.json text, or None for no cache.
        listed: whether the lock lists fleet-api.json.
        sha: the SHA-256 in the lock (default: the SHA-256 of api).
    """
    commit = "c" * 40
    entries = [{"path": "tools/anax_app.py", "sha256": "0" * 64}]
    if listed:
        entries.append({"path": API_PATH, "sha256": sha or hashlib.sha256(api.encode("utf-8")).hexdigest()})
    tree = {**base, **files, LOCK_PATH: json.dumps({"repo": "rhope-ops/anax", "commit": commit, "files": entries})}
    if cache is not None:
        tree[f".anax-cache/{commit}/{API_PATH}"] = cache
    _write_tree(root, tree)


def _assert_fr6_locked(tmp: pathlib.Path, base: dict[str, str], api: str) -> None:
    """Assert FR-6 reads the locked Anax copy in an app and fails (never skips) when that copy is not usable.

    Args:
        tmp: temporary directory root.
        base: baseline files dict containing fleet-modules.md.
        api: a fleet-api.json text with one shipped entry (Start-AnaxWebBridge replaces *-WebBridge).
    """
    bad = {"scripts/gov/Demo-WebBridge.ps1": "function Start-Demo-WebBridge { }\n"}
    good = {"scripts/gov/Demo.ps1": "function Invoke-Demo { }\n"}
    saved = os.environ.pop("ANAX_DIR", None)
    try:
        cases = (  # (name, app files, cache text, lock lists the file, lock sha, expected finding text or None)
            ("locked_bad", bad, api, True, None, "use Anax Start-AnaxWebBridge"),
            ("locked_ok", good, api, True, None, None),
            ("no_cache", good, None, True, None, "no cached docs/standards/fleet-api.json"),
            ("not_listed", good, api, False, None, "does not list docs/standards/fleet-api.json"),
            ("bad_sha", bad, api, True, "1" * 64, "another SHA-256"),
            ("bad_json", good, "{not json", True, hashlib.sha256(b"{not json").hexdigest(), "not valid JSON"),
            ("no_functions", good, "{}", True, hashlib.sha256(b"{}").hexdigest(), "non-empty functions list"),
        )
        for name, files, cache, listed, sha, want in cases:
            root = tmp / name
            _locked_app(root, base, api, files, cache, listed, sha)
            findings = scan_repo(root)[1]
            if want is None:
                _assert_findings(findings, (), name)
            elif not any(f.startswith("[FR-6]") and want in f for f in findings):
                raise AssertionError(f"{name}: expected an [FR-6] finding with {want!r}, got {findings}")
        root = tmp / "root_copy_ignored"  # a stray root copy in a locked app does not replace the locked one
        _locked_app(root, base, api, {**good, API_PATH: "{}"}, None)
        if not any("no cached" in f for f in scan_repo(root)[1]):
            raise AssertionError("root_copy_ignored: a root fleet-api.json must not stand in for the locked copy")
        anax_dir = tmp / "anax_dir"
        _write_tree(anax_dir, {API_PATH: api})
        os.environ["ANAX_DIR"] = str(anax_dir)
        root = tmp / "anax_dir_app"
        _locked_app(root, base, api, bad, None)
        _assert_findings(scan_repo(root)[1], ("[FR-6]",), "ANAX_DIR copy is read")
        os.environ["ANAX_DIR"] = str(tmp / "missing")
        if not any("ANAX_DIR is set" in f for f in scan_repo(root)[1]):
            raise AssertionError("ANAX_DIR without fleet-api.json must fail")
    finally:
        os.environ.pop("ANAX_DIR", None)
        if saved is not None:
            os.environ["ANAX_DIR"] = saved


def _run_self_tests() -> int:
    """Verify FR-1..FR-6 pass and failure scenarios against temporary sample repos.

    Returns:
        Exit code 0 on pass; raises AssertionError on any mismatch.
    """
    base = {
        "docs/standards/fleet-modules.md": "# catalog\n",
    }
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        ok_app = tmp / "ok_app"
        _write_tree(ok_app, {
            **base,
            "app/demo.html": "<html></html>",
            "app/src/demo.manifest.json": "{}",
            "scripts/gov/DocxReader.ps1": "$z = [System.IO.Compression.ZipFile]::OpenRead('word/document.xml')\n",
            "scripts/gov/XlsxReader.ps1": "$z = New-Object System.IO.Compression.ZipArchive($s)\n$e = $z.GetEntry('xl/workbook.xml')\n",
        })
        role, findings = scan_repo(ok_app)
        assert role == "app"
        _assert_findings(findings, (), "compliant app")
        ok_anax = tmp / "ok_anax"
        _write_tree(ok_anax, {
            **base, "engine/anax_build.py": "# build\n",
            "engine/lib/Anax-WebBridge.ps1": "$h = New-Object System.Net.HttpListener\n",
            "engine/admin/anax-admin.html": "<html></html>",
            "engine/admin/src/anax-admin.manifest.json": "{}",
        })
        role_anax, findings_anax = scan_repo(ok_anax)
        assert role_anax == "engine"
        _assert_findings(findings_anax, (), "anax upstream allowed")
        _assert_bad_repos(tmp, base)
    print("FLEET REUSE TEST PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run either self-tests or a repository reuse scan.

    Args:
        argv: optional argument list overriding sys.argv[1:].

    Returns:
        Process exit status 0 when compliant, 1 on any violation.
    """
    parser = argparse.ArgumentParser(description="Check fleet module reuse compliance (FR-1..FR-6).")
    parser.add_argument("root", nargs="?", default=".", help="Repository root to inspect (default: .)")
    parser.add_argument("--test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args(argv)
    if args.test:
        return _run_self_tests()
    root = pathlib.Path(args.root).resolve()
    role, findings = scan_repo(root)
    if findings:
        for item in findings:
            print(item)
        print(f"FLEET REUSE FAIL: {len(findings)} finding(s) (role={role})")
        return 1
    print(f"FLEET REUSE PASS (role={role})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
