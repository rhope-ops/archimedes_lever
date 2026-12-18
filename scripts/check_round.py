#!/usr/bin/env python3
"""Check the current round of go.md against the round standard (.claude/skills/round/SKILL.md "Round standard").

Usage:
    python3 scripts/check_round.py [FOLDER]   # check a repo (scripts/check.sh "round"); default: this repo
    python3 scripts/check_round.py --test     # self-test; prints ROUND TEST PASS

Inputs: go.md of the repo, and the slots of `.claude/skills/round/PROJECT.md` (a Markdown table `| Slot | Value |`):
`Round sources` (backtick globs of the files that hold the screen lines; default: the `Paste path` slot), `Progress calls`
(backtick words of the calls that only draw a progress bar; default `Write-Progress`) and `Quote skip` (one backtick
regex of quoted words that are not screen text). With no go.md it prints a SKIP line and exits 0.
The current round text is go.md from the start to the second `## Round` heading. Fenced blocks are not checked, except
the first fenced block after a heading that names "Results block": that is the results template.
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
Outputs: one line per finding as `go.md:line: text`, then `ROUND PASS` (exit 0) or `ROUND FAIL: <n> findings` (exit 1).
Prevents: ion Round 6 (2026-12-18): a step waited on the progress-bar text `Done:`, and go.md quoted lines that the
script does not print; a round with no pass values, no results block or no size limit.
Network: none.
Writes: nothing (the self-test: temporary folders).
Credentials: none.
"""
import argparse
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROJECT = ".claude/skills/round/PROJECT.md"
MAX_MINUTES = 30
MAX_STEPS = 40
ROUND_HEAD = re.compile(r"^## Round\b")
FENCE = re.compile(r"^\s*(```|~~~)")
QUOTE = re.compile(r"`([^`\n]+)`")
# Keys, typed answers and build IDs: not screen text.
SKIP = re.compile(
    r"^(?:(?:Ctrl|Alt|Shift|Win)\+\S+|F\d{1,2}|Enter|Esc|Tab|Space|Backspace|[A-Za-z0-9]|yes|no|none|n/a|yes/no|PS|"
    r"<\.\.\.>|[0-9a-f]{7,40})$",
    re.IGNORECASE,
)
FILE_NAME = re.compile(r"\.[A-Za-z0-9]{1,5}$")
WATCH = re.compile(r"\bwatch(?:ing)? for\b", re.IGNORECASE)
BAR = re.compile(r"\bprogress[- ]bar", re.IGNORECASE)
IF_SHOWS = re.compile(r"\bif\b.*\bshows?\b", re.IGNORECASE)
GOAL = re.compile(r"^\s*(?:\*\*)?Goal(?::\*\*|\*\*:|:)\s*\S")
CHANGED = re.compile(r"what changed since the last round", re.IGNORECASE)
SIZE = re.compile(r"^\s*(?:\*\*)?Size(?::\*\*|\*\*:|:)\s*(\d+)\s*minutes?\s*,\s*(\d+)\s*steps?\b", re.IGNORECASE)
STEP = re.compile(r"^\s*\d+\.\s")
ANGLE = re.compile(r"<([^<>\n]+)>")
HTML_TAGS = {"br", "details", "summary", "kbd", "sub", "sup", "b", "i", "em", "strong", "p", "div", "span", "code",
             "pre", "img", "a", "ul", "ol", "li", "table", "tr", "td", "th", "hr"}
NOT_TESTED = re.compile(r"not tested this round:\s*([^|]*)", re.IGNORECASE)


def slots(root):
    """Return {slot name (lower case): value} from the round PROJECT.md table, or {} when the file is missing."""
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
    """Return the backtick-quoted parts of text."""
    return QUOTE.findall(text or "")


def source_text(root, globs):
    """Return (text of every file that a glob names, the globs that matched no file)."""
    parts, empty = [], []
    for g in globs:
        files = sorted(p for p in root.glob(g) if p.is_file())
        if not files:
            empty.append(g)
        parts += [p.read_text(encoding="utf-8", errors="replace") for p in files]
    return "\n".join(parts), empty


def progress_texts(src, calls):
    """Return {fixed text: prefix} for the first string of each progress call in src, cut before the first `$` or `{`.

    prefix is True when the text was cut there or ends with `:` (a label such as `Done:`): a quote that starts with it
    is progress-bar text. Else only an equal quote is (an activity title such as `Scan` is not the prompt `Scan now?`).
    """
    out = {}
    for call in calls:
        for m in re.finditer(re.escape(call) + r"\b[^\n]*?(['\"])(.*?)\1", src):
            parts = re.split(r"[${]", m.group(2), maxsplit=1)
            text = parts[0].strip()
            if len(text) >= 3:
                out[text] = out.get(text, False) or len(parts) > 1 or text.endswith(":")
    return out


def in_source(quote, src):
    """True when quote is in src; `...` in the quote matches any text between its parts."""
    at = 0
    for part in (p for p in quote.split("...") if p):
        i = src.find(part, at)
        if i < 0:
            return False
        at = i + len(part)
    return True


def round_lines(text):
    """Return [(line number, line, kind)] of the current round text; kind is "text", "fence" or "template"."""
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if ROUND_HEAD.match(line)]
    end = heads[1] if len(heads) > 1 else len(lines)
    out, fence, results_head, template_done = [], False, False, False
    for i, line in enumerate(lines[:end]):
        if FENCE.match(line):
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
    """Yield (line number, cells, pass index) for each body row of the test table(s) in rows [(n, line)]."""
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
    """Return the text of the round source files (the slots), reporting a missing slot or an empty glob."""
    globs = ticks(conf.get("round sources")) or ticks(conf.get("paste path"))
    if not globs:
        bad(1, f"no source files: set the `Round sources` (or `Paste path`) slot in {PROJECT}")
        return ""
    src, empty = source_text(root, globs)
    for g in empty:
        bad(1, f"the source glob `{g}` of {PROJECT} matches no file")
    return src


