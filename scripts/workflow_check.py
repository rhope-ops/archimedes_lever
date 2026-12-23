#!/usr/bin/env python3
"""Check the GitHub workflow files: actionlint, action pins, and guard steps that must be able to fail.

Usage:
    python3 scripts/workflow_check.py                check this repository
    python3 scripts/workflow_check.py --test         self-test in temporary folders
    python3 scripts/workflow_check.py --install DIR  download the pinned actionlint (Linux: gitleaks too) into DIR (CI), check its SHA-256, and
                                                     add DIR to the PATH of the next steps ($GITHUB_PATH)
Rules (each finding starts with its code):
    WF-LINT  actionlint (version: toolchain.json) reports an error: a key, an expression or a reference that is not valid.
             It runs without shellcheck and pyflakes, so each computer gives the same result.
    WF-PIN   an action or an image is not pinned: `uses:` needs the full 40-hex commit, a container action its sha256
             digest. A workflow of the kit may use its version tag (vX.Y or vX.Y.Z).
    WF-INPUT a caller passes an input that the kit removed (REMOVED below) to a kit workflow: GitHub then starts no job, with no clear cause.
    WF-SOFT  `continue-on-error` is on for a step or a job that runs a guard (GUARDS below): a guard that fails must fail
             the job. The PR guard step warns by decision (the owner, 2026-12-08), so it is not in GUARDS.
Inputs: .github/workflows/*.yml and *.yaml, action.yml files under .github/actions/, docs/templates/workflows/*.yml;
    toolchain.json (the actionlint version and hashes).
Outputs: one FAIL line for each finding, then the result line; exit 0 or 1. With no actionlint: a FAIL in GitHub
    Actions, else a SKIP line for WF-LINT only.
Prevents: a workflow that GitHub refuses, an action that changes under its tag, and a guard whose failure stays green.
Network: github.com and its file host release-assets.githubusercontent.com, only with --install (one release file). When a
    runner cannot reach them, --install prints which host failed, and the check fails in GitHub Actions.
Writes: with --install the program in DIR, the release file in $RUNNER_TOOL_CACHE and one line in $GITHUB_PATH; else temporary folders only.
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
GLOBS = (".github/workflows/*.yml", ".github/workflows/*.yaml", ".github/actions/**/action.yml", ".github/actions/**/action.yaml",
         "docs/templates/workflows/*.yml")
HOSTS = "github.com, then release-assets.githubusercontent.com"   # where --install downloads from
CONFIG = "self-hosted-runner:\n  labels: [ps51]\n"   # the runner labels of the fleet, for actionlint
KIT = "rhope-ops/archimedes_lever/.github/workflows/"
REMOVED = {"clm_tests": 3}   # the input, and the first major version of the kit without it
USES = re.compile(r"""^\s*(?:-\s+)?(?:\{(?:.*?[\s,{])?)?["']?uses["']?\s*:\s*["']?([^\s"'#,}]+)""")
SOFT = re.compile(r"""["']?continue-on-error["']?\s*:\s*(?!["']?false\b)\S""", re.I)
GUARDS = re.compile(r"check\.sh|check\.local\.sh|check_content\.py|gitleaks|bandit|nipr_guard|fleet_guard|check_lock|kit_package|code_standard"
                    r"|Invoke-ScriptAnalyzer|Invoke-Pester|Run-Tests|unittest|pytest|--test\b", re.I)


def files(root):
    """Return the workflow and action files of root, sorted."""
    return sorted({p for g in GLOBS for p in root.glob(g) if p.is_file()})


def pin_findings(rel, lines):
    """Find the `uses:` lines with no fixed commit.

    Args:
        rel: the path to print.
        lines: the lines of the file.

    Returns:
        The WF-PIN lines.
    """
    out = []
    for i, line in enumerate(lines, 1):
        m = USES.match(line)
        if not m or m.group(1).startswith("./"):
            continue
        name, _, ref = m.group(1).partition("@")
        good = re.fullmatch(r"sha256:[0-9a-f]{64}", ref) if name.startswith("docker:") else re.fullmatch(r"[0-9a-f]{40}", ref)
        if not good and not (name.startswith(KIT) and re.fullmatch(r"v\d+\.\d+(?:\.\d+)?", ref)):
            out.append(f"WF-PIN {rel}:{i}: {m.group(1)} is not pinned: use the full 40-hex commit (a container action: its sha256 digest)")
    return out


def input_findings(rel, lines):
    """Find the inputs that the kit removed, in a caller of a kit workflow.

    Args:
        rel: the path to print.
        lines: the lines of the file.

    Returns:
        The WF-INPUT lines.
    """
    calls = [m.group(1) for m in map(USES.match, lines) if m and m.group(1).startswith(KIT)]
    major = max((int(m.group(1)) for c in calls if (m := re.search(r"@v(\d+)", c))), default=99 if calls else 0)
    way = "so GitHub starts no job: run python3 ../archimedes_lever/scripts/move_kit_pins.py ."
    return [f"WF-INPUT {rel}:{i}: the kit workflow has no input {m.group(1)} now, {way}"
            for i, line in enumerate(lines, 1) if (m := re.match(r"\s+([\w-]+):", line)) and major >= REMOVED.get(m.group(1), 100)]


def block(lines, i):
    """Return the text of the step or job that holds line i, without comments.

    The block starts at the nearest line above that begins a list item ("- ") at a smaller or the same column, or a key at
    a smaller column; it ends before the next line that is not deeper than that start.

    Args:
        lines: the lines of the file.
        i: the index of a line in the block.

    Returns:
        The text of the block.
    """
    def column(text):
        """Return the count of leading spaces."""
        return len(text) - len(text.lstrip(" "))
    real = [n for n, x in enumerate(lines) if x.strip() and not x.lstrip().startswith("#")]
    top = i
    while not lines[top].lstrip().startswith("- "):
        above = [n for n in real if n < top and (column(lines[n]) < column(lines[i]))]
        if not above:
            break
        top = above[-1]
        if not lines[top].lstrip().startswith("- "):
            break
    end = next((n for n in real if n > top and column(lines[n]) <= column(lines[top])), len(lines))
    return "\n".join(re.sub(r"(^|\s)#.*", "", x) for x in lines[top:end])


def soft_findings(rel, lines):
    """Find `continue-on-error` on a step or a job that runs a guard.

    Args:
        rel: the path to print.
        lines: the lines of the file.

    Returns:
        The WF-SOFT lines.
    """
    out = []
    for i, line in enumerate(lines):
        if SOFT.search(re.sub(r"(^|\s)#.*", "", line)):
            m = GUARDS.search(block(lines, i))
            if m:
                out.append(f"WF-SOFT {rel}:{i + 1}: continue-on-error is on where {m.group(0)} runs: a guard that fails must fail the job")
    return out


def file_findings(rel, lines):
    """Run each rule except WF-LINT on one file. Args: rel: the path to print; lines: its lines."""
    return pin_findings(rel, lines) + input_findings(rel, lines) + soft_findings(rel, lines)


def pinned(root, tool="actionlint"):
    """Return the entry of a tool in toolchain.json ({} when the file or the entry is missing)."""
    try:
        return json.loads((root / "toolchain.json").read_text(encoding="utf-8"))["go_tools"][tool]
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def lint(root, paths):
    """Run the pinned actionlint.

    Args:
        root: the repo root.
        paths: the files to read (action.yml files are left out: actionlint reads workflows).

    Returns:
        (WF-LINT lines, a SKIP reason or "").
    """
    want, exe = pinned(root).get("version"), find()
    if not want:
        return ["WF-LINT toolchain.json has no go_tools.actionlint version"], ""
    has = version(exe)
    if has != want:
        why = f"actionlint {want} is not on this computer" + (f" (found {has})" if has else "") + ": python3 scripts/workflow_check.py --install DIR"
        if os.environ.get("GITHUB_ACTIONS") == "true":
            return [f"WF-LINT {why}. The step with check.sh --kit-install downloads it from {HOSTS}; its FAIL line says why it did not"], ""
        return [], why
    names = [str(p.relative_to(root)) for p in paths if p.name not in ("action.yml", "action.yaml")]
    if not names:
        return [], ""
    with tempfile.TemporaryDirectory() as d:
        config = pathlib.Path(d, "actionlint.yaml")
        config.write_text(CONFIG, encoding="utf-8")
        done = subprocess.run([exe, "-shellcheck=", "-pyflakes=", "-no-color", "-oneline", "-config-file", str(config), *names],
                              cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    out = ["WF-LINT " + x for x in done.stdout.splitlines() if x.strip()]
    if done.returncode and not out:
        out = [f"WF-LINT actionlint stopped with exit code {done.returncode}: {done.stderr.strip()[:300]}"]
    return out, ""


def find():
    """Return the path of actionlint: the folder that --install fills in CI, else PATH, else None."""
    temp = os.environ.get("RUNNER_TEMP")
    return (shutil.which("actionlint", path=os.path.join(temp, "actionlint")) if temp else None) or shutil.which("actionlint")


def version(exe):
    """Return the version that the program exe prints, or "" with no program."""
    if not exe:
        return ""
    return subprocess.run([exe, "-version"], capture_output=True, text=True, check=False).stdout.split("\n")[0].strip().lstrip("v")


def check(root):
    """Check every workflow file of root.

    Args:
        root: the repo root.

    Returns:
        The exit code: 0 pass, 1 for a finding.
    """
    paths = files(root)
    found, skipped = lint(root, paths)
    for p in paths:
        rel, lines = p.relative_to(root).as_posix(), p.read_text(encoding="utf-8", errors="replace").splitlines()
        found += file_findings(rel, lines)
    for f in found:
        print("FAIL  " + f)
    if skipped:
        print("WARN  WF-LINT did not run: " + skipped)
    print(f"WORKFLOW CHECK {'FAIL' if found else 'PASS'}: {len(found)} finding(s) in {len(paths)} files")
    return 1 if found else 0


class HttpsRedirects(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to an https address (the release page sends the file from another host)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Stop at a redirect to another scheme."""
        if not newurl.startswith("https://"):
            raise OSError("a redirect to an address that is not https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def cached(tool, name, want):
    """Return the release file from the runner's tool cache, or None. Its hash is checked against toolchain.json each time.

    Args:
        tool: the program, a key of go_tools.
        name: the file name of the release file.
        want: its SHA-256 in toolchain.json.

    Returns:
        (the path in the cache or None with no tool cache, the bytes or None).
    """
    root = os.environ.get("RUNNER_TOOL_CACHE")
    path = pathlib.Path(root, tool, name) if root else None
    data = path.read_bytes() if path and path.is_file() else None
    return path, data if data is not None and hashlib.sha256(data).hexdigest() == want else None


def download(url):
    """Return the bytes of url (https, https redirects only); one more try after a network error."""
    opener = urllib.request.build_opener(HttpsRedirects)
    try:
        with opener.open(url, timeout=60) as reply:
            return reply.read()
    except OSError:
        with opener.open(url, timeout=60) as reply:
            return reply.read()


def install(root, folder):
    """Install the pinned programs into folder: actionlint, and on Linux gitleaks (the Windows job has its own gitleaks step).

    Args:
        root: the repo root (toolchain.json).
        folder: the target folder.

    Returns:
        The exit code: 0 all installed, 1 not.
    """
    return max([install_tool(root, folder, tool) for tool in (["actionlint"] if os.name == "nt" else ["actionlint", "gitleaks"])])


def install_tool(root, folder, tool):
    """Download one pinned program, check its hash, and unpack it into folder.

    Args:
        root: the repo root (toolchain.json).
        folder: the target folder.
        tool: "actionlint" or "gitleaks".

    Returns:
        The exit code: 0 installed, 1 not.
    """
    entry, windows = pinned(root, tool), os.name == "nt"
    owner, cpu = {"actionlint": ("rhysd", "amd64"), "gitleaks": ("gitleaks", "x64")}[tool]
    name = f"{tool}_{entry.get('version')}_" + (f"windows_{cpu}.zip" if windows else f"linux_{cpu}.tar.gz")
    want = entry.get("sha256", {}).get(name)
    if not want:
        print(f"FAIL  toolchain.json has no sha256 for {name}")
        return 1
    url = f"https://github.com/{owner}/{tool}/releases/download/v{entry['version']}/{name}"
    keep, data = cached(tool, name, want)
    source = "tool cache" if data is not None else "download"
    try:
        data = download(url) if data is None else data
    except OSError as err:
        print(f"FAIL  {name}: the download failed (hosts: {HOSTS}): {err}")
        return 1
    if hashlib.sha256(data).hexdigest() != want:
        print(f"FAIL  {name}: the SHA-256 is not the one of toolchain.json; the file is not unpacked and not run")
        return 1
    if keep and source == "download":   # one download serves all runs of this runner
        keep.parent.mkdir(parents=True, exist_ok=True)
        part = keep.with_name(f"{name}.{os.getpid()}")
        part.write_bytes(data)
        part.replace(keep)
    exe = tool + (".exe" if windows else "")
    if windows:
        program = zipfile.ZipFile(io.BytesIO(data)).read(exe)
    else:
        with tarfile.open(fileobj=io.BytesIO(data)) as pack:
            program = pack.extractfile(exe).read()
    target = pathlib.Path(folder).resolve() / exe
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(program)
    target.chmod(0o755)
    if os.environ.get("GITHUB_PATH"):
        with open(os.environ["GITHUB_PATH"], "a", encoding="utf-8") as fh:
            fh.write(str(target.parent) + "\n")
    print(f"{tool} {entry['version']}: {target} ({source}, SHA-256 as in toolchain.json)")
    return 0


def install_cases():
    """Self-test of --install: a wrong hash (in the download or in the cache) and a failed download end with 1 and no program.

    Returns:
        The number of failed cases.
    """
    def broken(_url):
        """Stand in for a host that the runner cannot reach."""
        raise OSError("no route")

    fails, real = 0, globals()["download"]
    for label, stand_in, says in (("a wrong hash", lambda _url: b"another file", "SHA-256"), ("a failed download", broken, "github.com")):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as tools, contextlib.redirect_stdout(out):
            for tool, name in ((t, n) for t in ("actionlint", "gitleaks") for n in pinned(ROOT, t)["sha256"]):
                pathlib.Path(tools, tool).mkdir(exist_ok=True)
                pathlib.Path(tools, tool, name).write_bytes(b"changed")   # a changed file in the cache is not used
            globals()["download"], saved = stand_in, os.environ.get("RUNNER_TOOL_CACHE")
            os.environ["RUNNER_TOOL_CACHE"] = tools
            try:
                code = install(ROOT, d)
            finally:
                globals()["download"] = real
                os.environ.pop("RUNNER_TOOL_CACHE")
                if saved is not None:
                    os.environ["RUNNER_TOOL_CACHE"] = saved
            left = os.listdir(d)
        says_all = [says in x and x.startswith("FAIL") for x in out.getvalue().splitlines()]
        ok = code == 1 and not left and all(says_all) and len(says_all) == (1 if os.name == "nt" else 2)
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} --install: {label}: exit {code}, files left {len(left)}")
    return fails


def redirect_cases():
    """Self-test of HttpsRedirects: https is followed, another scheme stops.

    Returns:
        The number of failed cases.
    """
    fails, req = 0, urllib.request.Request("https://example.com/a")
    for new, want in (("https://example.com/b", True), ("http://example.com/b", False), ("file:///etc/hosts", False)):
        try:
            got = HttpsRedirects().redirect_request(req, None, 302, "Found", {}, new) is not None
        except OSError:
            got = False
        fails += got is not want
        print(f"{'ok  ' if got is want else 'FAIL'} --install: redirect to {new.split(':')[0]}: followed={got}")
    return fails


def lint_cases(workflow):
    """Check that actionlint finds a dead reference, and what a missing actionlint gives.

    Args:
        workflow: a clean workflow text that ends in a step list.

    Returns:
        The count of failed cases.
    """
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        (root / ".github/workflows").mkdir(parents=True)
        shutil.copy2(ROOT / "toolchain.json", root / "toolchain.json")
        flow = root / ".github/workflows/a.yml"
        flow.write_text(workflow + "      - run: echo ${{ steps.none.outputs.x }}\n", encoding="utf-8")
        found, skipped = lint(root, [flow])
        ok = bool(skipped) or any("steps" in f or "none" in f for f in found)
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} actionlint finds a dead reference" + (" (SKIP: " + skipped + ")" if skipped else ""))
        saved = {k: os.environ.get(k) for k in ("PATH", "GITHUB_ACTIONS", "RUNNER_TEMP")}
        try:
            os.environ.update(PATH=d, GITHUB_ACTIONS="true", RUNNER_TEMP=d)
            in_ci = lint(root, [flow])
            del os.environ["GITHUB_ACTIONS"]
            local = lint(root, [flow])
        finally:
            for k, v in saved.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v
        ok = not local[0] and bool(local[1]) and len(in_ci[0]) == 1 and not in_ci[1]
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} no actionlint: a FAIL in GitHub Actions, a SKIP on a person's computer")
    return bad


def self_test():
    """Check samples of each rule.

    Returns:
        0 when every case passes, else 1.
    """
    sha, bad = "a" * 40, 0
    head = "on: [push]\njobs:\n  a:\n    runs-on: ubuntu-latest\n"
    step = "    steps:\n      - uses: actions/checkout@" + sha + "\n"
    guard = "      - name: G\n        run: scripts/check.sh\n"
    cases = [  # (label, text, the code of the finding, or "")
        ("a pinned action", head + step, ""),
        ("a tag", head + step.replace(sha, "v7"), "WF-PIN"),
        ("a short commit", head + step.replace(sha, "a" * 12), "WF-PIN"),
        ("a quoted tag", head + step.replace("actions/checkout@" + sha, '"actions/checkout@v7"'), "WF-PIN"),
        ("a tag in a flow mapping", head + "    steps:\n      - {name: x, uses: actions/checkout@v7}\n", "WF-PIN"),
        ("no ref", head + step.replace("@" + sha, ""), "WF-PIN"),
        ("a kit workflow at its minor tag", "on: [push]\njobs:\n  a:\n    uses: " + KIT + "x.yml@v3.0\n", ""),
        ("a kit workflow at a branch", "on: [push]\njobs:\n  a:\n    uses: " + KIT + "x.yml@main\n", "WF-PIN"),
        ("a removed input", "on: [push]\njobs:\n  a:\n    uses: " + KIT + "x.yml@v3.0\n    with:\n      clm_tests: \"\"\n", "WF-INPUT"),
        ("a removed input at a commit", "on: [push]\njobs:\n  a:\n    uses: " + KIT + "x.yml@" + sha + "\n    with:\n      clm_tests: x\n", "WF-INPUT"),
        ("an input that the older kit has", "on: [push]\njobs:\n  a:\n    uses: " + KIT + "x.yml@v2.4\n    with:\n      clm_tests: \"\"\n", ""),
        ("a local workflow", "on: [push]\njobs:\n  a:\n    uses: ./.github/workflows/a.yml\n", ""),
        ("an image tag", head + "    steps:\n      - uses: docker://alpine:3\n", "WF-PIN"),
        ("a guard step", head + step + guard, ""),
        ("a soft guard step", head + step + guard + "        continue-on-error: true\n", "WF-SOFT"),
        ("a soft guard step, key first", head + step + "      - continue-on-error: true\n        run: gitleaks detect\n", "WF-SOFT"),
        ("a soft guard step, expression", head + step + guard + "        continue-on-error: ${{ github.event_name == 'push' }}\n", "WF-SOFT"),
        ("a soft guard job", head + "    continue-on-error: true\n" + step + guard, "WF-SOFT"),
        ("continue-on-error: false", head + step + guard + "        continue-on-error: false\n", ""),
        ("a soft step next to a guard step", head + step + guard + "      - run: echo a\n        continue-on-error: true\n", ""),
        ("a soft step before a guard step", head + step + "      - run: echo a\n        continue-on-error: true\n" + guard, ""),
        ("a comment that names a guard", head + step + "      - run: echo a  # not check.sh\n        continue-on-error: true\n", ""),
    ]
    for label, text, want in cases:
        lines = text.splitlines()
        got = file_findings("a.yml", lines)
        ok = [g.split()[0] for g in got] == ([want] if want else [])
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {label}: {got}")
    bad += lint_cases(head + step) + redirect_cases() + install_cases()
    print("WORKFLOW CHECK SELF-TEST " + ("FAIL" if bad else "PASS"))
    return 1 if bad else 0


def main(argv=None):
    """Parse the arguments and run the mode they name; return the exit code."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--install", metavar="DIR")
    a = ap.parse_args(argv)
    if a.test:
        return self_test()
    return install(ROOT, a.install) if a.install else check(ROOT)


if __name__ == "__main__":
    sys.exit(main())
