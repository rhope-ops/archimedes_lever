# Repeated-sequence report: first run (audit wave 4, 2026-12-04)

Source: `docs/reviews/2026-12-04-proposals-sme-audit.md` section 5 and wave 4, decision 4A (the Administrator, 2026-12-03; "all waves", 2026-12-03).

Exit check: "On the last 10 kit sessions it prints the delivery sequence as a candidate."

## Data

- The 10 newest sessions tagged `project:kit` (cloud session list, 2026-12-03). `list_events` with `kinds: ["assistant"]` returned empty pages for 5 of them (the filter runs after the page is read, and a page is mostly stream events). For the other 5, a subagent read the newest 4 pages (400 events) each and kept the first 160 characters of each Bash command; some commands were typed from the results by hand. Plus this session's own log.
- Readable: 6 files, 1 empty; 72 Bash calls from past sessions. This is a thin sample: most past steps are not in it.

## Result

`python3 scripts/skill_use.py --repeats --min-sessions=2 <files>` (after the fresh-review fixes: quotes and heredocs are parsed, redirect targets skipped):

| Sessions | Sequence | Deliver step |
|---|---|---|
| 3 | gh api -> git fetch | 5 (merge) -> 6 (verify) |
| 3 | git add -> git commit | 1 (commit) |
| 3 | git fetch -> git merge-base | 6 (verify) |
| 3 | git fetch -> git checkout | branch update |
| 2 | python3 -> gh api -> git fetch -> git merge-base | 5 -> 6 |
| 2 | git status -> git log | 0 (find the work) |

- The exit check is **partly met**: the delivery sequences (steps 0, 1, 5-6) are at the top, but on 6 files (5 of the 10 sessions, their newest 400 events only, commands cut to 160 characters, some typed by hand) and at `--min-sessions=2`, not the default 3. **Confidence: medium.**
- The first run printed shell keywords, text filters and heredoc lines (`for`, `sed`, `Co-Authored-By:`) as steps. Now: `NOISE`, heredoc bodies dropped, separators found only outside quotes.
- Cost note: `list_events` returns transcripts inline (`docs/LOG.md` row 79); a full read of 10 sessions costs a large share of a session. A cheaper source of session records would make this report routine.
