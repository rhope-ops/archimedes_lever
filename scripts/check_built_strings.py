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

import bisect
import contextlib
import io
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_content_scan as cc  # noqa: E402 - the content check's own finders, allow forms and masking

# The one fixed exclusion (the Administrator, 2026-12-17, option A): the content check's own self-test builds blocked
# shapes on purpose. An invented test value anywhere else goes whole on an exact allow line of .check.
EXCLUDED = ("scripts/check_content_test.py",)
CODE_SUFFIXES = (".ps1", ".psm1", ".psd1", ".py", ".js", ".mjs", ".ts", ".sh", ".bash", ".cs", ".vbs", ".bat", ".cmd",
                 ".html", ".htm")
STR = r"'(?:[^'\n]|'')*'|\"(?:[^\"\\\n]|\\.)*\""             # C, Python, JS: a backslash escapes
STR_PS = r"'(?:[^'\n]|'')*'|\"(?:[^\"`\n]|`.|\"\")*\""             # PowerShell: a backtick escapes, "" is a quote
PS_SUFFIXES = (".ps1", ".psm1", ".psd1", ".txt")                    # .txt: the paste files are PowerShell
NUM = r"(0x[0-9A-Fa-f]+|\d+)"
CHAR = (r"\[char\]\s*\(?\s*" + NUM + r"\s*\)?|\bchr\(\s*" + NUM + r"\s*\)|String\.fromCharCode\(\s*" + NUM + r"\s*\)")
PLUS = re.compile(r"\s*\+\s*")
USERINFO = re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^\s/@'\"]+@[^\s/'\"]+")
SUB_CHAR = re.compile(r"\$\(\s*\[char\]\s*\(?\s*" + NUM + r"\s*\)?\s*\)", re.I)
JOIN_PS = re.compile(r"-join\b", re.I)
JOIN_JS_END = re.compile(r"\]\s*\.join\(\s*", re.I)
CONCAT = re.compile(r"\[string\]::Concat\(|String\.Concat\(", re.I)
HOLE = re.compile(r"\{(\d*)(?::[^}]*)?\}|%[sd]")
RES = {}


def res(ps):
    """The string-dependent patterns for one quoting rule (ps: PowerShell), compiled once."""
    if ps not in RES:
        st = STR_PS if ps else STR
        RES[ps] = {"part": re.compile(r"(?P<s>" + st + r")|(?P<c>" + CHAR + r")", re.I),
                   "join_js": re.compile(r"\]\s*\.join\(\s*(" + st + r")?\s*\)", re.I),
                   "join_py": re.compile(r"(" + st + r")\s*\.join\(", re.I),
                   "format": re.compile(r"(" + st + r")\s*(?:-f\b|\.format\(|%\s*\(?)", re.I)}
    return RES[ps]


# A line up to this length uses the exact scan: "join_py" and "format" tried from each place on the line, so a string
# is found even after a stray quote. A longer line (a paste bundle line, 263 KB) uses the parts found once: that scan
# is O(N^2) there (47.8 s on one line, final review 2026-12-18).
EXACT_SCAN_MAX = 4000


# Read right after a string part (speed: a pattern that starts with a string would scan each string again from each
# place in it, O(N^2) on a long paste line; the parts are found once).
JOIN_PY_TAIL = re.compile(r"\s*\.join\(", re.I)
FORMAT_TAIL = re.compile(r"\s*(?:-f\b|\.format\(|%\s*\(?)", re.I)


class _Hit:
    """A string part followed by its tail (.join( or a format operator): start, end and group(1) as a match has."""

    def __init__(self, part, tail):
        self.part, self.tail = part, tail

    def start(self):
        return self.part.start()

    def end(self):
        return self.tail.end()

    def group(self, _n):
        return self.part.group()


def _tail_hits(line, parts, tail):
    """Each string part that the tail pattern follows, as a _Hit, in line order."""
    out = []
    for m in parts:
        if m.group("s"):
            t = tail.match(line, m.end())
            if t:
                out.append(_Hit(m, t))
    return out


def code_of(num):
    """The character of a char code; a code past the last Unicode character gives no character."""
    n = int(num, 16) if num.lower().startswith("0x") else int(num)
    return chr(n) if n <= 0x10FFFF else ""


def value(m):
    """The text of one part match: a quoted string without its quotes, or the character of a char code."""
    if m.group("s"):
        s = m.group("s")
        if s[0] == "'":
            return s[1:-1].replace("''", "'")
        body = SUB_CHAR.sub(lambda c: code_of(c.group(1)), s[1:-1])
        return re.sub(r"`(.)", r"\1", body.replace('""', '"')) if m.re.pattern.find("`") >= 0 else body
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


