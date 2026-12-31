#!/usr/bin/env python3
"""Stop a change of an app until its tutorial says the same as the app.

The app names its features in app/src/<slug>.features.json. This check cuts the shipped code into parts: each control of the built page,
each function, each bridge route and each key of a data file. It gives each part to the features that use it. The rest is the
entry "shared". Each entry has a fingerprint in app/src/<slug>.tutorial-lock.json. A person or an agent reads the sentences of a changed
entry, corrects them, and answers with --read. The plan: docs/plans/2026-12-31-tutorial-check.md.

Usage:
    python3 scripts/check_tutorial.py [FOLDER]             # prints TUTORIAL PASS or FAIL
    python3 scripts/check_tutorial.py --show NAME [FOLDER] # the parts and the sentences of one feature
    python3 scripts/check_tutorial.py --read NAME --note "TEXT" [FOLDER]   # the sentences of NAME are true: why
    python3 scripts/check_tutorial.py --test               # self-test; prints TUTORIAL TEST PASS
Inputs: *.features.json in app/src or engine/admin/src, the files that it names, scripts/paste_bundles.json, <slug>.tutorial.json
(the texts of the tutorial) and "tutorialSteps" of <slug>.manifest.json (the older tour).
Outputs: one FAIL line for each finding, with the changed parts and the sentences to read; exit 0 or 1.
Prevents: a tutorial that teaches what the app does not do now, and a new feature that no tutorial names.
Limit: it cannot say if a sentence is true. It stops the change until somebody answers, and the review reads the answer.
Network: none.
Writes: <slug>.tutorial-lock.json, only with --read.
Credentials: none.
"""
import argparse
import collections
import fnmatch
import hashlib
import html
import html.parser
import json
import os
import pathlib
import re
import subprocess
import sys

PLACES = ("app/src", "engine/admin/src")
OWN_FILES = ("features.json", "tutorial.json", "tutorial-lock.json", "manifest.json")
METHOD = 1            # a change of the way to make a fingerprint gets a new number
NEAR = 3              # how many calls down from a control a function still belongs to its feature
SHARED_AT = 4         # a function that this many features reach is shared code
MIN_NOTE_WORDS = 4    # "ok" is no answer
MIN_REASON_WORDS = 4
SHOWN_PARTS = 12
SHARED = "shared"
# The frame that Anax gives to each app: the band, the rail, Help, the first card, the close and update messages.
FRAME = "frame"
FRAME_CONTROLS = ("#tutorialModal", "#helpModal", "#endSessionModal", "#sessionEndedVeil", "#newerWindowBanner", "#updateBanner", "#settingsDisplayCard",
                  "#settingsInstallCard", "topUpdateChip", "btnBandClose", "btnRail*", "btnReplayTutorialSettings")
CONTROL_TAGS = {"button", "input", "select", "textarea", "summary"}
VOID_TAGS = {"input", "br", "img", "hr", "meta", "link", "path", "use", "circle", "rect", "line", "polyline", "polygon", "wbr"}
LOOKS = ("class", "style")      # how a control looks is no part of its fingerprint
STATES = ("hidden", "inert", "disabled", "open")      # of an element that holds controls
LABEL_KEYS = ("aria-label", "placeholder", "title", "data-disabled-reason")
DRAWS = re.compile(r"<(?:button|input|select|textarea)\b"
                   r"|\(\s*['\"](?:button|input|select|textarea)['\"]")      # createElement('button'), mk('button', ...)
ROUTE = re.compile(r"/api/[\w/-]+")
WORD = re.compile(r"[A-Za-z_][\w-]*")
# Only a comment that has its own lines goes out. A mark inside a line can be code, for example 'packs/*.json'.
COMMENTS = {
    "js": re.compile(r"^[ \t]*/\*.*?\*/[ \t]*$|^[ \t]*//[^\n]*$", re.S | re.M),
    "ps": re.compile(r"^[ \t]*<#.*?#>[ \t]*$|^[ \t]*#[^\n]*$", re.S | re.M),
}
KINDS = {".js": "js", ".ps1": "ps", ".psm1": "ps", ".psd1": "ps"}
STARTS = {
    "js": re.compile(r"^([ \t]*)(?:async )?function (\w+)\s*\(.*$", re.M),
    "ps": re.compile(r"^([ \t]*)function ([\w:-]+).*$", re.M),
}
# A branch or a table row of the bridge: a line that names a route and opens a block.
ARM = re.compile(r"^([ \t]*)[^\n#]*['\"](?:GET |POST )?(/api/[\w/-]+)['\"][^\n]*\{[^\n]*$", re.M)


