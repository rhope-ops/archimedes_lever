#!/usr/bin/env python3
"""Workflow pins: the caller templates pin the one kit tag and pass only inputs that the pinned workflows define.

The kit tag has one home: kit.config.json "kit_tag". It is the minor tag vX.Y (e.g. v1.13), which release.yml moves to
each tested patch release vX.Y.Z of that minor (the Administrator, 2026-12-10). Each caller template in
docs/templates/workflows/ pins the kit's reusable workflows at that tag, and scripts/new_app.py writes that tag into a new app. The value "TODO-TAG" means the
Administrator sets the tag at merge (the version reset after the fleet-guard stack, 2026-12-07); new_app.py refuses
to run with it.
Rules (each finding starts with its code):
    PIN-TAG    a template pins a kit workflow at a ref that is not kit_tag, or kit_tag is a patch tag vX.Y.Z (apps pin
               the minor tag vX.Y; the patch tags are the exact tested record).
    PIN-DRAFT  a template passes draft_fast: true but its pull_request types lack ready_for_review (a draft runs only the
               light checks, so marking it ready must start a full run; plan docs/plans/2026-12-17-ci-load.md K5).
    PIN-INPUT  a template passes a "with:" input or a "secrets:" name that the reusable workflow does not define:
               in the work tree always, and also at the pinned ref when that ref is in this clone. Why: a caller that
               passes an undefined input fails at once ("input not defined"), so a new app's required check fails.
Usage:
    python3 scripts/workflow_pins.py          check the kit's templates
    python3 scripts/workflow_pins.py --test   self-test in temporary git repos
Prevents: a caller template pinned at another tag than kit_tag, or one that passes an input the pinned workflow lacks
Network: none.
Writes: none.
Credentials: none.
Run: kit only (not synced); scripts/check.sh runs it and its self-test where kit.config.json exists.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLACEHOLDER = "TODO-TAG"
TEMPLATES = "docs/templates/workflows"
PATCH_TAG = re.compile(r"v\d+\.\d+\.\d+")
RE_USES = re.compile(r"^(?P<ind> *)uses:\s*(?P<repo>[\w.-]+/[\w.-]+)/\.github/workflows/(?P<file>[\w.-]+\.ya?ml)"
                     r"@(?P<ref>\S+)\s*$")
RE_KEY = re.compile(r"^(?P<ind> *)(?P<key>[\w-]+):")


def indent(line: str) -> int:
    """Return the count of leading spaces of a line."""
    return len(line) - len(line.lstrip(" "))


def child_keys(lines: list[str], i: int) -> list[str]:
    """Return the keys of the mapping under line i (the next deeper indent, until the indent falls back).

    Args:
        lines: the YAML lines.
        i: the index of the parent key line.

    Returns:
        The child key names, in order.
    """
    keys: list[str] = []
    depth = None
    for line in lines[i + 1:]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if indent(line) <= indent(lines[i]):
            break
        depth = indent(line) if depth is None else depth
        m = RE_KEY.match(line)
        if m and len(m.group("ind")) == depth:
            keys.append(m.group("key"))
    return keys


def defined(text: str) -> tuple[set[str], set[str]]:
    """Return (inputs, secrets) that a reusable workflow defines under on.workflow_call.

    Args:
        text: the reusable workflow text.

    Returns:
        (input names, secret names); both empty when it has no workflow_call.
    """
    lines = text.splitlines()
    out: dict[str, set[str]] = {"inputs": set(), "secrets": set()}
    for i, line in enumerate(lines):
        if line.strip() == "workflow_call:":
            for j in range(i + 1, len(lines)):
                if lines[j].strip() and indent(lines[j]) <= indent(line):
                    break
                m = RE_KEY.match(lines[j])
                if m and m.group("key") in out and lines[j].strip().endswith(":"):
                    out[m.group("key")] = set(child_keys(lines, j))
    return out["inputs"], out["secrets"]


def callers(text: str, kit_repo: str) -> list[tuple[int, str, str, list[str] | None, list[str] | None]]:
    """Return each call of a kit workflow in a caller: (line, workflow file, ref, with keys, secrets keys).

    A key list is None when it is not a block mapping (inline "{ }" or similar): undefined() reports it.

    Args:
        text: the caller workflow text.
        kit_repo: owner/name of the kit.

    Returns:
        One tuple for each "uses:" line that names a workflow of the kit.
    """
    lines = text.splitlines()
    found = []
    for i, line in enumerate(lines):
        m = RE_USES.match(line)
        if not m or m.group("repo") != kit_repo:
            continue
        ind, keys = len(m.group("ind")), {"with": [], "secrets": []}
        # The job's sibling keys: before and after the uses line, while the indent stays at least the job's.
        for rng in (range(i - 1, -1, -1), range(i + 1, len(lines))):
            for j in rng:
                if lines[j].strip() and indent(lines[j]) < ind:
                    break
                k = RE_KEY.match(lines[j])
                if k and len(k.group("ind")) == ind and k.group("key") in keys:
                    rest = lines[j].split(":", 1)[1].strip()
                    nxt = next((x.strip() for x in lines[j + 1:] if x.strip() and not x.strip().startswith("#")), "")
                    # Only a block mapping ("with:" then one "key: value" per line) is read; any other form
                    # (inline "{ }", a mapping over lines) is a finding, so no input can hide (Neon review, 2026-12-07).
                    if k.group("key") == "secrets" and rest.split("#")[0].strip() == "inherit":
                        keys["secrets"] = []  # "secrets: inherit" passes no named secret
                    elif (rest and not rest.startswith("#")) or nxt.startswith(("{", "[")):
                        keys[k.group("key")] = None
                    else:
                        keys[k.group("key")] = child_keys(lines, j)
        found.append((i + 1, m.group("file"), m.group("ref"), keys["with"], keys["secrets"]))
    return found


def git_show(root: pathlib.Path, ref: str, rel: str) -> str | None:
    """Return the text of rel at ref, or None when the ref or the file is not in this clone."""
    res = subprocess.run(["git", "-C", str(root), "show", f"{ref}:{rel}"], capture_output=True, text=True, check=False)
    return res.stdout if res.returncode == 0 else None


def undefined(rel: str, call: tuple, text: str, where: str) -> list[str]:
    """Return PIN-INPUT findings: the with and secrets keys of one call that the workflow text does not define."""
    lineno, wf, _, with_keys, secret_keys = call
    if with_keys is None or secret_keys is None:
        return [f"{rel}:{lineno}: PIN-INPUT write 'with:' and 'secrets:' as block mappings (one key per line) so each "
                "key is checked"]
    inputs, secrets = defined(text)
    out = [f"{rel}:{lineno}: PIN-INPUT input '{k}' is not defined in {wf} at {where}" for k in with_keys if k not in inputs]
    return out + [f"{rel}:{lineno}: PIN-INPUT secret '{k}' is not defined in {wf} at {where}"
                  for k in secret_keys if k not in secrets]


def draft_findings(rel: str, text: str) -> list[str]:
    """Return PIN-DRAFT findings: any draft_fast value but false needs ready_for_review in the pull_request types."""
    code = [x.split("#")[0].rstrip() for x in text.splitlines()]
    on = any(re.search(r"draft_fast\s*:\s*(?!['\"]?false['\"]?\s*[,}]?\s*$)\S", x, re.I) for x in code)
    pr, ind, ready = False, 0, False
    for x in code:
        m = re.match(r"(\s*)pull_request:\s*$", x)
        if m:
            pr, ind = True, len(m.group(1))
            continue
        if pr and x.strip() and len(x) - len(x.lstrip()) <= ind:
            pr = False
        if pr and re.search(r"(types:.*|^\s*-\s*)\bready_for_review\b", x):
            ready = True
    if on and not ready:
        return [f"{rel}:1: PIN-DRAFT passes draft_fast but its pull_request types lack ready_for_review"]
    return []


def check(root: pathlib.Path) -> tuple[list[str], list[str]]:
    """Check every caller template of root against kit_tag and the reusable workflows.

    Args:
        root: the kit's root folder (a git work tree with kit.config.json).

    Returns:
        (findings, notes).
    """
    cfg = json.loads((root / "kit.config.json").read_text(encoding="utf-8"))
    tag, kit_repo = cfg.get("kit_tag") or "", cfg.get("kit_repo") or ""
    if not tag or not kit_repo:
        return ["kit.config.json:1: PIN-TAG kit_tag and kit_repo are needed"], []
    if PATCH_TAG.fullmatch(tag):
        return [f"kit.config.json:1: PIN-TAG kit_tag {tag} is a patch tag: pin the minor tag "
                f"{tag.rsplit('.', 1)[0]} (release.yml moves it to each tested patch)"], []
    findings: list[str] = []
    notes: set[str] = set()
    for path in sorted((root / TEMPLATES).glob("*.yml")):
        rel = path.relative_to(root).as_posix()
        findings += draft_findings(rel, path.read_text(encoding="utf-8"))
        for call in callers(path.read_text(encoding="utf-8"), kit_repo):
            lineno, wf, ref = call[0], call[1], call[2]
            if ref != tag:
                findings.append(f"{rel}:{lineno}: PIN-TAG pins @{ref}, not the kit_tag @{tag} (kit.config.json)")
            wf_rel = f".github/workflows/{wf}"
            work = root / wf_rel
            if not work.is_file():
                findings.append(f"{rel}:{lineno}: PIN-INPUT {wf} is not in the work tree")
                continue
            findings += undefined(rel, call, work.read_text(encoding="utf-8"), "the work tree")
            at_ref = None if ref == PLACEHOLDER else git_show(root, ref, wf_rel)
            if at_ref is not None:
                findings += undefined(rel, call, at_ref, f"@{ref}")
            elif ref == PLACEHOLDER:
                notes.add(f"NOTE kit_tag is {PLACEHOLDER}: the release PR sets it to v + MAJOR.MINOR of KIT_VERSION "
                          "(release.yml fails until it does); inputs checked against the work tree only")
            elif git_show(root, ref, "kit.config.json") is not None or git_show(root, ref, ".github") is not None:
                findings.append(f"{rel}:{lineno}: PIN-INPUT {wf} does not exist at @{ref}")
            else:
                notes.add(f"NOTE @{ref} is not in this clone: inputs checked against the work tree only")
    return findings, sorted(notes)


def _repo(tmp: pathlib.Path, files: dict[str, str], tag: str | None = None) -> None:
    """Write files into the git repo tmp (made on first use) and commit them; tag the commit when tag is given.

    Args:
        tmp: the repo folder.
        files: {repo-relative path: text}.
        tag: a tag name for the new commit, or None.
    """
    git = ["git", "-C", str(tmp), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    if not (tmp / ".git").exists():
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
    for rel, text in files.items():
        (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp / rel).write_text(text, encoding="utf-8")
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-qm", "x", "--allow-empty"], check=True)
    if tag:
        subprocess.run(git + ["tag", tag], check=True)


def draft_cases() -> list[tuple]:
    """Build the self-test cases of draft_findings.

    Returns:
        Rows of (label, (findings, notes), wanted text, wanted note).
    """
    no_ready = "on: [pull_request]\njobs:\n  x:\n    with:\n      draft_fast: true\n"
    ready = "on:\n  pull_request:\n    types: [opened, synchronize, reopened, ready_for_review]\n" + no_ready.split("\n", 1)[1]
    commented = no_ready + "# ready_for_review\n"
    return [
        ("draft_fast without ready_for_review fails", (draft_findings("c.yml", no_ready), []), "PIN-DRAFT", ""),
        ("draft_fast with ready_for_review passes", (draft_findings("c.yml", ready), []), "", ""),
        ("ready_for_review only in a comment fails", (draft_findings("c.yml", commented), []), "PIN-DRAFT", ""),
        ("no draft_fast passes", (draft_findings("c.yml", "on: [pull_request]\n"), []), "", ""),
        ("draft_fast as an expression fails", (draft_findings("c.yml", no_ready.replace("true", "${{ true }}")), []), "PIN-DRAFT", ""),
        ("draft_fast in a flow mapping fails",
         (draft_findings("c.yml", no_ready.replace("with:\n      draft_fast: true", "with: { draft_fast: true }")), []), "PIN-DRAFT", ""),
        ("ready_for_review under another event fails",
         (draft_findings("c.yml", "on:\n  pull_request_target:\n    types: [ready_for_review]\n  pull_request:\n"
                         + no_ready.split("\n", 1)[1]), []), "PIN-DRAFT", ""),
        ("draft_fast: false passes", (draft_findings("c.yml", no_ready.replace("true", "false")), []), "", ""),
        ("types as a list passes",
         (draft_findings("c.yml", re.sub(r"types: .*", "types:\n      - opened\n      - ready_for_review", ready)), []), "", ""),
    ]


def self_test() -> int:
    """Run the self-test cases in temporary git repos.

    Returns:
        Exit code 0 when every case passes, else 1.
    """
    # a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)
    old_wf = "on:\n  workflow_call:\n    inputs:\n      a:\n        type: string\n    secrets:\n      S:\n        required: false\n"
    new_wf = old_wf.replace("    secrets:", "      b:\n        type: string\n    secrets:")

    def caller(ref: str, keys: str, wf: str) -> str:
        """Return a caller template that calls wf at ref and passes the with keys."""
        return (f"jobs:\n  x:\n    uses: o/kit/.github/workflows/{wf}@{ref}\n    with:\n"
                + "".join(f"      {k}: 1\n" for k in keys) + "    secrets:\n      S: ${{ secrets.S }}\n")

    def flow_caller(ref: str, keys: str, wf: str) -> str:
        """Return a caller template that passes the with keys as an inline flow mapping."""
        return (f"jobs:\n  x:\n    uses: o/kit/.github/workflows/{wf}@{ref}\n"
                + "    with: { " + ", ".join(f'{k}: "${{{{ 1 }}}}, 2"' for k in keys) + " }\n")

    def run(tag: str, ref: str, keys: str, wf: str = "r.yml", make=caller) -> tuple[list[str], list[str]]:
        """Build a kit whose v1 tag lacks input b, then check a template that pins ref with the keys."""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _repo(root, {".github/workflows/r.yml": old_wf}, tag="v1")
            _repo(root, {".github/workflows/r.yml": new_wf, ".github/workflows/r2.yml": new_wf,
                         f"{TEMPLATES}/c.yml": make(ref, keys, wf),
                         "kit.config.json": json.dumps({"kit_repo": "o/kit", "kit_tag": tag})})
            return check(root)

    cases = [
        ("TODO-TAG with defined inputs passes, with a note", run(PLACEHOLDER, PLACEHOLDER, "ab"), "", "NOTE"),
        ("an input the work tree lacks fails", run(PLACEHOLDER, PLACEHOLDER, "az"), "PIN-INPUT input 'z'", ""),
        ("a pin other than kit_tag fails", run(PLACEHOLDER, "v1", "a"), "PIN-TAG", ""),
        ("a patch kit_tag fails (apps pin the minor tag)", run("v1.2.3", "v1.2.3", "a"), "is a patch tag", ""),
        ("an input the pinned tag lacks fails (review repro)", run("v1", "v1", "ab"), "PIN-INPUT input 'b'", ""),
        ("the pinned tag with its own inputs passes", run("v1", "v1", "a"), "", ""),
        ("a workflow the pinned tag lacks fails", run("v1", "v1", "a", "r2.yml"), "does not exist at @v1", ""),
        ("an inline 'with: { }' fails (keys could hide)", run("v1", "v1", "a", make=flow_caller), "block mappings", ""),
    ]
    two_line = callers("jobs:\n  x:\n    uses: o/kit/.github/workflows/r.yml@v1\n    with:\n      { a: 1,\n      z: 2 }\n"
                       "    secrets: # the kit secrets\n      S: x\n", "o/kit")
    cases.append(("a flow mapping on the next line is a finding, a commented block is read",
                  ([] if two_line[0][3] is None and two_line[0][4] == ["S"] else [str(two_line)], []), "", ""))
    cases += draft_cases()
    failed = 0
    for label, (findings, notes), want, note in cases:
        ok = (any(want in f for f in findings) if want else not findings) and (not note or any(note in n for n in notes))
        failed += not ok
        print(("ok   " if ok else "FAIL ") + label + ("" if ok else f": {findings} {notes}"))
    print("WORKFLOW PINS TEST PASS" if not failed else "WORKFLOW PINS TEST FAIL")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run the check or the self-test.

    Args:
        argv: the command-line arguments (None: sys.argv).

    Returns:
        Exit code 0 on pass, 1 on findings.
    """
    parser = argparse.ArgumentParser(description="Caller templates pin kit_tag and pass only defined inputs")
    parser.add_argument("--test", action="store_true", help="run the self-test")
    parser.add_argument("--root", type=pathlib.Path, default=ROOT, help="the kit's root folder")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    findings, notes = check(args.root)
    for line in notes + findings:
        print(line)
    print("WORKFLOW PINS PASS" if not findings else f"WORKFLOW PINS FAIL ({len(findings)} findings)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
