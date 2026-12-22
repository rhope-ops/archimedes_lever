#!/usr/bin/env python3
"""Anax cache warm-up: fetch every locked Anax file into .anax-cache once, before check.sh starts its parallel steps.

Run target: Python 3 (standard library only) on the developer or CI machine; check.sh runs it alone, before the app steps.
Network: as scripts/anax_stub.py (GitHub https), only for files not cached yet; none when the cache is warm.
Writes: .anax-cache/<commit>/ in the app folder (git-ignored): tools/anax_app.py (the stub's checked fetch) and the other
  locked files (the tool's own fetch_locked, each checked by SHA-256; a wrong file is not kept).
Credentials: optional GH_TOKEN or GITHUB_TOKEN (as the stub).
Prevents: parallel check.sh steps (app html build, app ui checks, project checks) downloading into one cache at once; on
  Windows os.replace then fails with WinError 5 (a file the other step has open).
Usage: python3 scripts/anax_warm.py [--app-root DIR]   (or --test);
  python3 scripts/anax_warm.py [--app-root DIR] --path REL... (print the checked cached paths; never fetches).
  Exit 0 when every locked file is cached and matches
  (or SKIP: ANAX_DIR or RADE_DIR set, or a tool too old to warm), else a FAIL line and exit 1.
"""
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anax_stub  # noqa: E402  (the kit stub next to this file: its checked tool fetch and API opener)

NEEDED = ('parser', 'read_lock', 'fetch_locked', 'open_url', 'CACHE_DIR', 'DEFAULT_MANIFEST')


def load_tool(target):
    """Import the verified tools/anax_app.py in process (no bytecode written).

    Args:
        target: its Path, checked by anax_stub.tool_path.

    Returns:
        The module.
    """
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('anax_app', target)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def warm(app_root=None, lock_file=None, opener=None):
    """Fetch tools/anax_app.py and every file of the app's lock into the cache, as the steps would, but once.

    Args:
        app_root: the app folder (default: the folder above scripts/).
        lock_file: the stub's anax.lock.json (default: scripts/anax.lock.json).
        opener: the URL opener for the tool's fetch (default: its open_url, with the stub's API fallback when a token is set).

    Returns:
        A SKIP line when nothing can be warmed, else None. A wrong SHA-256 raises ValueError (the stub) or SystemExit with
        the tool's FAIL message; nothing wrong is kept.
    """
    if os.environ.get('ANAX_DIR') or os.environ.get('RADE_DIR'):
        return 'SKIP ANAX_DIR or RADE_DIR is set: the steps use that folder and no cache'
    root = Path(app_root or anax_stub.APP).resolve()
    mod = load_tool(anax_stub.tool_path(root, lock_file))
    if not all(hasattr(mod, n) for n in NEEDED):
        return 'SKIP the locked tools/anax_app.py has no fetch_locked: each step fetches its files itself'
    if opener is None:
        tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
        api = getattr(anax_stub, 'api_opener', None)   # an older stub has none: the tool's own opener, as in the steps
        opener = api(mod.open_url) if tok and api else mod.open_url
    lock = mod.read_lock(root / Path(mod.DEFAULT_MANIFEST).parent)[0]
    mod.fetch_locked(lock, root / mod.CACHE_DIR, opener)
    return None


FAKE_TOOL = '''import hashlib, json, os, sys, threading
CACHE_DIR, DEFAULT_MANIFEST = '.anax-cache', 'scripts/paste_bundles.json'
def parser():
    pass
def open_url(url, timeout=60):
    raise OSError('no network in the test')
def read_lock(lock_dir):
    return json.loads((lock_dir / 'anax.lock.json').read_text(encoding='utf-8')), lock_dir / 'anax.lock.json'
def fetch_locked(lock, cache_root, opener=open_url):   # the steps of anax_app.py fetch_file
    for f in lock['files']:
        dest = cache_root / lock['commit'] / f['path']
        if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == f['sha256']:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = opener(f['path']).read()
        if hashlib.sha256(data).hexdigest() != f['sha256']:
            sys.exit('FAIL %s has another sha256' % f['path'])
        tmp = dest.with_name(dest.name + '.tmp%d.%d' % (os.getpid(), threading.get_ident()))
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    return cache_root / lock['commit']
'''


