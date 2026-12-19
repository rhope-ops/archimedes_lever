# Plan: a docs-only pull request skips the heavy self-hosted jobs (2026-12-19)

Problem: the 2 heavy jobs (reusable-ps51 `ps51`, reusable-local-checks `local-checks`) share 1 self-hosted runner. Since v2.2 a docs-only PR skips some heavy steps (plan 2026-12-16), but each job still holds the runner: checkout, venv and pip, Playwright, the full `check.sh` (docs mode). The Administrator saw about 10 min per docs-only commit and approved (2026-12-19, about 06:20 CT): the heavy jobs skip and still report success with the same check name.
Docs only = the existing detector `scripts/docs_only.sh`, from the PR base only (a .md under docs/ or .agents/rules/, not docs/brand, account-skills, templates or rules). Unchanged here.

Designs (simplest first):
1. `paths-ignore` in the callers. Rejected: the required check never starts (PR waits), and the content check and gitleaks do not run.
2. One job; put `if:` on the setup steps too. Rejected: the job still takes the runner and a checkout; the Administrator asked for a job skip.
3. A first light job in each reusable workflow; the heavy job `needs:` it and skips on docs only. A skipped job reports "Success" under its own name, so the required checks "runner / ps51" and "runner / local-checks" stay green. Chosen.

Design 3:
- Light job (`ps51-light`, `local-checks-light`), same `runs_on`: line endings, checkout, Git bash on PATH, the "Docs only?" step (moved, block unchanged). Only when docs_only=true it also runs the guards every change needs: ps51 = content check (same block as the heavy job); local-checks = a python3 name for the base Python, then gitleaks and the PR guard (same blocks). Output: docs_only.
- Heavy job: `needs: <light>`, `if: ${{ !cancelled() && (needs.<light>.result != 'success' || needs.<light>.outputs.docs_only != 'true') }}`. Fail safe: a light job that fails (a content or gitleaks finding, a git error) gives a full heavy run, and the heavy job's own content check and gitleaks make the required check red.
- The heavy job loses its "Docs only?" step and the `steps.docs` gates (it never runs docs only now). Draft fast lane, concurrency, caching and secrets: unchanged.
- Callers and templates: unchanged. Apps pin `@v2.2`; a patch release (v2.2.1) moves the v2.2 tag (release.yml), so apps get it with no sync. This PR does not tag.

Not changed: reusable-check.yml and the kit check.yml (hosted runners, not the shared runner); the detector rule (README*, LICENSE, go.md and images stay full runs: GAP below).

What can go wrong:
- A code file judged docs: the detector is unchanged and tested (.ps1 under docs/, rename into docs/, docs/templates).
- A first push or no base, workflow_dispatch, merge_group: not pull_request = full run (existing fail safe).
- The light copies of the content check, gitleaks and PR guard drift from the heavy ones: the self-test FAILs when the blocks differ.
- A skipped job does not count as success for a ruleset: the proof run below checks the check-run conclusion.
- Code PRs get 1 extra short job per workflow (checkout plus detector, about 30 s): the cost for the skip.
- Cancel: a cancelled run skips the heavy job; the newer run of the same PR replaces it (concurrency).

Test:
- `scripts/docs_only_ci_test.py`: the existing classification cases (docs only, mixed, code, rename, empty, no base, untrusted detector) run on the moved step; new cases: the heavy job `needs` and `if` text, no `steps.docs` gate left in the heavy job, the light guards run only on docs_only=true, their blocks equal the heavy blocks.
- `scripts/check.sh` CHECK PASS; content check PASS.
- Real CI: a throwaway base branch with a temporary caller of the two reusable workflows on windows-latest (public kit repo), plus a docs-only PR into it: the heavy jobs show "skipped", the PR checks are green. A code PR into it starts the heavy jobs (then cancelled). Both throwaway branches are deleted after.
GAP: widen the detector to README*, LICENSE, go.md, docs images (the Administrator's examples): go.md and README are instruction text that check.sh lints, so it is an ask, not in this PR.
