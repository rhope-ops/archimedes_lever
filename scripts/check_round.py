#!/usr/bin/env python3
"""Check the current round of go.md against the round standard (.claude/skills/round/SKILL.md "Round standard").

Usage:
    python3 scripts/check_round.py [FOLDER]   # check a repo (scripts/check.sh "round"); default: this repo
    python3 scripts/check_round.py --changed FILE [FOLDER]   # the same, only when the paths in FILE touch the round
    python3 scripts/check_round.py --test     # self-test; prints ROUND TEST PASS

Inputs: go.md of the repo, and the slots of `.claude/skills/round/PROJECT.md` (a Markdown table `| Slot | Value |`):
`Round sources` (backtick globs of the files that hold the screen lines; default: the `Paste path` slot), `Progress calls`
(backtick words of the calls that only draw a progress bar; default `Write-Progress`) and `Quote skip` (one backtick
regex of quoted words that are not screen text). With no go.md it prints a SKIP line and exits 0.
The current round text is go.md from the start to the second `## Round` heading. Fenced blocks are not checked, except
the first fenced block after a heading that names "Results block": that is the results template.
docs/ROUND.md (optional; the Administrator, 2026-12-22): the parts of the round that only a maintainer reads (goal, test table, results
template). When it exists, both files are one round: each check below reads both, and a part can be in either file. Its first
`## Round` heading has the number of go.md. It has the same `Updated:` line. Each `Size:` line and results template that both
files have is equal. The numbered steps stay in go.md.
Checks (the Administrator's round standard, 2026-12-18):
  (a) each backtick quote is in the source files (`...` matches any text); keys, typed answers, hex build IDs, file
      names, Windows paths and URLs are skipped;
  (b) no "watch for", no "progress bar"; no quote equals or starts with the first string of a progress call; no
      "if ... shows" pass value unless its row says "observe only";
  (c) a `Goal:` line, a "What changed since the last round" line and a test table (header with "Finding" and "Pass
      value"); each row has a pass value; each tested row names 1 or more result keys (backtick quotes in the pass value
      cell), and each key starts a line (before `:` or `=`) of the results template; a "not tested this round: reason"
      row needs no key;
  (d) no angle-bracket placeholder outside the results template and outside backtick quotes;
  (e) a line `Size: N minutes, M steps` with N <= 30, M <= 40, and M = the count of numbered list lines.
Outputs: one line per finding as `file:line: text`, then `ROUND PASS` (exit 0) or `ROUND FAIL: <n> findings` (exit 1).
Prevents: ion Round 6 (2026-12-18): a step waited on the progress-bar text `Done:`, and go.md quoted lines that the
script does not print; a round with no pass values, no results block or no size limit.
Network: none.
Writes: nothing (the self-test: temporary folders).
Credentials: none.
"""
import argparse
import contextlib
import io
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_instructions import fence_marks  # noqa: E402 - the one reader of fenced code blocks

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROJECT = ".claude/skills/round/PROJECT.md"
GO, NOTES = "go.md", "docs/ROUND.md"
MAX_MINUTES = 30
MAX_STEPS = 40
ROUND_HEAD = re.compile(r"^## Round\b")
ROUND_NUMBER = re.compile(r"^## Round\s+R?0*(\d+)\b")
QUOTE = re.compile(r"`([^`\n]+)`")
# Keys, typed answers and build IDs: not screen text.
SKIP = re.compile(
    r"^(?:(?:Ctrl|Alt|Shift|Win)\+\S+|F\d{1,2}|Enter|Esc|Tab|Space|Backspace|[A-Za-z0-9]|yes|no|none|n/a|yes/no|PS|"
    r"<\.\.\.>|[0-9a-f]{7,40})$",
    re.IGNORECASE,
)
FILE_NAME = re.compile(r"\.[A-Za-z0-9]{1,5}$")
TYPED = re.compile(r"\btype\s*$", re.IGNORECASE)  # "type `X`": the person types X, the app does not show it
WATCH = re.compile(r"\bwatch(?:ing)? for\b", re.IGNORECASE)
BAR = re.compile(r"\bprogress[- ]bar", re.IGNORECASE)
IF_SHOWS = re.compile(r"\bif\b.*\bshows?\b", re.IGNORECASE)
GOAL = re.compile(r"^\s*(?:\*\*)?Goal(?::\*\*|\*\*:|:)\s*\S")
CHANGED = re.compile(r"what changed since the last round", re.IGNORECASE)
SIZE = re.compile(r"^\s*(?:\*\*)?Size(?::\*\*|\*\*:|:)\s*(\d+)\s*minutes?\s*,\s*(\d+)\s*steps?\b", re.IGNORECASE)
STEP = re.compile(r"^\s*\d+\.\s")
ANGLE = re.compile(r"<([A-Za-z!/][^<>\n]*)>")
HTML_TAGS = {"br", "details", "summary", "kbd", "sub", "sup", "b", "i", "em", "strong", "p", "div", "span", "code",
             "pre", "img", "a", "ul", "ol", "li", "table", "tr", "td", "th", "hr"}
