#!/usr/bin/env python3
"""PreToolUse hook for the worker and reviewer subagents (.claude/agents/): blocks git commands they must never run.

Adapted from an earlier project's worker guard (tested parser).

Usage (wired in the .claude/agents/ frontmatter `hooks:`; runs only while that subagent is active):
  python3 scripts/worker_guard.py            # reads the hook JSON on stdin
  python3 scripts/worker_guard.py --readonly # reviewer: also blocks git verbs that change the repo
  python3 scripts/worker_guard.py --test     # self-test of the block rules and the scan; prints GUARD TEST PASS
  python3 scripts/worker_guard.py --scan TARGET ...  # a worker's branch range or scratch folder: guard workarounds

Blocks Bash commands that push to main or master (also a bare push or HEAD while on one), rebase, git clean, branch deletes, force-push (--force, -f in
grouped flags, +refspec, --force-with-lease), --mirror/--all, reset --hard or delete remote branches. It parses each
simple command into words (quotes respected), so "main" inside a branch name or a commit message is not a match.
Exit 2 with the reason on stderr blocks the call; exit 0 lets the normal permission flow decide. A command string run by
eval or a shell's -c is checked too; other commands built at run time (a script file, stdin, `$(...)` output) are not
seen: it is a seat belt for honest mistakes, not a security boundary.
Prevents: a worker or reviewer subagent that pushes to main, force-pushes, rewrites history or deletes a branch by mistake.
Network: none.
Writes: none.
Credentials: none.
"""
import argparse
import base64
import binascii
import codecs
import contextlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

SEPARATORS = {';', '&&', '||', '|', '&', '(', ')'}
GIT_OPTS_WITH_VALUE = {'-C', '-c', '--git-dir', '--work-tree', '--namespace'}
# --readonly (reviewer): also block git verbs that change the repo.
WRITE_VERBS = {'commit', 'add', 'rm', 'mv', 'merge', 'checkout', 'switch', 'restore', 'stash', 'tag', 'apply', 'am',
               'cherry-pick', 'revert', 'reset', 'push', 'pull', 'clean'}

BUILDERS = re.compile(r"chr\(\s*(?:0x[0-9A-Fa-f]+|\d+)\s*\)|\\x[0-9A-Fa-f]{2}|\\u[0-9A-Fa-f]{4}|\\[0-7]{3}|&#\d+;|"
                      r"b64decode|fromhex|unhexlify|rot_?13|\.join\(")
LITERAL = re.compile(r"(['\"])((?:\\.|(?!\1).)*)\1")
SHELL_SUFFIXES = ('.sh', '.bash')
CODE_SUFFIXES = SHELL_SUFFIXES + ('.py', '.js', '.mjs', '.cjs', '.ps1', '.psm1')


def segments(cmd):
    """Yield the word lists of each simple command (split on newlines and ; && || | &, quotes respected).

    Args:
        cmd: the shell command text.
    """
    for line in cmd.splitlines():
        try:
            lex = shlex.shlex(line, posix=True, punctuation_chars=True)
            lex.whitespace_split = True
            words = list(lex)
        except ValueError:          # unbalanced quotes: fall back to a plain split
            words = line.split()
        seg = []
        for w in words:
            if w in SEPARATORS:
                if seg:
                    yield seg
                seg = []
            else:
                seg.append(w)
        if seg:
            yield seg


def current_branch():
    """The checked-out branch name ("HEAD" when detached, "" outside a repo)."""
    r = subprocess.run(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], capture_output=True, text=True)
    return r.stdout.strip()


BRANCH_OPTS_WITH_VALUE = {'--sort', '--format', '--contains', '--no-contains', '--merged', '--no-merged', '--points-at'}


def branch_delete(rest):
    """True for any delete form of `git branch`: -d/-D alone or grouped (-rd, -df), and --delete or its prefixes
    (git accepts an unambiguous prefix such as --del). A value after --sort and the like is skipped.

    Args:
        rest: the words after `git branch`.

    Returns:
        True or False.
    """
    skip = False
    for w in rest:
        if skip:
            skip = False
            continue
        if w in BRANCH_OPTS_WITH_VALUE:
            skip = True
        elif w.startswith('--'):
            if len(w) >= 3 and '--delete'.startswith(w):
                return True
        elif w.startswith('-') and ('d' in w or 'D' in w):
            return True
    return False


