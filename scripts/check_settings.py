#!/usr/bin/env python3
"""The one reader of the code standard and audit settings in `.check`, and the one reader and writer of
`.check.state.json` (the Administrator, 2026-11-18: one config layout in every repo).

The three files at the top of a repo:
    .check             every setting a person edits: one entry per line, `#` comments. The content check reads its
                       own lines, `content-max-bytes` included (scripts/check_content_scan.py); this module reads the
                       `code-`, `audit-` and boolean feature lines.
    .check.lock        written by a sync (scripts/check_lock.py); not read here.
    .check.state.json  everything tools write: {"code_standard": {"debt": {...}}, "audit": {"last_audit": {...}},
                       "timings": {...}}, with sorted keys and indent 1, so the same state gives the same bytes.

The setting lines (a missing key means the default; a key marked * may appear on several lines):
    code-max-file-lines: None       no hard cap by default (retired under DEC-LINES; optional number when set)
    code-max-function-lines: 60     longest function body
    code-include: <glob> *          code-exclude: <glob> *          code-generated: <glob> *
    code-paste: <glob> *            a script a person pastes into another tool (one file is one paste)
    code-max-file-lines-paste: 600  C4 paste cap (docs/code-standard.md C4)
    code-c1-safety: on|off|strict   code-c2: full|lean
    code-max-line-chars: <number>   no line = off. This line and `code-c1-safety: strict` need a gate: the kit's
                                    (`code-strict-gate: on`, scripts/code_standard.py) or a project's own
                                    (scripts/code_standard_gate.py, which wins); the check fails without one.
    code-strict-gate: on|off        default off; docs/code-standard.md "The strict gate"
    audit-every-days: 14            audit-every-commits: 300
    audit-ignore: <glob> *          audit-start-read: <path> *
    audit-duplicate-ignore: <glob> *  a file it matches is not read by the duplicate count (the other audit measures
                                    still read it)
    audit-third-party: <glob> *     a third-party skill folder or agent file (`.claude/skills/<name>`, `.claude/agents/<name>.md`):
                                    its name and description count against `third_party_tokens`, not the session load
    audit-instructions: <glob> *    a file whose steps a person follows (AGENTS.md "Instructions people follow"):
                                    scripts/check_instructions.py checks its steps
    audit-budget-<name>: <number>   names: the keys of AUDIT_DEFAULTS["budgets"]; the KIT_CAPS may only be lowered
    dod-security: on|off            a page the kit builds (scripts/build_site.py) gets a Content-Security-Policy and a
                                    no-referrer meta tag only when `on` (default off); the sync adds the DoD group
                                    (sync_baseline.DOD_FILES) and NIPR code-safety rules hold when `on`
    nipr-safe: on|off               enforces all 7 DEC-NIPR invariants via scripts/nipr_guard.py (default off)
    preset: dod                     stands for `profile: dod`, `dod-security: on`, `nipr-safe: on` and the allowed host
                                    the SharePoint host of the DoD tenant (scripts/check_content_scan.py `expand_preset`, the one place that
                                    expands it; every reader calls it first). An explicit line for one of those keys wins
                                    (`dod-security: off` after the preset turns it off); an unknown preset name, a
                                    misspelt preset line or a second one fails closed.
An unknown `code-` or `audit-` key, a key in capitals, a single key on two lines, or a value that is not valid raises
ValueError: the check that reads it fails with that message (a typo must not relax a limit in silence).

Inputs:  `.check` and `.check.state.json` in the working tree or at a git ref (`git show <ref>:<file>`).
Outputs: settings as dicts for scripts/code_standard.py and scripts/check_instructions.py; `.check.state.json` on a write.
Usage:   python3 scripts/check_settings.py            print the settings and the state that the checks read (JSON)
         python3 scripts/check_settings.py --imports  the scripts that each script needs (scripts/check.sh reads it)
         python3 scripts/check_settings.py --test     self-test in temporary repos; prints SETTINGS TEST PASS
                                                      (the cases: scripts/check_settings_test.py)
Needs:   Python 3.8+ and git. Standard library only.
Prevents: a `.check` code, audit or security setting is misread, so a cap or an adopted rule differs from what the Administrator set
Network: none (it runs local git read commands).
Writes:  .check.state.json (save_part, for the code standard).
Credentials: none.
"""
import argparse
import ast
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from check_content_scan import UNKNOWN_PROFILE, expand_preset, load_allow, profile_of  # noqa: E402 - the content-check tier

