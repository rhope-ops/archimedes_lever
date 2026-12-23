"""The self-test of scripts/check_settings.py (`python3 scripts/check_settings.py --test`), kept apart so that file
stays under the line cap of docs/code-standard.md C4.

What it proves: the readers of `.check` (defaults, each key, the lines that must fail, a git ref) and of
`.check.state.json`; and that a file of the old layout stops the readers.
Inputs:  none (each case builds its files in a temporary git repo).
Outputs: SETTINGS TEST PASS, or an AssertionError that names the case.
Run:     python3 scripts/check_settings.py --test
Network: none.
Writes: temporary repos only.
Credentials: none.
"""
import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from build_site import dod_security
from check_content_scan import expand_preset, load_allow, profile_of
from check_settings import (AUDIT_DEFAULTS, CHECK, CODE_DEFAULTS, KIT_CAPS, NAMES_CHECK, OLD_AUDIT, OLD_CODE, STATE,
                            STATE_PARTS, STRICT, audit_config, audit_settings, code_base, code_config,
                            code_settings, load_state, nipr_safe, pairs, save_part, state_text)

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)


def fails(call, *args):
    """The message of the ValueError that call(*args) raises, or "" when it raises none."""
    try:
        call(*args)
    except ValueError as e:
        return str(e)
    return ""


def case_settings(root, git):
    """Self-test of the readers: defaults, each key, the lines that must fail, a git ref, and the state file.
    Args:
        root: a temporary git repo.
        git: runs one git command in it.
    """
    assert code_config(root) == CODE_DEFAULTS and audit_settings([]) == AUDIT_DEFAULTS, "no .check: the defaults"
    (root / CHECK).write_text("# c\nAllowed Name\nskip: a/*\nprofile: dod\ncode-max-file-lines: 300  # lower\n"
                              "code-exclude: vendor/*\ncode-exclude: a.py\ncode-c1-safety: on\ncode-c2: full\n"
                              "audit-every-days: 7\naudit-ignore: ref/**\naudit-start-read: docs/A.md\n"
                              "audit-budget-file_kb: 100\naudit-budget-rules_file_lines: 150\n")
    cfg = code_config(root)
    assert cfg["caps"] == dict(CODE_DEFAULTS["caps"], max_file_lines=300) and cfg["exclude"] == ["a.py", "vendor/*"] \
        and cfg["include"] == ["*"] and cfg["c1_safety"] and cfg["c2"] == "full", "the code- lines are read: %s" % cfg
    aud = audit_config(root)
    assert aud["every_days"] == 7 and aud["every_commits"] == 300 and aud["ignore"] == ["ref/**"] \
        and aud["start_read"] == ["docs/A.md"] and aud["budgets"]["file_kb"] == 100 \
        and aud["budgets"]["rules_file_lines"] == 150 and aud["timings"] == {}, "the audit- lines are read: %s" % aud
    for line, why in (("code-max-file-line: 900", "unknown setting"), ("Code-max-file-lines: 900", "unknown setting"),
                      ("code-max-file-lines: many", "whole number"), ("code-max-file-lines: 0", "whole number"),
                      ("code-max-file-lines:", "no value"), ("code-c2: ful", "use full or lean"),
                      ("code-c1-safety: yes", "use on or off"), ("code-c2: full\ncode-c2: lean", "two lines"),
                      ("code-max-function-lines = 500", "looks like a setting"), ("code-exclude scripts/*", "looks like a setting"),
                      ("code_exclude: scripts/*", "looks like a setting"), ("audit_ignore: x", "looks like a setting")):
        (root / CHECK).write_text(line + "\n")
        assert why in fails(code_config, root), "a code- line that is not valid fails: " + line
    for line in ("code-name Bluebird", "audit-trail.example.org", "codeword", "Code-Maximus Ltd", "code-included in price",
                 "audit-everything GmbH", "audit-starter kit", "code-name=Bluebird"):
        (root / CHECK).write_text(line + "\n")
        assert code_config(root) == code_config(root / "none"), "an allowed string is not a setting: " + line
    for line, why in (("audit-every-day: 1", "unknown setting"), ("audit-budget-nope: 1", "unknown setting"),
                      ("audit-every-days: 1.5", "whole number"), ("audit-budget-session_load_tokens: 5501", "never raise")):
        (root / CHECK).write_text(line + "\n")
        assert why in fails(audit_config, root), "an audit- line that is not valid fails: " + line
    assert code_config(root) == CODE_DEFAULTS, "a bad audit- line does not fail the code standard"
    case_gate_keys(root)
    case_third_party(root)
    case_instructions(root)
    (root / CHECK).write_bytes(b"\xff\xfec\x00o\x00")
    assert "UTF-8" in fails(code_config, root), "a .check that is not UTF-8 fails"
    _case_settings_state(root, git)
    assert NAMES_CHECK.search("| x | `.check` |") and NAMES_CHECK.search("see .check.") \
        and not NAMES_CHECK.search(".check.lock and .check.state.json and x.check"), "a row names .check itself"


