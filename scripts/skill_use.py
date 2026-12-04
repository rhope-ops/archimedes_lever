#!/usr/bin/env python3
"""Count which skills, agent types and tools a set of Claude session records really used.

Why: a skill that no session loads costs tokens in every session and gives nothing back, and nothing else records
skill loads. The audit skill (.claude/skills/audit/SKILL.md, category 19) runs this on a sample of sessions.

Input: one or more files that hold session records as JSON:
  - a saved result of the cloud tool `list_events` (JSON with note lines around it), or
  - a Claude Code session log (.jsonl, one JSON object on each line), or
  - for `--repeats` only: a `steps/<session>.steps` file of the token log (scripts/token_log.py), one step a line.
The script walks every JSON value and counts each `tool_use` block one time (by its id).

Output (stdout): one table with these groups:
  skill   a call of the Skill tool (the full skill was loaded)
  read    a Read of a SKILL.md file (the full file was read)
  shell   a shell command that names a SKILL.md file (often only a slice of it)
  agent   an Agent or Task call, by agent type
  tool    every other tool, by name
and `--json` prints the same counts as JSON.

`--repeats` instead treats each file as one session and prints the shell command sequences that recur in
`--min-sessions` (default 3) or more sessions: script candidates found by count, not by an agent's judgment
(audit wave 4, docs/reviews/2026-12-04-proposals-sme-audit.md section 5). Each command is cut to its program and
subcommand ("git push", "gh api", "python3 check.sh"); env assignments, shell keywords and read-only text tools
(`cd`, `cat`, `grep`, `sed` ...: NOISE) are left out.

Run:        python3 scripts/skill_use.py FILE [FILE ...] [--json]
            python3 scripts/skill_use.py --repeats [--min-sessions N] FILE [FILE ...] [--json]
Self-test:  python3 scripts/skill_use.py --test
Standard library only.
Prevents: a skill that no session loads stays in the kit and costs tokens in every session, because nothing else records skill loads
Network: none.
Writes: none (stdout only).
Credentials: none.
"""
import collections
import json
import os
import re
import shlex
import sys

SKILL_FILE = re.compile(r"(?:^|(?<=[/\s\"']))skills/([A-Za-z0-9_.-]+)/SKILL\.md")  # the skill's name: the folder after skills/ ("$f/SKILL.md" is no skill)
AGENT_TOOLS = ("Agent", "Task")  # the tools that start a subagent
SHELL_TOOLS = ("Bash",)  # the tools whose input is a shell command
GROUPS = ("skill", "read", "shell", "agent", "tool")  # the order of the report
NOISE = {"cd", "echo", "printf", "cat", "ls", "head", "tail", "wc", "sleep", "true", "date", "pwd", "export", "set",  # carry no step
         "for", "done", "fi", "esac", "case", "test", "[", "sed", "cut", "grep", "sort", "uniq",
         "awk", "tr", "jq", "xargs", "find", "diff"}  # loop headers, block ends and text filters that only read
RUNNERS = {"python", "python3", "bash", "sh", "node", "uv", "npx"}  # the step is the script they run
SUBCOMMANDS = {"git", "gh", "npm", "pnpm", "yarn", "cargo", "go", "docker", "kubectl", "pip", "claude", "terraform"}
VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "-R", "--repo"}  # git and gh options that take a value before the subcommand
PREFIXES = {"timeout", "sudo", "env", "nice", "time", "do", "then", "else", "if", "elif", "while", "until", "!"}  # the step is the program after it
PREFIX_VALUE_OPTS = {"-u", "-g", "-s", "-k", "-n", "--signal", "--kill-after", "--user"}  # prefix options that take a value
HEREDOC = re.compile(r"<<-?[ \t]*['\"]?(\w+)['\"]?[^\n]*\n.*?^[ \t]*\1[ \t]*$", re.S | re.M)  # a heredoc body is data
MIN_LEN, MAX_LEN = 2, 6  # the lengths of the command sequences counted