class Page(html.parser.HTMLParser):
    """Collect the controls and the other texts of a page, each with the ids of the elements round it. The tutorial's own elements stay out."""

    def __init__(self):
        """Start with no control."""
        super().__init__(convert_charrefs=True)
        self.found, self.open, self.labels, self.texts = [], [], {}, {}

    def handle_starttag(self, tag, attrs):
        """Keep a control, and each open element that can hold its text.

        Args:
            tag: the tag name.
            attrs: its attributes.
        """
        node = {"tag": tag, "attrs": {k: v or "" for k, v in attrs}, "text": ""}
        node["inside"] = [n["attrs"]["id"] for n in self.open if n["attrs"].get("id")]
        node["guide"] = "data-tutorial" in node["attrs"] or any(n["guide"] for n in self.open)
        if tag not in VOID_TAGS:
            self.open.append(node)
        if tag in CONTROL_TAGS and not node["guide"]:
            self.found.append(node)
        elif not node["guide"]:
            state = "".join(f" [{k}]" for k in STATES if k in node["attrs"])
            ids = tuple(node["inside"] + ([node["attrs"]["id"]] if node["attrs"].get("id") else []))
            if state:
                self.texts[ids] = self.texts.get(ids, "") + state
        if tag == "label" and node["attrs"].get("for"):
            self.labels[node["attrs"]["for"]] = node

    def handle_data(self, data):
        """Add the text to each open element, and to the text of the nearest id when no control holds it."""
        for node in self.open:
            node["text"] += " " + data
        if data.strip() and not any(n["guide"] or n["tag"] in CONTROL_TAGS for n in self.open):
            ids = tuple(n["attrs"]["id"] for n in self.open if n["attrs"].get("id"))
            self.texts[ids] = self.texts.get(ids, "") + " " + data

    def handle_endtag(self, tag):
        """Close the newest open element of this tag."""
        for at in range(len(self.open) - 1, -1, -1):
            if self.open[at]["tag"] == tag:
                del self.open[at:]
                return


class Files:
    """The files of the working folder, or of one commit of it."""

    def __init__(self, root, commit=""):
        """Remember the folder and the commit; "" is the working folder."""
        self.root, self.commit, self.kept = pathlib.Path(root), commit, {}
        self.names = [n for n in self.git("ls-tree", "-r", "-z", "--name-only", commit).split("\0") if n] if commit else None

    def git(self, *args):
        """Return the output of a git command, or "" when git says no."""
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}      # a hook names another folder there
        run = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, check=False, env=env)
        return run.stdout.decode("utf-8", "replace") if run.returncode == 0 else ""

    def read(self, name):
        """Return the text of a file, or "" when it is not there."""
        if name not in self.kept:
            if self.commit:
                text = self.git("show", f"{self.commit}:{name}") if name in self.names else ""
            else:
                path = self.root / name
                text = path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""
            self.kept[name] = text.lstrip("\ufeff")
        return self.kept[name]

    def match(self, pattern):
        """Return the names of the files that fit a pattern."""
        if self.commit:
            return sorted(n for n in self.names if fnmatch.fnmatchcase(n, pattern))
        return sorted(p.relative_to(self.root).as_posix() for p in self.root.glob(pattern) if p.is_file())


def squeeze(text, kind=""):
    """Return code with no comment lines and with single spaces, so that a new comment changes no fingerprint."""
    if kind in COMMENTS:
        text = COMMENTS[kind].sub("", text)
    return " ".join(text.split())


