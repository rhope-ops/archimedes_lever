#!/usr/bin/env python3
"""Anax app stub: fetch the shared Anax tool at the locked commit, check its SHA-256, run it.

Run target: Python 3 (standard library only) on the developer or CI machine.
Network: https to api.github.com (Contents API) only (https-only redirects), for tools/anax_app.py, once for each lock;
  `lock` runs the tool in process, whose HTTP 401/404 from github.com or raw is retried on api.github.com (api_opener).
Writes: .anax-cache/<commit>/tools/anax_app.py and, for build/html/ui, the other locked files (the tool's own fetch) in the
  app folder (git-ignored), while holding .anax-cache/.fetch.lock: parallel check.sh steps fetch one at a time, so no
  os.replace hits a file another step has open (Windows WinError 5).
Credentials: optional GH_TOKEN or GITHUB_TOKEN (sent to GitHub hosts only; stripped on off-GitHub redirects).
Prevents: App repos running unverified engine downloads or duplicating bootstrap fetchers.
Usage: python3 scripts/anax_stub.py build|lock|convert|verify [options]   (or --test; ANAX_DIR=<folder> overrides cache)
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
# subprocess runs only the tool that this stub checked against the lock, with no shell (bandit B404, B603).
import subprocess  # nosec B404
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent
TOOL = 'tools/anax_app.py'
# Contents API, not raw.githubusercontent.com: that host gives HTTP 404 to fine-grained tokens on private repos.
API = 'https://api.github.com/repos/%s/contents/%s?ref=%s'
GITHUB_HOSTS = {'github.com', 'raw.githubusercontent.com', 'api.github.com'}
RAW_RE = re.compile(r'https://raw\.githubusercontent\.com/([\w.-]+/[\w.-]+)/([0-9a-f]{40})/([\w./-]+)', re.A)
REL_RE = re.compile(r'https://github\.com/([\w.-]+/[\w.-]+)/releases/download/(engine-v[0-9]{1,4})/([\w.-]+)', re.A)
RELEASES, ASSET = 'https://api.github.com/repos/%s/releases/tags/%s', 'https://api.github.com/repos/%s/releases/assets/%d'


class HttpsRedirects(urllib.request.HTTPRedirectHandler):
    """Follow redirects only to https URLs; strip Authorization when redirecting off GitHub hosts."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Reject non-https redirects and strip Authorization off GitHub hosts."""
        parts = urllib.parse.urlsplit(newurl)
        if parts.scheme != 'https' or not parts.netloc:
            raise ValueError('only https redirects allowed, got: ' + newurl[:120])
        nxt = super().redirect_request(req, fp, code, msg, headers, newurl)
        if nxt is not None and parts.hostname not in GITHUB_HOSTS:
            nxt.remove_header('Authorization')
        return nxt


