#!/usr/bin/env python3
"""Anax cache warm-up: fetch every locked Anax file into .anax-cache once, before check.sh starts its parallel steps.

Run target: Python 3 (standard library only) on the developer or CI machine; check.sh runs it alone, before the app steps.
Network: as scripts/anax_stub.py (GitHub https), only for files not cached yet; none when the cache is warm.
Writes: .anax-cache/<commit>/ in the app folder (git-ignored): tools/anax_app.py (the stub's checked fetch) and the other
  locked files (the tool's own fetch_locked, each checked by SHA-256; a wrong file is not kept).
Credentials: optional GH_TOKEN or GITHUB_TOKEN (as the stub).
Prevents: parallel check.sh steps (app html build, app ui checks, project checks) downloading into one cache at once; on
  Windows os.replace then fails with WinError 5 (a file the other step has open).
Usage: python3 scripts/anax_warm.py [--app-root DIR]   (or --test). Exit 0 when every locked file is cached and matches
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
    print('ANAX WARM TEST PASS')
    return 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        raise SystemExit(_run_tests())
    if sys.argv[1:] and not (len(sys.argv) == 3 and sys.argv[1] == '--app-root'):
        sys.exit('usage: python3 scripts/anax_warm.py [--app-root DIR]   (or --test)')
    try:
        line = warm(sys.argv[2] if sys.argv[1:] else None)
    except (ValueError, OSError) as exc:
        sys.exit(f'FAIL {exc}')
    print(line or 'ANAX CACHE WARM')
