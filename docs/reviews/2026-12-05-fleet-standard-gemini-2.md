# Fleet standard review, pass 2: Gemini (Neon)

Source: Gemini API, model `gemini-4-neon`, thinking level `MEDIUM`, 2026-12-05. Input: docs/plans/2026-12-05-fleet-standard-text.md (T1-T7, branch head d18b19f), docs/reviews/2026-12-05-fleet-standard-merged.md, AGENTS.md. Tokens: 8,765 in, 9,728 thinking, 6,170 out. Saved as returned; not yet verified.

Date: 2026-12-05. Inputs: `docs/plans/2026-12-05-fleet-standard-text.md` (T1-T7), `docs/reviews/2026-12-05-fleet-standard-merged.md` (D1-D5), `AGENTS.md`.

## 1. Lost protection

This table checks `docs/plans/2026-12-05-fleet-standard-text.md` (T6) row by row against `AGENTS.md` ("Hard rules" and "Defaults").

| Current rule (`AGENTS.md`) | New home (T6) | Protection lost | Fix |
|---|---|---|---|
| Hard: Git history | T1 rule 1 | Partial. Drops "never push directly to the default branch", narrows force-push ban to branches another session pushed, and drops "discard". Admin bypass exists in ion, archon and schima. | Restore "never push directly to the default branch", "never force-push or rewrite any pushed branch", and "discard" in T1 rule 1. |
| Hard: Secrets and personal data | T1 rule 3 | Partial. Drops "Its word lists stay out of chat and out of the repo." Drops the `- Owner:` note. | Add "Keep content-check word lists out of chat and out of the repo" to T1 rule 3. |
| Hard: Data boundary | T1 rule 4 | Partial. Matches only `dod-security: on`; drops `nipr-safe: on` and `preset: dod`. Drops "no tool writes it across the boundary." | Restore `nipr-safe: on` and preset scope, and restore the tool-write ban in T1 rule 4. |
| Hard: No reconnaissance | T1 rule 2 | Partial. Matches only `dod-security: on`; drops `nipr-safe: on` and `preset: dod`. | Restore `nipr-safe: on` and preset scope in T1 rule 2 (or in the T1 opening). |
| Hard: NIPR code safety | T1 rule 5 | Partial. Matches only `dod-security: on`; drops `nipr-safe: on` and `preset: dod`. | Restore `nipr-safe: on` and preset scope in T1 rule 5. |
| Hard: Gov platform | T1 rule 6 | Partial. Drops `nipr-safe: on` / preset scope, drops "never by a link to a .ps1 file and never only as a code block in a page", and drops "a round never collects or sends a script file." | Restore both bans and the preset scope in T1 rule 6. |
| Hard: Untrusted input | T1 rule 7 | Partial. Drops "dependencies" as untrusted input and drops "add a dependency" from the stop triggers. | Add "dependencies" and "add a dependency" to T1 rule 7. |
| Hard: Guards and checks | T1 rule 8 | Partial. Drops "repin an approval or edit a generated report" from the bypass ban. | Add "repin an approval, or edit a generated report" to T1 rule 8. |
| Hard: Approval, True reports | T1 rule 9 | Partial. Drops "a recommendation is not approval", drops the rule that project rules may add (never remove) a Lane B case, and drops "Keep these apart: done, published and verified; self-review and independent review; a fact and an assumption." | Restore all three sentences in T1 rule 9. |
| Hard: Rule text | T1 opening line | Partial. Drops project hard rules marked `(cannot be changed)`, drops the list of non-approvals (comment, question, complaint, unclear answer, review finding, agent recommendation), and drops full-text PR notice for defaults. | Add one sentence to T1 opening: state that project rules marked `(cannot be changed)` are hard rules and that comments, questions, complaints, review findings and recommendations are not approval. |
| Hard: Instructions people follow | T2 default 4 + `check_instructions.py` | Partial. Demotion from Hard rule to Default allows deviation without approval. Drops the fresh-reader test before release. | Keep the fresh-reader test in the release skill, or keep this rule in T1 if strict STE is mandatory. |
| Hard: Role titles | T2 default 8 | Partial. Drops the exception for regulation quotes and live internal names (SharePoint or schema names). Agents can break schema names. | Add "(except in a direct quote of a regulation or a live internal schema name)" to T2 default 8. |
| Default: Start of session, Decisions | T2 default 1 | Partial. Drops checking and logging in `docs/DECISIONS.md` and drops "treat speed/waste complaints as fixes to work, not rules/guards." | Add "Check `docs/DECISIONS.md` before changing an approved choice" to T2 default 1. |
| Default: Delivery, Fresh review | T2 default 3 | Yes. Drops self-review, unfixed MAJOR findings, and unrequested rule/guard edits from Lane B. Drops re-review of fixes/conflicts and diff-plus-brief isolation. | Add "self-review, an unfixed MAJOR finding, or an unrequested rule/guard edit" to Lane B in T2 default 3. Keep fresh-review steps in `.claude/skills/deliver/SKILL.md`. |
| Default: Checks | Pre-push hook + ruleset | Partial. Drops "Edit generated files via source" (hooks do not enforce this in every repo; verify). | Move "Edit generated files via source" into T2 default 2 or the `deliver` skill. |
| Default: Verification | T1 rule 9 | Partial. Drops pointers to `verify` and `data-change` skills and the "verified" bar. | Add "Run the Commands checks before you report 'verified'" to T1 rule 9 or the `deliver` skill. |
| Default: Handoff | T2 default 7 + handoff skill | No. Paths and 40-line cap stay in T2 default 7; procedure stays in the handoff skill. | None. |
| Default: One home, Access (deps) | T2 default 2 | Yes. Completely loses dependency reporting (name, version, registry), host-secret-store rule (no credentials in workspace), and "leave account settings untouched." | Add credential-storage ban to T1 rule 3. Add "Report new dependency name, version and registry; leave account settings untouched" to T2 default 2. |
| Default: Round email cleanup | T2 default 6 | No. Standing approval and cleanup remain intact. | Optional: keep "and remaining (0 expected)" in T2 default 6. |
| Default: Kit files, Administrator changes | kit-update skill; T1 rule 8 | Partial. Drops the duty to state what protection is removed before weakening a guard at the Administrator's request. | Add "Before you weaken a guard at the Administrator's request, state the protection it removes" to T1 rule 8. |
| Default: Reporting, Assumptions | Account preferences | Partial. Gemini, subagents and CI agents do not read Claude account preferences. | Keep one line in T2 default 1: "State low-confidence assumptions before 3+ step work and ask first." |
| Default: Project log | "Central log" project rule | No (for kit). Verify that each fleet app repo keeps its own log project rule. | Verify fleet repo `AGENTS.md` files during fleet sync. |
| Default: Agents, Delegation, Unattended work | delegate skill | Partial. An agent can miss "Unattended work" if it does not open the `delegate` skill. | Add one trigger line in T2 default 1: "For delegation or unattended work, load the `delegate` skill." |
| Default: Work claim | Deleted | Yes. Claude and Gemini can edit the same topic at the same time and create conflicts. | Have `scripts/session_checkin.sh` print open PRs and `claude/*` or `antigravity/*` branches at session start. |
| Default: Batch delivery, Lean instructions, Caps and audit, Skills | Deleted (D4) | Partial. Deleting "Skills" drops the rule to load matching skills and `PROJECT.md` in full before acting. Batch delivery, Lean instructions and Caps/audit are process details (D4 approved). | Add "Load matching skills and their `PROJECT.md` in full before you act" to T2 default 1. |

