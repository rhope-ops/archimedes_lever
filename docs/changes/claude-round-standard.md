MINOR
Adds the round standard (7 items, approved 2026-12-18) to `.claude/skills/round/SKILL.md`, with new PROJECT.md slots (`Round mode switch`, `Round sources`, `Progress calls`, `Quote skip`, `Exceptions`) in place of the retired `Full` / `Constrained` round mode. Adds the synced gate `scripts/check_round.py`; `scripts/check.sh` "round" runs it when go.md or a file under rounds/ changed against origin/main.
Apps: before the next round, fill the round slots in `.claude/skills/round/PROJECT.md` and write go.md to the standard; the gate runs at the first go.md change.
