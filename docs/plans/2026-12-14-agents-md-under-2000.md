# Proposal: kit AGENTS.md text under 2,000 tokens (2026-12-14)

Asked by the Administrator, 2026-12-14. Lane B (rule text): nothing changes until the Administrator approves this exact text.
Size (bytes/4, the check.sh method): before 2,339 tokens, after 1,998 tokens (limit 2,000).

Method: same rules, fewer words. Only permissions move out, to a new `docs/rules/allowed.md` with the same force;
every restriction stays in AGENTS.md, so an agent that does not open the file is stricter, never looser.

## Changed items (before, then after)

### Change 1

Before:
```
   Local/mapped drives may list unchecked; read nothing until confirmed. Any doubt: ask the Administrator first.
   - **Hosts:** gov-device code sends no request to a host outside DoD365 (no GitHub, no public web). Only exception: the app's own local window on 127.0.0.1. A check may send one request to the site or Power Automate address the person typed or saved, show pass/fail on screen, and not retry.
   - **Own session:** a script may read its own session (language mode, execution policy, its own process, whether Word or Outlook is open) to decide what to do. It shows the result on screen only and never writes it to a file, log, list or e-mail.
   - **Groups and flows:** an app sees only its own groups on the site the person selects. Nomos may also list every group of that site and its members, on screen, for the site owner. No app saves or sends member lists, or looks past the selected site. Flows: an app lists only the flows the person owns or co-owns, never with `-AsAdmin`. A flow that someone else owns is reached by co-ownership: the app shows the owner, and the owner adds the person.
```
After:
```
   Local/mapped drives may list unchecked; read nothing until confirmed. Any doubt: ask the Administrator.
   - **Hosts:** gov-device code sends no request outside DoD365 (no GitHub, no public web), except the app's own window on 127.0.0.1. A check may send one request, no retry, to the site or Power Automate address the person typed or saved; pass/fail on screen only.
   - **Groups and flows:** an app sees only its own groups on the selected site, saves or sends no member lists, never looks past that site, and lists only flows the person owns or co-owns, never `-AsAdmin`.
   Allowed reads (own session, Nomos, flow co-owners): `docs/rules/allowed.md`.
```

### Change 2

Before:
```
3. **Secrets and personal data.** Never commit, log or send secrets/credentials (tokens, keys, passwords, cookies, signed URLs, tokens in URLs) or personal data (real names, e-mails, phones, addresses, IDs, job details). Exception: an app may keep its Power Automate trigger URL in its config file on the device and show it masked on screen; never commit, log or send it. Use roles and invented data; commit with a GitHub noreply address. On leak: stop, tell the Administrator, rotate. Enforced: content check.
4. **Data boundary.** Gov data (files, names, list items, posts, e-mails, IDs, unit names, site/tenant URLs, network details, gov screenshots/errors, metadata) stays in DoD365 and GenAI.mil—never in repos, chats, tests, logs, issues, or outside AI/search tools. Office symbols and office names are public organization data; they may appear in code, data files, tests and chats. Use invented data (`<site>`, `example`). Exception: the tenant host `usaf.dps.mil` and the Teams prefix `https://dod.teams.microsoft.us/` may appear in code and examples; site names, team IDs and channel IDs are always invented. Examples use `https://usaf.dps.mil/sites/<site>` (`example` in tests); no other invented host. Public .mil page addresses may appear as links in docs and on-screen help; code never requests them. Round results leave as counts and pass/fail only. Exception: e-mails the Administrator sends to themselves, body and attachments (round reports, logs), are read to fix the apps; never repeat sender/recipient or commit their content.
```
After:
```
3. **Secrets and personal data.** Never commit, log or send secrets/credentials (tokens, keys, passwords, cookies, signed URLs, tokens in URLs) or personal data (real names, e-mails, phones, addresses, IDs, job details). Exception: an app's Power Automate trigger URL may stay in its device config file, shown masked on screen only. Use roles and invented data; commit with a GitHub noreply address. On leak: stop, tell the Administrator, rotate. Enforced: content check.
4. **Data boundary.** Gov data (files, names, list items, posts, e-mails, IDs, unit names, site/tenant URLs, network details, gov screenshots/errors, metadata) stays in DoD365 and GenAI.mil—never in repos, chats, tests, logs, issues, or outside AI/search tools. Office symbols/names are public. Invented data: examples use `https://usaf.dps.mil/sites/<site>` (`example` in tests); the host `usaf.dps.mil` and prefix `https://dod.teams.microsoft.us/` may appear, site names and team/channel IDs are always invented, no other invented host. Public .mil links may appear in docs and on-screen help; code never requests them. Round results leave as counts and pass/fail only. Allowed reads of round e-mails: `docs/rules/allowed.md`.
```

### Change 3

Before:
```
6. **Gov platform.** Gov-device code targets Windows PowerShell 5.1 using only `PnP.PowerShell 1.12.0`, project modules, built-in .NET/WinRT, and COM `Word.Application`, `Outlook.Application`, `WScript.Shell`, `Scripting.Dictionary`. Pastes deliver as `.txt` raw links; code never downloads code at run time (exceptions: an installed app may read a version file from a configured NIPR Teams/SharePoint channel over PnP and show "Update available", then the person pastes the new `.txt` and Anax updates in place; a user-confirmed install of a PnP.PowerShell.1.12.0.nupkg at a NIPR file-share path the Administrator sets at the top of the script, checked against the official PSGallery hash and extracted to the user Modules folder; no other network or internet call).
```
After:
```
6. **Gov platform.** Gov-device code targets Windows PowerShell 5.1 using only `PnP.PowerShell 1.12.0`, project modules, built-in .NET/WinRT, and COM `Word.Application`, `Outlook.Application`, `WScript.Shell`, `Scripting.Dictionary`. Pastes deliver as `.txt` raw links; code never downloads code at run time and makes no other network call, except the update and PnP install paths in `docs/rules/allowed.md`.
```

### Change 4

Before:
```
8. **Guards stay intact.** Edit rule/guard files (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `docs/rules/`, `scripts/git-hooks/`, hook scripts and the scripts they run (e.g. `scripts/nipr_guard.py`, the content check), `.github/workflows/`, `.check`, `.fleet-guard.json`) only on the Administrator's request, or to fix or tighten them (Lane A; the fresh review confirms it weakens no guard and widens no access). A fix that lets a check pass more inputs (narrower pattern, new allow or skip, higher limit) or adds a host, permission, secret or token scope is a weaker guard or wider access. Edits to the lane and review rules (AGENTS.md Defaults 3 and 11, deliver "Merge lanes" and "Small change", kit-update step 8, `.claude/agents/reviewer.md`) stay Lane B. Never weaken a guard, add exemptions, or skip tests.
```
After:
```
8. **Guards stay intact.** Edit rule/guard files (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `docs/rules/`, `scripts/git-hooks/`, hook scripts and what they run (e.g. `scripts/nipr_guard.py`, the content check), `.github/workflows/`, `.check`, `.fleet-guard.json`) only on the Administrator's request, or to fix or tighten them (Lane A; the fresh review confirms no guard is weaker and no access wider). Passing more inputs (narrower pattern, new allow or skip, higher limit) or adding a host, permission, secret or token scope is weaker/wider. Edits to the lane and review rules (AGENTS.md Defaults 3 and 11, deliver "Merge lanes" and "Small change", kit-update step 8, `.claude/agents/reviewer.md`) stay Lane B. Never weaken a guard, add exemptions, or skip tests.
```

### Change 5

Before:
```
1. **Act.** Run `scripts/session_checkin.sh`; read handoff. Make reversible choices (1-line note); ask only on hard rules (2–3 options, REC first). Never ask before reversible work you hold a REC for: do it, then report it in one line (rule 9 asks still apply). Put every Lane B ask in one list at the end of the turn.
2. **Fleet-first reuse.** Prefer platform tools, existing code, or deletion. Check `docs/standards/fleet-modules.md`; pass `check_fleet_reuse.py`. Before new code, search anax and schima for it.
```
After:
```
1. **Act.** Run `scripts/session_checkin.sh`; read handoff. Do reversible work you hold a REC for, then report it in one line; ask only on hard rules (2–3 options, REC first; rule 9 asks still apply). List every Lane B ask once, at the end of the turn.
2. **Fleet-first reuse.** Prefer platform tools, existing code (search anax and schima first, `docs/standards/fleet-modules.md`), or deletion; pass `check_fleet_reuse.py`.
```

### Change 6

Before:
```
8. **Claim first.** Check open PRs and `claude/*` / `antigravity/*` branches first; skip covered topics.
   - **One writer per repo.** Run `scripts/writer_check.sh` first. Claim with a draft PR before writing, push within 15 min, never hold work only in a VM.