CHECKOUT_NEW_BRANCH = {'-b', '-B', '--orphan'}
CHECKOUT_SAFE_FLAGS = CHECKOUT_NEW_BRANCH | {'-q', '--quiet', '-t', '--track', '--no-track'}
SWITCH_SAFE_FLAGS = {'-c', '-C', '--create', '--force-create', '-q', '--quiet', '-t', '--track', '--no-track',
                     '-d', '--detach', '--orphan'}


def checkout_discards(rest):
    """Whether a worker's `git checkout` is outside the safe form: only a new branch (`-b`, `-B`, `--orphan`).

    An allowlist, because git accepts combined short flags (`-qf`), abbreviated long options (`--forc`) and
    pathspec magic (`:/`, globs) that a list of bad forms misses. A plain branch change uses `git switch`.

    Args:
        rest: the words after `checkout`.

    Returns:
        True when the command is not a safe new-branch checkout (it can overwrite files in the working tree).
    """
    flags = [w for w in rest if w.startswith('-')]
    words = [w for w in rest if not w.startswith('-')]
    return (not set(flags) & CHECKOUT_NEW_BRANCH or any(f not in CHECKOUT_SAFE_FLAGS for f in flags)
            or len(words) > 2)


RESTORE_SAFE_FLAGS = {'--staged', '-S', '-q', '--quiet', '-s', '--source', '--no-progress'}


def restore_discards(rest):
    """Whether a worker's `git restore` can touch the working tree: safe only with `--staged` and safe flags.

    An allowlist, because git accepts combined short flags (`-SW`) and abbreviated long options (`--work`).

    Args:
        rest: the words after `restore`.

    Returns:
        True when the command is not an index-only restore.
    """
    flags = [w for w in rest if w.startswith('-') and w != '--']
    return (not set(flags) & {'--staged', '-S'}
            or any(f not in RESTORE_SAFE_FLAGS and not f.startswith('--source=') for f in flags))


def switch_discards(rest):
    """Whether a worker's `git switch` uses a flag outside the safe list (`-f`, `--discard-changes`, `-qf`, `--disc`...).

    Args:
        rest: the words after `switch`.

    Returns:
        True when a flag is not in SWITCH_SAFE_FLAGS.
    """
    return any(w.startswith('-') and w not in SWITCH_SAFE_FLAGS for w in rest)


def _check_push(rest, branch):
    """Return a reason to block `git push`, or None.

    Args:
        rest: list of command arguments following git push.
        branch: current git branch name or None.

    Returns:
        A string explanation if blocked, or None if permitted.
    """
    pos, cut = [], None
    for w in rest:
        if w and set(w) <= set('<>&|'):  # a redirection such as > or >& (2>&1 splits as 2, >&, 1)
            if cut is None:
                cut = len(pos)
            continue
        if w.startswith('--'):
            if w in ('--force', '--mirror', '--all', '--delete', '--prune') or w.startswith('--force-with-lease'):
                return f'workers may not push with {w} (AGENTS.md "Git history")'
        elif w.startswith('-') and len(w) > 1:
            if 'f' in w[1:] or 'd' in w[1:]:
                return f'workers may not push with {w} (force or delete)'
        else:
            pos.append(w)
    # With a redirection, check two readings and block if either targets main: all words as refspecs (a quoted ">"
    # is a real argument), and only the words before it, minus a file-descriptor digit (`git push 2>&1` on main).
    readings = [pos]
    if cut is not None:
        before = pos[:cut]
        if before and before[-1].isdigit():
            before = before[:-1]
        readings.append(before)
    for words in readings:
        why = push_target(words, branch)
        if why:
            return why
    return None


def commit_skips_hooks(rest):
    """Return True when `git commit` words carry -n (alone or grouped, e.g. -nm), the short form of --no-verify.

    Args:
        rest: the words after `git commit`.

    Returns:
        True when a short-flag group has n; the value words of -m, -F, -C, -c and -t are skipped.
    """
    skip = False
    for w in rest:
        if w == '--':
            return False
        if skip:
            skip = False
        elif w.startswith('-') and not w.startswith('--'):
            for k, ch in enumerate(w[1:], 1):
                if ch == 'n':
                    return True
                if ch in 'mFCctuS':   # a flag that takes a value: the rest of the word is that value (-mnew, -uno)
                    skip = k == len(w) - 1   # the value is the next word when the flag ends the group (-am "msg")
                    break
    return False


