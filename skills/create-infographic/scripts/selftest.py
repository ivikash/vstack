#!/usr/bin/env python3
"""Prove the drawing program and the checker: every rule has a deliberately broken sample.

Usage:
    python3 selftest.py [--keep DIR]

Model-free. Draws a small green sample that must pass, then one broken sample per rule and per
sub-check that must fail with that rule (rules 1 to 7, 15 and 16 by both methods, geometry and
pixels). Also runs:

  refused content     content and sources files that draw.py must refuse with exit code 2 and one
                      line that names the place: wrong types, characters the font cannot draw,
                      control characters, more than a limit allows
  no early picture    a run that crashes or is stopped leaves no infographic.png and no report
  tampered geometry   a broken picture with a clean geometry file, and a picture edited after it
                      was drawn with clean geometry and masks: the pixel method alone must fail both
  cannot be drawn     a content file whose arrows must cross: five attempts, then
                      infographic.FAILED.png, no infographic.png, exit code 1
  fixtures            every folder under ../fixtures passes as stored and passes when drawn again,
                      also after the footer in settings.json is changed

Prints one line per case, then one line per fix of the two fix rounds of 12/22/2026 with its
cases (`fix N` for the first round, `fix 3.N` for the round after the second review). Exit code 0
only when every case behaves as required. --keep DIR keeps the sample folders.
"""
import argparse
import ast
import contextlib
import copy
import hashlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True   # keep the skill folder free of cache files

import check   # noqa: E402
import draw    # noqa: E402
from PIL import Image, ImageDraw   # noqa: E402

SETTINGS = draw.load_settings()
BOTH = {"geometry", "pixels"}
OTHER_FOOTER = "Not " + SETTINGS["footer"]


def flow(title, text, labels, edges, example=None):
    card = {"type": "flow", "title": title, "text": text,
            "nodes": [dict({"id": f"n{i}", "label": s}, **({"emphasis": True} if i == 1 else {})) for i, s in enumerate(labels, 1)],
            "edges": [{"from": f"n{a}", "to": f"n{b}"} for a, b in edges]}
    if example:
        card["example"] = example
    return card


def page(title, subtitle, cards, examples=False, **more):
    return dict({"title": title, "subtitle": subtitle, "takeaway": subtitle, "examples": examples,
                 "sections": [{"label": "PATTERNS", "tag": "selftest", "cards": cards}]}, **more)


GREEN = page(["Two Ways to Call", "a Language Model"], "A loop repeats. A chain runs once.", [
    flow("ReAct", "Decide, use a tool, read the result, repeat.", ["Decide", "Tool", "Observe"], [(1, 2), (2, 3), (3, 1)],
         "answer a question by calling a Wikipedia API."),
    flow("Prompt Chaining", "Each call feeds the next in a fixed order.", ["Extract", "Summarize", "Format"], [(1, 2), (2, 3)],
         "write marketing copy, then translate it."),
], examples=True)
ROWS = {"rows": [
    {"id": "ReAct", "claim": "answer a question by calling a Wikipedia API", "url": "https://arxiv.org/abs/2210.03629",
     "quote": "ReAct overcomes issues of hallucination and error propagation prevalent in chain-of-thought reasoning by interacting with a simple Wikipedia API",
     "verdict": "correct"},
    {"id": "Prompt Chaining", "claim": "write marketing copy, then translate it",
     "url": "https://www.anthropic.com/engineering/building-effective-agents",
     "quote": "Generating Marketing copy, then translating it into a different language.", "verdict": "correct"},
]}
NO_SOURCES = {"rows": []}


def digest(content):
    """The read stamp of a content file, written out here as the shared contract defines it."""
    obj = {key: value for key, value in content.items() if key not in ("palette", "font")}
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def read_by(content, rows=None):
    """The sources of a content file with the stamp of a second reader who read exactly that content."""
    return dict(copy.deepcopy(rows or ROWS), read={"content_sha256": digest(content), "posts_sha256": ""})


SOURCES = read_by(GREEN)
# Two boxes on the left, two on the right, and each arrow goes to the box on the other row.
CROSSED = page(["A Diagram That", "Cannot Be Drawn Clean"], "Two arrows that must cross.", [
    flow("Crossed Wires", "Each box on the left feeds the box on the other row.", ["A", "B", "C", "D"], [(1, 4), (2, 3)]),
    {"type": "text", "title": "Why it fails", "text": "The two arrows cross between the columns. No arrangement of the boxes can part them."},
])
# The tester's card: an arrow that skips a box, a return, and a second card with two-way arrows.
SKIPPING = page(["Moving House", "in One Weekend"], "Packing can skip loading.", [
    flow("Skip and return", "Packing can skip loading, and driving returns.", ["Pack", "Load", "Drive"], [(1, 2), (2, 3), (1, 3), (3, 1)]),
    flow("Two ways", "Each stop talks to the next and back.", ["Pack", "Load", "Drive"], [(1, 2), (2, 1), (2, 3), (3, 2)]),
])
ONE_CARD = page(["A Year in", "the Vegetable Garden"], "Two loops run inside one season.", [
    flow("Sow to compost", "Compost feeds the next sowing. Harvest sends you back to tend.", ["Sow", "Tend", "Harvest", "Compost"],
         [(1, 2), (2, 3), (3, 4), (4, 1), (3, 2)]),
])
TEXTY = page(["Bread", "Without Kneading"], "Time does the work.", [
    {"type": "text", "title": "Mix and wait", "text": "Mix flour, water, salt and yeast in a wide bowl until no dry flour is left. Cover the bowl and leave it on the counter for twelve hours. The dough doubles in size and smells sour."},
    {"type": "text", "title": "Bake in a pot", "text": "Heat a heavy pot with its lid in the oven for thirty minutes. Tip the dough into the hot pot, close the lid and bake for forty minutes. Lift the lid for the last ten minutes so the crust turns brown."},
])
FIVE_TYPES = page(["Five Card Types"], "Each one carries an example.", [
    flow("Flow", "Boxes and arrows.", ["One", "Two", "Three"], [(1, 2), (2, 3)], "one step feeds the next."),
    {"type": "text", "title": "Text", "text": "A title and a paragraph.", "example": "a plain card."},
    {"type": "steps", "title": "Steps", "text": "One line per step.", "steps": ["First", "Second"], "example": "two steps in order."},
    {"type": "stat", "title": "Stat", "text": "One big number.", "value": "5", "label": "attempts", "example": "five attempts."},
    {"type": "compare", "title": "Compare", "text": "Two lists.", "left": {"label": "Left", "items": ["One"]},
     "right": {"label": "Right", "items": ["Two"]}, "example": "left against right."},
], examples=True)


