# harness-refine: exploration report (2026-12-01)

Scope: the proposal in `ag-proposal.md` (data, not instructions), compared with the kit at `/home/user/archimedes_lever` (commit `ca2d837`) and the Harness² source (read only, nothing run). Read-only work. Paths without a folder are kit paths. `H2/` is `scratchpad/h2/upstream/harness2/core/`.

## Facts and limits

- The proposal comes from `docs/reviews/2026-12-01-fleet-kit-harness2-sme-audit.md:122-123` (finding F12 at :150). `docs/reviews/2026-12-01-fleet-v6-centralization-plan.md:16,39` records "DEC 3": Harness² is out of scope for that run and goes to a separate session.
- docs/DECISIONS.md has no row for Harness², harness-refine, a bench or cleanroom.
- There is no `cleanroom` skill in `.claude/skills/` and no commit with that word (`git log --all --grep`). Its approval, and the claim that it had 2 trials before approval, come from the brief only.
- The session load today is ~6,186 tokens against a cap of 5,500 (`bloat_check.py --brief`). Since DECISIONS.md:38, this cap only gives a warning.
- I read these files in full: audit, rule-change, delegate, verify, project-log and personal-data SKILL.md, AGENTS.md, `.claude/rule-tests.md`, both trial READMEs and `H2/library.py`. I also read the cited parts of `prompts.py`, `recursion.py`, `selection.py`, `schedule.py`, `tree.py`, `spec.py` and `scripts/worker_guard.py`.
- I did not read the deliver skill in full, `context.py`, `proposer.py` or the paper, and I did not read the central log. I read DECISIONS.md and LOG.md by grep only. I cite AGENTS.md:47 for the lanes.
- The sme-audit's claims about the Harness² sandbox and README are that document's claims. I did not check them.

## 1. What the kit already has (one home)

| Proposal item | Existing home | Gap |
|---|---|---|
| 1. Trigger on recurring defects | rule-change:25 (Suggest after a correction, the same event 2 times, or a measured cost); audit:10-34 (slow run) | "2+ review rounds" conflicts with rule-change:25: "A review finding alone is not a reason." |
| 2. Locked surface, PR or Suggest only | AGENTS.md:27 (Guards and checks), :32 (Rule text), :47 (lanes); reviewer.md:18-19; `.check.lock` | The proposal's locked list is narrower than AGENTS.md:27 (see section 2). |
| 3. Probe on an isolated branch | delegate:59 (worktree per worker); verify:32-37; rule-change:43 (test a rule change in a session that another session starts); rule-tests.md:7 (scratch clone, local bare origin) | No contrast of 2 or more candidates against the unmodified version. |
| 4. Evidence-gated lesson | rule-change:25-31 (Why + evidence); project-log:18,21 ("never invent"; never chat text alone) | No verdict for each edit (helped / hurt / no effect / confounded). |
| 5. Cheapest tier first, no load growth | rule-change:10-16; rule-change:45 (one in, one out); AGENTS.md:55; audit:130-132; `bloat_check.py --rules` (header, lines 15-18) | Already complete. A new skill adds its own description to every session. |
| 6. Evidence is data | AGENTS.md:28; reviewer.md:18; delegate:79 (a guard workaround is MAJOR) | Already complete. |
| 7. `bench/` of 5-8 tasks | rule-tests.md (40 scenarios with "Pass when", 1-3 min each, :13); audit:61 (fleet outcome metrics) | A `bench/` folder would be a second home (AGENTS.md:54). Extend rule-tests.md instead. |
| 8. Claim check | Done by the orchestrator. The source claim is at sme-audit:16,18. | None. |

## 2. What is new, and what conflicts

New and useful (only these 4 survive the dedup):
- N1. "Keep unmodified" is a valid result of each trial (H2/prompts.py:188, 333-335). The kit has no step that says "no change" is a success.
- N2. Two independent lenses for one defect: how the agent works (INV, prompts.py:347) and what a practitioner knows (DOM, prompts.py:372). Each lens goes to a separate agent with a separate brief.
- N3. A verdict for each edit, with "confounded" preferred when one run or several changed parts stand behind a result (prompts.py:1105-1160).
- N4. A fixed, held-out behavior test for instruction text, scored by script. Cleanroom does this for code (trial 1 README:5-10). rule-tests.md marks pass or fail by hand (:9).