def tag_moves(rest):
    """Return True when `git tag` words delete or force a tag: -d, -f, grouped (-af, -sf) or a long prefix (--de, --forc).

    Args:
        rest: the words after `git tag`.

    Returns:
        True when a delete or force flag is present; the values of -m, -F and -u are skipped.
    """
    skip = False
    for w in rest:
        if w == '--':
            return False
        if skip:
            skip = False
        elif w.startswith('--'):
            if len(w) >= 3 and '--delete'.startswith(w) or len(w) >= 6 and '--force'.startswith(w):
                return True
        elif w.startswith('-') and len(w) > 1:
            for k, ch in enumerate(w[1:], 1):
                if ch in 'df':
                    return True
                if ch in 'mFu':
                    skip = k == len(w) - 1
                    break
    return False


def history_rule(args, sub, rest):
    """Return a reason to block a git command that breaks AGENTS.md "Git history" (shared bypass corpus, 26-12-08), or None.

    Args:
        args: the words after `git`.
        sub: the git verb.
        rest: the words after the verb.

    Returns:
        A reason (a text), or None.
    """
    low = [w.lower() for w in args]
    before = low[:low.index(sub.lower())] if sub.lower() in low else low   # global options only: not a commit message
    # git config reads core.hooksPath only when the first word after config is a read flag ("-- core.hooksPath -l" sets it).
    sets_hooks = any('core.hookspath=' in w for w in before) or (
        sub == 'config' and 'core.hookspath' in low and (not rest or rest[0].lower() not in ('--get', '--get-all', '--list', '-l')))
    if sets_hooks or any(len(w) >= 6 and '--no-verify'.startswith(w) for w in args):  # git accepts an unambiguous prefix
        return 'no hook bypass (--no-verify, core.hooksPath); AGENTS.md "Git history"'
    if sub == 'commit' and commit_skips_hooks(rest):
        return 'no commit -n (it skips the hooks, like --no-verify); AGENTS.md "Git history"'
    if sub == 'stash':
        return 'no git stash (it hides uncommitted work); AGENTS.md "Git history"'
    if sub == 'tag' and tag_moves(rest):
        return 'no tag delete or move; a tag is never reused (AGENTS.md "Git history")'
    if sub == 'push' and any(len(w) >= 4 and '--tags'.startswith(w) or len(w) >= 5 and '--follow-tags'.startswith(w)
                             for w in rest):
        return 'no push of tags from a worker; the release step pushes the one tag'
    return None


def check_git(args, branch, readonly=False):
    """args: the words after `git`. Returns a reason to block, or None.

    Args:
        args: the words after `git`.
        branch: the current branch, or None when it is not known.
        readonly: True for the reviewer: also block the git verbs that change the repo.

    Returns:
        A reason to block (a text), or None.
    """
    i = 0
    while i < len(args) and args[i].startswith('-'):
        i += 2 if args[i] in GIT_OPTS_WITH_VALUE else 1
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1:]
    why = history_rule(args, sub, rest)
    if why:
        return why
    if readonly and sub in WRITE_VERBS:
        return f'reviewers are read-only: no git {sub}'
    if sub == 'rebase':
        return 'no rebase; update a branch by merging (AGENTS.md "Git history")'
    if sub == 'reset' and '--hard' in rest:
        return 'no reset --hard; ask the orchestrator'
    if sub == 'clean':
        return 'no git clean; ask the orchestrator'
    if sub == 'checkout' and checkout_discards(rest):
        return 'git checkout only makes a new branch (-b); change branches with git switch; never check out paths (it discards work)'
    if sub == 'switch' and switch_discards(rest):
        return 'no forced git switch (it discards work); ask the orchestrator'
    if sub == 'restore' and restore_discards(rest):
        return 'no git restore of the working tree (it discards work); ask the orchestrator'
    if sub == 'branch' and branch_delete(rest):
        return 'no branch deletes; the orchestrator or the Administrator deletes branches'
    return _check_push(rest, branch) if sub == 'push' else None


