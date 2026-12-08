MINOR
App shell: the window title is now "<app name> - <version>" only.
App shell: the top band shows the app name in capitals with the subtitle under it, as the Anax window band does. The version is no longer in the band.
App shell: the welcome text uses the name texts from the Anax bridge ("Welcome, <rank> <first> <last>"). On hover it shows 2 lines: the name, then branch and office.
App shell: an empty Wing Prefix setting gets the prefix found in the signed-in person's own display name, as a suggestion. It is saved only when the person selects Save.
App build: the tutorial logo uses only <mark>-usaf-light.svg (light) and <mark>-usaf.svg (dark); in high contrast <mark>-black.svg or <mark>-white.svg. A missing USAF tile now stops the build (it fell back to the white app tile before: R56).
App shell tutorial (R56): step 1 (welcome) is a normal-width dialog. A step that only shows a screen is a small card in the lower right corner, with no dark backdrop, so the screen stays visible. A step with "kind": "setup" in tutorialSteps (import, OPRs, first settings) keeps the wide dialog. Step headings now show on every step.
Projects: before you sync, put <mark>-usaf-light.svg and <mark>-usaf.svg (and <mark>-black.svg, <mark>-white.svg) from docs/brand/marks/<mark>/ in assets/logo/. Then sync this kit release, then rebuild the app HTML. The name texts need the Anax engine release that adds them; with an older engine the welcome text stays "Welcome, <display name>".