NOT_TESTED = re.compile(r"not tested this round:\s*([^|]*)", re.IGNORECASE)
# The one go.md header line. With --changed it is a finding when go.md changed; else a warning (kit 3.0.0).
UPDATED_HEADER = re.compile(
    r"^\s*(?:\*\*)?Updated(?::\*\*|\*\*:|:)\s*\d{4}-\d{2}-\d{2}\s*"
    r"\(Round\s+R\d+,\s*Anax\s+engine-v\d+,\s*kit\s+\d+\.\d+\.\d+,\s*build\s+[0-9A-Za-z_-]+\)\.(?:\*\*)?\s*$"
)
UPDATED_HEADER_HINT = "Updated: YYYY-MM-DD (Round R<N>, Anax engine-v<N>, kit <X.Y.Z>, build <id>)."


def slots(root):
    """Return {slot name (lower case): value} from the round PROJECT.md table, or {} when the file is missing.

    Args:
        root: the repo folder.

    Returns:
        {slot name (lower case): value} from the round PROJECT.md table, or {} when the file is missing.
    """
    path = root / PROJECT
    if not path.is_file():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and len(cells) >= 2:
            out[cells[0].lower()] = "|".join(cells[1:])
    return out


def ticks(text):
    """Return the backtick-quoted parts of text.

    Args:
        text: the text to read.

    Returns:
        the backtick-quoted parts of text.
    """
    return QUOTE.findall(text or "")


def source_text(root, globs):
    """Return (text of every file that a glob names, the globs that matched no file).

    Args:
        root: the repo folder.
        globs: repo-relative glob patterns.

    Returns:
        (text of every file that a glob names, the globs that matched no file).
    """
    parts, empty = [], []
    for g in globs:
        files = sorted(p for p in root.glob(g) if p.is_file())
        if not files:
            empty.append(g)
        parts += [p.read_text(encoding="utf-8", errors="replace") for p in files]
    return "\n".join(parts), empty


def progress_calls(src, calls):
    """Split src into (text without progress calls, [progress call text]); a call ends at a line without a final backtick.

    Args:
        src: the round source text.
        calls: the names of the progress calls.

    Returns:
        (the source text without progress calls, [the text of each progress call]).
    """
    keep, bars, lines, i = [], [], src.splitlines(), 0
    pattern = re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(c) for c in calls) + r")\b")
    while i < len(lines):
        if not pattern.search(lines[i]):
            keep.append(lines[i])
            i += 1
            continue
        call = [lines[i]]
        while call[-1].rstrip().endswith("`") and i + 1 < len(lines):
            i += 1
            call.append(lines[i])
        bars.append("\n".join(call))
        i += 1
    return "\n".join(keep), bars


def progress_texts(bars):
    """Return {fixed text: prefix} for each string of each progress call (-Activity, -Status, -CurrentOperation, ...).

    A string is cut before its first `$` or `{`. prefix is True when it was cut there or ends with `:` (a label such as
    `Done:`): a quote that starts with it is progress-bar text. Else only an equal quote is (an activity title such as
    `Scan` is not the prompt `Scan now?`).

    Args:
        bars: the text of each progress call.

    Returns:
        {fixed text: prefix} for each string of each progress call (-Activity, -Status, -CurrentOperation, ...).
    """
    out = {}
    for call in bars:
        for m in re.finditer(r"(['\"])(.*?)\1", call):
            parts = re.split(r"[${]", m.group(2), maxsplit=1)
            text = parts[0].strip()
            if len(text) >= 3:
                out[text] = out.get(text, False) or len(parts) > 1 or text.endswith(":")
    return out


def in_source(quote, src):
    """True when quote is in src; `...` and the site placeholder `<site>` in the quote match any text between its parts.

    Args:
        quote: the quoted go.md text.
        src: the round source text.

    Returns:
        True or False.
    """
    at = 0
    parts = [p for p in re.split(r"\.\.\.|<site>", quote) if p]
    if not parts:
        return False  # a quote with no fixed text proves nothing
    for part in parts:
        i = src.find(part, at)
        if i < 0:
            return False
        at = i + len(part)
    return True


