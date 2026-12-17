<!--
Pull request template (kit file; a sync copies it). The pr-guard workflow fails this pull request until
"Acceptance criteria" has at least one filled-in line. Replace each <...> placeholder. Delete what does not apply.
-->
## Summary
<what changed and why, in 1-3 lines>

## Acceptance criteria
<!-- What must be true when this merges, each line checkable by a person or a test. -->
- [ ] <criterion>

## Definition of Done
- [ ] ps51 is green on the self-hosted runner (`ps51` workflow; bot pull requests use a hosted runner).
- [ ] Each changed paste parses in Windows PowerShell 5.1 (FG-PARSE or the ps51 paste scan).
- [ ] CLM run where applicable: gov-device entry scripts pass the ConstrainedLanguage pass (`clm_tests`), or "n/a: <reason>".
- [ ] Header and ASCII guard green (`python3 scripts/fleet_guard.py`; the pre-commit hook ran).
- [ ] Small diff: at most 400 changed lines outside generated paths, or the `large-change` label with a reason.
- [ ] Cross-lab review done: <reviewer lab and result, PASS or REVISE fixed>.

## UI changes (required when an HTML app page changes)
<!-- Before/after screenshots from Anax tools/ui_shots.py (<anax>/docs/standards/ui-before-after.md). Invented data only, never gov data. -->
| Before | After |
|---|---|
| <image> | <image> |

Review: <reviewer and model>, <N> findings (<M> fixed)
<!-- pr-guard fails "pending": write this line when the review is done. Lane A docs only: "Review: none (lane A), 0 findings (0 fixed)". -->