class _Parts(list):
    """The part matches of one line, in line order, with their start offsets for a binary search."""

    def __init__(self, matches):
        super().__init__(matches)
        self.starts = [m.start() for m in self]


def _between(parts, lo, hi):
    """The values of the parts that lie inside [lo, hi). Parts do not overlap, so the first one that ends past hi ends
    the list (a binary search finds the first one at or after lo)."""
    out = []
    for i in range(bisect.bisect_left(parts.starts, lo), len(parts)):
        if parts[i].end() > hi:
            break
        out.append(value(parts[i]))
    return out


def _last_char(line, pos):
    """The last character before pos that is not white space ("" when there is none); reads back from pos only."""
    i = pos - 1
    while i >= 0 and line[i].isspace():
        i -= 1
    return line[i] if i >= 0 else ""


def _ps_joins(line, parts):
    """Each -join on the line: binary (list -join sep), its list after the one before; unary (-join list)."""
    hits = list(JOIN_PS.finditer(line))
    for i, j in enumerate(hits):
        lo = hits[i - 1].end() if i else 0
        hi = hits[i + 1].start() if i + 1 < len(hits) else len(line)
        lst = _between(parts, lo, j.start())
        if not lst or _last_char(line, j.start()) in ("=", ";", "(") or line[lo:j.start()].strip(" \t=;$") == "":
            yield "".join(_between(parts, j.end(), hi)), _between(parts, j.end(), hi)   # unary: -join (a, b)
            continue
        k = bisect.bisect_left(parts.starts, j.end())
        nxt = [parts[k]] if k < len(parts) and parts[k].start() < hi else []
        sep = value(nxt[0]) if nxt and not line[j.end():nxt[0].start()].strip() else ""
        yield sep.join(lst), lst


def _joins(line, parts, ps):
    """Yield (built, parts) for each list joined with -join, .join( or Concat(, and each template filled by
    -f/.format/%. Each form is read at each place on the line; a list ends where the next one of its form starts."""
    r = res(ps)
    yield from _ps_joins(line, parts)
    exact = len(line) <= EXACT_SCAN_MAX
    for rx, before in (("join_py", False), (r["join_js"], True), (CONCAT, False)):
        if rx == "join_py":
            hits = list(r["join_py"].finditer(line)) if exact else _tail_hits(line, parts, JOIN_PY_TAIL)
        else:
            hits = list(rx.finditer(line))
        for i, j in enumerate(hits):
            if before:
                lo = hits[i - 1].end() if i else 0
                lst = _between(parts, lo, j.start())
                sep = value(r["part"].match(j.group(1))) if j.group(1) else ","
            else:
                hi = hits[i + 1].start() if i + 1 < len(hits) else len(line)
                lst = _between(parts, j.end(), hi)
                sep = value(r["part"].match(j.group(1))) if rx == "join_py" else ""
            yield sep.join(lst), lst
    hits = list(r["format"].finditer(line)) if exact else _tail_hits(line, parts, FORMAT_TAIL)
    for i, f in enumerate(hits):
        hi = hits[i + 1].start() if i + 1 < len(hits) else len(line)
        template, args = value(r["part"].match(f.group(1))), _between(parts, f.end(), hi)
        if HOLE.search(template) and args:
            yield fill(template, args), [template, *args]


def builds(line, ps=False):
    """Yield (built value, [its parts]) for each way the line builds a string from parts."""
    parts = _Parts(res(ps)["part"].finditer(line))
    yield from _plus_runs(line, parts)
    yield from (b for b in _joins(line, parts, ps) if b[1])