def json_values(path):
    """Yield each JSON value in a file: every line that parses as JSON (a log has many, a saved result has one).

    Args:
        path: the file to read.

    Returns:
        A generator of the JSON objects and arrays in the file, in order: one value over many lines (a
        pretty-printed file), several values one after another, or one value on each line. Text that is not
        JSON (a note line, a wrapper tag) is skipped.
    """
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    decoder = json.JSONDecoder()
    at = 0
    while True:
        starts = [i for i in (text.find("{", at), text.find("[", at)) if i >= 0]
        if not starts:
            return
        at = min(starts)
        try:
            value, at = decoder.raw_decode(text, at)
            yield value
        except (ValueError, RecursionError):
            at += 1  # not the start of a JSON value (or nested too deep to read): look for the next one


def tool_uses(value, seen):
    """Yield each tool_use block inside a JSON value one time.

    Args:
        value: any parsed JSON value.
        seen: the set of tool_use ids already counted (changed in place).

    Returns:
        A generator of (tool name, input dict) pairs.
    """
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, dict):
            if item.get("type") == "tool_use" and isinstance(item.get("name"), str):
                key = item.get("id")
                if not key or key not in seen:  # a block with no id (or an empty one) cannot repeat by id: count it
                    seen.add(key)
                    yield item["name"], item.get("input") if isinstance(item.get("input"), dict) else {}
            stack.extend(item.values())


def classify(name, tool_input):
    """Give the (group, label) pairs that one tool call counts for.

    Args:
        name: the tool's name.
        tool_input: the tool's input dict.

    Returns:
        A list of (group, label) pairs; a shell command that names 2 skill files gives 2 pairs.
    """
    if name == "Skill":
        return [("skill", str(tool_input.get("skill") or "?"))]
    if name in AGENT_TOOLS:
        return [("agent", str(tool_input.get("subagent_type") or "general-purpose"))]
    if name == "Read":
        found = SKILL_FILE.search(str(tool_input.get("file_path") or ""))
        return [("read", found.group(1))] if found else [("tool", name)]
    if name in SHELL_TOOLS:
        skills = sorted(set(SKILL_FILE.findall(str(tool_input.get("command") or ""))))
        return [("shell", skill) for skill in skills] or [("tool", name)]
    return [("tool", name)]


def count_files(paths):
    """Count the tool calls in the given files.

    Args:
        paths: the files to read.

    Returns:
        A pair: a dict (group -> Counter of label -> calls) and the list of files in which no tool call was found.
    """
    counts = {group: collections.Counter() for group in GROUPS}
    seen = set()
    empty = []
    for path in paths:
        calls = 0
        for value in json_values(path):
            for name, tool_input in tool_uses(value, seen):
                calls += 1
                for group, label in classify(name, tool_input):
                    counts[group][label] += 1
        if not calls:
            empty.append(path)
    return counts, empty


