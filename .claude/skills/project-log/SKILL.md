---
name: project-log
description: Use before you write or change a project log row, and when a decision, milestone, breakthrough or miss happens.
---

# Project log: how to write a row

AGENTS.md "Project log" points here; `python3 scripts/log_check.py` checks the format. The log records how the project got there (milestones, breakthroughs, misses, decisions) for a timeline and a narrative deck. It lives in one private place for all projects, because entries can hold environment or security detail.

- One row per story event (the types below). Not a change log: no row per commit, merge or file change; git log holds those. Columns, in this order: # | Project | When | Type | Arc | Topic | Raised by | What the other missed | Evidence | Result.
- When: `YYYY-MM-DD HH:MM` in the project time zone (the `- Time zone:` line at the top of AGENTS.md). A range: `YYYY-MM-DD HH:MM–HH:MM`. Mark an estimate with `~` before the date or the time.
- Type, one of:
  - `milestone`: a deliverable exists or a goal is met (first import works, v1 published).
  - `breakthrough`: a test or idea removes a blocker or changes direction.
  - `miss`: a wrong assumption, failed test or dead end. Record it honestly for both sides.
  - `decision`: the Administrator decides, or overrules a recommendation. Also record it in docs/DECISIONS.md.
- Arc: a short kebab-case name for the narrative thread (for example `email-delivery`). Each arc has one row in the Arcs table: Project | Arc | Span | Summary (one sentence) | Problem | Turning point | Outcome | Lesson.
- Story fields (they feed a narrative deck): Problem = why it mattered and the cost before, with a number where one exists. Turning point = the row(s) that changed direction, as #N. Outcome = the result, before → after. Lesson = what you would tell another team. Each field rests on rows or evidence in the log; write `-` until it is known, never invent. Update the arc row when its arc gets a milestone, breakthrough or miss.
- Story outline: `python3 scripts/timeline.py --outline story.md` (one section per arc, the source for a deck).
- Raised by: who first said it (the Administrator, Claude, a named agent or person). "What the other missed": the gap on the other side, or `-`.
- Evidence: a commit, file, test or measurement. Never chat text alone.

## Write the row (the central log, 2026-11-30)

Every project writes to one private file: `log/LOG.md` in rhope-ops/logs (default branch `claude/token-usage`), newest row first, with a Project column after `#` (this repo's AGENTS.md "Short name"). The Arcs table is at the end of that file, also with a Project column. Rows before 2026-11-30 are in `log/archive/<project>.md` (read only). Personal data and secrets never go in, as in any repo: scan the row first (`scripts/check.sh --content --stdin`).

1. Claude cloud session: if rhope-ops/logs is not attached, attach it (`add_repo`, access `push`) and clone it with `--depth 1`.
2. Read the top row of the table to get the next number.
3. Add the row at the top of the table, and update the arc row (or add one).
4. Claude: commit on the session branch, push, open a pull request into the default branch with the line `Review: none (lane A)`, and merge it. Antigravity: commit and push to the default branch.
5. When a step fails, give the full row and the failed step in your turn summary; the next session that can write it writes it. Never ask the Administrator where the log is or to paste a row.
