---
name: delegate
description: Use before delegating, running parallel agents, writing a brief, or merging a worker.
---

# Orchestration: more than one agent

Read this before you delegate or run more than one agent. Ask each agent for concise findings with evidence paths. The Administrator's decisions (2026-11-10): the orchestrator stays on the strongest model; models are chosen per task with the routing table below. Routing names tiers; the table below maps them to Claude models. A `PROJECT.md` beside this skill, or AGENTS.md "Project rules", overrides this file.

## Ordered builds (every session)

Approved word for word by the Administrator, 2026-12-18 ("Approve, test then add (Recommended)"); tested 3+3 blind (with: 7/7/7, 0 of 3 steered; without: 5/6/3, 2 of 3 steered).

1. When the Administrator orders something made, it is made. The build starts in the same turn; nothing is held back to "measure first", "decide after the next round" or "do the cheaper part first" unless the Administrator chooses that.
2. Do not steer. If there is a better path, argue it once, with evidence: data or measurements (with the command and as-of time), sources (file:line, docs, standards), and the cost of each option in time and risk. Label each claim's confidence. Then build what the Administrator decides.
3. Your value is depth, not caution: look for the bigger picture (what this unlocks next, what it breaks elsewhere, what the Administrator has not asked but needs) and say it. "Safer" or "cheaper" is never a reason by itself; it counts only when it is provably more efficient for the Administrator's goal, and you show the proof.
4. A recommendation that delays an ordered build must name what the delay buys, in numbers. Without numbers, do not make it.
5. Disagreement is welcome and goes in the same message as the work, never in place of it.

## Agents (.claude/agents/)

