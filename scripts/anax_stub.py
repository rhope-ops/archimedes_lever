#!/usr/bin/env python3
"""Anax app stub: fetch the shared Anax tool at the locked commit, check its SHA-256, run it.

Run target: Python 3 (standard library only) on the developer or CI machine.
Network: https to api.github.com (Contents API) only (https-only redirects), for tools/anax_app.py, once for each lock.
Writes: .anax-cache/<commit>/tools/anax_app.py in the app folder (git-ignored).
Credentials: optional GH_TOKEN or GITHUB_TOKEN (sent to GitHub hosts only; stripped on off-GitHub redirects).
Prevents: App repos running unverified engine downloads or duplicating bootstrap fetchers.
Usage: python3 scripts/anax_stub.py build|lock|convert|verify [options]   (or --test; ANAX_DIR=<folder> overrides cache)
"""
import hashlib
import json
import os
import re
# subprocess runs only the tool that this stub checked against the lock, with no shell (bandit B404, B603).
import subprocess  # nosec B404
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent
TOOL = 'tools/anax_app.py'
# Contents API, not raw.githubusercontent.com: that host gives HTTP 404 to fine-grained tokens on private repos.
API = 'https://api.github.com/repos/%s/contents/%s?ref=%s'
GITHUB_HOSTS = {'github.com', 'raw.githubusercontent.com', 'api.github.com'}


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


def _fetch_tool(url):
    """Download the locked tool bytes over https with GitHub token auth and https-only redirects.

    Args:
        url: the https GitHub Contents API URL for tools/anax_app.py at the locked commit.

    Returns:
        The downloaded file bytes.
    """
    tok = (os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN') or '').strip()
    headers = {'Accept': 'application/vnd.github.raw'}
    headers.update({'Authorization': 'Bearer ' + tok} if tok and urllib.parse.urlsplit(url).hostname in GITHUB_HOSTS else {})
    req = urllib.request.Request(url, headers=headers)
    # Safe URL (bandit B310): fixed https host of API, checked repo/commit, HttpsRedirects, bounded timeout, SHA-256 verified.
    with urllib.request.build_opener(HttpsRedirects).open(req, timeout=60) as response:  # nosec B310
        return response.read()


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


def _run_tests():
    """Verify cache hit validation, invalid lock rejection, and HttpsRedirects protections.

    Returns:
        Exit code 0 on pass.
    """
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
        try:
            tool_path(tmp, lock)
            raise AssertionError('expected invalid lock failure')
        except ValueError:
            pass
    handler = HttpsRedirects()
    req = urllib.request.Request('https://raw.githubusercontent.com/a/b/c', headers={'Authorization': 'Bearer tok'})
    redir = handler.redirect_request(req, None, 302, 'Found', {}, 'https://objects.githubusercontent.com/file')
    assert redir is not None and not redir.has_header('Authorization')
    try:
        handler.redirect_request(req, None, 302, 'Found', {}, 'http://example.com/bad')
        raise AssertionError('expected http redirect failure')
    except ValueError:
        pass
    assert API % ('o/r', 'a/b.py', 'c') == 'https://api.github.com/repos/o/r/contents/a/b.py?ref=c'
    print('ANAX STUB TEST PASS')
    return 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        raise SystemExit(_run_tests())
    extra = [] if any(a == '--app-root' or a.startswith('--app-root=') for a in sys.argv) else ['--app-root', str(APP)]
    try:
        target = tool_path()
    except ValueError as exc:
        sys.exit(f'FAIL {exc}')
    sys.exit(subprocess.call([sys.executable, '-B', str(target)] + sys.argv[1:] + extra))  # nosec B603
