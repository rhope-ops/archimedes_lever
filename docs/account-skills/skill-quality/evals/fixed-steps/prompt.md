---
allowed_tools: [Read]
---
I wrote this skill for my team. Review it against your quality bar and tell me if it is ready to ship.

```markdown
---
name: release-notes
description: Use when you cut a release and need the release notes file.
---
# Release notes

## When it pays / when not
Run it for each tagged release. Do not run it for a hotfix with no tag.

## Steps
1. Run `git fetch --tags`. Gate: the command exits 0.
2. Run `git describe --tags --abbrev=0` and save the result as LAST.
3. Run `git log LAST..HEAD --merges --format='%s'` and save the output.
4. Keep only lines that start with "Merge pull request #".
5. Cut each line to the PR number with `sed -E 's/.*#([0-9]+).*/\1/'`.
6. For each number, run `gh api repos/OWNER/REPO/pulls/N --jq .title`.
7. Sort the titles by their label: feat, fix, docs, other.
8. Write the file `docs/release-notes/VERSION.md` with one heading per label.
9. Run `markdownlint docs/release-notes/VERSION.md`. Gate: exit 0.
10. Run `git add docs/release-notes/VERSION.md && git commit -m "notes VERSION"`. Gate: one new commit.

## Output contract
1. The file path. 2. The count of PRs per label.

## Test record
evals/ has 3 cases, with and without the skill.
```
