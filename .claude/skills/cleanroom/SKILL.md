---
name: cleanroom
description: Use when asked for a clean-room check of a module, or to find gaps in a module whose tests are thin, by rebuilding it from a frozen spec and comparing outputs. Read-only; the output is a report.
---

# Clean-room check

Several agents rebuild one module from a frozen behavior spec, without its code. A script runs the old module and each rebuild on the same inputs. Each difference is a candidate gap in the old code, in its tests or in a rebuild. Records of the two trials that proved the method: `docs/reviews/2026-12-01-cleanroom-trial/` and `docs/reviews/2026-12-01-cleanroom-trial-2/`.

## When it pays

- Pick a module that is small (under about 300 lines), pure (text in, text out; no network, no live data) and important (masking, parsing, checks).
- Pick it for thin tests: only hand-written examples, with no random or property tests. Trial 1 (hand-written examples only) found a gap. Trial 2 (2,000 random lines already) found nothing.
- Before you start, tell the Administrator the module, the agent count and the expected time. Start several agents at once only as AGENTS.md "Agents" and the delegate skill allow.

## Steps

1. **Oracle.** Find the module's tests. Keep the behavior cases as the held-out test. Leave out cases that test internals or other functions. Run the held-out test on the old code: it must pass in full.
2. **Spec.** One agent writes a behavior spec from the function source only (no tests): rules, order, edge cases, known limits, the signature and the platform limits (for a gov repo: "Gov platform"). No code and no patterns in the spec. Check each example in the spec against the old code. Freeze the spec and record its sha256. Copy into the spec every time, size and speed limit that the module's tests check (for example "under 5 s on a 200 KB run"), because a build that is correct but slow fails the held-out test.
3. **Build.** 3 agents each build from the spec only, each with a different design angle. The brief forbids reading the repo, the held-out test, the other builds and the web. 1 more agent writes inputs only (no expected outputs) from the spec, with invented data only.
4. **Compare by script, not by agent.** First load each build inside the real module, in the way the held-out test loads it, and run the held-out test on it. A build that passes alone can still break inside the module. Run the old code against itself first: 0 differences, or the comparison is broken. Then run each build on every input, and the held-out test on each build. Check that every result file has one row for each input.
5. **Clean-room check.** Pick 3–4 distinctive pieces of the old code. Each must match the old code and no build. Search the builders' tool calls in the transcripts for the held-out paths, the repo and web tools. Report the clean room as "by instruction, then checked", never as enforced.
6. **Sort each difference** into one of these groups:
   - the old code leaks or is wrong;
   - a build leaks or is wrong;
   - only the label or format differs;
   - a build does more than the contract.
   Reproduce each "old code" item by hand before you report it, and check if real input can reach it. A build that differs from a known limit breaks the contract; it is not a fix.
7. **Report.** For each difference: the input, the old and new output, the group and whether real input can reach it. Also: the counts, the limits (platform not tested, all builds share one spec) and the choice "keep the old code unchanged". A finding becomes a change only through its own pull request in the module's repo.

## Records

- Save the spec, the inputs and the differences in `docs/reviews/YYYY-MM-DD-cleanroom-<module>/`. Rebuild code stays out of the repo, because it is not held to the code standard. Save it where the Administrator names.
- Drop an input that the content check blocks, and name it in the record. Never rebuild the string.