def _fetch_tool(url, accept='application/vnd.github.raw'):
    """Download GitHub API bytes over https with GitHub token auth and https-only redirects.

    Args:
        url: the https GitHub API URL (tools/anax_app.py at the locked commit, or a release file).
        accept: the Accept header.

    Returns:
        The downloaded file bytes.
    """
    tok = (os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN') or '').strip()
    headers = {'Accept': accept}
    headers.update({'Authorization': 'Bearer ' + tok} if tok and urllib.parse.urlsplit(url).hostname in GITHUB_HOSTS else {})
    req = urllib.request.Request(url, headers=headers)
    # Safe URL (bandit B310): fixed https host of API, checked repo/commit, HttpsRedirects, bounded timeout, SHA-256 verified.
    with urllib.request.build_opener(HttpsRedirects).open(req, timeout=60) as response:  # nosec B310
        return response.read()


def api_opener(real, fetch=_fetch_tool):
    """Wrap the tool's opener: on HTTP 401/404 (private repo, cloud session) read the file from api.github.com instead.

    Raw: Contents API. Release file: the tag's asset list, then the asset by id (never the list's URL); an unlisted asset
    keeps the 404, a listed one that fails or has another size raises OSError (never "absent"). SHA-256 checks stay.

    Args:
        real: the locked tool's open_url (url, timeout=).
        fetch: a function (url, accept) that gives bytes.

    Returns:
        The opener function.
    """
    def opener(url, timeout=60):
        """Open url with real; on HTTP 401/404 give the API bytes in a BytesIO.

        Args:
            url: the URL the tool opens.
            timeout: seconds for real (the API reads use _fetch_tool's 60 s).

        Returns:
            real's response, or a BytesIO of the API bytes.
        """
        try:
            return real(url, timeout=timeout)
        except urllib.error.HTTPError as exc:
            raw, rel = RAW_RE.fullmatch(url), REL_RE.fullmatch(url)
            if exc.code not in (401, 404) or not (raw or rel):
                raise
            if raw:
                return io.BytesIO(fetch(API % (raw[1], raw[3], raw[2])))
            listing = json.loads(fetch(RELEASES % (rel[1], rel[2]), 'application/vnd.github+json'))
            hits = [x for x in listing.get('assets', []) if isinstance(x, dict) and x.get('name') == rel[3]]
            if not hits:
                raise
            good, data = len(hits) == 1 and type(hits[0].get('id')) is int and type(hits[0].get('size')) is int, None
            try:
                data = fetch(ASSET % (rel[1], hits[0]['id']), 'application/octet-stream') if good else None
            except urllib.error.HTTPError:
                pass
            if data is None or len(data) != hits[0]['size']:
                raise OSError(f'{rel[3]} of {rel[2]}: no single listed asset of the listed size') from None
            return io.BytesIO(data)
    return opener


def tool_path(app_root=None, lock_file=None):
    """Return tools/anax_app.py from ANAX_DIR or the SHA-256-verified .anax-cache directory.

    Args:
        app_root: optional app root directory Path overriding module APP.
        lock_file: optional anax.lock.json Path overriding HERE / 'anax.lock.json'.

    Returns:
        The verified Path of tools/anax_app.py.
    """
    if os.environ.get('ANAX_DIR'):
        return Path(os.environ['ANAX_DIR']) / TOOL
    base = Path(app_root) if app_root else APP
    lock = json.loads((Path(lock_file) if lock_file else (HERE / 'anax.lock.json')).read_text(encoding='utf-8'))
    repo, commit = lock['repo'], lock['commit']
    if not (re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) and re.fullmatch(r'[0-9a-f]{40}', commit)):
        raise ValueError('anax.lock.json: bad repo or commit')
    want = [f['sha256'] for f in lock['files'] if f['path'] == TOOL]
    if len(want) != 1 or not re.fullmatch(r'[0-9a-f]{64}', want[0]):
        raise ValueError(f'anax.lock.json lists no single valid {TOOL}')
    dest = base / '.anax-cache' / commit / TOOL
    if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == want[0]:
        return dest
    data = _fetch_tool(API % (repo, TOOL, commit))
    if hashlib.sha256(data).hexdigest() != want[0]:
        raise ValueError(f'{TOOL} has another SHA-256 than the lock. Nothing was run.')
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f'{dest.name}.{os.getpid()}.tmp')
    try:
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink()
    return dest