def locked_paths(rels, app_root=None):
    """Return the checked local paths of locked Anax files, for a check.sh step to run; never fetch, never skip.

    The steps run in parallel after the warm-up, so this only reads the cache. ANAX_DIR or RADE_DIR, when set, is read
    as the stub and the tool read it (no hash: a WARNING line on stderr). Plan: docs/plans/2026-12-17-ui-move-locked-checks.md.

    Args:
        rels: the repo-relative paths a step needs (for example scripts/usaf_palette.py and its data files).
        app_root: the app folder that holds scripts/anax.lock.json (default: the folder above scripts/).

    Returns:
        The list of Paths, in the order of rels. Raises ValueError with the FAIL reason when any is not usable.
    """
    root = Path(app_root or anax_stub.APP).resolve()
    for var in ('ANAX_DIR', 'RADE_DIR'):
        if os.environ.get(var):
            base = Path(os.environ[var])
            missing = [r for r in rels if not (base / r).is_file()]
            if missing:
                raise ValueError(f'{var} is set but has no {", ".join(missing)}')
            print(f'WARNING {var} is set: running {", ".join(rels)} from {base} without a SHA-256 check', file=sys.stderr)
            return [base / r for r in rels]
    lock_file = root / 'scripts' / 'anax.lock.json'
    try:
        lock = json.loads(lock_file.read_text(encoding='utf-8'))
        commit, files = lock['commit'], {f['path']: f['sha256'] for f in lock['files']}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ValueError(f'scripts/anax.lock.json is not a valid Anax lock ({exc.__class__.__name__})') from None
    if not (isinstance(commit, str) and len(commit) == 40 and all(c in '0123456789abcdef' for c in commit)):
        raise ValueError('scripts/anax.lock.json: commit is not a 40-character SHA')
    unlisted = [r for r in rels if r not in files]
    if unlisted:
        raise ValueError(f'scripts/anax.lock.json does not list {", ".join(unlisted)}: relock to engine-v88 or later '
                         '(python3 scripts/anax_stub.py lock <tag>)')
    out = []
    for rel in rels:
        path = root / '.anax-cache' / commit / rel
        if not path.is_file():
            raise ValueError(f'no cached {rel} for the locked Anax commit {commit[:12]}: run python3 scripts/anax_warm.py')
        if hashlib.sha256(path.read_bytes()).hexdigest() != files[rel]:
            raise ValueError(f'the cached {rel} has another SHA-256 than scripts/anax.lock.json: delete .anax-cache '
                             'and run python3 scripts/anax_warm.py')
        out.append(path)
    return out


