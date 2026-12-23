#!/usr/bin/env python3
"""Check that the text that people read is Simple English (ASD-STE100 with an office tone). Old findings warn, new ones fail.

Usage:
    python3 scripts/plain_text.py             check this repository
    python3 scripts/plain_text.py --report    print each finding, old ones too, as JSON lines; always exit 0
    python3 scripts/plain_text.py --test      self-test in temporary folders (cases: scripts/plain_text_test.py)
Text that it reads (READERS): Markdown (README.md, go.md, docs/), scripts/paste_bundles.json, tutorials (*.manifest.json), app pages
    (*.body.html), messages in .ps1, .psm1 and app .js files, and the e-mails of flows and templates.
Not read: files that .check.lock names (the kit owns them), code, addresses, tests, paste/, generated files, and history (plans, reviews,
    logs), and folders of quoted regulation text (docs/dafman-*). `code`, **bold** and "quoted" text counts as one word.
    Agent text (AGENTS.md, skills) is not in this check.
Rules for a sentence:
    long          an instruction has more than 20 words, or another sentence more than 25. As in ASD-STE100, a text in brackets and the text
                  after a colon count as a sentence of their own.
    contraction   "don't", "it's"
Rules for a step (a numbered list that is a procedure, or a guide of paste_bundles.json; each list is judged by itself):
    long          more than 60 words
    actions       more than 3 actions
    filler        a clause that is only "Go on." or "Continue."
WARN only, as a count (WARN_RULES): a vague word in an instruction, a step that points to another place, a wait with no state to wait
    for, passive voice, and words with a simpler one (WORDS). In the files that .check names, check_instructions.py fails on the first three.
Old and new: the key of a finding is its rule and the text of the sentence or step. A finding is old when its text is on the merge base
    with origin/main, in one of the files that changed. Line breaks and spaces count as one space, and a word with a digit (a version,
    a date, a round, a build) counts as one fixed word. The old path of a renamed or deleted file counts too.
Quoted regulation text: `<!-- quote: SOURCE -->` ... `<!-- /quote -->` in Markdown, and `# quote: SOURCE` or `// quote: SOURCE` at the end of
    a code line. SOURCE names the publication and the paragraph. A mark with no source FAILs. The result line counts the marks.
Known limits: a message that code joins from parts is read in parts. A message is not read when it has no capital letter at its start, fewer
    than 4 words, no . ? or ! at its end, one of the signs { } = < >, or a backslash (it looks like code). A value of the code counts as one word.
    JavaScript: a template text in the ${value} of a template text cuts the outer text in two parts, and a part can be missed.
Outputs: one FAIL line for each new finding, one WARN line for each file with old ones, then the result line; exit 0 or 1.
    With no merge base: FAIL in CI, else every finding is a WARN.
Prevents: new text that a reader cannot understand at the first read.
Network: none (it reads the local origin/main ref).
Writes: none (the self-test: temporary folders).
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import argparse
import collections
import html
import html.parser
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_instructions as steps  # noqa: E402 - the word lists and the step rules
import check_settings  # noqa: E402 - instructions-tone in .check

INSTRUCTION_WORDS, SENTENCE_WORDS = steps.SENTENCE_WORDS, 25   # ASD-STE100 rules 5.1 and 6.3
WARN_RULES = ("passive", "word", "vague", "pointer", "wait")   # these never fail: too many of their findings are correct text (measured 2026-12-22)
HISTORY = (r"docs/(?:.*/)?(?:reviews|plans|changes|releases|pr-shots|dafman-[^/]*|archive|templates|account-skills)/|"
           r"(?:DECISIONS|CHANGELOG|LOG|NEXT_PROMPT|KIT_HANDOFF|LESSONS_LEARNED|decisions-archive|/\d{4}-\d\d-\d\d-)[^/]*\.md$")
NOT_READ = re.compile(r"^(?:paste|preview|tests?|evals|node_modules|\.\w[^/]*)/|/(?:tests?|unpacked|vendor|mockups)/|_test\.\w+$|\.min\.|" + HISTORY)
READERS = (("markdown", re.compile(r"^(?:README|go)\.md$|^docs/.*\.md$")),
           ("bundle", re.compile(r"(?:^|/)paste_bundles\.json$")),
           ("tutorial", re.compile(r"\.manifest\.json$")),
           ("page", re.compile(r"\.body\.html$")),
           ("message", re.compile(r"\.psm?1$|^(?:app|engine/admin)/src/.*\.js$")),
           ("mail", re.compile(r"^flows?/.*\.json$|^schemas/templates/.*\.json$")))
MAIL_KEYS = {"subject", "body", "messagebody", "text", "note", "intro", "closing"}
QUOTE_MARK = re.compile(r"(?:<!--|#|//)\s*quote:[ \t]*([^\n]*?)[ \t]*(?:-->|$)", re.M)
SOURCE = re.compile(r"[A-Za-z].*\d")
SENTENCE_END = re.compile(r"(?<=[.!?])[\"')\]]*\s+|\n\s*\n")
SHORT_FORM = re.compile(r"\b(e\.g|i\.e|vs|etc|U\.S|para|No|cf|approx|incl|Fig)\.(?=\s)")
CONTRACTION = re.compile(r"\b(?:\w+n't|(?:it|that|there|what|here|let|who|he|she|where|how)'s|(?:you|we|they|i)'(?:re|ve|ll|d|m))\b", re.I)
PASSIVE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:(?:not|never|always|only|also|then|now|already|still)\s+)?"
                     r"(?!need|speed|exceed|indeed|red\b)(?:\w{2,}ed|written|read|sent|made|done|kept|held|built|found|shown|given|taken|"
                     r"chosen|set|run|told)\b", re.I)
WORDS = re.compile(r"(?<![-\w])(?:utili[sz]e|leverage|via|prior to|in order to|obtain|commence|terminate|initiate|facilitate|numerous|subsequently|upon|"
                   r"additionally|therefore|fallback|opt-in)\b", re.I)
PS_STRING = re.compile(r"'((?:[^'\n]|'')*)'|\"((?:[^\"\n`]|`.|\"\")*)\"")
JS_STRING = re.compile(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\]|\\.)*)`")
QUOTED = re.compile(r'"[^"]{1,600}"|“[^”]{1,600}”')   # a quote can hold more than one sentence
VALUE = re.compile(r"\$\{[^}]*\}|\$\([^)]*\)|\$\{?\w+(?:[.:]\w+)*\}?|\{\d+[^}]*\}|\{\{?[A-Za-z][\w.]*\}\}?")   # a value that code puts into a message: one word
FLOW_VALUE = re.compile(r"@\{(?:[^{}']|'(?:[^']|'')*')*\}")
MESSAGE = re.compile(r"^[A-Z][^{}=<>\\]*[.?!]$")   # a message for a person, not code or a pattern
PS_BLOCK = re.compile(r"@(['\"])[ \t]*\n(.*?)\n\1@", re.S)   # a here-string
JS_BLOCK = re.compile(r"/\*.*?\*/|//[^\n]*|'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\""
    r"|(?:[=(,:!&|?;{}\[]|=>|\breturn)\s*/(?![*/])(?:\[(?:[^\]\\\n]|\\.)*\]|[^/\\\n\[]|\\.)+/"   # a pattern: a quote mark in it opens nothing
    r"|`((?:[^`\\]|\\.)*)`", re.S)   # group 1: a template text
PART = collections.namedtuple("PART", "line text step")   # step: "" a sentence, else the kind of the step (step, lead, action)


def words_of(text):
    """The words of a text, with code, bold and quoted text as one word each.

    Args:
        text: the text as written.

    Returns:
        (the plain text in lower case, the list of its words).
    """
    text = steps.plain(re.sub(r"https?://\S+", "X", text))
    return text, steps.WORD.findall(text)


def sentences(text):
    """Split a text into sentences.

    Args:
        text: the text as written.

    Returns:
        [(offset in the text, sentence)].
    """
    text = SHORT_FORM.sub(lambda m: m.group(1) + "_", text)
    out, at = [], 0
    for m in [*SENTENCE_END.finditer(text), None]:
        end = m.start() if m else len(text)
        if text[at:end].strip():
            out.append((at + len(text[at:end]) - len(text[at:end].lstrip()), text[at:end].strip()))
        at = m.end() if m else end
    return out


def longest(plain):
    """The number of words of a sentence, as ASD-STE100 counts: a text in brackets and the text after a colon count alone (rules 8.4, 8.5).

    Args:
        plain: the plain text of the sentence.

    Returns:
        (the words of the longest part outside brackets, the words of the longest text in brackets).
    """
    pieces = re.split(r":\s", re.sub(r"\([^()]*\)", " ", plain)), re.findall(r"\(([^()]*)\)", plain)
    return tuple(max((len(steps.WORD.findall(p)) for p in group), default=0) for group in pieces)


def judge(parts, rules):
    """The findings of the parts of one file.

    Args:
        parts: the PART items of a reader.
        rules: the word lists and limits (check_instructions.load_rules).

    Returns:
        [(rule, line, the text that the rule judged, message)].
    """
    out = []
    for part in parts:
        if part.step:   # length and vague words come below, for each sentence
            for said in steps.step_findings(part.text, part.step, rules, dev_doc=True):
                if not said.startswith("long: a sentence"):
                    out.append((said.split(":")[0], part.line, part.text, said.split(":", 1)[1].strip()))
            continue
        for at, text in sentences(QUOTED.sub(lambda m: '"X"' + "\n" * m.group(0).count("\n"), part.text)):
            plain, words = words_of(text)
            if len(words) < 3 or sum(len(w) == 1 or w[0].isdigit() for w in words) > len(words) * 0.6:
                continue   # a label, a row of values
            line = part.line + part.text.count("\n", 0, at)
            order = words[0] in rules["verbs"] and words[1] not in ("is", "are", "was") \
                or words[0] in steps.LEAD_WORDS and steps.count_actions(plain, rules["verbs"]) > 0
            limit = min(rules["sentence_words"], INSTRUCTION_WORDS) if order else SENTENCE_WORDS
            count, aside = longest(plain)
            if count > limit or aside > SENTENCE_WORDS:
                out.append(("long", line, text, f"{max(count, aside)} words in {'an instruction' if order else 'a sentence'} (at most {limit})"))
            hits = {"contraction": CONTRACTION.findall(plain.replace("’", "'")), "passive": PASSIVE.findall(plain), "word": WORDS.findall(plain),
                    "vague": [m.group(0) for p in rules["vague"] for m in re.finditer(p, plain)] if order else []}
            out += [(rule, line, text, ", ".join(sorted(set(found)))) for rule, found in hits.items() if found]
    return out


# ---- Readers: each gives the PART items of one file ----

def list_blocks(text):
    """Cut a Markdown text at each heading and at each list that starts with number 1, so that each list is judged by itself.

    Args:
        text: the Markdown text.

    Returns:
        [(line number of the first line, text)].
    """
    blocks, all_lines = [(1, [])], text.splitlines()
    for n, (line, mark) in enumerate(zip(all_lines, steps.fence_marks(all_lines), strict=True), 1):
        if not mark and re.match(r"^#|^1[.)]\s", line):
            blocks.append((n, []))
        blocks[-1][1].append(line)
    return [(n, "\n".join(lines)) for n, lines in blocks]


def read_markdown(text, rules):
    """The steps and the sentences of a Markdown text: paragraphs, list items, table cells; no code block and no comment.

    Args:
        text: the Markdown text.
        rules: the word lists and limits.

    Returns:
        The PART items.
    """
    blank = lambda m: "\n" * m.group(0).count("\n")   # noqa: E731 - keeps the line numbers
    text = re.sub(r"<!--\s*quote:.*?<!--\s*/quote\s*-->", blank, text, flags=re.S)
    text = re.sub(r"\A---\n.*?\n---\n|<!--.*?-->|<(style|script|svg)\b.*?</\1>", blank, text, flags=re.S)
    out = []
    for first, block in list_blocks(text):
        out += [PART(first + n - 1, raw, kind) for n, raw, kind in steps.procedure_steps(steps.markdown_items(block), rules["verbs"])]
    lines, start, all_lines = [], 0, [*text.splitlines(), ""]
    for n, (line, mark) in enumerate(zip(all_lines, steps.fence_marks(all_lines), strict=True), 1):
        line = re.sub(r"^\s*>\s?", "", line)
        cells = [c for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))] if line.lstrip().startswith("|") and not mark else []
        ends = mark or not line.strip() or line.startswith("#") or cells
        if lines and (ends or re.match(r"^\s*(?:[-*+]|\d+[.)])\s|^\s*<|^\s*\*\*[^*]+:\*\*", line)):
            out.append(PART(start, "\n".join(lines), ""))
            lines = []
        out += [PART(n, item, "") for c in cells for item in re.split(r";\s+", untag(c))]   # "; " divides the items of a table cell
        if not ends:
            start = start if lines else n
            lines.append(untag(re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?", "", line)))
    return out


def untag(text):
    """Take the HTML tags and the pictures out of one Markdown line; a bold or code tag becomes Markdown bold.

    Args:
        text: the line.

    Returns:
        The text.
    """
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"<(kbd|b|strong|code|samp)\b[^>]*>(.*?)</\1>", r"**\2**", text)
    return html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", " ", text))


class PageText(html.parser.HTMLParser):
    """Collect the visible text of a page, one item for each block, and the text of title, placeholder and aria-label."""

    INLINE = {"a", "b", "strong", "kbd", "code", "samp", "em", "i", "span", "br", "small", "sup", "sub", "abbr"}

    def __init__(self):
        """Start with no text."""
        super().__init__(convert_charrefs=True)
        self.parts, self.text, self.line, self.skip, self.bold = [], "", 1, 0, 0

    def end_block(self):
        """Close the open block."""
        if self.text.strip():
            self.parts.append(PART(self.line, self.text.strip(), ""))
        self.text = ""

    def handle_starttag(self, tag, attrs):
        """Open a tag. Args: tag: its name; attrs: its attributes."""
        for key, value in attrs:
            if key in ("title", "placeholder", "aria-label") and value:
                self.parts.append(PART(self.getpos()[0], value, ""))
        self.skip += tag in ("script", "style", "svg")
        self.bold += tag in steps._ListParser.TOKEN_TAGS
        if tag not in self.INLINE:
            self.end_block()

    def handle_endtag(self, tag):
        """Close a tag. Args: tag: its name."""
        self.skip -= tag in ("script", "style", "svg") and self.skip > 0
        self.bold -= tag in steps._ListParser.TOKEN_TAGS and self.bold > 0
        if tag not in self.INLINE:
            self.end_block()

    def handle_data(self, data):
        """Add text. Args: data: the text."""
        if not self.skip and data.strip():
            if not self.text:
                self.line = self.getpos()[0] + data[:len(data) - len(data.lstrip())].count("\n")
            self.text += f" **{data.strip()}** " if self.bold else data


def read_page(text, rules):
    """The steps and the sentences of an HTML text.

    Args:
        text: the HTML text.
        rules: the word lists and limits.

    Returns:
        The PART items.
    """
    page = PageText()
    page.feed(text)
    page.close()
    page.end_block()
    return page.parts + [PART(n, raw, kind) for n, raw, kind in steps.procedure_steps(steps.html_items(text), rules["verbs"])]


def read_json(text, rules, keys=None, guide=False):
    """The texts of a JSON file; a text with HTML tags is read as a page.

    Args:
        text: the JSON text.
        rules: the word lists and limits.
        keys: read only these keys, in lower case (None: each key without a leading "_").
        guide: True when each text of a list "guide" is a step.

    Returns:
        The PART items; the line of a text is the line where it stands.
    """
    out, at = [], collections.Counter()

    def walk(value, key=""):
        """Read one value.

        Args:
            value: the value.
            key: the key that holds it.
        """
        if isinstance(value, dict):
            for name, inner in value.items():
                if not name.startswith("_"):
                    walk(inner, name)
        elif isinstance(value, list):
            for inner in value:
                walk(inner, key)
        elif isinstance(value, str) and " " in value and (keys is None or key.lower().split("/")[-1] in keys):
            found = max(text.find(json.dumps(value, ensure_ascii=raw), at[value]) for raw in (True, False))
            at[value] = found + 1
            line = text.count("\n", 0, max(found, 0)) + 1
            value = FLOW_VALUE.sub("X", value)
            if keys and value.startswith("@"):   # a flow expression: only its texts
                value = " ".join(t.replace("''", "'") for t in re.findall(r"'((?:[^']|'')*)'", value) if " " in t.strip())
            if re.search(r"</?[a-z]+[^>]*>", value):
                out.extend(PART(line, p.text, p.step) for p in read_page(value, rules))
                return
            value = re.sub(r"^\s*\d+[.)]\s+", "", value)
            out.append(PART(line, value, ""))
            if guide and key == "guide":
                out.append(PART(line, value, "step"))
    walk(json.loads(text))
    return out


def said_text(said, script):
    """A text of a script as a person sees it; each value that code puts into it is one word.

    Args:
        said: the text between its quotes.
        script: True for JavaScript, False for PowerShell.

    Returns:
        The text, with no space at its ends.
    """
    if script:
        said = re.sub(r"\\u([0-9a-fA-F]{4})", lambda c: chr(int(c.group(1), 16)), said).replace("\\'", "'").replace('\\"', '"').replace("\\n", " ")
    else:
        said = said.replace("''", "'").replace('""', '"').replace("`n", " ")
    return VALUE.sub("**X**", said).strip()


def is_message(said):
    """True for a text that starts with a capital letter, has 4 words or more and ends with . ? or !"""
    return len(said.split()) >= 4 and bool(MESSAGE.match(said))


def read_blocks(text, script, rules):
    """The messages in the texts of more than one line: here-strings of PowerShell and template texts of JavaScript.

    Args:
        text: the script.
        script: True for JavaScript, False for PowerShell.
        rules: the word lists and limits.

    Returns:
        The PART items: the paragraphs that are messages; in a text with HTML tags, its visible messages.
    """
    out = []
    for m in (JS_BLOCK if script else PS_BLOCK).finditer(text):
        said = m.group(1 if script else 2)
        if said is None or script and "\n" not in said:   # read_messages reads a template text of one line
            continue
        first = text.count("\n", 0, m.start(1 if script else 2)) + 1
        if QUOTE_MARK.search(text.splitlines()[text.count("\n", 0, m.end())]):
            continue
        if re.search(r"</?[a-z]+[^>]*>", said):
            parts = [PART(p.line, said_text(p.text, script), "") for p in read_page(said, rules) if not p.step]
        else:
            cuts = [0, *(c.end() for c in re.finditer(r"\n[ \t]*\n", said)), len(said)]
            parts = [PART(said.count("\n", 0, a) + 1, " ".join(said_text(said[a:b], script).split()), "") for a, b in zip(cuts, cuts[1:], strict=False)]
        out += [PART(first + p.line - 1, p.text, "") for p in parts if is_message(p.text)]
    return out


def read_messages(text, script, rules):
    """The messages in a script (is_message). Each line is read, and then each text of more than one line.

    Args:
        text: the script.
        script: True for JavaScript, False for PowerShell.
        rules: the word lists and limits.

    Returns:
        The PART items.
    """
    out = read_blocks(text, script, rules)
    pattern, comment = (JS_STRING, r"^\s*(?://|\*|/\*)") if script else (PS_STRING, r"^\s*#")
    for n, line in enumerate(text.splitlines(), 1):
        if re.search(comment, line) or QUOTE_MARK.search(line):
            continue
        for m in pattern.finditer(line):
            said = said_text(next(g for g in m.groups() if g is not None), script)
            if is_message(said):
                out.append(PART(n, said, ""))
    return out


def read(kind, path, text, rules):
    """Read one file with the reader of its kind.

    Args:
        kind: a name of READERS.
        path: the repo-relative path.
        text: the text of the file.
        rules: the word lists and limits.

    Returns:
        The PART items. ValueError: the file cannot be parsed.
    """
    if kind == "markdown":
        return read_markdown(text, rules)
    if kind == "page":
        return read_page(text, rules)
    if kind == "message":
        return read_messages(text, path.endswith(".js"), rules)
    return read_json(text, rules, MAIL_KEYS if kind == "mail" else None, kind == "bundle")


def kind_of(path):
    """The reader of a path.

    Args:
        path: the repo-relative path.

    Returns:
        A name of READERS, or None for a file that is not read.
    """
    return None if NOT_READ.search(path) else next((kind for kind, pattern in READERS if pattern.search(path)), None)


def key(rule, text):
    """The key of a finding: the same for the same text with other line breaks, versions, dates or numbers.

    Args:
        rule: the rule.
        text: the sentence or step.

    Returns:
        (rule, text).
    """
    return rule, re.sub(r"\S*\d\S*", "0", " ".join(text.split()))


# ---- The repository ----

def git(root, *args, must=False):
    """Run one Git command. Its output is read as UTF-8 (Windows has another default).

    Args:
        root: the repo folder.
        args: the arguments.
        must: True when an error of Git must stop the check.

    Returns:
        The text, or None when Git ends with an error.

    Raises:
        ValueError: Git ended with an error, and must is True.
    """
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if must and done.returncode:
        raise ValueError(f"git {args[0]} failed: {done.stderr.strip()[:200]}")
    return done.stdout if done.returncode == 0 else None


def old_keys(root, rules):
    """The keys of the findings that the changed files had on the merge base, with the old paths of renamed and deleted files.

    Args:
        root: the repo folder.
        rules: the word lists and limits.

    Returns:
        (the changed paths, the keys), or None when there is no merge base.
    """
    base = git(root, "merge-base", "HEAD", "origin/main")
    if base is None:
        return None
    base = base.strip()
    changed = {p for p in (git(root, "diff", "--name-only", "--no-renames", "-z", base, must=True)
                           + git(root, "ls-files", "-o", "--exclude-standard", "-z", must=True)).split("\0") if p}
    keys = set()
    for path in changed:
        kind = kind_of(path)
        text = git(root, "show", f"{base}:{path}") if kind else None
        if text is not None:
            try:
                text = text.removeprefix("\ufeff")   # the byte-order mark: the new text is read without it too
                keys.update(key(rule, unit) for rule, _, unit, _ in judge(read(kind, path, text, rules), rules))
            except ValueError:
                pass   # a file that could not be parsed on the merge base has no old findings
    return changed, keys


def quote_faults(text):
    """The quote marks of a file.

    Args:
        text: the text of the file.

    Returns:
        (how many marks it has, the line numbers of the marks with no source).
    """
    marks = list(QUOTE_MARK.finditer(text))
    return len(marks), [text.count("\n", 0, m.start()) + 1 for m in marks if not SOURCE.search(m.group(1))]


def check(root):
    """Read each file and sort its findings into new and old.

    Args:
        root: the repo folder.

    Returns:
        A dict: fail [lines], old {path: count}, warn {rule: count}, all [(path, line, rule, text, message, is new)],
        sentences {kind: count}, files, marks.
    """
    rules = steps.load_rules(steps.load_local(root), tone=check_settings.instructions_tone(root))
    lock = root / ".check.lock"
    owned = set(json.loads(lock.read_text(encoding="utf-8")).get("files", {})) if lock.is_file() else set()
    before = old_keys(root, rules)
    out = {"fail": [], "old": collections.Counter(), "warn": collections.Counter(), "all": [], "sentences": collections.Counter(), "files": 0, "marks": 0}
    if before is None and os.environ.get("CI"):
        out["fail"].append("no merge base with origin/main: new text cannot be told from old text")
    names = git(root, "ls-files", "-co", "--exclude-standard", "-z", must=True).split("\0")
    for path in sorted({n for n in names if n and n not in owned and (root / n).is_file()}):
        kind = kind_of(path)
        if not kind:
            continue
        text = (root / path).read_text(encoding="utf-8-sig", errors="replace")
        out["files"] += 1
        marks, bare = quote_faults(text)
        out["marks"] += marks
        out["fail"] += [f"{path}:{n}: quote: the mark names no source: write the publication and the paragraph" for n in bare]
        try:
            parts = read(kind, path, text, rules)
        except ValueError as err:
            out["fail"].append(f"{path}: cannot be read: {err}")
            continue
        out["sentences"][kind] += sum(len(sentences(p.text)) for p in parts if not p.step)
        for rule, line, unit, said in judge(parts, rules):
            new = before is not None and path in before[0] and key(rule, unit) not in before[1] and rule not in WARN_RULES
            out["all"].append((path, line, rule, " ".join(unit.split()), said, new))
            if new:
                out["fail"].append(f"{path}:{line}: {rule}: {said}: \"{' '.join(unit.split())[:90]}\"")
            elif rule in WARN_RULES:
                out["warn"][rule] += 1
            else:
                out["old"][path] += 1
    return out


def run(root):
    """Check a repository and print the result.

    Args:
        root: the repo folder.

    Returns:
        The exit code: 0 pass, 1 fail.
    """
    try:
        got = check(root)
    except (ValueError, KeyError, OSError) as err:
        print(f"PLAIN TEXT FAIL: {err}")
        return 1
    for line in got["fail"]:
        print("FAIL  " + line)
    for path, count in got["old"].most_common(10):
        print(f"WARN  {path}: {count} old findings")
    if got["old"] or got["warn"]:
        print(f"WARN  in all: {sum(got['old'].values())} old findings in {len(got['old'])} files; "
              + ", ".join(f"{rule} {got['warn'][rule]}" for rule in WARN_RULES))
    read_now = ", ".join(f"{kind} {got['sentences'][kind]}" for kind, _ in READERS)
    print(f"PLAIN TEXT {'FAIL' if got['fail'] else 'PASS'}: {sum(got['sentences'].values())} sentences in {got['files']} files ({read_now}), "
          f"{got['marks']} quote marks, {len(got['fail'])} new findings")
    return 1 if got["fail"] else 0


def main():
    """Read the command line.

    Returns:
        The exit code.
    """
    ap = argparse.ArgumentParser(description="Check that the text that people read is Simple English.")
    ap.add_argument("--report", action="store_true", help="print each finding as a JSON line")
    ap.add_argument("--test", action="store_true", help="run the self-test")
    ap.add_argument("folder", nargs="?", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    if args.test:
        import plain_text_test
        return plain_text_test.run()
    if args.report:
        for path, line, rule, text, said, new in check(Path(args.folder))["all"]:
            print(json.dumps({"path": path, "line": line, "rule": rule, "text": text, "said": said, "new": new}))
        return 0
    return run(Path(args.folder))


if __name__ == "__main__":
    sys.exit(main())
