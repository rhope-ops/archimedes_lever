# Plan: the round standard in the round skill, and a CI gate for go.md (2026-12-18)

Problem: go.md steps did not match the apps (ion Round 6: a wait on the progress-bar `Done:` text, quoted lines that the script does not print). The Administrator approved a 7-item round standard (2026-12-18). Only ion has a go.md test (tests/GoMd.Tests.ps1, PowerShell, ion only). The skill still has the retired round mode slot (`Full` / `Constrained`).

Designs (simplest first):
- A. Skill text only. No proof; the same faults come back.
- B. Skill text + one app-agnostic Python gate `scripts/check_round.py`, synced to apps, run by `scripts/check.sh` "round" only when go.md or a file under rounds/ changed against origin/main (its own diff, not `touched`: `touched` is true on every full run; review MAJOR 1). Base unknown: it runs. App settings in `.claude/skills/round/PROJECT.md` slots.
- C. Copy ion's Pester test to each app. PowerShell, app-specific, 1 copy per app.

Choice: B. Ion's ideas, made general:
- Scope: the "current round text" = go.md from the start to the second `## Round` heading (the preamble and the newest round).
- (a) Each backtick quote is in the app's source (the `Round sources` slot globs; default: the `Paste path` slot; neither: FAIL with the fix). `...` in a quote matches any text. Skipped: keys, typed answers, hex build IDs, `PS` (built-in list plus the `Quote skip` slot regex), paths and file names, the fenced results template.
- (b) FAIL on `watch for`, on `progress bar` / `progress-bar`, on an "if it shows" pass value (unless the row says "observe only"), and on a quote that equals or starts with the first string argument of a `Progress calls` call (default `Write-Progress`; ion adds its bar wrappers). A printed banner with the same text does not clear it (review MAJOR 2).
- (c) A test table (header has "Finding" and "Pass value"); each row has a pass value; each tested row names 1 or more result keys (backtick quotes in the pass value cell); each key starts a line (before `:` or `=`) in the fenced block of the "Results block" section. A "not tested this round: reason" row needs no key.
- (d) No angle-bracket placeholder outside that fenced block and outside backtick quotes (a URL in angle brackets and `<br>` are not placeholders).
- (e) A line `Size: N minutes, M steps` with N <= 30, M <= 40, and M = the count of numbered list lines in the current round text (numbering may restart in each Part).
- Charter: a `Goal:` line and a "What changed since the last round" heading or bold line.
Skill: add the standard verbatim; slot table: `Test site`, `Round mode switch`, `Round sources`, `Progress calls`, `Quote skip`, `Exceptions` (ion: no results-copy prompt, DEC 2026-12-18); remove the Constrained mode text; align the "Write" and "Get results" steps with items 3-6.

Risks: an existing go.md fails at the first sync (mitigated: the gate runs only when go.md or rounds/ change, so an app fails only when it writes its next round); false positives on quotes that are not screen text (mitigated: the `Quote skip` slot; the FAIL line names the quote); rule freeze 26-12-10 to 26-12-24 (the gate tightens a guard, Lane A; the skill text is the Administrator's approved text; the PR is a draft and merges after the kit v2.2.0 tag, the parent decides).

Review (2026-12-18, reviewer): REVISE, MAJOR 2 + MINOR 5; all folded in above. Freeze item: reported to the parent for the Administrator; the PR stays draft. Code review (2026-12-18): all `Write-Progress` strings (-Status too), `<=` is not a placeholder, `<site>` allowed, text after "type" skipped, and a round-source or PROJECT.md change runs the gate when go.md has a size line.

Test: `python3 scripts/check_round.py --test` (in check.sh): FAIL on a go.md that waits on a progress-bar `Done:` line, FAIL on an invented screen line, FAIL on each of (b)-(e), PASS on a good go.md; sync_test lists the new synced file; full `scripts/check.sh`.
