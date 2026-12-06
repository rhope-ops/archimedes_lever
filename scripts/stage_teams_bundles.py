#!/usr/bin/env python3
"""Stage DoD365 built round paste bundles across fleet repos with SHA-256 manifest for Teams upload (G14).

Usage:
    python3 scripts/stage_teams_bundles.py --fleet-root /path/to/rhope-ops --out /path/to/staging
    python3 scripts/stage_teams_bundles.py --test

Prevents: Manual per-repo file copying or unverified SHA-256 bundles reaching Publish-AnaxUpdate.ps1 -ManifestPath.
Network: none.
Writes: Staged .txt bundles under --out/<repo>/ and <out>/bundles-manifest.json (self-test writes temporary folders only).
Credentials: none.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import shutil
import tempfile

SKIP_DIRS = {"archimedes_lever", "logs"}


def _sha256_file(path: pathlib.Path) -> tuple[str, int]:
    """Compute hex SHA-256 digest and byte size of path."""
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def _discover_repos(fleet_root: pathlib.Path, repos_csv: str | None) -> list[pathlib.Path]:
    """Return ordered list of sibling repository Paths holding scripts/paste_bundles.json.

    Args:
        fleet_root: parent directory containing sibling checkouts.
        repos_csv: optional comma-separated repository directory filter.

    Returns:
        List of matching repository directory Paths.
    """
    wanted = {r.strip() for r in repos_csv.split(",") if r.strip()} if repos_csv else None
    found: list[pathlib.Path] = []
    for child in sorted(fleet_root.iterdir(), key=lambda p: p.name):
        if not child.is_dir() or child.name in SKIP_DIRS or child.name.startswith("."):
            continue
        if wanted is not None and child.name not in wanted:
            continue
        if (child / "scripts/paste_bundles.json").is_file():
            found.append(child)
    return found


def _read_repo_version(repo_dir: pathlib.Path) -> str:
    """Return trimmed version string from VERSION file or '0.0.0' fallback."""
    vpath = repo_dir / "VERSION"
    return vpath.read_text(encoding="utf-8").strip() if vpath.is_file() else "0.0.0"


def _resolve_bundle_file(repo_dir: pathlib.Path, out_rel: str) -> pathlib.Path:
    """Resolve the deliverable bundle file path under repo_dir matching paste_bundles.json out.

    Args:
        repo_dir: repository root Path.
        out_rel: relative bundle `out` path declared in scripts/paste_bundles.json.

    Returns:
        Existing file Path (checking sibling `.txt` if `.ps1` was converted to paste `.txt`).
    """
    direct = repo_dir / out_rel
    if direct.is_file():
        return direct
    if direct.suffix.lower() == ".ps1":
        txt_sibling = direct.with_suffix(".txt")
        if txt_sibling.is_file():
            return txt_sibling
    raise FileNotFoundError(f"Missing built bundle for {repo_dir.name}: {out_rel}")


def stage_bundles(fleet_root: pathlib.Path, out_dir: pathlib.Path, repos_csv: str | None = None) -> dict:
    """Collect built bundles across repos, copy with SHA-256 check, and emit bundles-manifest.json.

    Args:
        fleet_root: parent folder containing sibling repos.
        out_dir: destination staging root folder.
        repos_csv: optional comma-separated list of repo directory names to stage.

    Returns:
        Manifest dictionary written to <out_dir>/bundles-manifest.json.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    for repo_dir in _discover_repos(fleet_root, repos_csv):
        data = json.loads((repo_dir / "scripts/paste_bundles.json").read_text(encoding="utf-8"))
        app_info = data.get("application") or {}
        app_name = str(app_info.get("name") or app_info.get("productName") or repo_dir.name)
        version = _read_repo_version(repo_dir)
        for bundle in data.get("bundles") or []:
            out_rel = str(bundle.get("out", "")).strip()
            if not out_rel:
                continue
            src = _resolve_bundle_file(repo_dir, out_rel)
            digest, size = _sha256_file(src)
            dst_rel = pathlib.Path(repo_dir.name) / src.name
            dst = out_dir / dst_rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            dst_digest, _ = _sha256_file(dst)
            if dst_digest != digest:
                raise RuntimeError(f"SHA-256 verification failed after copy: {dst}")
            entries.append(
                {
                    "repo": repo_dir.name,
                    "app": app_name,
                    "round": str(bundle.get("round", "")),
                    "version": version,
                    "filename": src.name,
                    "relPath": dst_rel.as_posix(),
                    "sha256": digest,
                    "bytes": size,
                }
            )
    manifest = {
        "schemaVersion": 1,
        "generatedUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bundles": entries,
    }
    (out_dir / "bundles-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _run_self_tests() -> int:
    """Verify multi-repo staging, SHA-256 accuracy, manifest schema, and missing-bundle error handling.

    Returns:
        Exit code 0 on pass.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        fleet = tmp / "fleet"
        staging = tmp / "out"
        for name, ver, rtag in (("alpha", "1.2.3", "R01"), ("beta", "0.9.2", "R57")):
            repo = fleet / name
            (repo / "scripts").mkdir(parents=True)
            (repo / "paste").mkdir(parents=True)
            (repo / "VERSION").write_text(ver + "\n", encoding="utf-8")
            bpath = repo / f"paste/{name.upper()}-{rtag}-round-r1.txt"
            bpath.write_text(f"Write-Host '{name} {ver}'\n", encoding="utf-8")
            pb = {"application": {"name": name.title()}, "bundles": [{"out": f"paste/{bpath.name}", "round": rtag}]}
            (repo / "scripts/paste_bundles.json").write_text(json.dumps(pb), encoding="utf-8")
        manifest = stage_bundles(fleet, staging)
        assert manifest["schemaVersion"] == 1 and len(manifest["bundles"]) == 2
        mfile = json.loads((staging / "bundles-manifest.json").read_text(encoding="utf-8"))
        for row in mfile["bundles"]:
            staged = staging / row["relPath"]
            assert staged.is_file() and hashlib.sha256(staged.read_bytes()).hexdigest() == row["sha256"]
        (fleet / "beta/paste/BETA-R57-round-r1.txt").unlink()
        try:
            stage_bundles(fleet, tmp / "out2")
            raise AssertionError("expected FileNotFoundError for missing bundle")
        except FileNotFoundError:
            pass
    print("STAGE TEAMS TEST PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run either bundle staging or built-in self-test.

    Args:
        argv: optional argument list overriding sys.argv[1:].

    Returns:
        Exit code 0 on success.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fleet-root", type=pathlib.Path, help="Parent directory holding sibling repos")
    parser.add_argument("--out", type=pathlib.Path, help="Output staging folder for bundles and manifest")
    parser.add_argument("--repos", default=None, help="Optional comma-separated repo filter")
    parser.add_argument("--test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args(argv)
    if args.test:
        return _run_self_tests()
    if not args.fleet_root or not args.out:
        parser.error("--fleet-root and --out are required unless --test is passed")
    manifest = stage_bundles(args.fleet_root.resolve(), args.out.resolve(), args.repos)
    print(f"STAGED {len(manifest['bundles'])} bundle(s) -> {args.out / 'bundles-manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
