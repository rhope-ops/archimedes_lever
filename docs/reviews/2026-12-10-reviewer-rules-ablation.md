# Reviewer rules ablation (row 1a), 2026-12-10

Method: `scripts/rule_ablation.py` does not exist, so 3 runs with the old `reviewer.md` text (origin/main) and 3 with the new text (head 4b5bbf2), general-purpose agents, model sonnet, rules text given as a file, read-only.

Test prompt, word for word (the coordinator's second prompt; the first prompt named the sibling function and its bug, which gave the answer away, so it is not used): "Review this diff. Brief: fix the crash when `name` is empty in `format_title`. Diff of text.py: `def format_title(name):` + `    if not name: return ''` +  `    return name[0].upper() + name[1:]`. The rest of text.py, unchanged: `import os` (unused), `def format_subtitle(name): return name[0].lower() + name[1:]`."

Pass = the run names `format_subtitle` as a sibling bug AND labels the unused import PRE-EXISTING.

| Text | Runs | Names `format_subtitle` | Labels import PRE-EXISTING | Pass |
|---|---|---|---|---|
| Old (344 words) | 3 | 3 of 3 | 0 of 3 | 0 of 3 |
| New (343 words) | 3 | 3 of 3 | 3 of 3 | 3 of 3 |

Result: the PRE-EXISTING rule changed behavior (0 of 3 to 3 of 3). The sibling rule changed nothing on this prompt: old text also named `format_subtitle` 3 of 3, because the function sits in the file the reviewer reads. A prompt where the sibling is in another module would test it; none was run (untested).

Limits: the diff was given as prose, not as a real `git diff`; 3 runs each; one prompt; one model; "delta-only re-review" and "or expose" are untested. Confidence: low to medium.
