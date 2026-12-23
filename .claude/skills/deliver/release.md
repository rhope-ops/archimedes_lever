# Kit releases (kit repo only)

Read with `.claude/skills/deliver/SKILL.md` when you change the kit itself: a change note, or a release.

## Change notes (the Administrator, 2026-12-01)

A kit pull request that is not a release does not change `KIT_VERSION` or `docs/CHANGELOG.md` (two sessions in parallel then pick the same number). It adds one file, `docs/changes/<branch>.md`: line 1 is `MAJOR`, `MINOR` or `PATCH`; the next lines say what changed and what a project must do.

## Release (the Administrator, 2026-11-30; tag on merge and minor pin, 2026-12-10)

A release tag makes a kit version that the token-log hook installs in every session, so it goes only on tested code. Apps pin the minor tag `vX.Y`; the patch tag `vX.Y.Z` is the exact tested record.

1. Release train: at most one kit release a week; a second one in the same week only when the Administrator asks for it in their own message. Apps sync to the kit only at a release; no app session syncs to unreleased kit work. For the extra release, the fleet test record gets `"extra_release"`: the Administrator's own words and their time; `scripts/release_guard.py --tag` refuses a tag less than 7 days after the last one without it. Exception (the Administrator, 2026-12-16): a PATCH release for a CI or guard fix can ship on any day with no `"extra_release"`. Its version is X.Y.(Z+1) of the highest lower tag vX.Y.Z. Line 1 of each of its change notes is `PATCH`. It changes only existing CI and guard files (the list `CI_FIX_FILES` and the workflows other than `release.yml`, in `scripts/release_guard.py`; it adds none) and release records. The release guard and `release.yml` are never in it. The release guard proves this from git. The fleet test record is still required. A MINOR or MAJOR release keeps the 7-day pace. Everything merged on `main` before the cut rides it; never add a version for work that missed it, and never make a kit release for an engine-only change (engine changes ship as `engine-v*` tags in anax). Make a release only when the Administrator asks for one or a standing request covers it (the Administrator, 2026-12-01; weekly standing request, 2026-12-03).
2. In one pull request: collect every note in `docs/changes/` into one `docs/CHANGELOG.md` row, set `KIT_VERSION` to the next version at the highest level of the notes (MINOR when kit rule text changed; MAJOR only when the Administrator asks for it, AGENTS.md Defaults 5), set `kit.config.json` `kit_tag` and the caller templates to the minor tag `v<MAJOR>.<MINOR>`, and delete the notes. Merge `main` into the branch, then run the fleet test on that pull request head with `scripts/fleet_test.sh <last release tag> HEAD <out dir>` (all lanes in parallel; an app passes when the candidate fails no check that the baseline passes): that head is `commit_tested`. Add the fleet-test record as the last commit, which changes only `docs/releases/`. If `main` moves before the merge, merge it again and test again: the release guard refuses a tagged commit whose files differ from `commit_tested` outside `docs/releases/`. Merge the pull request by its lane.
3. The merge runs `.github/workflows/release.yml` on `main`: its job `smoke` must pass first (scripts/release_smoke.py on Linux and Windows; a manual run with smoke_only runs it alone, for example before the merge); then it checks the fleet-test record (no skip), runs the full checks, makes the tag `v<version>` and its GitHub release, then points `v<MAJOR>.<MINOR>` at the commit of `v<version>`. Nobody pushes a tag by hand. Where the run fails, fix the cause, then run it again by hand on `main` (Actions, release, "Run workflow", tag `v<version>`): when `v<version>` exists already, the run makes no new release and only checks the record and sets the minor tag.
4. Only release.yml moves a tag, and only the minor tag. Never move, force or delete a patch tag: `scripts/git-hooks/pre-push` blocks a push that changes a tag on the remote; a wrong patch tag gets a new, higher version.
5. Sync the apps: `scripts/sync_fleet.sh v<version>` opens one sync pull request in each active app with auto-merge on (lane A, no fresh review: AGENTS.md Defaults 11). An app it reports as FAIL or draft gets a session.
6. Report the tag, its commit, where the minor tag points, and the sync pull requests.

## Plugin skills: one generic body, one kit section (the coordinator, 2026-12-14)

Six skills exist in two places: the kit (`.claude/skills/<name>/`) and the archimedes-skills plugin (`rhope-ops/archimedes_plugins`, `archimedes-skills/skills/<name>/`). The six: audit, cleanroom, data-change, delegate, handoff, instructions (`PLUGIN_SKILLS` in `scripts/sync_baseline.py`).

- The plugin holds the generic body. It names no kit script and no fleet rule.
- The kit copy is the plugin body plus one kit section at the end. The kit section holds only what a fleet repo needs: kit script names, fleet rules, the Administrator's decisions. Examples: delegate "## Fleet rules", handoff "## Fleet format".
- A sub-file (for example audit `full-audit.md`) has the same split in both places.
- Fleet repos keep the kit copies, because gov-device and Antigravity repos have no plugin. A repo whose lock says `"skills_mode": "plugin"` gets the six from the plugin and the other kit skills from the sync.

At each kit release:

1. For each of the six skills, compare the kit copy without its kit section with the plugin body (`diff`).
2. Copy each generic fix to the other place: a plugin fix into the kit body, a kit fix into the plugin body.
3. Keep fleet text in the kit section only. Move fleet text that you find in the body to the kit section.
4. Record the plugin commit that you compared against in the release notes.

`python3 scripts/plugin_skills.py --plugin <clone of archimedes_plugins>` shows what changed in each copy since the last compare; `--record` writes `docs/releases/plugin-skills.json` after steps 1 to 3. `release_guard.py --tag` refuses a release when a kit copy changed after that record.