def round_lines(text):
    """Return [(line number, line, kind)] of the current round text; kind is "text", "fence" or "template".

    Args:
        text: the text to read.

    Returns:
        [(line number, line, kind)] of the current round text; kind is "text", "fence" or "template".
    """
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if ROUND_HEAD.match(line)]
    end = heads[1] if len(heads) > 1 else len(lines)
    out, fence, results_head, template_done = [], False, False, False
    for i, (line, mark) in enumerate(zip(lines[:end], fence_marks(lines[:end]), strict=True)):
        if mark == "mark":
            if not fence and results_head and not template_done:
                fence = "template"
            elif fence == "template":
                template_done = True
                fence = False
            else:
                fence = False if fence else "fence"
            out.append((i + 1, line, "fence"))
            continue
        if not fence and line.startswith("#"):
            results_head = "results block" in line.lower()
        out.append((i + 1, line, fence or "text"))
    return out, bool(heads)


def table_rows(rows):
    """Yield (line number, cells, pass index) for each body row of the test table(s) in rows [(n, line)].

    Args:
        rows: the (line number, line) pairs of the current round text.
    """
    i = 0
    while i < len(rows):
        n, line = rows[i]
        low = line.lower()
        if line.lstrip().startswith("|") and "finding" in low and "pass value" in low:
            head = [c.strip().lower() for c in line.strip().strip("|").split("|")]
            col = next(k for k, c in enumerate(head) if "pass value" in c)
            i += 2  # the header and the separator line
            while i < len(rows) and rows[i][1].lstrip().startswith("|"):
                yield rows[i][0], [c.strip() for c in rows[i][1].strip().strip("|").split("|")], col
                i += 1
            continue
        i += 1


def _sources(root, conf, bad):
    """Return the text of the round source files (the slots), reporting a missing slot or an empty glob.

    Args:
        root: the repo folder.
        conf: the PROJECT.md slots (slots()).
        bad: the function that adds a finding (line number, text).

    Returns:
        the text of the round source files (the slots), reporting a missing slot or an empty glob.
    """
    globs = ticks(conf.get("round sources")) or ticks(conf.get("paste path"))
    if not globs:
        bad(1, f"no source files: set the `Round sources` (or `Paste path`) slot in {PROJECT}")
        return ""
    src, empty = source_text(root, globs)
    for g in empty:
        bad(1, f"the source glob `{g}` of {PROJECT} matches no file")
    return src


def _skip_quote(q, extra_skip):
    """True when a quote is not screen text: a key, a typed answer, a build ID, a file name, a path or a URL.

    Args:
        q: the quoted text.
        extra_skip: the compiled `Quote skip` regex, or None.

    Returns:
        True or False.
    """
    if SKIP.match(q) or (extra_skip and extra_skip.search(q)):
        return True
    return "\\" in q or q.startswith(("http://", "https://")) or bool(FILE_NAME.search(q) and " " not in q)


def _quote_findings(n, line, src, bar_texts, extra_skip, bad):
    """(a) and (b): each quote of one line is in the sources and is not progress-bar text; typed text is skipped.

    Args:
        n: the go.md line number.
        line: the go.md line.
        src: the round source text.
        bar_texts: the progress-bar texts (progress_texts()).
        extra_skip: the compiled `Quote skip` regex, or None.
        bad: the function that adds a finding (line number, text).
    """
    for m in QUOTE.finditer(line):
        q = m.group(1)
        if _skip_quote(q, extra_skip) or TYPED.search(line[:m.start()]):
            continue
        hit = next((b for b, pre in bar_texts.items() if q.strip() == b or (pre and q.strip().startswith(b))), None)
        if hit:
            bad(n, f"`{q}` is progress-bar text (`{hit}`): end the wait on a printed line or a clock time")
        elif src and not in_source(q, src):
            bad(n, f"`{q}` is not in the round sources: add the line to the app in this PR, or fix the quote")


def _word_findings(n, line, bad):
    """(b) and (d): no "watch for", no "progress bar", no angle-bracket placeholder outside backtick quotes.

    Args:
        n: the go.md line number.
        line: the go.md line.
        bad: the function that adds a finding (line number, text).
    """
    if WATCH.search(line):
        bad(n, "\"watch for\": end the wait on a printed line or a clock time")
    if BAR.search(line):
        bad(n, "\"progress bar\": a step never reads the progress bar")
    for m in ANGLE.finditer(QUOTE.sub("", line)):
        inner = m.group(1).strip()
        if inner.startswith(("http://", "https://", "mailto:", "!--")):
            continue
        tag = re.match(r"/?([A-Za-z]+)(?:\s|/|$)", inner)
        if (tag and tag.group(1).lower() in HTML_TAGS) or inner == "site":
            continue
        bad(n, f"placeholder `<{inner}>`: write a fixed text (a site stays the invented `<site>`, AGENTS.md hard rule 4)")


