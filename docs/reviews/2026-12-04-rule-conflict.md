# Rule conflict check: Round email cleanup default (2026-12-04)

Changed lines:
- `AGENTS.md` (Defaults, new): `**Round email cleanup.** After reading any round result email or work notification in Gmail during intake, immediately move all processed round emails and accumulated rhope-ops work notifications to Gmail trash and report the exact count trashed and remaining (0 expected) before ending the turn.`
- `.claude/skills/round/SKILL.md` (step 10): updated to match `AGENTS.md` "Round email cleanup".

Approval: explicitly approved by the Administrator on 2026-12-04 ("get everything done per your recommendations", with the exact rule text shown in full).

Step 1 of "Steps" (defaults-only change):
- Searched `AGENTS.md` (all sections) and `docs/DECISIONS.md` for Gmail / round-email cleanup rules.
- `AGENTS.md` Hard rule "Data boundary" allows reading the Administrator's hand-sent round intake e-mail body (masked values only) and forbids repeating sender/recipient lines. "Round email cleanup" agrees with "Data boundary" (it only trashes processed messages and reports counts, never sender/recipient lines).
- `AGENTS.md` Default "Reporting" requires reporting actual counts; "Round email cleanup" extends this with exact trashed/remaining Gmail counts during intake turns.
- `docs/DECISIONS.md` 2026-11-30 ("kit `round` skill (trash a results e-mail only where a project rule allows it)") is superseded by the 2026-12-04 decision row in `docs/DECISIONS.md`. No conflicts remain.

rule-conflict-check: d04d7b47062f
