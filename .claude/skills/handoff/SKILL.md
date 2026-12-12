---
name: handoff
description: Use when ending/pausing open work, before compaction/new chat, for handoff/resume/archive/title, or resuming work.
---

# Handoff

AGENTS.md "Save in repo" points here. The next session cannot see this chat: it reads only the repo. A fact that is only in chat is lost. A `PROJECT.md` beside this skill overrides this file.

In the kit clone itself (the KIT line at start), docs/NEXT_PROMPT.md is the template that projects get: do not fill it. The kit's own handoff file is docs/KIT_HANDOFF.md, with the same sections.

## Write a handoff

1. The handoff file (docs/NEXT_PROMPT.md) is a shared doc: pull just before you edit it, and make small edits, not a rewrite from an older copy.
2. Update the handoff file, within the AGENTS.md "Save in repo" cap (40 lines), in its sections:
   - `Updated:` date and time (the time zone in the AGENTS.md header) and who.
   - State: what is on main (commit), open branches and pull requests (full links), what runs now and who owns it.
   - Approved plan: the plan the Administrator approved, with the approval date; mark each step done as it lands. A plan that does not fit the cap goes in its own file under `docs/reviews/`, with a link here. This section holds the approved plan's steps and state; the plan file itself goes where AGENTS.md "Save in repo" says (not docs/DECISIONS.md). A plan made from a source plan first lists every source item as in, out or later, with a count table; the Administrator approves that list before the plan. `python3 scripts/log_check.py --coverage <file>` fails on an unmarked or "ask" row or a count mismatch (T7).
   - Open (in order): the next steps, one line each, with what "done" is.
   - Needs the Administrator (`scripts/fleet_harvest.py` checks this heading): each open decision in one line, with its options and the recommendation.
   - Do not: approaches that failed, with one line of why.
   - Where `.check` has the line `fleet: on`: also "Fleet format" below.
3. Put detailed evidence (logs, tables, review findings) in its own file in the place AGENTS.md "Save in repo" names (`YYYY-MM-DD-<topic>.md`), and link it.
4. A decision by the Administrator: a row in docs/DECISIONS.md (date, scope, what it replaces). Public-safe fleet decisions live in lever docs/DECISIONS.md, private fleet decisions in rhope-ops/logs DECISIONS.md, and app-only decisions in the app. Memory and threads point to the row. Before the handoff, check that each decision saved to project memory in this session has its row. Full tier: a story event also gets a project log row (the `project-log` skill).
5. Write the handoff once for each session or pause, as a commit in the session's last pull request before its last review (a commit after the review moves the head and runs the review again); a handoff-only pull request (lane A) only when that pull request has merged.
6. In the turn summary, give a resume prompt. This step is its home; other skills point here.
   - One code block that stands alone and holds only what the next session needs to start: goal, state, approved decisions, next step, full links.
   - Its first line is the next session's title without the date and pull request number (`Anax · Build round R31`), so that session starts named and adds its own date ("Session names").
   - Each claim in it is true on origin now (a commit that is pushed, a pull request that exists): the next session checks them.
   - Add the session part of `python3 ~/.claude/hooks/token_log.py --summary` (in the kit: `scripts/token_log.py --summary`).
7. Before you say a session can be archived: step 6 of "Session names".

## Fleet format

Only where `.check` has the line `fleet: on` (the Administrator, 2026-11-19). `scripts/check.sh` runs the format check (`scripts/fleet_harvest.py --check`).

- Under `Updated:`, the line `Next update: YYYY-MM-DD, <what it delivers>`.
- A section `## Timeline` after State, with lines `- YYYY-MM-DD · <milestone> · planned` (or `done`).
- Each "Needs the Administrator" line: `- D<n> · <question or action> · Options: <A> / <B> · REC: <option>` (an action: `Options: done / not done`).
- `D<n>` is the next free ID of docs/DECISIONS.md, whose rows start with an `ID` column (D1 = oldest, never reused; `python3 scripts/fleet_harvest.py --add-ids` adds the column once). The decided item keeps its ID in its DECISIONS.md row.
- Port and harvest steps: `docs/fleet.md` in the kit repo (`kit_url` in `kit.config.json`).

## Session names

The Administrator finds sessions by project and task (the Administrator, 2026-11-19). The check-in prints the TITLE and SESSIONS lines. The steps need the session tools of a Claude cloud session (`set_session_title`, `set_session_tags`, `list_sessions`, `archive_session`). Without them, skip this section.

1. Title: `<Short name> · <Task, 2-6 words> · YYYY-MM-DD`. The short name is the AGENTS.md `- Short name:` value (in the kit clone: `Kit`; the TITLE line prints the result); the date is the day the session started, in the header's time zone; the task says what the session does, not what it was asked ("Build round R30", "Title bar fix, engine v23"). Set it at the start. Keep a title that already has this form (a resumed session); a title from a resume prompt gets today's date.
2. Tag: `project:<short name in lower case>` (for example `project:kanon`), once.
3. Pull request: when the session opens its first pull request, add ` · #<number>` at the end (`Anax · Title bar fix · 2026-11-19 · #118`). Later pull requests do not change the title.
4. Child sessions: a session you create gets a title of the same form and the same tag.
5. SESSIONS: list the sessions with this project's tag; report in one line each those that wait on the Administrator (status "blocked", or a summary that names an action of the Administrator), with their titles.
6. Archive: archive your own session, or a session that you did not create, only when the Administrator asks in their own message. Exception: a coordinator archives its predecessor as `.claude/skills/delegate/SKILL.md` "Child sessions" step 8 says. When every pull request of the session is merged (its own, and those of the agents and scheduled tasks it started), nothing waits on the Administrator, and no agent or scheduled task it started is pending, write in the turn summary that the session is ready for the Administrator to review and archive (the Administrator, 2026-11-20). Even then, archive it only when the Administrator asks in their own message. Otherwise, leave it open. A coordinator deletes its repeating wake task (`delete_trigger`) and ends its pull-request subscriptions (`unsubscribe_pr_activity`) when no child and no plan row it owns is open; then this step applies to it.
7. Archive a child session: a coordinator may archive a child session that it created when the proof comes from outside the child: each of its pull requests is merged or closed, the required checks on the last head were green, a fresh review passed, no agent, child session or scheduled task that the child started is pending, and nothing waits on the Administrator. The child's own report is not proof. List each archived child, with its pull requests, in the turn summary (the Administrator, 2026-12-09). Steps: `.claude/skills/delegate/SKILL.md` "Child sessions".

## Start from a handoff

1. Read docs/NEXT_PROMPT.md as AGENTS.md "Act" says. After a restart or a compaction (the RESUMED line at start), run the check-in for the git state, then continue the approved plan from its first step that is not done. Do not review the plan again or ask approved questions again; code reviews and checks still apply.
2. Check each claim against the repo before you act on it: is the commit on origin/main, is the pull request still open, does the file exist? A claim that fails is drift: report it.
3. If the handoff and the current request conflict, say so; AGENTS.md "Order of authority" decides.
