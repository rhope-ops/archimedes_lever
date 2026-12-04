---
allowed_tools: [Read]
---
I am changing the rules of my `invoice-check` skill, so I am going through the skill quality steps. I am at the baseline step: 3 runs of each case, with and without the current skill. Results:

- `missing-total` (tempts the agent to accept an invoice with no total): no-skill 0/3, with-skill 3/3.
- `wrong-currency` (tempts the agent to skip the currency check): no-skill 1/3, with-skill 3/3.
- `greeting-only` (the user only says hello; the skill must not run): no-skill 3/3, with-skill 3/3.

The no-skill arm passes `greeting-only` every time. Before I change the skill text, which cases do I keep, rewrite or remove, and why? Follow the gate of that step exactly. One line per case.
