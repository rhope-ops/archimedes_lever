#!/usr/bin/env python3
"""Self-test of scripts/check_tutorial.py on a small invented app in a Git folder.

Usage: python3 scripts/check_tutorial.py --test   (or this file); prints TUTORIAL TEST PASS
Inputs: none. Outputs: one line for each case, exit 0 or 1.
Prevents: a check that lets a changed feature go, or that stops a change of a comment.
Network: none.
Writes: a temporary folder.
Credentials: none.
"""
import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import check_tutorial as tut

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for var in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(var, None)

HTML = """<nav><button id="btnRailHelp">Help</button></nav><section id="viewForms"><h2>All <u>F</u>orms</h2><p>Pick a form.</p>
<label for="txtName">Name</label><input id="txtName">
<button id="btnGet">Get Newest Copy</button><button data-on-click="askAgain()">Ask</button></section>
<section id="viewAdmin"><button id="btnWipe">Wipe</button></section>"""
JS = """(function () {
  /* The page. */
  function getForm() { return post('/api/get', { id: 1 }); }
  function bind() {
    el('btnGet').onclick = getForm;
    drawTable();
  }
  function drawTable() {
    // a comment
    return 'rows';
  }
  function askAgain() {
    return 1;
  }
  function wipe() {
    el('btnWipe').hidden = true;
  }
  var lone = 1;
})();
"""
PS = """<#
.SYNOPSIS
  The bridge.
#>
function Get-Form([string]$Id) {
  # a comment
  $pattern = 'packs/*.json'
  return (Read-Address $Id)
}
function Read-Address([string]$Id) {
  return 'one */ two'
}
function Invoke-Route([string]$Path) {
  switch ($Path) {
    '/api/get' { return (Get-Form 1) }
    '/api/wipe' {
      return 0
    }
  }
}
"""
FEATURES = {
    "page": "app/x.html", "code": ["app/src/x.js"], "features": {
        "get": {"name": "Get a form", "controls": ["#viewForms"], "routes": ["/api/get"], "code": ["data/*.json@address"], "steps": ["first.get", "tour.1"]},
        "admin": {"name": "Admin", "controls": ["#viewAdmin"], "routes": ["/api/wipe"], "none": "Only the owner of the site does it"},
        "places": {"name": "Places in a PDF", "code": ["data/*.json"], "none": "A person does not see these numbers"}}}
TUTORIAL = {"tutorials": [{"id": "first", "steps": [{"id": "get", "title": "The form", "say": {"one": "Click <b>Get Newest Copy</b>."},
    "why": "It is new. See <b>All Forms</b>."}]}]}
FIRST = {
    "app/x.html": HTML, "app/src/x.js": JS, "gov/x.ps1": PS, "data/a.json": '{"address": "", "place": 1}',
    "scripts/paste_bundles.json": json.dumps({"bundles": [{"files": [{"src": "gov/x.ps1"}, {"src": "data/a.json"}, {"src": "app/x.html"}]}]}),
    "app/src/x.features.json": json.dumps(FEATURES), "app/src/x.tutorial.json": json.dumps(TUTORIAL),
    "app/src/x.manifest.json": '{"tutorialSteps": [{"heading": "Forms", "body": "Get a form."}]}'}
