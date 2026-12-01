# Clean-room rebuild trial: Kanon Hide-Site (2026-12-01)

A record of a method trial. It is not a rule and not a skill. Report page: https://claude.ai/artifact/3hFLhS4K4kMjJckRuzU6Nc (private).

## Method

1. One agent wrote a behavior spec (`spec.md`) from the function source only, with no tests and no code. Its 6 examples were checked against the original (6/6), then the spec was frozen (sha256 `fcea45ce76f3ca2310008b0172da001b9370b754387bffe4df27c1f6eb1055ae`).
2. 3 agents each rebuilt the function from the spec only, each with a different design angle (A regex pipeline, B character scanning, C rules table). 1 agent wrote 115 test inputs from the spec only (`inputs.json`).
3. Held-out test: parts 1–2 of Kanon `tests/ps/Test-Mask.ps1` (33 masking and 5 known-limit cases). The builders never saw it.
4. Output comparison by script. Old against old gave 0 differences first. All differences: `differences.json`.

Original: rhope-ops/kanon commit `5426ea8`, `scripts/gov/src/site-common.ps1`, function `Hide-Site` (32 lines).

## Results

| Version | Lines | Held-out test | Differs from old (115 inputs) | NIPR guard |
|---|---|---|---|---|
| Old | 32 | 38/38 | 0 | n/a |
| A | 73 | 38/38 | 4 | PASS |
| B | 288 | 38/38 | 2 | PASS |
| C | 43 | 38/38 | 2 | PASS |

- **Latent gap in the old code.** When the site name has a space (as `%20` in the site address), the old code misses the plain-space name, the plain-space path and the `%2F`-encoded path. Kanon's site check accepts such an address. A valid URL has no raw space, and SharePoint Online normally removes spaces from site addresses, so the gap is likely rare. Severity: low.
- **Rebuild defects.** A leaves a non-ASCII first letter of an e-mail name visible. B and C fill the output with placeholders when the site is a bare path (`/sites/hr`). On Linux, TryCreate reads that path as a file URI with an empty host. Windows was not tested, and Kanon's site check rejects this input.
- **No rebuild is a drop-in replacement.** Each one fixes or breaks a different edge, and none is simpler than the 32-line original.

## Checks and limits

- Clean room: 4 distinctive pieces of the old code each match the old code and no rebuild. In the transcripts, 0 of 13 builder tool calls touched held-out folders, the repo or the web. The clean room was set by instruction and then checked; nothing enforced it.
- NIPR guard: a file with known violations fails (2 findings), and all 3 rebuilds pass. Kanon's code standard was not run.
- Only pwsh 7 on Linux was used; Windows PowerShell 5.1 is not verified. Every input is invented.
- All rebuilds share one spec, so the comparison cannot find a gap that they all share.

## Files

- In this folder: `spec.md`, `inputs.json`, `differences.json` (every difference, with input, old and new output).
- `inputs.json` holds 110 of the 115 inputs. 5 cases (`order-email-before-site`, `order-email-in-site-host`, `mil-with-email`, `long-error-2`, `long-error-3`) are left out of this copy: their invented addresses use tenant-style hosts, which the kit content check blocks. None of the 5 showed a difference.
- Not in the repo: the 3 rebuilds and the test scripts. They do not meet the kit code standard as written, and editing them would change the record. They are in the Administrator's Drive folder Rhope/Tests, file `cleanroom-trials-2026-12-01.zip` (the Administrator, 2026-12-01).
