#!/usr/bin/env python3
"""Built strings: a value that the content check would block, built from parts in code so the check cannot see it.

The content check (scripts/check_content.py) reads each line as text. Code can build the same value from parts on one
line, for example a scheme and a user name, then [char]64 (the at sign), then a host, joined with +; a list joined
with -join and an at sign; a template '{0}@{1}' filled by -f; chr(64); or $([char]64) inside a double-quoted string.
This check rebuilds such strings and FAILs when the rebuilt value holds a mail address, a URL with user info
(scheme://user@host), a private-key header, a phone number or a denylisted name, and no single part holds it
(the Administrator, 2026-12-17: "add it"; real cases: anax tests/shared_config_unit.ps1 and tests/webbridge_contract.ps1).
Finding: "BUILT <file>:<line>: a string built from parts gives <kind> (<masked>)"; the value is masked as the content
check masks it. Exit code 1 on a finding.
What it rebuilds (one line at a time): a run of quoted strings and char codes ([char]N, [char]0xN, chr(N),
String.fromCharCode(N)) joined with +; a list joined with -join, .join( or [string]::Concat(; a template filled by
-f, .format( or %; and a double-quoted string with $([char]N) inside. It cannot see variables ("$a$b"): that is a limit.
Files read: tracked code files (.ps1 .psm1 .psd1 .py .js .mjs .ts .sh .bash .cs .vbs .bat .cmd .html .htm, paste .txt),
less the `skip:` lines of the content check settings (.check) and scripts/check_content_test.py (the content check's
own self-test). A rebuilt value that is an exact allow line of .check is allowed (invented test data goes there whole).
Usage:
    python3 scripts/check_built_strings.py           check this repository
    python3 scripts/check_built_strings.py --test    self-test
Prevents: a value that the content check blocks, hidden from it by building it in code
Network: none.
Writes: none.
Credentials: none (reads the name denylist as the content check does, from its environment variable or file).
Run: scripts/check.sh runs it in both lanes, and its self-test.
"""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_content_scan as cc  # noqa: E402 - the content check's own finders, allow forms and masking

# The one fixed exclusion (the Administrator, 2026-12-17, option A): the content check's own self-test builds blocked
# shapes on purpose. An invented test value anywhere else goes whole on an exact allow line of .check.
EXCLUDED = ("scripts/check_content_test.py",)
CODE_SUFFIXES = (".ps1", ".psm1", ".psd1", ".py", ".js", ".mjs", ".ts", ".sh", ".bash", ".cs", ".vbs", ".bat", ".cmd",
                 ".html", ".htm")
STR = r"'(?:[^'\n]|'')*'|\"(?:[^\"\\\n]|\\.)*\""
NUM = r"(0x[0-9A-Fa-f]+|\d+)"
CHAR = (r"\[char\]\s*\(?\s*" + NUM + r"\s*\)?|\bchr\(\s*" + NUM + r"\s*\)|String\.fromCharCode\(\s*" + NUM + r"\s*\)")
PART = re.compile(r"(?P<s>" + STR + r")|(?P<c>" + CHAR + r")", re.I)
PLUS = re.compile(r"\s*\+\s*")
USERINFO = re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^\s/@'\"]+@[^\s/'\"]+")
SUB_CHAR = re.compile(r"\$\(\s*\[char\]\s*\(?\s*" + NUM + r"\s*\)?\s*\)", re.I)
JOIN_PS = re.compile(r"-join\b", re.I)
JOIN_PY = re.compile(r"(" + STR + r")\s*\.join\(", re.I)
JOIN_JS = re.compile(r"\]\s*\.join\(\s*(" + STR + r")?\s*\)", re.I)
CONCAT = re.compile(r"\[string\]::Concat\(|String\.Concat\(", re.I)
FORMAT = re.compile(r"(" + STR + r")\s*(?:-f\b|\.format\(|%\s*\(?)", re.I)
HOLE = re.compile(r"\{(\d*)(?::[^}]*)?\}|%[sd]")


