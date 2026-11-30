# Rule conflict check: central project log (2026-11-30)

Changed rule lines (AGENTS.md): the "Project log" default (generic: docs/LOG.md unless "Project rules" names another place; write it yourself; never ask where an existing log is or to paste a row; a failed write goes in the turn summary for the next session) and the kit's own Project rule "Central log" (rhope-ops/logs, Project column `kit`). Decisions: docs/DECISIONS.md, 2026-11-30.

Reviewer: the `reviewer` subagent on the author's tier (opus), fresh context, with the changed lines, the whole AGENTS.md, docs/DECISIONS.md and the project AGENTS.md files.

| Round | Findings | Outcome |
|---|---|---|
| 1 | 3 MAJOR: the central format failed log_check and timeline; Antigravity pushed to a default branch (hard rule "Git history"); setup files still created docs/LOG.md for a kit default that named a private repo | The Administrator chose a generic kit default with one fleet rule per repo, and pull requests for every host; log_check reads the central format |
| 2 | 1 MAJOR: timeline did not fold a central log. MINOR: bootstrap guide comment, GEMINI.md fleet value, the add_repo step's decision | Fixed (72c6c76) |
| 3 | 1 MAJOR from that fix: events and arcs had different project keys | Fixed (c0fe132); the self-test checks the join |

No rule-text conflict remained after round 1: the "Project log" and "Central log" lines match the decision row, and no decision row contradicts them. The fleet projects' Claude-doc "Project log" rules win over the default until their sync replaces them (docs/reviews/2026-11-30-central-log-debt.md).

rule-conflict-check: 2be938642a68
