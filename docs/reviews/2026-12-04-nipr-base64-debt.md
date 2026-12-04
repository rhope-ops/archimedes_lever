# Fleet debt: NIPR Base64 hard guard and Round email cleanup (2026-12-04)

Changed lines and guards:
- `AGENTS.md` (Defaults): added `Round email cleanup` default rule; updated `.claude/skills/round/SKILL.md` step 10.
- `scripts/nipr_guard.py` (NIPR-5): hard-fails any `.txt` paste bundle or `.ps1`/`.psm1`/`.psd1` containing `Kind = 'base64'` (any file extension), base64-encoded `.zip`/binary blobs (`UEsDB` magic or multi-line base64 blocks >256 chars), literal >256-char base64 payloads decoded with `FromBase64String`, or embedded literal >256-char base64 data URIs (`data:...;base64,...`). Variable-argument `FromBase64String($var)` calls without literal >256-char payloads remain allowed.

What this fails today across fleet repos (verified via `python3 scripts/nipr_guard.py --root <repo>`):
- `rhope-ops/archimedes_lever`: 0 findings (`NIPR GUARD PASS`).
- `rhope-ops/anax`: 0 findings (`NIPR GUARD PASS`; all 4 runtime `FromBase64String($var)` calls and `Kind -eq 'base64'` checks pass with zero false positives).
- `rhope-ops/ion`: 5 findings in `paste/Ion-App-Anax.txt` (`Kind = 'base64'` on `Audit\Ion33332Z.zip`, `UEsDB` ZIP blob + 30,360-char multi-line base64 block, and 2 >256-char `data:image/svg+xml;base64` URIs). Fix plan: Wave A Milestone M3 replaces the embedded `.zip` with plain-text JSON/XML zipped at runtime via `System.IO.Compression.ZipFile`, replaces base64 SVG/PNG logos with plain inline SVG/CSS, and rebuilds paste bundles.
- `rhope-ops/kanon`: 7 findings (`scripts/gov/90161Z-T21-make-r15.ps1:20` `UEsDB` blob; `scripts/gov/paste/90161Z-R56-round-r1.txt` `Kind = 'base64'` on `90161Z-T24-full-flows-r6.zip`, `UEsDB` blobs + 61,200-char multi-line base64 block, and 2 >256-char `data:image/svg+xml;base64` URIs). Fix plan: Wave A Milestone M4 unpacks the flow `.zip` to plain-text JSON/XML zipped at runtime, removes base64 SVG data URIs, and rebuilds paste bundles.
- `rhope-ops/archon`: 2 findings in `scripts/gov/paste/ARCHON-R04-mvp-test-r1.txt` (2 >256-char `data:image/svg+xml;base64` URIs from `app/archon.html`). Fix plan: Wave A Milestone M5 replaces base64 SVG URIs with plain SVG and rebuilds the paste bundle.
- `rhope-ops/schima`: 3 findings across `scripts/gov/paste/SCHIMA-{R02-round,deploy-hub,deploy-local}-r10.txt` (1 >256-char `data:image/svg+xml;base64` URI per bundle from `app/schima.html`). Fix plan: Wave A Milestone M6 replaces the base64 SVG URI with plain SVG and rebuilds paste bundles.

`Round email cleanup` has zero check failures in any repo; each repo receives the updated default and round skill at its next kit sync (and retires per-repo `Results e-mail` rules where superseded).

debt-check: d04d7b47062f