def code_of(num):
    return chr(int(num, 16) if num.lower().startswith("0x") else int(num))


def value(m):
    """The text of one PART match: a quoted string without its quotes, or the character of a char code."""
    if m.group("s"):
        s = m.group("s")
        if s[0] == "'":
            return s[1:-1].replace("''", "'")
        return SUB_CHAR.sub(lambda c: code_of(c.group(1)), s[1:-1])
    return code_of(next(g for g in m.groups()[2:] if g))


def fill(template, args):
    """A format template with its holes ({0}, {}, %s) filled from args in order; a missing arg stays empty."""
    it = iter(range(len(args)))

    def one(h):
        idx = h.group(1) if h.group(0).startswith("{") else ""
        i = int(idx) if idx else next(it, len(args))
        return args[i] if i < len(args) else ""
    return HOLE.sub(one, template)


def _plus_runs(line, parts):
    """Yield (built, parts) for each run of parts joined with +, and each double-quoted string with $([char]N)."""
    run = []
    for m in [*parts, None]:
        if m is not None and run and PLUS.fullmatch(line[run[-1].end():m.start()]):
            run.append(m)
            continue
        if len(run) > 1:
            yield "".join(value(x) for x in run), [value(x) for x in run]
        run = [m] if m is not None else []
    for m in parts:
        if m.group("s") and m.group("s")[0] == '"' and SUB_CHAR.search(m.group("s")):
            yield value(m), SUB_CHAR.split(m.group("s")[1:-1])[::2]


def _joins(line, parts):
    """Yield (built, parts) for a list joined with -join, .join( or Concat(, and a template filled by -f/.format/%."""
    def after(pos):
        return [value(m) for m in parts if m.start() >= pos]

    def before(pos):
        return [value(m) for m in parts if m.end() <= pos]
    j = JOIN_PS.search(line)
    if j:
        nxt = [m for m in parts if m.start() >= j.end()]
        sep = value(nxt[0]) if nxt and not line[j.end():nxt[0].start()].strip() else ""
        yield sep.join(before(j.start())), before(j.start())
    j = JOIN_PY.search(line)
    if j:
        yield value(PART.match(j.group(1))).join(after(j.end())), after(j.end())
    j = JOIN_JS.search(line)
    if j:
        sep = value(PART.match(j.group(1))) if j.group(1) else ","
        yield sep.join(before(j.start())), before(j.start())
    j = CONCAT.search(line)
    if j:
        yield "".join(after(j.end())), after(j.end())
    f = FORMAT.search(line)
    if f:
        template = value(PART.match(f.group(1)))
        if HOLE.search(template) and after(f.end()):
            yield fill(template, after(f.end())), [template, *after(f.end())]


def builds(line):
    """Yield (built value, [its parts]) for each way the line builds a string from parts."""
    parts = list(PART.finditer(line))
    yield from _plus_runs(line, parts)
    yield from (b for b in _joins(line, parts) if b[1])


def kinds_in(text, words):
    """The (kind, matched text) pairs that the content check (and the URL user-info rule) finds in a text."""
    out = []
    for kind, finder in (("email", cc.find_email), ("secret", cc.find_secret), ("phone", cc.find_phone)):
        out += [(kind, f[2]) for f in finder(text)]
    out += [("userinfo", m.group()) for m in USERINFO.finditer(text)]
    low = text.lower()
    for w in words:
        if w and re.search(r"(?<![a-z0-9])" + re.escape(w.lower()) + r"(?![a-z0-9])", low):
            out.append(("name", w))
    return out


def check_line(line, words):
    """The findings (kind, text) of one line: a built value that holds what no single part holds."""
    found = []
    for built, parts in builds(line):
        seen = {k for p in parts for k, _ in kinds_in(p, words)}
        for kind, text in kinds_in(built, words):
            if kind not in seen and (kind, text) not in found:
                found.append((kind, text))
    return found