@contextlib.contextmanager
def cache_lock(cache_root, wait=600):
    """Hold an exclusive lock on <cache_root>/.fetch.lock (other processes and threads wait; Windows and POSIX).

    Args:
        cache_root: the .anax-cache folder (Path); created when absent.
        wait: seconds to wait for the lock before OSError.

    Yields:
        Nothing; the lock is released on exit.
    """
    Path(cache_root).mkdir(parents=True, exist_ok=True)
    fd = os.open(str(Path(cache_root) / '.fetch.lock'), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if os.name == 'nt':
            import msvcrt   # LK_LOCK tries for about 10 s, then raises OSError: try again until the deadline
            end = time.monotonic() + wait
            while True:
                try:
                    msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    if time.monotonic() >= end:
                        raise
        else:
            import fcntl
            end = time.monotonic() + wait
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= end:
                        raise OSError(f'{cache_root}/.fetch.lock: still held after {wait} s') from None
                    time.sleep(0.05)
        yield
    finally:
        os.close(fd)   # closing the file releases the lock on both systems


def prefetch(argv, app_root=None, lock_file=None, opener=None):
    """Verify tools/anax_app.py and, for build/html/ui, fetch every locked file with the tool's own fetch_locked, under
    cache_lock, so steps that run at the same time never download or replace the same cache file together.

    Args:
        argv: the tool arguments (command first; --app-root included).
        app_root: optional app root Path (as tool_path).
        lock_file: optional anax.lock.json Path (as tool_path).
        opener: optional URL opener for the tool's fetch (default: its open_url, with the API fallback when a token is set).

    Returns:
        The verified Path of tools/anax_app.py. A wrong SHA-256 still fails (ValueError, or the tool's FAIL exit).
    """
    if os.environ.get('ANAX_DIR'):
        return tool_path(app_root, lock_file)
    with cache_lock((Path(app_root) if app_root else APP) / '.anax-cache'):
        target = tool_path(app_root, lock_file)
        if argv[:1] not in (['build'], ['html'], ['ui']) or os.environ.get('RADE_DIR'):
            return target
        mod = load_tool(target)
        if not all(hasattr(mod, n) for n in ('parser', 'read_lock', 'fetch_locked', 'CACHE_DIR', 'open_url')):
            return target   # an older tool: it fetches in the step itself, as before
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                args = mod.parser().parse_args(argv)
        except SystemExit:
            return target   # the step itself shows the usage error
        root = Path(args.app_root).resolve()
        if opener is None:
            tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
            opener = api_opener(mod.open_url) if tok else mod.open_url
        mod.fetch_locked(mod.read_lock(root / Path(args.manifest).parent)[0], root / mod.CACHE_DIR, opener)
        return target


def load_tool(target):
    """Import the verified tools/anax_app.py in process (no bytecode written).

    Args:
        target: its verified Path.

    Returns:
        The module.
    """
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('anax_app', target)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_tests():
    """Verify cache hit validation, invalid lock rejection, and HttpsRedirects protections.

    Returns:
        Exit code 0 on pass.
    """
    def outcome(fn):
        """Return fn() or the class of the error it raises."""
        try:
            return fn()
        except (ValueError, OSError) as exc:
            return type(exc)
    sample = b'print("ok")\n'
    sha = hashlib.sha256(sample).hexdigest()
    commit = 'a' * 40
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        cached = tmp / '.anax-cache' / commit / TOOL
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(sample)
        lock = tmp / 'anax.lock.json'
        lock.write_text(json.dumps({'repo': 'rhope-ops/anax', 'commit': commit, 'files': [{'path': TOOL, 'sha256': sha}]}), encoding='utf-8')
        assert tool_path(tmp, lock) == cached
        lock.write_text(json.dumps({'repo': 'bad repo', 'commit': 'short', 'files': []}), encoding='utf-8')
        assert outcome(lambda: tool_path(tmp, lock)) is ValueError, 'expected invalid lock failure'
    handler = HttpsRedirects()
    req = urllib.request.Request('https://raw.githubusercontent.com/a/b/c', headers={'Authorization': 'Bearer tok'})
    redir = handler.redirect_request(req, None, 302, 'Found', {}, 'https://objects.githubusercontent.com/file')
    assert redir is not None and not redir.has_header('Authorization')
    assert outcome(lambda: handler.redirect_request(req, None, 302, 'Found', {}, 'http://example.com/bad')) is ValueError
    assert API % ('o/r', 'a/b.py', 'c') == 'https://api.github.com/repos/o/r/contents/a/b.py?ref=c'
    assets = [{'id': i, 'name': n, 'size': 2, 'url': 'https://example.com/'} for i, n in enumerate('xyw')]
    web = {RELEASES % ('o/r', 'engine-v9'): json.dumps({'assets': assets}).encode(), ASSET % ('o/r', 0): b'{}', ASSET % ('o/r', 1): b'1'}
    web[API % ('o/r', 'a.py', 'c' * 40)] = b'raw'   # a raw URL is read from the Contents API (an engine-v84 tool has no such fallback)

    def serve(url, accept='', timeout=0):
        """A fake GitHub: the bytes of web, else HTTP 404."""
        if url not in web:
            raise urllib.error.HTTPError(url, 404, 'Not Found', {}, None)
        return web[url]
    rel = 'https://github.com/o/r/releases/download/engine-v9/'   # x by id, raw by Contents API; z, non-GitHub: 404; y, w: refused
    for url, want in ((rel + 'x', b'{}'), ('https://raw.githubusercontent.com/o/r/%s/a.py' % ('c' * 40), b'raw'),
                      (rel + 'z', urllib.error.HTTPError), ('https://example.com/a', urllib.error.HTTPError),
                      (rel + 'y', OSError), (rel + 'w', OSError)):
        assert outcome(lambda u=url: api_opener(serve, serve)(u).read()) == want, url
    _race_test()
    print('ANAX STUB TEST PASS')
    return 0


FAKE_TOOL = '''import argparse, hashlib, json, os, sys, threading
CACHE_DIR = '.anax-cache'
def open_url(url, timeout=60):
    raise OSError('no network in the test')
def parser():
    top = argparse.ArgumentParser()
    p = top.add_subparsers(dest='command', required=True).add_parser('html')
    p.add_argument('--app-root', default='.')
    p.add_argument('--manifest', default='scripts/paste_bundles.json')
    return top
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
    """Run fn in two threads that start together.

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


def _race_case(mode, page=b'<p>engine</p>\n', commit='b' * 40):
    """One race case in a new app folder: 'control' (the tool's fetch, no lock), 'locked' (prefetch) or 'wrong' (bad SHA).

    Args:
        mode: the case.
        page: the bytes of the fake engine file.
        commit: the fake locked commit.
    """
    def opener(rel, timeout=60):
        """A slow fake download, so both runs are inside the fetch at the same time."""
        time.sleep(0.1)
        return io.BytesIO(page if rel == 'engine/a.txt' else b'')
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        tool = root / '.anax-cache' / commit / TOOL
        tool.parent.mkdir(parents=True)
        tool.write_text(FAKE_TOOL, encoding='utf-8')
        files = [{'path': TOOL, 'sha256': hashlib.sha256(tool.read_bytes()).hexdigest()},
                 {'path': 'engine/a.txt', 'sha256': '0' * 64 if mode == 'wrong' else hashlib.sha256(page).hexdigest()}]
        lock = root / 'scripts' / 'anax.lock.json'
        lock.parent.mkdir()
        lock.write_text(json.dumps({'repo': 'o/r', 'commit': commit, 'files': files}), encoding='utf-8')
        cached = root / '.anax-cache' / commit / 'engine' / 'a.txt'
        if mode == 'control':
            mod = load_tool(tool)
            errors = _two_at_once(lambda: mod.fetch_locked(json.loads(lock.read_text()), root / '.anax-cache', opener))
            assert any(isinstance(e, PermissionError) for e in errors), 'the race did not reproduce: %r' % errors
            return
        errors = _two_at_once(lambda: prefetch(['html', '--app-root', str(root)], root, lock, opener))
        if mode == 'locked':
            assert errors == [] and cached.read_bytes() == page, 'concurrent prefetch failed: %r' % errors
        else:
            assert len(errors) == 2 and all(isinstance(e, SystemExit) and 'FAIL' in str(e.code) for e in errors), errors
            assert not cached.exists() and not list(cached.parent.glob('*.tmp*')), 'a wrong file was kept'


def _race_test():
    """Two steps fetch into one cache at once, with os.replace onto an existing file refused as on Windows (WinError 5).

    Without cache_lock the race gives PermissionError (the control); prefetch in both steps gives none, and a wrong
    SHA-256 still fails with nothing kept.
    """
    real_replace, one_at_a_time = os.replace, threading.Lock()

    def win_replace(src, dst):
        """os.replace as Windows sees it when the other step has the file open: refused (check and replace as one step)."""
        with one_at_a_time:
            if Path(dst).exists():
                raise PermissionError(13, '[WinError 5] Access is denied', str(dst))
            real_replace(src, dst)
    os.replace = win_replace
    try:
        for mode in ('control', 'locked', 'wrong'):
            _race_case(mode)
    finally:
        os.replace = real_replace


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        raise SystemExit(_run_tests())
    extra = [] if any(a == '--app-root' or a.startswith('--app-root=') for a in sys.argv) else ['--app-root', str(APP)]
    try:
        target = prefetch(sys.argv[1:] + extra)
    except ValueError as exc:
        sys.exit(f'FAIL {exc}')
    if sys.argv[1:2] == ['lock']:   # the verified locked tool, in process, with the API opener (an old tool has none)
        mod = load_tool(target)
        tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')   # no token: the tool's own gh fallback stays
        kw = {'opener': api_opener(mod.open_url)} if tok else {}
        sys.exit(mod.cmd_lock(mod.parser().parse_args(sys.argv[1:] + extra), **kw))
    sys.exit(subprocess.call([sys.executable, '-B', str(target)] + sys.argv[1:] + extra))  # nosec B603
