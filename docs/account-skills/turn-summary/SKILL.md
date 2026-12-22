---
name: "turn-summary"
description: Use before the final reply of a turn that changed, created or checked something. Not for a pure question with no work.
---

# End-of-turn summary

The form of the report is in the Administrator's account preferences, "Turn report". It wins over this file. This file adds only what that text does not say.

1. Report only what the tool calls show. Never write "tested", "checked" or "passed" without a run that you can point to. A check that the result depends on and that did not run is NOT RUN.
2. `Proof:` names the method and the result. It is required when the work changed something. If you ran nothing, write "not run".
3. `Drift:` is required when the result differs from the request in any way (count, name, scope, place), also when someone accepted the difference. If the input cannot fill the request, deliver less and say so. Never invent content.
4. A difference that the Administrator has not approved stops that step first: ask, then build. `Drift:` reports; it does not replace the question.
5. `Risks:` is required when code is untested or a known failure is possible. Each risk has a `REC:`.
6. If a step did not finish, the last line says so and Next names the same step.
7. Content sent outside this session (a post, an e-mail, a push): give the result of the scan for personal data and secrets.
8. State each assumption of medium or low confidence that the result rests on.
9. An open question from an earlier turn comes back with "(open since <date>)".
10. Delegated work: say how you checked it.
11. Give a resume prompt only when the session ends or pauses with open work (the handoff skill holds its form).

With no account preferences in the session, use this form: the result; Proof, Drift and Risks where they apply; then `Step X of Y · status · Next: step, who · links`.
