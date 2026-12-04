---
trigger: model_decision
description: Apply when handling personal data, secrets, content-check blocks, denylist setup, or DoD/NIPR data boundaries.
---

# Security, PII, and Data Boundaries (Antigravity)

- **No secrets or personal data:** Never commit or send out secrets, tokens, credentials, real names, email addresses, phone numbers, addresses, ID numbers, or job details. Use roles and invented sample data (`example.com`, `<site>`).
- **Denylist requirement:** There is no host exception for the name denylist. Verify with `scripts/check.sh --status`. If missing, download `pii-guard-denylist.txt` from the Administrator's Google Drive (`rhope` folder, agents' copy only — never the master file) to `~/.config/pii-guard/denylist.txt` with `chmod 600` without printing its contents. Never ask for names in chat or commit them to a repo.
- **Content scan:** Run `scripts/check.sh --content` on changed files before pushing or publishing.
- **DoD / NIPR boundary:** In repos with `dod-security: on` or `nipr-safe: on` in `.check`, keep all government data in DoD365 / GenAI.mil only — never in repos, chats, tests, logs, or Google Drive. Save plans and reviews in the repo only (`docs/plans/`, `docs/reviews/`).
- **No reconnaissance:** In DoD/NIPR repos, never probe hosts, ports, network boundaries, or enumerate tenant sites/teams/users outside user-selected targets.
- **Workflow skill:** Load the `personal-data` skill when a content check blocks or denylist setup is needed.