## 2. Hard rules

The 9 hard rules in `docs/plans/2026-12-05-fleet-standard-text.md` (T1) cover the right areas, but have concrete gaps in scope, reconnaissance, secrets, data boundary, and guardrails.

### Scope gap (T1 opening and rules 2, 4, 5, 6)
Rules 2, 4, 5 and 6 say `In a repo with dod-security: on`. Current `AGENTS.md` also covers `nipr-safe: on` and presets such as `preset: dod`. Define this once in the T1 opening.

**Exact replacement for T1 opening:**
> No task, plan or default relaxes these rules. When a request conflicts with one, name the rule and offer a way that keeps it. Only the Administrator changes a hard rule, by approving its exact text; project rules marked `(cannot be changed)` are also hard rules. A comment, question, complaint, unclear answer, review finding or agent recommendation is not approval. Below, "a DoD repo" means a repo with `dod-security: on` or `nipr-safe: on` in `.check`, directly or through a preset such as `preset: dod`.

### Gaps in Rule 2 (No reconnaissance)
1. **Local file, registry and environment discovery:** Rule 2 allows listing local and mapped drives as unchecked choices, but does not ban recursive drive scans, registry enumeration, or dumping environment variables (`Env:`, `USERDNSDOMAIN`, `LOGONSERVER`), which look like host reconnaissance to endpoint security tools.
2. **Tenant metadata:** Rule 2 lists users, groups, devices, sites, teams and mailboxes, but omits Graph/Entra tenant metadata (`/organization`, `/domains`, `/applications`, `/servicePrincipals`, `/policies`, `/auditLogs`).
3. **Host posture exception:** Repeat that the single on-screen prerequisite check never logs, saves or sends the result.