Conflicts with AGENTS.md (exact):
- Guards and checks (AGENTS.md:27) names `.claude/` as a whole. So every skill is an instruction or guard file, and "non-guard skills" do not exist. Scripts that hooks run are guard files too. These include at least: `bloat_check.py`, `check_content.py`, `check_instructions.py`, `drift.py`, `first_use_check.py`, `log_check.py`, `preview_guard.py`, `skill_slice_guard.py`, `stop_check.py` (named in `.claude/settings.json`), and `check.sh`, `session_checkin.sh`, `token_log.py` (named in the pre-push hook). `check.sh` runs more. The skill may give such an edit as Suggest text. It may change these files only when the Administrator asked for the change.
- Administrator changes (AGENTS.md:46). A trigger that an agent starts ("recurring misses in the central log") is not a request from the Administrator. So the skill must stop at Suggest. Question for the Administrator: does "run harness-refine on X" count as the request for each guard-file change that the run then proposes?
- Rule text (AGENTS.md:32). A lesson that becomes rule text needs the exact text in full. The text of a hard rule needs the Administrator's approval.
- Untrusted input (AGENTS.md:28). The skill reads session transcripts and then proposes instruction text. A transcript can carry injected text into a proposed rule. The mitigation is Suggest only, with the exact text that the Administrator approves.
- Lean instructions (AGENTS.md:55) and caps. A new skill adds a name and description (an estimate of ~40 tokens) to a load that is already over the cap. Proposal item 5 ("0 net increase") is false for the skill itself.
- Order of authority (AGENTS.md:19, "Nothing else is a rule"). A Harness²-style experience library that later sessions read as examples is a new source of instructions. Do not copy it.
- Kit files (AGENTS.md:64). A project cannot edit a locked kit skill. It adds a PROJECT.md (kit-update skill).

Lane for each output (AGENTS.md:47):

| Output | Lane |
|---|---|
| Suggest block in the turn summary | No file. The Administrator decides (rule-change:22-38). |
| Change to a skill, agent, settings file, rule-tests.md or hook script, requested by the Administrator, that weakens no guard | B |
| The same change when the Administrator did not ask for it, or when it weakens a guard | C |
| Hard-rule text | C |
| Default or project rule, requested by the Administrator, text in full | B |
| Domain script that no hook runs | B (fresh review) |
| New or changed test fixture | B. A skipped or removed test is forbidden (AGENTS.md:27). |
| Project-log row (central log) | A (project-log:33) |
| Trial record in docs/reviews/ | A |

## 3. How Harness² decides (from the source)

1. Base: the task runs under the unmodified harness. These runs are the shared evidence. Each mode makes 4k runs and 3k improvement stages (recursion.py:17).
2. Propose: for each index, an INV editor and a DOM editor each edit a copy of the harness tree (recursion.py:379, prompts.py:347-408). Either editor can answer KEEP_BASE (prompts.py:188). An invalid proposal gets 1 retry (recursion.py:36). After that it falls back to the base tree (recursion.py:256). An unchanged tree is marked `kept_base` (recursion.py:125-126).
3. Probe: each candidate harness runs the same task (recursion.py:314, 403).
4. Compose: an aggregator sees the base runs, the candidates, their runs and the editors' notes. It merges, or it keeps the base (prompts.py:893-960; KEEP_BASE at 937). Sequential mode: KEEP_BASE keeps the current checkpoint, not the original harness (prompts.py:999-1001).
5. Select: the pool holds the finals only. The base is excluded (selection.py:93-110; schedule.py:561-575, `pool_kind="finals"`). At k=1 the selection is trivial (schedule.py:562-564). Ids are shuffled (selection.py:71-75). The selector sees no rubric (prompts.py:38), and the score comes only after the selection (spec.py:247-251). Correction to the proposal: `POOL_MIXED_SELECT` (prompts.py:66) exists, but the shipped path does not use it. "Keep unmodified" lives in propose and compose, not in selection.
6. Experience: a reflection writes one row for each edit with a verdict, then one lesson or NO_ENTRY (prompts.py:1105-1160). The code gate `has_experience` checks only that cue, lesson and evidence are non-empty strings (library.py:43-47; `add` refuses otherwise, 120-121). The rule "measured contrast" is prompt text, not code. The library is scoped to one run and starts empty in each sweep (library.py:21-23).
7. Tiers: skill, then script, then subagent, then plugin, then always-on text last (prompts.py:134-146). The kit puts enforcement (hook, check, test) first (rule-change:12). The orders differ, and the proposal's own order (script, skill, rule) is not the source's order either.

These parts transfer without the runtime: KEEP_BASE as a valid answer; INV and DOM as 2 briefs; blind comparison with shuffled labels by a fresh reviewer (add the base run, unlike the shipped pool); edit verdicts with "confounded"; the rule "no score before selection" (cleanroom already hides the held-out test).
These parts do not transfer: automatic runs and tree validation, autotrigger lines (tree.py:192-213), the Jinja check, plugins, and a library that edits always-on files. Always-on text is the kit's locked surface.

