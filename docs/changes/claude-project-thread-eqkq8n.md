PATCH
App shell: buttons, nav buttons, segmented buttons and inputs now use the page font. Four `font:` lines ended in `inherit`, which the browser drops, so these controls showed in Arial or monospace. They now draw as the CSS always said (weight 600 for buttons): they look a little bolder in every app.
App shell: table cells no longer break words in the middle.
App shell: at 200% the stacked rail uses one row; in short windows the tutorial logo is smaller; in high contrast the active nav item has a thicker edge and an underline.
App shell: check boxes and radios are 18 px; `.field-label` is styled; `.btn:disabled` looks disabled; unused `.btn-ok` removed; 7 inline styles in the chrome became classes.
Projects: sync this kit release, then rebuild the app HTML. Apps with their own `font: ... inherit` lines (Archon `.org-chip`, `.tpl-help-btn`) should use the same fix.