def _table_findings(text, template, bad):
    """(c): the charter lines, the test table, a pass value in each row and each result key in the results block.

    Args:
        text: the text to read.
        template: the lines of the results template.
        bad: the function that adds a finding (line number, text).
    """
    if not any(GOAL.match(line) for _, line in text):
        bad(1, "no `Goal:` line (the charter starts with the goal in 1 sentence)")
    if not any(CHANGED.search(line) for _, line in text):
        bad(1, "no \"What changed since the last round\" line")
    rows = list(table_rows(text))
    if not rows:
        bad(1, "no test table (a header with \"Finding\" and \"Pass value\")")
    elif not template:
        bad(1, "no results template (a fenced block after a heading that names \"Results block\")")
    keys = {m.group(1).strip() for m in (re.match(r"^\s*([^:=]+?)\s*[:=]", t) for t in template) if m}
    for n, cells, col in rows:
        row = " | ".join(cells)
        cell = cells[col] if col < len(cells) else ""
        observe = "observe only" in row.lower()
        nt = NOT_TESTED.search(row)
        if nt:
            if not nt.group(1).strip():
                bad(n, "\"not tested this round:\" needs a reason")
        elif not cell:
            bad(n, "the row has no pass value")
        else:
            if IF_SHOWS.search(cell) and not observe:
                bad(n, "an \"if it shows\" pass value proves nothing: give a value, or mark the row \"observe only\"")
            if not ticks(cell) and not observe:
                bad(n, "the pass value names no result key (a backtick quote of a results-block line)")
            for k in ticks(cell) if template else []:
                if k.strip() not in keys:
                    bad(n, f"result key `{k}` is not a line of the results block")


def _size_findings(text, bad):
    """(e): the size line, its limits and its step count.

    Args:
        text: the text to read.
        bad: the function that adds a finding (line number, text).
    """
    steps = sum(1 for _, line in text if STEP.match(line))
    size = next(((n, m) for n, line in text if (m := SIZE.match(line))), None)
    if size is None:
        bad(1, f"no size line `Size: N minutes, M steps` (N <= {MAX_MINUTES}, M <= {MAX_STEPS})")
        return
    n, m = size
    minutes, count = int(m.group(1)), int(m.group(2))
    if minutes > MAX_MINUTES:
        bad(n, f"{minutes} minutes: a round takes at most {MAX_MINUTES} minutes of the Administrator's attention")
    if count > MAX_STEPS:
        bad(n, f"{count} steps: a round has at most {MAX_STEPS} steps")
    if count != steps:
        bad(n, f"the size line says {count} steps, the round has {steps} numbered steps")


def _template(lines):
    """Return the lines of the results template.

    Args:
        lines: the (place, line, kind) items of one file.

    Returns:
        The lines of the results template of that file; empty when it has none.
    """
    return [line for _, line, kind in lines if kind == "template"]


def _same_round(go, notes, bad):
    """docs/ROUND.md is about the same round as go.md, and the two do not contradict each other.

    Args:
        go: the (place, line, kind) items of go.md.
        notes: the same of docs/ROUND.md.
        bad: the function that adds a finding (place, text).
    """
    def first(lines, pattern):
        """The first text line that matches pattern: (place, line), or (None, None)."""
        return next(((at, line) for at, line, kind in lines if kind == "text" and pattern.match(line)), (None, None))
    for lines in (go, notes):
        for at, line, kind in lines:
            if kind == "text" and ROUND_HEAD.match(line) and not ROUND_NUMBER.match(line):
                bad(at, f"the round heading has no number, so {GO} and {NOTES} cannot be compared")
    mine, other = first(go, ROUND_NUMBER), first(notes, ROUND_NUMBER)
    if mine[1] and other[1] and ROUND_NUMBER.match(mine[1]).group(1) != ROUND_NUMBER.match(other[1]).group(1):
        bad(other[0], f"another round than {GO}: move the parts of the old round out of {NOTES}")
    stamp = re.compile(r"^\s*(?:\*\*)?Updated\b")
    mine, other = first(go, stamp), first(notes, stamp)
    if (mine[1] or "").strip() != (other[1] or "").strip():
        bad(other[0] or (NOTES, 1), f"the `Updated:` line (date, round, build) is not the one of {GO}")
    mine, other = first(go, SIZE), first(notes, SIZE)
    if other[1] and (not mine[1] or SIZE.match(mine[1]).groups() != SIZE.match(other[1]).groups()):
        bad(other[0], f"the size line is not the one of {GO}")
    if _template(go) and _template(notes) and _template(go) != _template(notes):
        bad((NOTES, 1), f"the results template is not the one of {GO}: keep it in one file")
    for at, line, kind in notes:
        if kind == "text" and STEP.match(line):
            bad(at, f"a numbered step: the steps stay in {GO}, where the size line counts them")