```
After:
```
8. **Claim first.** Check open PRs and `claude/*` / `antigravity/*` branches first; skip covered topics. One writer per repo: run `scripts/writer_check.sh`, claim with a draft PR before writing, push within 15 min, never hold work only in a VM.
```

### Change 7

Before:
```
10. **App UI & Teams cards.** Follow `docs/standards/app-ui-standard.md` and the `app-ui` skill; pass `anax_stub.py ui` and `build_teams_card.py --check`. Follow `docs/standards/app-layout-rules.md` for screen layout; a screen has one primary button.
```
After:
```
10. **App UI & Teams cards.** Follow `docs/standards/app-ui-standard.md`, `docs/standards/app-layout-rules.md` and the `app-ui` skill; pass `anax_stub.py ui` and `build_teams_card.py --check`; one primary button per screen.
```

### Change 8

Before:
```
12. **Kit files.** The kit owns this file outside Commands and Project rules, and `.check.lock`. Skill overrides: `.claude/skills/<name>/PROJECT.md`. Steps: `.claude/skills/kit-update/SKILL.md`.
```
After:
```
12. **Kit files.** The kit owns `.check.lock` and this file outside Commands and Project rules. Overrides: `.claude/skills/<name>/PROJECT.md`; steps: `kit-update`.
```

## New file docs/rules/allowed.md

```
# Allowed exceptions to hard rules 2 and 6

Part of AGENTS.md; same force as the rules. Each item permits; nothing here forbids more or less than AGENTS.md.

- Hard rule 2, own session: a script may read its own session (language mode, execution policy, own process, Word/Outlook open) to decide what to do; on screen only, never to a file, log, list or e-mail.
- Hard rule 2, groups: Nomos may also list that site's groups and members on screen for the site owner.
- Hard rule 2, flows: for another owner's flow the app shows the owner, who adds the person as co-owner.
- Hard rule 6: an installed app may read a version file from a configured NIPR Teams/SharePoint channel over PnP and show "Update available" (the person pastes the new `.txt`; Anax updates in place); and a user-confirmed install of PnP.PowerShell.1.12.0.nupkg from the NIPR share path set at the top of the script, checked against the PSGallery hash, into the user Modules folder.
- Hard rule 4: e-mails the Administrator sends to themselves, body and attachments (round reports, logs), are read to fix the apps; never repeat sender/recipient or commit their content.
```
