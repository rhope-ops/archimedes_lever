# Lessons Learned: archimedes_lever & Fleet Platform

Distilled from historical rounds, reviews, audits, and NIPR field trials. Read on demand; binding rules live in `AGENTS.md` and `docs/DECISIONS.md`.

## 1. Kit-Specific Lessons Learned

- **Eliminate parallel-session merge hotspots.** Do not use git `union` merge on `docs/DECISIONS.md` (replays showed `union` silently revived stale rows in 6 of 8 merges); use the row-level 3-way driver (`scripts/merge_rows.py`). Keep unreleased kit changes in per-branch `docs/changes/<branch>.md` notes instead of editing `KIT_VERSION`/`docs/CHANGELOG.md` concurrently, and keep `scripts/sync_baseline.py` path lists sorted one-path-per-line.
- **One home for rules; prune merged review records.** Duplicating a rule across `AGENTS.md`, skills, and `.agents/rules/` causes subtle drift (21 rules drifted in the 2026-12-04 audit). Keep one authoritative line and link elsewhere. Archive merged `*-rule-conflict.md` and `*-debt.md` files once their PR merges because `scripts/bloat_check.py` only inspects the open branch's diff hash.
- **Never widen read-only shell allowlists casually.** Wildcard allow rules such as `Bash(git diff *)`, `Bash(grep -n *)`, `Bash(cat -n *)`, or `Bash(jq -r *)` allow unprompted reads of secrets (`.env`, SSH keys) or `git diff --no-index`. Use exact allow rules and explicitly deny `--no-index` / `--output`.
- **Private-repo CI and README script links.** Unauthenticated `raw.githubusercontent.com` URLs return HTTP 404 on private repos. Use repo-relative `.txt` links (`readme-scripts: <N> relative`) so signed-in GitHub users open the file viewer cleanly. Keep `reusable-codeql.yml` gated on `private == false` (GHAS), while keeping `reusable-check.yml`, `reusable-security.yml`, `reusable-review-record.yml`, `nipr_guard`, and `ps51` 100% active. Isolate `RHOPE_READ_TOKEN` to the `Repo checks` step only—never expose it to `content-check`.
- **Verification and check speed.** Keep `scripts/session_checkin.sh` under 0.5 s and run `scripts/check.sh` steps in parallel. When `pytest-xdist` is absent on a VM, `cli_tests` falls back to serial (~45 s); account for VM CPU load before running full checks. Clean-room rebuilds from a frozen spec reliably expose timing and integration gaps missed by unit tests. Guard derived brand assets with `scripts/marks.py --check` and `scripts/tile_check.py`.

## 2. Shared NIPR / Platform Lessons

### Defender & NIPR Base64 Bans (`NIPR-5`)
- **Hard ban on embedded Base64 binaries and large blobs.** Embedding a Base64-encoded `.zip` (`Kind = 'base64'`, `UEsDB` magic) or large Base64 payloads (>256 chars) decoded via `[System.Convert]::FromBase64String` + `WriteAllBytes` triggers Windows Defender malicious-behavior blocks on NIPR (observed in Ion `paste/Ion-App-Anax.txt`).
- **Enforced guard (`scripts/nipr_guard.py`).** Hard-fails any `.txt` paste bundle or `.ps1`/`.psm1`/`.psd1` containing `Kind = 'base64'`, Base64 `.zip`/binary blobs (`UEsDB` or multi-line Base64 >256 chars), literal >256-char `FromBase64String` payloads, or >256-char `data:*;base64,` URIs. Variable-argument `FromBase64String($var)` calls without >256-char literals remain allowed for normal MIME/API handling.
- **Approved alternatives.** Construct flow `.zip` archives at runtime from plain-text JSON files using `System.IO.Compression.ZipFile`. Replace Base64 PNG/SVG logo blobs with plain inline SVG/CSS.

### AF Form 4394 Zero-Posture-Export & NIPR Hygiene
- **Zero host-posture export.** Never export, copy, email, or log `Get-ExecutionPolicy -List`, PowerShell `LanguageMode`, or TLS/proxy/socket inner exceptions. Keep prerequisite checks screen-only and report plain-English pass/fail states only. Outbound round summaries include app-step results and layout defects only.
- **No standalone probe scripts in production.** Keep prerequisite checks inline in normal app execution.
- **NIPR app ecosystem.** "New Outlook" is unavailable on NIPR—support Classic Outlook, OWA, and the Power Automate Office 365 Outlook connector. MyLearning is being replaced—keep training-system names and URLs configurable, never hardcoded.

### PowerShell 5.1 & PnP.PowerShell 1.12.0 Constraints
- **REST & SharePoint list reads.** Always pass absolute `_api/...` REST URLs (never bare relative paths). Guard `FieldValues` dictionary access (`$null` and `ContainsKey` checks before indexing) to prevent `PSInvalidOperationException` on PnP 1.12.0 reads.
- **NIPR-safe PowerShell invariants.** Never use `-ExecutionPolicy Bypass`/`Unrestricted`, `Unblock-File`, `iex`, `[ScriptBlock]::Create`, `%TEMP%` `.ps1` drops, hardcoded tenant/OneDrive paths, or TLS downgrades. Avoid inline C# (`Add-Type`/`csc.exe`) except narrow DPI-awareness and AppUserModelID P/Invoke. Always set bounded timeouts and `UseDefaultCredentials = $false` on HTTP requests.

### Power Automate GCC High / DoD IL5 Import Constraints
- **JSON & schema limits.** Keep action nesting depth <= 8 and emit pure ASCII JSON (`ensure_ascii=True`) with valid connection references and consistent GUIDs so Power Automate imports cleanly without "something went wrong" or "can't be loaded" errors.
- **USAF Dataverse Solution quota strategy.** Tenant-wide / 1-per-unit apps (e.g., Kanon) stay Dataverse Solution-based by default. High-volume user-deployed apps (e.g., Archon, Schima) default to individual Legacy `.zip` Flow exports (zero Dataverse Solution slots), keeping Solution export behind an optional advanced toggle.

### Shell v2.1 NIPR-Proven Launcher Invariants
- **Zero-port-scan single-instance launch.** Enforce one instance per app with a named Windows `Mutex` and bind `HttpListener` to OS-assigned ephemeral port `0` on `127.0.0.1` (`http://127.0.0.1:<port>/?t=<token>`), launching Edge in frameless `--app=` mode.
- **Reliable local HTTP loop.** Reuse a single `BeginGetContext` handle across 500 ms polls so concurrent POST requests are never dropped.
- **Deadlock-free folder picker.** Run `FolderBrowserDialog` inside an isolated `powershell.exe -NoProfile -STA` child process with a `TopMost` owner `Form` (and bounded timeout) to avoid COM STA deadlocks and dialogs opening behind Edge.
- **Safe session close.** Require a 440 px "End Session?" confirmation dialog when closing via the top-right X, with a 3 s shutdown timeout.