def check(root):
    """Return (go.md exists, [finding lines]).

    Args:
        root: the repo folder.

    Returns:
        (go.md exists, [finding lines]).
    """
    if not (root / GO).is_file():
        return False, []
    findings = []

    def bad(at, msg):
        """Add one finding: at is (file, line), or 1 for a part that the whole round misses; msg is the text."""
        name, n = at if isinstance(at, tuple) else (GO, at)
        findings.append(f"{name}:{n}: {msg}")

    parts = {}
    for name in (GO, NOTES):
        if (root / name).is_file():
            lines, has_round = round_lines((root / name).read_text(encoding="utf-8"))
            if not has_round:
                bad((name, 1), "no `## Round` heading: the current round starts at the first `## Round` heading")
            parts[name] = [((name, n), line, kind) for n, line, kind in lines]
    if NOTES in parts:
        _same_round(parts[GO], parts[NOTES], bad)
    conf = slots(root)
    src = _sources(root, conf, bad)
    src, bars = progress_calls(src, ticks(conf.get("progress calls")) or ["Write-Progress"])
    bar_texts = progress_texts(bars)
    extra = ticks(conf.get("quote skip"))
    extra_skip = re.compile(extra[0]) if extra else None
    text = [(at, line) for lines in parts.values() for at, line, kind in lines if kind == "text"]
    template = next((t for t in map(_template, parts.values()) if t), [])
    for at, line in text:
        _quote_findings(at, line, src, bar_texts, extra_skip, bad)
        _word_findings(at, line, bad)
    _table_findings(text, template, bad)
    _size_findings([(at, line) for at, line in text if at[0] == GO], bad)
    return True, findings


def header_findings(root):
    """Return the finding for a go.md without the one header line (UPDATED_HEADER).

    Args:
        root: the repo folder.

    Returns:
        A list of one line (empty when go.md is missing or matches UPDATED_HEADER).
    """
    go = root / "go.md"
    if not go.is_file():
        return []
    lines, _ = round_lines(go.read_text(encoding="utf-8"))
    text = [line for _, line, kind in lines if kind == "text"]
    if any(UPDATED_HEADER.match(line) for line in text):
        return []
    return [f"go.md:1: header: expected '{UPDATED_HEADER_HINT}'"]


GOOD_GO = """# Kestrel: test round

## Round 3: resume and labels

Goal: prove that a stopped scan resumes in 5 minutes or less.

**Size:** 20 minutes, 4 steps

**What changed since the last round:** the resume line `Resumed after: ... s` now shows at the end of a resume.

| Finding | Fix | How round mode proves it | Pass value |
|---|---|---|---|
| Resume slow (Round 2) | cache the list | stops at 2 min, resumes | `RESUME_S` <= 300 |
| Labels missing | read the file label | label on, then off | `LABELS_FOUND` >= 1 |
| PDF time | none yet | not tested this round: needs a PDF site | - |

### Part A

1. Press `F5`. At `Start round mode? [Y/n]`, press `Enter`. Sign in with your CAC.
2. Wait until `Round mode done.` shows. You do not need to stay at the window.
3. Copy the results block. See <https://usaf.dps.mil/sites/example>.
4. Replace each `<...>` in the e-mail with the value.

### Results block

```text
RESUME_S: <seconds>
LABELS_FOUND: <count>
```

## Round 2: old

Wait for the progress bar. `Invented old line`
"""
GOOD_SRC = """function Start-Round {
    $a = Read-Host 'Start round mode? [Y/n]'
    Write-Progress -Activity "Done: $n of $total"
    Write-Host "Resumed after: $s s"
    Write-Host "Round mode done."
    Write-Host "RESUME_S: $r"
    Write-Host "LABELS_FOUND: $l"
}
"""
GOOD_PROJECT = """| Slot | Value |
|---|---|
| Paste path | `paste/Kestrel.txt` |
| Round sources | `src/*.psm1` |
"""


def _repo(tmp, name, go, project=GOOD_PROJECT, src=GOOD_SRC):
    """Write a test repo under tmp and return its path.

    Args:
        tmp: the temporary folder.
        name: the folder name of the test repo.
        go: the go.md text, or None for no go.md.
        project: the PROJECT.md text, or None for no file.
        src: the round source text.

    Returns:
        the path of the test repo.
    """
    root = pathlib.Path(tmp) / name
    (root / "src").mkdir(parents=True)
    (root / ".claude/skills/round").mkdir(parents=True)
    if go is not None:
        (root / "go.md").write_text(go, encoding="utf-8")
    if project is not None:
        (root / PROJECT).write_text(project, encoding="utf-8")
    (root / "src/Round.psm1").write_text(src, encoding="utf-8")
    return root