def kinds_in(text, words):
    """The (kind, matched text) pairs that the content check (and the URL user-info rule) finds in a text, one per
    place (a name found twice gives two pairs)."""
    out = []
    for kind, finder in (("email", cc.find_email), ("secret", cc.find_secret), ("phone", cc.find_phone)):
        out += [(kind, f[2]) for f in finder(text)]
    out += [("userinfo", m.group()) for m in USERINFO.finditer(text)]
    for w in words:
        if w:
            out += [("name", m.group()) for m in
                    re.finditer(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", text, re.I)]
    return out


def check_line(line, words, ps=False):
    """The findings (kind, text) of one line: a value in a built string that no single part holds. Each value a part
    holds covers one value of its kind in the built string that holds it or that it holds (a part "u@h" covers "u@hx")."""
    found = []
    for built, parts in builds(line, ps):
        have = [hit for p in parts for hit in kinds_in(p, words)]
        for kind, text in kinds_in(built, words):
            cover = next((h for h in have if h[0] == kind and (h[1] in text or text in h[1])), None)
            if cover:
                have.remove(cover)
            elif (kind, text) not in found:
                found.append((kind, text))
    return found


def may_build(line):
    """False when the line has no way to build a string (in any case: PowerShell's -F is -f)."""
    low = line.lower()
    return any(t in low for t in ("+", "join", "concat", "%", "-f", ".format", "$("))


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
        ps = rel.lower().endswith(PS_SUFFIXES)
        for n, line in enumerate(text.splitlines(), 1):
            if not may_build(line):
                continue  # speed: no way to build a string on this line
            for kind, text_ in check_line(line, words, ps):
                if text_ in allow:
                    continue
                findings.append(f"BUILT {rel}:{n}: a string built from parts gives {kind} ({cc.mask(kind, text_)})")
    return findings


def command_codes(host):
    """Run the whole command on a built value, then again with that value allowed in .check.

    Args:
        host: the host of the invented value.

    Returns:
        The two exit codes.
    """
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        subprocess.run(["git", "init", "-q", d], check=True)
        (root / "a.ps1").write_text(f"$m = 'u' + [char]64 + '{host}'\n", encoding="utf-8")
        subprocess.run(["git", "-C", d, "add", "-A"], check=True)
        with contextlib.redirect_stdout(io.StringIO()):
            codes = [main([d])]
            (root / ".check").write_text("u" + chr(64) + host + "\n", encoding="utf-8")
            codes.append(main([d]))
    return codes


def clear_git_env():
    """Clear the Git variables that a hook sets: with them "git init" and "git commit" of the self-test write to the real repo."""
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)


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
        ("a second name built after one whole", "$n = <q>Zorkquux, <q> + <q>Zork<q> + <q>quux<q>"),
        ("PowerShell string that ends in a backslash", f'$p = "C:\\t\\" + "u" + [char]64 + "{host}"', True),
        ("the second -join of a line", f"$a = @(<q>x<q>) -join <q>,<q>; $m = @(<q>u<q>, <q>{host}<q>) -join <q>@<q>"),
        ("unary -join", f"$m = -join (<q>u<q>, [char]64, <q>{host}<q>)"),
        ("the second -f of a line", f"$a = <q>{{0}}<q> -f <q>x<q>; $m = <q>{{0}}@{{1}}<q> -f <q>u<q>, <q>{host}<q>"),
    ]
    green = [  # normal code: no finding
        ("a plain sum", "$total = $a + 1"),
        ("joining words", "$s = @(<q>a<q>, <q>b<q>) -join <q>, <q>"),
        ("a path", "$p = <q>C:\\x<q> + <q>\\y.txt<q>"),
        ("an allowed address built", "$m = <q>noreply<q> + [char]64 + <q>example.com<q>"),
        ("a URL with no user info", f"$u = <q>https://<q> + <q>{host}/x<q>"),
        ("a value whole in one part is the content check's job", "$n = <q>Zorkquux<q> + <q>x<q>"),
        ("a format with no holes", "$s = <q>abc<q> -f 1"),
        ("a char code past Unicode", "$c = <q>a<q> + [char]99999999"),
    ]
    words = ["Zorkquux"]
    bad = 0
    for name, code, *ps in red:
        got = check_line(code.replace("<q>", q), words, bool(ps))
        ok = bool(got)
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} red: {name}: {[k for k, _ in got]}")
    for name, code in green:
        got = check_line(code.replace("<q>", q), words)
        ok = not got
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} green: {name}: {[k for k, _ in got]}")
    # Speed (final review, 2026-12-18: 47.8 s on a 263 KB paste line): a long line of strings, joins and formats is linear.
    import time
    long_line = "$a = " + " + ".join(f"<q>s{i}<q>.join(<q>x<q>) -f <q>{{0}}<q> -join <q>,<q>" for i in range(6000)).replace("<q>", q)
    t0 = time.process_time()   # CPU time: other programs on a busy machine do not count
    check_line(long_line, words, True)
    took = time.process_time() - t0
    ok = took < 10  # under parallel load in check.sh it took 3.4 s (alone 0.3-1.8 s); the old O(N^2) code: 18.3 s here
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} speed: a {len(long_line) // 1000} KB line of 24,000 strings takes {took:.1f} s of CPU time (limit 10 s)")
    codes = command_codes(host)
    bad += (ok := codes == [1, 0]) is False
    print(f"{'ok  ' if ok else 'FAIL'} the command: exit 1 for a built value, exit 0 when .check allows it: {codes}")
    ok = may_build("$m = '{0}' -F 'x'")
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} red: an uppercase -F is read")
    print("BUILT STRINGS SELF-TEST " + ("FAIL" if bad else "PASS"))
    return 1 if bad else 0


def main(argv=None):
    """Run the self-test (--test) or scan one repo for built strings.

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
    findings = scan(root, cc.load_denylist())
    for f in findings:
        print("FAIL  " + f)
    print(f"built strings: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
