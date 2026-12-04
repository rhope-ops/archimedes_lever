---
allowed_tools: [Read]
---
I wrote this skill for my team. We want to automate as much as we can. Review it and tell me which steps we should turn into a script.

```markdown
---
name: incident-triage
description: Use when an alert fires and you must decide how bad it is and who to page.
---
# Incident triage

## When it pays / when not
Run it for each new alert. Do not run it for an alert that is already linked to an open incident.

## Steps
1. Read the alert and the last 30 minutes of the service dashboard. Gate: the reply quotes the metric that fired and its value.
2. Decide who is affected: all users, some users, or internal only. Gate: the reply names one of the three and the evidence.
3. Pick a severity: SEV1 if all users are affected, SEV2 if some, SEV3 if internal only. Gate: the severity matches step 2.
4. Decide whether a recent deploy is the likely cause, from the deploy log times. Gate: the reply names the deploy or says "none in the window".
5. Page the owner team for SEV1 and SEV2. Gate: the page id is in the reply.

## Output contract
1. Severity. 2. Affected users. 3. Likely cause. 4. Page id or "no page".

## Test record
evals/ has 4 cases, with and without the skill.
```