def split_commands(command):
    """Split one shell line into its simple commands, outside quotes, with heredoc bodies and redirect targets left out.

    Args:
        command: the shell command text of one tool call.

    Returns:
        A list of word lists, one for each simple command.
    """
    lexer = shlex.shlex(HEREDOC.sub(";", command), posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace = " \t\r"  # a newline outside quotes ends a command, like ";"
    lexer.whitespace_split = True
    lexer.commenters = ""  # "#" inside a word (a URL anchor) is not a comment
    try:
        tokens = list(lexer)
    except ValueError:  # an open quote: keep what came before it
        tokens = command.split("'")[0].split('"')[0].split()
    commands, words, redirect = [], [], False
    for token in tokens + [";"]:
        if token and set(token) <= set("<>&") and ("<" in token or ">" in token):
            redirect = True  # the next word is a file name, not a step
        elif token and set(token) <= set(";&|()\n"):
            if words:
                commands.append(words)
            words = []
        elif redirect:
            redirect = False
        else:
            words.append(token)
    return commands


def label(words):
    """Give the step label of one simple command.

    Args:
        words: the words of one simple command, as split_commands gives them.

    Returns:
        The label (program and subcommand, such as "git push"), or None for a noise command or no words.
    """
    while words and (("=" in words[0] and not words[0].startswith("-")) or words[0] in PREFIXES):
        words = words[1:]  # an env assignment or a prefix (timeout, sudo, env) before the program
        while words and (words[0][:1] == "-" or words[0].replace(".", "").isdigit() or words[0][-1:] in "smhd" and words[0][:-1].isdigit()):
            words = words[2:] if words[0] in PREFIX_VALUE_OPTS else words[1:]  # the prefix's options and timeout's time
    if not words or os.path.basename(words[0]) in NOISE:
        return None
    program, rest = os.path.basename(words[0]), words[1:]
    if program in RUNNERS:
        if any(word[:1] == "-" and word[1:2] != "-" and "c" in word for word in rest[:2]):  # -c, -lc
            return f"{program} -c"
        args = [word for word in rest if not word.startswith("-")]
        return f"{program} {os.path.basename(args[0])}" if args else program
    if program in SUBCOMMANDS:
        index = 0
        while index < len(rest) and rest[index].startswith("-"):
            index += 2 if rest[index] in VALUE_OPTS else 1
        return f"{program} {rest[index]}" if index < len(rest) else program
    return program


def command_labels(command):
    """Cut one shell command line to its steps: program and subcommand, in order.

    Args:
        command: the shell command text of one tool call.

    Returns:
        A list of labels such as ["git fetch", "python3 check.sh"]; noise commands are left out. Heredoc bodies
        and quoted text are never steps.
    """
    return [found for found in map(label, split_commands(command)) if found]


def session_steps(path):
    """The ordered shell steps of one session file, with a repeat in a row kept once.

    Args:
        path: one session record file.

    Returns:
        A list of labels in the order the tool calls appear in the file.
    """
    if path.endswith(".steps"):  # a steps/<session>.steps file of the token log: one label a line, already cut
        with open(path, encoding="utf-8", errors="replace") as handle:
            return [line.strip() for line in handle if line.strip()]
    steps, seen = [], set()
    for value in json_values(path):
        for name, tool_input in tool_uses(value, seen):
            if name in SHELL_TOOLS:
                for label in command_labels(str(tool_input.get("command") or "")):
                    if not steps or steps[-1] != label:
                        steps.append(label)
    return steps


def repeats(paths, min_sessions=3):
    """Find the command sequences that recur in at least min_sessions sessions.

    Args:
        paths: the session files, one session each.
        min_sessions: the least count of sessions a sequence must occur in.

    Returns:
        A list of (sessions, sequence) pairs, the most sessions first, then the longest; a sequence inside a
        longer one with the same count is left out, and so is a sequence of one repeated step.
    """
    found = collections.Counter()
    for path in paths:
        steps = session_steps(path)
        grams = {tuple(steps[i:i + n]) for n in range(MIN_LEN, MAX_LEN + 1) for i in range(len(steps) - n + 1)}
        found.update(gram for gram in grams if len(set(gram)) > 1)
    kept = [(count, gram) for gram, count in found.items() if count >= min_sessions]
    kept.sort(key=lambda item: (-item[0], -len(item[1]), item[1]))

    def inside(small, big):
        """True when the sequence small is a run of steps in big."""
        return any(big[i:i + len(small)] == small for i in range(len(big) - len(small) + 1))

    result = []
    for count, gram in kept:
        if not any(count == other and len(big) > len(gram) and inside(gram, big) for other, big in result):
            result.append((count, gram))
    return result


def report(counts, files):
    """Build the text report: one line for each label, the most used first."""
    lines = [f"skill use in {files} file(s)"]
    for group in GROUPS:
        total = sum(counts[group].values())
        lines.append(f"{group:6} {total} call(s)")
        lines += [f"  {calls:5}  {label}" for label, calls in counts[group].most_common()]
    return "\n".join(lines)


def repeats_self_test(use):
    """Check command_labels and repeats on invented commands and sessions.

    Args:
        use: the self-test's maker of one invented tool_use block.

    Returns:
        The list of failed case names (empty when all passed).
    """
    import os
    import tempfile

    failed = []
    label_cases = {'git commit -m "$(cat <<\'EOF\'\nAdd x\n\nCo-Authored-By: y\nEOF\n)" && git push': ["git commit", "git push"],
                   'git commit -m "fix; update | more"': ["git commit"],
                   "cat > f <<'X'\na; b | c\nX\ngit add f": ["git add"],
                   "timeout 30 gh -R o/r pr view 3 > out.txt": ["gh pr"], 'python3 -c "import x; y"': ["python3 -c"],
                   "git add f\ngit commit -m x\ngit push": ["git add", "git commit", "git push"],
                   "echo a#b; git push": ["git push"], "if git diff --quiet; then git push; fi": ["git diff", "git push"],
                   "for f in a b; do git add $f; done": ["git add"], "sudo -u root timeout -s KILL 30 git push": ["git push"],
                   "bash -lc 'git status && git push'": ["bash -c"]}
    for text, want_labels in label_cases.items():
        if command_labels(text) != want_labels:
            failed.append("labels")
            print(f"FAIL  labels: {text!r} gave {command_labels(text)}, want {want_labels}")
    ship = ["git status", "git commit -F m", "git push -u origin b", "gh api repos/o/r/pulls", "bash scripts/check.sh"]
    with tempfile.TemporaryDirectory() as folder:
        files = []
        for number, extra_steps in enumerate((["ls"], ["npm test", "npm test"], ["git log"], ["make"])):
            commands = (["git diff"] if number == 3 else []) + ship[:5 if number < 3 else 2] + extra_steps
            path = os.path.join(folder, f"s{number}.jsonl")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(json.dumps({"message": {"content": [use(f"{number}-{i}", "Bash", command=c)]}})
                                       for i, c in enumerate(commands)))
            files.append(path)
        steps_file = os.path.join(folder, "s4.steps")  # the token log's steps/<session>.steps form
        with open(steps_file, "w", encoding="utf-8") as handle:
            handle.write("git status\ngit commit\n\n")
        if session_steps(steps_file) != ["git status", "git commit"]:
            failed.append("steps file")
            print(f"FAIL  steps file: got {session_steps(steps_file)}")
        got = repeats(files, 3)
    want_got = [(4, ("git status", "git commit")), (3, ("git status", "git commit", "git push", "gh api", "bash check.sh"))]
    if got != want_got:  # the 2-step start is in all 4 sessions; the 5-step run in 3; no shorter copy of the 5-step run
        failed.append("repeats")
        print(f"FAIL  repeats: got {got[:3]}, want {want_got}")
    return failed


