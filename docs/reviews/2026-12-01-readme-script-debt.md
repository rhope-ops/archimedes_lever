# README script rule: fleet debt record

Rule S2 of the rule-change skill: before a new check, list what it would fail today in every fleet repo, with a fix plan. The check is `scripts/readme_script_check.py` (check 5e of `scripts/check.sh`). The rule (the Administrator, 2026-12-01): the README links each gov paste as a raw `.txt` of the latest working version (testing counts); 1 link per repo unless the project's `.check` sets another count (ion: 2); go.md links only README scripts.

The check runs only where `.check` has the line `readme-scripts: <N>`. A repo with no such line skips it, so the check fails nothing until a repo's line is added on the Administrator's request (`.check` is a guard file).

Facts as of 2026-12-01. A run of the new check on temporary copies of the ion clone (with `readme-scripts: 2`) and the kanon clone (with `readme-scripts: 1`) gave: ion FAIL (4 README links, rule 2; go.md links Ion-Round-I7.txt, not on the README), kanon PASS.

| Repo | Gov paste scripts today | Debt | Fix plan | `.check` line to add |
|---|---|---|---|---|
| ion | README links Ion-script.txt, Ion.txt, Ion-App-Anax.txt and Ion-Audit-Anax.txt (4). go.md links Ion-Round-I7.txt (not on README) and Ion-App-Anax.txt | README has 4 links, the rule is 2; go.md has 1 link that the README lacks | The ion round session folds the app install into the round. README then links Ion-script.txt and Ion-Round-I7.txt. go.md links only those | `readme-scripts: 2` |
| schima | README linked 3 | 3, the rule is 1 | Fixed to 1 by rhope-ops/schima#43 | `readme-scripts: 1` |
| kanon | README links 90161Z-R50-round-r6.txt (1) | 0: passes | None | `readme-scripts: 1` |
| 36-3003.Z, 65-601.Z, anax, archon, sofos-source, SPAR, archimedes_lever (kit) | No gov paste script | 0 | None | None: the check skips |

Order: each `.check` line is added in the repo's own pull request, after that repo's fix merges (ion after its round session; schima after schima#43). Until then the repo has no line and passes by skip.

debt-check: 0adbd7e7e97b
