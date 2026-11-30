# Rule conflict check: No reconnaissance and Gov platform (2026-11-30)

Changed lines: AGENTS.md "Hard rules" "No reconnaissance" and "Gov platform" (texts A and B of docs/reviews/2026-11-30-standardize-plan.md, with the changes the Administrator approved during the run).

Reviewers: fresh `reviewer` subagents on Opus, given the changed lines, AGENTS.md, docs/DECISIONS.md and the four projects' Project rules.

- Run 1: MAJOR 2 (project PRs must merge with the sync: planned; Ion's access entries vs "no listing"). Fixed: approved text "outside the sites, teams or folders the person selects".
- Run 2: MAJOR 1 (same point, sharper) and MINOR 6. Fixed: approved texts A and B; trash lines for kanon, anax, schima (approved).
- Run 3 (final text): MAJOR 0, MINOR 7. Done: the decision row's Replaces column. Recorded, no text change: kanon "Public repo" lacks "masked" (the hard rule wins; text C was approved as is); "own flows" for Power Automate is not named in the kit rule (kanon, schima); "only the modules the project names" while anax, kanon and schima name none in AGENTS.md (anax names PnP 1.12.0 in docs/engine.md "Limits"); overlaps with anax "PowerShell proof" and ion "Platform"; kanon's pointer to scripts/check_collect.py is gone (the check still runs); anax "Personal-data guard" names `profile: dod`.

Code review (Opus): run 1 MAJOR 3 (fixed: invisible characters in .check readers; this record; round skill STE), run 2 MAJOR 0, MINOR 2 (lane names: removed).


Runs after the takeover (the Administrator approved each text in question dialogs):
- Run 4 (header sentence, Lint line): MAJOR 1 (Lint line approval: it is in the approved takeover table), MINOR 3 (recorded).
- Run 5 (own DoD365 items, named modules): MAJOR 1 (the closed list banned built-in .NET and Windows Runtime classes). Fixed by the approved text.
- Run 6 (final text, grep of every module, COM object, assembly and WinRT type in the 4 repos): MAJOR 0, MINOR 3 (the example placement in "No reconnaissance"; the plan bullets edited in place; kanon "Platform" names only standard connectors). Recorded, no text change.

rule-conflict-check: e2583e1b684b
