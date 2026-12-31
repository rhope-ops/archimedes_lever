#!/usr/bin/env python3
"""Check the current round of go.md against the round standard (.claude/skills/round/SKILL.md "Round standard").

Usage:
    python3 scripts/check_round.py [FOLDER]   # check a repo (scripts/check.sh "round"); default: this repo
    python3 scripts/check_round.py --changed FILE [FOLDER]   # the same, only when the paths in FILE touch the round
    python3 scripts/check_round.py --resume [FOLDER]   # before BUILD READY: read the result of the resume test from GitHub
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
Other round files: a page docs/ROUND-<N>.md or rounds/**/go.md, a script rounds/*round-<N>*.txt, and the round source files.
The first `# ` title or the `Updated:` line of a page, and the first lines of a script, give the round number and the build.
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
  (e) a line `Size: N minutes, M steps` with N <= 30, M <= 40, and M = the count of numbered list lines;
  (f) go.md is the page of the newest round: no other round file has a higher number; the `Updated:` line and the first
      round heading have the same number; go.md names the build of each file of this round; it has each numbered step of
      docs/ROUND-<N>.md and of rounds/**/go.md; it says that there is no round only when it also says "Round <N> passed"
      (then the files of that round stay as a record). Text in an HTML comment does not count: the person does not see it.
  (g) the page is for the person who does the round: each .txt script that go.md names, and each script of this round,
      has a clickable link in a numbered step; a step with "Copy raw file" has that link itself; no text about what is
      not tested or not run, no older round, no test table and no results template (they go in docs/ROUND.md);
  (h) the round cleans up: the round sources print both closing lines (CLEAN, STAYS), the results template has a
      Clean-up line, the `Clean-up test` slot of PROJECT.md names a test file that exists, and go.md does not tell the
      person to delete things later. This proves that the text and the test exist. It does not prove that the clean-up
      finds each item: the named test proves that on a stand-in, and the line of the round proves it on the real site;
  (i) docs/ROUND.md has the words of the Administrator (WORDS table): each row has a quote, a step that is a line of the
      results template, and a test file as proof;
  (j) docs/ROUND.md has what the person types or pastes (INPUTS table, or the line NO_INPUT): each row has the forms that
      people have, and its test file holds each form. A site or a Teams channel has the 5 forms of SITE_FORMS. A
      stand-in under tests/ that takes only /sites/ addresses fails;
  (k) the `Skip test` slot of PROJECT.md names a test file that has the word SKIP: a skipped step never reads as PASSED;
  (l) docs/ROUND.md has a REVIEW line of a session that did not build the round. go.md, docs/ROUND.md and the scripts of
      the round did not change after the head commit of that review. The script reads the names and the commit. It
      cannot prove who did the review;
  (m) one round is one row in the script: the scripts of the round with an Anax list have together at most one row that is not
      for an installation of the app, this row has the number of the round, and nothing of an older round stays: no row or file
      with its number, no step that no row uses, and no script file that nothing in use names. A script with no Anax list
      (one paste that runs from top to bottom) has no rows to read: the review of the round looks for its older parts;
  (n) after a stop the round goes on from its step: the `Resume test` slot of PROJECT.md names a test that the ps51 job starts
      (scripts/ps51_suites.py). That job is a required check on the same commit, so a failure stops the merge. The result
      itself comes from GitHub with --resume, never from a line that a person writes.
(g) to (n) run when the change touches go.md, docs/ROUND*.md, rounds/ or the round PROJECT.md, and not for a closed round.
A new build ID or date in the page of an older round (no table of words) does not count as a change.
--resume reads the log of the ps51 job of HEAD, or of the newest earlier commit of the same build: that commit differs from HEAD only
in pages (.md files), and go.md links the same scripts.
It prints `RESUME PASS: ...` (exit 0) only when the job passed on Windows PowerShell 5.1 and the last `pass=N fail=0` line of the test
has N above 0. Else it prints `RESUME FAIL: <why>` (exit 1). The result of another build never counts.
Outputs: one line per finding as `file:line: text`, then `ROUND PASS` (exit 0) or `ROUND FAIL: <n> findings` (exit 1).
Prevents: ion Round 6 (2026-12-18): a step waited on the progress-bar text `Done:`, and go.md quoted lines that the
script does not print; a round with no pass values, no results block or no size limit. ion Round 16 (2026-12-29): the round
was merged in docs/ROUND-16.md and rounds/, and go.md still said "You have no test round to do now." anax Round R04
(2026-12-30): go.md had no link to the script and a table of files that nobody runs; rounds left test items behind. The
round refused the address of a Teams site, its tests used only a /sites/ address, and no check read what was asked for. archon
Round R19 (2026-12-30): one round showed 3 rows. kanon Round R60: the script still had 15 steps of older rounds. archon Round
R18 (2026-12-29): the round started again at its first step after a stop, and the code and the docs said that it goes on.
Network: none; only --resume reads the checks and the log of this repo on GitHub, with `gh api`.
Writes: nothing (the self-test: temporary folders).
Credentials: none (--resume: the sign-in of gh, which this script does not read).
"""
import argparse
import contextlib
import fnmatch
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ps51_suites  # noqa: E402 - the one list of the suites that the ps51 job runs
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
PAGES = ("docs/ROUND-*.md", "rounds/**/go.md")   # the pages of a round that are not go.md and not docs/ROUND.md
SCRIPT_NAME = re.compile(r"round[-_ ]?R?0*(\d+)", re.IGNORECASE)
STAMP = re.compile(r"^[ \t]*(?:\*\*)?Updated\b.*?\bRound\s+R?0*(\d+)\b.*$", re.IGNORECASE | re.MULTILINE)
TITLE = re.compile(r"^# .*?\bRound\s+R?0*(\d+)\b.*$", re.IGNORECASE | re.MULTILINE)
SAVES_IN = re.compile(r"\bRounds\\R0*(\d+)\b")   # the first lines of an Anax bundle name the folder of its round
BUILD = re.compile(r"\b(?:build|buildId\s*=)\s+'?([0-9a-f]{8})\b")
NO_ROUND = re.compile(r"\b(?:have|has|is|are)\s+no\s+(?:\w+\s+)?rounds?\b|\bno\s+(?:\w+\s+)?rounds?\s+(?:is|are)\s+(?:open|active)\b", re.IGNORECASE)
SCRIPT_LINK = re.compile(r"\]\((?:https://github\.com/[^/\s()]+/[^/\s()]+/(?:blob|raw)/main/|https://raw\.githubusercontent\.com/[^/\s()]+/"
                         r"[^/\s()]+/main/|\./)?((?!https?:)[^\s()?#]+\.txt)\)")
SCRIPT_NAMED = re.compile(r"\b((?:paste|rounds)/[\w./-]+\.txt)\b")
NOT_RUN = re.compile(r"\bnot (?:tested|in this round)\b|\bthis round (?:leaves out|does not test)\b|\b(?:you|we) do not (?:run|paste)\b"
                     r"|\bno round needs\b|\bnot part of this round\b", re.IGNORECASE)
BY_HAND = re.compile(r"\bdelete (?:it|them|that|this|those|these)\b[^.|]*\b(?:after|later)\b|\b(?:after|later)\b[^.|]*\byou can delete\b"
                     r"|\buntil you delete\b", re.IGNORECASE)
BY_STEP = re.compile(r"(?<!\bnot )(?<!\bnever )(?<!n't )(?<!\*\*not\*\* )(?<![*`])\b(?:delete|remove)\b"
                     r"(?![^.]*\bfrom (?:the|that|your) (?:body|e-mail|draft)\b)"
                     r"(?:[^.`]|`[^`]*`)*(?:\b(?:lists?|items?|folders?|drafts?|files?|by hand)\b|`[^`]*\.\w{2,4}`)", re.IGNORECASE)
CLEAN = "Clean-up: nothing of this round stays"
BUILD_WORDS = re.compile(r"\d{4}-\d{2}-\d{2}|\bengine-v\d+|\b(?:kit|engine|Anax) v?\d+\.\d+\.\d+"
                         r"|\bbuild(?: id)? `?[0-9a-f]{8}\b|\b(?=\d*[a-f])[0-9a-f]{8}\b|\b[0-9a-f]{12}\.\.\.[0-9a-f]{4}\b|\b[0-9a-f]{64}\b")
STAYS = "Clean-up: these items stay:"
OLD_HEAD = re.compile(r"\b(?:earlier|previous|older|past) rounds?\b", re.IGNORECASE)
HEAD_NUMBER = re.compile(r"^#+ .*?\bRound\s+R?0*(\d+)\b")
OLD_ITEM = re.compile(r"^\s*[-*]\s+(?:\*\*)?R0*(\d+)\b"
                      r"(?=.*(?:\bpassed\b|\bshipped\b|\bnever ran\b|\bdid not run\b|\bneeds review\b|\d{4}|\d{1,2} (?-i:[A-Z][a-z]{2})\b))", re.IGNORECASE)
SKIP_PASSES = re.compile(r"\bPASSED\b[^.|]*\b(?:when|if|although)\b[^.|]*\bskip", re.IGNORECASE)
WORDS = ("the administrator's words", "step", "proof")
INPUTS = ("input", "forms", "test")
NO_INPUT = "The person types and pastes nothing."
SAID = re.compile(r"[\"\u201c][^\"\u201d]*\w[^\"\u201d]*[\"\u201d]")
SITE_INPUT = re.compile(r"\b(?:site|sharepoint|teams?|channel)\b", re.IGNORECASE)
ASKS_SITE = re.compile(r"\b(?:type|paste|copy)\b.*\b(?:site|teams?|channel)\b.*\b(?:address|link)\b|"
                       r"\b(?:type|paste|copy)\b.*\b(?:address|link)\b.*\b(?:site|teams?|channel)\b", re.IGNORECASE)
SITE_FORMS = (
    ("a /sites/ address", re.compile(r"^https://[^/\s]+/sites/[^/\s?#]+/?$")),
    ("a /teams/ address", re.compile(r"^https://[^/\s]+/teams/[^/\s?#]+/?$")),
    ("a site address with text after the name", re.compile(r"^https://[^/\s]+/(?:sites|teams)/[^/\s?#]+(?:/[^\s]+|[?#]\S+)$")),
    ("the copied Teams link of a team", re.compile(r"^https://[^/\s]+/l/team/\S+")),
    ("the copied Teams link of a channel", re.compile(r"^https://[^/\s]+/l/channel/\S+")),
)
ONLY_SITES = re.compile(r"(?:(?<!\w)-[ic]?(?:not)?(?:like|match)\s*|\.startswith\(\s*)\(?['\"][^'\"]*/sites\\?/(?![\w<)])[^'\"]*['\"]", re.IGNORECASE)
# The lists of an Anax bundle, one line for each entry: a row that the person can select, a step, an embedded file.
ROW_LINE = re.compile(r"^\$apps \+= @\{ Name = '((?:[^'\n]|'')*)'(.*)$", re.MULTILINE)
STEP_LINE = re.compile(r"^\$steps \+= @\{ Name = '((?:[^'\n]|'')*)'.*$", re.MULTILINE)
FILE_LINE = re.compile(r"^\$files \+= @\{ Dir = '[^'\n]*'; Name = '((?:[^'\n]|'')*)'.*$", re.MULTILINE)
# The build writes file names here too: the note above the file, the contents table, $known, and the clean-up lists.
# A data file of a round can hold the text of another bundle: there these lines are in quotes.
FILE_NOTE = re.compile(r"^(?:'\s*\")?(?:# ---- File \d+ of \d+: |#   line +\d+ |\$known = |\$cleanup \+= |\$appCleanupGlobs = ).*$", re.MULTILINE)
# A block with a text of its own: a file, or a part that files share (each of these files has the line "# @@SHARED key@@").
BLOCK_LINE = re.compile(r"^\$(?:files \+= @\{ Dir = '[^'\n]*'; Name = '(?P<file>(?:[^'\n]|'')*)'|shared\['(?P<key>[^'\n]+)'\] = )(?P<text>.*)$",
                        re.MULTILINE)
