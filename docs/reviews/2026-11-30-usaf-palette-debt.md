# Fleet debt: the USAF palette check (2026-11-30)

debt-check: bd4add6f7742

New check: `selftest usaf_palette` in `scripts/check.sh` runs `python3 scripts/usaf_palette.py --test`. It reads only `docs/brand/usaf.json` and `docs/brand/usaf.css` from the repo it runs in.

| Repo | Fails today? | Why | Fix plan |
|---|---|---|---|
| archimedes_lever (kit) | No | `USAF PASS: 30 colours per theme, 25 contrast pairs in both themes`; self-test PASS (2026-11-30) | None |
| anax, ion, kanon, schima, sofos-source, icf-source, spar, 36-3003.Z, 65-601.Z | No | Kit 21.1.0 adds the script, the JSON and the CSS to the sync's copy list (`COPY_FILES` in `scripts/sync_baseline.py`), so the sync brings all three with `check.sh`; the check then reads the same files that pass here. Before 21.1.0 a project has no `usaf_palette.py`, and `check.sh` skips the self-test (`selftest`: absent file = not in this tier) | None |

Changed marks (`scripts/marks.py`): the cream tile is replaced by the white tile, and two element tiles are added. Fleet repos keep their own copies of the tiles until each app session takes the new marks (Anax project rule: an app session changes its own app).