def _case_settings_state(root, git):
    """Check code standard settings at git refs and state file persistence.

    Args:
        root: a temporary git repo.
        git: runs one git command in it.
    """
    (root / CHECK).write_text("code-max-function-lines: 40\n")
    save_part(root, "code_standard", {"debt": {"length": {"a.py::f": 70}}})
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    (root / CHECK).write_text("code-max-function-lines: 50\n")
    save_part(root, "timings", {"check": {"seconds": 2.0}})
    save_part(root, "audit", {"last_audit": {"date": "2026-01-01"}})
    assert code_config(root, "HEAD")["caps"]["max_function_lines"] == 40 and "timings" not in load_state(root, "HEAD"), \
        "a git ref gives the files of that commit"
    assert code_base(root, "HEAD") == (code_config(root, "HEAD"), {"length": {"a.py::f": 70}}), "the baseline at a ref"
    state = load_state(root)
    assert set(state) == set(STATE_PARTS) and state["code_standard"]["debt"], "a write keeps the other parts"
    before = (root / STATE).read_bytes()
    save_part(root, "timings", {"check": {"seconds": 2.0}})
    assert (root / STATE).read_bytes() == before == state_text(state).encode(), "the same state gives the same bytes"
    for bad in ("{bad", "[]", '{"timings": 1}'):
        (root / STATE).write_text(bad)
        assert fails(load_state, root), "a state file that is not valid fails: " + bad


def case_paste(root, git):
    """The `code-paste:` list and the `code-max-file-lines-paste` cap are read; their misspelled forms fail.
    Args:
        root: a temporary git repo.
        git: runs one git command in it (not used: every case takes it).
    """
    (root / CHECK).write_text("code-paste: tools/*.ps1\ncode-paste: a.js\ncode-max-file-lines-paste: 500\n")
    cfg = code_config(root)
    assert cfg["paste"] == ["a.js", "tools/*.ps1"] and cfg["caps"]["max_file_lines_paste"] == 500, cfg
    for line in ("code_max_file_lines_paste: 5", "code-paste tools/x", "code_paste: x"):
        (root / CHECK).write_text(line + "\n")
        assert "looks like a setting" in fails(code_config, root), "a misspelled paste line fails: " + line
    (root / CHECK).write_text("code-pasted in\n")
    assert code_config(root) == CODE_DEFAULTS, "an allowed string is not a paste line"


def case_instructions(root):
    """Self-test of `audit-instructions:` (the Administrator, 2026-11-21): a list key of globs.
    Args:
        root: a temporary git repo; its `.check` is left empty at the end.
    """
    (root / CHECK).write_text("audit-instructions: README.md\naudit-instructions: docs/**/*.html\n")
    cfg = audit_config(root)
    assert cfg["instructions"] == ["README.md", "docs/**/*.html"], "both lines are read: %s" % cfg
    (root / CHECK).write_text("audit-instructions:\n")
    assert fails(audit_config, root), "an empty glob fails"
    (root / CHECK).write_text("")