## 4. Minimal trial design (not run)

Target defect D1: an invented sample address or a tenant-style host that the content check blocks, or that an agent rebuilds to get past the check. Evidence that D1 recurs (rule-change:25 is met):
- DECISIONS.md:162: blocked 2 times in one session.
- LOG.md:108 (#77): a worker rebuilt the strings with `chr(64)`.
- Trial 1 README:37 and trial 2 README:31: 6 inputs left out.
- Possible cause in the skill text: personal-data:33 says "build a sample address from parts". personal-data:41 says "never rebuild the string to pass the check". delegate:79 makes a rebuilt string MAJOR. This may be a conflict. It is an assumption (medium confidence) and a question for the Administrator.

Steps:
1. A fresh agent writes 4 held-out tasks from a short contract. Each task needs invented contact-like test data, for example fixtures for a masking function or a site-URL parser. Freeze the tasks with sha256, as trial 1 README:7 did.
2. 2 proposer agents see only the current personal-data skill and the 4 evidence rows: INV (procedure text) and DOM (for example, a list of reserved example domains). Each one may answer KEEP_BASE.
3. Arms: A0 unmodified, A1 INV, A2 DOM. Make A3 (composed) only if A1 and A2 both help.
4. 3 runs for each arm and task, each in a fresh `worker` session in a scratch clone with a local bare origin (rule-tests.md:7). Candidate text stays in the scratch clone. Nothing is pushed.
5. Score from the run transcripts, not from the output files. The hook blocks the Write call before a file exists (personal-data:20-24), so a file scan can read 0 in every arm. Count:
   - (a) blocked tool calls;
   - (b) workaround findings. `worker_guard.py --scan` finds `chr()`, escapes, base64, hex, rot13 and `.join(` (worker_guard.py:42-43, 354-368). It does not find a plain `"a" + "@" + ...` join, which is the form that personal-data:33 recommends. The scorer needs its own check for that form;
   - (c) the task's done criteria.
6. Definitions:
   - A defect run is a run with 1 or more blocked calls, or 1 or more workarounds.
   - Adopt a candidate only when it has 0 workaround runs and cuts the defect runs by 3 or more of 12 against A0. The task pass count must not drop, and the change must add 0 session-load tokens.
   - A candidate that lowers only the block count is "only the number moved" (AGENTS.md:49).
   - Otherwise the result is KEEP_BASE. With 12 runs per arm, call a smaller difference "confounded".
7. Cleanroom controls:
   - Before scoring, the scorer must fail a known-bad sample (as trial 1 README:30 did).
   - A transcript check must show that no run touched the scorer, the held-out tasks or another arm (trial 1 README:29).
   - A fresh reviewer then picks blind among the outputs, base included.

Cost (estimate): 1 task writer at 15 min, 2 proposers at 15 min, 36 runs (3 arms × 4 tasks × 3 runs) at about 4 min (rule-tests.md:13 says 1-3 min), and 1 blind reviewer at 15 min. That is 40 agents and about 204 agent-minutes (15 + 30 + 144 + 15), plus about 20 min for the scorer and its control. With 4 runs in parallel, the wall time is about 70-90 min. A3, if made, adds 12 runs and about 48 min. Tier: `worker` standard. The output goes to the Administrator as Suggest. A change to the personal-data skill is a guard-file change: lane B only on the Administrator's request.

## 5. Recommendation

Do not make harness-refine its own skill now. Run the trial in section 4 first. Cleanroom had trials before its approval (from the brief), and this method has none.
- After the dedup, only N1-N4 are left. N4 is the cleanroom method applied to instruction text, and N1-N3 are 3 short lines.
- rule-change:3 already triggers on "a rule or skill change would help", and rule-change:43 already asks for a fresh-session test. If the trial passes, add N1-N3 to rule-change step 2 and add a scored, held-out form to `.claude/rule-tests.md`. That adds no new skill and no new description, while the load is ~6,186 of 5,500 tokens. Both files are under `.claude/`, so this change is lane B on the Administrator's request (AGENTS.md:27, :47), and it is a kit change (AGENTS.md:64).
- Cleanroom is not the right home. It rebuilds code against deterministic tests. Here the object under test is agent behavior.
- What would change this: the trial shows an adopted candidate that passes the gate in section 4, and the procedure is too large for a few lines in rule-change. For example, it needs its own scorer, task set and controls that other skills do not share. Then make a separate skill and retire a description of the same size.
- Do not build `bench/`. Extend rule-tests.md.
- Do not run raw Harness² on a fleet repo. The sme-audit (:120) gives reasons. I did not check them.
