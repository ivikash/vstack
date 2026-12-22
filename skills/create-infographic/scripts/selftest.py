#!/usr/bin/env python3
"""Prove the checker: every rule has a deliberately broken sample that must fail it.

Usage:
    python3 selftest.py [--keep DIR]

Model-free. Draws a small green sample that must pass, then one broken sample per rule that must
fail with that rule (rules 1 to 7 and 15 by both methods, geometry and pixels). Also runs:

  tampered geometry  a broken picture whose geometry.json was replaced by a clean one: the pixel
                     method alone must fail it
  cannot be drawn    a content file whose arrows must cross: five attempts, then
                     infographic.FAILED.png, no infographic.png, exit code 1 and a report that
                     names the rule and the card
  fixtures           every folder under ../fixtures passes as stored and passes when drawn again

Prints one line per case. Exit code 0 only when every case behaves as required.
--keep DIR writes the sample folders into DIR so the broken pictures can be opened.
"""
import argparse
import json
import os
import shutil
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

GREEN = {
    "title": ["Two Ways to Call", "a Language Model"],
    "subtitle": "A loop repeats. A chain runs once.",
    "takeaway": "A loop repeats and a chain runs once.",
    "examples": True,
    "sections": [{"label": "PATTERNS", "tag": "selftest", "cards": [
        {"type": "flow", "title": "ReAct", "text": "Decide, use a tool, read the result, repeat.",
         "example": "answer a question by calling a Wikipedia API.",
         "nodes": [{"id": "decide", "label": "Decide", "emphasis": True}, {"id": "tool", "label": "Tool"},
                   {"id": "observe", "label": "Observe"}],
         "edges": [{"from": "decide", "to": "tool"}, {"from": "tool", "to": "observe"}, {"from": "observe", "to": "decide"}]},
        {"type": "flow", "title": "Prompt Chaining", "text": "Each call feeds the next in a fixed order.",
         "example": "write marketing copy, then translate it.",
         "nodes": [{"id": "extract", "label": "Extract", "emphasis": True}, {"id": "summarize", "label": "Summarize"},
                   {"id": "format", "label": "Format"}],
         "edges": [{"from": "extract", "to": "summarize"}, {"from": "summarize", "to": "format"}]},
    ]}],
}
SOURCES = {"rows": [
    {"id": "ReAct", "claim": "answer a question by calling a Wikipedia API", "url": "https://arxiv.org/abs/2210.03629",
     "quote": "ReAct overcomes issues of hallucination and error propagation prevalent in chain-of-thought reasoning by interacting with a simple Wikipedia API",
     "verdict": "correct"},
    {"id": "Prompt Chaining", "claim": "write marketing copy, then translate it",
     "url": "https://www.anthropic.com/engineering/building-effective-agents",
     "quote": "Generating Marketing copy, then translating it into a different language.", "verdict": "correct"},
]}
# Two boxes on the left, two on the right, and each arrow goes to the box on the other row.
CROSSED = {
    "title": ["A Diagram That", "Cannot Be Drawn Clean"],
    "subtitle": "Two arrows that must cross.",
    "takeaway": "Two arrows that must cross fail the run.",
    "examples": False,
    "sections": [{"label": "CROSSED", "tag": "selftest", "cards": [
        {"type": "flow", "title": "Crossed Wires", "text": "Each box on the left feeds the box on the other row.",
         "nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}, {"id": "c", "label": "C"}, {"id": "d", "label": "D"}],
         "edges": [{"from": "a", "to": "d"}, {"from": "b", "to": "c"}]},
    ]}],
}


def dump(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1)
        f.write("\n")


def el(scene, id):
    return next(e for e in scene["elements"] if e["id"] == id)


def move_card(scene, cid, dx, dy):
    for e in scene["elements"]:
        if e["card"] == cid:
            draw.shift(e, dx, dy)