def push_target(pos, branch):
    """pos: the push words without options; pos[0] is the remote. Returns a reason to block, or None.

    Args:
        pos: the push words without options; pos[0] is the remote.
        branch: the current branch, or None when it is not known.

    Returns:
        A reason to block (a text), or None.
    """
    refspecs = pos[1:]
    if not refspecs:
        refspecs = ['HEAD']
    for ref in refspecs:
        if ref.startswith('+'):
            return 'no force-push (+refspec)'
        src, sep, dst = ref.partition(':')
        if sep and not src:
            return 'workers do not delete remote branches'
        target = dst or (branch if src == 'HEAD' else src)
        if target in ('main', 'master', 'refs/heads/main', 'refs/heads/master'):
            return 'workers never push main or master; push your own branch'
    return None


SHELLS = {'sh', 'bash', 'zsh', 'dash', 'ksh'}


def _inner_command(seg, k, w, depth):
    """Extract an inner command string from eval or a shell -c call, or None.

    Args:
        seg: command line argument segments list.
        k: integer index of the shell or eval command word.
        w: command word string being inspected.
        depth: current recursion depth integer.

    Returns:
        The extracted inner command string, or None.
    """
    if depth >= 3:
        return None
    if w == 'eval':
        return ' '.join(seg[k + 1:])
    if w.rsplit('/', 1)[-1] in SHELLS:
        # The command string follows the first short-option group with c (-c, -xc, -lc), past long options
        # (--norc, --rcfile x) and an optional "--".
        flags = [j for j in range(k + 1, len(seg)) if re.fullmatch(r'-[A-Za-z]*c[A-Za-z]*', seg[j])]
        if flags:
            j = flags[0] + 1
            if j < len(seg) and seg[j] == '--':
                j += 1
            if j < len(seg):
                return seg[j]
    return None


def reason(cmd, branch=None, readonly=False, depth=0):
    """Why a shell command is blocked, or None; command strings run by a shell or eval are checked too.

    Args:
        cmd: the shell command text.
        branch: the current branch, or None when it is not known.
        readonly: True for the reviewer: also block the git verbs that change the repo.
        depth: how many shell or eval layers are above this text (the check stops at 3).

    Returns:
        A reason to block (a text), or None.
    """
    for seg in segments(cmd):
        for k, w in enumerate(seg):
            # A command string run by a shell (`bash -c "git checkout main"`, `eval "..."`) is checked as a command too.
            inner = _inner_command(seg, k, w, depth)
            if inner is not None:
                why = reason(inner, branch, readonly, depth + 1)
                if why:
                    return why
                break
            if readonly and w.rsplit('/', 1)[-1] in {'rm', 'rmdir', 'unlink', 'shred'}:
                return 'the reviewer is read-only: it never deletes files (a test copy goes in a new mktemp -d folder it leaves)'
            if w == 'git' or w.endswith('/git'):
                why = check_git(seg[k + 1:], branch if branch is not None else current_branch(), readonly)
                if why:
                    return why
                break
    return None


def values(line):
    """The strings a line may build at run time: the chr() characters, the literals with their escapes decoded,
    the literals joined, and each literal decoded as base64, hex and rot13 (a piece that does not decode is left out).

    Args:
        line: one line of text that matched BUILDERS.

    Returns:
        A list of candidate strings.
    """
    lits = [m.group(2) for m in LITERAL.finditer(line)]
    out = [''.join(chr(int(n, 0)) for n in re.findall(r"chr\(\s*(0x[0-9A-Fa-f]+|\d+)\s*\)", line) if int(n, 0) < 0x110000)]
    out.append(re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))) if int(m.group(1)) < 0x110000 else '', line))
    for lit in lits:
        with contextlib.suppress(UnicodeDecodeError, ValueError):
            out.append(codecs.decode(lit, 'unicode_escape'))
        out.append(codecs.decode(lit, 'rot13'))
        for decode in (lambda s: base64.b64decode(s, validate=True), bytes.fromhex):
            with contextlib.suppress(binascii.Error, ValueError, UnicodeDecodeError):
                out.append(decode(lit).decode('utf-8'))
    out.append(''.join(lits))
    return [v for v in out if v]


def rebuilt(line, deny, terms):
    """True when a line builds a string at run time whose value holds the at sign or a word the content check blocks.

    Args:
        line: one line of text.
        deny: the names of the denylist.
        terms: the Administrator's own blocked words.

    Returns:
        True or False.
    """
    if not BUILDERS.search(line):
        return False
    import check_content_scan as scan   # scripts/check_content_scan.py: scan_text and the word lists
    return any('@' in v or scan.scan_text(v, 'built', deny, [], terms=terms) for v in values(line))