BLOCK_END = re.compile(r"^(?:# ---- File \d|\$(?:files|shared|steps|known|apps)\b)", re.MULTILINE)
WILD = re.compile(r"[\w-][\w.-]{2,}\*[\w.*-]*\.psm?1\b")   # Archon.*.ps1: a pattern that loads files; *.ps1 alone names nothing
FILE_ROUND = re.compile(r"(?:(?<![A-Za-z])round|Round|ROUND)[-_ ]?R?0*(\d+)|(?<![A-Za-z0-9])R0*(\d+)(?![A-Za-z0-9])")
ROW_STEPS = re.compile(r"; (?:Steps|Uninstall) = @\(([\d, ]*)\)")
# The one round that may have 2 rows, by its exact names (the Administrator, 2026-12-30: "once. one time only"). The next round of
# Anax fails with 2 rows. Remove this line when Round R05 of Anax leaves its script.
TWO_ROWS_ONCE = {"Anax Update Test", "Anax Round R05"}
TEST_ROW = re.compile(r"\b(?:round|test)\b|\bR\d+\b", re.IGNORECASE)
ROW_ROUND = re.compile(r"\b(?:R|[Rr]ound[ -]R?)0*(\d+)\b")
REVIEW = re.compile(r"^Round review: PASS, by (?P<by>[^,]+), built by (?P<built>[^,]+), head (?P<sha>[0-9a-f]{7,40})\.?\s*$")
RESULT = re.compile(r"^(?:[A-Z][A-Z0-9 -]* )?pass=(\d+) fail=(\d+)\s*$")
LOG_TIME = re.compile(r"^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ")
SAME_BUILD = 30   # how many commits --resume looks back for a run of the same build
REVIEW_HINT = "Round review: PASS, by <session>, built by <other session>, head <commit>"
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


def _keys(template):
    """Return the result keys of a results template: the text before the first `:` or `=` of each line.

    Args:
        template: the lines of the results template.

    Returns:
        the set of the keys.
    """
    return {m.group(1).strip() for m in (re.match(r"^\s*([^:=]+?)\s*[:=]", t) for t in template) if m}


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
    keys = _keys(template)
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
    notes = [(at, line) for at, line in text if at[0] == NOTES]
    quoted = {at for heads in (WORDS, INPUTS) for at, _ in named_table(notes, heads) or []}   # words of a person, not of the app
    template = next((t for t in map(_template, parts.values()) if t), [])
    for at, line in text:
        if at not in quoted:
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


def _seen(text):
    """Return the text without its HTML comments: the page that the person sees.

    Args:
        text: the text of a page.

    Returns:
        the text without its HTML comments.
    """
    return re.sub(r"<!--.*?(?:-->|\Z)", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.DOTALL)   # the line numbers stay


def _steps(text):
    """Return the numbered steps of a page, each one with its spaces made equal and without its number.

    Args:
        text: the text of a page.

    Returns:
        the set of the steps.
    """
    return {" ".join(line.split()[1:]) for line in text.splitlines() if STEP.match(line)}


def round_files(root, conf):
    """Return [(path, round number or None, build or None, text)] of the round files that are not go.md or docs/ROUND.md.

    Args:
        root: the repo folder.
        conf: the PROJECT.md slots (slots()).

    Returns:
        One item for each page (PAGES), each script under rounds/ with a round number in its name, and each round source.
        The text of a script is None: only a page has steps.
    """
    out = []
    for path in sorted({p for g in PAGES for p in root.glob(g)}):
        text = path.read_text(encoding="utf-8", errors="replace")
        head = STAMP.search(text) or TITLE.search(text)
        found = SCRIPT_NAME.search(path.name) or head
        build = BUILD.search(head.group(0)) if head else None
        out.append((path.relative_to(root).as_posix(), int(found.group(1)) if found else None, build and build.group(1), text))
    sources = ticks(conf.get("round sources")) or ticks(conf.get("paste path"))
    for path in sorted({p for g in ("rounds/*.txt", *sources) for p in root.glob(g) if p.is_file()}):
        with path.open(encoding="utf-8", errors="replace") as fh:
            top = "".join(line for _, line in zip(range(60), fh, strict=False))
        found = (path.parent == root / "rounds" and SCRIPT_NAME.search(path.name)) or SAVES_IN.search(top)
        build = BUILD.search(top)
        out.append((path.relative_to(root).as_posix(), int(found.group(1)) if found else None, build and build.group(1), None))
    return out


def _closed(text, number):
    """True when the page says that there is no round to do, and a heading or a Status line starts with "Round <N> passed".

    Args:
        text: the text of go.md that the person sees.
        number: a round number.

    Returns:
        True or False.
    """
    passed = rf"^(?:#+\s*|\*\*Status:\*\*\s*|Status:\s*)Round\s+R?0*{number}\s+passed\b"
    return bool(NO_ROUND.search(text) and re.search(passed, text, re.IGNORECASE | re.MULTILINE))


def _file_findings(text, mine, files):
    """(f), for each other file of the round of go.md: its build and its steps are on the page, until the round is closed.

    Args:
        text: the text of go.md that the person sees.
        mine: the round number of go.md.
        files: the other round files (round_files()).

    Returns:
        the finding texts.
    """
    out, newest = [], max([mine, *(n for _, n, _, _ in files if n is not None)])
    if newest > mine:
        names = ", ".join(name for name, n, _, _ in files if n == newest)
        out.append(f"this page is at Round {mine}, but {names} is Round {newest}: put the steps and the build of Round {newest} on this page in this PR")
    for name, number, build, page in files:
        if number != mine or _closed(text, mine):   # the files of a closed round stay as a record
            continue
        if build and build not in text:
            out.append(f"{name} is build {build}, and this page does not name that build")
        if page is None:
            continue
        lost = len(_steps(_seen(page)) - _steps(text))
        if lost:
            out.append(f"{lost} numbered steps of {name} are not on this page: the person starts the round from {GO}")
    return out


def current_findings(root):
    """(f): go.md is the page of the newest round, with the builds and the steps of that round.

    Args:
        root: the repo folder.

    Returns:
        the finding lines.
    """
    text = _seen((root / GO).read_text(encoding="utf-8"))
    stamp = STAMP.search(text)
    head = next((m for m in map(ROUND_NUMBER.match, text.splitlines()) if m), None)
    files = round_files(root, slots(root))
    numbers = [n for _, n, _, _ in files if n is not None]
    if not stamp and not head:
        return [f"{GO}:1: this page has no round number, and the repo has files of Round {max(numbers)}"] if numbers else []
    mine = int((stamp or head).group(1))
    out = _file_findings(text, mine, files)
    if stamp and head and int(head.group(1)) != mine:
        out.append(f"the `Updated:` line says Round {mine}, but the first round heading says Round {int(head.group(1))}")
    own = BUILD.search(stamp.group(0)) if stamp else None
    builds = {b for _, n, b, page in files if b and page is None and n in (None, mine)}
    if own and builds and own.group(1) not in builds:
        out.append(f"the `Updated:` line names build {own.group(1)}, and no script of this round has that build")
    newest = max([mine, *numbers])
    if NO_ROUND.search(text) and not _closed(text, newest):
        out.append(f"this page says that there is no round, but it does not say \"Round {newest} passed\" in a heading or in the Status line")
    return [f"{GO}:1: {line}" for line in out]


def _number(page):
    """Return the round number of a page: its `Updated:` line, else its first round heading; None when it has neither.

    Args:
        page: the text that the person sees.

    Returns:
        the round number, or None.
    """
    found = STAMP.search(page) or next((m for m in map(ROUND_NUMBER.match, page.splitlines()) if m), None)
    return int(found.group(1)) if found else None


def open_round(root):
    """True when go.md has a round to do. A page that says that its round passed is a record, and (g) to (n) skip it.

    Args:
        root: the repo folder.

    Returns:
        True or False.
    """
    page = _seen((root / GO).read_text(encoding="utf-8"))
    return not _closed(page, _number(page) or 0)


def _older(page, mine):
    """Return the index of the first line about an older round: a heading or a list item; None when there is none.

    Args:
        page: the text of go.md that the person sees.
        mine: the round number of go.md, or None.

    Returns:
        the index of the line, or None.
    """
    lines = page.splitlines()
    for i, (line, mark) in enumerate(zip(lines, fence_marks(lines), strict=True)):
        numbers = {int(m.group(1)) for m in (HEAD_NUMBER.match(line), OLD_ITEM.match(line)) if m}
        if not mark and not CHANGED.search(line) and ((line.startswith("#") and OLD_HEAD.search(line)) or (mine is not None and numbers - {mine})):
            return i
    return None


def _extra_findings(page, mine):
    """(g), the parts that are not for the person: older rounds, the test table and the results template.

    Args:
        page: the text of go.md that the person sees.
        mine: the round number of go.md, or None.

    Returns:
        the finding lines.
    """
    out, end = [], _older(page, mine)
    if end is not None:
        out.append(f"{GO}:{end + 1}: an older round: this page has only the steps of the round to do now")
    lines = page.splitlines()[:end]
    out += [f"{GO}:{n}: a round with a skipped step may not say PASSED" for n, line in enumerate(lines, 1) if SKIP_PASSES.search(line)]
    rows, _ = round_lines("\n".join(lines))
    if any(kind == "template" for _, _, kind in rows):
        out.append(f"{GO}:1: the results template is not for the person: move it to {NOTES}")
    if any(True for _ in table_rows([(n, line) for n, line, kind in rows if kind == "text"])):
        out.append(f"{GO}:1: the test table is not for the person: move it to {NOTES}")
    return out


def page_findings(root):
    """(g): go.md is a page for the person who does the round: a link to each script in its step, and nothing that is not run.

    Args:
        root: the repo folder.

    Returns:
        the finding lines.
    """
    page = _seen((root / GO).read_text(encoding="utf-8"))
    mine = _number(page)
    linked, out = set(), _extra_findings(page, mine)
    page = "\n".join(page.splitlines()[:_older(page, mine)])   # the older rounds go away, so their text gives no more findings
    named = set(SCRIPT_NAMED.findall(page)) | _round_scripts(root, mine)
    for n, line in enumerate(page.splitlines(), 1):
        here = SCRIPT_LINK.findall(line)
        if STEP.match(line):
            linked.update(here)
            if "copy raw file" in line.lower() and not here:
                out.append(f"{GO}:{n}: the step says Copy raw file, but it has no link to the script: put the link in this step")
        out.extend(f"{GO}:{n}: link to {name}, which is not in the repo" for name in here if not (root / name).is_file())
        if NOT_RUN.search(line):
            out.append(f"{GO}:{n}: the person does not need what is not tested or not run: move it to {NOTES}")
    out.extend(f"{GO}:1: no numbered step has a clickable link to {name}" for name in sorted(named - linked))
    return out