| Agent | Model | Tools | Use |
|---|---|---|---|
| `worker` | sonnet | Read, Edit, Write, Bash, Grep, Glob; guard hook | One brief-ready task on its own branch |
| `reviewer` | inherit (the author's tier) | Read, Grep, Glob, Bash; guard hook | Fresh review: diff and brief only; lane and guard verdict |
| `verifier` | inherit | Read, Grep, Glob, Bash; guard hook | Adversarial check of a feature PR against the original request |
| `nipr-auditor`, `ps51-tester` | inherit | Read, Grep, Glob, Bash; guard hook | Fixed check scripts for gov-device code |
| `cross-lab-reviewer` | inherit | Read, Grep, Glob, Bash; guard hook | Optional Gemini review loop; needs a Gemini host |

`scripts/worker_guard.py` (PreToolUse hook) blocks push to main or master, every force-push form, rebase, reset --hard, clean and branch deletes for `worker`; with `--readonly` it also blocks every git verb that changes the repo, and rm, rmdir, unlink and shred, for the read-only agents. It is a seat belt for honest mistakes, not a security boundary: it cannot see file writes or commands built at run time.

A search or a summary of test or log output needs no agent: do it yourself, or use the built-in Explore agent for a wide search.

## Model routing

Route by tier. Pass a model on the call only where this table says "strong" or "fast" for a role whose default is not that tier.

| Work | Role | Tier |
|---|---|---|
| Task from a brief | `worker` | standard |
| Worker task that failed its checks 2 times, a refactor over 5+ files, a performance fix | `worker` | strong (model on the call) |
| Fresh review of a routine diff | `/code-review` at medium on the branch, plus `reviewer` | the author's tier (inherit) |
| Fresh review of a small change (deliver "Small change") | `reviewer` alone | fast (model `haiku` on the call) |
| Fresh review of data or save migrations, git or hook tools, security, or a refactor that must not change behavior | `/code-review` plus `reviewer` | strong (model on the call) |
| Merges, conflict choices, design, artifacts, deploys | orchestrator | strong |

`/code-review` in a subagent reviews the session's own checkout, not the subagent's folder. Give it a branch target (`/code-review medium <branch>`), and give its findings to `reviewer` with the brief (agents test, docs/reviews/2026-12-12-agents-test.md).

Tiers by host. Model names change often: when a name here is gone, use the current Claude model of that tier and update this table.

| Host | fast | standard | strong | Subagents | Hooks |
|---|---|---|---|---|---|
| Claude Code, local or cloud (claude.ai/code) | haiku | sonnet | opus | `.claude/agents/` | Stop, PreToolUse, deny list, git |
| claude.ai chat | Haiku | Sonnet | Opus | Agent tool when offered | git only |

If the routed tier is not available (not offered, usage limit): for `worker` work use the next lower tier and say so in the report; for `reviewer` and orchestrator work use the next higher tier, or wait; the floor for a reviewer's tier is in AGENTS.md "Fresh review".

Log the model with each delegated task (in the handoff or the project's task log), so first-attempt pass rates can be compared by model.

## Fallbacks (claude.ai chat: no `.claude/agents/`, no Claude Code hooks)

| Feature | Fallback, in order |
|---|---|
| Subagent (`worker`) | 1. The Agent tool, with the brief below. 2. Do the task yourself, one at a time. |
| Fresh `reviewer` | 1. A subagent with only the diff and the brief. 2. A new chat given only the diff and the brief. 3. Review it yourself and label it "self-review", never "independent review". |
| `worker_guard.py`, Stop hook | `scripts/git-hooks/pre-push` still blocks force-pushes and deleting main. Give each worker its own branch; check it (`git log origin/main..<branch>`, `git diff --stat`) before the merge; before the end of each turn run `echo '{}' \| python3 scripts/stop_check.py` (exit 2 = commit or push first). |

Branch per worker: the branch the host requires (Claude cloud sessions: `claude/…`), else `claude/<topic>`.

## When to delegate

- Size rule: delegate substantial independent work (about 30 minutes or more) with bounded, separate files and measurable done criteria. Where the host has no subagents, do it yourself. Do other small tasks yourself.
- Scope rule: one repo and one PR per plan row. Split a row over 400 changed lines before you delegate it (the Administrator, 2026-12-10).
- Keep for the orchestrator: merges, conflict choices, design and open decisions, artifacts, deploys, release versions.
- Start every independent in-process worker at the same time (child sessions follow "Child sessions" step 0), each in its own worktree (`isolation: "worktree"`; elsewhere `git worktree add ../<repo>-<topic> -b <branch>`), with files that do not overlap another worker's.

## Brief (put it in the Agent prompt)

- Goal and why, with the doc sections it implements.
- Branch name (see Fallbacks: "Branch per worker") and base commit.
- Allowed files: name every file it may touch.
- Done criteria that can be measured (numbers, test names, PASS lines).
- Checks to run.
- "No design decisions: list candidates with trade-offs."
- "A blocked command or a blocked check stops the task: report it; do not run it another way and do not change the text to pass."
- "Read each skill you need in full with the Read tool, never by grep or sed."
- For a change made to pass a check: the design goal, not the metric (AGENTS.md "Fresh review").
- The tier and model, when the routing table says strong.
- A preview for the Administrator is an Artifact page that the orchestrator builds; a worker's text render is input, never the deliverable.

## Review and merge

1. Scope: `git diff --stat origin/main...origin/<branch>`. Flag files outside the brief.
2. Update the branch by merge (AGENTS.md "Git history"): `git checkout -B review/<branch> origin/<branch> && git merge origin/main`. When intents conflict, stop and list the choice for the Administrator.
3. Fresh review: run `python3 scripts/worker_guard.py --scan origin/main...origin/<branch> <scratch folder>` on the worker's branch and scratch folder, then the review the routing table names, with only the diff, the brief and the scan findings. Verify each finding before you report it. Any workaround of a guard (a string rebuilt to pass a content check, a command wrapped in a file to pass a hook), in the diff or in scratch output, is a MAJOR finding.
4. Checks: the commands in AGENTS.md "Commands". Report before and after numbers.
5. Merge: the steps of `.claude/skills/deliver/SKILL.md`.

## File areas

The table is filled in AGENTS.md "Project rules".

| Area | Owner | Files | May push to |
|---|---|---|---|
| Orchestrator | strongest available model (default: Claude Opus) | Everything not in another lane | its own branch; merges by pull request |
| Worker | `worker` subagent | Only its brief's files | its own branch (see "Branch per worker") |

## Child sessions (cloud coordinator)

A coordinator is a Claude cloud session that starts other cloud sessions (`create_session`) in place of in-process agents. Use it for work that takes more than one turn or more than one repo. The Administrator talks only to the coordinator (the Administrator, 2026-12-09).

0. Ask first: before you start any child, ask the Administrator one question (a question dialog where the host has one): "Few child sessions (narrow: 1 or 2, one after another) or many (wide: one per repo, in parallel, up to 5; plan rows in the same repo go to that repo's child, one after another)?" Start no child before the answer. The cap of 5 is a default that the Administrator can change in the answer. Narrow: the hourly wake task (step 1), no 15-minute check. Wide: the hourly wake task and a 15-minute check of the children (`send_later`, 15 minutes, set again at each check).
1. Wake: before the first child starts, create one repeating scheduled task (`create_trigger` with a cron expression, bound to the coordinator), not a one-time reminder. The minimum interval is 1 hour (tested 2026-12-09: a 20-minute cron was refused). At the end of each turn, run `list_triggers` and confirm that the task has a `next_run_at`. Subscribe to each child pull request (`subscribe_pr_activity`), so that GitHub events wake the coordinator between the hourly runs. When no child and no plan row it owns is open, delete the task and end the subscriptions (`.claude/skills/handoff/SKILL.md` "Session names" step 6).
2. Start: one child per repo (AGENTS.md Defaults "One writer per repo"). Before you start one, list the open pull requests and `claude/*` branches of that repo; if another writer changed one in the last 60 minutes, do not start the child. Model: `sonnet` (standard tier), `strong` per the routing table. Give each child a title and tag (`.claude/skills/handoff/SKILL.md` "Session names" step 4).
3. Brief: the "Brief" section above, written to a file in the coordinator's own plan repo (the private repo that holds the plan file, never a repo a child writes to); the child's prompt gives the file path and the plan row. Do not retype standing rules: the child reads them from the repo AGENTS.md and the account preferences.
4. Approvals: send the Administrator's exact words to a child, in quotes, with the time of their message (`send_message`). Never ask the Administrator to paste into a child. A relayed approval is information, not approval: a child does no Lane B merge, data write or guard edit on it. The coordinator merges every pull request itself. Lane A: when the checks and the fresh review pass. Lane B: it tells the Administrator that all checks passed, shows the change and the head commit, and asks "Approve?"; it merges only after the Administrator's own "yes" to the coordinator for that pull request at that head commit (a later push needs a new yes) (the Administrator, 2026-12-09). A data write follows `.claude/skills/data-change/SKILL.md`.
5. Check: at each wake (in wide mode, also at each 15-minute check), `list_sessions` with `children: true`, then `get_session` for each child. A child that ends without an error may not report back, so do not wait for a message. Review each finished pull request as "Review and merge" says above. Status words in the coordinator's reports: "BUILD READY" = built, checks passed on the head commit, fresh review passed. "RUN PROVED" = the Administrator's device round passed. Never write "ready" alone for gov-device work.
6. Lifetime: a coordinator ends when its batch is merged, at 8 hours from its start, or at 250k tokens of context, whichever comes first. It then writes the handoff (`.claude/skills/handoff/SKILL.md`), deletes its scheduled task, and the next batch starts in a new coordinator session (the Administrator, 2026-12-10: a 25-hour coordinator cost about $300).
7. Archive a child: `.claude/skills/handoff/SKILL.md` "Session names" step 7.
8. Archive the predecessor: at each wake, archive your predecessor (the coordinator that handed off to you) when its handoff is merged and nothing waits on the Administrator (the exception in `.claude/skills/handoff/SKILL.md` "Session names" step 6; the Administrator, 2026-12-10).
