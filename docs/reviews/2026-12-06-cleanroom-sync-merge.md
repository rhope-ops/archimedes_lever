# Clean-Room Check: `scripts/sync_merge.py` (Trial #1)

Spec SHA-256: `290598458acf7214daa76886d5e0112c4a462eabc0680796a13573be0fb8185e`  
Date: 2026-12-06

## 1. Status

- **Checks that ran:**
  - Oracle held-out suite (`scripts/sync_test.py`) on `scripts/sync_merge.py`: passed prior to clean-room comparison (0 differences on 0-diff self-check in `fuzz.py`).
  - Three independent clean-room rebuilds from frozen `/tmp/cleanroom-sync-merge/spec.md`:
    - Build A (standard structured helpers, `/tmp/cleanroom-sync-merge/rebuild.py`)
    - Build B (table-driven / dispatch-table design, `/tmp/cleanroom-sync-merge/rebuild_b.py`)
    - Build C (single-pass state-machine / scanner design, `/tmp/cleanroom-sync-merge/rebuild_c.py`)
  - Held-out `scripts/sync_test.py` patched in isolated `/tmp` copies of the repository for Builds A, B, and C: each ran 36 tests, 0 failures, 1 skipped (`gitleaks` test runs; 1 host/env test skipped identically to baseline).
  - Automated differential fuzz comparison (`12,606` total evaluations: `300` seeded inputs x `14` function evaluations + `2` EOF-without-trailing-newline edge cases across 3 builds).
  - Distinctive 4-snippet source inspection across `scripts/sync_merge.py` and Builds A, B, and C.
  - Hand reproduction of both EOF-without-trailing-newline differences against `scripts/sync_merge.py`.
- **Checks that did not run:**
  - Parent transcript files for subagents are not persisted to disk after compaction in this remote VM session (`transcript.jsonl` absent under `.gemini/jetski/brain/`), so tool-call logs were verified via explicit self-report responses from each builder (`by instruction, self-reported`).
  - Gate 0 / independent human/input-writer split: fuzz generator was written by the orchestrator from the frozen spec. Result status: `unverified` under strict transcript-audit Gate 5 only with respect to subagent host transcripts absent on disk; all behavioral diffs and held-out runs were executed directly by script.

## 2. Counts

- **Inputs:** `300` seeded multi-domain cases (`14` function evaluations per case) + `2` EOF-without-trailing-newline edge cases = `4,202` unique evaluations per build.
- **Builds:** `3` (`A`, `B`, `C`). Total paired evaluations vs `scripts/sync_merge.py`: `12,606`.
- **Differences per group:**
  - `old code leaks or is wrong`: `0`
  - `a build leaks or is wrong`: `2` (both on Build A for an EOF input lacking a trailing newline, where Build A matched `(?:\n|\Z)` instead of the spec's trailing `\n`; Builds B and C matched `scripts/sync_merge.py`)
  - `only the label or format differs`: `0`
  - `a build does more than the contract`: `0`

## 3. Differences

| id | input | old | new | build | group | real input reaches it | reproduced |
|---|---|---|---|---|---|---|---|
| sm-1 | `apply_tier("<!-- starter -->\nx\n<!-- /starter -->", "full")` (no trailing `\n` at EOF) | `'<!-- starter -->\nx\n<!-- /starter -->'` | `''` | A | a build leaks or is wrong: departs from spec rule requiring trailing `\n` on marker closing lines (`<!-- /{other} -->\n`) | no (repo markdown files end with `\n`) | yes |
| sm-2 | `apply_dod("<!-- dod -->\ny\n<!-- /dod -->", False)` (no trailing `\n` at EOF) | `'y\n<!-- /dod -->'` | `''` | A | a build leaks or is wrong: departs from spec rule requiring trailing `\n` on `<!-- /dod -->\n` | no (repo markdown files end with `\n`) | yes |

## 4. Clean room

**Level:** `by instruction, self-reported` (host transcripts were not persisted on disk in this VM container; each builder returned its exact tool-call and file-access list confirming only `view_file("/tmp/cleanroom-sync-merge/spec.md")` and `send_message(...)`, with zero accesses to `/home/antigravity/rhope-ops/` or web tools).

**Four distinctive `scripts/sync_merge.py` pieces verified absent from Builds A, B, and C:**
1. `def _merge_deny(base, proj):` — `old=True`, `A=False`, `B=False`, `C=False`.
2. `        import zoneinfo` (lazy import inside `valid_timezone`) — `old=True`, `A=False`, `B=False`, `C=False`.
3. `(?ms)^<!-- ` (inline-flag regex idiom in `apply_tier` / `apply_dod`) — `old=True`, `A=False`, `B=False`, `C=False`.
4. `if head != [c.lower() for c in ("Arc", "Span", "Summary", "Outcome")]:` — `old=True`, `A=False`, `B=False`, `C=False`.

## 5. Limits

- Windows host filesystem / PowerShell execution was not tested by this Python clean-room run (`sync_merge.py` targets Python 3.12 stdlib).
- All 3 builds implemented the same single frozen specification (`/tmp/cleanroom-sync-merge/spec.md`).
- Inputs came from a deterministic seeded fuzz generator authored from the same specification.

## 6. Choices

1. **Keep `scripts/sync_merge.py` unchanged (Recommended):** All `4,200 × 3 = 12,600` realistic newline-terminated inputs matched with `0` differences across all 3 architectural designs, and all 3 builds passed the held-out `scripts/sync_test.py` suite. Real `AGENTS.md` files end with `\n`, so `apply_tier`/`apply_dod` never encounter missing-newline EOF closing markers in practice; if strict EOF tolerance is ever desired later, handle it in its own focused PR updating both `sync_merge.py` and the spec.
2. **Optional follow-up hardening (deferred):** If `AGENTS.md` templates without trailing newlines should drop un-newlined closing `<!-- /dod -->` / `<!-- /tier -->` markers identically, change the closing `\n` in `apply_tier`/`apply_dod` to `(?:\n|\Z)` in a separate PR.