def _skip_quote(q, extra_skip):
    """True when a quote is not screen text: a key, a typed answer, a build ID, a file name, a path or a URL."""
    if SKIP.match(q) or (extra_skip and extra_skip.search(q)):
        return True
    return "\\" in q or q.startswith(("http://", "https://")) or bool(FILE_NAME.search(q) and " " not in q)


def _quote_findings(n, line, src, bar_texts, extra_skip, bad):
    """(a) and (b): each quote of one line is in the sources and is not progress-bar text."""
    for q in ticks(line):
        if _skip_quote(q, extra_skip):
            continue
        hit = next((b for b, pre in bar_texts.items() if q.strip() == b or (pre and q.strip().startswith(b))), None)
        if hit:
            bad(n, f"`{q}` is progress-bar text (`{hit}`): end the wait on a printed line or a clock time")
        elif src and not in_source(q, src):
            bad(n, f"`{q}` is not in the round sources: add the line to the app in this PR, or fix the quote")


def _word_findings(n, line, bad):
    """(b) and (d): no "watch for", no "progress bar", no angle-bracket placeholder outside backtick quotes."""
    if WATCH.search(line):
        bad(n, "\"watch for\": end the wait on a printed line or a clock time")
    if BAR.search(line):
        bad(n, "\"progress bar\": a step never reads the progress bar")
    for m in ANGLE.finditer(QUOTE.sub("", line)):
        inner = m.group(1).strip()
        if inner.startswith(("http://", "https://", "mailto:", "!--")):
            continue
        tag = re.match(r"/?([A-Za-z]+)(?:\s|/|$)", inner)
        if tag and tag.group(1).lower() in HTML_TAGS:
            continue
        bad(n, f"placeholder `<{inner}>`: write the real value")


def _table_findings(text, template, bad):
    """(c): the charter lines, the test table, a pass value in each row and each result key in the results block."""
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
    """(e): the size line, its limits and its step count."""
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


def check(root):
    """Return (go.md exists, [finding lines])."""
    go = root / "go.md"
    if not go.is_file():
        return False, []
    findings = []

    def bad(n, msg):
        findings.append(f"go.md:{n}: {msg}")

    lines, has_round = round_lines(go.read_text(encoding="utf-8"))
    if not has_round:
        bad(1, "no `## Round` heading: the current round starts at the first `## Round` heading")
    conf = slots(root)
    src = _sources(root, conf, bad)
    bar_texts = progress_texts(src, ticks(conf.get("progress calls")) or ["Write-Progress"])
    extra = ticks(conf.get("quote skip"))
    extra_skip = re.compile(extra[0]) if extra else None
    text = [(n, line) for n, line, kind in lines if kind == "text"]
    template = [line for _, line, kind in lines if kind == "template"]
    for n, line in text:
        _quote_findings(n, line, src, bar_texts, extra_skip, bad)
        _word_findings(n, line, bad)
    _table_findings(text, template, bad)
    _size_findings(text, bad)
    return True, findings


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
    """Write a test repo under tmp and return its path."""
    root = pathlib.Path(tmp) / name
    (root / "src").mkdir(parents=True)
    (root / ".claude/skills/round").mkdir(parents=True)
    if go is not None:
        (root / "go.md").write_text(go, encoding="utf-8")
    if project is not None:
        (root / PROJECT).write_text(project, encoding="utf-8")
    (root / "src/Round.psm1").write_text(src, encoding="utf-8")
    return root


def self_test():
    """Run the fixture cases; return 0 when each case gives its expected result."""
    banner = GOOD_SRC.replace('Write-Host "Round mode done."', 'Write-Host "Round mode done."\n    Write-Host "Done: saved"')
    cases = [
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
        ("placeholder", GOOD_GO.replace("Sign in with your CAC.", "Open <site>."), "placeholder", GOOD_PROJECT,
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
        ("activity title is not the prompt", GOOD_GO, None, GOOD_PROJECT,
         GOOD_SRC + "Write-Progress -Id 1 -Activity 'Start round' -Completed\n"),
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for k, (name, go, want, project, src) in enumerate(cases):
            _, found = check(_repo(tmp, f"c{k}", go, project, src))
            ok = not found if want is None else any(want in f for f in found)
            if not ok:
                failed += 1
                print(f"FAIL case {name}: want {want or 'PASS'}, got {found or 'PASS'}")
        exists, found = check(_repo(tmp, "nogo", None))
        if exists or found:
            failed += 1
            print("FAIL case no go.md: want SKIP")
    if failed:
        print(f"ROUND TEST FAIL: {failed} cases")
        return 1
    print(f"ROUND TEST PASS ({len(cases) + 1} cases)")
    return 0


def main(argv=None):
    """Parse the arguments, run the check or the self-test, and return the exit code."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", nargs="?", default=str(ROOT))
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args(argv)
    if args.test:
        return self_test()
    exists, found = check(pathlib.Path(args.folder))
    if not exists:
        print("SKIP round: no go.md")
        return 0
    for f in found:
        print(f)
    if found:
        print(f"ROUND FAIL: {len(found)} findings")
        return 1
    print("ROUND PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
