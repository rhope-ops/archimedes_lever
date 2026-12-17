#!/usr/bin/env python3
"""Schima packager stub: fetch the locked Schima package, verify SHA-256, and run `python3 -m schima`.

Purpose:     Zero-dependency cross-repo stub that runs Schima's shared Flow packager/linter at a SHA-256 lock.
Inputs:      CLI arguments forwarded to `python3 -m schima` (or `--test`) and `scripts/schima.lock.json`.
Outputs:     Process exit code and stdout/stderr from `python3 -m schima`.
How to run:  `python3 scripts/schima_stub.py validate|compile|package-raw|lint [options]` (`SCHIMA_DIR=<dir>` overrides cache).
             `--fetch` fills and verifies the cache only and runs no Schima code (CI fills it with a token this way).
Network:     https to api.github.com (Contents API) only (https-only redirects), once per locked commit.
Writes:      `.schima-cache/<commit>/schima/*.py` in the repo root (git-ignored).
Prevents:    App repos forking Flow XML/ZIP packagers or running unverified packager downloads.
Credentials: optional `GH_TOKEN` or `GITHUB_TOKEN` (sent to GitHub hosts only; stripped on off-GitHub redirects).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
# subprocess runs only `python3 -B -m schima` against files verified by SHA-256 (bandit B404, B603).
import subprocess  # nosec B404
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent
LOCK_FILE = HERE / "schima.lock.json"
# Contents API, not raw.githubusercontent.com: that host gives HTTP 404 to fine-grained tokens on private repos.
API = "https://api.github.com/repos/%s/contents/%s?ref=%s"
GITHUB_HOSTS = {"github.com", "raw.githubusercontent.com", "api.github.com"}


class HttpsRedirects(urllib.request.HTTPRedirectHandler):
    """Follow redirects only to https URLs; strip Authorization when redirecting off GitHub hosts."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Reject non-https redirect targets and strip Authorization off GitHub hosts."""
        parts = urllib.parse.urlsplit(newurl)
        if parts.scheme != "https" or not parts.netloc:
            raise ValueError("only https redirects allowed, got: " + newurl[:120])
        nxt = super().redirect_request(req, fp, code, msg, headers, newurl)
        if nxt is not None and parts.hostname not in GITHUB_HOSTS:
            nxt.remove_header("Authorization")
        return nxt