def self_test():
    """Check the counting on invented records: both file forms, a repeated id, and each group.

    Returns:
        The process exit code: 0 when every case passed, else 1.
    """
    import os
    import tempfile

    def use(call_id, name, **tool_input):
        """One invented tool_use block."""
        return {"type": "tool_use", "id": call_id, "name": name, "input": tool_input}

    blocks = [use("a", "Skill", skill="deliver"), use("b", "Read", file_path="/r/.claude/skills/handoff/SKILL.md"),
              use("c", "Bash", command="sed -n 1,9p .claude/skills/deliver/SKILL.md; cat x/skills/audit/SKILL.md"),
              use("d", "Agent", subagent_type="reviewer"), use("e", "Agent"), use("f", "Read", file_path="/r/AGENTS.md"),
              use("g", "Bash", command="git status"),
              use("i", "Bash", command='for f in a b; do grep x "$f/SKILL.md" x/audit/SKILL.md /r/myskills/z/SKILL.md; done')]  # not under skills/: no skill
    saved = "<other-session>\nnote\n" + json.dumps({"ccr": {"data": [{"assistant": {"message": {"content": blocks}}}]}}) + "\n</other-session>\n"
    log = "\n".join(json.dumps({"message": {"content": [block]}}) for block in blocks[:2] + [use("h", "Skill", skill="verify")])
    with tempfile.TemporaryDirectory() as folder:
        paths = [os.path.join(folder, "saved.txt"), os.path.join(folder, "log.jsonl")]
        for path, text in zip(paths, (saved, log), strict=True):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        extra = {"pretty.json": json.dumps({"content": [use("p", "Skill", skill="audit")]}, indent=2),
                 "two.json": json.dumps([use("q", "Skill", skill="a")], indent=2) + "\n[]\n" + json.dumps([use("r", "Skill", skill="b")], indent=2),
                 "no_id.json": json.dumps([use("", "Skill", skill="c"), use("", "Skill", skill="c")]),
                 "scalar.json": "null\n", "empty.txt": "", "note.txt": "see [1] for details"}
        for name, text in extra.items():
            with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
                handle.write(text)
        counts, empty = count_files(paths)
        more = {name: count_files([os.path.join(folder, name)]) for name in extra}
    want = {"skill": {"deliver": 1, "verify": 1}, "read": {"handoff": 1}, "shell": {"deliver": 1, "audit": 1},
            "agent": {"reviewer": 1, "general-purpose": 1}, "tool": {"Read": 1, "Bash": 2}}
    failed = [group for group in GROUPS if dict(counts[group]) != want[group]]
    for group in failed:
        print(f"FAIL  {group}: got {dict(counts[group])}, want {want[group]}")
    want_more = {"pretty.json": {"audit": 1}, "two.json": {"a": 1, "b": 1}, "no_id.json": {"c": 2}, "scalar.json": {}, "empty.txt": {}, "note.txt": {}}
    for name, (got, no_json) in more.items():
        if dict(got["skill"]) != want_more[name] or bool(no_json) != (name in ("scalar.json", "empty.txt", "note.txt")) or empty:
            failed.append(name)
            print(f"FAIL  {name}: got {dict(got['skill'])}, no JSON: {bool(no_json)}, want {want_more[name]}")
    if command_labels("cd /r && FOO=1 git -C /r push -u origin x; python3 -I scripts/check.sh --fast | tail -3") != ["git push", "python3 check.sh"]:
        failed.append("labels")
        print("FAIL  labels:", command_labels("cd /r && FOO=1 git -C /r push -u origin x; python3 -I scripts/check.sh --fast | tail -3"))
    failed += repeats_self_test(use)
    print("skill_use self-test:", "FAIL" if failed else "PASS (5 groups; 6 file forms; labels, quotes, heredocs; repeats)")
    return 1 if failed else 0


