PATCH

Private-repo CodeQL scan fix and AF Form 4394 NIPR hygiene fleet guidance (zero edits to `AGENTS.md` Hard rules, zero guard weakening).
- `.github/workflows/reusable-codeql.yml` and `.github/workflows/codeql.yml`: change job condition to `if: github.event.repository.private == false` so `workflow_dispatch` skips cleanly on private repos without GHAS.
- `docs/nipr-hygiene.md` and `docs/github/README.md`: document AF Form 4394 zero-posture-export, zero standalone probe scripts, Classic Outlook/OWA compatibility, modular training-system references (MyLearning replacement), and private-repo CI behavior (`actions/attest` guard, `check.yml` skipped-caller guard, authenticated `GH_TOKEN` fetches).

A project must: pin `reusable-codeql.yml` to `v25.0.1` SHA, ensure `check.yml` uses `if: ${{ always() && needs.run-checks.result != 'skipped' }}`, guard `actions/attest` on private repos, and follow `docs/nipr-hygiene.md`.