def on_page(text):
    """Return what a person can see and use on a page.

    Args:
        text: the HTML.

    Returns:
        {"control KEY" or "text ID": (its name or text with its attributes, code that it calls, ids of the elements round it)}. The key of a
        control is the id, else a data attribute, else the name; "+" makes a second one different.
    """
    page = Page()
    page.feed(re.sub(r"(?is)<(script|style)\b.*?</\1>", "", text))
    out = {}
    for node in page.found:
        attrs = node["attrs"]
        label = page.labels.get(attrs.get("id"), {}).get("text", "")
        name = " | ".join(x for x in [squeeze(node["text"]), squeeze(label), *(squeeze(attrs.get(k, "")) for k in LABEL_KEYS)] if x)
        data = [f"{k}={v}" for k, v in attrs.items() if k.startswith("data-") and v and k not in LABEL_KEYS]
        key = "control " + (attrs.get("id") or (data[0] if data else name or node["tag"]))
        while key in out:
            key += "+"
        rest = " ".join(f"{k}={squeeze(v)}" for k, v in sorted(attrs.items()) if k not in LOOKS and k not in LABEL_KEYS)
        out[key] = (f"{name}\t{rest}", " ".join(v for k, v in attrs.items() if k.startswith(("data-on-", "onclick"))), node["inside"])
    for ids, words in page.texts.items():
        key = "text " + (ids[-1] if ids else "")
        out[key] = (squeeze(out.get(key, ("",))[0] + " " + words), "", list(ids))
    return out


def blocks(text, start):
    """Find the blocks that a pattern starts, outermost first.

    Args:
        text: the code.
        start: a pattern for the first line, with the groups indent and name.

    Returns:
        [(from, to, name)]. A block ends at a brace with the same indent as its first line.
    """
    out, after = [], 0
    for m in start.finditer(text):
        if m.start() < after:
            continue
        line = m.group(0)
        if "{" in line and line.count("{") == line.count("}"):
            after = m.end()
        else:
            end = re.compile("^" + m.group(1) + r"\}", re.M).search(text, m.end())
            if not end:
                continue
            after = end.end()
        out.append((m.start(), after, m.group(2)))
    return out


def cut(name, text, kind):
    """Cut one code file into its functions, its bridge routes and the rest.

    Args:
        name: the file name.
        text: the code.
        kind: "js" or "ps".

    Returns:
        {part name: code}.
    """
    out, rest, at = {}, [], 0
    for lo, hi, fn in blocks(text, STARTS[kind]):
        rest.append(text[at:lo])
        body, at = text[lo:hi], hi
        if kind == "ps":
            keep, pos = [], 0
            for a, b, route in blocks(body, ARM):
                keep.append(body[pos:a])
                out[f"{name}#{route}"] = out.get(f"{name}#{route}", "") + squeeze(body[a:b], kind)
                pos = b
            body = "".join(keep) + body[pos:]
        out[f"{name}#{fn}"] = out.get(f"{name}#{fn}", "") + squeeze(body, kind)
    rest.append(text[at:])
    out[f"{name}#(rest)"] = squeeze("".join(rest), kind)
    return out


def parts_of(files, plan):
    """Cut the shipped app into parts.

    Args:
        files: the Files.
        plan: the parsed features file.

    Returns:
        (parts {name: text}, calls {part of the page: code that it calls}, inside {part of the page: ids round it}).
    """
    parts, calls, inside = {}, {}, {}
    for key, (name, code, round_it) in on_page(files.read(plan["page"])).items():
        parts[key], calls[key], inside[key] = name, code, round_it
    names = [n for p in plan.get("code", []) for n in files.match(p)]
    manifest = files.read("scripts/paste_bundles.json")
    for bundle in json.loads(manifest).get("bundles", []) if manifest and plan.get("bundles", True) else []:
        names += [f["src"] for f in bundle.get("files", []) if not f["src"].endswith(".html")]
    skip = [*plan.get("not_app", {}), *(p + "/*." + k for p in PLACES for k in OWN_FILES)]
    for name in dict.fromkeys(names):
        if any(fnmatch.fnmatchcase(name, p) for p in skip):
            continue
        kind, text = KINDS.get(pathlib.PurePosixPath(name).suffix, ""), files.read(name)
        if kind:
            parts.update(cut(name, text, kind))
            continue
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if isinstance(data, dict):
            parts.update({f"{name}@{k}": json.dumps(v, sort_keys=True, ensure_ascii=False) for k, v in data.items()})
        else:
            parts[name] = squeeze(text)
    return parts, calls, inside