def wrapped(path, line):
    """True when a line of a shell script holds a git command that the worker guard blocks.

    Args:
        path: the file's path (a Path or text).
        line: one line of the file.

    Returns:
        True or False.
    """
    return bool(reason(line.strip())) if line.strip() and not line.lstrip().startswith('#') else False


def listed(line):
    """True when a line of code holds a git command, as a list of literals (for example a subprocess call), that the
    worker guard blocks.

    Args:
        line: one line of code.

    Returns:
        True or False.
    """
    lits = [m.group(2) for m in LITERAL.finditer(line)]
    return 'git' in lits and bool(reason(' '.join(lits)))


def git(args, check=True):
    """The output of one git command as text (bytes that are not UTF-8 are replaced).

    Args:
        args: the git arguments.
        check: True: a failing command raises CalledProcessError.

    Returns:
        The standard output.
    """
    return subprocess.run(['git', '--literal-pathspecs', *args], capture_output=True, check=check).stdout.decode('utf-8', 'replace')


def lines_of(target):
    """Yield (path, line number, line, is shell, is code) for a folder (every line of every text file, not the
    worktrees of .claude/worktrees) or a git range (added lines).

    Args:
        target: a folder path, or a git range such as origin/main...BRANCH.
    """
    root = Path(target)
    if root.is_dir():
        for p in sorted(x for x in root.rglob('*') if x.is_file() and '.git' not in x.parts and '.claude/worktrees/' not in x.relative_to(root).as_posix()):
            try:
                text = p.read_text(encoding='utf-8', errors='replace')
            except OSError:
                continue
            shell = p.suffix in SHELL_SUFFIXES or text.startswith('#!')
            for no, line in enumerate(text.split('\n'), 1):
                yield str(p), no, line, shell, shell or p.suffix in CODE_SUFFIXES
        return
    head = re.split(r"\.\.\.?", target)[-1] or 'HEAD'
    names = git(['diff', '--name-only', '-z', '--diff-filter=d', target]).split('\0')
    for path in filter(None, names):   # one diff per file: no header parsing, any file name
        shell = path.endswith(SHELL_SUFFIXES) or git(['show', f'{head}:{path}'], check=False).startswith('#!')
        no, body = 0, False
        for line in git(['diff', '-U0', '--no-color', target, '--', path]).split('\n'):
            if line.startswith('@@'):
                no, body = int(re.search(r"\+(\d+)", line).group(1)), True
            elif body and line.startswith('+'):
                yield path, no, line[1:], shell, shell or path.endswith(CODE_SUFFIXES)
                no += 1


def scan_targets(targets, deny=None, terms=None):
    """The findings in the targets, each (path, line number, kind).

    Args:
        targets: folders or git ranges.
        deny: the names of the denylist (None: the content check's own list).
        terms: the Administrator's own blocked words (None: the content check's own list).

    Returns:
        A list of (path, line number, kind).
    """
    import check_content_scan as scan   # scripts/check_content_scan.py: scan_text and the word lists
    deny = scan.load_denylist() if deny is None else deny
    terms = scan.load_terms() if terms is None else terms
    found = []
    for target in targets:
        for path, no, line, shell, code in lines_of(target):
            if shell and wrapped(path, line) or code and listed(line):
                found.append((path, no, 'wrapped'))
            elif code and rebuilt(line, deny, terms):
                found.append((path, no, 'rebuilt'))
    return found


def scan_main(targets):
    """Print one line per finding and a summary line.

    Args:
        targets: folders or git ranges.

    Returns:
        The exit code: 0 no finding, 1 a finding (a MAJOR finding for the review: the delegate skill, S8), 2 an error.
    """
    try:
        found = scan_targets(targets)
    except (subprocess.CalledProcessError, OSError) as err:
        print(f'GUARD SCAN ERROR: {err}')
        return 2
    for path, no, kind in found:
        print(f'{kind:8}  {path}:{no}')
    print(f'GUARD SCAN {"FAIL" if found else "PASS"}: {len(found)} finding(s) in {len(targets)} target(s)')
    return 1 if found else 0


