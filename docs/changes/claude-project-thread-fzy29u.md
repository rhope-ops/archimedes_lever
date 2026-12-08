PATCH
Neon review fixes (#445). (1) The select-all box in a shared list keeps its checked state when the page is drawn again. (2) The Wing Prefix suggestion waits for the saved settings, must be 3 to 10 letters or digits in capitals, and a saved prefix clears the "Suggested" tooltip. (3) `build_app_html.py` no longer cuts the decimals of `transform` values (a `scale(0.05)` stayed `0.0`). (4) `checkin_clones.sh` returns 1 after a CHECK-IN FAIL.
A project must run the sync to the new version, then rebuild the app HTML and the pastes.