class Run:
    def __init__(self, root):
        self.root = root
        self.rows = []
        self.failed = 0

    def folder(self, name):
        path = os.path.join(self.root, name)
        os.makedirs(path)
        return path

    def drawn(self, name, mutate=None, content=GREEN, settings=SETTINGS, sources=SOURCES):
        """Draw `content` once (no redraw loop), with the scene changed by `mutate` before it is rendered."""
        folder = self.folder(name)
        dump(os.path.join(folder, "content.json"), content)
        dump(os.path.join(folder, "sources.json"), sources)
        scene = draw.build(content, settings, 1)
        if mutate:
            mutate(scene)
        draw.write(scene, folder)
        return folder

    def copy(self, name, src):
        folder = os.path.join(self.root, name)
        shutil.copytree(src, folder)
        return folder

    def note(self, ok, label, text):
        self.failed += 0 if ok else 1
        self.rows.append(f"{'ok  ' if ok else 'BAD '} {label:<9} {text}")
        print(self.rows[-1], flush=True)

    def must_fail(self, rule, name, what, folder, methods):
        report = check.check_folder(folder, settings=SETTINGS)
        got = {f["method"] for f in report["findings"] if f["rule"] == rule}
        ok = report["result"] == "fail" and methods <= got
        seen = ", ".join(sorted(got)) or "nothing"
        self.note(ok, f"rule {rule}", f"broken sample {name} ({what}): {'failed' if ok else 'NOT FAILED'} by {seen}"
                  + ("" if ok else f", required {', '.join(sorted(methods))}"))
        return report


