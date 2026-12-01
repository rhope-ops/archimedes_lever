---
name: instructions
description: Use before you write or change text a person reads and acts on - steps, how-to pages, READMEs, runbooks, setup guides, cards in a tool, or messages that tell someone what to do. Gives the ASD-STE100 rules, the step form, a context check and a fresh-reader test.
---

# Write instructions that people follow

The account copy of the kit skill `.claude/skills/instructions/SKILL.md` (rhope-ops/archimedes_lever). It works without the kit. In a repo that has its own `instructions` skill, use the repo's skill: it wins over this copy.

The rule: write each instruction a person reads and acts on in ASD-STE100 Simplified Technical English, unless the user says otherwise for that text. Write for a competent adult.

## Steps

1. Do the context check (below) for the surface and the person.
2. Write each step in the step form (below), in STE (below).
3. If the repo has `scripts/check_instructions.py`, run `python3 scripts/check_instructions.py <file>` on each file you changed, and fix each finding in the text. Without it, check each step against the lists below by hand.
4. Before a release, or before you send steps that someone will follow, run the fresh-reader test (below).
5. For text that no script can read (a chat message, a card that code makes at run time), do steps 1, 2 and 4 by hand, and say so in the report.

## STE (ASD-STE100)

- Write each instruction as one sentence. It can hold up to three short actions on one screen ("Click **File** > **New**, then press `Ctrl+V`.").
- Write at most 20 words in a sentence of a procedure, and at most 25 words in a description.
- Start each instruction with the verb, in the imperative: "Click", "Type", "Open", "Press".
- Use the active voice and the simple tenses (present, past, future). Do not use an -ing form as a verb.
- Put a condition first: "If the card **Error** shows, click **Retry**."
- Put a warning or a caution before the step it is for.
- Use "the" and "a". Do not use contractions.
- Use one name for one thing, every time: the name that is on the screen.
- Use approved words with their approved meaning (the STE dictionary). Write a technical name (a button, a window, a file) as it is on the screen, in **bold**. Write text to type in `code`. If you are not sure that a word is approved, use the shortest common word that has one meaning.
- Do not point to other text: no "see step 3", "as above", "in the section", and no link to another file. Put the words that the person needs in the step.
- Do not use vague words ("appropriate", "as needed", "some", "should", "a few", "soon"). Write the exact thing, number or condition.

## The step form

A step holds one action, or up to three short actions on one screen. It names the exact thing on the screen and the exact text to type. The parts, in this order:

1. Where: the screen or window, by its name on the screen ("In the window **Backup**,"), when it is not plain from the step before. A step in chat names the screen where the action happens ("On GitHub, on the page **Settings**,").
2. The action: one verb and the exact thing ("click **Restore**"), or up to three short actions on one screen ("Click **File** > **New**, press `Ctrl+V`, then press `F5`."). Text to type goes in `code`, exactly as it must be typed.
3. What the person sees, only when the screen changes in a way they must check (a new window, a code, an error): "The card **Restore code** opens."
4. A cue, only when one is needed:
   - "Wait until <what the person sees>." for a run or a download. Add "Do not <action> until then." when that helps.
   - "Write down <the value>." Then show the value again in the step that uses it: the page or card shows it there, or the step names the value and where it is on the screen at that time. Never make the person remember a value.
   - In every other case, the next step is the cue. No filler cues such as "Go on.", and no reminders the person does not need.

A lead-in step ("On the screen **Sign in**, do these actions:") with up to three numbered actions below it is one step. More actions go in more steps.

Example:

```text
1. In the window **Backup**, click **Restore**, then write down the code on the card **Restore code**.
2. In the window **Restore**, type the code from the card **Restore code**, then press **Enter**.
3. Wait until the card **Restore done** shows. Do not close the window before then.
4. Close the window **Backup**.
```

## Context check

Before you write, and again before a release, answer these for each step:

- Which screen or window is the person on? When two windows are open, the step names the window.
- What does the person see right before this step? The step starts from that state.
- When does the step show? Show it on the screen where the action happens, at the time it is needed, not in a list that the person reads before.
- What breaks if the person acts too early? Add a wait cue. What goes wrong in the other window? Add a "Do not ..." sentence.
- Which values go from one screen to the next? Show each one again on the screen where the person uses it.

## Fresh-reader test

1. Start a fresh agent that has not seen your work: a subagent where the host has one, else a new session. Give it only the steps, as the person sees them, with the screen names, and this brief: "For each step, say back the screen or window, the actions, the exact text to type, and any value you must note (and where you use it). Mark each step where you cannot say one of these, where you would act before you should, or where a sentence tells you nothing you need."
2. Rewrite each marked step. Give the rewritten steps to a new fresh agent with the same brief.
3. Record the result: the date, the files, the reader and its model tier, the marked steps, and what you changed. In a repo that keeps reviews, save it there (for example `docs/reviews/YYYY-MM-DD-fresh-reader.md`); else give it in the report. Fix each marked step before the release.

## What a script cannot see

A script can measure length, actions, pointers, vague words, waits and filler cues. It cannot know if a word is STE-approved, if the named thing is on the screen, or if the step shows at the right time. The context check and the fresh-reader test cover those.
