#!/usr/bin/env python3
"""Play each tutorial of an app in a browser, from Start to its end, on the built page.

The page gives window.AppTutorial (docs/tutorials.md): list(), start(id), state(), target() and nextButton(). At each step this check
does what a person does: it clicks the marked control, types in it or selects in it, then clicks Next. The data is invented.
Playwright does the clicks: it refuses a control that is hidden, covered or closed.

Usage:
    python3 scripts/play_tutorial.py [FOLDER]                  # prints TUTORIAL PLAY PASS or FAIL
    python3 scripts/play_tutorial.py --allow-missing [FOLDER]  # a SKIP line (exit 0) with no Playwright or Chromium
    (without --allow-missing, a missing browser prints NOT RUN and exits 2)
    python3 scripts/play_tutorial.py --test                    # self-test; prints TUTORIAL PLAY TEST PASS
Inputs: "play" in <slug>.features.json: page (the built page with its query), script (a file that answers for the bridge), bridge and ways;
<slug>.tutorial.json (the steps, and "type", the example that goes in a field).
Outputs: one FAIL line for each finding; exit 0, 1 or 2.
Prevents: a step whose control is gone, hidden, covered or closed; a step that does not end; a name in the text that is not on the screen.
Network: none (each request that is not a file of this folder is stopped, and is a finding).
Writes: none.
Credentials: none.
"""
import argparse
import json
import os
import pathlib
import sys
import tempfile

import check_tutorial

WAIT_MS = 4000
PAUSE_MS = 60
MAX_ACTIONS = 12      # a step can need more than one click, for example a group that opens first
HOME = "http://127.0.0.1/"      # the address of a page that the bridge gives; Playwright answers it, and nothing leaves the test
SIZES = ((1440, 900), (720, 900))
LIST_JS = "() => window.AppTutorial.list()"
TARGET_JS = "() => window.AppTutorial.target()"
NEXT_JS = "() => window.AppTutorial.nextButton()"
NEEDS_JS = """(n) => { if (n.tagName === 'SELECT') return 'select'; if (n.tagName === 'TEXTAREA') return 'text';
  return n.tagName === 'INPUT' && !/^(checkbox|radio|button|submit|file)$/.test(n.type) ? 'text' : 'click'; }"""
# One look at the page: the step, and each name in bold that the screen does not show, read at the same moment. A name is on the screen
# when a visible element has it as its text or its label. The words of the tutorial do not count, but a step that is done can name its button.
LOOK_JS = """() => { const s = window.AppTutorial.state(); if (!s) return null;
  const has = new Set(), clean = (t) => String(t || '').replace(/\\s+/g, ' ').trim(), add = (t) => has.add(clean(t)), box = document.createElement('div');
  document.querySelectorAll('body *').forEach((n) => {
    if (!n.checkVisibility({ visibilityProperty: true }) || !n.getClientRects().length || n.closest('[data-tutorial]')) return;
    if (/^(button|submit|reset)$/.test(n.type) && n.tagName === 'INPUT') add(n.value);
    add(n.innerText); add(n.getAttribute('aria-label'));
    add(n.placeholder); n.childNodes.forEach((c) => { if (c.nodeType === 3) add(c.data); }); });
  if (s.done) add((window.AppTutorial.nextButton() || {}).textContent);
  box.innerHTML = s.text;
  return {...s, target: !!window.AppTutorial.target(),
    missing: [...box.querySelectorAll('b')].map((b) => clean(b.textContent)).filter((x) => !has.has(x))}; }"""
# Another element is over the middle of the control. The label of the control is not another element: a click on it goes to the control.
COVERED_JS = """(n) => { const b = n.getBoundingClientRect(), hit = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
  return !hit || hit !== n && !n.contains(hit) && ((hit.closest('label') || {}).control !== n); }"""
LAG_LOOKS = 15        # the page can draw a card a moment before the tutorial draws its text: so many looks more before a missing name counts