def _cases():
    """Return the fixture cases: (name, go.md, expected finding text or None for PASS, PROJECT.md, source).

    Returns:
        the fixture cases: (name, go.md, expected finding text or None for PASS, PROJECT.md, source).
    """
    banner = GOOD_SRC.replace('Write-Host "Round mode done."', 'Write-Host "Round mode done."\n    Write-Host "Done: saved"')
    return [
        # name, go.md, expected finding text (None: PASS), PROJECT.md, source
        ("good", GOOD_GO, None, GOOD_PROJECT, GOOD_SRC),
        ("progress-bar Done wait", GOOD_GO.replace("`Round mode done.`", "`Done:`"), "progress-bar text", GOOD_PROJECT,
         banner),
        ("invented screen line", GOOD_GO.replace("`Round mode done.`", "`Resume OK: 37 files`"),
         "is not in the round sources", GOOD_PROJECT, GOOD_SRC),
        ("watch for", GOOD_GO.replace("You do not need to stay at the window.", "Watch for the end."), "watch for",
         GOOD_PROJECT, GOOD_SRC),
        ("progress bar word", GOOD_GO.replace("Sign in with your CAC.", "Look at the progress bar."),
         "progress bar", GOOD_PROJECT, GOOD_SRC),
        ("if it shows", GOOD_GO.replace("`LABELS_FOUND` >= 1", "`LABELS_FOUND` if it shows"), "if it shows",
         GOOD_PROJECT, GOOD_SRC),
        ("no test table", GOOD_GO.replace("| Pass value |", "| Value |"), "no test table", GOOD_PROJECT, GOOD_SRC),
        ("empty pass value", GOOD_GO.replace("| `LABELS_FOUND` >= 1 |", "|  |"), "no pass value", GOOD_PROJECT,
         GOOD_SRC),
        ("key not in results", GOOD_GO.replace("LABELS_FOUND: <count>\n", ""), "is not a line of the results block",
         GOOD_PROJECT, GOOD_SRC),
        ("not tested no reason", GOOD_GO.replace("not tested this round: needs a PDF site", "not tested this round:"),
         "needs a reason", GOOD_PROJECT, GOOD_SRC),
        ("placeholder", GOOD_GO.replace("Sign in with your CAC.", "Check <file count> files."), "placeholder", GOOD_PROJECT,
         GOOD_SRC),
        ("too long", GOOD_GO.replace("20 minutes, 4 steps", "45 minutes, 4 steps"), "45 minutes", GOOD_PROJECT,
         GOOD_SRC),
        ("step count", GOOD_GO.replace("20 minutes, 4 steps", "20 minutes, 3 steps"), "the round has 4", GOOD_PROJECT,
         GOOD_SRC),
        ("no size line", GOOD_GO.replace("**Size:** 20 minutes, 4 steps", ""), "no size line", GOOD_PROJECT,
         GOOD_SRC),
        ("no goal", GOOD_GO.replace("Goal: prove", "Aim: prove"), "no `Goal:` line", GOOD_PROJECT, GOOD_SRC),
        ("no sources slot", GOOD_GO, "no source files", "| Slot | Value |\n|---|---|\n", GOOD_SRC),
        ("paste path default", GOOD_GO, "matches no file", "| Paste path | `paste/Kestrel.txt` |\n", GOOD_SRC),
        ("wrapper progress call", GOOD_GO.replace("`Round mode done.`", "`Scanning files`"), "progress-bar text",
         GOOD_PROJECT + "| Progress calls | `Write-ScanBar` |\n",
         GOOD_SRC + "Write-ScanBar 1 'Scanning files'\nWrite-Host 'Scanning files now'\n"),
        ("Write-Progress -Status Done wait", GOOD_GO.replace("`Round mode done.`", "`Done:`"), "progress-bar text",
         GOOD_PROJECT, GOOD_SRC + 'Write-Progress -Activity "Scan" `\n  -Status "Done: $n of $t"\nWrite-Host "Done: saved"\n'),
        ("comparison is not a placeholder", GOOD_GO.replace("`LABELS_FOUND` >= 1", "`LABELS_FOUND` >= 1 and < 9"), None,
         GOOD_PROJECT, GOOD_SRC),
        ("site placeholder and typed text", GOOD_GO.replace("Sign in with your CAC.",
                                                            "Open <site>, open `https://usaf.dps.mil/sites/<site>`, "
                                                            "type `Kestrel Round 3 PASSED`."), None, GOOD_PROJECT, GOOD_SRC),
        ("placeholder quote", GOOD_GO.replace("`Round mode done.`", "`Round <x> done.`"), "is not in the round sources",
         GOOD_PROJECT, GOOD_SRC),
        ("activity title is not the prompt", GOOD_GO, None, GOOD_PROJECT,
         GOOD_SRC + "Write-Progress -Id 1 -Activity 'Start round' -Completed\n"),
    ]


HEADER = "Updated: 2026-12-20 (Round R3, Anax engine-v90, kit 2.4.0, build abcd1234)."