def _round_scripts(root, mine):
    """Return the .txt scripts of the round of go.md.

    Args:
        root: the repo folder.
        mine: the round number of go.md, or None.

    Returns:
        the set of their paths.
    """
    files = round_files(root, slots(root))
    return {name for name, number, _, page in files if page is None and name.endswith(".txt") and number is not None and number == mine}


def _script_texts(root):
    """Read the scripts of the round: these with its number, and these that go.md names.

    Args:
        root: the repo folder.

    Returns:
        (the round number of go.md or None, {path: text}).
    """
    page = _seen((root / GO).read_text(encoding="utf-8"))
    mine = _number(page)
    page = "\n".join(page.splitlines()[:_older(page, mine)])
    names = _round_scripts(root, mine) | {n for n in SCRIPT_NAMED.findall(page) if (root / n).is_file()}
    return mine, {name: (root / name).read_text(encoding="utf-8", errors="replace") for name in sorted(names)}


def _named(name, text):
    """True when a text names a block: the file name, its name with no ending in quotes, a pattern that fits it, or the key of a shared part.

    Args:
        name: the file name or the key.
        text: the text.

    Returns:
        True or False.
    """
    base = name.rsplit(".", 1)[0]
    return name in text or f"'{base}'" in text or f'"{base}"' in text or any(fnmatch.fnmatchcase(name, p) for p in WILD.findall(text))


def _lost_files(text, unused):
    """(m): the script files of a bundle that nothing in use names.

    A file is in use when the engine, a step that a row uses, or another file in use names it. Its own text does not count.

    Args:
        text: the text of the script.
        unused: the lines of the steps that no row uses.

    Returns:
        the file names.
    """
    text = FILE_NOTE.sub("", text)
    blocks, keys, rest, last = {}, set(), [], 0
    for m in BLOCK_LINE.finditer(text):
        end = BLOCK_END.search(text, m.end())
        end = end.start() if end else len(text)
        name = m.group("file") or m.group("key")
        keys |= {m.group("key")} - {None}
        blocks[name] = blocks.get(name, "") + m.group("text") + text[m.end():end]
        rest.append(text[last:m.start()])
        last = end
    known = "".join([*rest, text[last:]])
    for line in unused:
        known = known.replace(line, "")
    scripts = {name for name in blocks if name.endswith((".ps1", ".psm1"))}
    left, todo = scripts | keys, [known, *(body for name, body in blocks.items() if name not in scripts | keys)]
    while todo:
        at = todo.pop()
        new = {name for name in left if _named(name, at)}
        left -= new
        todo += [blocks[name] for name in new]
    return sorted(left & scripts)


def _script_rows(name, text, mine):
    """(m) for one script: what stays of another round.

    Args:
        name: the path of the script.
        text: its text.
        mine: the round number of go.md, or None.

    Returns:
        (the finding lines, the rows that are not for an installation of the app). ([], None) for a script with no Anax list.
    """
    rows = ROW_LINE.findall(text)
    if not rows:
        return [], None
    out = []
    used = {int(i) for _, rest in rows for part in ROW_STEPS.findall(rest) for i in part.replace(",", " ").split()}
    left = [m for i, m in enumerate(STEP_LINE.finditer(text)) if i not in used]
    old = [row for row, _ in rows if {int(n) for n in ROW_ROUND.findall(row)} - {mine}]
    old += [f for f in FILE_LINE.findall(text) if {int(a or b) for a, b in FILE_ROUND.findall(f)} - {mine}]
    if old:
        out.append(f"{name}:1: parts of another round: {'; '.join(old)}. The script holds only the current round")
    if left:
        out.append(f"{name}:1: {len(left)} steps that no row uses ({'; '.join(m.group(1) for m in left)}): a new round replaces the old one, with its code")
    lost = _lost_files(text, [m.group(0) for m in left])
    if lost:
        out.append(f"{name}:1: script files that nothing in use names ({'; '.join(lost)}): no caller found in this script, so an "
                   "older round can have left them")
    return out, [row for row, rest in rows if "; Mode = 'test';" in rest or TEST_ROW.search(row)]


def _own(rows, mine):
    """Return the rows that have the number of the round.

    Args:
        rows: the names of the rows.
        mine: the round number of go.md, or None.

    Returns:
        the names.
    """
    return [row for row in rows if mine in {int(n) for n in ROW_ROUND.findall(row)}]


def row_findings(root):
    """(m): one round is one row, in all its scripts together, and each script holds only the current round.

    Args:
        root: the repo folder.

    Returns:
        the finding lines.
    """
    mine, texts = _script_texts(root)
    out, tests = [], {}
    for name, text in texts.items():
        found, rows = _script_rows(name, text, mine)
        out += found
        if rows is not None:
            tests[name] = rows
    every = [row for rows in tests.values() for row in rows]
    own, names = _own(every, mine), list(dict.fromkeys(every))
    if len(own) > 1 or (len(names) > 1 and not (mine == 5 and set(names) == TWO_ROWS_ONCE)):
        where = "; ".join(f"{row} in {name}" for name, rows in tests.items() for row in rows)
        out.append(f"{GO}:1: {len(names)} rows that are not for an installation of the app ({where}): one round is one row, and it runs all its parts in order")
    if tests and not own:
        out.append(f"{GO}:1: no script has a row with the number of this round (R{mine})")
    return out


def resume_findings(root):
    """(n): the ps51 job starts a test that stops the round and starts it again.

    Args:
        root: the repo folder.

    Returns:
        the finding lines.
    """
    tests = ticks(slots(root).get("resume test"))
    files = [f for f in _git(root, "ls-files")[1].splitlines() if (root / f).is_file()]
    listed = ps51_suites.read(root / ps51_suites.LIST).splitlines()
    # A "by:" line names a suite of another workflow: --resume cannot read its result, so it does not count here.
    suites = {*ps51_suites.job_suites(root, files)[1], *(words[0] for line in listed if (words := line.split("#")[0].split()) and words[0] in files)}
    if tests and all(t in suites for t in tests):
        return []
    return [f"{PROJECT}:1: the `Resume test` slot names no test that the ps51 job starts on Windows PowerShell 5.1: it stops the round (window closed, "
            "time limit, failed step), pastes the script again, and the round goes on from its step"]


def _gh(path):
    """Read one address of the GitHub REST API with gh.

    Args:
        path: the path after api.github.com/.

    Returns:
        (True or False, the text; after an error the answer of GitHub, or an empty text).
    """
    try:
        done = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    except OSError:
        return False, ""
    return done.returncode == 0, done.stdout


def _ps51_jobs(slug, sha, api):
    """Return the finished ps51 jobs of a commit, the newest first.

    Args:
        slug: owner/repo.
        sha: the commit.
        api: the reader of the REST API.

    Returns:
        the check runs; an empty list for a commit that GitHub does not have; None when GitHub gave no answer that this script can use.
    """
    out = []
    for page in range(1, 6):
        ok, text = api(f"repos/{slug}/commits/{sha}/check-runs?per_page=100&page={page}")
        try:
            data = json.loads(text)
        except ValueError:
            return None
        if not ok:
            return [] if str(data.get("status")) in ("404", "422") else None
        out += data["check_runs"]
        if len(out) >= data["total_count"]:
            break
    ends = ("success", "failure", "timed_out", "startup_failure")   # a cancelled or skipped job proves nothing
    jobs = [r for r in out if re.search(r"(?:^|/ )ps51$", r["name"]) and r["conclusion"] in ends and r["app"]["slug"] == "github-actions"]
    return sorted(jobs, key=lambda r: r["id"], reverse=True)


def _suite_result(log, test):
    """Return the result of one suite in the log of the ps51 job.

    Args:
        log: the text of the log.
        test: the path of the test.

    Returns:
        (pass count, fail count) of its last result line; None when the job did not start it, when it did not pass, or with no such line.
    """
    names = (test, test.rsplit("/", 1)[-1])
    inside, last, passed = False, None, False
    for line in (LOG_TIME.sub("", raw).rstrip() for raw in log.splitlines()):
        start = re.match(r"Running (?:suite|unit test|WebBridge smoke test) (\S+)(?: .*)? \.\.\.$", line)
        if start:
            inside = start.group(1) in names
            if inside:
                last, passed = None, False
        elif inside and line in {f"{state} {name}" for state in ("PASS", "FAIL") for name in names}:
            inside, passed = False, line.startswith("PASS ")
        elif inside and (found := RESULT.match(line)):
            last = int(found.group(1)), int(found.group(2))
    return last if passed else None


def _same_build(root, sha):
    """True when HEAD differs from a commit only in pages (.md files), and go.md links the same scripts.

    Any other file can change the script, the test, or what the test starts. A test can paste what go.md links.

    Args:
        root: the repo folder.
        sha: the commit.

    Returns:
        True or False.
    """
    code, names = _git(root, "diff", "--name-only", "--no-renames", sha, "HEAD")
    if code or any(not name.strip('"').endswith(".md") for name in names.splitlines()):
        return False
    links = [SCRIPT_LINK.findall(_git(root, "show", f"{at}:{GO}")[1]) for at in (sha, "HEAD")]
    return links[0] == links[1]


def resume_result(root, api=_gh):
    """--resume: read the result of the resume test for this build from GitHub.

    Args:
        root: the repo folder.
        api: the reader of the REST API (the self-test gives its own).

    Returns:
        (True or False, one line for the person).
    """
    if resume_findings(root):
        return False, resume_findings(root)[0]
    tests = ticks(slots(root).get("resume test"))
    slug = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", _git(root, "remote", "get-url", "origin")[1].strip())
    if not slug:
        return False, "origin is not a repo on github.com"
    code, left = _git(root, "status", "--porcelain", "--no-renames", "-uall")
    if code or any(not line.strip('"').endswith(".md") or line[3:].strip('"') == GO for line in left.splitlines()):
        return False, f"{GO} or a file that is not a page is not committed: no job ran this build"
    skipped = False
    for sha in _git(root, "rev-list", f"-{SAME_BUILD}", "HEAD")[1].split():
        if not _same_build(root, sha):
            continue
        jobs = _ps51_jobs(slug.group(1), sha, api)
        if jobs is None:
            return False, f"GitHub did not give the checks of {sha[:8]}: try again"
        for job in jobs:
            ok, log = api(f"repos/{slug.group(1)}/actions/jobs/{job['id']}/logs")
            if not ok:
                return False, f"the log of {job['name']} at {sha[:8]} is not readable: {job['html_url']}"
            if job["conclusion"] == "success" and not re.search(r"^(?:\S+Z )?PS51 SUITES RUN \d", log, re.MULTILINE):
                skipped = True
                continue   # a change of only pages: the job started no suite, so the run before it counts
            got = [_suite_result(log, test) for test in tests]
            where = f"{', '.join(tests)} at {sha[:8]}: {job['html_url']}"
            if job["conclusion"] == "success" and all(r and r[0] and not r[1] for r in got):
                return True, f"pass={sum(r[0] for r in got)} fail=0, {where}"
            return False, f"the resume test did not pass on this build ({job['name']}: {job['conclusion']}, results {got}), {where}"
    return False, ("no finished ps51 job for this build: start the checks, then try again"
                   + (". The newest job is green, but it started no suite: select Re-run on it" if skipped else ""))