def repo_files(root):
    out = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", "ls-files"], capture_output=True, text=True,
                         check=True).stdout.splitlines()
    allow = cc.load_allow(root)
    return [n for n in out if (n.lower().endswith(CODE_SUFFIXES) or (n.lower().endswith(".txt") and "paste" in n.lower()))
            and not cc.skipped(n, allow) and n not in EXCLUDED and (root / n).is_file()]


def scan(root, words):
    allow = set(cc.load_allow(root))  # an exact allowed string of the content check (.check) is allowed here too
    findings = []
    for rel in repo_files(root):
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        for n, line in enumerate(text.splitlines(), 1):
            if "+" not in line and "join" not in line.lower() and "concat" not in line.lower() \
                    and "%" not in line and "-f" not in line and ".format" not in line and "$(" not in line:
                continue  # speed: no way to build a string on this line
            for kind, text_ in check_line(line, words):
                if text_ in allow:
                    continue
                findings.append(f"BUILT {rel}:{n}: a string built from parts gives {kind} ({cc.mask(kind, text_)})")
    return findings


def self_test():
    q = "'"
    host = "make.powerautomate.appsplatform.us"
    red = [  # each line builds a blocked value from parts that are clean alone
        ("plus and [char]64", f"$u = <q>https://u<q> + [char]64 + <q>{host}/x<q>"),
        ("plus and [char]0x40", f"$u = <q>u<q> + [char]0x40 + <q>{host}<q>"),
        ("-join with a separator", f"$m = @(<q>u<q>, <q>{host}<q>) -join <q>@<q>"),
        ("-f template", f"$m = <q>{{0}}@{{1}}<q> -f <q>u<q>, <q>{host}<q>"),
        ("python join", f"m = <q>@<q>.join([<q>u<q>, <q>{host}<q>])"),
        ("python chr", f"m = <q>u<q> + chr(64) + <q>{host}<q>"),
        ("js fromCharCode", f"const m = <q>u<q> + String.fromCharCode(64) + <q>{host}<q>;"),
        ("js join", f"const m = [<q>u<q>, <q>{host}<q>].join(<q>@<q>);"),
        ("$([char]64) inside a string", f'$m = "u$([char]64){host}"'),
        ("Concat", f"$m = [string]::Concat(<q>u<q>, <q>@<q>, <q>{host}<q>)"),
        ("a denylisted name split", "$n = <q>Zork<q> + <q>quux<q>"),
    ]
    green = [  # normal code: no finding
        ("a plain sum", "$total = $a + 1"),
        ("joining words", "$s = @(<q>a<q>, <q>b<q>) -join <q>, <q>"),
        ("a path", "$p = <q>C:\\x<q> + <q>\\y.txt<q>"),
        ("an allowed address built", "$m = <q>noreply<q> + [char]64 + <q>example.com<q>"),
        ("a URL with no user info", f"$u = <q>https://<q> + <q>{host}/x<q>"),
        ("a blocked value in one part is the content check's job", "$m = <q>u@" + host + "<q> + <q>x<q>"),
        ("a format with no holes", "$s = <q>abc<q> -f 1"),
    ]
    words = ["Zorkquux"]
    bad = 0
    for name, code in red:
        got = check_line(code.replace("<q>", q), words)
        ok = bool(got)
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} red: {name}: {[k for k, _ in got]}")
    for name, code in green:
        got = check_line(code.replace("<q>", q), words)
        ok = not got
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} green: {name}: {[k for k, _ in got]}")
    print("BUILT STRINGS SELF-TEST " + ("FAIL" if bad else "PASS"))
    return 1 if bad else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--test" in argv:
        return self_test()
    root = pathlib.Path(argv[0] if argv else ".").resolve()
    findings = scan(root, cc.load_denylist())
    for f in findings:
        print("FAIL  " + f)
    print(f"built strings: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
