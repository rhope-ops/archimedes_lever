# Fleet debt: Data boundary hard rule and the `sitepath` check (2026-11-30)

Changed rule lines: AGENTS.md "Hard rules" "Data boundary" (new); "Decisions" (one clause). New check: content-check kind `sitepath` (DoD tier).

Measured with the kit's `scripts/check_content.py --all` run in each project (working tree of branch ccr-89dbc566-egiyzw, 2026-11-30):

| Project | Fails today | Fix plan |
|---|---|---|
| anax | 0 (all other site names are in tests) | none |
| ion | 0 after the rename `<team-site>` to `<site>` and `real-unit` to `example-unit` (ion branch) | in the ion sync pull request |
| kanon | 3: the R49 bundle `scripts/gov/paste/90161Z-R49-round-r10.ps1` and `.txt` line 20926, and `scripts/paste_bundles.json` line 424 (`<your-site>`) | rename and rebuild after the other kanon session answers (it may change R49); `ref/dafman90-161.txt` is already a `skip:` line |
| schima | 0 | none |

Project copies of the rule, removed in each project's sync pull request: ion "Data boundary", kanon "Data boundary", anax "DoD365 boundary", schima (the planned line, never merged).

Overlap (MINOR, kept): `scripts/nipr_guard.py` invariant 4 also checks site paths in code files (`PLACEHOLDER_SITE_SLUGS`); it is part of the IMMUTABLE NIPR rule, so its scope stays; `sitepath` covers every file.

debt-check: 372ddfe6d394
