# NIPR Operational Hygiene & Private-Repo Fleet Guidance

Concise fleet reference for active DoD 365 repositories (`anax`, `kanon`, `ion`, and peer apps) synced from `archimedes_lever`. This document supplements—and does not modify—the immutable Hard rules in `AGENTS.md`.

## 1. AF Form 4394 Zero-Posture-Export

Never export, copy to clipboard, email, or write to logs any host-policy or network-stack internals from a government device:

- Strip `Get-ExecutionPolicy -List` scope and policy strings.
- Strip PowerShell `LanguageMode` values.
- Strip TLS, proxy, and socket inner exception codes or stack details.

Keep local prerequisite checks functional on screen for the user, and replace any exported or logged posture details with plain-English functional pass/fail states (for example: `Script execution: PASSED`, `Script execution: BLOCKED — contact your ISSM`, or `Network: not reached — verify in Edge`). On NIPR, do not export diagnostic logs; describe symptoms in plain English.

## 2. Zero Standalone Diagnostic / Probe Scripts

Do not ship standalone diagnostic or environment-probe scripts (such as `Test-Environment.ps1`, `Test-PSGallery.ps1`, or `Test-PnPConnection.ps1`). Keep all prerequisite checks inline inside normal application execution and screen-only.

## 3. NIPR App & Training-System Compatibility

- **Outlook on NIPR:** The "New Outlook" Windows app is unavailable on NIPR. All `.eml`, draft, notification, and dead-man-switch email workflows must work cleanly with Classic Outlook, Outlook on the Web (OWA), and the Power Automate Office 365 Outlook connector without depending on New Outlook.
- **Training-system modularity (MyLearning replacement):** MyLearning is being replaced. Do not hardcode `MyLearning` names, URLs, or endpoints in scripts, flows, schemas, or docs. Drive the training-system name, URL, and source from configuration, settings, or SharePoint list fields so the replacement system plugs in without code or flow rewrites.

## 4. Private-Repo CI & NIPR Workflow

Active DoD 365 repositories (`anax`, `kanon`, `ion`, `logs`, and peer private repos) are private on a GitHub Free personal account:

- **CodeQL (GHAS-gated):** `reusable-codeql.yml` and `codeql.yml` use `if: github.event.repository.private == false` so both `pull_request` and `workflow_dispatch` skip cleanly on private repos without GitHub Advanced Security.
- **Guards stay 100% active:** `check_content`, `pii-guard`, `bandit`, `gitleaks`, `ruff`, `nipr_guard`, and Windows PS 5.1 (`ps51`) checks remain active and are never weakened.
- **Artifact attestations:** Release workflows guard `actions/attest` with `if: github.event.repository.private == false` on GitHub Free private repos while still publishing release checksums and lock files.
- **Authenticated private-repo fetches:** Automation and build tools that fetch release assets or raw files from private repos (such as `anax`) must authenticate with `GH_TOKEN` or `GITHUB_TOKEN` (unauthenticated `raw.githubusercontent.com` URLs return HTTP 404 on private repos).
- **Signed-in paste retrieval:** NIPR operators retrieve `.txt` paste files while signed into GitHub.
