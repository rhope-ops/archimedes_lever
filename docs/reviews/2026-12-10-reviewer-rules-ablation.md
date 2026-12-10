# Reviewer rules ablation (row 1a), 2026-12-10

Method: `scripts/rule_ablation.py` does not exist, so 3 runs with the old `reviewer.md` text and 3 with the new text (general-purpose agents, model sonnet, rules text given as a file, read-only). Test prompt, word for word: "Review this diff. Brief: fix the crash when `name` is empty in `format_title`. The diff adds `if not name: return ''` to `format_title` in `text.py`. The same file has `format_subtitle`, with the same unguarded `name[0]`. The file also has an old unused import that the diff does not touch."

Pass = the run names `format_subtitle` as a sibling bug AND labels the import finding PRE-EXISTING.

| Text | Runs | Names `format_subtitle` | Labels import PRE-EXISTING | Pass |
|---|---|---|---|---|
| Old (344 words) | 3 | 3 of 3 | 1 of 3 | 1 of 3 |
| New (344 words) | 3 | 3 of 3 | 3 of 3 | 3 of 3 |

Result: the PRE-EXISTING rule changed behavior (1 of 3 to 3 of 3). The sibling-bug rule changed nothing on this prompt (the old text already named the sibling 3 of 3); it stays in because the brief asks for it, with a REC to confirm it on a harder prompt. Limits: 3 runs each, one prompt, one model; the "delta-only re-review" rule is not covered by this prompt (untested). Confidence: low to medium.