def named(part, feature, inside):
    """Say how well a feature names a part itself: 0 is not at all, and the element nearest to a control has the highest number."""
    if part in inside:
        ids, key = inside[part], part.partition(" ")[2]
        return max([len(ids) + 1 if fnmatch.fnmatchcase(key, p) else ids.index(p[1:]) + 1 if p[0] == "#" and p[1:] in ids else 0
                    for p in feature.get("controls", [])], default=0)
    where, _, inner = part.partition("#")
    if inner.startswith("/api/"):
        return any(fnmatch.fnmatchcase(inner, p) for p in feature.get("routes", []))
    return any(fnmatch.fnmatchcase(part, p) or fnmatch.fnmatchcase(re.split("[#@]", where)[0], p) for p in feature.get("code", []))


def links(parts, calls):
    """Return which functions each part uses: {part: set of parts}.

    Args:
        parts: {name: text}.
        calls: the code that a control calls.

    Returns:
        The links by the name of a function, the id of a control and the address of a route.
    """
    by_name, by_route, users = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
    for part in parts:
        inner = part.partition("#")[2]
        if inner.startswith("/api/"):
            by_route[inner].add(part)
        elif inner and inner != "(rest)":
            by_name[inner].add(part)
    out = collections.defaultdict(set)
    ids = {p[8:]: p for p in parts if p.startswith("control ")}
    for part, text in parts.items():
        code = calls.get(part, text)
        for word in set(WORD.findall(code)):
            out[part] |= by_name.get(word, set())
            if word in ids:
                users[ids[word]].add(part)
        for route in set(ROUTE.findall(code)):
            out[part] |= by_route.get(route, set())
        out[part].discard(part)
    for control, who in users.items():     # a function that names a control belongs to it; one that names many is shared code
        out[control] |= {w for w in who if not w.endswith("(rest)")}
    return out


def owners(parts, calls, inside, features, common=()):
    """Give each part to the features that use it.

    Args:
        parts: {name: text}.
        calls: the code that a control calls.
        inside: the ids of the elements round a control.
        features: {id: feature}.
        common: patterns of the routes that each screen uses.

    Returns:
        ({entry: set of parts}, parts that a person must give to a feature, patterns that find nothing).
    """
    use, reach = links(parts, calls), collections.defaultdict(set)
    own = {}
    for part in parts:
        fit = {f: named(part, x, inside) for f, x in features.items()}
        best = max(fit.values(), default=0)
        own[part] = {f for f, n in fit.items() if n and n == best}
    for feature in features:
        step = {p for p, who in own.items() if feature in who}
        seen = set(step)
        for _ in range(NEAR):
            step = {q for p in step for q in use[p] if not own[q] and q not in inside} - seen
            seen |= step
        for part in seen:
            reach[part].add(feature)
    out = {f: set() for f in [*features, SHARED]}
    for part in parts:
        who = own[part] or (reach[part] if len(reach[part]) < SHARED_AT else set())
        for f in who or {SHARED}:
            out[f].add(part)
    lone = sorted(p for p in out[SHARED] if p.startswith("control ")
                  or "#/api/" in p and not any(fnmatch.fnmatchcase(p.partition("#")[2], c) for c in common))
    dead = []
    for f, x in features.items():
        for key, make in (("controls", lambda p: {"controls": [p]}), ("routes", lambda p: {"routes": [p]}), ("code", lambda p: {"code": [p]})):
            dead += [(f, p) for p in x.get(key, []) if not any(named(part, make(p), inside) for part in parts)]
    return out, lone, dead