def _two_files():
    """Return the cases of a round in two files: (name, go.md, docs/ROUND.md, expected finding text or None for PASS).

    Returns:
        The cases.
    """
    go = GOOD_GO.replace("Goal:", HEADER + "\n\nGoal:")
    cut = [go.index("Goal:"), go.index("**Size:**"), go.index("**What"), go.index("### Part A"), go.index("### Results"), go.index("## Round 2")]
    steps = go[:cut[0]] + go[cut[1]:cut[2]] + go[cut[3]:cut[4]] + go[cut[5]:]
    notes = "# Kestrel: notes\n\n## Round 3\n\n" + HEADER + "\n\n" + go[cut[0]:cut[1]] + go[cut[2]:cut[3]] + go[cut[4]:cut[5]]
    old = notes + "## Round 2: old\n\nLook at the progress bar.\n"
    return [
        ("the maintainer parts in docs/ROUND.md", steps, notes, None),
        ("an old round in docs/ROUND.md is not read", steps, old, None),
        ("the same go.md without docs/ROUND.md", steps, None, "no test table"),
        ("a part that is in neither file", steps, notes.replace("Goal:", "Aim:"), "no `Goal:` line"),
        ("no results template in both", steps, notes.replace("### Results block", "### Other"), "no results template"),
        ("a missing key in docs/ROUND.md", steps, notes.replace("LABELS_FOUND: <count>\n", ""), "docs/ROUND.md:14: result key"),
        ("an empty pass value in docs/ROUND.md", steps, notes.replace("| `LABELS_FOUND` >= 1 |", "|  |"), "no pass value"),
        ("a wrong quote in docs/ROUND.md", steps, notes.replace("`Resumed after: ... s`", "`Invented line`"), "`Invented line` is not in the round sources"),
        ("a wrong quote in go.md", steps.replace("`Round mode done.`", "`Invented line`"), notes, "go.md:12: `Invented line`"),
        ("a forbidden word in docs/ROUND.md", steps, notes.replace("Goal: prove", "Goal: watch for the end, prove"), "watch for"),
        ("a placeholder in docs/ROUND.md", steps, notes.replace("Goal: prove", "Goal: with <file count> files prove"), "placeholder"),
        ("another round number", steps, notes.replace("## Round 3", "## Round 2"), "another round than go.md"),
        ("a heading with no number", steps, notes.replace("## Round 3", "## Round three"), "has no number"),
        ("no round heading", steps, notes.replace("## Round 3", "## Notes"), "docs/ROUND.md:1: no `## Round` heading"),
        ("another build", steps, notes.replace("abcd1234", "abcd9999"), "is not the one of go.md"),
        ("another date", steps, notes.replace("2026-12-20", "2026-12-19"), "is not the one of go.md"),
        ("no Updated line in one of them", steps, notes.replace(HEADER, ""), "is not the one of go.md"),
        ("another size", steps, notes.replace("Goal:", "Size: 10 minutes, 4 steps\n\nGoal:"), "the size line is not the one"),
        ("the size line only in docs/ROUND.md", steps.replace("**Size:** 20 minutes, 4 steps", ""),
         notes.replace("Goal:", "Size: 20 minutes, 4 steps\n\nGoal:"), "no size line"),
        ("two results templates that differ", go, notes.replace("RESUME_S: <seconds>", "RESUME_S: <minutes>"), "the results template is not the one"),
        ("a numbered step in docs/ROUND.md", steps, notes.replace("Goal:", "1. Press `F5`.\n\nGoal:"), "a numbered step"),
    ]


def _run_two_files(tmp):
    """Run the cases of _two_files.

    Args:
        tmp: the temporary folder.

    Returns:
        (the number of cases, the number of wrong results).
    """
    wrong = 0
    cases = _two_files()
    for k, (name, go, notes, want) in enumerate(cases):
        root = _repo(tmp, f"p{k}", go)
        if notes is not None:
            (root / "docs").mkdir()
            (root / NOTES).write_text(notes, encoding="utf-8")
        _, found = check(root)
        if bool(found) if want is None else not any(want in f for f in found):
            wrong += 1
            print(f"FAIL two files, {name}: want {want or 'PASS'}, got {found or 'PASS'}")
    return len(cases), wrong