def named_table(rows, heads):
    """Return the body rows of the first table whose header has each word of heads, or None when there is no such table.

    Args:
        rows: the (line number, line) pairs of the text.
        heads: the header words, in the order of the cells that the caller wants.

    Returns:
        [(line number, [the cell under each word of heads])], or None.
    """
    for i, (_, line) in enumerate(rows):
        cells = [c.strip().lower() for c in line.strip().strip("|").split("|")]
        if not line.lstrip().startswith("|") or not all(any(c.startswith(h) for c in cells) for h in heads):
            continue
        cols = [next(k for k, c in enumerate(cells) if c.startswith(h)) for h in heads]
        out = []
        for n, body in rows[i + 2:]:
            if not body.lstrip().startswith("|"):
                break
            got = [c.strip() for c in body.strip().strip("|").split("|")]
            out.append((n, [got[c] if c < len(got) else "" for c in cols]))
        return out
    return None


def _test_text(root, cell):
    """Return the text of the test files that a cell names in backticks; None when it names none or one is missing.

    Args:
        root: the repo folder.
        cell: the cell.

    Returns:
        the text, or None.
    """
    paths = [root / name for name in ticks(cell)]
    if not paths or not all(p.is_file() for p in paths):
        return None
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in paths)


def words_findings(root, rows, template):
    """(i): what the Administrator asked for, in the words they used, each with its step and its proof.

    Args:
        root: the repo folder.
        rows: the (line number, line) pairs of docs/ROUND.md.
        template: the lines of the results template.

    Returns:
        the finding lines.
    """
    table = named_table(rows, WORDS)
    if not table:
        return [f"{NOTES}:1: no table `| The Administrator's words | Step | Proof |`: nothing compares this round with what was asked for"]
    keys, out = _keys(template), []
    for n, (words, step, proof) in table:
        if not SAID.search(words):
            out.append(f"{NOTES}:{n}: no quote: write the words of the Administrator as they said them")
        if not ticks(step) or not all(k.strip() in keys for k in ticks(step)):
            out.append(f"{NOTES}:{n}: the step is not a line of the results template: this request has no step that tests it")
        if _test_text(root, proof) is None:
            out.append(f"{NOTES}:{n}: the proof names no test file that exists")
    return out


def _is_site(name, forms):
    """True when an input is the address or the link of a site, a team or a channel. The name of a list on a site is not.

    Args:
        name: the cell with the name of the input.
        forms: the forms of the input.

    Returns:
        True or False.
    """
    return bool(SITE_INPUT.search(name) and (re.search(r"\b(?:address|link|url)\b", name, re.IGNORECASE) or any(f.startswith("https://") for f in forms)))


def input_findings(root, rows, page):
    """(j): each thing that the person types or pastes has a test with the forms that people have.

    Args:
        root: the repo folder.
        rows: the (line number, line) pairs of docs/ROUND.md.
        page: the text of go.md, and of each guide of this round, that the person sees.

    Returns:
        the finding lines.
    """
    table, out = named_table(rows, INPUTS), []
    if not table and not any(line.strip() == NO_INPUT for _, line in rows):
        out.append(f"{NOTES}:1: no table `| Input | Forms | Test |`, and no line `{NO_INPUT}`")
    for n, (name, cell, test) in table or []:
        forms, text = ticks(cell), _test_text(root, test)
        if not forms:
            out.append(f"{NOTES}:{n}: no forms: give each form that a person can have, in backticks")
        if text is None:
            out.append(f"{NOTES}:{n}: the row names no test file that exists")
        else:
            out += [f"{NOTES}:{n}: the test does not use the form `{f}`" for f in forms if f not in text]
        if _is_site(name, forms):
            out += [f"{NOTES}:{n}: no form is {what}" for what, form in SITE_FORMS if not any(form.match(f) for f in forms)]
    site = any(_is_site(name, ticks(cell)) for _, (name, cell, _) in table or [])
    asked = next((part.strip() for line in page.splitlines() for part in line.split(". ") if ASKS_SITE.search(part)), None)
    if asked and not site:
        out.append(f"{GO}:1: the person gives a site or a Teams channel (\"{asked[:80]}\"), and the Input table of {NOTES} has no row for it")
    if asked or site:
        for path in sorted(p for p in (root / "tests").rglob("*") if p.suffix in (".ps1", ".psm1", ".py", ".js") and p.is_file()):
            for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if ONLY_SITES.search(line) and "teams" not in line.lower():
                    out.append(f"{path.relative_to(root).as_posix()}:{n}: this stand-in takes only /sites/ addresses, so it hides that a Teams site fails")
    return out


def _git(root, *args):
    """Run git in the repo.

    Args:
        root: the repo folder.
        args: the arguments.

    Returns:
        (the exit code, the output).
    """
    # A Git hook sets GIT_DIR and more: with them the self-test would write to the real repo.
    names = subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=False).stdout.split()
    env = {k: v for k, v in os.environ.items() if k not in names}
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False, env=env)
    return done.returncode, done.stdout


def review_findings(root, rows):
    """(l): a session that did not build the round checked it, and the round did not change after that.

    Args:
        root: the repo folder.
        rows: the (line number, line) pairs of docs/ROUND.md.

    Returns:
        the finding lines.
    """
    n, found = next(((n, m) for n, line in reversed(rows) if (m := REVIEW.match(line.strip()))), (1, None))   # the last one counts
    if not found:
        return [f"{NOTES}:1: no line `{REVIEW_HINT}`: a session that did not build this round checks it before BUILD READY"]
    out, sha = [], found.group("sha")
    if found.group("by").strip().casefold() == found.group("built").strip().casefold():
        out.append(f"{NOTES}:{n}: the session that built the round cannot review it")
    if _git(root, "merge-base", "--is-ancestor", sha, "HEAD")[0]:
        return [*out, f"{NOTES}:{n}: the commit {sha} is not in this branch"]
    page = _seen((root / GO).read_text(encoding="utf-8"))
    paths = sorted({GO, *_round_scripts(root, _number(page)), *SCRIPT_NAMED.findall(page)})
    late = _git(root, "diff", "--name-only", sha, "--", *paths)[1].split()

    def without(text):
        """The lines of docs/ROUND.md that are not the review line."""
        return [line.rstrip() for line in text.splitlines() if line.strip() and not line.startswith("Round review:")]
    if without(_git(root, "show", f"{sha}:{NOTES}")[1]) != without((root / NOTES).read_text(encoding="utf-8")):
        late.append(NOTES)
    if late:
        out.append(f"{NOTES}:{n}: changed after the review of {sha}: {', '.join(late)}. Review the round again")
    return out


def asked_findings(root):
    """(i) to (l): the round does what the Administrator asked for, with the inputs that people have, and another session checked it.

    Args:
        root: the repo folder.

    Returns:
        the finding lines.
    """
    page, out = _seen((root / GO).read_text(encoding="utf-8")), []
    mine = _number(page)
    guides = [_seen(text) for _, number, _, text in round_files(root, slots(root)) if text and number == mine]
    steps = "\n".join([*page.splitlines()[:_older(page, mine)], *guides])
    test = _test_text(root, slots(root).get("skip test", ""))
    if test is None or "SKIP" not in test:
        out.append(f"{PROJECT}:1: the `Skip test` slot names no test file with a skipped step: prove that the results do not say PASSED then")
    if not (root / NOTES).is_file():
        out.append(f"{NOTES}:1: no such file: it holds the words of the Administrator, the inputs, the test table, the results and the review")
    lines, _ = round_lines((root / NOTES).read_text(encoding="utf-8") if (root / NOTES).is_file() else "")
    rows = [(n, line) for n, line, kind in lines if kind == "text"]
    template = [line for _, line, kind in lines if kind == "template"]
    return out + words_findings(root, rows, template) + input_findings(root, rows, steps) + review_findings(root, rows)


def cleanup_findings(root):
    """(h): the round removes what it made, says so on the screen and in the results, and a test proves it on a stand-in.

    Args:
        root: the repo folder.

    Returns:
        the finding lines.
    """
    page = _seen((root / GO).read_text(encoding="utf-8"))
    conf, out = slots(root), []
    src, _ = source_text(root, ticks(conf.get("round sources")) or ticks(conf.get("paste path")))
    out += [f"{GO}:1: the round sources do not print `{line}`: the last step of a round removes what the round made, and says so"
            for line in (CLEAN, STAYS) if line not in src]
    both = [round_lines((root / name).read_text(encoding="utf-8"))[0] for name in (GO, NOTES) if (root / name).is_file()]
    if not any(kind == "template" and re.search(r"\bclean-up\b", line, re.IGNORECASE) for lines in both for _, line, kind in lines):
        out.append(f"{GO}:1: the results template has no Clean-up line")
    tests = ticks(conf.get("clean-up test"))
    if not tests or not all((root / t).is_file() for t in tests):
        out.append(f"{PROJECT}:1: the `Clean-up test` slot names no test file that exists: a test runs the round on a stand-in and compares before and after")
    out += [f"{GO}:{n}: the round removes its items itself: do not leave that to the person"
            for n, line in enumerate(page.splitlines(), 1) if BY_HAND.search(line) or (STEP.match(line) and BY_STEP.search(line))]
    return out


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


HEADER = "Updated: 2026-12-20 (Round R3, Anax engine-v90, kit 2.4.0, build abcd1234)."
_ONE = GOOD_GO.split("## Round 2", 1)[0].replace("| PDF time | none yet | not tested this round: needs a PDF site | - |\n", "").replace(
    "1. Press `F5`.", "1. On the page [Kestrel.txt](paste/Kestrel.txt), click **Copy raw file**. Paste it in ISE. Press `F5`.").replace(
    "LABELS_FOUND: <count>\n", "LABELS_FOUND: <count>\nClean-up: <state>\n").replace("Goal:", HEADER + "\n\nGoal:", 1)
_CUT = [_ONE.index("| Finding"), _ONE.index("### Part A"), _ONE.index("### Results")]
PAGE_GO = _ONE[:_CUT[0]] + _ONE[_CUT[1]:_CUT[2]]
FORMS = ("https://usaf.dps.mil/sites/example", "https://usaf.dps.mil/teams/example", "https://usaf.dps.mil/teams/example/Shared%20Documents",
         "https://dod.teams.microsoft.us/l/team/example?groupId=1", "https://dod.teams.microsoft.us/l/channel/example/General?groupId=1")