def case_old_files(root, git):
    """A settings file of the old layout stops the readers, in the working tree and at a git ref (its limits must not go in silence).
    Args:
        root: a temporary git repo.
        git: runs one git command in it.
    """
    for name, reader in ((OLD_CODE, code_config), (OLD_AUDIT, audit_config)):
        (root / name).write_text("{}")
        assert name in fails(reader, root), "an old file fails its reader: " + name
    git("add", "-A")
    git("commit", "-q", "-m", "old layout")
    (root / OLD_CODE).unlink()
    assert OLD_CODE in fails(code_base, root, "HEAD"), "a base with only the old file is no base"
    (root / OLD_AUDIT).unlink()


def case_validate(root, git):
    """Self-test of --validate-config (fleet v2 1.4): each key group is read; any error fails with its group name.
    Args:
        root: a temporary git repo; its `.check` is left empty at the end.
        git: runs a git command in root (unused).
    """
    import check_settings as cs
    assert CODE_DEFAULTS["caps"]["max_file_lines"] is None, "DEC-LINES: code-max-file-lines has no hard default cap"
    cases = (("code-max-file-lines: 450\ndod-security: on\nnipr-safe: on\nprofile: dod\n", 0, ""),
             ("nipr-safe: off\n", 0, ""),
             ("code-max-file-lines: many\n", 1, "code:"),
             ("audit-every-days: -3\n", 1, "audit:"),
             ("dod-security: maybe\n", 1, "dod-security:"),
             ("nipr-safe: maybe\n", 1, "nipr-safe:"),
             ("nipr-safe: on\nnipr-safe: off\n", 1, "nipr-safe:"),
             ("profile: dodd\n", 1, "profile:"),
             ("code-strict-gate = on\n", 1, "looks like a setting"), ("code_strict_gate: on\n", 1, "looks like a setting"))
    for text, code, mark in cases:
        (root / CHECK).write_text(text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            got = cs.validate_config(root)
        assert got == code and mark in out.getvalue(), "validate %r: exit %s, output %r" % (text, got, out.getvalue())
    (root / CHECK).write_text("")


def case_third_party(root):
    """Self-test of `audit-third-party:` (the Administrator, 2026-11-20): a list key; a typo
    and a raised cap fail.
    Args:
        root: a temporary git repo; its `.check` is left empty at the end.
    """
    (root / CHECK).write_text("audit-third-party: .claude/skills/a\naudit-third-party: .claude/agents/b-*.md\n")
    cfg = audit_config(root)
    assert cfg["third_party"] == [".claude/skills/a", ".claude/agents/b-*.md"], "both lines are read: %s" % cfg
    assert "third_party_tokens" in KIT_CAPS and AUDIT_DEFAULTS["budgets"]["third_party_tokens"] == 1500, "a kit cap"
    (root / CHECK).write_text("audit-budget-third_party_tokens: 1000\n")
    assert audit_config(root)["budgets"]["third_party_tokens"] == 1000, "a project can lower it"
    for line in ("audit-third_party: x", "audit-budget-third_party_tokens: 1501", "audit-third-party:"):
        (root / CHECK).write_text(line + "\n")
        assert fails(audit_config, root), "a line that is not valid fails: " + line
    (root / CHECK).write_text("")


def case_gate_keys(root):
    """Self-test of the keys a project's own gate enforces: the opt-in line cap and the strict safety level.
    Args:
        root: a temporary git repo; its `.check` is left empty at the end.
    """
    (root / CHECK).write_text("code-max-line-chars: 200\ncode-c1-safety: strict\n")
    cfg = code_config(root)
    assert cfg["caps"] == dict(CODE_DEFAULTS["caps"], max_line_chars=200) and cfg["c1_safety"] == STRICT, "the keys are read: %s" % cfg
    assert "max_line_chars" not in code_settings([])["caps"], "no line: the line cap is off (no key)"
    assert code_settings(pairs(b"code-c1-safety: on\n"))["c1_safety"] is True \
        and code_settings(pairs(b"code-c1-safety: off\n")) == CODE_DEFAULTS, "on is True, off is the default"
    for line, why in (("code-max-line-chars: 0", "whole number"), ("code_max_line_chars: 9", "looks like a setting"),
                      ("code-c1-safety: 2", "use on or off or strict"), ("code-c1-safety: Strict", "use on or off or strict"),
                      ("code-max-line-char: 9", "unknown setting"), ("code-max-line-chars: 9\ncode-max-line-chars: 8", "two lines")):
        (root / CHECK).write_text(line + "\n")
        assert why in fails(code_config, root), "a line that is not valid fails: " + line
    (root / CHECK).write_text("")


def run():
    """Run the cases, each in its own temporary repo; print SETTINGS TEST PASS (an assert stops on a failure).
    Returns:
        The exit code 0.
    """
    for case in (case_settings, case_paste, case_old_files, case_validate, case_preset, case_preset_v23):
        in_repo(case)
    print("SETTINGS TEST PASS")
    return 0


def case_preset(root, _run):
    """Self-test of `preset: dod`: it expands to the DoD settings in every reader, an explicit line wins, an unknown
    preset fails closed, and a `.check` with no preset reads as before.
    Args:
        root: a temporary repo folder.
        _run: unused (the case signature of in_repo).
    """
    host = "usaf.dps.mil"
    dod_lines = ["profile: dod", "dod-security: on", "nipr-safe: on", host,
                 "code-c1-safety: on", "code-strict-gate: on", "code-c2: full", "code-max-line-chars: 200"]
    assert expand_preset(["# c", "preset: dod", "x"]) == ["# c"] + dod_lines + ["x"], "the preset expands in its place"
    zw = "\u200b"  # an invisible character must not hide the preset from the readers (the content check drops it too)
    assert expand_preset([zw + "preset: dod"]) == dod_lines, "a zero-width space before the preset still expands"
    assert expand_preset(["pre\u00adset: dod"]) == dod_lines, "a soft hyphen inside the key still expands"
    assert expand_preset([zw + "nipr-safe: on"]) == ["nipr-safe: on"], "an explicit line comes back without the invisible character"
    plain = ["profile: dod", "dod-security: off", "skip: a"]
    assert expand_preset(plain) == plain, "no preset: the lines come back unchanged"

    def write(text):
        """Write `.check` with this text."""
        (root / CHECK).write_text(text)

    write("preset: dod  # the DoD set\n")
    allow = load_allow(root)
    assert profile_of(allow) == "dod" and host in allow and dod_security(root) and nipr_safe(root), \
        "preset: dod sets the tier, both features and the host"
    write("preset: dod\ndod-security: off\n")
    assert not dod_security(root) and nipr_safe(root) and profile_of(load_allow(root)) == "dod", \
        "an explicit dod-security: off wins over the preset"
    write("nipr-safe: off\npreset: dod\n")
    assert dod_security(root) and not nipr_safe(root), "an explicit line before the preset wins as well"
    write("preset: dod\ndod-security: on\ndod-security: off\n")
    assert "takes one line" in fails(dod_security, root), "a key repeated by the file itself still fails"
    for bad in ("preset: army", "preset:", "preset dod", "preset=dod", "preset: dod\npreset: dod"):
        write(bad + "\n")
        assert "preset" in fails(dod_security, root) and "preset" in fails(nipr_safe, root) \
            and profile_of(load_allow(root)) == "unknown", "an unknown preset fails closed: " + bad
    write("profile: dod\ndod-security: on\n" + host + "\n")
    assert dod_security(root) and not nipr_safe(root) and profile_of(load_allow(root)) == "dod", "no preset: as before"
    write("")
    assert not dod_security(root) and not nipr_safe(root) and profile_of(load_allow(root)) == "minimum", "empty: defaults"


def case_preset_v23(root, git):
    """Kit v24.0.0 presets (dod/web/kit) expand code settings and consumer repos reject leaked kit-only paths.

    Args:
        root: a temporary git repo folder.
        git: helper to run git commands in root (unused).
    """
    (root / CHECK).write_text("preset: dod\n")
    cfg = code_config(root)
    assert cfg["c1_safety"] is True and cfg["strict_gate"] is True and cfg["c2"] == "full" and cfg["caps"]["max_line_chars"] == 200
    (root / CHECK).write_text("preset: dod\ncode-c2: lean\n")
    assert code_config(root)["c2"] == "lean", "explicit code-c2 overrides preset"
    (root / CHECK).write_text("preset: web\n")
    assert not dod_security(root) and code_config(root)["c2"] == "lean"
    (root / CHECK).write_text("preset: kit\n")
    assert not dod_security(root) and code_config(root)["c2"] == "full"
    # Kit-path leak guard: allowed in kit repo (no .check.lock), rejected in consumer repo (.check.lock present).
    (root / CHECK).write_text("audit-start-read: docs/KIT_HANDOFF.md\n")
    assert "docs/KIT_HANDOFF.md" in audit_config(root)["start_read"]
    (root / ".check.lock").write_text('{"files": {}}\n')
    assert "leaked kit-only path" in fails(audit_config, root)
    (root / CHECK).write_text("audit-instructions: docs/MAINTAINER_RUNBOOK.md\n")
    assert "leaked kit-only path" in fails(audit_config, root)


def in_repo(case):
    """Run one case in a new temporary git repo (an assert stops on a failure).
    Args:
        case: a case function that takes (root, git).
    """
    with tempfile.TemporaryDirectory() as d:
        def git(*args):
            """Run one git command in the test repo as a throwaway user; fail the test on an error."""
            subprocess.run(["git", "-C", d, "-c", "user.email=t@example.invalid", "-c", "user.name=t",
                            "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)
        git("init", "-q")
        case(Path(d), git)


class CheckSettingsTest(unittest.TestCase):
    """The cases of `python3 scripts/check_settings.py --test`, one test each, for `python3 -m unittest` and pytest."""

    def test_settings(self):
        """The `code-` and `audit-` lines, the state file, the gate keys, third-party and instructions globs."""
        in_repo(case_settings)

    def test_paste(self):
        """The `code-paste:` lines and their cap."""
        in_repo(case_paste)

    def test_old_files(self):
        """A settings file of the old layout stops the readers."""
        in_repo(case_old_files)

    def test_validate(self):
        """--validate-config reads every key group and names the group of each error."""
        in_repo(case_validate)

    def test_preset(self):
        """`preset: dod` expands to the four settings; an explicit line wins; an unknown preset fails."""
        in_repo(case_preset)

    def test_preset_v23(self):
        """Kit v24.0.0 presets (dod/web/kit) and consumer kit-path leak guard."""
        in_repo(case_preset_v23)

    def test_header_dod_and_instructions_tone(self):
        """`code-header-dod: on|off` and `instructions-tone: office|ste` parse and reject invalid values."""
        def case(root, _git):
            """Verify code-header-dod and instructions-tone settings in a temporary repo.

            Args:
                root: temporary git repo path.
                _git: git runner helper (unused).
            """
            from check_settings import instructions_tone
            (root / CHECK).write_text("")
            assert code_config(root)["header_dod"] is False
            assert instructions_tone(root) == "ste"
            (root / CHECK).write_text("code-header-dod: on\ninstructions-tone: office\n")
            assert code_config(root)["header_dod"] is True
            assert instructions_tone(root) == "office"
            (root / CHECK).write_text("code-header-dod: maybe\n")
            assert "not valid" in fails(code_config, root)
            (root / CHECK).write_text("instructions-tone: casual\n")
            assert "not valid" in fails(instructions_tone, root)
        in_repo(case)