def sentences(files, stem):
    """Return the texts of the tutorials: {"tutorial.step": [sentences]}.

    Args:
        files: the Files.
        stem: the path of the features file without its ending.

    Returns:
        The steps of <slug>.tutorial.json, and the steps of the older tour as tour.1, tour.2 and so on.
    """
    out = {}
    tour = json.loads(files.read(stem + ".manifest.json") or "{}").get("tutorialSteps", [])
    for no, step in enumerate(tour, 1):
        out[f"tour.{no}"] = [str(step[k]) for k in ("heading", "body", "hint") if step.get(k)]
    for tutorial in json.loads(files.read(stem + ".tutorial.json") or "{}").get("tutorials", []):
        for step in tutorial["steps"]:
            say = step.get("say", {})
            texts = [step.get("title", ""), *(say.values() if isinstance(say, dict) else [say]), *(step.get(k, "") for k in ("why", "after", "skip"))]
            out[f"{tutorial['id']}.{step['id']}"] = [t for t in texts if t]
    return out


def print_of(parts, names, taught, texts=()):
    """Return the fingerprint of an entry.

    Args:
        parts: {name: text}.
        names: the parts of the entry.
        taught: false for a feature with no step: then only what a person can see counts, so a new button asks again.
        texts: the sentences of the entry.

    Returns:
        16 hexadecimal digits.
    """
    if not taught:
        names = [n for n in names if n.startswith("control ") or DRAWS.search(parts[n])]
    text = "\n".join([*(f"{n}\t{parts[n]}" for n in sorted(names)), *texts])
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:16]


class App:
    """One app page: its features, parts, sentences and answers."""

    def __init__(self, files, plan_name):
        """Read and cut the app.

        Args:
            files: the Files.
            plan_name: the path of the features file.
        """
        self.files, self.stem = files, plan_name[: -len(".features.json")]
        self.plan = json.loads(files.read(plan_name))
        frame = {"name": "The frame of each app", "none": "Anax makes the frame, and it is the same in each app", "controls": list(FRAME_CONTROLS)}
        self.features = {**self.plan["features"], FRAME: frame}
        self.parts, calls, self.inside = parts_of(files, self.plan)
        self.own, self.lone, dead = owners(self.parts, calls, self.inside, self.features, self.plan.get("shared", []))
        self.dead = [(f, p) for f, p in dead if f != FRAME]
        self.say = sentences(files, self.stem)
        self.lock_name = self.stem + ".tutorial-lock.json"
        self.lock = json.loads(files.read(self.lock_name) or "{}")

    def steps(self, entry):
        """Return the steps of an entry; the shared code has all of them."""
        return list(self.say) if entry == SHARED else self.features[entry].get("steps", [])

    def texts(self, entry):
        """Return the sentences of an entry, each step on one line; the shared code has none of its own."""
        return [] if entry == SHARED else [f"{s}: {' / '.join(self.say.get(s, []))}" for s in self.steps(entry)]

    def print(self, entry):
        """Return the fingerprint of an entry now."""
        return print_of(self.parts, self.own[entry], entry == SHARED or bool(self.steps(entry)), self.texts(entry))

    def stale(self):
        """Return the entries whose fingerprint has no answer."""
        read = self.lock.get("read", {})
        same = self.lock.get("method") == METHOD
        return [e for e in self.own if not same or read.get(e, {}).get("print") != self.print(e)]


def changed(app, base, entry):
    """Return the names of the parts of an entry that are not as in the base commit: "new", "gone" or "changed".

    Args:
        app: the App now.
        base: the App of the base commit, or None.
        entry: a feature, or SHARED.

    Returns:
        [text].
    """
    if base is None:
        return []
    old = base.own.get(entry, set())
    out = [f"{'changed' if p in base.parts else 'new'}: {p}" for p in sorted(app.own[entry]) if base.parts.get(p) != app.parts[p]]
    out += [f"gone: {p}" for p in sorted(old - set(app.parts))]
    return out + ([f"new text: {t.partition(':')[0]}" for t in app.texts(entry) if t not in base.texts(entry)] if entry in base.own else [])