PAGE_NOTES = f"""# Kestrel: notes

## Round 3

{HEADER}

| The Administrator's words | Step | Proof |
|---|---|---|
| "it has to go on after a stop" (2026-12-19) | `RESUME_S` | `tests/Resume.Tests.ps1` |

{NO_INPUT}

{_ONE[_CUT[0]:_CUT[1]]}{_ONE[_CUT[2]:]}
"""
SITE_ROW = "| Input | Forms | Test |\n|---|---|---|\n| Site address | " + ", ".join(f"`{f}`" for f in FORMS) + " | `tests/Site.Tests.ps1` |"
PAGE_SRC = GOOD_SRC + f"Write-Host '{CLEAN}'\nWrite-Host '{STAYS} '\n"
PAGE_PROJECT = GOOD_PROJECT + "| Clean-up test | `tests/Cleanup.Tests.ps1` |\n| Skip test | `tests/Skip.Tests.ps1` |\n"\
                "| Resume test | `tests/Test-Resume.ps1` |\n"
PAGE_FILES = {"paste/Kestrel.txt": "Kestrel, build abcd1234\n", "tests/Cleanup.Tests.ps1": "# test\n", "tests/Skip.Tests.ps1": "# SKIP\n",
              "tests/Test-Resume.ps1": "# test\n", "tests/ps51_suites.txt": "tests/Test-Resume.ps1\n",
              "tests/Resume.Tests.ps1": "# test\n", "tests/Site.Tests.ps1": "\n".join(FORMS) + "\n"}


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


def _current_cases():
    """Return the cases of (f): (name, go.md, {path: text} of the other round files, expected finding text or None for PASS).

    Returns:
        The cases.
    """
    go = GOOD_GO.replace("Goal:", HEADER + "\n\nGoal:")
    app = "function A {}\n  and saves its results in Rounds\\R03, then stops.\n$buildId = 'abcd1234'\n"
    three = {"rounds/Kestrel-round-3.txt": "Kestrel, build abcd1234 (generated)\n"}
    four = {"rounds/Kestrel-round-4.txt": "Kestrel, build beef0004 (generated)\n"}
    page = "# Kestrel: Round 4\n\n" + HEADER.replace("R3", "R4").replace("abcd1234", "beef0004") + "\n\n1. Press `F5`.\n"
    closed = go.replace("Goal:", "**Status:** Round 3 passed on 2026-12-21. You have no test round to do now.\n\nGoal:", 1)
    steps = "# Kestrel\n\n" + "".join(line + "\n" for line in GOOD_GO.splitlines() if STEP.match(line))
    guide = "# Kestrel Round R03 (engine-v90, build abcd1234)\n\n1. Open the app.\n"
    linked = go.replace("### Part A", "Guide: [the steps](rounds/r3/go.md)\n\n### Part A")
    copied = "# Kestrel Round R03 (engine-v90, build abcd1234)\n\n" + steps.split("\n", 2)[2]
    return [
        ("the round and its script", go, three, None),
        ("an app bundle with the round in its first lines", go, {"src/Round.psm1": app + GOOD_SRC}, None),
        ("no other round file", go, {}, None),
        ("an old round page stays as a record", go, {"docs/ROUND-2.md": page.replace("4", "2")}, None),
        ("the page of the next round", go, {"docs/ROUND-4.md": page}, "docs/ROUND-4.md is Round 4"),
        ("the script of the next round", go, four, "rounds/Kestrel-round-4.txt is Round 4"),
        ("the guide of the next round", go, {"rounds/r4/go.md": page}, "rounds/r4/go.md is Round 4"),
        ("an app bundle of the next round", go, {"src/Round.psm1": app.replace("R03", "R04") + GOOD_SRC}, "src/Round.psm1 is Round 4"),
        ("another build of the script", go, {"rounds/Kestrel-round-3.txt": "Kestrel, build 0badc0de (generated)\n"}, "is build 0badc0de"),
        ("another build of the app bundle", go, {"src/Round.psm1": app.replace("abcd1234", "0badc0de") + GOOD_SRC}, "is build 0badc0de"),
        ("the header names a build that no script has", go + "\n0badc0de\n",
         {"rounds/Kestrel-round-3.txt": "Kestrel, build 0badc0de (generated)\n"}, "no script of this round has that build"),
        ("the build only in a comment", go.replace("abcd1234", "abcd9999") + "<!-- abcd1234 -->\n", three, "is build abcd1234"),
        ("the header of one round, the heading of another", go.replace("(Round R3", "(Round R4"), {}, "first round heading says Round 3"),
        ("no round now, and it passed", closed, three, None),
        ("a closed round keeps its page and its script as a record", closed.replace("build abcd1234", "build beef0009"),
         {"docs/ROUND-3.md": page.replace("R4", "R3"), "rounds/Kestrel-round-3.txt": "Kestrel, build beef0004 (generated)\n",
          "src/Round.psm1": "Kestrel, build beef0009 (generated)\n"}, None),
        ("a passed round with no \"no round\" text is not closed", go.replace("Goal:", "Send the e-mail when Round 3 passed.\n\nGoal:", 1),
         {"rounds/Kestrel-round-3.txt": "Kestrel, build beef0004 (generated)\n"}, "is build beef0004"),
        ("the words of a closed round in a sentence do not close it", go.replace("Goal:", "After Round 3 passed, you have no test round to do.\n\nGoal:", 1),
         {"rounds/Kestrel-round-3.txt": "Kestrel, build beef0004 (generated)\n"}, "is build beef0004"),
        ("no round now, and no result", closed.replace("Round 3 passed", "Round 2 passed"), three, "there is no round"),
        ("no round now, and a newer script", closed, three | four, "does not say \"Round 4 passed\""),
        ("the steps are in both pages", go, {"docs/ROUND-3.md": steps}, None),
        ("a step only in docs/ROUND-3.md", go, {"docs/ROUND-3.md": steps + "5. Close the window.\n"}, "1 numbered steps of docs/ROUND-3.md"),
        ("a link to docs/ROUND-3.md is not its steps", go + "[steps](docs/ROUND-3.md)\n", {"docs/ROUND-3.md": "# Round 3\n\n1. Open the app.\n"},
         "1 numbered steps of docs/ROUND-3.md"),
        ("a link to a guide under rounds/ is not its steps", linked, {"rounds/r3/go.md": guide}, "1 numbered steps of rounds/r3/go.md"),
        ("a guide under rounds/ with the same steps", go, {"rounds/r3/go.md": copied}, None),
        ("a guide under rounds/ with no link", go, {"rounds/r3/go.md": guide}, "1 numbered steps of rounds/r3/go.md"),
    ]


def _page_cases():
    """Return the cases of (g) and (h): (name, go.md, {path: text} of the files that differ, expected finding text or None for PASS).

    Returns:
        The cases.
    """
    link = "[Kestrel.txt](https://github.com/example/kestrel/blob/main/paste/Kestrel.txt)"
    ask = PAGE_GO.replace("[Kestrel.txt](paste/Kestrel.txt)", "`paste/Kestrel.txt`")
    closed = PAGE_GO.replace("Goal:", "**Status:** Round 3 passed on 2026-12-21. You have no test round to do now.\n\nGoal:", 1)
    table = PAGE_NOTES[PAGE_NOTES.index("| Finding"):PAGE_NOTES.index("### Results")]
    return [
        ("a page with its link and its clean-up", PAGE_GO, {}, None),
        ("a full address of this repo", PAGE_GO.replace("[Kestrel.txt](paste/Kestrel.txt)", link), {}, None),
        ("the script only in code marks", ask, {}, "no numbered step has a clickable link to paste/Kestrel.txt"),
        ("the step that copies has no link", ask, {}, "it has no link to the script"),
        ("the link stands above the steps", ask.replace("Goal:", "[Kestrel.txt](paste/Kestrel.txt)\n\nGoal:", 1), {}, "no numbered step has a clickable link"),
        ("a script of this round that the page does not name", PAGE_GO, {"rounds/Kestrel-round-3.txt": "Kestrel, build abcd1234\n"},
         "clickable link to rounds/Kestrel-round-3.txt"),
        ("a link to a file that is not there", PAGE_GO.replace("paste/Kestrel.txt", "paste/Kestrle.txt"), {}, "which is not in the repo"),
        ("a list of files that nobody runs", PAGE_GO.replace("### Part A", "## Files that you do not run\n\n### Part A"), {}, "not tested or not run"),
        ("a line that is not tested", PAGE_GO.replace("### Part A", "PDF: not tested this round.\n\n### Part A"), {}, "not tested or not run"),
        ("do not run it as administrator is a step", PAGE_GO.replace("Press `F5`.", "Press `F5`. Do not run it as administrator."), {}, None),
        ("an older round below", PAGE_GO + "\n## Round 2: old\n\nIt passed.\n", {}, "an older round"),
        ("a list of older rounds", PAGE_GO + "\n### Done\n\n- **R02** (2026-12-01): passed.\n", {}, "an older round"),
        ("a heading of older rounds", PAGE_GO + "\n## Earlier rounds\n", {}, "an older round"),
        ("what changed since an older round is no older round",
         PAGE_GO.replace("### Part A", "### What changed since the last round (Round R2)\n\n### Part A"), {}, None),
        ("a step ID is no older round", PAGE_GO.replace("### Part A", "- **R05 Update by paste** (10 min): you paste it.\n\n### Part A"), {}, None),
        ("a step that deletes a list", PAGE_GO.replace("You do not need to stay at the window.", "Then delete the 2 test lists."), {}, "do not leave that"),
        ("a step that deletes a file by its name", PAGE_GO.replace("You do not need to stay at the window.", "Delete `R3.txt` from Downloads."), {},
         "do not leave that"),
        ("a step that keeps a list", PAGE_GO.replace("You do not need to stay at the window.", "Do not delete the list."), {}, None),
        ("a step that never deletes a list", PAGE_GO.replace("You do not need to stay at the window.", "Never delete the list."), {}, None),
        ("a file that goes out of the e-mail", PAGE_GO.replace("You do not need to stay at the window.", "Remove that file from the e-mail."), {}, None),
        ("the second part of this round", PAGE_GO + "\n## Round 3, part 2\n\n- R3 goes on.\n", {}, None),
        ("the results template on the page", PAGE_GO + PAGE_NOTES[PAGE_NOTES.index("### Results"):], {}, "the results template is not for the person"),
        ("the test table on the page", PAGE_GO + table, {}, "the test table is not for the person"),
        ("a skipped step can pass", PAGE_GO + "\nThe first line can say PASSED when you skipped steps.\n", {}, "may not say PASSED"),
        ("no clean-up in the script", PAGE_GO, {"src/Round.psm1": GOOD_SRC}, f"do not print `{CLEAN}`"),
        ("no line for the items that stay", PAGE_GO, {"src/Round.psm1": PAGE_SRC.replace(STAYS, "Clean-up failed")}, f"do not print `{STAYS}`"),
        ("no clean-up in the results", PAGE_GO, {NOTES: PAGE_NOTES.replace("Clean-up: <state>\n", "")}, "no Clean-up line"),
        ("no clean-up test", PAGE_GO, {PROJECT: GOOD_PROJECT}, "`Clean-up test` slot"),
        ("a clean-up test that is not there", PAGE_GO, {PROJECT: PAGE_PROJECT.replace("Cleanup.", "Gone.")}, "`Clean-up test` slot"),
        ("the person deletes it", PAGE_GO.replace("### Part A", "You can delete them after the round.\n\n### Part A"), {}, "do not leave that to the person"),
        ("a closed round is a record", closed, {"src/Round.psm1": GOOD_SRC, PROJECT: GOOD_PROJECT, NOTES: None}, None),
    ]


