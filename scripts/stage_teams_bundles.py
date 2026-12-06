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


def _stage_repo_docs(repo_dir: pathlib.Path, out_dir: pathlib.Path) -> tuple[str | None, list[str]]:
    """Copy docs/TEAMS_CARD.md and docs/assets/previews/*.png for repo_dir into out_dir.

    Args:
        repo_dir: source repository root Path.
        out_dir: destination staging root folder.

    Returns:
        Tuple of (staged TEAMS_CARD.md relative path or None, list of staged preview PNG paths).
    """
    repo_root = repo_dir.resolve()
    card_src = repo_dir / "docs/TEAMS_CARD.md"
    card_rel: str | None = None
    if not card_src.is_symlink() and card_src.is_file() and card_src.resolve().is_relative_to(repo_root):
        dst_rel = pathlib.Path(repo_dir.name) / "TEAMS_CARD.md"
        dst_card = out_dir / dst_rel
        dst_card.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(card_src, dst_card)
        card_rel = dst_rel.as_posix()
    previews: list[str] = []
    prev_dir = repo_dir / "docs/assets/previews"
    if not prev_dir.is_symlink() and prev_dir.is_dir():
        prev_root = prev_dir.resolve()
        if prev_root.is_relative_to(repo_root):
            for png in sorted(prev_dir.glob("*.png")):
                if png.is_symlink() or not png.is_file() or not png.resolve().is_relative_to(prev_root):
                    continue
                dst_rel = pathlib.Path(repo_dir.name) / "assets/previews" / png.name
                dst_png = out_dir / dst_rel
                dst_png.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(png, dst_png)
                previews.append(dst_rel.as_posix())
    return card_rel, previews


def stage_bundles(fleet_root: pathlib.Path, out_dir: pathlib.Path, repos_csv: str | None = None) -> dict:
    """Collect built bundles, TEAMS_CARD.md, and preview PNGs across repos with SHA-256 check.

    Args:
        fleet_root: parent folder containing sibling repos.
        out_dir: destination staging root folder.
        repos_csv: optional comma-separated list of repo directory names to stage.

    Returns:
        Manifest dictionary written to <out_dir>/bundles-manifest.json.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    repo_docs: list[dict] = []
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
            if _sha256_file(dst)[0] != digest:
                raise RuntimeError(f"SHA-256 verification failed after copy: {dst}")
            entries.append({
                "repo": repo_dir.name, "app": app_name, "round": str(bundle.get("round", "")),
                "version": version, "filename": src.name, "relPath": dst_rel.as_posix(),
                "sha256": digest, "bytes": size,
            })
        card_rel, preview_rels = _stage_repo_docs(repo_dir, out_dir)
        if card_rel or preview_rels:
            doc_row: dict = {"repo": repo_dir.name}
            if card_rel:
                doc_row["teamsCard"] = card_rel
            if preview_rels:
                doc_row["previews"] = preview_rels
            repo_docs.append(doc_row)
    manifest: dict = {
        "schemaVersion": 1,
        "generatedUtc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bundles": entries,
    }
    all_cards = [d["teamsCard"] for d in repo_docs if "teamsCard" in d]
    all_previews = [p for d in repo_docs for p in d.get("previews", [])]
    if all_cards:
        manifest["teamsCard"] = all_cards
    if all_previews:
        manifest["previews"] = all_previews
    if repo_docs:
        manifest["repos"] = repo_docs
    (out_dir / "bundles-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _run_self_tests() -> int:
    """Verify multi-repo staging, TEAMS_CARD.md/preview staging, SHA-256 accuracy, and error cases.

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
        alpha_prev = fleet / "alpha/docs/assets/previews"
        alpha_prev.mkdir(parents=True)
        (fleet / "alpha/docs/TEAMS_CARD.md").write_text("# Alpha — Start Here\n", encoding="utf-8")
        (alpha_prev / "01-desk.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        secret = tmp / "outside.png"
        secret.write_bytes(b"\x89PNG\r\n\x1a\n")
        (alpha_prev / "02-sym.png").symlink_to(secret)
        manifest = stage_bundles(fleet, staging)
        assert manifest["schemaVersion"] == 1 and len(manifest["bundles"]) == 2
        assert manifest["teamsCard"] == ["alpha/TEAMS_CARD.md"]
        assert manifest["previews"] == ["alpha/assets/previews/01-desk.png"]
        assert not (staging / "alpha/assets/previews/02-sym.png").exists()
        assert (staging / "alpha/TEAMS_CARD.md").is_file()
        assert (staging / "alpha/assets/previews/01-desk.png").is_file()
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
