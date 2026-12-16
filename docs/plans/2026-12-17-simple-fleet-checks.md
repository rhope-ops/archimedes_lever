# Plan: simple fleet checks in 2 layers (2026-12-17)

Problem: check.sh (867 lines) and 8 reusable workflows (1,210 lines) hold app cases (Anax UI, Playwright, WebBridge, Anax cache). The docs-only rule is in 3 copies that do not match. Docs-only PRs still run all app tests (ion: 314 s of 341 s on code PRs; CI logs 2026-12-15/16). Source: read-only study, kit 6a75f9f, ion a421152, anax 516102b, archon 2ab94eb; schima not read.

Designs (simplest first):
- A. Prune: 1 docs-only detector, delete dead and duplicate copies (inline kit check/security/codeql, ion and archon check.yml, ion ascii-paste), 1 trusted-base script. App cases stay in the fleet files.
- B. A, plus 2 layers like the UI: Layer 1 (kit) calls the app only through `anax_stub.py check` (lock-pinned Anax UI steps, and on the ps51 job the PS 5.1 unit and WebBridge steps run by powershell.exe) and `scripts/check.local.sh` with CHECK_DOCS_ONLY=0|1 that check.sh always sets itself (it overrides any value in the environment; check.local.sh run alone treats a missing value as 0). Layer 1 names no app file. Est. check.sh ~700 lines, workflows ~800, docs-only ion PR ~433 s to ~120 s.
- C. One Python runner and a check manifest per repo. Fewest lines; the manifest is a new guard file. High risk.

Choice: B (the Administrator, 2026-12-17).

Guards stay exactly as strong (fixture baseline 2026-12-16 17:18 CT, invented data): content check FAIL on e-mail, phone, key header; Gitleaks FAIL on a token string (only token guard); nipr_guard and fleet_guard FAIL on a host/port test; pr_guard FAIL on no criteria, no Review line, 603 lines; a PS 5.1 unit test that fails only on Windows PowerShell 5.1 FAILs on the ps51 job (hard rule 6). Each PR shows this table before and after. Gitleaks, content check, nipr guard and PR guard run on docs-only PRs too. App UI steps stay lock-pinned (anax.lock.json), never moved into check.local.sh.

PRs (one each, fresh review each):
1. D-1 guard gap: check.sh docs-only rule also excludes docs/templates and docs/rules; the test checks that the copies match. Lane A, allowed in the freeze.
2. Kit v2.2.0 release (2026-12-21, needs engine-v88) and 1 sync PR per app. Ships the docs-only skip (#584: freeze exception and yes from the Administrator, 2026-12-16; add the DECISIONS row) and 1 bandit run per job.
After 2026-12-24 (freeze):
3. One docs-only detector; the script itself comes from the base commit, as the content check does. Remove the 2 workflow copies. A.
4. check.sh computes CHECK_DOCS_ONLY itself and passes it to check.local.sh. A.
5. Each app: on docs-only PRs check.local.sh runs only its tests that read docs (anax engine_test.sh:277, anax_app_test.py:290, check_app_ui.py:1174, engine_files.py:38 docs/standards; archon test_wave2a_contracts.py:21,160) and its guards (anax no_recon, net_rules; ion ref/SHA256SUMS). B.
6. Anax: one `anax_stub.py check` entry (html, ui, strict Playwright with its own Playwright install, PS 5.1 unit and WebBridge steps). A (anax).
7. Starts only when every app's anax.lock.json pins an engine with `check`; a missing entry FAILs, never SKIPs. Layer 1 calls it; the kit removes its app html/ui, anax warm, Playwright gate, playwright.lock, Anax cache and WebBridge steps. B.
8. One trusted-base script for the 5 copies, taken from the base commit. A.
9. Delete dead and duplicate copies; anax security.yml only after the fleet bandit scans engine/ and tools/. B.
10. Kit-only self-tests move to the kit's check.local.sh. A.
11. Second NIPR scan removed only when a fixture diff shows equal findings. B.

Test: per PR, the guard fixture table before and after, docs_only_ci_test, and the app CI; after PR 2 and PR 5, docs-only PR times measured again from CI logs.

Risks: a guard stops in silence when it moves (fixture table per PR, SKIP lines only); a docs-reading test skipped (listed tests run, a test checks it); kit/app drift (apps pin v2.1 today; one sync PR per app); data from 1 day (measure again after PR 2); schima unread (read before PR 5).

Also found: ion tests/test_anax_lib_lookup.py and tests/test_ion_html_app.py run nowhere; ion check.yml:66 would fail if ion became public.
