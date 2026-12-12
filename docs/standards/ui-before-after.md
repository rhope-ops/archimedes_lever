# UI before/after screenshots

A pull request that changes an HTML app page shows a before screenshot and an after screenshot of each changed page. The PR template has the table for them ("UI changes"). The reviewer compares the two images. A UI change without them does not meet the Definition of Done.

## Rules

- Use invented data only. Never take a screenshot of a gov page, gov data, a tenant URL or a real name (AGENTS.md hard rules 3 and 4).
- Take the screenshots on the dev machine with `tools/ui_shots.py` from a clone of `rhope-ops/anax`. The script aborts each page request (the page, its files, fetch and XHR) that is not local, and it blocks service workers. It does not block WebSocket connections or the browser's own background traffic, so it is not an air gap: the invented-data rule above still applies.
- Take both screenshots at the same size and theme.

## Steps

1. Install the tools once:
   - Run `pip install playwright`.
   - Microsoft Edge or Chrome must be installed. If neither is, run `python -m playwright install chromium`.
2. Commit your page change on your branch.
3. Run the script, with one `--page` for each changed page:

   ```
   python3 <anax clone>/tools/ui_shots.py --page app/index.html --page engine/admin/admin.html
   ```

   - The script renders "before" from `origin/main` (`--before <ref>` changes the ref) and "after" from your work tree.
   - It writes `before-<page>.png` and `after-<page>.png` in `docs/pr-shots/<branch>/`.
   - It prints the Markdown table.
   - Add `--theme dark` for a dark-mode pair, and `--width 375` for a phone-width pair.
4. Commit and push the PNG files on the same branch.
5. Paste the table into the PR text under "UI changes".
6. Optional: replace the branch name in each link with the commit SHA, so the images still show after the branch is deleted.

## Limits

- The script opens the HTML file directly (`file://`). A page that needs data from its PowerShell WebBridge shows its empty or offline state. Fill the page with invented data through the app's own stub (for example `scripts/anax_stub.py`, where the app has one) when the empty state does not show the change.
- In a private repo, the images show only to people with access. This is correct: the screenshots stay with the code.
