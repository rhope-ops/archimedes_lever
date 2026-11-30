# Plan: fleet standardization (2026-11-30)

Items chosen by the Administrator on 2026-11-30 (question dialog: all 9). Plan and exact texts A-D approved by the Administrator on 2026-11-30 (~13:20 America/Chicago, question dialog "Approve all"). After approval, a restart or a compaction continues from the first open step without a new review.

Models and size: Opus lead and fresh Opus reviewers; 1 Sonnet worker (round skill); about 8 pull requests in 5 repos; about 6-8 hours. Coordinate with the "Fleet milestones" session before each project step (message it; it owns kanon PR #284).

## Steps

| # | Work | Repos | State |
|---|---|---|---|
| 1 | Kit hard rule "No reconnaissance" (text A); remove the project copies (anax, ion, kanon) | kit, then 4 syncs | open |
| 2 | Branch ruleset on schima and sofos, the same as ion "protect default" (the Administrator applies it: this host cannot write repo settings) | schima, sofos | open |
| 3 | Kit hard rule "Gov platform" (text B); remove or shorten the project copies (ion "Platform" and "Paste format", anax "Windows PowerShell 5.1" and "No code fetch at run time", kanon "No scripts in results") | kit, then 4 syncs | open |
| 4 | "Public repo" lines keep only the project's own items (texts C) | anax, ion, kanon | open |
| 5 | Central log: one text in every DoD repo (text D) | 4 projects (kit keeps its own) | open |
| 6 | `.check` preset: one line `preset: dod` supplies `profile: dod`, `dod-security: on`, `nipr-safe: on` and the host line `usaf.dps.mil`; the project lines that repeat it go | kit check scripts, then 4 projects | open |
| 7 | Code standard add-on files: one name, `docs/code-standard-project.md`, linked from the project's Code standard rule | anax, ion, kanon | open |
| 8 | Kit skill `round`: intake e-mail (body only, masked values), results to the repo, trash after intake, bundle revision raise, fresh-reader test; kanon's skill becomes its PROJECT.md add-on | kit, then 4 syncs | open |
| 9 | SECURITY.md: one kit template (the long STE form) plus a project "Scope" section | 4 projects | open |

The syncs of steps 1, 3, 6 and 8 go as one kit release (20.0.0) and one pull request per project; steps 4, 5, 7 and 9 ride in the same project pull requests.

## Texts for approval

A. Kit "Hard rules":

- **No reconnaissance.** In a repo with `dod-security: on` or `nipr-safe: on` in `.check`, no tool or agent does anything that is, or could be taken as, network reconnaissance: no host finding or pinging, no port checks, no probing of network or logical boundaries, and no listing of tenant sites, teams or users outside the sites, teams or folders the person selects. A tool reaches only fixed hosts, the sites, teams or folders the person selects, and the person's own items in DoD365 apps through standard connectors or the COM objects that "Gov platform" names (for example, their own Power Automate flows); it may list local and already-mapped drives as unchecked choices and reads nothing until the person checks one and confirms. Any doubt: ask the Administrator first.

B. Kit "Hard rules":

- **Gov platform.** In a repo with `dod-security: on` or `nipr-safe: on` in `.check`, code for a gov device runs on Windows PowerShell 5.1 (cloud tests may also use 7) with only PnP.PowerShell 1.12.0, the project's own modules, the COM objects Word.Application, Outlook.Application, WScript.Shell and Scripting.Dictionary, and the .NET Framework and Windows Runtime classes built into Windows; each paste reaches the device as a .txt file opened by a raw link, never by a link to a .ps1 file and never only as a code block in a page; it never downloads code at run time; and a round never collects or sends a script file.

C. "Public repo" (project rules):

- ion: "- Public repo (2026-11-20): never commit a wing's name or location (the rest: the kit rule \"Data boundary\")."
- kanon: "- Public repo (2026-11-11): never commit the wing's name or location or seal files; gov-network test details go in the round results e-mail only (the rest: the kit rule \"Data boundary\")."
- anax: "- Public repo (the Administrator, 2026-11-14): no DoD ID hash goes in this repo; help text names the Teams channel only, with no link or address (the rest: the kit rule \"Data boundary\")."

D. Central log (each DoD project, in place of its current line):

- **Central log.** The private central log `log/LOG.md` in rhope-ops/logs, Project column `<short name>`; the old log is a read-only archive (the Administrator, 2026-11-30).

## Ruleset for step 2 (the Administrator)

ion "protect default": target the default branch; block deletion and force pushes; require a pull request (0 approvals); require the status check `checks`.

## Changes approved during the run (the Administrator, 2026-11-30)

- Text A ends "...and no listing of tenant sites, teams or users outside the sites, teams or folders the person selects." (Ion reads the access entries of a selected site).
- Text B: "...runs on Windows PowerShell 5.1 (cloud tests may also use 7) with only PnP.PowerShell 1.12.0, the project's own modules, the COM objects Word.Application, Outlook.Application, WScript.Shell and Scripting.Dictionary, and the .NET Framework and Windows Runtime classes built into Windows; each paste reaches the device as a .txt file opened by a raw link, never by a link to a .ps1 file and never only as a code block in a page; ..."
- kanon, anax and schima get a results e-mail trash line like ion's "Results e-mail".
- Text A: "A tool reaches only fixed hosts, the sites, teams or folders the person selects, and the person's own items in DoD365 apps through standard connectors or the COM objects that "Gov platform" names (for example, their own Power Automate flows);". Text B names the modules: "with only PnP.PowerShell 1.12.0, the project's own modules, the COM objects Word.Application, Outlook.Application, WScript.Shell and Scripting.Dictionary, and the .NET Framework and Windows Runtime classes built into Windows;". Kit header sentence and kit Lint line (takeover of the "Repo MD health" session).