def _fetch_file(url: str) -> bytes:
    """Download one locked file over https with optional GitHub token auth and https-only redirects.

    Args:
        url: The https GitHub Contents API URL for a locked Schima file.

    Returns:
        The downloaded raw file bytes.
    """
    tok = (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()
    headers = {"Accept": "application/vnd.github.raw"}
    headers.update({"Authorization": "Bearer " + tok} if tok and urllib.parse.urlsplit(url).hostname in GITHUB_HOSTS else {})
    req = urllib.request.Request(url, headers=headers)
    # Safe URL (bandit B310): fixed https API host, regex-checked repo/commit, HttpsRedirects, bounded timeout, SHA-256 verified.
    with urllib.request.build_opener(HttpsRedirects).open(req, timeout=60) as response:  # nosec B310
        return response.read()


def _write_atomic(dest: Path, data: bytes) -> None:
    """Write verified bytes to `dest` using a PID-scoped temporary file and atomic replace.

    Args:
        dest: Final cache file path.
        data: SHA-256-verified file bytes.

    Returns:
        None.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f"{dest.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink()


def package_root(lock_path: Path | None = None, cache_base: Path | None = None) -> Path:
    """Return the import root for `schima`: `SCHIMA_DIR` if set, else the SHA-256-verified cache.

    Args:
        lock_path: Optional override path to `schima.lock.json` (for tests).
        cache_base: Optional override base directory for `.schima-cache` (for tests).

    Returns:
        Path to the directory containing the `schima/` Python package.
    """
    if os.environ.get("SCHIMA_DIR"):
        root = Path(os.environ["SCHIMA_DIR"]).resolve()
        if not (root / "schima" / "__main__.py").is_file():
            raise ValueError(f"SCHIMA_DIR does not contain schima/__main__.py: {root}")
        return root

    lock = json.loads((lock_path or LOCK_FILE).read_text(encoding="utf-8"))
    repo, commit = lock.get("repo", ""), lock.get("commit", "")
    if not (re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) and re.fullmatch(r"[0-9a-f]{40}", commit)):
        raise ValueError("schima.lock.json: bad repo or commit")
    entries = lock.get("files") or []
    if not entries:
        raise ValueError("schima.lock.json lists no files")

    root = (cache_base or (APP / ".schima-cache")) / commit
    for entry in entries:
        rel, want = entry.get("path", ""), entry.get("sha256", "")
        if not re.fullmatch(r"schima/[A-Za-z0-9_.-]+\.py", rel) or not re.fullmatch(r"[0-9a-f]{64}", want):
            raise ValueError(f"schima.lock.json: invalid entry {rel!r}")
        dest = root / rel
        if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == want:
            continue
        data = _fetch_file(API % (repo, rel, commit))
        if hashlib.sha256(data).hexdigest() != want:
            raise ValueError(f"{rel} has another SHA-256 than the lock. Nothing was run.")
        _write_atomic(dest, data)
    return root


def _run_tests() -> int:
    """Verify cache validation, bad lock rejection, atomic write, and HttpsRedirects.

    Returns:
        Exit code 0 on pass.
    """
    payload = b'print("schima")\n'
    sha = hashlib.sha256(payload).hexdigest()
    commit = "b" * 40
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        cache_file = tmp / "cache" / commit / "schima/__init__.py"
        _write_atomic(cache_file, payload)
        lock = tmp / "schima.lock.json"
        lock.write_text(json.dumps({"repo": "rhope-ops/schima", "commit": commit, "files": [{"path": "schima/__init__.py", "sha256": sha}]}), encoding="utf-8")
        assert package_root(lock, tmp / "cache") == (tmp / "cache" / commit)
        lock.write_text(json.dumps({"repo": "bad repo", "commit": "123", "files": []}), encoding="utf-8")
        try:
            package_root(lock, tmp / "cache")
            raise AssertionError("expected invalid lock rejection")
        except ValueError:
            pass
    handler = HttpsRedirects()
    req = urllib.request.Request("https://raw.githubusercontent.com/a/b/c", headers={"Authorization": "Bearer secret"})
    redir = handler.redirect_request(req, None, 302, "Found", {}, "https://cdn.example.net/x")
    assert redir is not None and not redir.has_header("Authorization")
    assert API % ("o/r", "a/b.py", "c") == "https://api.github.com/repos/o/r/contents/a/b.py?ref=c"
    _test_fetch_mode(payload, sha, commit)
    print("SCHIMA STUB TEST PASS")
    return 0


def _test_fetch_mode(payload: bytes, sha: str, commit: str) -> None:
    """Check that `--fetch` fills the cache from a stubbed `_fetch_file`, rejects a bad hash, and runs no subprocess.

    Args:
        payload: File bytes the stubbed fetch returns.
        sha: SHA-256 of `payload` for the lock.
        commit: Locked commit used for the cache directory.

    Returns:
        None.
    """
    global _fetch_file, LOCK_FILE, APP
    saved = (_fetch_file, LOCK_FILE, APP, subprocess.call, os.environ.pop("SCHIMA_DIR", None))
    calls: list[str] = []

    def fake_fetch(url: str) -> bytes:
        calls.append(url)
        return payload

    def no_subprocess(*_a, **_k):
        raise AssertionError("--fetch must not run Schima")

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            LOCK_FILE, APP = tmp / "schima.lock.json", tmp
            lock = {"repo": "rhope-ops/schima", "commit": commit, "files": [{"path": "schima/__init__.py", "sha256": sha}]}
            LOCK_FILE.write_text(json.dumps(lock), encoding="utf-8")
            _fetch_file, subprocess.call = fake_fetch, no_subprocess
            assert main(["--fetch"]) == 0
            assert (tmp / ".schima-cache" / commit / "schima/__init__.py").read_bytes() == payload
            assert calls == [API % ("rhope-ops/schima", "schima/__init__.py", commit)]
            assert main(["--fetch"]) == 0 and len(calls) == 1  # a verified cache is not fetched again
            (tmp / ".schima-cache").joinpath(commit, "schima/__init__.py").unlink()
            _fetch_file = lambda url: b"tampered"  # noqa: E731
            try:
                main(["--fetch"])
                raise AssertionError("expected exit on a bad SHA-256")
            except SystemExit as exc:
                assert "another SHA-256" in str(exc.code)
            assert not (tmp / ".schima-cache" / commit / "schima/__init__.py").exists()
    finally:
        _fetch_file, LOCK_FILE, APP, subprocess.call, prev_dir = saved
        if prev_dir is not None:
            os.environ["SCHIMA_DIR"] = prev_dir


def main(argv: list[str] | None = None) -> int:
    """Execute `python3 -B -m schima` with the verified Schima package on `PYTHONPATH`.

    Args:
        argv: Optional CLI argument list (defaults to `sys.argv[1:]`).

    Returns:
        Exit code from the `schima` subprocess or self-test runner.
    """
    args = sys.argv[1:] if argv is None else argv
    if args == ["--test"]:
        return _run_tests()
    try:
        root = package_root()
    except ValueError as exc:
        sys.exit(f"FAIL {exc}")
    if args == ["--fetch"]:
        print(f"PASS Schima cache filled and verified: {root.name}")
        return 0
    env = os.environ.copy()
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{root}{os.pathsep}{prev}" if prev else str(root)
    return subprocess.call([sys.executable, "-B", "-m", "schima"] + args, env=env)  # nosec B603


if __name__ == "__main__":
    raise SystemExit(main())