def cases(run):
    green = run.folder("green")
    dump(os.path.join(green, "content.json"), GREEN)
    dump(os.path.join(green, "sources.json"), SOURCES)
    code = draw.run(green, say=lambda *a: None)
    report = check.check_folder(green, settings=SETTINGS)
    run.note(code == 0 and report["result"] == "pass" and report["finding_count"] == 0, "green",
             f"clean sample: exit code {code}, {report['summary']}, {sum(report['tests'].values())} measurements")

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

    # ---- rule 2
    def through(s):
        a, n3 = el(s, "c1.e1"), el(s, "c1.n3")["rect"]
        a["points"] = [a["points"][0], [n3[0], a["points"][0][1]]]
        a["dst"] = "c1.n3"
    broken2 = run.drawn("r02-arrow-through-box", through)
    run.must_fail(2, "arrow-through-box", "an arrow from the first box to the third runs through the second", broken2, BOTH)

    # ---- rule 3
    def on_text(s):
        a, t = el(s, "c1.e3"), el(s, "c1.d1")
        draw.shift(t, 0, a["points"][1][1] - (t["rect"][1] + t["rect"][3]) / 2)
    run.must_fail(3, "arrow-through-text", "the description is moved onto the back arrow", run.drawn("r03-arrow-through-text", on_text), BOTH)

    # ---- rule 4
    run.must_fail(4, "text-spills", "a box label is moved half out of its box",
                  run.drawn("r04-text-spills", lambda s: draw.shift(el(s, "c1.lb2"), 60, 0)), BOTH)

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

    # ---- rule 6
    def footer_band(s):
        move_card(s, "c2", 0, s["footer_band"][1] + 20 - el(s, "c2")["rect"][3])
    run.must_fail(6, "into-footer-band", "the second card is moved down into the footer band", run.drawn("r06-into-footer", footer_band), BOTH)
    run.must_fail(6, "off-canvas", "the second card is moved off the right edge",
                  run.drawn("r06-off-canvas", lambda s: move_card(s, "c2", 100, 0)), BOTH)

    # ---- rule 7
    run.must_fail(7, "footer-differs", "the footer reads another name than settings.json",
                  run.drawn("r07-footer-differs", settings=dict(SETTINGS, footer="Somebody Else")), BOTH)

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
    lying = run.copy("r08-colour-not-in-picture", faint_folder)
    g = draw.load_json(os.path.join(lying, "geometry.json"))
    next(e for e in g["elements"] if e["id"] == "c1.d1")["fill"] = g["colors"]["ink"]
    dump(os.path.join(lying, "geometry.json"), g)
    run.must_fail(8, "colour-not-in-picture", "geometry.json names a dark text colour the picture does not show", lying, {"pixels"})

    # ---- rules 9 to 14: the green folder with one thing changed
    def changed(name, fn):
        folder = run.copy(name, green)
        fn(folder)
        return folder

    def edit(name, fn):
        def go(folder):
            obj = draw.load_json(os.path.join(folder, name))
            fn(obj)
            dump(os.path.join(folder, name), obj)
        return go

    run.must_fail(9, "unknown-palette", "the content file names a palette that does not ship",
                  changed("r09-palette", edit("content.json", lambda c: c.update(palette="neon"))), {"content"})
    run.must_fail(9, "unknown-font", "the content file names a font pair that does not ship",
                  changed("r09-font", edit("content.json", lambda c: c.update(font="space-grotesk"))), {"content"})
    run.must_fail(9, "other-font-file", "the picture was drawn with a font file that is not the shipped one",
                  changed("r09-font-file", edit("geometry.json", lambda g: g["fonts"][0].update(sha256="0" * 64))), {"content"})

    def small(folder):
        path = os.path.join(folder, "infographic.png")
        with Image.open(path) as im:
            im = im.resize((800, 1000))
        im.save(path)
    run.must_fail(10, "wrong-size", "the picture is resized to 800 x 1000", changed("r10-size", small), {"pixels"})

    run.must_fail(11, "unknown-card-type", "a card has the type timeline",
                  changed("r11-type", edit("content.json", lambda c: c["sections"][0]["cards"][1].update(type="timeline"))), {"content"})
    run.must_fail(11, "example-missing", "examples is true and one card has no example",
                  changed("r11-example-missing", edit("content.json", lambda c: c["sections"][0]["cards"][1].pop("example"))), {"content"})
    run.must_fail(11, "example-not-allowed", "examples is false and the cards carry examples",
                  changed("r11-example-extra", edit("content.json", lambda c: c.update(examples=False))), {"content"})

    run.must_fail(12, "example-without-source", "one example has no row in sources.json",
                  changed("r12-no-row", edit("sources.json", lambda s: s["rows"].pop())), {"content"})
    run.must_fail(12, "verdict-wrong", "the row of one example has the verdict wrong",
                  changed("r12-wrong", edit("sources.json", lambda s: s["rows"][0].update(verdict="wrong"))), {"content"})
    run.must_fail(12, "verdict-cannot-tell", "the row of one example has the verdict cannot tell",
                  changed("r12-cannot-tell", edit("sources.json", lambda s: s["rows"][1].update(verdict="cannot tell"))), {"content"})

    for name in ("sources.json", "geometry.json", "masks.png", "infographic.png"):
        run.must_fail(13, f"no-{name}", f"{name} is deleted from the folder",
                      changed(f"r13-no-{name}", lambda folder, name=name: os.remove(os.path.join(folder, name))), {"files"})

    def stray(folder):
        path = os.path.join(folder, "infographic.png")
        with Image.open(path) as im:
            im = im.convert("RGB")
        ImageDraw.Draw(im).rectangle([500, 900, 560, 930], fill=(200, 30, 30))
        im.save(path)
    run.must_fail(14, "stray-paint", "a red block is painted on the picture after it was drawn", changed("r14-stray", stray), {"pixels"})
    run.must_fail(14, "content-changed", "the subtitle is edited after the picture was drawn",
                  changed("r14-content", edit("content.json", lambda c: c.update(subtitle="Edited later."))), {"files"})

    def dropped(s):
        t = el(s, "c1.d1")
        t["text"] = t["text"].rsplit(" ", 1)[0]
        draw.measure(t)
    run.must_fail(14, "word-dropped", "the last word of a description is not drawn", run.drawn("r14-word-dropped", dropped), {"files"})

    # ---- rule 15
    def title_on_number(s):
        t, n = el(s, "c1.title"), el(s, "c1.num")
        draw.shift(t, n["rect"][0] - t["rect"][2] + 6, 0)
    run.must_fail(15, "texts-overlap", "a card title is moved onto the card number", run.drawn("r15-texts-overlap", title_on_number), BOTH)

    # ---- tampered geometry: the picture of rule 2 with the geometry file of the green sample
    tampered = run.copy("tampered-geometry", broken2)
    clean = draw.load_json(os.path.join(green, "geometry.json"))
    clean["attempt"] = 1
    dump(os.path.join(tampered, "geometry.json"), clean)
    report = check.check_folder(tampered, settings=SETTINGS)
    by_geometry = [f for f in report["findings"] if f["method"] == "geometry"]
    by_pixels = [f for f in report["findings"] if f["method"] == "pixels" and f["rule"] == 2]
    run.note(report["result"] == "fail" and not by_geometry and bool(by_pixels), "tampered",
             f"geometry.json is clean ({len(by_geometry)} geometry findings) and the pixels are not: "
             f"{'failed' if by_pixels else 'NOT FAILED'} by pixels, rule 2, {len(by_pixels)} finding(s)")

    # ---- cannot be drawn
    crossed = run.folder("cannot-be-drawn")
    dump(os.path.join(crossed, "content.json"), CROSSED)
    dump(os.path.join(crossed, "sources.json"), {"rows": []})
    code = draw.run(crossed, say=lambda *a: None)
    report = draw.load_json(os.path.join(crossed, "check-report.json"))
    named = [f for f in report["findings"] if f["rule"] == 1 and "Crossed Wires" in f["where"] and f.get("at")]
    ok = (code == 1 and os.path.exists(os.path.join(crossed, "infographic.FAILED.png"))
          and not os.path.exists(os.path.join(crossed, "infographic.png")) and report["attempt"] == draw.MAX_ATTEMPTS
          and len(report["earlier_attempts"]) == draw.MAX_ATTEMPTS - 1 and report["picture"] == "infographic.FAILED.png" and bool(named))
    place = f"{named[0]['where']} at {named[0]['at']}" if named else "no place"
    run.note(ok, "cannot", f"content that cannot be drawn clean: exit code {code}, attempt {report['attempt']} of {report['max_attempts']}, "
             f"infographic.FAILED.png kept, no infographic.png, report names rule 1 in {place}")
    again = check.check_folder(crossed, settings=SETTINGS, write=False)
    run.note(again["result"] == "fail" and any(f["rule"] == 13 for f in again["findings"]) and any(f["rule"] == 1 for f in again["findings"]),
             "cannot", "the checker run on the failed folder: fails, names the missing infographic.png and still names rule 1")

    # ---- the optional GIF
    gif = run.folder("gif")
    dump(os.path.join(gif, "content.json"), GREEN)
    dump(os.path.join(gif, "sources.json"), SOURCES)
    code = draw.run(gif, gif=True, say=lambda *a: None)
    with Image.open(os.path.join(gif, "infographic.gif")) as im:
        frames = im.n_frames
    run.note(code == 0 and frames == 3, "gif", f"--gif: exit code {code}, {frames} frames, the last frame is the checked picture")
    with Image.open(os.path.join(gif, "infographic.gif")) as im:
        first = im.convert("RGB")
    first.save(os.path.join(gif, "infographic.gif"))
    run.must_fail(14, "gif-last-frame", "the GIF is replaced by its first frame alone", gif, {"pixels"})

    # ---- fixtures: the other four card types, the other three palettes, the other two font pairs
    fixtures = os.path.join(os.path.dirname(HERE), "fixtures")
    for name in sorted(os.listdir(fixtures)) if os.path.isdir(fixtures) else []:
        src = os.path.join(fixtures, name)
        if not os.path.exists(os.path.join(src, "content.json")):
            continue
        stored = check.check_folder(src, settings=SETTINGS, write=False)
        fresh = run.folder("fixture-" + name)
        for f in ("content.json", "sources.json"):
            shutil.copy(os.path.join(src, f), fresh)
        code = draw.run(fresh, say=lambda *a: None)
        redrawn = draw.load_json(os.path.join(fresh, "check-report.json"))
        c = draw.load_json(os.path.join(src, "content.json"))
        types = sorted({card["type"] for sec in c["sections"] for card in sec["cards"]})
        run.note(stored["result"] == "pass" and code == 0 and redrawn["result"] == "pass", "fixture",
                 f"{name} (palette {draw.palette_name(c, SETTINGS)}, font {draw.font_name(c, SETTINGS)}, cards {', '.join(types)}): "
                 f"stored folder {stored['summary']}, drawn again {redrawn['summary']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Prove the infographic checker with broken samples.")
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
    rules = sorted({int(r.split()[2]) for r in run.rows if r[5:].startswith("rule")})
    missing = [r for r in check.RULES if r not in rules]
    if missing:
        run.failed += 1
        print(f"BAD  rules     no broken sample for rule(s) {missing}")
    print(f"selftest: {len(run.rows)} cases, {run.failed} failed, rules with a broken sample {rules}, {time.time() - start:.1f} s")
    return 1 if run.failed else 0


if __name__ == "__main__":
    sys.exit(main())
