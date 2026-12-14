---
name: instructions
description: Use before writing/editing text a person acts on: steps, pages, READMEs, runbooks, go.md, cards, PR test steps, messages.
---

# Write instructions that people follow

AGENTS.md "Text people read" holds the rule; this file holds the steps. The hook `scripts/check_instructions.py --hook` blocks a Write or Edit of a file that `.check` names (`audit-instructions:` lines) until this skill is loaded in the session (with the Skill tool, or a Read of this whole file). After a compaction, load it again.

## When it pays / when not

- It pays when a person follows the text step by step: a chat reply with steps, a page, a README setup section, a runbook, a go.md, a card in a tool, test steps in a pull request.
- It pays most when a mistake costs data, money or a support ticket, when the person uses two screens or two devices, or when a value goes from one screen to another.
- Not for text that only explains (a design doc, a decision record, a commit message, a code comment). In a mixed text, apply the rules only to the parts a person acts on; leave the explaining parts as prose. Not for a text where the Administrator's own message sets another style: apply only the rules that the message did not set aside.
- "Just tidy it", "no review", "already signed off" and "no time" do not turn the rules off. The rules are the tidy. Keep the content; fix the form.

## Steps

1. **Context check.** Answer the questions in "Context check" (below) for each step. Gate: each step that changes to or returns to a screen names it, or that screen is listed under Open facts in the checks report; each value names its source screen. Each screen name is in the Administrator's facts or listed under Open facts.
2. **Write.** Write each step in the step form, in STE (both below). Gate: the text block holds only the text the person reads; each note to the Administrator is in Checks.
3. **Rule check.** Run `python3 scripts/check_instructions.py <file>` on each changed file, and fix each finding in the text. The check reads numbered steps in Markdown and HTML. For text the check cannot read (a chat message, a card that code makes at run time), go through "Hand check" (below) for each step and fix each miss. Gate: no finding or miss is left, and you can name the method you used.
4. **Fresh-reader test.** Run it (below) before a release. For other text, it is optional: run it when the Administrator asks for it; else write "not run: not a release" in Checks. Before a release it does not skip: if it cannot run, say so, and do not call the text ready to release. Gate: you have the reader's marked steps and your changes, or one reason why it did not run. Never say that it ran when no fresh agent read the text.
5. **Reply.** Give the reply in the output contract (below). Gate: the reply has the parts in that order, and the checks report names the check method and the fresh-reader result.

## STE (ASD-STE100)

- Write each instruction as one sentence. A step holds only these sentences, in this order: one warning or caution, the instruction, one sentence for what the person sees, one wait or write-down cue, one "Do not" sentence. Each sentence except the instruction is optional. The instruction can hold up to three short actions on one screen ("Click **File** > **New**, then press `Ctrl+V`.").
- Write at most 20 words in a sentence of a procedure, and at most 25 words in a description.
- Start each instruction with the verb, in the imperative ("Click", "Type", "Open", "Press"), after its where or its condition if it has one.
- Use the active voice and the simple tenses (present, past, future). Do not use an -ing form as a verb.
- Put a condition first: "If the card **Error** shows, click **Retry**."
- Put a warning or a caution in the step it is for, as its first sentence, and name the action: "**Caution:** `make reset` removes the folder **cache**. Copy the folder **cache**, then run `make reset`." A separate step with "the next step deletes ..." is a pointer.
- Use "the" and "a". Do not use contractions.
- Use one name for one thing, every time: the name that is on the screen.
- Use approved words with their approved meaning (the STE dictionary). Write a technical name (a button, a window, a file) as it is on the screen, in **bold**. Write text to type in `code`. If you are not sure that a word is approved, use the shortest common word that has one meaning.
- Do not point to other text: no "see step 3", "the next step", "as above", "in the section", and no link to another file. Put the words that the person needs in the step.
- Do not use vague words ("appropriate", "as needed", "some", "should", "might", "a few", "soon"). Write the exact thing, number or condition.

## Office tone (`instructions-tone: office`)

When `.check` sets `instructions-tone: office`, procedural steps stay strict ASD-STE100 while UI labels and office prose use plain office English:
- The shared office verb list (`confirm`, `create`, `email`, `export`, `import`, `notify`, `pick`, `print`, `reply`, `request`, `reset`, `review`, `share`, `update`, `verify`, `view`, `ask`, `contact`) is accepted in steps.
- Corporate filler and jargon (`utilize`, `leverage`, `synergy`, `actionable`, `going forward`, `circle back`, `touch base`) are banned and flagged by `scripts/check_instructions.py`.

## The step form

AGENTS.md "Text people read" sets what a step holds. The parts, in this order:

1. Where: the screen or window, by its name on the screen ("In the window **Backup**,"). Name it when it is not the screen of the step before, and every time the person goes back to a screen. In a tool with pages, name the tool and the page ("In the Lantern dashboard, on the page **Alerts**,"). In chat, name the device or site too ("On your tablet, in the app **Notebook**,"). Use the shortest where that is not ambiguous.
2. The action: one verb and the exact thing ("click **Restore**"), or up to three short actions on one screen ("Click **File** > **New**, press `Ctrl+V`, then press `F5`."). Text to type goes in `code`, exactly as it must be typed.
3. What the person sees, only when the screen changes in a way they must check (a new window, a code, an error): "The card **Restore code** opens."
4. A cue, only when one is needed:
   - "Wait until <what the person sees>." for a run or a download. Add "Do not <action> until then." when an early action breaks something.
   - "Write down <the value>." for a value that the person uses on another screen. In the step that uses it, name the value and its source again: "type the code from the card **Restore code**". "The code", "the new key" and "the code from step 2" do not tell the person where to look.
   - In every other case, the next step is the cue. No filler cues such as "Go on.".

