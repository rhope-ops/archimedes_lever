# Tutorials that stay true

Each app has a tutorial. The Administrator, 2026-12-31: "checked every time feature is updated/created/removed/etc. so the tutorial is always CORRECT". Two checks do this. The reasons are in the [plan](plans/2026-12-31-tutorial-check.md).

## When the check "tutorial" is red

1. Read the message. It names the feature, the changed code, and each sentence that teaches the feature.
2. Do those steps in the app. Correct each sentence that is not true now.
3. Answer: `python3 scripts/check_tutorial.py --read <feature> --note "<what changed, and why each sentence is true>"`.

The answer goes into `<slug>.tutorial-lock.json`, in the same pull request. The fresh review reads each new answer against the change. An answer that does not name the change is a finding.

| Message | What to do |
|---|---|
| New in the app, in no feature | Add it to a feature, or make a feature. Give the feature a step, or `none` with a reason |
| Finds nothing in the app | The control is gone or has a new name. Correct the feature and its sentences |
| The app has no text | A sentence names a button that has a different name now |
| New text | A sentence of the feature changed. Do the step, then answer |
| "shared" changed | Many features use this code. Read all sentences that the change can touch |

## The files of an app

They are in `app/src`, beside the manifest.

- `<slug>.features.json`:
  - `page`: the built page. `code`: the code of the page, and data that the paste gets in a different form.
  - `features`: for each one a `name`, its `controls`, `routes` and `code`, and its `steps` or `none`.
  - A control is an id, a data attribute (`data-view=queue`), or `#id` for all controls and texts in an element. The nearest element wins. A `*` fits any text.
  - Code is `file`, `file#function` or `file@json-key`.
  - `other_pages`: pages with a manifest and no features file, each with a reason. Without it, such a page is red.
  - `not_app`: shipped files that are no part of the app, each with a reason. `shared`: routes that each screen uses.
  - `play`: `page` and `script` for the browser check. The script answers `fetch` for the bridge. With `"bridge": true` the page has the address that the bridge gives it, so the app works as it does for a person. `ways` is for an app that shows different screens, for example with a switch on or off, or on a new computer. Each way can have a `name`, a `query` for the page, the `tutorials` that it plays, and `without`: the steps (`tutorial.step`) that a person must not get there. Another way must come to each of them.
- `<slug>.tutorial.json`: the texts. `tutorials` have an `id` and `steps`. A step has an `id`, a `title`, `say` (each text that it can show, by name), `why`, `after`, `skip`, `type` (the example for a field), `sometimes` (not each person comes to it) and `look` (the step only shows something, so it is done before a click; its text can name the button of the tutorial).
- `<slug>.tutorial-lock.json`: the answers. The check writes this file.

The steps of the older tour (`tutorialSteps` in the manifest) count too, as `tour.1`, `tour.2` and so on.

A name in bold in a text (`<b>Add</b>`) is the name on the screen, letter for letter. When the page itself makes the first letters large, put `"title_case": true` in the features file: the check then finds "Add Row" when the code has "Add row". Only the first letter of the second and later words can be different. The browser check reads the screen.

## The browser check

The page gives `window.AppTutorial`. Its own elements have the attribute `data-tutorial`.

| Call | Answer |
|---|---|
| `list()` | The ids of the tutorials |
| `start(id)` | Opens a tutorial |
| `state()` | `{id, step, text, done}`, or null when no tutorial is open |
| `target()` | The control that the person uses now, or null |
| `nextButton()` | The button Next |

The invented data comes from the shipped files where it can. A list that somebody typed by hand can get old, and the tutorial then takes a way that the app does not have now.

## What the checks cannot do

- They cannot say if a sentence is true. They stop the change until somebody answers.
- A changed comment at the end of a code line stops the change too. Only a comment on its own line does not.
- They see the code of the app, not a change of the site or of Power Automate.
- A new Anax engine can change shared behavior. The controls of the frame are in the feature `frame`; its behavior is not.