CHECK = ".check"
STATE = ".check.state.json"
OLD_CODE = ".code-standard.json"   # before 2026-11-18: the code standard's caps, scope and debt list
OLD_AUDIT = ".bloat-audit.json"    # before 2026-11-18: the audit's settings, last audit and time baselines
# max_file_lines: None by default (no hard cap, retired under DEC-LINES); max_file_lines_paste: the C4 cap of a script a
# person pastes into another tool (the `code-paste:` files), where one file is one paste, so it keeps 600 (DEC 6).
CODE_DEFAULTS = {"caps": {"max_file_lines": None, "max_function_lines": 60, "max_file_lines_paste": 600}, "include": ["*"],
                 "exclude": [], "generated": [], "paste": [], "c1_safety": False, "c2": "lean", "strict_gate": False,
                 "header_dod": False}
OPT_IN_CAPS = ("max_line_chars",)   # caps that are off (no key in "caps") until `.check` has their line; a gate enforces them
STRICT = "strict"                   # the value of "c1_safety" for `code-c1-safety: strict` (False = off, True = on)
AUDIT_DEFAULTS = {"every_days": 14, "every_commits": 300, "start_read": [], "ignore": [], "duplicate_ignore": [],
                  "third_party": [], "instructions": [],
                  "budgets": {"session_load_tokens": 5500, "session_load_warn_tokens": 5000, "rules_file_lines": 200,
                              "third_party_tokens": 1500,
                              "handoff_lines": 40, "file_kb": 500, "duplicate_lines": 20, "rules": 28,
                              "project_rules": 15, "rules_file_tokens": 5500, "rules_total": 50,
                              "rules_total_warn": 40}}
# The Administrator's caps for every repo (2026-11-18; third_party_tokens 2026-11-20; session load 5,500, warning 5,000: 2026-11-21):
# a project can lower one, never raise it. Research caps (the Administrator, 2026-11-30, docs/reviews/2026-11-30-overhaul-plan.md):
# AGENTS.md 5,500 tokens (5,000 until 2026-11-30: the Data boundary hard rule), 50 rule bullets in all (warning 40); the session load only warns.
KIT_CAPS = ("session_load_tokens", "session_load_warn_tokens", "rules_file_lines", "third_party_tokens",
            "rules_file_tokens", "rules_total")
CODE_LISTS = ("include", "exclude", "generated", "paste")
AUDIT_LISTS = ("ignore", "start_read", "duplicate_ignore", "third_party", "instructions")
FEATURE_KEYS = ("dod-security", "nipr-safe")
SETTING_LINE = re.compile(r"(?i)^((?:code|audit)-[A-Za-z0-9_-]+|instructions-tone)\s*:\s*(.*)$")
# A line that was meant as a setting: a known key written with `_`, with `=` in place of `:`, or with no colon.
# An allowed string that only starts with those letters ("code-name Bluebird", "code-included in price") is not one.
_KEY = (r"(?:code[-_](?:max[-_]file[-_]lines(?:[-_]paste)?|max[-_]function[-_]lines|max[-_]line[-_]chars|include|exclude|generated"
        r"|paste|c1[-_]safety|c2|strict[-_]gate|header[-_]dod)"
        r"|audit[-_](?:every[-_]days|every[-_]commits|ignore|duplicate[-_]ignore|start[-_]read|budget[-_][a-z_]+)"
        r"|instructions[-_]tone)")