def _bundle(rows, steps=("T01 Part one", "T02 Part two"), files=("Kestrel-T01.ps1",), text="", bodies=None, shared=None):
    """Return the text of a small Anax bundle in the form that the engine build writes.

    Args:
        rows: (name, mode, step numbers, uninstall step numbers) of each row.
        steps: the step names; each runs Kestrel-T01.ps1.
        files: the embedded script files.
        text: more lines.
        bodies: {file: more lines of its text}.
        shared: {key: the lines of a part that files share}.

    Returns:
        The text.
    """
    bodies = bodies or {}
    note = [f"File {n} of {len(files)}: T01\\{f} (from scripts/gov/{f}, sha256 0)" for n, f in enumerate(files, 1)]
    out = ["Kestrel, build abcd1234", *(f"#   line 14549    {line}" for line in note)]
    out += [f"$shared['{key}'] = (@(\n{lines}\n))" for key, lines in (shared or {}).items()] + ["$files = @()"]
    for n, f in enumerate(files, 1):   # as the build writes it: the name is in the note, in the help of the file itself, and in $known
        out += [f"# ---- {note[n - 1]}",
                f"$files += @{{ Dir = 'T01'; Name = '{f}'; Kind = 'text'; Sha = '0'; Data = (@(", f"'  Run: {f}'", *bodies.get(f, ()), ") -join \"`n\") }"]
    out += [f"$steps += @{{ Name = '{s}'; Title = 'A title'; Dir = 'T01'; File = 'Kestrel-T01.ps1'; Note = '' }}" for s in steps]
    out += [f"$apps += @{{ Name = '{name}'; Summary = 'Runs its parts'; Steps = @({runs}); Mode = '{mode}'; Uninstall = @({gone}) }}"
            for name, mode, runs, gone in rows]
    return "\n".join([*out, "$known = @(" + ", ".join(f"'{f}'" for f in files) + ")", text, ""])


def _row_cases():
    """Return the cases of (m), in the form of _page_cases.

    Returns:
        The cases.
    """
    app, own = ("Kestrel", "deploy", "0", "1"), ("Kestrel R3", "test", "0, 1", "")
    script = "paste/Kestrel.txt"
    return [(f"rows, {name}", PAGE_GO, {script: text}, want) for name, text, want in [
        ("the app and one round row", _bundle([app, own]), None),
        ("the round row has the word Round", _bundle([app, ("Kestrel Round R03 E2E", "test", "0, 1", "")]), None),
        ("a name with a quote mark", _bundle([("Kestrel''s desk", "deploy", "0", ""), own]), None),
        ("a script with no list", "Kestrel, build abcd1234\n# Round 2 found this fault.\n", None),
        ("a comment about an older round", _bundle([app, own], text="# Round R2 found this fault."), None),
        ("a round of three rows", _bundle([app, own, ("Kestrel R3 E-Mail", "test", "0", ""), ("Kestrel R3 Clean-Up", "test", "1", "")]),
         "3 rows that are not for an installation"),
        ("a test row beside the round", _bundle([own, ("Kestrel Walkthrough", "test", "0", "")]), "2 rows that are not for an installation"),
        ("a test app beside the round", _bundle([("Kestrel Update Test", "deploy", "0", ""), own]), "2 rows that are not for an installation"),
        ("an older round is still a row", _bundle([app, own, ("Kestrel R2", "test", "0", "")]), "parts of another round: Kestrel R2"),
        ("a file of an older round", _bundle([app, own], files=("Kestrel-T01.ps1", "Kestrel-Round-R02.ps1")), "parts of another round: Kestrel-Round-R02.ps1"),
        ("steps of an older round that no row uses", _bundle([app, own], steps=("T01 Part one", "T02 Part two", "T09 Old part")),
         "1 steps that no row uses (T09 Old part)"),
        ("a script file of an older round that nothing names", _bundle([app, own], files=("Kestrel-T01.ps1", "Kestrel-T09-old-r1.ps1")),
         "that nothing in use names (Kestrel-T09-old-r1.ps1)"),
        ("a script file that a file in use loads",
         _bundle([app, own], files=("Kestrel-T01.ps1", "Kestrel-Lib.ps1"), bodies={"Kestrel-T01.ps1": ("'. ./Kestrel-Lib.ps1'",)}), None),
        ("an old script file in the clean-up list of the build", _bundle(
            [app, own], files=("Kestrel-T01.ps1", "Kestrel-T09-old-r1.ps1"),
            text="$cleanup += @{ Path = 'T09\\Kestrel-T09-old-r1.ps1' }\n$cleanup += @{ Path = 'T09\\Kestrel-T09-*-r1.ps1' }"),
         "names (Kestrel-T09-old-r1.ps1)"),
        ("an old script file that a data file with another bundle names", _bundle(
            [app, own], files=("Kestrel-T01.ps1", "Kestrel-T09-old-r1.ps1", "next.json"),
            bodies={"next.json": ("'  \"# ---- File 2 of 2: T09\\\\Kestrel-T09-old-r1.ps1 (from x)\",'",)}), "names (Kestrel-T09-old-r1.ps1)"),
        ("two old script files that name each other", _bundle([app, own], files=("Kestrel-T01.ps1", "Kestrel-T08.ps1", "Kestrel-T09.ps1"), bodies={
            "Kestrel-T08.ps1": ("'. ./Kestrel-T09.ps1'",), "Kestrel-T09.ps1": ("'Kestrel-T08.ps1'",)}), "names (Kestrel-T08.ps1; Kestrel-T09.ps1)"),
        ("two old script files in a part that only they share", _bundle(
            [app, own], files=("Kestrel-T01.ps1", "Kestrel-T08.ps1", "Kestrel-T09.ps1"), shared={"run-1": "'Kestrel-T08.ps1 and Kestrel-T09.ps1'"},
            bodies={"Kestrel-T08.ps1": ("'# @@SHARED run-1@@'",), "Kestrel-T09.ps1": ("'# @@SHARED run-1@@'",)}), "names (Kestrel-T08.ps1; Kestrel-T09.ps1)"),
        ("a part that a file in use shares names a file", _bundle(
            [app, own], files=("Kestrel-T01.ps1", "Kestrel-Lib.ps1"), shared={"run-1": "'. ./Kestrel-Lib.ps1'"},
            bodies={"Kestrel-T01.ps1": ("'# @@SHARED run-1@@'",)}), None),
        ("files that a pattern or a name with no ending loads", _bundle(
            [app, own], files=("Kestrel-T01.ps1", "Kestrel.Lib.ps1", "Reader.psm1"),
            bodies={"Kestrel-T01.ps1": ("'Get-ChildItem Kestrel.*.ps1'", "'$m = @(''Reader'')'")}), None),
        ("a pattern for each script names no file", _bundle(
            [app, own], files=("Kestrel-T01.ps1", "Kestrel-T09.ps1"), bodies={"Kestrel-T01.ps1": ("'Get-ChildItem *.ps1'",)}), "names (Kestrel-T09.ps1)"),
        ("a file with the word Round and an older number",
         _bundle([app, own], files=("Kestrel-T01.ps1", "KestrelRound2.ps1")), "another round: KestrelRound2.ps1"),
        ("a file with the number of an older round", _bundle([app, own], files=("Kestrel-T01.ps1", "Kestrel-R02.ps1")), "another round: Kestrel-R02.ps1"),
        ("a revision and a picture are no round", _bundle([app, own], files=("Kestrel-T01.ps1", "Kestrel-form-r2.json", "background1.png")), None),
        ("only the app", _bundle([app]), "no script has a row with the number of this round (R3)"),
        ("the row has no round number", _bundle([app, ("Kestrel test", "test", "0, 1", "")]), "no script has a row with the number"),
    ]]


def _once_cases():
    """Return the cases of the one exception of (m), and of a round in two scripts, in the form of _page_cases.

    Returns:
        The cases.
    """
    app, own, more = ("Kestrel", "deploy", "0", "1"), ("Kestrel R3", "test", "0, 1", ""), "rounds/Kestrel-round-3.txt"
    page = PAGE_GO.replace("[Kestrel.txt](paste/Kestrel.txt)", f"[Kestrel.txt](paste/Kestrel.txt) and [more]({more})")
    update = ("Anax Update Test", "deploy", "0", "1")
    five = {NOTES: PAGE_NOTES.replace("Round R3", "Round R5").replace("## Round 3", "## Round 5")}
    page5 = PAGE_GO.replace("Round R3", "Round R5").replace("## Round 3", "## Round 5")
    return [
        ("a round in two scripts", page, {"paste/Kestrel.txt": _bundle([app, own]), more: _bundle([("Kestrel R3 E-Mail", "test", "0, 1", "")])},
         "2 rows that are not for an installation"),
        ("the same round row in two scripts", page, {"paste/Kestrel.txt": _bundle([app, own]), more: _bundle([own])}, "rows that are not for an installation"),
        ("a second script with only the app", page, {"paste/Kestrel.txt": _bundle([app, own]), more: _bundle([app])}, None),
        ("once: Round R05 of Anax", page5, five | {"paste/Kestrel.txt": _bundle([update, ("Anax Round R05", "test", "0", "")])}, None),
        ("once: a third row", page5, five | {
            "paste/Kestrel.txt": _bundle([update, ("Anax Round R05", "test", "0", ""), ("Anax Round R05 Mail", "test", "1", "")])},
         "3 rows that are not for an installation"),
        ("once: the next round of Anax", PAGE_GO, {"paste/Kestrel.txt": _bundle([update, ("Anax Round R3", "test", "0", "")])},
         "2 rows that are not for an installation"),
        ("once: these names in another round", PAGE_GO, {"paste/Kestrel.txt": _bundle([update, ("Anax Round R05", "test", "0", "")])},
         "2 rows that are not for an installation"),
    ]


