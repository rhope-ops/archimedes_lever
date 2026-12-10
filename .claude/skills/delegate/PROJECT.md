# delegate: fleet rules (override the account skill)

Fleet-specific rules taken out of the account `SKILL.md`. Where they differ, this file wins.

## Decisions (provenance)

- The Administrator's decisions (2026-11-10): the orchestrator stays on the strongest model; models are chosen per task with the routing table. Routing names tiers; the table maps them to Claude models.
- Scope rule: split a row over 400 changed lines before you delegate it (the Administrator, 2026-12-10).
- The Administrator talks only to the coordinator (the Administrator, 2026-12-09).

## Agents (.claude/agents/)

| Agent | Model | Tools | Use |
|---|---|---|---|
| `scout` | haiku | Read, Grep, Glob | Searches, file lists, summaries of test or log output |
| `worker` | sonnet | Read, Edit, Write, Bash, Grep, Glob; guard hook | One brief-ready task on its own branch |
| `reviewer` | inherit (the author's tier) | Read, Grep, Glob, Bash; guard hook | Fresh review: diff and brief only |

`scripts/worker_guard.py` (PreToolUse hook) blocks push to main or master, every force-push form, rebase, reset --hard, clean and branch deletes for `worker`; with `--readonly` it also blocks every git verb that changes the repo, and rm, rmdir, unlink and shred, for `reviewer`. It is a seat belt for honest mistakes, not a security boundary: it cannot see file writes or commands built at run time.

## Routing and hosts

- Fresh review of a small change: deliver "Small change" (`reviewer`, fast tier).
- Host table, Subagents column: `.claude/agents/`; Hooks column: Claude Code: Stop, PreToolUse, deny list, git; claude.ai chat: git only.
- The floor for a reviewer's tier is in AGENTS.md "Fresh review".

## Fallbacks (claude.ai chat: no `.claude/agents/`, no Claude Code hooks)

| Feature | Fallback |
|---|---|
| `worker_guard.py`, Stop hook | `scripts/git-hooks/pre-push` still blocks force-pushes and deleting main. Give each worker its own branch; check it (`git log origin/main..<branch>`, `git diff --stat`) before the merge; before the end of each turn run `echo '{}' \| python3 scripts/stop_check.py` (exit 2 = commit or push first). |

## Brief and review

- Brief: for a change made to pass a check: the design goal, not the metric (AGENTS.md "Fresh review"). A preview for the Administrator is an Artifact page that the orchestrator builds; a worker's text render is input, never the deliverable.
- Review step 2: update by merge (AGENTS.md "Git history"): `git checkout -B review/<branch> origin/<branch> && git merge origin/main`. When intents conflict, stop and list the choice for the Administrator.
- Review step 3: before the review, run `python3 scripts/worker_guard.py --scan origin/main...origin/<branch> <scratch folder>` on the worker's branch and scratch folder, and give its findings to the reviewer.
- Review step 4: the commands in AGENTS.md "Commands".
- Review step 5: merge with the steps of `.claude/skills/deliver/SKILL.md`.

## Child sessions

- Step 1 (wake): tested 2026-12-09: a 20-minute cron was refused. Ending the task and subscriptions: `.claude/skills/handoff/SKILL.md` "Session names" step 6.
- Step 2 (start): one child per repo (AGENTS.md Defaults "One writer per repo"). Title and tag: `.claude/skills/handoff/SKILL.md` "Session names" step 4.
- Step 3 (brief): the child reads standing rules from the repo AGENTS.md and the account preferences.
- Step 4 (approvals): a child does no Lane B merge, data write or guard edit on a relayed approval. The coordinator merges every pull request itself. Lane A: when the checks and the fresh review pass. Lane B: it tells the Administrator that all checks passed, shows the change and the head commit, and asks "Approve?"; it merges only after the Administrator's own "yes" to the coordinator for that pull request at that head commit (a later push needs a new yes) (the Administrator, 2026-12-09). A data write follows `.claude/skills/data-change/SKILL.md`.
- Step 6 (lifetime): the handoff is `.claude/skills/handoff/SKILL.md`; the next batch starts in a new coordinator session (the Administrator, 2026-12-10: a 25-hour coordinator cost about $300).
- Step 7 (status words): "BUILD READY" = built, checks passed on the head commit, fresh review passed. "RUN PROVED" = the Administrator's device round passed. Never write "ready" alone for gov-device work.
- Step 8 (archive): `.claude/skills/handoff/SKILL.md` "Session names" step 7. At each wake, also archive your predecessor (the coordinator that handed off to you) when its handoff is merged and nothing waits on the Administrator (the exception in "Session names" step 6; the Administrator, 2026-12-10).
- The "File areas" table is filled in AGENTS.md "Project rules".