LOOKS_LIKE_SETTING = re.compile(r"(?i)^" + _KEY + r"(?:\s*[:=]|\s+\S)")
# A docs/DECISIONS.md row "names .check" with the file name itself, not .check.lock or .check.state.json.
NAMES_CHECK = re.compile(r"(?<![\w.])\.check(?!\.(?:lock|state)|\w)")
STATE_PARTS = ("code_standard", "audit", "timings")


KIT_ONLY_CHECK_PATHS = ("docs/KIT_HANDOFF.md", "docs/MAINTAINER_RUNBOOK.md", "docs/check-config-schema.md")


def read(root, name, ref=None):
    """The bytes of a top-level file in the working tree, or at a git ref; None when it does not exist there."""
    if ref:
        r = subprocess.run(["git", "-C", str(root), "show", f"{ref}:{name}"], capture_output=True)
        return r.stdout if r.returncode == 0 else None
    p = Path(root) / name
    return p.read_bytes() if p.is_file() else None


def pairs(data):
    """[(key, value)] of the `code-` and `audit-` lines in the bytes of a .check file (None: no file), in file
    order. Comments and invisible characters are dropped the way the content check drops them.
    Args:
        data: the bytes of a .check file, or None.
    Returns:
        A list of (key, value).
    """
    if data is None:
        return []
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(f"{CHECK} is not UTF-8 text: save it as UTF-8") from None
    out = []
    for raw in expand_preset(text.splitlines()):
        line = "".join(c for c in raw if unicodedata.category(c) != "Cf")
        body = re.split(r"(?:^|\s)#", line, maxsplit=1)[0].strip()
        m = SETTING_LINE.match(body)
        if m:
            out.append((m.group(1), m.group(2).strip()))
        elif LOOKS_LIKE_SETTING.match(body):  # code_exclude: x, code-exclude x, code-max-file-lines = 5
            raise ValueError(f"{CHECK}: `{body[:60]}` looks like a setting but is not `code-<key>: <value>` or "
                             "`audit-<key>: <value>` (the keys: the header of scripts/check_settings.py)")
    return out


def collect(found, prefix, single, multi):
    """{key: value, or [values] for a key in multi} of the pairs whose key starts with prefix. ValueError for an
    unknown key (also a known key in capitals), a key with no value, and a single key on two lines.
    Args:
        found: the (key, value) pairs.
        prefix: "code-" or "audit-".
        single: the keys that may be on one line only.
        multi: the keys that may be on several lines.
    Returns:
        A dict {key: value or list of values}.
    """
    out = {}
    for key, value in found:
        if not key.lower().startswith(prefix):
            continue
        if key not in single and key not in multi:
            raise ValueError(f"{CHECK}: unknown setting `{key}:` (the keys: the header of scripts/check_settings.py)")
        if not value:
            raise ValueError(f"{CHECK}: `{key}:` has no value")
        if key in multi:
            out.setdefault(key, []).append(value)
        elif key in out:
            raise ValueError(f"{CHECK}: `{key}:` is on two lines; keep one")
        else:
            out[key] = value
    return out


def number(key, value, least):
    """The whole number of a setting line; ValueError when it is not one, or is under `least`."""
    if not re.fullmatch(r"[0-9]{1,9}", value) or int(value) < least:
        raise ValueError(f"{CHECK}: `{key}: {value}` is not valid: use a whole number of {least} or more")
    return int(value)


def choice(key, value, options):
    """The value of a setting line that takes one of a few words; ValueError for any other word."""
    if value not in options:
        raise ValueError(f"{CHECK}: `{key}: {value}` is not valid: use {' or '.join(options)}")
    return value


def dash(name):
    """The key form of a settings name: max_file_lines -> max-file-lines."""
    return name.replace("_", "-")


def not_migrated(root, name):
    """ValueError when the working tree still has an old settings file: its limits must not be dropped in silence."""
    if (Path(root) / name).is_file():
        raise ValueError(f"{name} is the old layout (before 2026-11-18): write its settings as lines in {CHECK} and its "
                         f"state in {STATE} (docs/check-config-schema.md), then delete it")