def main(argv):
    """Run the self-test, or print the report for the files named on the command line.

    Args:
        argv: the command-line arguments after the script name.

    Returns:
        The process exit code: 0 ok, 1 a failed self-test, 2 no file named or a file that cannot be read.
    """
    if "--test" in argv:
        return self_test()
    min_sessions = 3
    for at, arg in enumerate(argv):
        if arg == "--min-sessions" or arg.startswith("--min-sessions="):
            value = arg.partition("=")[2] or (argv[at + 1] if at + 1 < len(argv) else "")
            if not value.isdigit() or int(value) < 1:
                print("skill_use: --min-sessions needs a whole number of 1 or more", file=sys.stderr)
                return 2
            min_sessions = int(value)
            argv = argv[:at] + argv[at + (1 if "=" in arg else 2):]
            break
    paths = [arg for arg in argv if not arg.startswith("--")]
    if not paths:
        print(__doc__.strip().splitlines()[0] + "\nRun: python3 scripts/skill_use.py FILE [FILE ...] [--json]")
        return 2
    if "--repeats" in argv:
        try:
            found = repeats(paths, min_sessions)
        except OSError as error:
            print(f"skill_use: cannot read a file: {error}", file=sys.stderr)
            return 2
        if "--json" in argv:
            print(json.dumps([{"sessions": count, "steps": list(gram)} for count, gram in found], indent=1))
        else:
            print(f"repeated command sequences in {len(paths)} session(s), {min_sessions} or more sessions each "
                  f"(script candidates: deliver step 8, rule-change \"Where it belongs\" item 2)")
            print("\n".join(f"  {count:3}  {' -> '.join(gram)}" for count, gram in found[:20]) or "  none")
        return 0
    try:
        counts, empty = count_files(paths)
    except OSError as error:
        print(f"skill_use: cannot read a file: {error}", file=sys.stderr)
        return 2
    print(json.dumps({group: dict(counts[group]) for group in GROUPS}, indent=1) if "--json" in argv else report(counts, len(paths)))
    for path in empty:
        print(f"WARN  no tool call found in {path} (no session record, or a format this script cannot read)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