def self_test():
    """Run the fixture cases; return 0 when each case gives its expected result.

    Returns:
        0 when each case gives its expected result, else 1.
    """
    cases = _cases()
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for k, (name, go, want, project, src) in enumerate(cases):
            _, found = check(_repo(tmp, f"c{k}", go, project, src))
            if bool(found) if want is None else not any(want in f for f in found):
                failed += 1
                print(f"FAIL case {name}: want {want or 'PASS'}, got {found or 'PASS'}")
        pairs, wrong = _run_two_files(tmp)
        good = _repo(tmp, "run", GOOD_GO)
        old = _repo(tmp, "old", GOOD_GO.replace("**Size:** 20 minutes, 4 steps", ""))
        for name, root, changed, want in [
            ("go.md changed", old, ["go.md"], True), ("rounds/ changed", old, ["rounds/r3.md"], True),
            ("docs/ROUND.md changed", old, [NOTES], True),
            ("source changed, standard go.md", good, ["src/Round.psm1"], True),
            ("PROJECT.md changed, standard go.md", good, [PROJECT], True),
            ("source changed, old go.md", old, ["src/Round.psm1"], False),
            ("other file changed", good, ["README.md"], False),
        ]:
            if should_run(root, changed) != want:
                failed += 1
                print(f"FAIL trigger case {name}: want {want}")
        exists, found = check(_repo(tmp, "nogo", None))
        if exists or found:
            failed += 1
            print("FAIL case no go.md: want SKIP")
        hdr_ok = _repo(tmp, "hdrok", GOOD_GO.replace(
            "Goal:", "Updated: 2026-12-20 (Round R3, Anax engine-v90, kit 2.4.0, build abcd1234).\n\nGoal:"
        ))
        hdr_bad = _repo(tmp, "hdrbad", GOOD_GO.replace(
            "Goal:", "Updated: 2026-12-20 (Round 3).\n\nGoal:"
        ))
        for name, root, want_warn in [
            ("unified header ok", hdr_ok, False),
            ("unified header missing", good, True),
            ("unified header malformed", hdr_bad, True),
        ]:
            _, hdr_found = check(root)
            warns = header_findings(root)
            if hdr_found or bool(warns) != want_warn:
                failed += 1
                print(f"FAIL header case {name}: found={hdr_found}, warns={warns}, want_warn={want_warn}")
        for changed_text, want in (("go.md\n", 1), ("paste/a.txt\nrounds/r3/a.md\n", 0)):   # the whole command
            (pathlib.Path(tmp) / "changed").write_text(changed_text, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code = main([str(hdr_bad), "--changed", str(pathlib.Path(tmp) / "changed")])
            if code != want:
                failed += 1
                print(f"FAIL header with changed {changed_text!r}: exit {code}, want {want}")
    if failed + wrong:
        print(f"ROUND TEST FAIL: {failed + wrong} cases")
        return 1
    print(f"ROUND TEST PASS ({len(cases) + pairs + 13} cases)")
    return 0


def should_run(root, changed):
    """True when the gate must run for these changed paths (repo-relative, one per line).

    go.md, docs/ROUND.md or a file under rounds/ changed: always. The round PROJECT.md or a round source file changed: only when go.md
    has a size line (it follows the standard), so a code change cannot drop a quoted line while an old go.md does not
    fail at a kit sync.

    Args:
        root: the repo folder.
        changed: the changed paths, repo-relative, one per item.

    Returns:
        True or False.
    """
    paths = {c.strip() for c in changed if c.strip()}
    if {GO, NOTES} & paths or any(c.startswith("rounds/") for c in paths):
        return True
    go = root / "go.md"
    if not go.is_file() or not any(SIZE.match(line) for line in go.read_text(encoding="utf-8").splitlines()):
        return False
    conf = slots(root)
    globs = ticks(conf.get("round sources")) or ticks(conf.get("paste path"))
    sources = {f.relative_to(root).as_posix() for g in globs for f in root.glob(g) if f.is_file()}
    return PROJECT in paths or bool(paths & sources)


def main(argv=None):
    """Parse the arguments, run the check or the self-test, and return the exit code.

    Args:
        argv: the arguments (None: sys.argv).

    Returns:
        the exit code: 0 (PASS or SKIP) or 1 (FAIL).
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", nargs="?", default=str(ROOT))
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--changed", metavar="FILE", help="a file of changed paths: run only when they touch the round")
    args = ap.parse_args(argv)
    if args.test:
        return self_test()
    root, changed = pathlib.Path(args.folder), []
    if args.changed is not None:
        changed = pathlib.Path(args.changed).read_text(encoding="utf-8").splitlines()
        if not should_run(root, changed):
            print("SKIP round: go.md, docs/ROUND.md, rounds/, the round PROJECT.md and the round sources did not change")
            return 0
    exists, found = check(root)
    if not exists:
        print("SKIP round: no go.md")
        return 0
    if "go.md" in changed:   # this change edits the round text, so it also brings the header line up to date
        found += header_findings(root)
    else:
        for w in header_findings(root):
            print("WARN  " + w)
    for f in found:
        print(f)
    if found:
        print(f"ROUND FAIL: {len(found)} findings")
        return 1
    print("ROUND PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