def feature_on(root, key, ref=None):
    """True when `.check` of root has `<key>: on` for a key of FEATURE_KEYS (after `preset:` expansion; an explicit
    line wins); False with no such line or with `off`.

    Args:
        root: the repository folder that holds `.check`.
        key: "dod-security" or "nipr-safe".
        ref: optional git ref to read `.check` from.
    Returns:
        True only for `<key>: on`.
    Raises:
        ValueError: for any other value, a second line or an unknown `preset:` (fail closed).
    """
    data = read(root, CHECK, ref)
    text = data.decode("utf-8-sig", "replace") if data is not None else ""
    found = [re.match(r"(?i)^" + re.escape(key) + r"\s*:\s*(.*)$", line.strip()) for line in expand_preset(text.splitlines())]
    values = [m.group(1) for m in found if m]
    if len(values) > 1 or any(v not in ("on", "off") for v in values):
        raise ValueError(f"{CHECK}: `{key}:` takes one line, `on` or `off`")
    return values == ["on"]


def dod_security(root, ref=None):
    """True when `.check` of root has `dod-security: on` (or `preset: dod` and no `dod-security: off`) (feature_on)."""
    return feature_on(root, "dod-security", ref)


def nipr_safe(root, ref=None):
    """True when `.check` of root has `nipr-safe: on` (or `preset: dod` and no `nipr-safe: off`) (feature_on)."""
    return feature_on(root, "nipr-safe", ref)


def instructions_tone(root, ref=None):
    """Return the `instructions-tone:` setting of `.check`: "ste" (default) or "office".

    Args:
        root: the repository folder that holds `.check`.
        ref: optional git ref to read `.check` from.
    Returns:
        "ste" or "office".
    Raises:
        ValueError: for an unknown value or duplicate line.
    """
    got = collect(pairs(read(root, CHECK, ref)), "instructions-", ["instructions-tone"], [])
    return choice("instructions-tone", got.get("instructions-tone", "ste"), ("ste", "office"))


def code_settings(found):
    """The code standard settings from setting pairs: {"caps": {...}, "include": [...], "exclude": [...],
    "generated": [...], "paste": [...], "c1_safety": False|True|"strict", "c2": "lean"|"full",
    "strict_gate": False|True, "header_dod": False|True}. An opt-in cap
    (OPT_IN_CAPS) is in
    "caps" only when its line is there. Lists are sorted, so two equal settings compare equal. ValueError for a line
    that is not valid.
    Args:
        found: the (key, value) pairs.
    Returns:
        The settings dict.
    """
    caps = tuple(CODE_DEFAULTS["caps"]) + OPT_IN_CAPS
    got = collect(found, "code-", ["code-" + dash(c) for c in caps] + ["code-c1-safety", "code-c2", "code-strict-gate",
                                                                       "code-header-dod"],
                  ["code-" + n for n in CODE_LISTS])
    cfg = json.loads(json.dumps(CODE_DEFAULTS))
    for cap in caps:
        if "code-" + dash(cap) in got:
            cfg["caps"][cap] = number("code-" + dash(cap), got["code-" + dash(cap)], 1)
    for name in CODE_LISTS:
        if "code-" + name in got:
            cfg[name] = sorted(set(got["code-" + name]))
    safety = choice("code-c1-safety", got.get("code-c1-safety", "off"), ("on", "off", STRICT))
    cfg["c1_safety"] = STRICT if safety == STRICT else safety == "on"
    cfg["c2"] = choice("code-c2", got.get("code-c2", "lean"), ("full", "lean"))
    cfg["strict_gate"] = choice("code-strict-gate", got.get("code-strict-gate", "off"), ("on", "off")) == "on"
    cfg["header_dod"] = choice("code-header-dod", got.get("code-header-dod", "off"), ("on", "off")) == "on"
    return cfg


def code_config(root, ref=None):
    """The code standard settings of `.check` in the working tree, or at a git ref (shape: code_settings)."""
    if ref is None:
        not_migrated(root, OLD_CODE)
    return code_settings(pairs(read(root, CHECK, ref)))


