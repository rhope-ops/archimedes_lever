# Kit handoff: archimedes_lever

Kit · Fleet coordinator, Phase 2

Updated: 2026-12-10 22:05 CST, by session "Kit · Fleet coordinator, Phase 1 · 2026-12-10 · #510" (overnight run). The next coordinator archives this session at its first wake (delegate "Child sessions" step 8).

## Morning summary (2026-12-11)

- Merged overnight: kit #527 (Phase 2 briefs, docs/plans/2026-12-11-phase2-briefs.md). Nothing else: no Anax PR could merge.
- Anax is blocked by the new runner VM setup, not by code (child A3 read the logs of run 48684529043 and 48684529527):
  1. PowerShell 7 (`pwsh`) was not on PATH on the runner VM, so the required `runner / local-checks` fails (`code_standard.py:347`, `tests/net_rules_test.sh` lines 27, 42, 54).
  2. The runner runs as a non-interactive service at 1024x768, so the `window` shards fail (no focus; tall cards scroll). The last green window run (2026-12-05) had an interactive session at 1920x1080. `window` is not a required check.
- Anax #378 (window test, DEC 3 buttons; opened by another session): fresh review MAJOR 0 after my call on the B10 contrast skip (only when the test forces contrast while Windows has no contrast theme). Its cited decision "the Administrator, 2026-12-11, 2A" is not on record: confirm it. Merges when the VM checks pass.
- No job of the overnight re-run ran on the Administrator's PC (shingeki-anax ran only attempt 1, 18:46 CST, before the move).
- Row 2a is on hold: Anax already holds byte-identical kit copies of the shell and UI checks at kit paths, so a second copy under Anax paths fails 2 kit guards (code standard C5, 160 duplicates; check_blocks placeholders). Options: (1) do kit 2c first, then the Anax sync PR adds Anax-owned copies; (2) a temporary guard exemption (Lane B); (3) Anax locks the kit-path copies it already holds (not yet checked). REC: (3) if it holds, else (1).
- The Kanon PnP bootstrap fix is already on Anax main (812311f, untagged); engine-v86 carries it.

- Runner VM: the Hyper-V VM `rhope-test-vm` on the Administrator's desktop. It holds one runner per repo, named `rhope-vm-<repo>` (for example `rhope-vm-kanon`, from the job log of kanon run job 151654160265, 2026-12-14). The runners run jobs at the same time.

## Needs the Administrator

1. On the runner VM `rhope-test-vm`: install PowerShell 7 machine-wide on PATH; run the runner in an interactive logon session at 1920x1080; restart the runner.
2. Choose the Phase 2a order: option (1), (2) or (3) above.
3. Confirm the B10 contrast decision cited in Anax #378.
4. The overnight safety check refused to store the overnight merge authority in the wake task; nothing depended on it.

## Still open from Phase 1

- docs/reviews/2026-12-10-check-incident-map.md: the Incident column waits for the Administrator.
- No drift check between account and kit skill copies (REC: one line in check.sh).
- Kanon local-mode offices without Id match by symbol only (pre-existing MINOR).

## Do not

- Start an engine release before 2a is merged and reviewed (D5).