def base_app(files, plan_name):
    """Return the App of the commit where this branch left origin/main, or None."""
    commit = files.git("merge-base", "HEAD", "origin/main").strip()
    if not commit:
        return None
    old = Files(files.root, commit)
    if not old.read(plan_name):
        old.kept[plan_name] = files.read(plan_name)     # the first change with a list: compare with the code before it
    return App(old, plan_name)


def list_faults(app):
    """Return the faults of the features file itself, and the parts with no feature.

    Args:
        app: the App.

    Returns:
        [text].
    """
    if not app.files.read(app.plan["page"]):
        return [f"there is no page {app.plan['page']}: correct \"page\" in {app.stem}.features.json"]
    out = [f"new in the app, in no feature: {p}. Name it in a feature of {app.stem}.features.json" for p in app.lone]
    out += [f"feature {f!r}: {p!r} finds nothing in the app. It is gone or has a new name: correct the feature and its sentences" for f, p in app.dead]
    taught = set()
    for f, x in app.features.items():
        steps, reason = x.get("steps", []), str(x.get("none", ""))
        taught |= set(steps)
        if bool(steps) == bool(reason):
            out.append(f"feature {f!r}: give its tutorial steps, or \"none\" with a reason")
        if reason and len(reason.split()) < MIN_REASON_WORDS:
            out.append(f"feature {f!r}: \"none\" needs a reason that a reader understands")
        out += [f"feature {f!r}: there is no step {s!r} in the tutorials" for s in steps if s not in app.say]
    out += [f"step {s!r} is in no feature: say which feature it teaches" for s in app.say if s not in taught]
    known = html.unescape(squeeze(" ".join(app.parts.values())))
    page = " ".join(app.parts[p].partition("\t")[0] for p in app.inside)
    for step, texts in app.say.items():
        for name in re.findall(r"<b>(.*?)</b>", " ".join(texts)):
            words = html.unescape(name)
            # on the page, a tag can divide a name: "Open Details (<u>F2</u>)" is "Open Details ( F2 )" here
            loose = r"\s*".join(re.escape(c) for c in "".join(words.split()))
            exact = re.escape(words)
            if app.plan.get("title_case"):      # the page shows the text 'Add row' of the code as "Add Row"
                exact = re.sub(r"(?<=[ (-])([A-Za-z])", lambda m: f"[{m[1].upper()}{m[1].lower()}]", words)
                exact = "".join(x if i % 2 else re.escape(x) for i, x in enumerate(re.split(r"(\[[A-Z][a-z]\])", exact)))
            if "{" not in name and not any(re.search(rf"(?<!\w){want}(?!\w)", where) for want, where in ((exact, known), (loose, page))):
                out.append(f"step {step!r}: the app has no text {name!r}")
    return out


def check(root):
    """Check each app page of a folder.

    Args:
        root: the folder.

    Returns:
        0 for a pass, 1 for a finding.
    """
    files, bad, count = Files(root), [], 0
    plans = [n for place in PLACES for n in files.match(place + "/*.features.json")]
    main = Files(root, "origin/main") if files.git("rev-parse", "--verify", "-q", "origin/main") else None
    bad += [f"{n} is on main and not here. The list of the features must stay" for place in PLACES
            for n in (main.match(place + "/*.features.json") if main else []) if n not in plans]
    skipped = {}
    for name in plans:
        app = App(files, name)
        skipped.update({f"{name.rpartition('/')[0]}/{slug}": why for slug, why in app.plan.get("other_pages", {}).items()})
        bad += list_faults(app)
        stale, base = app.stale(), None
        if stale:
            base = base_app(files, name)
        for entry in stale:
            bad.append(stale_text(app, base, entry))
        count += len(app.say)
        for f, x in app.features.items():
            if x.get("none"):
                print(f"NOTE  no tutorial for {f!r}: {x['none']}")
    pages = [n[: -len(".manifest.json")] for place in PLACES for n in files.match(place + "/*.manifest.json")]
    pages = [p for p in pages if p + ".features.json" not in plans]
    bad += [f"{p}: this page has no features file. Make {p}.features.json, or name the page in \"other_pages\" with a reason"
            for p in pages if plans and len(str(skipped.get(p, "")).split()) < MIN_REASON_WORDS]
    for p in pages:
        if p in skipped:
            print(f"NOTE  no tutorial for the page {p}: {skipped[p]}")
    for line in bad:
        print("FAIL  " + line)
    if not plans and not bad:
        print("WARN  no app/src/<slug>.features.json: nobody checks if the tutorial of this app is true")
        return 0
    print("TUTORIAL " + (f"FAIL ({len(bad)})" if bad else f"PASS: {count} steps, each true to the app by its last answer"))
    return 1 if bad else 0