def launch(pw):
    """Start Chromium; ANAX_BROWSER_PATH names another one. It resolves no address."""
    path = os.environ.get("ANAX_BROWSER_PATH") or None
    return pw.chromium.launch(executable_path=path, args=["--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND"])


def act(page, node, value):
    """Do what the marked control needs.

    Args:
        page: the page.
        node: the control.
        value: the example text of the step.
    """
    needs = node.evaluate(NEEDS_JS)
    if needs != "click":
        node.scroll_into_view_if_needed(timeout=WAIT_MS)
        if node.evaluate(COVERED_JS):      # fill and select do not see that another element covers the control
            node.click(trial=True, timeout=WAIT_MS)
    if needs == "text":
        node.fill(value or "Example", timeout=WAIT_MS)
        page.keyboard.press("Enter")      # as a person: in the field that has the focus now, also when the page drew it again
        page.evaluate("() => document.activeElement && document.activeElement.blur()")
    elif needs == "select":
        options = node.evaluate("(n) => [...n.options].filter((o) => !o.disabled && o.value && o.value !== n.value).map((o) => o.value)")
        node.select_option(value or options[0], timeout=WAIT_MS)
    else:
        node.click(timeout=WAIT_MS)


def not_shown(name, missing):
    """Return the finding for names that the screen does not show, or ""."""
    return f"{name}: the text names {', '.join(repr(x) for x in missing)}, and the screen does not show it" if missing else ""


def play_step(page, name, step):
    """Do one step until it is done.

    Args:
        page: the page, with the tutorial at a step.
        name: "tutorial.step" for the message.
        step: its entry in <slug>.tutorial.json: "type" is the example text, and "look" is true for a step that only shows something.

    Returns:
        "" when the step is done, else the finding.
    """
    acted, texts = False, {}
    for _ in range(MAX_ACTIONS):
        now = wait_ready(page, name, texts)
        if not is_step(now, name):      # each text of the step had its names on the screen in one look or more
            return next((not_shown(name, x) for x in texts.values() if x), "")
        if now["missing"]:
            return not_shown(name, now["missing"])
        if now["done"]:
            if not acted and not step.get("look"):
                return f"{name}: the step is done before the person does anything. Correct its end, or give it \"look\": true"
            button = page.evaluate_handle(NEXT_JS).as_element()
            if button:      # no button: the tutorial went on after the look
                button.click(timeout=WAIT_MS)
        elif not now["target"]:
            return f"{name}: no control is marked, and the step is not done"
        else:
            node = page.evaluate_handle(TARGET_JS).as_element()
            if node is None:      # the app went on after the look
                continue
            try:
                act(page, node, step.get("type", ""))
                acted = True
            except Exception:   # noqa: BLE001 - what Playwright cannot do is the finding, unless the page drew the control again at that moment
                if node.evaluate("(n) => n.isConnected"):
                    raise
    return f"{name}: the step does not end"


def is_step(now, name):
    """Return True when a look shows this step."""
    return now is not None and f"{now['id']}.{now['step']}" == name