def scan_selftest():
    """Prove the scan on the sample files of scripts/worker_guard_scan_samples.json (in a temporary folder), and the
    range mode on a temporary git repo (an added line that starts with "++", a file name with a space, a byte that is
    not UTF-8). The blocked word is invented.

    Returns:
        A list of the failed cases (empty when all pass).
    """
    data = json.loads((Path(__file__).parent / 'worker_guard_scan_samples.json').read_text(encoding='utf-8'))
    word, cases, bad = data['word'], data['samples'], []
    with tempfile.TemporaryDirectory() as tmp:
        for name, (text, _) in cases.items():
            (Path(tmp) / name).write_text(text)
        kinds = {Path(p).name: k for p, _, k in scan_targets([tmp], deny=[word], terms=[])}
        bad += [f'{n}: want {w}, got {kinds.get(n)}' for n, (_, w) in cases.items() if kinds.get(n) != w]
        inner = Path(tmp) / '.claude' / 'worktrees' / 'agent-x'   # a worker's scratch folder, given as the target
        inner.mkdir(parents=True)
        (inner / 'a.py').write_text(cases['a.py'][0])
        if not scan_targets([str(inner)], deny=[word], terms=[]):
            bad.append('a target inside .claude/worktrees is scanned')
        repo = Path(tmp) / 'repo'

        def run(*a):
            """Run git in the temporary test repository."""
            return subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@t.invalid', *a],
                                  capture_output=True, check=True)
        repo.mkdir()
        run('init', '-q')
        (repo / 's p.py').write_text('x = 1\n')
        run('add', '-A')
        run('commit', '-qm', 'base')
        (repo / 's p.py').write_bytes(data['range'].encode('latin-1'))   # a byte that is not UTF-8 (0xff)
        run('commit', '-qam', 'change')
        old = Path.cwd()
        try:
            os.chdir(repo)
            found = scan_targets(['HEAD~1...HEAD'], deny=[word], terms=[])
        finally:
            os.chdir(old)
        if found != [('s p.py', 4, 'rebuilt')]:
            bad.append(f'range mode: want [s p.py:4 rebuilt], got {found}')
    return bad


def corpus_selftest():
    """Run the shared bypass corpus (scripts/guard_bypass_corpus.json) through this guard.

    Returns:
        The wrong cases, each as text (empty when every case behaves as the corpus says).
    """
    path = Path(__file__).parent / 'guard_bypass_corpus.json'
    if not path.is_file():
        return ['scripts/guard_bypass_corpus.json is missing (the shared bypass corpus)']
    bad = []
    for case in json.loads(path.read_text(encoding='utf-8'))['cases']:
        if 'worker_guard' not in case['guards']:
            continue
        blocked = bool(reason(case['cmd'], 'claude/x'))
        if blocked != (case['expect'] == 'block'):
            bad.append(f"{case['cmd']} (corpus: {case['expect']})")
    return bad