def code_base(root, ref):
    """(settings, debt) of the code standard at a git ref, or None when that commit has no baseline.
    Args:
        root: the repo root (a folder path).
        ref: the git ref (a commit).
    Returns:
        (settings, debt), or None.
    Raises:
        ValueError: the commit has only the old .code-standard.json, so there is nothing to compare with.
    """
    part = load_state(root, ref).get("code_standard")
    if part is not None:
        return code_config(root, ref), part.get("debt", {})
    if read(root, OLD_CODE, ref) is not None:
        raise ValueError(f"{ref[:12]} has the old {OLD_CODE}: merge a main that has {STATE} first")
    return None


def audit_settings(found):
    """The audit settings from setting pairs: AUDIT_DEFAULTS with each `audit-` line applied. ValueError for a line
    that is not valid, and for a KIT_CAPS budget set above the kit's value.
    Args:
        found: the (key, value) pairs.
    Returns:
        The settings dict.
    """
    budgets = AUDIT_DEFAULTS["budgets"]
    single = ["audit-every-days", "audit-every-commits"] + ["audit-budget-" + b for b in budgets]
    got = collect(found, "audit-", single, ["audit-" + dash(n) for n in AUDIT_LISTS])
    cfg = json.loads(json.dumps(AUDIT_DEFAULTS))
    for name in ("every_days", "every_commits"):
        if "audit-" + dash(name) in got:
            cfg[name] = number("audit-" + dash(name), got["audit-" + dash(name)], 1)
    for name in budgets:
        key = "audit-budget-" + name
        if key in got:
            cfg["budgets"][name] = number(key, got[key], 0)
            if name in KIT_CAPS and cfg["budgets"][name] > budgets[name]:
                raise ValueError(f"{CHECK}: `{key}: {got[key]}` is not valid: this is a kit cap, a project can lower "
                                 f"it, never raise it (at most {budgets[name]})")
    for name in AUDIT_LISTS:
        cfg[name] = got.get("audit-" + dash(name), [])
    return cfg


def audit_config(root):
    """What scripts/bloat_check.py works with: the audit settings of `.check`, plus "last_audit" and "timings" from
    `.check.state.json`.

    Args:
        root: the repository root folder.
    Returns:
        The merged audit settings dictionary.
    Raises:
        ValueError: when a file cannot be read, a line is not valid, or a consumer repo leaks kit-only paths.
    """
    not_migrated(root, OLD_AUDIT)
    cfg = audit_settings(pairs(read(root, CHECK)))
    if (Path(root) / ".check.lock").is_file():
        for key in ("start_read", "instructions", "ignore"):
            for val in cfg.get(key, []):
                if val in KIT_ONLY_CHECK_PATHS:
                    raise ValueError(f"{CHECK}: leaked kit-only path `{val}` is not allowed in a consumer repo")
    state = load_state(root)
    cfg["last_audit"] = state.get("audit", {}).get("last_audit")
    cfg["timings"] = state.get("timings", {})
    return cfg


def load_state(root, ref=None):
    """The dict in `.check.state.json` (working tree, or at a git ref); {} when the file does not exist.
    ValueError when it is not JSON, not an object, or one of its parts is not an object.
    Args:
        root: the repo root (a folder path).
        ref: a git ref to read the file from; None = the working tree.
    Returns:
        The state dict.
    """
    data = read(root, STATE, ref)
    if data is None:
        return {}
    try:
        state = json.loads(data.decode("utf-8"))
    except ValueError as e:
        raise ValueError(f"{STATE} is not JSON ({e})") from None
    if not isinstance(state, dict) or any(not isinstance(state.get(p, {}), dict) for p in STATE_PARTS):
        raise ValueError(f"{STATE}: the top level and each of its parts must be an object")
    return state


def state_text(state):
    """The file text of a state dict: sorted keys and indent 1, so the same state gives the same bytes."""
    return json.dumps(state, indent=1, sort_keys=True) + "\n"