def _two_at_once(fn):
    """Run fn in two threads that start together, as two parallel check.sh steps.

    Args:
        fn: the function to run (no arguments).

    Returns:
        The OSError and SystemExit errors the two runs raised.
    """
    errors, gate = [], threading.Barrier(2)

    def one():
        """Wait for the other thread, then run fn and keep any error."""
        gate.wait()
        try:
            fn()
        except (OSError, SystemExit) as exc:
            errors.append(exc)
    threads = [threading.Thread(target=one) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return errors


def _case(mode, page=b'<p>engine</p>\n', commit='b' * 40):
    """One case in a new app folder: 'race' (two steps fetch, no warm-up), 'warm' (warm, then two steps) or 'wrong' (bad SHA).

    Args:
        mode: the case.
        page: the bytes of the fake engine file.
        commit: the fake locked commit.
    """
    def opener(rel, timeout=60):
        """A slow fake download, so both steps are inside the fetch at the same time."""
        time.sleep(0.1)
        return io.BytesIO(page if rel == 'engine/a.txt' else b'')
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        tool = root / '.anax-cache' / commit / anax_stub.TOOL
        tool.parent.mkdir(parents=True)
        tool.write_text(FAKE_TOOL, encoding='utf-8')
        files = [{'path': anax_stub.TOOL, 'sha256': hashlib.sha256(tool.read_bytes()).hexdigest()},
                 {'path': 'engine/a.txt', 'sha256': '0' * 64 if mode == 'wrong' else hashlib.sha256(page).hexdigest()}]
        lock = root / 'scripts' / 'anax.lock.json'
        lock.parent.mkdir()
        lock.write_text(json.dumps({'repo': 'o/r', 'commit': commit, 'files': files}), encoding='utf-8')
        cached = root / '.anax-cache' / commit / 'engine' / 'a.txt'
        if mode == 'wrong':
            try:
                warm(root, lock, opener)
                raise AssertionError('a wrong SHA-256 passed the warm-up')
            except SystemExit as exc:
                assert 'FAIL' in str(exc.code), exc.code
            assert not cached.exists() and not list(cached.parent.glob('*.tmp*')), 'a wrong file was kept'
            return
        if mode == 'warm':
            assert warm(root, lock, opener) is None and cached.read_bytes() == page
        mod = load_tool(tool)
        errors = _two_at_once(lambda: mod.fetch_locked(json.loads(lock.read_text()), root / '.anax-cache', opener))
        if mode == 'race':
            assert any(isinstance(e, PermissionError) for e in errors), 'the race did not reproduce: %r' % errors
        else:
            assert errors == [] and cached.read_bytes() == page, 'the steps after the warm-up failed: %r' % errors


def _locked_tests():
    """Prove locked_paths: a good cache, a wrong hash, no cache, a path the lock does not list, ANAX_DIR and RADE_DIR."""
    def outcome(fn):
        """Return fn() or the text of the ValueError it raises."""
        try:
            return fn()
        except ValueError as exc:
            return str(exc)
    saved = {k: os.environ.pop(k) for k in ('ANAX_DIR', 'RADE_DIR') if k in os.environ}
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            root, commit, data = Path(tmpdir), 'c' * 40, b'print(1)\n'
            (root / 'scripts').mkdir()
            lock = {'repo': 'o/r', 'commit': commit, 'files': [{'path': 'a/x.py', 'sha256': hashlib.sha256(data).hexdigest()},
                                                              {'path': 'a/y.json', 'sha256': '0' * 64}]}
            (root / 'scripts' / 'anax.lock.json').write_text(json.dumps(lock), encoding='utf-8')
            got = outcome(lambda: locked_paths(['a/x.py'], root))
            assert 'no cached a/x.py' in got, got
            (root / '.anax-cache' / commit / 'a').mkdir(parents=True)
            (root / '.anax-cache' / commit / 'a' / 'x.py').write_bytes(data)
            (root / '.anax-cache' / commit / 'a' / 'y.json').write_bytes(b'{}')
            assert locked_paths(['a/x.py'], root) == [root.resolve() / '.anax-cache' / commit / 'a' / 'x.py']
            assert 'another SHA-256' in outcome(lambda: locked_paths(['a/x.py', 'a/y.json'], root))
            assert 'does not list a/z.css' in outcome(lambda: locked_paths(['a/x.py', 'a/z.css'], root))
            (root / 'scripts' / 'anax.lock.json').write_text('{}', encoding='utf-8')
            assert 'not a valid Anax lock' in outcome(lambda: locked_paths(['a/x.py'], root))
            for var in ('ANAX_DIR', 'RADE_DIR'):
                os.environ[var] = str(root / '.anax-cache' / commit)
                assert locked_paths(['a/x.py'], root) == [root / '.anax-cache' / commit / 'a' / 'x.py'], var
                assert f'{var} is set but has no a/q.py' in outcome(lambda: locked_paths(['a/q.py'], root)), var
                os.environ.pop(var)
    finally:
        os.environ.update(saved)


def _run_tests():
    """Reproduce the race with os.replace refused onto an existing file (as Windows when it is open), then the fix.

    Returns:
        Exit code 0 on pass.
    """
    real_replace, one_at_a_time = os.replace, threading.Lock()

    def win_replace(src, dst):
        """os.replace as Windows sees it when the other step has the file open: refused (check and replace as one step)."""
        with one_at_a_time:
            if Path(dst).exists():
                raise PermissionError(13, '[WinError 5] Access is denied', str(dst))
            real_replace(src, dst)
    saved = {k: os.environ.pop(k) for k in ('ANAX_DIR', 'RADE_DIR') if k in os.environ}
    os.replace = win_replace
    try:
        for mode in ('race', 'warm', 'wrong'):
            _case(mode)
        os.environ['ANAX_DIR'] = 'x'
        assert (warm() or '').startswith('SKIP'), 'ANAX_DIR must skip the warm-up'
    finally:
        os.replace = real_replace
        os.environ.pop('ANAX_DIR', None)
        os.environ.update(saved)
    _locked_tests()
    print('ANAX WARM TEST PASS')
    return 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        raise SystemExit(_run_tests())
    if '--path' in sys.argv[1:]:   # [--app-root DIR] --path REL...: print each checked locked path (check.sh steps)
        args = sys.argv[1:]
        at = args.index('--path')
        head, rels = args[:at], args[at + 1:]
        if not rels or not (head == [] or (len(head) == 2 and head[0] == '--app-root' and head[1])):
            sys.exit('usage: python3 scripts/anax_warm.py [--app-root DIR] --path REL...')
        try:
            text = '\n'.join(str(p) for p in locked_paths(rels, head[-1] if head else None))
            sys.stdout.buffer.write(text.encode() + b'\n')   # bytes: on Windows print() ends a line with CR LF
        except ValueError as exc:
            sys.exit(f'FAIL {exc}')
        raise SystemExit(0)
    if sys.argv[1:] and not (len(sys.argv) == 3 and sys.argv[1] == '--app-root'):
        sys.exit('usage: python3 scripts/anax_warm.py [--app-root DIR]   (or --test)')
    try:
        line = warm(sys.argv[2] if sys.argv[1:] else None)
    except (ValueError, OSError) as exc:
        sys.exit(f'FAIL {exc}')
    print(line or 'ANAX CACHE WARM')