# what changes, {file: (old, new)}, the words that must be in the output; "" = the check must pass
CASES = (
    ("no change", {}, ""),
    ("a new comment in the page code and in the bridge",
     {"app/src/x.js": ("// a comment", "// a different comment"), "gov/x.ps1": ("# a comment", "# a different one")}, ""),
    ("an address comes into the data", {"data/a.json": ('"address": ""', '"address": "https://example.invalid/a.pdf"')}, "changed: data/a.json@address"),
    ("data of a feature with no step", {"data/a.json": ('"place": 1', '"place": 2')}, ""),
    ("a new button in a known place", {"app/x.html": ("Ask</button>", 'Ask</button><button id="btnAll">Get All</button>')}, "new: control btnAll"),
    ("a new button in a new place",
     {"app/x.html": ("<nav>", '<div id="viewNew"><button id="btnNew">New</button></div><nav>')}, "in no feature: control btnNew"),
    ("a button with a new name", {"app/x.html": ("Get Newest Copy", "Download")}, "has no text 'Get Newest Copy'"),
    ("a button with a new name, and its id has the old one",
     {"app/x.html": ('id="btnGet">Get Newest Copy', 'id="btnGetNewestCopy">Download')}, "has no text 'Get Newest Copy'"),
    ("a button with a longer name", {"app/x.html": ("Get Newest Copy", "Get Newest Copyright")}, "has no text 'Get Newest Copy'"),
    ("a new button of a feature with no step", {"app/x.html": ("Wipe</button>", 'Wipe</button><button id="btnZ">Z</button>')}, "'admin' (Admin) changed"),
    ("a view that is gone", {"app/x.html": ('<section id="viewAdmin"><button id="btnWipe">Wipe</button></section>', "")}, "'#viewAdmin' finds nothing"),
    ("a button that is closed now", {"app/x.html": ('id="btnGet"', 'id="btnGet" disabled')}, "changed: control btnGet"),
    ("a new call of a button", {"app/x.html": ("askAgain()", "askTwice()")}, "'get' (Get a form) changed"),
    ("a button that is there two times", {"app/x.html": ("Ask</button>", 'Ask</button><button data-on-click="askAgain()">Ask</button>')},
     "new: control data-on-click=askAgain()+"),
    ("a new text on the screen", {"app/x.html": ("Pick a form", "Select a form")}, "changed: text viewForms"),
    ("a part of the screen that is hidden now", {"app/x.html": ('<section id="viewForms"', '<section id="viewForms" hidden')}, "changed: text viewForms"),
    ("no page", {"app/src/x.features.json": ("app/x.html", "app/gone.html")}, "there is no page app/gone.html"),
    ("a sentence that changed", {"app/src/x.tutorial.json": ("It is new.", "It is old.")}, "new text: first.get"),
    ("a wrong name in the older tour, that the page has too",
     {"app/src/x.manifest.json": ("Get a form.", "Click <b>Zork</b>."), "app/x.html": ("<nav>", "<script>var t = '<b>Zork</b>';</script><nav>")},
     "no text 'Zork'"),
    ("a page with no features file", {"app/src/y.manifest.json": ("", '{"slug": "y"}')}, "app/src/y: this page has no features file"),
    ("a function that a button uses", {"app/src/x.js": ("{ id: 1 }", "{ id: 2 }")}, "changed: app/src/x.js#getForm"),
    ("a function one call down", {"app/src/x.js": ("return 'rows'", "return 'cards'")}, "changed: app/src/x.js#drawTable"),
    ("a function that a data attribute names", {"app/src/x.js": ("return 1;", "return 2;")}, "changed: app/src/x.js#askAgain"),
    ("code that no feature names", {"app/src/x.js": ("var lone = 1", "var lone = 2")}, "'shared'"),
    ("a new function in the bridge", {"gov/x.ps1": ("function Read-", "function Get-Other {\n  return 3\n}\nfunction Read-")}, "new: gov/x.ps1#Get-Other"),
    ("a bridge function two calls down, after a comment mark in a text", {"gov/x.ps1": ("one */ two", "one */ three")}, "changed: gov/x.ps1#Read-Address"),
    ("a branch of the bridge that a step teaches", {"gov/x.ps1": ("(Get-Form 1)", "(Get-Form 2)")}, "changed: gov/x.ps1#/api/get"),
    ("a new route", {"gov/x.ps1": ("    '/api/wipe'", "    '/api/more' { return 5 }\n    '/api/wipe'")}, "in no feature: gov/x.ps1#/api/more"),
    ("a new shipped file", {"scripts/paste_bundles.json": ('{"src": "gov/x.ps1"}', '{"src": "gov/x.ps1"}, {"src": "gov/y.ps1"}')}, "gov/y.ps1#Get-New"),
    ("a step with no feature", {"app/src/x.manifest.json": ("[{", '[{"heading": "Old"}, {')}, "step 'tour.2' is in no feature"),
    ("a feature with a step that is not there", {"app/src/x.features.json": ("first.get", "first.gone")}, "no step 'first.gone'"),
    ("a feature with no step and no reason",
     {"app/src/x.features.json": ('"none": "Only the owner of the site does it"', '"none": ""')}, "give its tutorial steps"),
    ("the list of features is gone", {"app/src/x.features.json": (json.dumps(FEATURES), None)}, "must stay"),
)