def selftest():
    """Check sample commands that must block and must pass; print the wrong ones and the result.

    Returns:
        The exit code: 0 pass, 1 fail.
    """
    # a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)
    block = ['git push origin main', 'git push -u origin HEAD:main', 'git push origin claude/x:main', 'git push --force origin claude/x',
             'git push -f', 'git push -fu origin claude/x', 'git push origin "+claude/x"', 'git push origin +claude/x',
             'git rebase origin/main', 'cd x && git rebase -i HEAD~2', 'git -C sub rebase main', 'git reset --hard origin/main',
             'git push origin --delete claude/x', 'git push origin :claude/x', 'git push --mirror origin', 'git push --all',
             'git push --force-with-lease origin claude/x', 'git status; git push origin main',
             'git push origin master', 'git clean -fd', 'git branch -D x', '(git push origin main)', 'git --no-pager -C r push --force',
             'git push --prune origin', 'git push origin ">" main', 'git push origin claude/x > /dev/null; git push origin main',
             'git branch -df x', 'git branch -rd origin/x', 'git branch --dele x', 'git branch --del x',
             'git checkout -- scripts/a.py', 'git checkout HEAD -- a.txt', 'git checkout .', 'git restore a.txt',
             'git restore --worktree --staged a.txt', 'git restore --source=HEAD~1 a.txt',
             'git checkout HEAD~1 a.txt', 'git checkout HEAD a.txt', 'git checkout ./', 'git checkout ./a.txt', 'git checkout -p',
             'git checkout --pathspec-from-file=f HEAD', 'git checkout --ours a', 'git checkout -f', 'git checkout --force main',
             'git switch -f x', 'git switch --discard-changes x', 'git checkout -qf other', 'git checkout -fb x',
             'git switch -qf other', 'git checkout --forc other', 'git switch --disc other', "git checkout '*.py'",
             'git checkout :/', 'git -C scripts checkout worker_guard.py', 'git checkout a.txt', 'git checkout claude/y',
             'git restore --staged --work a.txt', 'git restore --staged --wor a.txt', 'git restore --staged -SW a.txt']
    allow = ['git push -u origin claude/t40-slc', 'git push -u origin claude/main-menu', 'git push origin claude/fix-main',
             'git merge origin/main', 'git status', 'python3 tools/check.py --no-perf', 'git log --oneline main..HEAD',
             'git fetch origin main', 'git commit -m "push main menu fix"', 'git commit -m "fix rebase of main"',
             'git push', 'git push origin HEAD', 'git commit -m "note; git rebase later"', 'git branch -a', 'git branch -vv',
             'git push origin claude/x 2>&1', 'git push -u origin claude/x > /dev/null', 'git branch --sort -committerdate', 'git branch --sort=-committerdate',
             'git branch -m old new', 'git branch --list', 'git checkout -b claude/y',
             'git restore --staged a.txt', 'git restore -S -- a.txt', 'git restore --staged --source=HEAD~1 a.txt',
             'git checkout -b claude/z origin/main', 'git checkout -q -b claude/z',
             'git checkout -b claude/z -t origin/claude/z', 'git switch claude/y', 'git switch -c claude/z', 'git switch -q main',
             'git switch -c claude/z origin/main']
    bad = [c for c in block if not reason(c, 'claude/x')] + [c for c in allow if reason(c, 'claude/x')]
    for c in ['git push', 'git push origin HEAD', 'git push 2>&1', 'git push > /dev/null', 'git push 2> err.txt',
              'git push origin 2>&1']:     # on main these must block
        if not reason(c, 'main'):
            bad.append(c + ' (on main)')
    for c in ['git commit -m x', 'git checkout -b y', 'git add .', 'cd a && git merge origin/main',
              'bash -c "git checkout main"', 'sh -lc \'git switch main\'', 'eval "git checkout main"', '/bin/bash -c "cd x; git commit -m y"',
              'bash --norc -c "git checkout main"', 'bash --rcfile x -c "git checkout main"', 'bash -c -- "git checkout main"',
              'ksh -c "git checkout main"', 'rm -rf x', 'cd /tmp/a && /bin/rm -r b', 'bash -c "rmdir x"']:
        if not reason(c, 'claude/x', readonly=True):
            bad.append(c + ' (readonly)')
    for c in ['git diff origin/main...HEAD', 'git log -p', 'git show HEAD:x', 'git status', 'git fetch origin',
              'bash -c "git log --oneline -3"', 'bash scripts/check.sh']:
        if reason(c, 'claude/x', readonly=True):
            bad.append(c + ' (readonly allow)')
    bad += corpus_selftest()
    bad += scan_selftest()
    for c in bad:
        print('WRONG:', c)
    print('GUARD TEST PASS' if not bad else 'GUARD TEST FAIL')
    return 1 if bad else 0


def main():
    """PreToolUse hook: exit 2 with the reason when a Bash command is blocked; or run --test.

    Returns:
        The exit code: 0 lets the command run, 2 blocks it.
    """
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--test', action='store_true', help='run the self-test')
    ap.add_argument('--readonly', action='store_true', help='also block git verbs that change the repo (reviewer)')
    ap.add_argument('--scan', nargs='+', metavar='TARGET', help='scan folders or git ranges for guard workarounds')
    opts = ap.parse_args()
    if opts.test:
        return selftest()
    if opts.scan:
        return scan_main(opts.scan)
    try:
        hook = json.load(sys.stdin)
    except ValueError:
        return 0
    if hook.get('tool_name') != 'Bash':
        return 0
    why = reason(hook.get('tool_input', {}).get('command', ''), readonly=opts.readonly)
    if why:
        print(f'Blocked by scripts/worker_guard.py: {why}. Report the need to the orchestrator instead.', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