**Exact additions to T1 rule 2 (replace the intro, Directory, Tenant and Host posture bullets):**
> 2. **No reconnaissance.** In a DoD repo, no tool, script, flow or agent does anything that is, or can look like, reconnaissance. A tool reaches only fixed hosts that its code names, the sites, teams, lists or folders that the person selects, and the person's own items. Forbidden, with examples:
>    - **Directory and identity:** listing or searching users, groups, devices, roles, domains, trusts, applications, service principals, policies or audit logs in Active Directory, Entra ID or Microsoft Graph (`Get-AD*`, `nltest`, Graph `users`, `groups`, `devices`, `organization`, `servicePrincipals`), and looking up people other than through a picker that the person uses.
>    - **Host posture and local discovery:** collecting, logging, saving or sending security settings or host state: antivirus or Defender status, AppLocker or WDAC policy, execution policy, language mode, firewall rules, installed software, patches, running processes or services, event logs, logged-on users, local admins, certificates, proxy or TLS internals, registry trees, environment variable dumps (`Env:`), or recursive scans of local or mapped drives outside the folder the person selects. A check may test one prerequisite on screen, show only pass or fail, and never log, save or send the result.

### Gaps in Rule 3 (Secrets and personal data)
1. Drops the ban on putting content-check word lists in chat or the repo.
2. Drops the ban on storing credentials in the workspace (previously in `AGENTS.md` "Access").
3. Omits private keys, client secrets, connection strings, `.pfx`/`.pem` files, DoD IDs, account names, and local user profile paths (`C:\Users\<name>\`) that leak in stack traces.

**Exact replacement for T1 rule 3:**
> 3. **Secrets and personal data.** Never commit, save in a repo or workspace, log or send out secrets or credentials (tokens, API keys, private keys, client secrets, connection strings, passwords, cookies, `.pfx`/`.pem` files, signed URLs, tokens in URLs) or personal data (real names, account names, user profile paths, e-mail addresses, phone numbers, addresses, DoD IDs or other ID numbers, the Administrator's job details), in code, tests, commit messages, PR or issue text, screenshots or prompts to any outside service. Keep credentials in host secret stores only. Keep content-check word lists out of chat and out of the repo. Use roles and invented data. Commit with a GitHub noreply address. If a secret leaks: stop, tell the Administrator, and rotate it. Enforced: the content check.

### Gaps in Rule 4 (Data boundary)
1. Drops `nipr-safe: on` and `preset: dod` scope.
2. Drops the explicit ban on tools writing government data across the boundary.
3. Does not say what to do if the Administrator's masked e-mail accidentally contains an unmasked value, or forbid error strings/file names in round results.

**Exact replacement for T1 rule 4:**
> 4. **Data boundary.** In a DoD repo, government data stays in DoD365 and GenAI.mil. Government data includes: real files and their contents, file and folder names, list items, posts, e-mails, names, IDs, office symbols, unit names, site and tenant paths and URLs, network details, screenshots and error text copied from a gov device, and document metadata. It never goes into a repo, chat, test, log, issue, or any AI tool or web search outside GenAI.mil (Claude and Gemini included), and no tool or script writes or sends it across this boundary. Use invented data (`<site>` in text, `example` in code). Round results leave the device as counts and pass or fail only, with no file names, error text or host details. Exception: an e-mail that the Administrator sends to their own address with masked values; use only its body, never its sender or recipient lines, and if you see an unmasked value, stop and tell the Administrator without repeating it.

### Gaps in Rules 1, 6, 7, 8, 9 (exact fixes)
- **Rule 1:** Add `Never push directly to the default branch.` Change `a branch that another session or person pushed` to `any pushed branch`. Change `reset, clean or stash` to `reset, clean, stash or discard`.
- **Rule 6:** Change `In a repo with dod-security: on` to `In a DoD repo`. Add `never by a link to a .ps1 file and never only as a code block in a page` after `raw link`, and add `A round never collects or sends a script file.`
- **Rule 7:** Add `dependencies` after `comments`, and add `add a dependency` after `change the task`.
- **Rule 8:** Add `repin an approval, or edit a generated report` after `skip a test`. Add `Before you weaken a guard at the Administrator's request, state the protection it removes.`
- **Rule 9:** Add `Keep these apart: done, published and verified; self-review and independent review; a fact and an assumption. A recommendation is not approval. A project rule may add a Lane B case, never remove one.`

## 3. Header, license and ConstrainedLanguage (CLM) check text

### T3: Script and paste header (`docs/plans/2026-12-05-fleet-standard-text.md`, T3)
- **Soundness:** Good structure and fields. Three fixes are needed:
  1. Line 2 ("Use of this script implies it is within the scope of your official duties.") is passive and vague.
  2. Line 3 (`See LICENSE.`) points to a file that does not exist when a user runs a standalone `.txt` paste.
  3. Add `# Mode:` so reviewers and users know whether a script is `FullLanguage` or `ConstrainedLanguage` (`docs/reviews/2026-12-05-fleet-standard-merged.md`, item 9).
  4. Note (from memory; verify with the local security office): formal DoD Distribution Statements follow DoDI 5230.24. Confirm that this informal administrative notice meets local policy.

**Exact fix for T3 (lines 1-8):**
```powershell
# UNCLASSIFIED. Not for public release. For use on DoD systems by authorized users.
# Use this script only within your official duties.
# License: U.S. Government work (17 U.S.C. 105). Provided "as is", without warranty.
#
# File:        <name>
# Purpose:     <one line>
# Version:     <from VERSION>
# Mode:        <FullLanguage | ConstrainedLanguage>
```

### T4: LICENSE in private app repos (`docs/plans/2026-12-05-fleet-standard-text.md`, T4)
- **Soundness:** Sound direction (resolves the MIT conflict in `docs/reviews/2026-12-05-fleet-standard-merged.md`, D1). Two fixes are needed:
  1. Add a one-line carve-out for kit or third-party files so MIT-licensed kit scripts in the repo are not misstated as U.S. Government work.
  2. Note (from memory; verify with legal counsel): 17 U.S.C. 105 removes copyright only in the United States, and DoD IP counsel should review any custom notice text before fleet rollout.

**Exact fix for T4 (add at the bottom):**
```text
Third-party and kit files keep their own licenses.
```

### T5: ConstrainedLanguage check (`docs/plans/2026-12-05-fleet-standard-text.md`, T5)
- **Soundness: Not sound as written.** It has three concrete issues:
  1. **Control-flow bug in interactive pastes (from memory; verify in Windows PowerShell 5.1 console):** When a user pastes multi-line code into a PowerShell 5.1 prompt, `return` inside a top-level `if` exits only that block. PowerShell then runs the remaining pasted lines. Wrap the whole paste in `& { ... }` (or put the rest of the paste in `else { ... }`).
  2. **Check compatibility with `nipr_guard.py`:** T1 rule 2 bans host-posture checks of `LanguageMode` except one screen-only prerequisite check. `scripts/nipr_guard.py` (`NIPR-RECON`) must allow this exact pattern so pastes do not fail the guard.
  3. **Template hygiene and message accuracy:** Replace hardcoded `Teams Rhope-Ops` with `<support-channel>` in the kit template. Also, `-ne 'FullLanguage'` matches `RestrictedLanguage` and `NoLanguage` as well as `ConstrainedLanguage`; wording should say "restricted mode" or "Constrained Language mode".

**Exact fix for T5 (entire paste wrapped in `& { ... }`):**
```powershell
& {
    # Screen-only prerequisite check. Never logs, saves or sends the language mode.
    if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') {
        Write-Host 'This computer runs PowerShell in a restricted language mode.' -ForegroundColor Yellow
        Write-Host '<App> cannot run here. Tell the Administrator in <support-channel>.' -ForegroundColor Yellow
        return
    }
    # <rest of paste runs here>
}
```

## 3b. T7: CI minutes-cap fallback

Reference: `docs/plans/2026-12-05-fleet-standard-text.md` (T7).

### Is a self-posted status acceptable?
**Acceptable only for Lane A PRs under strict limits. Not acceptable for Lane B PRs.**

Three flaws exist in T7 as written:
1. **Unpinned ruleset context:** Because the ruleset requires `checks` with no app pinned, any agent or script with `statuses: write` can post `checks = success` on any commit at any time, even when Actions has minutes left.
2. **Base-branch `.check` bypass:** The pull-request Action reads `.check` from the base branch (`AGENTS.md`, "Guards and checks"). A local `scripts/check.sh` run reads `.check` from the PR branch, so a PR that edits `.check` or guard scripts can self-approve its own weakened check.
3. **`paths-ignore` trap (from memory; verify on GitHub):** On GitHub, when a workflow uses `paths-ignore` and is required by a branch ruleset, a docs-only PR skips the workflow and leaves the required `checks` status stuck in Pending forever. Use a path-filter job inside the workflow that still reports `checks = success` on docs-only PRs.

### Exact limit text for T7 (replace item 1 and item 3)
> 1. Use fewer minutes: a path-filter job inside the `checks` workflow skips heavy jobs on docs-only PRs while still reporting `checks` as success (do not use `paths-ignore` on a required workflow); a new push cancels the older run (`concurrency`); caches stay on.
> 3. **Limits:**
>    - **Lane A only.** Never use the local fallback on a Lane B PR or on any PR that edits `.check`, `.github/workflows/`, `scripts/git-hooks/`, `scripts/check.sh`, `scripts/nipr_guard.py`, `AGENTS.md`, `CLAUDE.md` or `.claude/`.
>    - **Verify billing failure first.** `scripts/deliver.py` checks the GitHub API for the PR head's workflow run and runs the fallback only when GitHub reports a billing or minutes-cap block (never for a normal CI failure, error or timeout).
>    - **Clean local state.** `scripts/deliver.py` aborts unless `git status --porcelain` is empty, `HEAD` equals the PR head SHA, and `.check` and `scripts/check.sh` match `origin/main`.
>    - **Audit trail.** Only `scripts/deliver.py` posts the `checks` status (never post it by hand). It sets the description to `local run (Actions minutes cap) <short-sha>`, adds the PR label `local-ci-fallback`, and posts a PR comment with the exact command, SHA and pass/fail summary.

## 4. Top 5 risks

1. **Silent CI bypass through unpinned `checks` status (T7).**
   - *Where:* `docs/plans/2026-12-05-fleet-standard-text.md` (T7).
   - *Risk:* Any script or agent with `statuses: write` can mark any PR green without CI, including PRs that weaken `.check` or guards on a dirty local tree.
   - *Mitigation:* Enforce the exact T7 limits in Section 3b (Lane A only, API check for billing block, clean tree matching `origin/main` `.check` and `check.sh`, and audit comment/label).

2. **Code merged with self-review, unfixed MAJOR findings, or unrequested guard edits (T2 default 3 + D4).**
   - *Where:* `docs/plans/2026-12-05-fleet-standard-text.md` (T2 default 3) and `docs/reviews/2026-12-05-fleet-standard-merged.md` (D4).
   - *Risk:* T2 default 3 drops self-review, unfixed MAJOR findings, and unrequested rule/guard changes from Lane B. D4 deletes `check_review_record.py` and its workflow, leaving no check that an independent review happened.
   - *Mitigation:* Add self-review, unfixed MAJOR findings, and unrequested rule/guard edits to Lane B in T2 default 3, and keep a 5-line check in `check.sh` or `deliver.py` that requires a `Review:` line on code PRs.

3. **DoD security rules miss repos using `nipr-safe: on` or `preset: dod` (T1 rules 2, 4, 5, 6).**
   - *Where:* `docs/plans/2026-12-05-fleet-standard-text.md` (T1 rules 2, 4, 5, 6) vs. `AGENTS.md` ("Hard rules").
   - *Risk:* Any repo that still uses `nipr-safe: on` or `preset: dod` in `.check` falls outside the literal rule text for reconnaissance, data boundary, NIPR safety and gov platform.
   - *Mitigation:* Define "a DoD repo" in the T1 opening to include `dod-security: on`, `nipr-safe: on`, and presets such as `preset: dod`.

4. **ConstrainedLanguage `return` fails to stop an interactive paste in PowerShell 5.1 (T5).**
   - *Where:* `docs/plans/2026-12-05-fleet-standard-text.md` (T5).
   - *Risk:* A top-level `return` inside `if (...)` exits only that block when pasted into a PS 5.1 console (from memory; verify), so the rest of the paste still runs and fails in ConstrainedLanguage mode.
   - *Mitigation:* Wrap the full paste in `& { ... }` as shown in Section 3, and verify on PowerShell 5.1 with `__PSLockdownPolicy`.

5. **Direct pushes to `main`, force-pushing own PR branches, and Claude/Gemini collisions (T1 rule 1 + T6 Work claim).**
   - *Where:* `docs/plans/2026-12-05-fleet-standard-text.md` (T1 rule 1, T6).
   - *Risk:* T1 rule 1 drops the direct-push ban on `main` while noting admin bypass in ion, archon and schima, and allows force-pushing an agent's own pushed branch. Deleting Work claim lets Claude and Gemini work on the same topic at once.
   - *Mitigation:* Restore the direct-push ban and the ban on force-pushing any pushed branch in T1 rule 1, and print open PRs and active agent branches in `scripts/session_checkin.sh`.

## 5. Verdict

Hold approval until you apply the exact wording fixes in Sections 1, 2, 3 and 3b.
The 9 hard rules, DoD header and Government work license are the right direction, but T2 default 3, T5, T7 and the `.check` preset scope leave real safety gaps.
Verify T5 in PowerShell 5.1, T7 path filtering on GitHub, and T3/T4 wording with local security and legal offices, then approve as one package.