def _asked_cases():
    """Return the cases of (i) to (l) and (n), in the form of _page_cases.

    Returns:
        The cases.
    """
    site = PAGE_GO.replace("Sign in with your CAC.", "Paste the address of your site.")
    notes = PAGE_NOTES.replace(NO_INPUT, SITE_ROW)
    said = PAGE_NOTES.replace("it has to go on after a stop", "stop asking me to watch for the progress bar")
    typed = notes.replace(SITE_ROW, SITE_ROW + "\n| SharePoint list name | `Role list` | `tests/Resume.Tests.ps1` |")
    fake = "function Assert-Host($Url) { if ($Url -notlike 'https://usaf.dps.mil/sites/*') { throw 'wrong host' } }\n"
    return [
        ("no docs/ROUND.md", PAGE_GO, {NOTES: None}, "no such file"),
        ("no words of the Administrator", PAGE_GO, {NOTES: PAGE_NOTES.replace("| The Administrator's words", "| Request")}, "what was asked for"),
        ("a request in our own words", PAGE_GO, {NOTES: PAGE_NOTES.replace('"it has to go on after a stop"', "resume works")}, "no quote"),
        ("a request with no step", PAGE_GO, {NOTES: PAGE_NOTES.replace("| `RESUME_S` | `tests", "| | `tests")}, "no step that tests it"),
        ("a request with a step that is not in the results", PAGE_GO, {NOTES: PAGE_NOTES.replace("| `RESUME_S` | `tests", "| `TEAMS` | `tests")},
         "no step that tests it"),
        ("a request with no proof", PAGE_GO, {NOTES: PAGE_NOTES.replace("`tests/Resume.Tests.ps1`", "seen")}, "the proof names no test file"),
        ("a proof that is not there", PAGE_GO, {NOTES: PAGE_NOTES.replace("Resume.Tests", "Gone.Tests")}, "the proof names no test file"),
        ("no word about the inputs", PAGE_GO, {NOTES: PAGE_NOTES.replace(NO_INPUT, "")}, "no table `| Input"),
        ("a site with the forms that people have", site, {NOTES: notes}, None),
        ("the page asks for a site, and the notes say nothing is typed", site, {}, "has no row for it"),
        ("no /teams/ address", site, {NOTES: notes.replace(f"`{FORMS[1]}`, ", "")}, "no form is a /teams/ address"),
        ("no link of a channel", site, {NOTES: notes.replace(f", `{FORMS[4]}`", "")}, "no form is the copied Teams link of a channel"),
        ("a form that the test does not use", site, {NOTES: notes, "tests/Site.Tests.ps1": "\n".join(FORMS[:4])}, "the test does not use the form"),
        ("an input test that is not there", site, {NOTES: notes, "tests/Site.Tests.ps1": None}, "the row names no test file"),
        ("an input with no forms", PAGE_GO, {NOTES: notes.replace("Site address", "File path").replace("`http", "http").replace("`,", ",").replace(
            "` | `tests", " | `tests")}, "no forms"),
        ("a stand-in that takes only /sites/", site, {NOTES: notes, "tests/fake/Fake.psm1": fake}, "tests/fake/Fake.psm1:1: this stand-in"),
        ("the same stand-in with a pattern", site, {NOTES: notes, "tests/fake/Fake.psm1": "if ($u -notmatch '^https://usaf\\.dps\\.mil/sites/') { throw }\n"},
         "this stand-in"),
        ("the same stand-in in Python", site, {NOTES: notes, "tests/fake.py": "ok = url.startswith('https://usaf.dps.mil/sites/')\n"}, "this stand-in"),
        ("the same stand-in with any host", site, {NOTES: notes, "tests/fake/Fake.psm1": "if ($u -match '^https://[^/]+/sites/([^/?#]+)/?$') { 1 }\n"},
         "this stand-in"),
        ("a call of a test with one address", site, {NOTES: notes, "tests/A.ps1": "Test-SiteUrl 'https://usaf.dps.mil/sites/'\n"}, None),
        ("a test that compares one address", site, {NOTES: notes, "tests/A.ps1": "$x -match 'https://usaf.dps.mil/sites/example'\n"}, None),
        ("words of the Administrator with words that a page may not have", PAGE_GO, {NOTES: said}, None),
        ("the name of a list is not a site", site, {NOTES: typed, "tests/Resume.Tests.ps1": "Role list\n"}, None),
        ("no test of a skipped step", PAGE_GO, {"tests/Skip.Tests.ps1": "# test\n"}, "`Skip test` slot"),
        ("no skip slot", PAGE_GO, {PROJECT: PAGE_PROJECT.replace("Skip test", "Notes")}, "`Skip test` slot"),
        ("no resume slot", PAGE_GO, {PROJECT: PAGE_PROJECT.replace("Resume test", "Notes")}, "`Resume test` slot"),
        ("a resume test that is not there", PAGE_GO, {"tests/Test-Resume.ps1": None}, "`Resume test` slot"),
        ("a resume test that Windows PowerShell does not run", PAGE_GO, {PROJECT: PAGE_PROJECT.replace("Test-Resume.ps1", "Skip.Tests.py")},
         "`Resume test` slot"),
        ("a resume test that another workflow starts", PAGE_GO, {"tests/ps51_suites.txt": "by: .github/workflows/w.yml tests/Test-Resume.ps1\n"},
         "`Resume test` slot"),
        ("a resume test that the ps51 job does not start", PAGE_GO, {"tests/ps51_suites.txt": "# none\n"}, "`Resume test` slot"),
    ]


def _resume_log(result, end="PASS", start="Running suite tests/Test-Resume.ps1 ..."):
    """Return the log of a ps51 job: another suite with its result, the resume test, one more suite.

    Args:
        result: the last line of the resume test.
        end: PASS or FAIL, as the job writes it.
        start: the line that the job writes before the test.

    Returns:
        the text.
    """
    lines = ["Running suite tests/Test-Other.ps1 ...", "OTHER pass=9 fail=0", "PASS tests/Test-Other.ps1", start, "PASS part 1", result,
             f"{end} tests/Test-Resume.ps1", "Running suite tests/Test-Last.ps1 ...", "LAST pass=3 fail=0", "PASS tests/Test-Last.ps1",
             "PS51 SUITES RUN 3"]
    return "\n".join("2026-12-30T20:50:59.9588741Z " + line for line in lines)


def _resume_cases(old, built, head):
    """Return the cases of --resume: (name, {commit: [(how its job ended, its log)]}, the expected text; with ! it must fail).

    Args:
        old: a commit with another build.
        built: the first commit with this build.
        head: the last commit; it has the same build.

    Returns:
        The cases.
    """
    log = _resume_log
    good, bad = log("ROUND PLAY pass=26 fail=0"), log("ROUND PLAY pass=24 fail=2", "FAIL")
    return [
        ("the job of HEAD", {head: [("success", good)]}, "pass=26 fail=0"),
        ("the job of the same build, before a change of the notes", {built: [("success", good)]}, "pass=26 fail=0"),
        ("another count of cases", {head: [("success", log("ROUND PLAY pass=9 fail=0"))]}, "pass=9 fail=0"),
        ("only the job of an older build", {old: [("success", good)]}, "!no finished ps51 job for this build"),
        ("no job", {}, "!no finished ps51 job for this build"),
        ("a job that runs now", {head: [(None, "")]}, "!no finished ps51 job for this build"),
        ("a cancelled job", {head: [("cancelled", "")]}, "!no finished ps51 job for this build"),
        ("a failed test", {head: [("failure", bad)]}, "!did not pass on this build"),
        ("a failed test after a pass of the same build", {built: [("success", good)], head: [("failure", bad)]}, "!did not pass on this build"),
        ("a new run after a failed one", {head: [("failure", bad), ("success", good)]}, "pass=26 fail=0"),
        ("a result line with a failure in a green job", {head: [("success", log("ROUND PLAY pass=24 fail=2"))]}, "!did not pass on this build"),
        ("no case ran", {head: [("success", log("ROUND PLAY pass=0 fail=0"))]}, "!did not pass on this build"),
        ("no result line", {head: [("success", log("done"))]}, "!did not pass on this build"),
        ("the job did not start the test", {head: [("success", log("ROUND PLAY pass=26 fail=0", start="tests/Test-Resume.ps1"))]},
         "!did not pass on this build"),
        ("a log that is gone", {head: [("success", None)]}, "!is not readable"),
        ("a job that ran too long, after a pass of the same build", {built: [("success", good)], head: [("timed_out", "")]}, "!did not pass on this build"),
        ("a job that started no suite, because only pages changed", {built: [("success", good)], head: [("success", "docs only")]}, "pass=26 fail=0"),
        ("only jobs that started no suite", {head: [("success", "docs only")]}, "!select Re-run on it"),
        ("GitHub gives an error", {built: [("success", good)], head: 500}, "!GitHub did not give the checks"),
        ("GitHub does not have the last commit yet", {built: [("success", good)], head: 422}, "pass=26 fail=0"),
    ]


def _hub(jobs):
    """Return a stand-in for GitHub: the check runs of a commit, or the log of a job. A newer job of another workflow is always there.

    Args:
        jobs: {commit: [(how its job ended, its log)], or the number of an error}.

    Returns:
        a function that takes a path of the REST API and gives (True or False, the text).
    """
    logs = {}

    def api(path):
        """Answer one call.

        Args:
            path: the path of the REST API.

        Returns:
            (True or False, the text).
        """
        if "/logs" in path:
            text = logs[int(path.split("/")[-2])]
            return text is not None, text or ""
        of = jobs.get(path.split("/")[4], [])
        if isinstance(of, int):
            return False, json.dumps({"message": "error", "status": str(of)})
        runs = [{"id": 99, "name": "ps51-core", "conclusion": "success", "html_url": "", "app": {"slug": "github-actions"}}]
        for n, (end, text) in enumerate(of, 1):
            logs[n] = text
            runs.append({"id": n, "name": "runner / ps51", "conclusion": end, "html_url": "https://github.com/example", "app": {"slug": "github-actions"}})
        return True, json.dumps({"total_count": len(runs), "check_runs": runs})
    return api


def _run_resume(tmp):
    """Run the cases of --resume on a repo with two builds and a stand-in for GitHub.

    Args:
        tmp: the temporary folder.

    Returns:
        (the number of cases, the number of wrong results).
    """
    root = _page_repo(tmp, "resume", PAGE_GO)
    who = ("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null")
    old = _git(root, "rev-parse", "HEAD")[1].strip()
    _git(root, "remote", "add", "origin", "https://github.com/example/kestrel.git")
    _write(root, {"paste/Kestrel.txt": "Kestrel, build 0a1b2c3d\n"})
    _git(root, *who, "commit", "-qam", "build 2")
    built = _git(root, "rev-parse", "HEAD")[1].strip()
    _write(root, {NOTES: PAGE_NOTES + "\nA later note.\n"})
    _git(root, *who, "commit", "-qam", "notes only")
    head = _git(root, "rev-parse", "HEAD")[1].strip()

    wrong, cases = 0, _resume_cases(old, built, head)
    for name, jobs, want in cases:
        ok, line = resume_result(root, _hub(jobs))
        if ok == want.startswith("!") or want.lstrip("!") not in line:
            wrong += 1
            print(f"FAIL resume result, {name}: want {want}, got {ok} {line}")
    more = [("a new file that is not committed", {"tests/helper.py": "x = 1\n"}, "not committed"),
            ("a file that the test starts, committed with no new run", None, "no finished ps51 job for this build")]
    done = {built: [("success", _resume_log("ROUND PLAY pass=26 fail=0"))]}
    _write(root, {GO: PAGE_GO.replace("Sign in with your CAC.", "Sign in with your card."), "docs/new folder/a b.md": "A page.\n"})
    _git(root, "add", "-A")
    _git(root, *who, "commit", "-qm", "a word in go.md, and a page with a space in its name")
    ok = resume_result(root, _hub(done))[0]
    _write(root, {"docs/new folder/c.md": "Not committed.\n"})
    ok = ok and resume_result(root, _hub(done))[0]
    _write(root, {GO: PAGE_GO.replace("paste/Kestrel.txt", "paste/Other.txt")})
    _git(root, "add", "-A")
    _git(root, *who, "commit", "-qm", "another link")
    if not ok or resume_result(root, _hub(done))[0]:
        wrong += 1
        print("FAIL resume result, go.md: a new word keeps the result, another link of a script does not")
    for name, files, want in more:
        if files:
            _write(root, files)
        else:
            _git(root, "add", "-A")
            _git(root, *who, "commit", "-qm", "helper")
        ok, line = resume_result(root, lambda path: (False, '{"status": "404"}'))
        if ok or want not in line:
            wrong += 1
            print(f"FAIL resume result, {name}: got {ok} {line}")
    return len(cases) + len(more) + 1, wrong