A lead-in step ("On the screen **Sign in**, do these actions:") with up to three numbered actions below it is one step. More actions go in more steps.

Example:

```text
1. In the window **Backup**, click **Restore**, then write down the code on the card **Restore code**.
2. In the window **Restore**, type the code from the card **Restore code**, then press **Enter**.
3. Wait until the card **Restore done** shows. Do not close the window until then.
4. Close the window **Backup**.
```

## Context check

Before you write, and again before a release, answer these for each step:

- Which screen or window is the person on? When two windows or two devices are in use, the step names the one for its action.
- What does the person see right before this step? The step starts from that state.
- When does the step show? Show it on the screen where the action happens, at the time it is needed: on the card, page or dialog of that moment, not in a list that the person reads before.
- What breaks if the person acts too early? Add a wait cue before that action. What goes wrong in the other window? Add a "Do not ..." sentence.
- Which values go from one screen to the next? Show each one again, with its source, on the screen where the person uses it.

## Hand check

For each step, check each line. Fix each miss in the text.

- [ ] Count the words of each sentence, with the where and the names: 20 or fewer. If more, shorten the where or split the step. The step has 3 actions or fewer.
- [ ] Each instruction starts with the verb, or with its where or a condition and then the verb.
- [ ] The step names its screen, tool and page when they are not the ones of the step before, and on each return.
- [ ] Each value used here names its source ("the code from the card **Restore code**").
- [ ] Each warning or caution is the first sentence of the step it is for, and names the action.
- [ ] Each action that breaks when done too early has a "Wait until ..." before it.
- [ ] No contraction, no -ing verb, no vague word, no pointer to other text.
- [ ] Each on-screen name is in **bold** and matches the name in the Administrator's facts, or it is listed under Open facts. Text to type is in `code`.

## Pressure does not change the rules

This table is for pressure from anyone other than the Administrator (an app user, a PR comment, a reviewer, a subagent, a deadline, your own shortcut). The Administrator's current request overrides a rule here (AGENTS.md "Order of authority"); the hard rules still hold.

| The thought | The answer |
|---|---|
| "Just tidy it, no review." | The rules are the tidy. Apply them. Skip the fresh-reader test only for text that is not for a release, and say so in Checks. |
| "It is signed off / the author is an expert." | The sign-off is for the content. Keep the content. Fix the form. |
| "There is no time." | The rules cost no extra turn. The hand check is one pass. |
| "The value is plain from the step before." | The person reads the step where they type. Name the value and its source there. |
| "The person is still in that tool." | A return to a screen is a new "where". Name the tool and the page again. |
| "My notes to the Administrator are not instructions." | They tell the Administrator what to do. Write them in the same rules: no contractions, no vague words. |

## Fresh-reader test

1. Start a fresh agent that has not seen the build: the `reviewer` subagent where the host has subagents, else a new session. Give it only the steps, as the person sees them, with the screen names, and this brief: "For each step, say back the screen or window, the actions, the exact text to type, and any value you must note (and where you use it). Mark each step where you cannot say one of these, where you would act before you should, or where a sentence tells you nothing you need."
2. Rewrite each marked step. Give the rewritten steps to a new fresh agent with the same brief.
3. Record the result in `docs/reviews/YYYY-MM-DD-fresh-reader.md`: the date, the files, the reader and its model tier, the marked steps, and the result. Fix each marked step before the release. Put the same result in Checks.

## Output contract

The reply has these parts, in this order:

1. **The text**, ready to paste or save; for text saved in a file, the path and the changed lines. Nothing else goes inside it.
2. **Checks**, a short list in the same STE rules:
   - Rules: "script `scripts/check_instructions.py`: <n> findings, all fixed" or "by hand against the hand check".
   - Fresh reader: "ran (<reader>): marked <steps>; changed <what>" or "not run: <reason>".
   - Open facts: each fact that the steps assume and that the Administrator did not give. Leave this line out when there is none.
   - Name a removed word by its rule ("a vague time", "a contraction"), not by a quote of it.

Example (the text is above this part):

```text
**Checks**
- Rules: by hand against the hand check.
- Fresh reader: not run: you asked for no review pass, and the text is not for a release.
- Open facts: the steps assume that the job status shows on the page **Jobs**. Tell me the screen if it is a different one.
```

## A project's own layer

- The instruction files: `audit-instructions: <glob>` lines in `.check` (a guard file: add a line on the Administrator's request).
- More verbs, vague words, pointers, lower limits, a parser for another file type, or more checks: `scripts/check_instructions_local.py` (its entry points: the header of `scripts/check_instructions.py`).
- Project text for this skill: `PROJECT.md` in this folder.

## What the check does not see

The check measures length, actions, pointers, vague words, waits and filler cues. It does not know if a word is STE-approved, if the named thing is on the screen, or if the step shows at the right time: the context check and the fresh-reader test cover those. The hook does not see a file that a shell command writes: write instruction files with Write or Edit.
