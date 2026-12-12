---
name: project-log
description: Use before editing a project log row, or on a decision, milestone, breakthrough, or miss.
---

# Project log: how to write a row

AGENTS.md "Central log" points here; `python3 scripts/log_check.py` checks the format. The log records how the project got there (milestones, breakthroughs, misses, decisions) for a timeline and a narrative deck. A public repo keeps it in a private place, because entries can hold environment or security detail.

- One row per story event (the types below). Not a change log: no row per commit, merge or file change; git log holds those. Columns, in this order: # | When | Type | Arc | Topic | Raised by | What the other missed | Evidence | Result (a central log adds Project after #).
- When: `YYYY-MM-DD HH:MM` in the project time zone (the `- Time zone:` line at the top of AGENTS.md). A range: `YYYY-MM-DD HH:MM–HH:MM`. Mark an estimate with `~` before the date or the time.
- Type, one of:
  - `milestone`: a deliverable exists or a goal is met (first import works, v1 published).
  - `breakthrough`: a test or idea removes a blocker or changes direction.
  - `miss`: a wrong assumption, failed test or dead end. Record it honestly for both sides.
  - `decision`: the Administrator decides, or overrules a recommendation. Also record it in docs/DECISIONS.md.
- Arc: a short kebab-case name for the narrative thread (for example `email-delivery`). Each arc has one row in the Arcs table: Arc | Span | Summary (one sentence) | Problem | Turning point | Outcome | Lesson.
- Story fields (they feed a narrative deck): Problem = why it mattered and the cost before, with a number where one exists. Turning point = the row(s) that changed direction, as #N. Outcome = the result, before → after. Lesson = what you would tell another team. Each field rests on rows or evidence in the log; write `-` until it is known, never invent. Update the arc row when its arc gets a milestone, breakthrough or miss.
- Story outline: `python3 scripts/timeline.py --outline story.md` (one section per arc, the source for a deck).
- Raised by: who first said it (the Administrator, Claude, a named agent or person). "What the other missed": the gap on the other side, or `-`.
- Evidence: a commit, file, test or measurement. Never chat text alone.

## Write the row

Write the row in the place AGENTS.md names: docs/LOG.md, or the place in "Project rules". Scan it first (`scripts/check.sh --content --stdin`): personal data and secrets never go in. Never ask the Administrator where an existing log is or to paste a row; when a step fails, give the full row and the failed step in your turn summary, and the next session that can write it writes it.

### A central log in another repo

When "Project rules" names a central log (for example `log/LOG.md` in rhope-ops/logs), it serves several projects: a Project column follows `#` in the Log table and leads the Arcs table, and the value is the name that rule gives. Add each row at the end of the Log table, with the next number. `python3 scripts/log_check.py <path>` checks it.

1. Claude cloud session: the session must start with that repo attached (the cloud environment's Repositories list). Clone it with `--depth 1`. If it is not attached, do not attach it yourself (`add_repo`): give the full row and the failed step in your turn summary (see "Write the row"), and tell the Administrator to add the repo under Repositories in the cloud environment settings.
2. Add the row at the end of the Log table, and update the arc row in the Arcs table (or add one).
3. Commit on your branch, push, open a pull request into the default branch with the line `Review: none (lane A)`, and merge it. The same for Claude and Antigravity: no direct push to a default branch (AGENTS.md "Git history").
