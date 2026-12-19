# Plan: a docs-only pull request skips the heavy self-hosted jobs (2026-12-19)

Problem: the 2 heavy jobs (reusable-ps51 `ps51`, reusable-local-checks `local-checks`) share 1 self-hosted runner. Since v2.2 a docs-only PR skips some heavy steps (plan 2026-12-16), but each job still holds the runner: checkout, venv and pip, Playwright, the full `check.sh` (docs mode). The Administrator saw about 10 min per docs-only commit and approved (2026-12-19, about 06:20 CT): the heavy jobs skip and still report success with the same check name.
Docs only = the detector `scripts/docs_only.sh`, from the PR base only: a .md under docs/ or .agents/rules/, an image (png, jpg, gif, webp) under docs/, or README.md, LICENSE or go.md at the root; not docs/brand, account-skills, templates or rules. The images and root files are new (the Administrator's examples, confirmed by the coordinator 2026-12-19); check.sh docs mode in the light job still lints README.md and go.md.

Designs (simplest first):
1. `paths-ignore` in the callers. Rejected: the required check never starts (PR waits), and the content check and gitleaks do not run.
2. One job; put `if:` on the setup steps too. Rejected: the job still takes the runner and a checkout; the Administrator asked for a job skip.
3. A first light job in each reusable workflow; the heavy job `needs:` it and skips on docs only. A skipped job reports "Success" under its own name, so the required checks "runner / ps51" and "runner / local-checks" stay green. Chosen.

Design 3 (after the fresh plan review, 2026-12-19: MAJOR 3, fixed as below):
- Light job (`ps51-light`, `local-checks-light`), same `runs_on`, on every PR: line endings, checkout, Git bash on PATH, the "Docs only?" step (moved, block unchanged). Each guard runs once, here, and a finding fails the light job: ps51-light = the content check (moved from ps51, no continue-on-error); local-checks-light = a python3 name for the base Python, gitleaks and the PR guard (moved; the PR guard still only warns). On docs only, local-checks-light also runs the venv, kit package, Playwright for the repo tests and Repo checks steps (copies; `check.sh` docs mode keeps the instruction lint, DECISIONS quote, log, plan and lessons checks). Output: docs_only.
- Heavy job: `needs: <light>`, `if: ${{ !cancelled() && (needs.<light>.result != 'success' || needs.<light>.outputs.docs_only != 'true') }}`. A failed light job = a full heavy run (the PS 5.1 steps still run, the Administrator 2026-12-18), and its last step "fail when the light job failed" makes the required check red. The token step (anax_cache) runs only when ps51-light passed.
- The heavy job loses its "Docs only?" step, the `steps.docs` gates, the content check, gitleaks and the PR guard. Draft fast lane, concurrency, caching and secrets: unchanged.
- Callers and templates: unchanged; required check names unchanged. New non-required checks: "runner / ps51-light", "runner / local-checks-light".
- Release: `scripts/release_guard.py` allows a PATCH only for CI_FIX_FILES and workflows; this PR also changes `scripts/docs_only_ci_test.py` and adds a plan, so it ships in the next MINOR (apps get it with their sync to the new minor tag). This PR does not tag.

Not changed: reusable-check.yml and the kit check.yml (hosted runners, not the shared runner). A README.md or go.md below the root and an SVG stay full runs.
Merge rule (app rulesets are not enforced on GitHub Free; the coordinator merges): each heavy job "success", or "skipped" AND its light job "success".

What can go wrong:
- A code file judged docs: the detector is unchanged and tested (.ps1 under docs/, rename into docs/, docs/templates).
- A first push or no base, workflow_dispatch, merge_group: not pull_request = full run (existing fail safe).
- The light copies (venv, kit package, Playwright for the repo tests, Repo checks) drift from the heavy ones: the self-test FAILs when the steps differ (all lines except if:).
- A light guard with continue-on-error would leave the light job green and skip the heavy job: the self-test FAILs it.
- A skipped job does not count as success for a ruleset: the proof run below checks the check-run conclusion.
- Code PRs get 1 extra short job per workflow (checkout plus detector, about 30 s): the cost for the skip.
- Cancel: a cancelled run may report the skipped heavy job as success on that head. The proof run cancels one run during the light job and reads the heavy check-run conclusion; if it is "skipped", the design changes before merge.

Test:
- `scripts/docs_only_ci_test.py`: the existing classification cases (docs only, mixed, code, rename, empty, no base, untrusted detector) run on the moved step; new cases: the job order, the heavy `needs`/`if` text and its truth table, no `steps.docs` gate in the heavy job, each guard once in the light job with no continue-on-error, the copies equal the heavy steps, the heavy last step fails on a light failure. Planted faults (continue-on-error on the content step, a weaker `if`, a changed copy, a docs gate on gitleaks) each FAIL.
- `scripts/check.sh` CHECK PASS; content check PASS.
- Real CI (public kit repo, windows-latest): a throwaway base branch = this branch + a temporary caller of the two reusable workflows + a `.check.lock` that names this branch's commit. A docs-only PR into it: the light jobs pass, the heavy check runs "ps51" and "local-checks" have conclusion "skipped" (API), the PR is green. A code PR into it starts the heavy jobs (then cancelled). Throwaway PRs are closed and the branches go to branch clean-up.