def stale_text(app, base, entry):
    """Return the message for a changed entry: its changed parts, its sentences and the command.

    Args:
        app: the App now.
        base: the App of the base commit, or None.
        entry: a feature, or SHARED.

    Returns:
        The message, on some lines.
    """
    name = "code that many features use" if entry == SHARED else app.features[entry]["name"]
    what = changed(app, base, entry)
    lines = [f"{entry!r} ({name}) changed. Read its sentences, correct what is not true now, then answer."]
    lines += ["      " + x for x in what[:SHOWN_PARTS]] + ([f"      and {len(what) - SHOWN_PARTS} more"] if len(what) > SHOWN_PARTS else [])
    if entry != SHARED:
        lines += ["      " + t for t in app.texts(entry)]
    lines.append(f"      python3 scripts/check_tutorial.py --read {entry} --note \"what changed, and why each sentence is true\"")
    return "\n".join(lines)


def answer(root, entry, note):
    """Write the answer for one entry.

    Args:
        root: the folder.
        entry: a feature, or SHARED.
        note: why its sentences are true.

    Returns:
        0 when written, 1 when not.
    """
    files, known = Files(root), False
    for name in [n for place in PLACES for n in files.match(place + "/*.features.json")]:
        app = App(files, name)
        known = known or entry in app.own
        if entry not in app.own or entry not in app.stale():     # two pages can have the same entry, for example "shared": the next call takes the next page
            continue
        if len(note.split()) < MIN_NOTE_WORDS:
            print("FAIL  the note must say what changed, and why the sentences are true")
            return 1
        read = app.lock.get("read", {}) if app.lock.get("method") == METHOD else {}
        read = {e: read[e] for e in read if e in app.own}
        read[entry] = {"print": app.print(entry), "note": note}
        text = json.dumps({"method": METHOD, "read": dict(sorted(read.items()))}, indent=1, ensure_ascii=False) + "\n"
        (pathlib.Path(root) / app.lock_name).write_text(text, encoding="utf-8")
        print(f"TUTORIAL {entry}: answer saved in {app.lock_name}. Another page of this app can have {entry!r} too: run the check again")
        return 0
    print(f"FAIL  {entry!r} did not change: there is nothing to answer" if known else f"FAIL  no feature {entry!r}")
    return 1


def show(root, entry):
    """Print the parts and the sentences of one entry; return 0, or 1 when no app has it."""
    files, found = Files(root), 1
    for name in [n for place in PLACES for n in files.match(place + "/*.features.json")]:
        app = App(files, name)
        if entry in app.own:
            print("\n".join([*sorted(app.own[entry]), *app.texts(entry)]))
            found = 0
    return found


def main():
    """Run the check, one command or the self-test.

    Returns:
        The exit code.
    """
    ap = argparse.ArgumentParser(description="Stop a change until the tutorial says the same as the app.")
    ap.add_argument("folder", nargs="?", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--read")
    ap.add_argument("--note", default="")
    ap.add_argument("--show")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")     # a sentence can have a letter that the Windows console does not know
    if args.test:
        import check_tutorial_test
        return check_tutorial_test.run()
    if args.show:
        return show(args.folder, args.show)
    if args.read:
        return answer(args.folder, args.read, args.note)
    return check(args.folder)


if __name__ == "__main__":
    sys.exit(main())