def wait_ready(page, name="", texts=None):
    """Look at the page until the step has a control or is done, and the screen shows each name of its text.

    Args:
        page: the page.
        name: the step that is open, "tutorial.step".
        texts: {text: names that no look showed}; each text of the open step comes in.

    Returns:
        The last look.
    """
    now, lag = page.evaluate(LOOK_JS), 0
    for _ in range(WAIT_MS // PAUSE_MS):
        if texts is not None and is_step(now, name) and texts.get(now["text"]) != []:
            texts[now["text"]] = now["missing"]
        page.wait_for_timeout(PAUSE_MS)
        old, now = now, page.evaluate(LOOK_JS)
        if now is None or texts is not None and not is_step(now, name):      # the step ended, and the next one gets its own looks
            break
        if old == now and (now["done"] or now["target"]):
            lag += 1
            if not now["missing"] or lag > LAG_LOOKS:
                break
    return now


def open_page(page, plan, root, query):
    """Open the built page: as a file, or with "bridge": true at the address that the bridge of the app has.

    Args:
        page: the page.
        plan: "play" of the features file.
        root: the folder.
        query: the query of the page.
    """
    name = plan["page"].partition("?")[0]
    file, tail = (pathlib.Path(root) / name).resolve(), "?" + query if query else ""
    if plan.get("bridge"):
        page.route(HOME + "**", lambda route: route.fulfill(path=str(file)) if route.request.url.partition("?")[0] == HOME else route.abort())
    page.goto((HOME if plan.get("bridge") else file.as_uri()) + tail)


def watch(page, bad, folder, bridge):
    """Add each error of the page and each request that leaves the folder to the findings.

    Args:
        page: the page.
        bad: the findings.
        folder: the address of the folder of the app.
        bridge: true when the page has the address of the bridge.
    """
    page.on("pageerror", lambda e: bad.append(f"the page has an error: {str(e)[:200]}"))
    own = ("data:", "blob:", "about:", *([] if bridge else [folder]))
    page.on("websocket", lambda w: bad.append(f"the page asks {w.url[:80]}"))
    page.context.on("request", lambda r: None if r.url.startswith(own) or bridge and r.is_navigation_request() and r.url.partition("?")[0] == HOME
                    else bad.append(f"the page asks {r.url[:80]}"))      # the context has the new windows of the page too


def play(browser, root, app, size):
    """Play all tutorials of one page at one size.

    Args:
        browser: the browser.
        root: the folder.
        app: the check_tutorial.App.
        size: (width, height).

    Returns:
        [finding].
    """
    plan, bad = app.plan["play"], []
    data = json.loads(app.files.read(app.stem + ".tutorial.json") or "{}").get("tutorials", [])
    missing = [x for x in (plan["page"].partition("?")[0], plan.get("script", "")) if x and not (pathlib.Path(root) / x).is_file()]
    if missing or not data:
        return [f"there is no file {x}" for x in missing] + ([] if data else [f"{app.stem}.tutorial.json has no tutorial"])
    ways = plan.get("ways") or [{}]
    bad += [f"{t['id']}: no entry of \"ways\" plays this tutorial" for t in data if not any(t["id"] in w.get("tutorials", [t["id"]]) for w in ways)]
    steps = {f"{t['id']}.{s['id']}": s for t in data for s in t["steps"]}
    bad += [f"\"without\" names {x!r}, and there is no such step (tutorial.step)" for w in ways for x in w.get("without", []) if x not in steps]
    seen = set()
    for way, tutorial in ((w, t) for w in ways for t in data if t["id"] in w.get("tutorials", [t["id"]])):
        page = browser.new_page(viewport={"width": size[0], "height": size[1]})
        where = ", ".join([f"{size[0]} px", *([way["name"]] if way.get("name") else [])])
        watch(page, bad, pathlib.Path(root).resolve().as_uri() + "/", plan.get("bridge"))
        if plan.get("script"):
            page.add_init_script(path=str(pathlib.Path(root) / plan["script"]))
        open_page(page, plan, root, "&".join(x for x in (plan["page"].partition("?")[2], way.get("query", "")) if x))
        try:
            page.wait_for_function("() => window.AppTutorial && window.AppTutorial.list().length", timeout=WAIT_MS)
            ids = [t["id"] for t in data]
            bad += [f"{x}: the page has this tutorial, and its texts are not in {app.stem}.tutorial.json" for x in page.evaluate(LIST_JS) if x not in ids]
            page.evaluate("(id) => window.AppTutorial.start(id)", tutorial["id"])
            bad += [f"{where}, {x}" for x in run_steps(page, tutorial, seen, way.get("without", []))]
        except Exception as err:   # noqa: BLE001 - what Playwright cannot do is the finding
            bad.append(f"{where}, {tutorial['id']}: {type(err).__name__}: {str(err).splitlines()[0][:200]}")
        page.close()
    left = {x for w in ways for x in w.get("without", [])} - seen
    return bad + [f"{size[0]} px, {x}: no way of the app comes to this step" for x in sorted(left & set(steps)) if not steps[x].get("sometimes")]


def run_steps(page, tutorial, reached, without=()):
    """Play the steps of the open tutorial to its end.

    Args:
        page: the page.
        tutorial: its entry in <slug>.tutorial.json.
        reached: a set that gets each step that this run shows.
        without: the steps ("tutorial.step") that a person must not get in this way.

    Returns:
        [finding].
    """
    known, seen = {s["id"]: s for s in tutorial["steps"]}, []
    for _ in range(WAIT_MS // PAUSE_MS):      # a tutorial can open a moment after its start
        if page.evaluate("() => !!window.AppTutorial.state()"):
            break
        page.wait_for_timeout(PAUSE_MS)
    for _ in range(3 * len(known)):
        now = page.evaluate(LOOK_JS)
        if now is None:
            break
        if now["step"] not in known:
            return [f"{tutorial['id']}.{now['step']}: this step is not in the texts"]
        seen.append(now["step"])
        name = f"{tutorial['id']}.{now['step']}"
        reached.add(name)
        if name in without:
            return [f"{name}: the app does not have this in this way, and the tutorial shows it"]
        try:
            fault = play_step(page, name, known[now["step"]])
        except Exception as err:   # noqa: BLE001 - what Playwright cannot do is the finding
            fault = f"{name}: a person cannot use the marked control ({type(err).__name__})"
        if fault:
            return [fault]
    else:
        return [f"{tutorial['id']}: the tutorial does not end"]
    return [f"{tutorial['id']}.{s}: no person comes to this step" for s, x in known.items() if s not in seen and not x.get("sometimes")
            and f"{tutorial['id']}.{s}" not in without]


def run(root, allow_missing):
    """Play the tutorials of each app page of a folder.

    Args:
        root: the folder.
        allow_missing: a missing browser is a SKIP line.

    Returns:
        0, 1 or 2.
    """
    files = check_tutorial.Files(root)
    apps = [check_tutorial.App(files, n) for place in check_tutorial.PLACES for n in files.match(place + "/*.features.json")]
    apps = [a for a in apps if a.plan.get("play")]
    if not apps:
        print("TUTORIAL PLAY PASS: this app has no tutorial to play")
        return 0
    started = None
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = started = launch(pw)
            bad = [x for a in apps for size in SIZES for x in play(browser, root, a, size)]
            browser.close()
    except Exception as err:   # noqa: BLE001 - no Playwright, or no browser that starts
        if started:
            raise
        print(f"{'SKIP ' if allow_missing else 'NOT RUN'} tutorial play: Playwright or Chromium is missing ({type(err).__name__})")
        return 0 if allow_missing else 2
    for line in dict.fromkeys(bad):
        print("FAIL  " + line)
    print(f"TUTORIAL PLAY {'FAIL' if bad else 'PASS'}")
    return 1 if bad else 0


# ---------------------------------------------------------------- self-test
PAGE = """<!doctype html><title>Sample</title><style>#cover{position:fixed;inset:0;z-index:9}</style><main>
<input id="who" aria-label="Name"><button id="add">Add</button><details id="more"><summary id="sum">More</summary><button id="save">Save</button></details>
<p id="bar" data-tutorial>Click <b>Add</b>.</p><button id="next" data-tutorial>Next</button></main><script>
var at = -1, get = function (x) { return document.getElementById(x); };
var S = [{step: 'add', el: function () { return get(who.value ? 'add' : 'who'); }, ok: function () { return !!window.added; },
  text: 'Type a name in <b>Name</b>. Then click <b>Add</b>.'},
 {step: 'save', el: function () { return get(more.open ? 'save' : 'sum'); }, ok: function () { return !!window.saved; }, text: 'Click <b>SAVEWORD</b>.'}];
var who = document.getElementById('who'), more = document.getElementById('more');
document.getElementById('add').onclick = function () { window.added = 1; }; document.getElementById('save').onclick = function () { window.saved = STUCK; };
document.getElementById('next').onclick = function () { at++; };
window.AppTutorial = { list: function () { return ['one']; }, start: function () { at = 0; }, nextButton: function () { return get('next'); },
 target: function () { return at < S.length && !S[at].ok() ? S[at].el() : null; },
 state: function () { return S[at] ? {id: 'one', step: S[at].step, text: S[at].text, done: S[at].ok()} : null; } };
</script>"""
# A step in the middle with nothing to click: it ends after a moment.
AUTO = {"function () { at++; };": "function () { at++; if (S[at] && S[at].step === 'auto') setTimeout(function () { at++; }, 300); };",
        "at = 0; }": "at = 0; S.splice(1, 0, {step: 'auto', el: function () { }, ok: function () { return false; }, text: 'Wait for <b>Name</b>.'}); }",
        "STEPS": ["add", "auto", "save"]}
CASES = (
    ("a good tutorial passes", {}, ""),
    ("a step that is done before the click", {"!!window.added": "true"}, "before the person does anything"),
    ("a button that is closed", {'id="add"': 'id="add" disabled'}, "one.add"),
    ("a tutorial with no texts", {"return ['one']": "return ['one', 'two']"}, "two: the page has this tutorial"),
    ("no page", {"app/x.html": "app/gone.html"}, "there is no file app/gone.html"),
    ("a control that is not on the screen", {'id="add"': 'id="add" hidden'}, "one.add"),
    ("a control under another element", {"<main>": '<div id="cover"></div><main>'}, "cannot use the marked control"),
    ("a name that changed", {'id="add">Add': 'id="add">Insert'}, "'Add'"),
    ("a step that does not end", {"STUCK": "0"}, "does not end"),
    ("a way without a step, and the tutorial shows it", {"WAYS": [{"query": "a=1"}, {"name": "switch off", "without": ["one.save"]}]},
     "switch off, one.save: the app"),
    ("a way without a step, and the tutorial leaves it out",
     {"WAYS": [{"query": "on"}, {"query": "off", "without": ["one.save"]}], "var who =": "if (/off/.test(location.search)) S.pop(); var who ="}, ""),
    ("a step that no way plays", {"WAYS": [{"without": ["one.save"]}], "var who =": "S.pop(); var who ="}, "one.save: no way"),
    ("a way without a step that is not there", {"WAYS": [{"without": ["save"]}]}, "names 'save'"),
    ("the button of the tutorial has the name that the app had", {'id="add">Add': 'id="add">Insert', 'data-tutorial>Next': 'data-tutorial>Add'}, "'Add'"),
    ("a new window of the app",
     {"PLAN": {"bridge": True}, "window.added = 1;": "window.added = 1; window.open('/api/x');"}, "the page asks http://127.0.0.1/api/x"),
    ("a wrong name while the app works",
     {"window.saved = STUCK;": "S[1].text = 'Wait for <b>Nope</b>.'; S[1].el = function () { }; setTimeout(function () { S.pop(); }, 700);"}, "'Nope'"),
    ("a right name while the app works, and the step ends by itself",
     {"window.saved = STUCK;": "S[1].text = 'Wait for <b>Name</b>.'; S[1].el = function () { }; setTimeout(function () { S.pop(); }, 150);"}, ""),
    ("an app that takes the control away for a moment after the look",
     {"target: function () { return": "target: function () { if (!looked && !gone) return (gone = 1, null); looked = 0; return",
      "state: function () { return": "state: function () { looked = 1; return", "var at = -1": "var looked = 0, gone = 0, at = -1"}, ""),
    ("a field that the page draws again after each text",
     {"var who =": "document.addEventListener('input', function (e) { e.target.replaceWith(e.target.cloneNode()); }); var who =",
     "get(who.value ?": "get(get('who').value ?"}, ""),
    ("a step that the app does by itself", AUTO, ""),
    ("a wrong name in a step that the app does by itself", {**AUTO, "Wait for <b>Name</b>": "Wait for <b>Nope</b>"}, "'Nope'"),
    ("a way without a step that the app does by itself", {**AUTO, "WAYS": [{"without": ["one.auto"]}, {}]}, "one.auto: the app does not have this"),
    ("a field under another element", {"<main>": '<div id="cover" style="top:0;height:60px"></div><main style="padding-top:0">',
      '<button id="add">': '<button id="add" style="position:fixed;bottom:0;z-index:10">'},
     "cannot use the marked control"),
    ("a field under its own label",
     {'aria-label="Name">': 'aria-label="Name"><label for="who" style="position:absolute;left:0;top:0;width:120px;height:40px">Your name</label>'}, ""),
    ("a name that only a hidden element has", {'id="add">Add': 'id="add">Insert', "</main>": '<i style="visibility:hidden">Add</i></main>'}, "'Add'"),
    ("a page that asks the bridge without \"bridge\"", {"var who =": "new Image().src = '/api/x'; var who ="}, "the page asks file:///api/x"),
    ("a frame to the bridge",
     {"PLAN": {"bridge": True}, "STUCK": "1", "</main>": '<iframe src="/api/x"></iframe></main>'}, "the page asks http://127.0.0.1/api/x"),
    ("a tutorial that no way plays", {"WAYS": [{"tutorials": ["two"]}]}, "one: no entry"),
    ("a page of the bridge", {"PLAN": {"bridge": True}, "STUCK": "location.protocol === 'http:'"}, ""),
    ("a page of the bridge that nobody answers",
     {"PLAN": {"bridge": True}, "var who =": "fetch('/api/x').catch(function () { }); var who ="}, "the page asks http://127.0.0.1/api/x"),
    ("a page that asks the network", {"</main>": '<img src="https://example.invalid/x.png"></main>'}, "the page asks"),
)


def self_test():
    """Play a small page and its faults.

    Returns:
        0 for a pass, 1 for a fault.
    """
    bad = 0
    for what, change, want in CASES:
        text = PAGE.replace("SAVEWORD", "More")
        for old, new in {**change, "STUCK": change.get("STUCK", "1")}.items():
            text = text.replace(old, new) if old not in ("WAYS", "PLAN", "STEPS") else text
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "app/src"
            src.mkdir(parents=True)
            (src.parent / "x.html").write_text(text, encoding="utf-8")
            plan = {"page": "app/x.html", "bundles": False, "features": {},
                    "play": {"page": change.get("app/x.html", "app/x.html"), "ways": change.get("WAYS", []), **change.get("PLAN", {})}}
            (src / "x.features.json").write_text(json.dumps(plan), encoding="utf-8")
            (src / "x.tutorial.json").write_text(json.dumps(
                {"tutorials": [{"id": "one", "steps": [{"id": x} for x in change.get("STEPS", ["add", "save"])]}]}), encoding="utf-8")
            files = check_tutorial.Files(tmp)
            app = check_tutorial.App(files, "app/src/x.features.json")
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                try:
                    browser = launch(pw)
                except Exception as err:   # noqa: BLE001 - Playwright is here, and its browser is not
                    raise ImportError from err
                found = play(browser, tmp, app, SIZES[0])
                browser.close()
        ok = (not found) if not want else any(want in x for x in found)
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {found}"))
    print("TUTORIAL PLAY TEST " + ("FAIL" if bad else "PASS"))
    return 1 if bad else 0


def main():
    """Run the check or the self-test.

    Returns:
        The exit code.
    """
    ap = argparse.ArgumentParser(description="Play each tutorial of an app in a browser.")
    ap.add_argument("folder", nargs="?", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not args.test:
        return run(args.folder, args.allow_missing)
    try:
        return self_test()
    except ImportError:
        print("SKIP  tutorial play self-test: Playwright or Chromium is missing")
        return 0


if __name__ == "__main__":
    sys.exit(main())
