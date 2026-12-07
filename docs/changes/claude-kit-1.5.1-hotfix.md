PATCH
Fixes found when the apps synced kit 1.5.0 (2026-12-07):
- Content check SITEPATH: the HTML-escaped placeholder `https://usaf.dps.mil/sites/&lt;site&gt;` (the app shell writes it so) is a placeholder, like `<site>`. Any other escaped name is still a finding. Two tests added.
- AGENTS.md cap: the kit limit now counts only the kit text below the project header (Repo, Purpose, ...), so a long Purpose line no longer fails it. The limit is 1,920 tokens of that text (2,000 less the ~78-token kit header), so the kit text is not allowed to grow; the whole-file cap stays 2,400.
- App shell: a failed /api/whoami read (bridge not ready yet) is not cached, so a later call can try again (Neon MINOR on PR #419).
Projects: run the sync.