def save_part(root, part, value):
    """Write one part ("code_standard", "audit" or "timings") into `.check.state.json`; the file is read again
    first, so the parts of the other tools stay as they are."""
    state = load_state(root)
    state[part] = value
    (Path(root) / STATE).write_text(state_text(state), encoding="utf-8")



def validate_config(root):
    """Read every key group of `.check` and `.check.state.json` in root; print one line per error (fleet v2 1.4).

    Args:
        root: the repository folder that holds `.check`.
    Returns:
        The exit code: 0 when every group reads, 1 when any group raises ValueError or the tier line is unknown.
    """
    errors = []
    for name, reader in (("code", code_config), ("audit", audit_config), ("state", load_state),
                         ("dod-security", dod_security), ("nipr-safe", nipr_safe)):
        try:
            reader(root)
        except ValueError as e:
            errors.append(f"{name}: {e}")
    if profile_of(load_allow(root)) == "unknown":
        errors.append("profile: " + UNKNOWN_PROFILE)
    for line in errors:
        print(f"CONFIG FAIL  {line}")
    print(f"CONFIG {'FAIL' if errors else 'PASS'}: {root / CHECK} ({len(errors)} error(s))")
    return 1 if errors else 0


def script_needs(root):
    """The scripts that each script needs, also through another script. scripts/check.sh starts a self-test when one of them changed.

    All `import` lines count, also those inside a function. A name that is not in the standard library is scripts/<name>.py,
    also when that file does not exist: a deleted script starts the self-tests of the scripts that import it. The test module of
    another script (<name>_test.py) does not count: only the self-test of that script reads it.

    Args:
        root: the repo folder.

    Returns:
        {path: set of paths}, with `/` in each path. `*` stands for each file: a script with a syntax error can need any.
    """
    direct = {}
    for path in sorted([*Path(root, "scripts").glob("*.py"), *Path(root, "tests").glob("*.py")]):
        names = set()
        try:
            for node in ast.walk(ast.parse(path.read_bytes())):
                if isinstance(node, ast.Import):
                    names.update(a.name.split(".")[0] for a in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names.add(node.module.split(".")[0])
            direct[f"{path.parent.name}/{path.name}"] = {f"scripts/{n}.py" for n in names - set(sys.stdlib_module_names)}
        except (SyntaxError, ValueError):
            direct[f"{path.parent.name}/{path.name}"] = {"*"}
    out = {}
    for path in direct:
        seen, todo = set(), [path]
        while todo:
            one = todo.pop()
            new = {n for n in direct.get(one, ()) if one == path or not n.endswith("_test.py")} - seen
            seen |= new
            todo += new
        out[path] = seen - {path}
    return out


def main():
    """Parse the options and run the chosen mode; return its exit code.
    Returns:
        The exit code: 0 pass, 1 fail.
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    ap.add_argument("--test", action="store_true", help="self-test in temporary repos")
    ap.add_argument("--imports", action="store_true", help="print the scripts that each script needs: `path: path path`")
    ap.add_argument("--validate-config", nargs="?", const="", metavar="FOLDER",
                    help="read every key of .check in FOLDER (default: this repo); exit 1 on any error")
    args = ap.parse_args()
    if args.test:
        import check_settings_test   # scripts/check_settings_test.py: kept apart (docs/code-standard.md C4)
        return check_settings_test.run()
    if args.imports:
        for path, needs in script_needs(Path(__file__).resolve().parent.parent).items():
            print(f"{path}: {' '.join(sorted(needs))}")
        return 0
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    root = Path(top.stdout.strip() if top.returncode == 0 else ".")
    if args.validate_config is not None:
        return validate_config(Path(args.validate_config) if args.validate_config else root)
    try:
        print(json.dumps({"code": code_config(root), "audit": audit_config(root)}, indent=1, sort_keys=True))
    except ValueError as e:
        print(f"SETTINGS FAIL: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