def _review_cases():
    """Return the cases of the REVIEW line: (name, the edit of docs/ROUND.md, {path: text} changed after the review, expected finding text or None).

    Returns:
        The cases.
    """
    return [
        ("reviewed, then only the line of the review", ("", ""), {}, None),
        ("another file changed after the review", ("", ""), {"README.md": "new\n"}, None),
        ("no review", ("Round review:", "Review:"), {}, "no line `Round review"),
        ("a second review after a change",
         ("\nRound review:", "\nRound review: PASS, by session A, built by session B, head 0badc0de\nRound review:"), {}, None),
        ("the builder is the reviewer", ("built by session B", "built by Session A"), {}, "cannot review it"),
        ("a commit that is not there", (", head ", ", head 0badc0de\nThe old head was "), {}, "is not in this branch"),
        ("the script changed after the review", ("", ""), {"paste/Kestrel.txt": "Kestrel, build abcd1234 b\n"}, "changed after the review"),
        ("the page changed after the review", ("", ""), {GO: PAGE_GO + "\nNew.\n"}, "changed after the review"),
        ("a request came after the review", ("it has to go on", "it has to run in Teams and go on"), {}, "docs/ROUND.md. Review the round again"),
    ]


def _run_pages(tmp):
    """Run the cases of _page_cases, _row_cases, _asked_cases and _review_cases.

    Args:
        tmp: the temporary folder.

    Returns:
        (the number of cases, the number of wrong results).
    """
    cases = _page_cases() + _row_cases() + _once_cases() + _asked_cases()
    todo = [(name, _page_repo(tmp, f"g{k}", go, files), want) for k, (name, go, files, want) in enumerate(cases)]
    for k, (name, (old, new), late, want) in enumerate(_review_cases()):
        root = _page_repo(tmp, f"r{k}", PAGE_GO, {})
        text = (root / NOTES).read_text(encoding="utf-8")
        _write(root, late | {NOTES: text.replace(old, new) if old else text})
        todo.append((name, root, want))
    wrong = 0
    for name, root, want in todo:
        found = check(root)[1] + round_findings(root) if open_round(root) else []
        if bool(found) if want is None else not any(want in f for f in found):
            wrong += 1
            print(f"FAIL page, {name}: want {want or 'PASS'}, got {found or 'PASS'}")
    return len(todo), wrong


def _run_builds(tmp):
    """Run the cases of only_build: the page of an older round, then an edit of it.

    Args:
        tmp: the temporary folder.

    Returns:
        (the number of cases, the number of wrong results).
    """
    page = "Updated: 2026-12-23 (Round R3, Anax engine-v94, kit 3.0.0, build 1a2b3c4d).\n1. Type `1610`.\n"
    cases = (
        ("a new build and date", page.replace("12-23", "12-30").replace("1a2b3c4d", "5e6f7a8b"), None, True),
        ("a new build with only digits", page.replace("1a2b3c4d", "11852273"), None, True),
        ("a new number in a step", page.replace("1610", "4394").replace("1a2b3c4d", "5e6f7a8b"), None, False),
        ("a round with the words table", page.replace("1a2b3c4d", "5e6f7a8b"), PAGE_NOTES, False),
    )
    wrong = 0
    for k, (name, new, notes, want) in enumerate(cases):
        root = _page_repo(tmp, f"b{k}", page, {NOTES: notes})
        _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        _write(root, {"go.md": new})
        if only_build(root, ["go.md", "paste/A.txt"]) != want:
            wrong += 1
            print(f"FAIL build, {name}: want {want}")
    return len(cases), wrong


def _write(root, files):
    """Write the files of a test repo; a file with the text None goes away.

    Args:
        root: the repo folder.
        files: {path: text}.
    """
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        if text is None:
            (root / path).unlink(missing_ok=True)
        else:
            (root / path).write_text(text, encoding="utf-8")


def _page_repo(tmp, name, go, files=None):
    """Make a repo that meets (g) to (n): the script, its source, the slots, the tests, docs/ROUND.md, a commit and its review line.

    Args:
        tmp: the temporary folder.
        name: the folder name of the repo.
        go: the text of go.md.
        files: {path: text} of the files that differ.

    Returns:
        The repo folder.
    """
    root = _repo(tmp, name, go, PAGE_PROJECT, PAGE_SRC)
    _write(root, PAGE_FILES | {NOTES: PAGE_NOTES} | (files or {}))
    who = ("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null")
    for args in (("init", "-q"), ("add", "-A"), (*who, "commit", "-qm", "round")):
        _git(root, *args)
    if (root / NOTES).is_file():
        head = _git(root, "rev-parse", "HEAD")[1].strip()
        with (root / NOTES).open("a", encoding="utf-8") as fh:
            fh.write(f"\nRound review: PASS, by session A, built by session B, head {head}\n")
    return root


def _run_current(tmp):
    """Run the cases of _current_cases, and the command for a new round page and for a deleted go.md.

    Args:
        tmp: the temporary folder.

    Returns:
        (the number of cases, the number of wrong results).
    """
    wrong, cases = 0, _current_cases()
    for k, (name, go, files, want) in enumerate(cases):
        root = _repo(tmp, f"f{k}", go)
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")
        found = current_findings(root)
        if bool(found) if want is None else not any(want in f for f in found):
            wrong += 1
            print(f"FAIL current round, {name}: want {want or 'PASS'}, got {found or 'PASS'}")
    old = _repo(tmp, "f-old", GOOD_GO)
    (old / "docs").mkdir()
    (old / "docs/ROUND-4.md").write_text("# Round 4\n", encoding="utf-8")
    for root, path in ((old, "docs/ROUND-4.md"), (_repo(tmp, "f-gone", None), GO)):
        (pathlib.Path(tmp) / "changed").write_text(path + "\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            code = main([str(root), "--changed", str(pathlib.Path(tmp) / "changed")])
        if code != 1:
            wrong += 1
            print(f"FAIL current round, only {path} changed: exit {code}, want 1")
    return len(cases) + 2, wrong


def _run_triggers(good, old):
    """Run the cases of should_run: which changed paths start the round gate.

    Args:
        good: a repo folder whose go.md has a size line.
        old: a repo folder whose go.md has no size line.

    Returns:
        the number of failed cases.
    """
    failed = 0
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
    return failed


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
        more, bad = _run_current(tmp)
        pages, faults = _run_pages(tmp)
        builds, broken = _run_builds(tmp)
        results, lost = _run_resume(tmp)
        pairs, wrong = pairs + more + pages + builds + results, wrong + bad + faults + broken + lost
        good = _repo(tmp, "run", GOOD_GO)
        old = _repo(tmp, "old", GOOD_GO.replace("**Size:** 20 minutes, 4 steps", ""))
        failed += _run_triggers(good, old)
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
        short = (" (Round R3, Anax engine-v90, kit 2.4.0, build abcd1234).", " (Round 3).")
        cmd = _page_repo(tmp, "cmd", PAGE_GO.replace(*short), {NOTES: PAGE_NOTES.replace(*short)})
        for changed_text, want in (("go.md\n", 1), ("paste/a.txt\nrounds/r3/a.md\n", 0)):   # the whole command
            (pathlib.Path(tmp) / "changed").write_text(changed_text, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code = main([str(cmd), "--changed", str(pathlib.Path(tmp) / "changed")])
            if code != want:
                failed += 1
                print(f"FAIL header with changed {changed_text!r}: exit {code}, want {want}")
    if failed + wrong:
        print(f"ROUND TEST FAIL: {failed + wrong} cases")
        return 1
    print(f"ROUND TEST PASS ({len(cases) + pairs + 13} cases)")
    return 0


def round_findings(root):
    """(g) to (n), for an open round.

    Args:
        root: the repo folder.

    Returns:
        the finding lines.
    """
    return page_findings(root) + row_findings(root) + resume_findings(root) + cleanup_findings(root) + asked_findings(root)


def touches_page(changed):
    """True when the changed paths have go.md, a docs/ROUND file, a file under rounds/ or the round PROJECT.md.

    Args:
        changed: the changed paths, repo-relative.

    Returns:
        True or False.
    """
    return any(c.strip() in (GO, NOTES, PROJECT) or c.strip().startswith(("rounds/", "docs/ROUND-")) for c in changed)


def only_build(root, changed):
    """True when the changed pages differ from their base on origin/main only in build IDs, hashes, dates and versions, and the round is an older one.

    An older round has no table with the words of the Administrator. A new build of it asks for no new page. A round with
    that table always gets its checks, so a script that changed after the review is found.

    Args:
        root: the repo folder.
        changed: the changed paths, repo-relative.

    Returns:
        True or False.
    """
    if (root / NOTES).is_file():
        lines = [(n, line) for n, line in enumerate((root / NOTES).read_text(encoding="utf-8").splitlines(), 1)]
        if named_table(lines, WORDS):
            return False
    pages = [c.strip() for c in changed if touches_page([c]) and not c.strip().endswith(".txt")]
    base = _git(root, "merge-base", "HEAD", "origin/main")[1].strip()
    if not base:
        return False
    for page in pages:
        code, old = _git(root, "show", f"{base}:{page}")
        if code or not (root / page).is_file() or BUILD_WORDS.sub("", old) != BUILD_WORDS.sub("", (root / page).read_text(encoding="utf-8")):
            return False
    return bool(pages)


def should_run(root, changed):
    """True when the gate must run for these changed paths (repo-relative, one per line).

    go.md, docs/ROUND.md, a docs/ROUND-<N>.md or a file under rounds/ changed: always. The round PROJECT.md or a round source file changed: only when go.md
    has a size line (it follows the standard), so a code change cannot drop a quoted line while an old go.md does not
    fail at a kit sync.

    Args:
        root: the repo folder.
        changed: the changed paths, repo-relative, one per item.

    Returns:
        True or False.
    """
    paths = {c.strip() for c in changed if c.strip()}
    if touches_page(paths - {PROJECT}):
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
    ap.add_argument("--resume", action="store_true", help="read the result of the resume test for this build from GitHub")
    args = ap.parse_args(argv)
    if args.test:
        return self_test()
    if args.resume:
        ok, line = resume_result(pathlib.Path(args.folder))
        print(f"RESUME {'PASS' if ok else 'FAIL'}: {line}")
        return 0 if ok else 1
    root, changed = pathlib.Path(args.folder), []
    if args.changed is not None:
        changed = pathlib.Path(args.changed).read_text(encoding="utf-8").splitlines()
        if not should_run(root, changed):
            print("SKIP round: go.md, docs/ROUND*.md, rounds/, the round PROJECT.md and the round sources did not change")
            return 0
    exists, found = check(root)
    if not exists and GO in changed:
        print(f"{GO}:1: this change deletes the page that the person opens to start a round")
        print("ROUND FAIL: 1 findings")
        return 1
    if not exists:
        print("SKIP round: no go.md")
        return 0
    found += current_findings(root)
    # A change of the app code alone does not ask for a new page of an older round.
    if open_round(root) and (args.changed is None or (touches_page(changed) and not only_build(root, changed))):
        found += round_findings(root)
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