def quiet(call, *args):
    """Run a function and return (its answer, its output)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = call(*args)
    return code, out.getvalue()


def write(root, name, text):
    """Write one file of the invented app; None removes it."""
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if text is None:
        path.unlink()
    else:
        path.write_text(text, encoding="utf-8")


def make(root):
    """Make the invented app with an answer for each entry, as origin/main."""
    for name, text in FIRST.items():
        write(root, name, text)
    write(root, "gov/y.ps1", "function Get-New {\n  return 1\n}\n")
    for entry in ("get", "admin", "places", tut.SHARED, tut.FRAME):
        quiet(tut.answer, str(root), entry, "The first answer of this invented app")
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com", "-c", "commit.gpgsign=false"]
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "first"], ["update-ref", "refs/remotes/origin/main", "HEAD"]):
        subprocess.run([*git, *args], check=True, capture_output=True)


def run_case(root, change, want):
    """Make one change, run the check, and put the files back.

    Args:
        root: the folder of the invented app.
        change: {file: (old, new)}.
        want: the words of the finding, or "" for a pass.

    Returns:
        "" when the check answers as it must, else its output.
    """
    kept = {name: (root / name).read_text(encoding="utf-8") if (root / name).is_file() else None for name in change}
    for name, (old, new) in change.items():
        if old not in (kept[name] or ""):
            return f"the case is old: {old!r} is not in {name}"
        write(root, name, None if new is None else (kept[name] or "").replace(old, new, 1) if old else new)
    code, out = quiet(tut.check, str(root))
    for name, text in kept.items():
        write(root, name, text)
    return "" if (code == 1 and want in out if want else code == 0) else out or "no output"


def answers(root):
    """Try --read with a short note, with an entry that did not change, and with a real answer.

    Args:
        root: the folder of the invented app.

    Returns:
        [fault].
    """
    bad, name = [], "data/a.json"
    if quiet(tut.answer, str(root), "get", "All the sentences are true still")[0] == 0:
        bad.append("an answer with no change is saved")
    write(root, name, FIRST[name].replace('""', '"https://example.invalid/a.pdf"'))
    if quiet(tut.answer, str(root), "get", "ok")[0] == 0:
        bad.append("the note 'ok' is saved")
    code, out = quiet(tut.answer, str(root), "get", "The form has an address now: the step already says Get Newest Copy")
    if code or quiet(tut.check, str(root))[0]:
        bad.append("a good answer does not pass: " + out)
    return bad


def title_case(root):
    """Try a button text in lower case, with and without "title_case".

    Args:
        root: the folder of the invented app.

    Returns:
        [fault].
    """
    bad, plan = [], "app/src/x.features.json"
    script = "app/src/x.js"
    write(root, "app/x.html", HTML.replace("Get Newest Copy", ""))
    write(root, script, JS + "var name = 'Get newest copy';\n")
    for key, finding in ((False, True), (True, False)):
        write(root, plan, json.dumps({**FEATURES, "title_case": key}))
        if ("has no text 'Get Newest Copy'" in quiet(tut.check, str(root))[1]) != finding:
            bad.append(f"a text in lower case with title_case {key}: the finding must be {'there' if finding else 'away'}")
    write(root, "app/src/x.tutorial.json", FIRST["app/src/x.tutorial.json"].replace("Get Newest Copy", "Sign-In (New) Page"))
    write(root, script, JS + "var name = 'Sign-in (new) page';\n")
    if "has no text 'Sign-In (New) Page'" in quiet(tut.check, str(root))[1]:
        bad.append("title_case: a letter after - or ( can be different")
    write(root, "app/src/x.tutorial.json", FIRST["app/src/x.tutorial.json"])
    for gone in ("var name = 'Get new copy';", "function getnewestcopy() {}", "var name = 'GET NEWEST COPY';", "// Get newest copy"):
        write(root, script, JS + gone + "\n")
        if "has no text 'Get Newest Copy'" not in quiet(tut.check, str(root))[1]:
            bad.append(f"title_case hides a button with a new name: {gone}")
    write(root, script, JS)
    write(root, "app/x.html", HTML)
    write(root, plan, FIRST[plan])
    return bad


def two_pages(root):
    """Answer "shared" for two pages of one app, one call for each page.

    Args:
        root: the folder of the invented app.

    Returns:
        [fault].
    """
    for name in ("features", "tutorial", "manifest"):
        write(root, f"app/src/z.{name}.json", FIRST[f"app/src/x.{name}.json"])
    write(root, "app/src/x.js", JS.replace("var lone = 1", "var lone = 2"))
    codes = [quiet(tut.answer, str(root), tut.SHARED, "A value that no person sees")[0] for _ in range(3)]
    return [] if codes == [0, 0, 1] else [f"two pages with the same entry: the answers give {codes}, and must give [0, 0, 1]"]


def run():
    """Run all cases.

    Returns:
        0 for a pass, 1 for a fault.
    """
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        make(root)
        for what, change, want in CASES:
            fault = run_case(root, change, want)
            bad += bool(fault)
            print(f"{'FAIL' if fault else 'ok  '} {what}" + (f"\n{fault}" if fault else ""))
        for fault in [*title_case(root), *answers(root), *two_pages(root)]:
            bad += 1
            print("FAIL " + fault)
    print("TUTORIAL TEST " + ("FAIL" if bad else "PASS"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run())
