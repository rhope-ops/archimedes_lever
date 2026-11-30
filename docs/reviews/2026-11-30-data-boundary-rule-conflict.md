# Rule conflict check: Data boundary hard rule and Decisions dedupe (2026-11-30)

Changed lines (`bloat_check.py --rules`): AGENTS.md "Hard rules" "Data boundary" (new; exact text approved by the Administrator, with GenAI.mil, the site-path sentence and the e-mail sentence approved during the run); "Decisions" (one clause for the Administrator).

Reviewers: 3 fresh `reviewer` subagents on Opus (the author's tier), each given the changed lines, AGENTS.md, docs/DECISIONS.md and the four projects' Project rules.

- Run 1: MAJOR 2 (ion and kanon "Public repo" named `<site>` as the only placeholder; the results e-mail sender line would enter a chat). Fixed: the project lines point to the kit rule; the Administrator approved the sentence "An agent that reads such an e-mail uses only its body and never repeats its sender or recipient lines."
- Run 2 (final text): MAJOR 0, MINOR 5. Done: the decision rows' Replaces column (kanon, anax); kanon ", masked" removed (not approved). Recorded, no text change: the Owner-line exception of "Secrets and personal data" against "never in a repo" (no live case: every DoD repo says "the Administrator"); ion "Masked output" is stricter than the kit exception (consistent); overlaps with the projects' "Public repo" lines and "Secrets and personal data".

Code review (Opus): MAJOR 1 fixed (the test-folder exemption now reads only the repo-relative path; 3 new self-tests); MINOR gaps listed in docs/CHANGELOG.md 19.0.0.

rule-conflict-check: 372ddfe6d394