def dump(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        if isinstance(obj, str):
            f.write(obj)      # a file that is deliberately not what it should be
        else:
            json.dump(obj, f, indent=1)
            f.write("\n")


def changed(fn):
    """A copy of the green content with one thing changed."""
    c = copy.deepcopy(GREEN)
    fn(c)
    return c


def el(scene, id):
    return next(e for e in scene["elements"] if e["id"] == id)


def move_card(scene, cid, dx, dy):
    for e in scene["elements"]:
        if e["card"] == cid:
            draw.shift(e, dx, dy)


def quiet(fn, *args):
    """Call a command-line entry point. Returns its exit code and everything it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = fn(*args)
    return code, out.getvalue()


def left_over(folder):
    return sorted(f for f in os.listdir(folder) if f not in ("content.json", "sources.json"))


class Run:
    def __init__(self, root):
        self.root = root
        self.rows = []
        self.failed = 0
        self.rules = set()
        self.fixes = {}

    def folder(self, name, content=None, sources=None):
        path = os.path.join(self.root, name)
        os.makedirs(path)
        if content is not None:
            dump(os.path.join(path, "content.json"), content)
        if sources is not None:
            dump(os.path.join(path, "sources.json"), sources)
        return path

    def drawn(self, name, mutate=None, content=GREEN, settings=SETTINGS, sources=None):
        """Draw `content` once (no redraw loop), with the scene changed by `mutate` before it is rendered."""
        folder = self.folder(name, content, sources or (read_by(content) if content["examples"] else NO_SOURCES))
        scene = draw.build(content, settings, 1)
        if mutate:
            mutate(scene)
        draw.write(scene, folder)
        return folder

    def copy(self, name, src, change=None):
        folder = os.path.join(self.root, name)
        shutil.copytree(src, folder)
        if change:
            change(folder)
        return folder

    def note(self, ok, label, name, text, fix=None):
        self.failed += 0 if ok else 1
        for f in fix if isinstance(fix, (list, tuple)) else [fix] if fix else []:
            self.fixes.setdefault(f, []).append(name)
        self.rows.append(f"{'ok  ' if ok else 'BAD '} {label:<9} {name}: {text}")
        print(self.rows[-1], flush=True)
        return ok

    def must_fail(self, rule, name, what, folder, methods, fix=None, none_by=(), settings=SETTINGS, saying=""):
        """The folder must fail `rule` by every method in `methods` with a finding that holds
        `saying`, and have no finding by `none_by`."""
        report = check.check_folder(folder, settings=settings)
        got = {f["method"] for f in report["findings"] if f["rule"] == rule and saying in f["detail"]}
        stray = sorted({f["method"] for f in report["findings"]} & set(none_by))
        ok = report["result"] == "fail" and methods <= got and not stray
        seen = ", ".join(sorted(got)) or "nothing"
        text = f"{what}: {'failed' if methods <= got else 'NOT FAILED'} by {seen}"
        if not methods <= got:
            text += f", required {', '.join(sorted(methods))}"
        if none_by:
            text += f", {'no' if not stray else 'UNEXPECTED'} finding by {', '.join(none_by)}"
        self.rules.add(rule)
        self.note(ok, f"rule {rule}", name, text, fix)
        return report

    def must_refuse(self, name, what, content, sources, expect, fix, check_code=2):
        """draw.py must end with exit code 2, name the place, print no traceback and leave nothing."""
        folder = self.folder(name, content, sources)
        code, out = quiet(draw.main, [folder])
        left = left_over(folder)
        ccode, cout = quiet(check.main, [folder])
        said = [line for line in out.splitlines() if line.startswith("draw: ")]
        ok = (code == 2 and ccode == check_code and "Traceback" not in out + cout and not left
              and bool(said) and all(any(e in line for line in said) for e in expect))
        first = said[0][6:110] if said else out.strip()[:110]
        self.note(ok, "refused", name, f"{what}: draw.py exit {code}, check.py exit {ccode}, {len(left)} files left, says {first!r}", fix)


def interior_runs(folder):
    """The length of every run between two bends of every arrow, read straight from geometry.json."""
    runs = []
    for e in draw.load_json(os.path.join(folder, "geometry.json"))["elements"]:
        if e["cls"] == "arrow":
            p = e["points"]
            runs += [abs(p[i + 1][0] - p[i][0]) + abs(p[i + 1][1] - p[i][1]) for i in range(1, len(p) - 2)]
    return runs


def stored_settings(folder, live=None):
    """The live settings with the footer a stored fixture was drawn with."""
    return dict(live or SETTINGS, footer=draw.load_json(os.path.join(folder, "geometry.json"))["footer"])


def stored_check(folder, live):
    """Check a stored fixture for a user whose settings are `live`. A fixture carries the footer
    it was drawn with, so it is held to that footer and not to the one in settings.json."""
    return check.check_folder(folder, settings=stored_settings(folder, live), write=False)


def reaches(tree, start):
    """The module-level functions a function of check.py calls or names, directly or not."""
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    seen, todo = set(), [start]
    while todo:
        name = todo.pop()
        if name in seen or name not in funcs:
            continue
        seen.add(name)
        todo += [n.id for n in ast.walk(funcs[name]) if isinstance(n, ast.Name)]
    return seen - {start}


def cases(run):
    green = run.folder("green", GREEN, SOURCES)
    code = draw.run(green, say=lambda *a: None)
    report = check.check_folder(green, settings=SETTINGS)
    run.note(code == 0 and report["result"] == "pass" and report["finding_count"] == 0, "green", "clean-sample",
             f"exit code {code}, {report['summary']}, {sum(report['tests'].values())} measurements, {report['empty_share']:.0%} of the page empty")

    # ---- rule 1
    def cross(s):
        a, n1, top = el(s, "c1.e3"), el(s, "c1.n1")["rect"], el(s, "c1.n2")["rect"]
        gx = (n1[2] + top[0]) / 2
        a["points"] = a["points"][:2] + [[gx, a["points"][1][1]], [gx, n1[1] - 8]]
    run.must_fail(1, "arrows-cross", "the back arrow is drawn up through a forward arrow", run.drawn("r01-arrows-cross", cross), BOTH)

    def share(s):
        a, e1 = el(s, "c1.e3"), el(s, "c1.e1")
        gx = (e1["points"][0][0] + e1["points"][-1][0]) / 2
        a["points"] = a["points"][:2] + [[gx, a["points"][1][1]], [gx, e1["points"][0][1]], list(e1["points"][0])]
    run.must_fail(1, "arrows-share-a-point", "two arrows use one point of a box", run.drawn("r01-arrows-share", share), BOTH)

    def short(s):
        el(s, "c1.e1")["points"][-1][0] -= 8
    run.must_fail(1, "arrow-end-off-box", "an arrow stops 8 px before its box", run.drawn("r01-arrow-end-off-box", short), BOTH, fix=16)

    # ---- rule 2
    def through(s):
        a, n3 = el(s, "c1.e1"), el(s, "c1.n3")["rect"]
        a["points"] = [a["points"][0], [n3[0], a["points"][0][1]]]
        a["dst"] = "c1.n3"
    broken2 = run.drawn("r02-arrow-through-box", through)
    run.must_fail(2, "arrow-through-box", "an arrow from the first box to the third runs through the second", broken2, BOTH)

    def leaves(s):
        a, card = el(s, "c1.e3"), el(s, "c1")["rect"]
        a["points"][1][1] = a["points"][2][1] = card[3] + 10
    run.must_fail(2, "arrow-leaves-card", "the channel of the back arrow is moved below its card", run.drawn("r02-arrow-leaves-card", leaves), BOTH, fix=16)

    def into(s):
        el(s, "c1.e1")["points"][-1][0] += 14
    run.must_fail(2, "arrow-into-own-box", "an arrow runs 14 px into the box it ends at", run.drawn("r02-arrow-into-own-box", into), BOTH, fix=16)

    # ---- rule 3
    def on_text(s):
        a, t = el(s, "c1.e3"), el(s, "c1.d1")
        draw.shift(t, 0, a["points"][1][1] - (t["rect"][1] + t["rect"][3]) / 2)
    run.must_fail(3, "arrow-through-text", "the description is moved onto the back arrow", run.drawn("r03-arrow-through-text", on_text), BOTH)

    # ---- rule 4
    def spill(s):
        n2 = el(s, "c1.n2")["rect"]
        draw.shift(el(s, "c1.lb2"), (n2[2] - n2[0]) * 0.6, 0)
    run.must_fail(4, "text-spills", "a box label is moved half out of its box", run.drawn("r04-text-spills", spill), BOTH)

    # ---- rule 5
    def boxes(s):
        n1, n2 = el(s, "c1.n1")["rect"], el(s, "c1.n2")
        dx = -(n2["rect"][0] - n1[2] - 1)
        draw.shift(n2, dx, 0)
        draw.shift(el(s, "c1.lb2"), dx, 0)
    run.must_fail(5, "boxes-touch", "the second box is moved to one pixel from the first", run.drawn("r05-boxes-touch", boxes), BOTH)

    def cards(s):
        move_card(s, "c2", 0, -(el(s, "c2")["rect"][1] - el(s, "c1")["rect"][3] + 10))
    run.must_fail(5, "cards-overlap", "the second card is moved onto the first", run.drawn("r05-cards-overlap", cards), BOTH)

    def box_out(s):
        n3, card = el(s, "c1.n3"), el(s, "c1")["rect"]
        dx = card[2] - n3["rect"][2] + 10
        draw.shift(n3, dx, 0)
        draw.shift(el(s, "c1.lb3"), dx, 0)
    run.must_fail(5, "box-crosses-card-edge", "the third box is moved across the right edge of its card", run.drawn("r05-box-crosses-card", box_out), BOTH, fix=16)

    def header(s):
        dy = el(s, "c1")["rect"][1] - el(s, "s1.pill")["rect"][3] + 6
        for id in ("s1.pill", "s1.label", "s1.tag"):
            draw.shift(el(s, id), 0, dy)
    run.must_fail(5, "card-on-section-header", "the section header is moved down onto the first card", run.drawn("r05-card-on-header", header), BOTH, fix=16)

    # ---- rule 6
    def footer_band(s):
        move_card(s, "c2", 0, s["footer_band"][1] + 20 - el(s, "c2")["rect"][3])
    run.must_fail(6, "into-footer-band", "the second card is moved down into the footer band", run.drawn("r06-into-footer", footer_band), BOTH)
    run.must_fail(6, "off-canvas", "the second card is moved off the right edge",
                  run.drawn("r06-off-canvas", lambda s: move_card(s, "c2", 100, 0)), BOTH)

    # ---- rule 7
    run.must_fail(7, "footer-differs", "the footer reads another name than settings.json",
                  run.drawn("r07-footer-differs", settings=dict(SETTINGS, footer=OTHER_FOOTER)), BOTH)

    def no_footer(s):
        s["elements"] = [e for e in s["elements"] if e["id"] != "footer"]
    run.must_fail(7, "footer-missing", "the footer text is not drawn", run.drawn("r07-footer-missing", no_footer), BOTH)

    def covered(s):
        f, d = el(s, "footer")["rect"], el(s, "divider")
        draw.shift(d, 0, (f[1] + f[3]) / 2 - d["rect"][1])
    run.must_fail(7, "footer-covered", "the divider line is moved across the footer text", run.drawn("r07-footer-covered", covered), BOTH)

    # ---- rule 8
    def faint(s):
        el(s, "c1.d1")["fill"] = s["colors"]["tints"][0]
    faint_folder = run.drawn("r08-low-contrast", faint)
    run.must_fail(8, "low-contrast", "the description is drawn in a tint on the white card", faint_folder, {"colours"})

    def lie(folder):
        g = draw.load_json(os.path.join(folder, "geometry.json"))
        next(e for e in g["elements"] if e["id"] == "c1.d1")["fill"] = g["colors"]["ink"]
        dump(os.path.join(folder, "geometry.json"), g)
    run.must_fail(8, "colour-not-in-picture", "geometry.json names a dark text colour the picture does not show",
                  run.copy("r08-colour-not-in-picture", faint_folder, lie), {"pixels"})

    # The Paper accent on the white card lies between the two minimums: it fails as small text and passes as large text.
    paper = dict(GREEN, palette="paper")
    accent, card_fill = check._load(os.path.join(check.SKILL, "palettes.json"))["paper"]["accent"], "FFFFFF"
    ratio = check.contrast(accent, card_fill)

    def recolour(size):
        def go(s):
            t = el(s, "c1.d1")
            t["fill"], t["size"] = s["colors"]["accent"], size
            draw.measure(t)
        return go
    run.must_fail(8, "contrast-small-between", f"14 px text in the Paper accent #{accent} on #{card_fill}, {ratio:.2f}:1, between 3:1 and 4.5:1",
                  run.drawn("r08-contrast-small", recolour(14), content=paper), {"colours"}, fix=13)
    large = check.check_folder(run.drawn("r08-contrast-large", recolour(24), content=paper), settings=SETTINGS)
    run.note(3.0 <= ratio < 4.5 and not any(f["rule"] == 8 for f in large["findings"]), "rule 8", "contrast-large-same-colours",
             f"the same colours at 24 px, {ratio:.2f}:1: {'passes' if not any(f['rule'] == 8 for f in large['findings']) else 'FAILS'} rule 8", 13)

    # ---- rules 9 to 14: the green folder with one thing changed
    def edit(name, fn):
        def go(folder):
            obj = draw.load_json(os.path.join(folder, name))
            fn(obj)
            dump(os.path.join(folder, name), obj)
        return go

    def write(name, text):
        return lambda folder: dump(os.path.join(folder, name), text)

    def remove(name):
        return lambda folder: os.remove(os.path.join(folder, name))

    run.must_fail(9, "unknown-palette", "the content file names a palette that does not ship",
                  run.copy("r09-palette", green, edit("content.json", lambda c: c.update(palette="neon"))), {"content"})
    run.must_fail(9, "unknown-font", "the content file names a font pair that does not ship",
                  run.copy("r09-font", green, edit("content.json", lambda c: c.update(font="space-grotesk"))), {"content"})
    run.must_fail(9, "other-font-file", "geometry.json says the picture was drawn with another font file",
                  run.copy("r09-font-file", green, edit("geometry.json", lambda g: g["fonts"][0].update(sha256="0" * 64))), {"content"})
    # the font file on disk: a copy of the skill's own files with one byte added to one font
    skill = os.path.join(run.root, "skill-copy")
    os.makedirs(skill)
    shutil.copytree(os.path.join(check.SKILL, "fonts"), os.path.join(skill, "fonts"))
    for name in ("palettes.json", "settings.json"):
        shutil.copy(os.path.join(check.SKILL, name), skill)
    with open(os.path.join(skill, "fonts", "Poppins-Medium.ttf"), "ab") as f:
        f.write(b"\0")
    real, check.SKILL = check.SKILL, skill
    try:
        run.must_fail(9, "font-file-changed-on-disk", "one byte is added to a font file of the skill folder",
                      run.copy("r09-font-on-disk", green), {"content"}, fix=16)
    finally:
        check.SKILL = real

    def small(folder):
        path = os.path.join(folder, "infographic.png")
        with Image.open(path) as im:
            im = im.resize((800, 1000))
        im.save(path)
    run.must_fail(10, "wrong-size", "the picture is resized to 800 x 1000", run.copy("r10-size", green, small), {"pixels"})

    run.must_fail(11, "unknown-card-type", "a card has the type timeline",
                  run.copy("r11-type", green, edit("content.json", lambda c: c["sections"][0]["cards"][1].update(type="timeline"))), {"content"})
    run.must_fail(11, "example-missing", "examples is true and one card has no example",
                  run.copy("r11-example-missing", green, edit("content.json", lambda c: c["sections"][0]["cards"][1].pop("example"))), {"content"})
    run.must_fail(11, "example-not-allowed", "examples is false and the cards carry examples",
                  run.copy("r11-example-extra", green, edit("content.json", lambda c: c.update(examples=False))), {"content"})

    run.must_fail(12, "example-without-source", "one example has no row in sources.json",
                  run.copy("r12-no-row", green, edit("sources.json", lambda s: s["rows"].pop())), {"content"})
    run.must_fail(12, "verdict-wrong", "the row of one example has the verdict wrong",
                  run.copy("r12-wrong", green, edit("sources.json", lambda s: s["rows"][0].update(verdict="wrong"))), {"content"})
    run.must_fail(12, "verdict-cannot-tell", "the row of one example has the verdict cannot tell",
                  run.copy("r12-cannot-tell", green, edit("sources.json", lambda s: s["rows"][1].update(verdict="cannot tell"))), {"content"})
    for name, url in (("url-two-links", "https://arxiv.org/abs/2210.03629 for the example, https://example.org/b for the loop"),
                      ("url-with-words", "see https://arxiv.org/abs/2210.03629"), ("url-not-http", "ftp://arxiv.org/abs/2210.03629")):
        run.must_fail(12, name, f"the url of one row is {url!r}",
                      run.copy(f"r12-{name}", green, edit("sources.json", lambda s, url=url: s["rows"][0].update(url=url))), {"content"}, fix=17)

    for name in ("sources.json", "geometry.json", "masks.png", "infographic.png", "content.json"):
        run.must_fail(13, f"no-{name}", f"{name} is deleted from the folder", run.copy(f"r13-no-{name}", green, remove(name)), {"files"},
                      fix=16 if name == "content.json" else None)
    # a file that exists and does not hold the expected object
    for name, text, what, code in (("content.json", "null", "null", 2), ("content.json", "[1, 2, 3]", "a list", 2),
                                   ("sources.json", "[]", "a list", 2), ("geometry.json", "null", "null", 1),
                                   ("geometry.json", '{"elements": "none"}', "an object with no drawing in it", 1)):
        case = f"{name[:-5]}-holds-{what.split()[0] if what != 'an object with no drawing in it' else 'wrong-object'}"
        rep = run.must_fail(13, case, f"{name} holds {what}", run.copy(f"r13-{case}", green, write(name, text)), {"files"}, fix=10)
        run.note("None" not in rep["summary"] and check.exit_code(rep) == code, "rule 13", case + "-summary",
                 f"the summary reads {rep['summary']!r}, exit code {check.exit_code(rep)}", 10)

    def stray(folder):
        path = os.path.join(folder, "infographic.png")
        with Image.open(path) as im:
            im = im.convert("RGB")
        ImageDraw.Draw(im).rectangle([500, 900, 560, 930], fill=(200, 30, 30))
        im.save(path)
    run.must_fail(14, "stray-paint", "a red block is painted on the picture after it was drawn", run.copy("r14-stray", green, stray), {"pixels"})
    run.must_fail(14, "content-changed", "the subtitle is edited after the picture was drawn",
                  run.copy("r14-content", green, edit("content.json", lambda c: c.update(subtitle="Edited later."))), {"files"})

    def dropped(s):
        t = el(s, "c1.d1")
        t["text"] = t["text"].rsplit(" ", 1)[0]
        draw.measure(t)
    run.must_fail(14, "word-dropped", "the last word of a description is not drawn", run.drawn("r14-word-dropped", dropped), {"files"})

    # ---- a picture edited after it was drawn: geometry.json and masks.png stay clean, only the pixels of the picture show it
    def paint_arrow(folder):
        g = draw.load_json(os.path.join(folder, "geometry.json"))
        box = next(e for e in g["elements"] if e["id"] == "c1.n2")["rect"]
        path = os.path.join(folder, "infographic.png")
        with Image.open(path) as im:
            im = im.convert("RGB")
        y = (box[1] + box[3]) / 2
        ImageDraw.Draw(im).line([(box[0] + 5, y), (box[2] - 5, y)], fill=draw.rgb(g["colors"]["accent"]), width=3)
        im.save(path)
    run.must_fail(2, "picture-edited-arrow-through-box", "an arrow is painted through a box of infographic.png, masks and geometry untouched",
                  run.copy("r02-picture-edited", green, paint_arrow), {"pixels"}, fix=9, none_by=("geometry",))

    # ---- rule 15
    def title_on_number(s):
        t, n = el(s, "c1.title"), el(s, "c1.num")
        draw.shift(t, n["rect"][0] - t["rect"][2] + 6, 0)
    run.must_fail(15, "texts-overlap", "a card title is moved onto the card number", run.drawn("r15-texts-overlap", title_on_number), BOTH)

    def text_on_box(s):
        t, n1 = el(s, "c1.d1"), el(s, "c1.n1")["rect"]
        draw.shift(t, n1[0] - t["rect"][0] - 10, n1[1] - t["rect"][1] + 4)
    run.must_fail(15, "text-on-box", "the description is moved onto a box of the diagram", run.drawn("r15-text-on-box", text_on_box), BOTH, fix=16, saying="box c1.n1")

    # ---- rule 16: a connector with a short step
    def stepped(s):
        a = el(s, "c1.e1")
        (x0, y), (x1, _) = a["points"]
        mid = (x0 + x1) / 2
        a["points"] = [[x0, y], [mid, y], [mid, y + 4], [x1, y + 4]]
    run.must_fail(16, "short-step", "a straight arrow is given a step of 4 px", run.drawn("r16-short-step", stepped), BOTH, fix=7)
    skipping = run.folder("r16-routed", SKIPPING, NO_SOURCES)
    code = draw.run(skipping, say=lambda *a: None)
    runs = interior_runs(skipping) if code == 0 else []
    run.note(code == 0 and bool(runs) and min(runs) >= check.MIN_STEP, "rule 16", "routed-without-step",
             f"a skip edge, a return and two-way arrows: exit code {code}, shortest run between two bends {min(runs or [0]):.1f} px, minimum {check.MIN_STEP} px", 7)

    # ---- rule 17: the empty share of the page
    def hollow(s):
        s["elements"] = [e for e in s["elements"] if e["card"] is None or e["cls"] in ("card", "shadow") or e.get("kind") in ("card-title", "card-number")]
    rep = run.must_fail(17, "page-mostly-empty", "both cards are drawn with a title and nothing else", run.drawn("r17-mostly-empty", hollow), {"pixels"}, fix=8)
    one = run.folder("r17-one-card", ONE_CARD, NO_SOURCES)
    code = draw.run(one, say=lambda *a: None)
    report = draw.load_json(os.path.join(one, "check-report.json"))
    run.note(code == 0 and report["empty_share"] <= check.EMPTY_LIMIT and report["zoom"] >= 1.5, "rule 17", "one-card-page-uses-the-canvas",
             f"a page with one flow card: exit code {code}, drawn {report['zoom']} times larger, {report['empty_share']:.0%} empty, "
             f"limit {check.EMPTY_LIMIT:.0%} (the broken sample is {rep['empty_share']:.0%} empty)", 8)

    # ---- numbers: false leaves the card numbers off the picture and off the check
    plain = dict(TEXTY, numbers=False)
    folder = run.folder("numbers-off", plain, NO_SOURCES)
    code = draw.run(folder, say=lambda *a: None)
    scene = draw.build(plain, SETTINGS, 1)
    run.note(code == 0 and not any(e.get("kind") == "card-number" for e in scene["elements"]), "numbers", "numbers-false-draws-no-card-number",
             f"a page with numbers false: exit code {code}, card numbers drawn {sum(e.get('kind') == 'card-number' for e in scene['elements'])}, expected 0", 8)
    run.must_fail(13, "numbers-not-boolean", "the content file sets numbers to the string no",
                  run.copy("r13-numbers", green, edit("content.json", lambda c: c.update(numbers="no"))), {"files"})

    # ---- layout: text uses the width of its card, the example strip sits at the card bottom
    scene = draw.build(TEXTY, SETTINGS, 1)
    worst = 1.0
    for cid in ("c1", "c2"):
        lines = [e["rect"][2] - e["rect"][0] for e in scene["elements"] if e["card"] == cid and e.get("kind") == "description"]
        worst = min([worst] + [w / (el(scene, cid)["rect"][2] - el(scene, cid)["rect"][0]) for w in lines[:-1]])
    run.note(worst >= 0.75, "layout", "text-wraps-to-card-width", f"the narrowest full line of a paragraph is {worst:.0%} of its card, minimum 75%", 8)
    scene = draw.build(FIVE_TYPES, SETTINGS, 1)
    gaps = {el(scene, f"c{i}")["rect"][3] - el(scene, f"c{i}.x")["rect"][3] for i in range(1, 6)}
    run.note(max(gaps) - min(gaps) < 0.7 and max(gaps) < 40, "layout", "strip-at-card-bottom",
             f"flow, text, steps, stat and compare cards: the strip ends {min(gaps):.1f} to {max(gaps):.1f} px above the card bottom", 8)

    # ---- rule 18: the house rules on the text of the image
    for name, text, what in (("banned-word-on-image", "A very robust loop that repeats.", "a card text holds the words very and robust"),
                             ("semicolon-on-image", "Decide, then act" + chr(0x3B) + " read the result.", "a card text holds a semicolon"),
                             ("long-sentence-on-image", "Decide what to do next and then use a tool and then read what the tool gave back and then decide again until the task is done at last.",
                              "a card text is one sentence of 29 words")):
        content = changed(lambda c, text=text: c["sections"][0]["cards"][0].update(text=text))
        run.must_fail(18, name, what, run.drawn(f"r18-{name}", content=content), {"style"}, fix=12)

    # ---- rule 19 and refused content: characters the font cannot draw
    def with_title(text, font="poppins"):
        return changed(lambda c: (c["sections"][0]["cards"][0].update(title=text), c.update(font=font)))
    run.must_refuse("unsupported-emoji", "a card title holds an emoji", with_title("Crème brûlée 🍮"), SOURCES,
                    ["section 1 card 1 title", "U+1F36E", "poppins"], fix=1)
    scripts = (("hindi", "नमस्ते", "inter"), ("chinese", "中文", "poppins"), ("arabic", "مرحبا", "poppins"), ("japanese", "日本語", "poppins"),
               ("greek", "Ελληνικά", "poppins"), ("emoji", "😀", "inter"))
    caught = [name for name, text, font in scripts
              if any(kind == "content" and place == "section 1 card 1 title" and f"U+{ord(text[0]):04X}" in msg
                     for kind, place, msg in check.validate_content(with_title(text, font), SETTINGS))]
    drawable = [("accents", "Crème brûlée", "poppins"), ("greek", "Ελληνικά", "inter"), ("hindi", "नमस्ते", "poppins")]
    passed = [name for name, text, font in drawable if not check.validate_content(with_title(text, font), SETTINGS)]
    run.note(len(caught) == len(scripts) and len(passed) == len(drawable), "refused", "unsupported-scripts",
             f"refused {', '.join(f'{n} in {f}' for n, _, f in scripts)} ({len(caught)} of {len(scripts)}), "
             f"accepted {', '.join(f'{n} in {f}' for n, _, f in drawable)} ({len(passed)} of {len(drawable)})", 1)
    # the coverage is read from the font file. A second method must agree: Pillow draws the empty box for a missing character
    probes = "Aéß→€नम中عの日Ε Д😀🍮🚀Ω–’≥✓"
    fonts = draw.load_json(os.path.join(check.SKILL, "fonts", "fonts.json"))["pairs"]
    differ = []
    for pair, roles in fonts.items():
        for role, spec in roles.items():
            f = check.load_font(spec, 48)
            covered = check.font_covers(os.path.join(check.SKILL, "fonts", spec["file"]))
            box = f.getmask("\U0010FFFD")
            for c in probes.replace(" ", ""):
                ink = f.getmask(c)
                drawn = not (ink.size == box.size and bytes(ink) == bytes(box))
                if drawn != (ord(c) in covered):
                    differ.append(f"{pair} {role} U+{ord(c):04X}")
    run.note(not differ, "refused", "font-coverage-is-real",
             f"{len(probes) - 1} characters in the 6 shipped weights: the character map of the font file and what Pillow draws agree"
             + ("" if not differ else f", EXCEPT {differ[:6]}"), 1)
    run.must_fail(19, "picture-with-unsupported-character", "the content of a drawn folder is given an emoji in a card title",
                  run.copy("r19-emoji", green, edit("content.json", lambda c: c["sections"][0]["cards"][0].update(title="ReAct 🚀"))), {"content"}, fix=1)
    real, check.RAQM = check.RAQM, False
    try:
        errs = check.validate_content(with_title("नमस्ते"), SETTINGS)
    finally:
        check.RAQM = real
    run.note(any("raqm" in msg for _, _, msg in errs), "refused", "joined-letters-need-raqm",
             "Hindi in Poppins on a Pillow without the raqm layout library is refused", 1)

    # ---- refused content: control characters
    run.must_refuse("newline-in-title", "a card title holds a newline", with_title("Re\nAct"), SOURCES,
                    ["section 1 card 1 title", "newline"], fix=6)
    run.must_refuse("tab-in-box-label", "a box label holds a tab",
                    changed(lambda c: c["sections"][0]["cards"][0]["nodes"][1].update(label="To\tol")), SOURCES,
                    ["section 1 card 1 box 2 label", "tab"], fix=6)

    # ---- refused content: more than a limit allows
    lim = check.LIMITS
    many = lim["boxes"] + 1
    chain = flow("Chain", "A long chain.", [f"B{i}" for i in range(1, many + 1)], [(i, i + 1) for i in range(1, many)])
    web = flow("Web", "Many arrows.", list("ABCDEFG"), [(a, b) for a in range(1, 8) for b in range(a + 1, 8)][:lim["arrows"] + 1])
    filler = {"type": "text", "title": "Card", "text": "A card."}
    for name, content, expect in (
            ("too-many-boxes", page(["Limits"], "Boxes.", [chain]), [f"holds {many} boxes, the limit is {lim['boxes']}"]),
            ("too-many-arrows", page(["Limits"], "Arrows.", [web]), [f"holds {lim['arrows'] + 1} arrows, the limit is {lim['arrows']}"]),
            ("too-many-cards", page(["Limits"], "Cards.", [filler] * (lim["cards"] + 1)), [f"holds {lim['cards'] + 1} cards, the limit is {lim['cards']}"]),
            ("too-many-steps", page(["Limits"], "Steps.", [{"type": "steps", "title": "Steps", "text": "Steps.", "steps": ["Go"] * (lim["steps"] + 1)}]),
             [f"holds {lim['steps'] + 1} steps, the limit is {lim['steps']}"]),
            ("too-long-text", page(["Limits"], "Text.", [dict(filler, text="word " * 81)]), [f"characters long, the limit is {lim['chars']}"])):
        run.must_refuse(name, "one more than the limit", content, NO_SOURCES, expect, fix=4)

    # ---- refused content: wrong types. No traceback, exit code 2, one line that names the place
    def card(fn):
        return changed(lambda c: fn(c["sections"][0]["cards"][0]))
    steps_card = {"type": "steps", "title": "Steps", "text": "Steps.", "steps": [1, 2]}
    compare_card = {"type": "compare", "title": "Compare", "text": "Lists.", "left": {"label": "Left", "items": "one"}, "right": {"label": "Right", "items": ["two"]}}
    wrong = (
        ("content-is-a-list", [1, 2, 3], "the file"),
        ("content-is-a-string", '"hello"', "the file"),
        ("content-is-not-json", "[1, 2", "cannot be read"),
        ("sections-is-an-object", changed(lambda c: c.update(sections={"label": "x"})), "sections"),
        ("section-is-a-string", changed(lambda c: c.update(sections=["one"])), "section 1"),
        ("card-is-a-string", changed(lambda c: c["sections"][0]["cards"].append("just a string")), "section 1 card 3"),
        ("card-is-null", changed(lambda c: c["sections"][0]["cards"].append(None)), "section 1 card 3"),
        ("box-is-a-string", card(lambda k: k["nodes"].__setitem__(1, "tool")), "section 1 card 1 box 2"),
        ("arrow-is-a-number", card(lambda k: k["edges"].__setitem__(0, 7)), "section 1 card 1 arrow 1"),
        ("nodes-is-an-object", card(lambda k: k.update(nodes={"a": 1})), "section 1 card 1 nodes"),
        ("title-is-a-number", changed(lambda c: c.update(title=5)), "title"),
        ("examples-is-a-string", changed(lambda c: c.update(examples="yes")), "examples"),
        ("palette-is-a-number", changed(lambda c: c.update(palette=3)), "palette"),
        ("text-is-a-list", card(lambda k: k.update(text=["a"])), "section 1 card 1 text"),
        ("type-is-a-number", card(lambda k: k.update(type=7)), "section 1 card 1 type"),
        ("steps-are-numbers", page(["Types"], "Steps.", [steps_card]), "section 1 card 1 step 1"),
        ("items-is-a-string", page(["Types"], "Lists.", [compare_card]), "section 1 card 1 left"),
    )
    for name, content, place in wrong:
        run.must_refuse(name, f"names {place!r}", content, SOURCES, [place], fix=5)
    row = SOURCES["rows"][0]
    for name, sources, place in (("sources-rows-is-a-string", {"rows": "none"}, "sources.json: the file"),
                                 ("sources-rows-are-not-objects", {"rows": ["a string", 5, None]}, "sources.json: row 1"),
                                 ("sources-verdict-is-true", {"rows": [dict(row, verdict=True), SOURCES["rows"][1]]}, "sources.json: row 1 verdict"),
                                 ("sources-is-not-json", "{", "sources.json: the file cannot be read")):
        run.must_refuse(name, f"names {place!r}", GREEN, sources, [place], fix=5)

    # ---- a picture that has not passed is never named infographic.png, and a stopped run leaves none
    folder = run.folder("never-early", CROSSED, NO_SOURCES)
    real_check, seen = check.check_folder, []

    def watching(f, **kw):
        seen.append([n for n in ("infographic.png", "check-report.json") if os.path.exists(os.path.join(f, n))])
        return real_check(f, **kw)
    check.check_folder = watching
    try:
        code = draw.run(folder, say=lambda *a: None)
    finally:
        check.check_folder = real_check
    run.note(code == 1 and len(seen) == draw.MAX_ATTEMPTS and not any(seen), "no-early", "never-named-before-a-pass",
             f"at each of the {len(seen)} checks of a failing run the folder held no infographic.png and no check-report.json", 2)

    def state(folder):
        return (f"infographic.png {'LEFT' if os.path.exists(os.path.join(folder, 'infographic.png')) else 'absent'}, "
                f"check-report.json {'LEFT' if os.path.exists(os.path.join(folder, 'check-report.json')) else 'absent'}, "
                f"working picture {'LEFT' if os.path.exists(os.path.join(folder, draw.WORK)) else 'absent'}")

    for name, error, want in (("crash-leaves-no-picture", RuntimeError("the checker broke"), 3), ("interrupt-leaves-no-picture", KeyboardInterrupt(), 130)):
        folder = run.folder(name, CROSSED, NO_SOURCES)
        calls = []

        def breaking(f, error=error, calls=calls, **kw):
            calls.append(1)
            if len(calls) == 2:
                raise error
            return real_check(f, **kw)
        check.check_folder = breaking
        try:
            code, out = quiet(draw.main, [folder])
        finally:
            check.check_folder = real_check
        ok = "LEFT" not in state(folder) and "Traceback" not in out and code == want and not left_over(folder)
        run.note(ok, "no-early", name, f"the second check raises {type(error).__name__}: exit {code}, no traceback, {state(folder)}, "
                 f"{len(left_over(folder))} files left beside the two inputs", [2, "3.11"] if want == 130 else 2)

    folder = run.folder("time-limit", CROSSED, NO_SOURCES)
    real_seconds, draw.DRAW_SECONDS = draw.DRAW_SECONDS, -1
    try:
        code, out = quiet(draw.main, [folder])
    finally:
        draw.DRAW_SECONDS = real_seconds
    run.note(code == 3 and "stopped" in out and "LEFT" not in state(folder) and check.DEADLINE is None, "no-early", "time-limit-stops-the-run",
             f"with the time limit already passed: exit {code}, {state(folder)}", 4)
    # the largest flow diagrams a content file may hold, sixteen times: the slowest valid page
    lim_edges = [(i, i + 1) for i in range(1, lim["boxes"])] + [(lim["boxes"], 1), (7, 4)]
    big = flow("Chain", "The largest chain.", [f"B{i}" for i in range(1, lim["boxes"] + 1)], lim_edges[:lim["arrows"]])
    heavy = dict(page(["The Largest", "Page"], "Sixteen cards.", [big] * lim["cards"]))
    heavy["sections"].append({"label": "MORE", "tag": "selftest", "cards": [big] * lim["cards"]})
    folder = run.folder("largest-page", heavy, NO_SOURCES)
    start = time.time()
    code = draw.run(folder, say=lambda *a: None)
    took = time.time() - start
    start = time.time()
    check.check_folder(folder, settings=SETTINGS, write=False)
    took_check = time.time() - start
    run.note(code in (0, 1) and took < draw.DRAW_SECONDS and took_check < check.CHECK_SECONDS, "limits", "largest-page-in-time",
             f"2 sections of {lim['cards']} cards, each {lim['boxes']} boxes and {len(big['edges'])} arrows: draw.py {took:.1f} s of {draw.DRAW_SECONDS} s allowed, "
             f"check.py {took_check:.1f} s of {check.CHECK_SECONDS} s allowed, exit code {code}", 4)

    # ---- every run first removes what an earlier run left
    for name, text in (("stale-outputs-removed-invalid", changed(lambda c: c["sections"][0]["cards"][0].update(type="pie"))),
                       ("stale-outputs-removed-not-json", "[1, 2")):
        folder = run.copy(name, green, write("content.json", text))
        before = left_over(folder)
        code, out = quiet(draw.main, [folder])
        run.note(code == 2 and not left_over(folder) and "infographic.png" in before and "check-report.json" in before, "stale", name,
                 f"a folder that passed gets a content file that cannot be drawn: exit {code}, {len(before)} earlier outputs, {len(left_over(folder))} left", 3)
    fixtures = os.path.join(os.path.dirname(HERE), "fixtures")
    inter = os.path.join(fixtures, "paper-inter")
    if os.path.isdir(inter):
        rep = check.check_folder(run.copy("stale-check-not-json", inter, write("content.json", "[1, 2")), settings=stored_settings(inter))
        rules = sorted({f["rule"] for f in rep["findings"]})
        run.note(rules == [13] and check.exit_code(rep) == 2, "stale", "stale-check-no-false-footer",
                 f"check.py on an Inter picture whose content file is not JSON: rules {rules}, no footer finding, exit code {check.exit_code(rep)}", 3)
    else:
        run.note(False, "stale", "stale-check-no-false-footer", "the fixture paper-inter is missing", 3)

    # ---- tampered geometry: the picture of rule 2 with the geometry file of the green sample
    def clean_geometry(folder):
        dump(os.path.join(folder, "geometry.json"), draw.load_json(os.path.join(green, "geometry.json")))
    report = check.check_folder(run.copy("tampered-geometry", broken2, clean_geometry), settings=SETTINGS)
    by_geometry = [f for f in report["findings"] if f["method"] == "geometry"]
    by_pixels = [f for f in report["findings"] if f["method"] == "pixels" and f["rule"] == 2]
    run.note(report["result"] == "fail" and not by_geometry and bool(by_pixels), "tampered", "tampered-geometry",
             f"geometry.json is clean ({len(by_geometry)} geometry findings) and the pixels are not: "
             f"{'failed' if by_pixels else 'NOT FAILED'} by pixels, rule 2, {len(by_pixels)} finding(s)")

    # ---- cannot be drawn
    crossed = run.folder("cannot-be-drawn", CROSSED, NO_SOURCES)
    code = draw.run(crossed, say=lambda *a: None)
    report = draw.load_json(os.path.join(crossed, "check-report.json"))
    named = [f for f in report["findings"] if f["rule"] == 1 and "Crossed Wires" in f["where"] and f.get("at")]
    ok = (code == 1 and os.path.exists(os.path.join(crossed, "infographic.FAILED.png"))
          and not os.path.exists(os.path.join(crossed, "infographic.png")) and report["attempt"] == draw.MAX_ATTEMPTS
          and len(report["earlier_attempts"]) == draw.MAX_ATTEMPTS - 1 and report["picture"] == "infographic.FAILED.png" and bool(named))
    place = f"{named[0]['where']} at {named[0]['at']}" if named else "no place"
    run.note(ok, "cannot", "cannot-be-drawn", f"exit code {code}, attempt {report['attempt']} of {report['max_attempts']}, "
             f"infographic.FAILED.png kept, no infographic.png, report names rule 1 in {place}")
    again = check.check_folder(crossed, settings=SETTINGS, write=False)
    run.note(again["result"] == "fail" and any(f["rule"] == 13 for f in again["findings"]) and any(f["rule"] == 1 for f in again["findings"]),
             "cannot", "failed-folder-checked-again", "fails, names the missing infographic.png and still names rule 1")

    # ---- the optional GIF
    gif = run.folder("gif", GREEN, SOURCES)
    code = draw.run(gif, gif=True, say=lambda *a: None)
    with Image.open(os.path.join(gif, "infographic.gif")) as im:
        frames = im.n_frames
    run.note(code == 0 and frames == 3 and not os.path.exists(os.path.join(gif, draw.WORK[:-4] + ".gif")), "gif", "gif",
             f"--gif: exit code {code}, {frames} frames, the last frame is the checked picture")
    with Image.open(os.path.join(gif, "infographic.gif")) as im:
        first = im.convert("RGB")
    first.save(os.path.join(gif, "infographic.gif"))
    run.must_fail(14, "gif-last-frame", "the GIF is replaced by its first frame alone", gif, {"pixels"})

    # ---- the two methods share no measuring code
    with open(os.path.join(HERE, "check.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    shared = sorted(reaches(tree, "geometry_method") & reaches(tree, "pixel_method"))
    run.note(set(shared) <= {"_where", "tick"}, "methods", "methods-share-no-code",
             f"functions that both geometry_method and pixel_method reach: {', '.join(shared) or 'none'} (the place label and the clock are allowed)", 14)

    # ---- SKILL.md says where the commands run, the Pillow minimum and every tolerance
    with open(os.path.join(os.path.dirname(HERE), "SKILL.md"), encoding="utf-8") as f:
        skill_lines = f.read().splitlines()
    text = "\n".join(skill_lines)
    lost = [k for k, v in check.TOLERANCES.items() if not any(f"`{k}`" in line and f"| {v:g} |" in line for line in skill_lines)]
    minimum = f"Pillow {check.PILLOW_MIN[0]}.{check.PILLOW_MIN[1]}"
    truthful = "and no others" not in text and "only dependency" not in text and "post-rules.json" in text and f"{check.MIN_TEXT} px" in text
    run.note(not lost and minimum in text and "from the skill folder" in text and truthful and check.pillow_ok(),
             "docs", "skill-text-matches-the-checker",
             f"SKILL.md names {minimum}, says the commands run from the skill folder and lists {len(check.TOLERANCES) - len(lost)} of "
             f"{len(check.TOLERANCES)} tolerances with the values the checker uses, without claiming there are no others"
             + (f", MISSING {lost}" if lost else ""), [15, "3.5", "3.7"])

    # ---- fixtures: the other four card types, the other three palettes, the other two font pairs
    other = dict(SETTINGS, footer=OTHER_FOOTER)
    kept = []
    round3(run, green)
    for name in sorted(os.listdir(fixtures)) if os.path.isdir(fixtures) else []:
        src = os.path.join(fixtures, name)
        if not os.path.exists(os.path.join(src, "content.json")):
            continue
        stored = stored_check(src, SETTINGS)
        fresh = run.folder("fixture-" + name)
        for f in ("content.json", "sources.json"):
            shutil.copy(os.path.join(src, f), fresh)
        code = draw.run(fresh, say=lambda *a: None)
        redrawn = draw.load_json(os.path.join(fresh, "check-report.json"))
        c = draw.load_json(os.path.join(src, "content.json"))
        types = sorted({card["type"] for sec in c["sections"] for card in sec["cards"]})
        run.note(stored["result"] == "pass" and code == 0 and redrawn["result"] == "pass", "fixture", name,
                 f"palette {draw.palette_name(c, SETTINGS)}, font {draw.font_name(c, SETTINGS)}, cards {', '.join(types)}: "
                 f"stored folder {stored['summary']}, drawn again {redrawn['summary']}")
        # a user who changes the footer: the stored folder still passes, a new drawing passes, the old footer fails the new setting
        after = stored_check(src, other)      # the same check, by a user whose settings.json holds another footer
        fresh = run.folder("footer-" + name)
        for f in ("content.json", "sources.json"):
            shutil.copy(os.path.join(src, f), fresh)
        code = draw.run(fresh, settings=other, say=lambda *a: None)
        old = check.check_folder(src, settings=other, write=False)
        kept.append(after["result"] == "pass" and code == 0 and any(f["rule"] == 7 for f in old["findings"]))
    run.note(bool(kept) and all(kept), "fixture", "footer-changed-in-settings",
             f"with the footer set to {OTHER_FOOTER!r}: {sum(kept)} of {len(kept)} stored fixtures still pass, are drawn clean with the new footer, "
             f"and fail rule 7 when their old footer is held against the new setting", [11, "3.2"])


STATIONS = ["Mill", "Sift", "Mix", "Rest", "Fold", "Cut", "Roll", "Proof", "Score", "Bake", "Cool", "Pack"]


# title, description, example, box labels, arrows: ten cards that fill a page of two columns
TEN = (
    ("ReAct", "Decide, use a tool, read the result, repeat.", "answer a question by calling a Wikipedia API.",
     ["Decide", "Tool", "Observe"], [(1, 2), (2, 3), (3, 1)]),
    ("Plan-and-Execute", "Write the plan, run the steps, re-plan if the result falls short.", "split a maths problem into subtasks, then carry out the plan.",
     ["Plan", "Execute", "Check"], [(1, 2), (2, 3), (3, 1)]),
    ("Reflection", "Attempt, reflect on the feedback, retry with the notes.", "write code, read the feedback, note what failed, try again.",
     ["Attempt", "Reflect", "Retry"], [(1, 2), (2, 3), (3, 2)]),
    ("Evaluator-Optimizer", "One call writes. A second call gives feedback, and the writer revises.", "one model translates literature, a second critiques the nuance.",
     ["Generate", "Evaluate", "Improve"], [(1, 2), (2, 3), (3, 1)]),
    ("Tree Search", "Try candidate next steps, score them, expand the promising ones.", "Game of 24, with 74% solved against 4% for chain-of-thought prompting.",
     ["Expand", "A", "B", "Score", "Select"], [(1, 2), (1, 3), (2, 4), (3, 4), (4, 5), (5, 1)]),
    ("Prompt Chaining", "Each call feeds the next in a fixed order.", "write marketing copy, then translate it.",
     ["Extract", "Summarize", "Format"], [(1, 2), (2, 3)]),
    ("Routing", "Classify the request, then send it to one specialist.", "refund requests and technical support go to different prompts.",
     ["Route", "A", "B"], [(1, 2), (1, 3)]),
    ("Parallel Fan-out", "Run branches at the same time, then merge or compare the results.", "separate prompts review the same code for vulnerabilities.",
     ["Split", "A", "B", "Merge"], [(1, 2), (1, 3), (2, 4), (3, 4)]),
    ("Orchestrator-Workers", "A lead splits the task, hands out the parts, combines the results.", "a coding product that edits a set of files for one request.",
     ["Lead", "A", "B", "C"], [(1, 2), (1, 3), (1, 4), (2, 1), (3, 1), (4, 1)]),
    ("Handoff Swarm", "One agent hands the conversation to another agent.", "a triage agent passes a request to a sales or refunds agent.",
     ["Agent A", "Agent B", "Agent C"], [(1, 2), (2, 3)]),
)


def chain_page(n, backs):
    """One card alone on a page: a chain of n boxes with the given returns."""
    card = flow("One loaf", "Each station hands the dough to the next one.", STATIONS[:n], [(i, i + 1) for i in range(1, n)] + backs)
    return page(["A Loaf in", f"{n} Stations"], "From grain to shelf in one bakery.", [card])


def texts_of(folder, kind=None):
    g = draw.load_json(os.path.join(folder, "geometry.json"))
    return [e for e in g["elements"] if e["cls"] == "text" and (kind is None or e["kind"] == kind)], {e["id"]: e for e in g["elements"]}


def round3(run, green):
    """The cases of the fix round after the second review and the second retest."""
    rules18 = lambda rep: [f["detail"] for f in rep["findings"] if f["rule"] == 18]      # noqa: E731

    # ---- 3.1 the footer of settings.json is held to the font like every drawn string
    greek = dict(SETTINGS, footer="Ελληνικά")
    folder = run.folder("footer-greek", GREEN, SOURCES)
    said = []
    code = draw.run(folder, settings=greek, say=said.append)
    rep = check.check_folder(run.copy("footer-greek-check", green), settings=greek)
    named = [f for f in rep["findings"] if f["rule"] == 19 and f["where"] == "settings.json" and "U+0395" in f["detail"]]
    ok = (code == 2 and not left_over(folder) and any("settings.json: footer" in line and "U+0395" in line and "poppins" in line for line in said)
          and bool(named) and check.exit_code(rep) == 2)
    run.rules.add(19)
    run.note(ok, "refused", "footer-the-font-cannot-draw", f"a Greek footer with the font pair poppins: draw.py exit {code}, {len(left_over(folder))} files left, "
             f"says {(said or [''])[0][6:96]!r}, check.py rule 19 on settings.json and exit {check.exit_code(rep)}", "3.1")
    inter = changed(lambda c: c.update(font="inter"))
    code = draw.run(run.folder("footer-greek-inter", inter, read_by(inter)), settings=greek, say=lambda *a: None)
    run.note(code == 0, "refused", "footer-the-font-can-draw", f"the same footer with the font pair inter, which holds Greek: exit code {code}", "3.1")

    # ---- 3.3 the value of a stat card is read with its label, as one sentence
    def stat_page(value, label):
        return page(["Incidents", "After the Change"], "One number.", [
            {"type": "stat", "title": "Incidents", "text": "Counted over one quarter.", "value": value, "label": label},
            {"type": "text", "title": "Why", "text": "The on-call rota changed in the spring. Two alerts were merged into one."}])
    rep = check.check_folder(run.drawn("r18-stat-number", content=stat_page("40%", "fewer incidents than last quarter")), settings=SETTINGS)
    run.note(not rules18(rep), "rule 18", "stat-value-carries-the-number", f"value 40% with the label 'fewer incidents than last quarter': "
             f"{'no' if not rules18(rep) else 'A'} rule 18 finding, the number of the comparison is the value beside it", "3.3")
    run.must_fail(18, "stat-value-is-checked", "a stat value reads Robust", run.drawn("r18-stat-value", content=stat_page("Robust", "uptime all year")),
                  {"style"}, fix="3.3", saying="value and label")

    # ---- 3.4 a rule 18 line names the string, quotes the words at fault and says what to do. A fraction is not a date
    wordy = changed(lambda c: c["sections"][0]["cards"][0].update(text="A very robust loop that repeats."))
    rep = run.must_fail(18, "message-says-what-to-do", "a card text holds a banned word", run.drawn("r18-message", content=wordy), {"style"},
                        fix="3.4", saying="Remove it, or say the fact it stands for")
    full = [d for d in rules18(rep) if "section 1 card 1 text" in d and "'A very robust loop that repeats.'" in d and "'robust'" in d]
    run.note(bool(full), "rule 18", "message-names-string-and-word", f"the line reads {(full or rules18(rep) or [''])[0][:150]!r}", "3.4")
    half = changed(lambda c: c["sections"][0]["cards"][0].update(text="Add 1/2 cup of flour, then stir."))
    rep = check.check_folder(run.drawn("r18-fraction", content=half), settings=SETTINGS)
    dated = changed(lambda c: c["sections"][0]["cards"][0].update(text="Ship the loaf on 12/22."))
    rep2 = check.check_folder(run.drawn("r18-date", content=dated), settings=SETTINGS)
    run.note(not rules18(rep) and any("date with no year" in d for d in rules18(rep2)), "rule 18", "fraction-is-not-a-date",
             f"'1/2 cup' on the image: {len(rules18(rep))} rule 18 findings. '12/22' on the image: {len(rules18(rep2))} finding, a date with no year", "3.4")

    # ---- 3.5 rule 18 fails when the house rules cannot be found
    for attr in ("STYLE_CHECK", "POST_RULES"):
        real = getattr(check, attr)
        setattr(check, attr, real + ".gone")
        try:
            run.must_fail(18, f"house-rules-not-found-{os.path.basename(real)}", f"{os.path.basename(real)} cannot be found",
                          run.copy(f"r18-missing-{attr.lower()}", green), {"style"}, fix="3.5", saying="was not found")
        finally:
            setattr(check, attr, real)

    # ---- 3.6 an earlier report, a picture that is not opaque, a folder with no content file
    folder = run.copy("report-removed", green)

    def broken(*a, **kw):
        raise RuntimeError("the checker broke")
    real_check, check.check_folder = check.check_folder, broken
    try:
        code, out = quiet(check.main, [folder])
    finally:
        check.check_folder = real_check
    run.note(code == 3 and "Traceback" not in out and not os.path.exists(os.path.join(folder, "check-report.json")), "stale", "check-removes-earlier-report",
             f"check.py stops with an error on a folder that holds a report saying pass: exit {code}, the earlier report is "
             f"{'LEFT' if os.path.exists(os.path.join(folder, 'check-report.json')) else 'removed'}", "3.6")

    def see_through(folder):
        path = os.path.join(folder, "infographic.png")
        with Image.open(path) as im:
            im = im.convert("RGBA")
        im.paste((255, 255, 255, 120), (500, 900, 560, 930))
        im.save(path)
    run.must_fail(14, "picture-not-opaque", "a block of the picture is made half transparent", run.copy("r14-not-opaque", green, see_through),
                  {"pixels"}, fix="3.6", saying="not fully opaque")
    folder = run.copy("no-content-file", green, lambda f: os.remove(os.path.join(f, "content.json")))
    before = left_over(folder)
    code, out = quiet(draw.main, [folder])
    run.note(code == 2 and left_over(folder) == before and "holds no content.json" in out, "stale", "nothing-removed-without-content-file",
             f"draw.py on a folder with no content.json: exit {code}, {len(left_over(folder))} of {len(before)} other files still there", "3.6")

    # ---- 3.8 a chain wider than its card wraps into rows, and draws clean alone on a page
    for name, n, backs in (("chain-8-with-a-return", 8, [(8, 1)]), ("chain-9-with-a-return", 9, [(9, 1)]), ("chain-10-with-a-return", 10, [(10, 1)]),
                           ("chain-12-with-a-return", 12, [(12, 1)]), ("chain-12-with-three-returns", 12, [(12, 1), (9, 4), (7, 6)]),
                           ("chain-12-plain", 12, [])):
        folder = run.folder(name, chain_page(n, backs), NO_SOURCES)
        code = draw.run(folder, say=lambda *a: None)
        rep = draw.load_json(os.path.join(folder, "check-report.json"))
        labels, by_id = texts_of(folder, "node-label")
        rows = len({by_id[t["container"]]["rect"][1] for t in labels}) if labels else 0
        size = min((t["size"] for t in labels), default=0)
        title = max((t["size"] for t in texts_of(folder, "card-title")[0]), default=1)
        run.note(code == 0 and rows >= 2 and size >= 0.6 * title, "snake", name,
                 f"alone on a page: exit code {code}, {rep['summary']}, {rows} rows, box labels {size:g} px beside a {title:g} px card title, {rep['empty_share']:.0%} empty",
                 ["3.8", "3.9"] if n == 8 else "3.8")
    fan = page(["One Kitchen", "Five Stations"], "One ticket feeds five stations.", [
        flow("Fan of five", "One box feeds five, and all five meet again.", ["Ticket", "Grill", "Fry", "Salad", "Sauce", "Bake", "Pass"],
             [(1, i) for i in range(2, 7)] + [(i, 7) for i in range(2, 7)])])
    folder = run.folder("fan-of-five", fan, NO_SOURCES)
    code = draw.run(folder, say=lambda *a: None)
    rep = draw.load_json(os.path.join(folder, "check-report.json"))
    run.note(code == 0, "fits", "fan-of-five", f"one box to five boxes to one box, alone on a page: exit code {code}, {rep['summary']}", "3.8")
    weave = page(["Two Returns", "That Interleave"], "Each lands inside the reach of the other.", [
        flow("Four stations", "Mix goes back to Mill, and Rest goes back to Sift.", STATIONS[:4], [(1, 2), (2, 3), (3, 4), (3, 1), (4, 2)]),
        {"type": "text", "title": "Why it works", "text": "One return runs above the boxes and the other below, so the two never cross."}])
    folder = run.folder("interleaving-returns-in-one-row", weave, NO_SOURCES)
    code = draw.run(folder, say=lambda *a: None)
    rep = draw.load_json(os.path.join(folder, "check-report.json"))
    g = draw.load_json(os.path.join(folder, "geometry.json"))
    boxes = [e["rect"] for e in g["elements"] if e["kind"] == "node"]
    arrows = [e["points"] for e in g["elements"] if e["cls"] == "arrow"]
    over = sum(1 for pts in arrows if min(y for _, y in pts) < min(b[1] for b in boxes) - 1)
    under = sum(1 for pts in arrows if max(y for _, y in pts) > max(b[3] for b in boxes) + 1)
    run.note(code == 0 and len({b[1] for b in boxes}) == 1 and over == 1 and under == 1, "fits", "interleaving-returns-in-one-row",
             f"box 3 back to box 1 and box 4 back to box 2 in one row: exit code {code}, {rep['summary']}, {over} return above the boxes and {under} below", "3.8")
    ten = {"title": ["10 Patterns for Building", "AI Agents and Workflows"], "subtitle": "Graphs can contain loops. Every loop needs a stopping rule.",
           "takeaway": "Every loop needs a stopping rule.", "examples": True, "sections": [
               {"label": "LOOPS", "tag": "repeat + check", "cards": [flow(t, d, labels, edges, ex) for t, d, ex, labels, edges in TEN[:5]]},
               {"label": "GRAPHS", "tag": "connect + coordinate", "cards": [flow(t, d, labels, edges, ex) for t, d, ex, labels, edges in TEN[5:]]}]}
    rows = {"rows": [{"id": t, "claim": ex.rstrip("."), "url": f"https://example.org/pattern-{i}", "quote": "A sentence of the page that supports the example.",
                      "verdict": "correct"} for i, (t, d, ex, labels, edges) in enumerate(TEN, 1)]}
    folder = run.folder("ten-flow-cards-two-columns", ten, read_by(ten, rows))
    code = draw.run(folder, say=lambda *a: None)
    rep = draw.load_json(os.path.join(folder, "check-report.json"))
    longest = [max(len(x) for x in col) for col in ([t for t, *_ in TEN], [d for _, d, *_ in TEN], [ex for _, _, ex, *_ in TEN], [x for *_, labels, _ in TEN for x in labels])]
    run.note(code == 0, "fits", "ten-flow-cards-two-columns",
             f"two columns of five flow cards with examples: exit code {code}, {rep['summary']}, titles up to {longest[0]} characters, "
             f"descriptions up to {longest[1]}, examples up to {longest[2]}, box labels up to {longest[3]}, up to "
             f"{max(len(labels) for *_, labels, _ in TEN)} boxes and {max(len(edges) for *_, edges in TEN)} arrows in a diagram", "3.8")
    lonely = {"title": ["One Card"], "subtitle": "", "takeaway": "One card.", "examples": False,
              "sections": [{"label": "", "tag": "", "cards": [{"type": "text", "title": "Hello", "text": "One short sentence."}]}]}
    folder = run.folder("empty-page-tries-every-arrangement", lonely, NO_SOURCES)
    code = draw.run(folder, say=lambda *a: None)
    rep = draw.load_json(os.path.join(folder, "check-report.json"))
    tried = [a["rules"] for a in rep["earlier_attempts"]]
    run.note(code == 1 and rep["attempt"] == draw.MAX_ATTEMPTS and len(tried) == draw.MAX_ATTEMPTS - 1 and all(17 in r for r in tried), "snake",
             "empty-page-tries-every-arrangement", f"a page that stays {rep['empty_share']:.0%} empty: exit code {code}, "
             f"given up on attempt {rep['attempt']} of {rep['max_attempts']}, after {len(tried)} earlier attempts that failed rule 17", "3.8")

    # ---- 3.9 no text under the minimum size, and a long entry wraps and never sets the size of the page
    def tiny(s):
        t = el(s, "c1.d1")
        t["size"] = 10
        draw.measure(t)
    run.must_fail(20, "text-too-small", f"a description is drawn at 10 px, the minimum is {check.MIN_TEXT} px", run.drawn("r20-text-too-small", tiny), BOTH, fix="3.9")
    rent = page(["Rent or Buy", "Your First Home"], "What each choice asks of you in the first five years.", [
        {"type": "compare", "title": "What each side asks of you", "text": "Read both lists with your own five year plan in mind.",
         "left": {"label": "Renting a flat", "items": ["You pay a deposit of one or two months of rent before you move in",
                                                         "The landlord pays for the roof, the boiler and the plumbing repairs",
                                                         "You need written permission before you paint a wall or keep a pet"]},
         "right": {"label": "Buying a house", "items": ["You pay a deposit of 10% to 20% of the price before the loan starts",
                                                          "You pay for every repair, from a dripping tap to a new roof",
                                                          "You can knock down a wall, plant a tree or adopt a dog without asking"]}}])
    folder = run.folder("long-compare-entries-wrap", rent, NO_SOURCES)
    code = draw.run(folder, say=lambda *a: None)
    rep = draw.load_json(os.path.join(folder, "check-report.json"))
    every, by_id = texts_of(folder)
    every = [t for t in every if t["card"]]      # the text of the cards. The title block and the section header grow less
    inside = [(t["rect"][0] - by_id[t["container"]]["rect"][0], by_id[t["container"]]["rect"][2] - t["rect"][2]) for t in every if t["kind"] in ("panel-item", "panel-label")]
    left, right = min(a for a, b in inside), min(b for a, b in inside)
    run.note(code == 0 and min(t["size"] for t in every) >= 1.5 * check.MIN_TEXT and right >= left - 1.5, "wrap", "long-compare-entries-wrap",
             f"six entries of 59 to 69 characters: exit code {code}, drawn {rep['zoom']} times larger, smallest text in the card {min(t['size'] for t in every):g} px, "
             f"padding in a panel {left:.1f} px on the left and at least {right:.1f} px on the right", "3.9")
    longs = page(["Filter Coffee", "Without Bitterness"], "One long step and one long box label.", [
        {"type": "steps", "title": "Brew", "text": "Three steps in order.",
         "steps": ["Grind the beans to the size of coarse sand just before brewing and heat the water to ninety-four degrees", "Wet the paper", "Pour"]},
        flow("Stations", "Three stations in a row.", ["Grind the beans coarse as sand", "Bloom", "Pour"], [(1, 2), (2, 3)])])
    folder = run.folder("long-step-and-label-wrap", longs, NO_SOURCES)
    code = draw.run(folder, say=lambda *a: None)
    rep = draw.load_json(os.path.join(folder, "check-report.json"))
    every, by_id = texts_of(folder)
    every = [t for t in every if t["card"]]
    run.note(code == 0 and "c1.s1.2" in by_id and "c2.lb1.2" in by_id and min(t["size"] for t in every) >= 1.3 * check.MIN_TEXT, "wrap", "long-step-and-label-wrap",
             f"a step of 103 characters and a box label of 30: exit code {code}, the step is on {sum(1 for i in by_id if i.startswith('c1.s1'))} lines, "
             f"the label on {sum(1 for i in by_id if i.startswith('c2.lb1'))}, smallest text {min(t['size'] for t in every):g} px", "3.9")

    # ---- 3.10 a faint band painted on a card
    def band(folder):
        g = draw.load_json(os.path.join(folder, "geometry.json"))
        card = next(e for e in g["elements"] if e["id"] == "c2")["rect"]
        path = os.path.join(folder, "infographic.png")
        with Image.open(path) as im:
            im = im.convert("RGB")
        y = card[3] - 9
        ImageDraw.Draw(im).line([(card[0] + 20, y), (card[2] - 20, y)], fill=tuple(max(0, v - 15) for v in draw.rgb(g["colors"]["card"])), width=6)
        im.save(path)
    run.must_fail(14, "faint-band", "a band 6 px high and 15 levels darker than the card is painted across a card", run.copy("r14-faint-band", green, band),
                  {"pixels"}, fix="3.10", none_by=("geometry",), saying="pixels of the picture")

    # ---- 3.11 Ctrl-C: the real signal, sent to draw.py while it works on the slowest page
    lim = check.LIMITS
    big = flow("Chain", "The largest chain.", [f"B{i}" for i in range(1, lim["boxes"] + 1)], [(i, i + 1) for i in range(1, lim["boxes"])] + [(lim["boxes"], 1)])
    heavy = page(["The Largest", "Page"], "Sixteen cards.", [big] * lim["cards"])
    heavy["sections"].append({"label": "MORE", "tag": "selftest", "cards": [big] * lim["cards"]})
    folder = run.folder("ctrl-c", heavy, NO_SOURCES)
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "draw.py"), folder], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    until = time.time() + 30
    while time.time() < until and proc.poll() is None and not os.path.exists(os.path.join(folder, draw.WORK)):
        time.sleep(0.02)
    working = os.path.exists(os.path.join(folder, draw.WORK))
    proc.send_signal(signal.SIGINT)
    out = proc.communicate(timeout=60)[0]
    run.note(working and proc.returncode == 130 and "Traceback" not in out and "interrupted" in out and not left_over(folder), "no-early", "ctrl-c-ends-cleanly",
             f"SIGINT sent while the working picture existed: exit {proc.returncode}, {'no' if 'Traceback' not in out else 'A'} traceback, "
             f"last line {out.strip().splitlines()[-1][:70]!r}, {len(left_over(folder))} files left beside the two inputs", "3.11")

    # ---- 3.12 the read stamp of the second reader, and the one-link rule
    sample = {"title": ["A"], "examples": False, "palette": "paper", "font": "inter", "b": "é"}
    literal = "2d3ee957deceb8c7d0521a11491a0569ac44580bae19c1e238b615215dc61af1"      # sha256 of {"b":"é","examples":false,"title":["A"]}
    run.note(check.content_digest(sample) == literal == digest(sample), "stamp", "read-stamp-is-the-shared-definition",
             f"the digest of a fixed content object is {check.content_digest(sample)[:16]}..., the value the shared contract gives", "3.12")
    rep = check.check_folder(green, settings=SETTINGS, write=False)
    run.note(rep["result"] == "pass", "stamp", "stamped-folder-passes", f"a folder whose stamp is the digest of its content file: {rep['summary']}", "3.12")
    run.rules.add(12)

    def unstamp(folder):
        src = draw.load_json(os.path.join(folder, "sources.json"))
        src.pop("read")
        dump(os.path.join(folder, "sources.json"), src)
    run.must_fail(12, "no-read-stamp", "sources.json holds no read stamp", run.copy("r12-no-stamp", green, unstamp), {"content"},
                  fix="3.12", saying="it needs a new read")
    reworded = changed(lambda c: c["sections"][0]["cards"][1].update(text="Each call feeds the next in a set order."))
    folder = run.folder("r12-text-changed", reworded, SOURCES)      # the rows and the stamp of the text the reader read
    code = draw.run(folder, say=lambda *a: None)
    rep = draw.load_json(os.path.join(folder, "check-report.json"))
    only = sorted({f["rule"] for f in rep["findings"]})
    run.note(code == 1 and only == [12] and any("changed after the second reader read it" in f["detail"] for f in rep["findings"]), "rule 12",
             "text-changed-after-the-read", f"one word of a card text is changed and the picture drawn again, the card has no row for its text: "
             f"exit code {code}, rules {only}", "3.12")
    sep = chr(0x3B)
    links = (("https://a.example/x,https://b.example/y", False), (f"https://a.example/x{sep}https://b.example/y", False),
             ("https://a.example/x|https://b.example/y", False), ("https://a.example/xhttps://b.example/y", False),
             ("https://a.example/x https://b.example/y", False), ("see https://a.example/x", False), ("ftp://a.example/x", False), ("https://", False),
             ("HTTPS://Example.com/Page", True), ("https://a.example/go?to=https://b.example/y", True),
             ("https://web.archive.org/web/2024/https://b.example/y", True), ("https://a.example/x,y(z)#part", True))
    wrong = [url for url, want in links if check.one_link(url) != want]
    run.note(not wrong, "rule 12", "one-link-rule", f"{sum(1 for _, w in links if not w)} urls that are not one link are refused (two links joined by a comma, "
             f"a semicolon, a bar or nothing) and {sum(1 for _, w in links if w)} single links are accepted (a capital scheme, a link in a query, an archive link)"
             + (f", WRONG for {wrong}" if wrong else ""), "3.12")

    def url(value):
        def go(folder):
            src = draw.load_json(os.path.join(folder, "sources.json"))
            src["rows"][0]["url"] = value
            dump(os.path.join(folder, "sources.json"), src)
        return go
    for name, value in (("url-two-links-comma", "https://a.example/x,https://b.example/y"), ("url-two-links-no-space", "https://a.example/xhttps://b.example/y")):
        run.must_fail(12, name, f"the url of one row is {value!r}", run.copy(f"r12-{name}", green, url(value)), {"content"}, fix="3.12", saying="exactly one")
    rep = check.check_folder(run.copy("r12-capital-scheme", green, url("HTTPS://Example.com/Page")), settings=SETTINGS)
    run.note(rep["result"] == "pass", "rule 12", "url-capital-scheme-passes", f"the url of one row is 'HTTPS://Example.com/Page': {rep['summary']}", "3.12")



def main(argv=None):
    ap = argparse.ArgumentParser(description="Prove the infographic drawing program and checker with broken samples.")
    ap.add_argument("--keep", metavar="DIR", help="write the sample folders into DIR and keep them")
    args = ap.parse_args(argv)
    start = time.time()
    if args.keep:
        root = os.path.abspath(os.path.expanduser(args.keep))
        os.makedirs(root, exist_ok=True)
        if os.listdir(root):
            print(f"selftest: {root} is not empty")
            return 2
    else:
        root = tempfile.mkdtemp(prefix="infographic-selftest-")
    run = Run(root)
    try:
        cases(run)
    finally:
        if not args.keep:
            shutil.rmtree(root, ignore_errors=True)
    for fix in list(range(1, 18)) + [f"3.{n}" for n in range(1, 13)]:
        names = run.fixes.get(fix, [])
        run.failed += 0 if names else 1
        print(f"{'ok  ' if names else 'BAD '} fix {str(fix):<5} {', '.join(names) or 'NO CASE'}")
    missing = [r for r in check.RULES if r not in run.rules]
    if missing:
        run.failed += 1
        print(f"BAD  rules     no broken sample for rule(s) {missing}")
    print(f"selftest: {len(run.rows)} cases, {run.failed} failed, rules with a broken sample {sorted(run.rules)}, {time.time() - start:.1f} s")
    return 1 if run.failed else 0


if __name__ == "__main__":
    sys.exit(main())
