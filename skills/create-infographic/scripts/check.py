#!/usr/bin/env python3
"""Check one infographic folder. Any finding fails the folder.

Usage:
    python3 check.py FOLDER

Reads content.json, sources.json, infographic.png, geometry.json and masks.png, writes
check-report.json and prints one line per finding. Exit codes: 0 no finding, 1 any finding.

Rules 1 to 7 and 15 are measured twice, by two methods that share no code:

  geometry  arithmetic on the rectangles and arrow paths the drawing program listed in geometry.json
  pixels    the per-element masks in masks.png, grown by the clearance and tested against each other,
            the canvas edge and the footer band

Either method alone fails the folder. A geometry file that was edited to look clean is caught by
the pixel method, and rule 14 ties the masks to the picture. Pillow is the only dependency.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)

W, H = 1080, 1350
FOOTER_BAND = 60
BAND_TOP = H - FOOTER_BAND
MAX_ATTEMPTS = 5
PALETTES = ("paper", "midnight", "signal", "ember")
FONT_PAIRS = ("poppins", "inter", "plus-jakarta-sans")
CARD_TYPES = ("flow", "text", "steps", "stat", "compare")
REQUIRED = ("content.json", "infographic.png", "geometry.json", "masks.png", "sources.json")

# Minimum clearances in pixels of the 1080 x 1350 picture. There is no other tolerance.
# The pixel method tests one pixel less, because a mask edge is rounded to whole pixels.
CLEAR = {
    "arrow_arrow": 4,   # between two arrows, heads included
    "arrow_box": 4,     # between an arrow and a box it does not start or end at
    "arrow_text": 3,    # between an arrow and any text
    "box_box": 4,       # between two boxes of one card
    "card_card": 4,     # between two cards (shadow included), and between a card and a section header
    "text_inset": 1,    # between text and the inner edge of the border of its box or card
    "text_text": 1,     # between two text blocks, and between text and a box it does not belong to
    "pixel_slack": 1,
}

RULES = {
    1: "an arrow crosses or touches another arrow, or an arrow end is not on its own point of its box",
    2: "an arrow runs through a box it does not start or end at",
    3: "an arrow runs through text",
    4: "text spills out of its box or card",
    5: "two boxes or two cards touch or overlap",
    6: "something runs into the footer band or off the canvas",
    7: "the footer text is missing, differs from settings.json, or is covered",
    8: "a text and background pair is below the contrast minimum",
    9: "the palette, the font pair or a font file is not a shipped one",
    10: "the image is not 1080 x 1350",
    11: "a card type is unknown, or the example strips do not match the examples switch",
    12: "an example has no row in sources.json, or its verdict is not correct",
    13: "a file of the output folder is missing or unreadable",
    14: "the picture, the masks, the geometry and the content file do not describe the same drawing",
    15: "a text block overlaps another text block or a box it does not belong to",
}


class Report:
    def __init__(self):
        self.findings = []
        self.tests = {}
        self._seen = set()

    def add(self, rule, method, where, detail, at=None):
        key = (rule, method, where, detail)
        if key in self._seen:
            return
        self._seen.add(key)
        f = {"rule": rule, "name": RULES[rule], "method": method, "where": where, "detail": detail}
        if at:
            f["at"] = [round(v, 1) for v in at]
        self.findings.append(f)

    def test(self, rule, method, n=1):
        key = f"rule {rule} {method}"
        self.tests[key] = self.tests.get(key, 0) + n


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _where(card, names):
    return f'card {card[1:]} "{names.get(card, "")}"' if card else "page"


# ---------------------------------------------------------------------------------------------
# Content rules (9, 11, 12): the content file, the sources file and the shipped palettes and fonts
# ---------------------------------------------------------------------------------------------

def _norm(s):
    return " ".join(str(s).split()).rstrip(".").casefold()


def content_rules(rep, content, sources, geometry, settings):
    palettes = _load(os.path.join(SKILL, "palettes.json"))
    fonts = _load(os.path.join(SKILL, "fonts", "fonts.json"))
    pal = str(content.get("palette") or settings["default_palette"]).strip().lower()
    pair = str(content.get("font") or settings["default_font"]).strip().lower().replace(" ", "-")
    rep.test(9, "content", 2)
    if pal not in PALETTES or pal not in palettes:
        rep.add(9, "content", "content.json", f"palette {pal!r} is not one of {', '.join(PALETTES)}")
    if pair not in FONT_PAIRS or pair not in fonts["pairs"]:
        rep.add(9, "content", "content.json", f"font pair {pair!r} is not one of {', '.join(FONT_PAIRS)}")
    if sorted(palettes) != sorted(PALETTES) or sorted(fonts["pairs"]) != sorted(FONT_PAIRS):
        rep.add(9, "content", "skill folder", "palettes.json or fonts.json does not hold exactly the shipped palettes and font pairs")
    for name, want in fonts["sha256"].items():
        rep.test(9, "content")
        path = os.path.join(SKILL, "fonts", name)
        if not os.path.exists(path) or _sha256(path) != want:
            rep.add(9, "content", f"fonts/{name}", "the font file is missing or is not the shipped one")
    if geometry is not None:
        if geometry.get("palette") != pal or geometry.get("colors") != palettes.get(pal):
            rep.add(9, "content", "geometry.json", f"the picture was drawn with palette {geometry.get('palette')!r}, the content file asks for {pal!r} with the shipped colours")
        if geometry.get("font") != pair:
            rep.add(9, "content", "geometry.json", f"the picture was drawn with font pair {geometry.get('font')!r}, the content file asks for {pair!r}")
        want_files = sorted({fonts["pairs"][pair][r]["file"] for r in ("heading", "body")}) if pair in fonts["pairs"] else []
        used = geometry.get("fonts") or []
        if sorted(u.get("file") for u in used) != want_files:
            rep.add(9, "content", "geometry.json", "the picture was not drawn with the font files of its font pair")
        for u in used:
            if fonts["sha256"].get(u.get("file")) != u.get("sha256"):
                rep.add(9, "content", f"fonts/{u.get('file')}", "the picture was drawn with a font file that is not the shipped one")

    examples = content.get("examples")
    rows = {}
    for row in (sources or {}).get("rows", []) if isinstance(sources, dict) else []:
        rows.setdefault(row.get("id"), []).append(row)
    n = 0
    for sec in content.get("sections", []):
        for card in sec.get("cards", []):
            n += 1
            where = f'card {n} "{card.get("title", "")}"'
            rep.test(11, "content")
            if card.get("type") not in CARD_TYPES:
                rep.add(11, "content", where, f"card type {card.get('type')!r} is not one of {', '.join(CARD_TYPES)}")
            has = bool(str(card.get("example") or "").strip())
            if examples is True and not has:
                rep.add(11, "content", where, "examples is true and this card has no example")
            if examples is not True and has:
                rep.add(11, "content", where, "examples is false and this card has an example")
            if examples is True and has:
                rep.test(12, "content")
                mine = [r for r in rows.get(card.get("title"), []) if _norm(r.get("claim")) == _norm(card["example"])]
                if not mine:
                    rep.add(12, "content", where, "the example has no row in sources.json with this card title as id and the example as claim")
                for r in mine:
                    if r.get("verdict") != "correct":
                        rep.add(12, "content", where, f"the verdict of the example's row is {r.get('verdict')!r}, it must be 'correct'")
                    if not str(r.get("url") or "").strip() or not str(r.get("quote") or "").strip():
                        rep.add(12, "content", where, "the example's row has no url or no quote")
    if not isinstance(examples, bool):
        rep.add(11, "content", "content.json", "examples must be true or false")


# ---------------------------------------------------------------------------------------------
# Method 1, geometry: rectangles and arrow paths from geometry.json. No image is read here.
# ---------------------------------------------------------------------------------------------

def _sep(a, b):
    """Distance between two rectangles. Negative when they overlap."""
    return max(max(a[0], b[0]) - min(a[2], b[2]), max(a[1], b[1]) - min(a[3], b[3]))


def _in(r, box):
    return r[0] >= box[0] and r[1] >= box[1] and r[2] <= box[2] and r[3] <= box[3]


def _grow(r, m):
    return [r[0] - m, r[1] - m, r[2] + m, r[3] + m]


def _union(a, b):
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


def _sign(v):
    return (v > 0.005) - (v < -0.005)


def _arrow_rects(a):
    """The rectangles an arrow covers: one per straight run, square at each corner, plus the head."""
    pts, hw = a["points"], a["width"] / 2
    hl, hh = a["head"]
    tip, prev = pts[-1], pts[-2]
    dx, dy = _sign(tip[0] - prev[0]), _sign(tip[1] - prev[1])
    base = [tip[0] - dx * hl, tip[1] - dy * hl]
    line = pts[:-1] + [base]
    rects = []
    for i in range(len(line) - 1):
        (ax, ay), (bx, by) = line[i], line[i + 1]
        ja, jb = i > 0, i < len(line) - 2
        if abs(ay - by) < 0.01:
            lo, hi = (ja, jb) if ax <= bx else (jb, ja)
            rects.append([min(ax, bx) - (hw if lo else 0), ay - hw, max(ax, bx) + (hw if hi else 0), ay + hw])
        elif abs(ax - bx) < 0.01:
            lo, hi = (ja, jb) if ay <= by else (jb, ja)
            rects.append([ax - hw, min(ay, by) - (hw if lo else 0), ax + hw, max(ay, by) + (hw if hi else 0)])
        else:   # a slanted run: its whole bounding box counts
            rects.append([min(ax, bx) - hw, min(ay, by) - hw, max(ax, bx) + hw, max(ay, by) + hw])
    if dx:
        rects.append([min(tip[0], base[0]), tip[1] - hh, max(tip[0], base[0]), tip[1] + hh])
    else:
        rects.append([tip[0] - hh, min(tip[1], base[1]), tip[0] + hh, max(tip[1], base[1])])
    return rects


def _extent(rects):
    out = list(rects[0])
    for r in rects[1:]:
        out = _union(out, r)
    return out


def geometry_method(rep, G, settings, names):
    M = "geometry"
    els = G["elements"]
    by_id = {e["id"]: e for e in els}
    cards = [e for e in els if e["cls"] == "card"]
    shadows = {e["card"]: e for e in els if e["cls"] == "shadow"}
    boxes = [e for e in els if e["cls"] == "box"]
    texts = [e for e in els if e["cls"] == "text"]
    arrows = [e for e in els if e["cls"] == "arrow"]
    ar = {a["id"]: _arrow_rects(a) for a in arrows}
    canvas, band = [0, 0, W, H], [0, BAND_TOP, W, H]

    def near(ra, rb):
        best = None
        for x in ra:
            for y in rb:
                s = _sep(x, y)
                if best is None or s < best[0]:
                    best = (s, _union(x, y))
        return best

    def gap(s):
        return "overlap" if s < 0 else f"are {s:.1f} px apart"

    # rule 1
    for i, a in enumerate(arrows):
        for b in arrows[i + 1:]:
            if a["card"] != b["card"]:
                continue
            rep.test(1, M)
            s, at = near(ar[a["id"]], ar[b["id"]])
            if s < CLEAR["arrow_arrow"]:
                rep.add(1, M, _where(a["card"], names), f"arrows {a['id']} and {b['id']} {gap(s)}, the minimum is {CLEAR['arrow_arrow']} px", at)
        for end, pt, bid in (("start", a["points"][0], a["src"]), ("end", a["points"][-1], a["dst"])):
            rep.test(1, M)
            box = by_id.get(bid)
            r = box["rect"] if box else None
            on = r is not None and _in([pt[0], pt[1], pt[0], pt[1]], _grow(r, 0.7)) and not (
                r[0] + 0.7 < pt[0] < r[2] - 0.7 and r[1] + 0.7 < pt[1] < r[3] - 0.7)
            if not on:
                rep.add(1, M, _where(a["card"], names), f"the {end} of arrow {a['id']} is not on the edge of its box {bid}", [pt[0], pt[1], pt[0], pt[1]])
    ends = [(a, pt) for a in arrows for pt in (a["points"][0], a["points"][-1])]
    for i, (a, pa) in enumerate(ends):
        for b, pb in ends[i + 1:]:
            if a is not b and a["card"] == b["card"] and max(abs(pa[0] - pb[0]), abs(pa[1] - pb[1])) < CLEAR["arrow_arrow"]:
                rep.add(1, M, _where(a["card"], names), f"arrows {a['id']} and {b['id']} share a point on a box", [pa[0], pa[1], pb[0], pb[1]])

    # rule 2
    for a in arrows:
        card = by_id.get(a["card"])
        rep.test(2, M)
        if card is None or not all(_in(r, _grow(card["rect"], -card["border_w"])) for r in ar[a["id"]]):
            rep.add(2, M, _where(a["card"], names), f"arrow {a['id']} leaves its card", _extent(ar[a["id"]]))
        for b in boxes:
            if b["card"] != a["card"]:
                continue
            rep.test(2, M)
            if b["id"] in (a["src"], a["dst"]):
                inner = _grow(b["rect"], -(b["border_w"] + 1))
                if any(_sep(r, inner) < 0 for r in ar[a["id"]]):
                    rep.add(2, M, _where(a["card"], names), f"arrow {a['id']} runs into its own box {b['id']}", b["rect"])
            else:
                s, at = near(ar[a["id"]], [b["rect"]])
                if s < CLEAR["arrow_box"]:
                    rep.add(2, M, _where(a["card"], names), f"arrow {a['id']} and box {b['id']} {gap(s)}, the minimum is {CLEAR['arrow_box']} px", at)

    # rule 3
    for a in arrows:
        for t in texts:
            if t["card"] != a["card"]:
                continue
            rep.test(3, M)
            s, at = near(ar[a["id"]], [t["rect"]])
            if s < CLEAR["arrow_text"]:
                rep.add(3, M, _where(a["card"], names), f"arrow {a['id']} and text {t['id']} {t['text']!r} {gap(s)}, the minimum is {CLEAR['arrow_text']} px", at)

    # rule 4
    for t in texts:
        rep.test(4, M)
        c = t["container"]
        if c == "page":
            room = [0, 0, W, BAND_TOP]
        elif c == "footer":
            room = band
        elif c in by_id:
            room = _grow(by_id[c]["rect"], -(max(by_id[c]["border_w"], 2) + CLEAR["text_inset"]))
        else:
            rep.add(4, M, _where(t["card"], names), f"text {t['id']} {t['text']!r} names a box {c!r} that is not in the drawing", t["rect"])
            continue
        if not _in(t["rect"], room):
            rep.add(4, M, _where(t["card"], names), f"text {t['id']} {t['text']!r} spills out of {c}", t["rect"])

    # rule 5
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a["card"] != b["card"]:
                continue
            rep.test(5, M)
            s = _sep(a["rect"], b["rect"])
            if s < CLEAR["box_box"]:
                rep.add(5, M, _where(a["card"], names), f"boxes {a['id']} and {b['id']} {gap(s)}, the minimum is {CLEAR['box_box']} px", _union(a["rect"], b["rect"]))
        if a["card"]:
            card = by_id.get(a["card"])
            rep.test(5, M)
            if card is None or not _in(a["rect"], _grow(card["rect"], -card["border_w"])):
                rep.add(5, M, _where(a["card"], names), f"box {a['id']} crosses the edge of its card", a["rect"])

    def whole(card):
        sh = shadows.get(card["id"])
        return _union(card["rect"], sh["rect"]) if sh else card["rect"]

    for i, a in enumerate(cards):
        for b in cards[i + 1:]:
            rep.test(5, M)
            s = _sep(whole(a), whole(b))
            if s < CLEAR["card_card"]:
                rep.add(5, M, f"{_where(a['id'], names)} and {_where(b['id'], names)}", f"cards {a['id']} and {b['id']} {gap(s)}, the minimum is {CLEAR['card_card']} px", _union(a["rect"], b["rect"]))
        for b in boxes:
            if b["card"] is None:
                rep.test(5, M)
                s = _sep(whole(a), b["rect"])
                if s < CLEAR["card_card"]:
                    rep.add(5, M, _where(a["id"], names), f"card {a['id']} and {b['id']} {gap(s)}, the minimum is {CLEAR['card_card']} px", _union(a["rect"], b["rect"]))

    # rule 6
    for e in els:
        rep.test(6, M)
        for r in ar[e["id"]] if e["cls"] == "arrow" else [e["rect"]]:
            if not _in(r, canvas):
                rep.add(6, M, _where(e["card"], names), f"{e['cls']} {e['id']} runs off the canvas", r)
            elif e["kind"] != "footer" and r[3] > BAND_TOP:
                rep.add(6, M, _where(e["card"], names), f"{e['cls']} {e['id']} runs into the footer band, which starts at y {BAND_TOP}", r)

    # rule 7
    rep.test(7, M)
    foot = [t for t in texts if t["kind"] == "footer"]
    if len(foot) != 1:
        rep.add(7, M, "footer", f"the drawing holds {len(foot)} footer texts, it must hold one")
    for f in foot:
        if f["text"] != settings["footer"]:
            rep.add(7, M, "footer", f"the footer reads {f['text']!r}, settings.json says {settings['footer']!r}", f["rect"])
        if not _in(f["rect"], band):
            rep.add(7, M, "footer", "the footer text is not inside the footer band", f["rect"])
        for e in els:
            if e is not f and any(_sep(r, f["rect"]) < 0 for r in (ar[e["id"]] if e["cls"] == "arrow" else [e["rect"]])):
                rep.add(7, M, "footer", f"the footer text is covered by {e['cls']} {e['id']}", f["rect"])

    # rule 15
    for i, a in enumerate(texts):
        for b in texts[i + 1:]:
            if a["card"] != b["card"]:
                continue
            rep.test(15, M)
            s = _sep(a["rect"], b["rect"])
            if s < CLEAR["text_text"]:
                rep.add(15, M, _where(a["card"], names), f"texts {a['id']} {a['text']!r} and {b['id']} {b['text']!r} {gap(s)}", _union(a["rect"], b["rect"]))
        for b in boxes:
            if b["card"] != a["card"] or b["id"] == a["container"]:
                continue
            rep.test(15, M)
            s = _sep(a["rect"], b["rect"])
            if s < CLEAR["text_text"]:
                rep.add(15, M, _where(a["card"], names), f"text {a['id']} {a['text']!r} and box {b['id']} {gap(s)}", _union(a["rect"], b["rect"]))


# ---------------------------------------------------------------------------------------------
# Method 2, pixels: the masks in masks.png. geometry.json is not read here.
# ---------------------------------------------------------------------------------------------

_ANY = [0] + [255] * 255
_SOLID = [0] * 250 + [255] * 6


class Mask:
    def __init__(self, entry, atlas):
        self.id, self.cls, self.kind, self.card = entry["id"], entry["cls"], entry["kind"], entry["card"]
        self.container, self.src, self.dst = entry.get("container"), entry.get("src"), entry.get("dst")
        self.size = entry.get("size")
        self.x, self.y = entry["at"]
        self.raw = self.any = self.solid = self.box = None
        if entry.get("atlas"):
            ax, ay, w, h = entry["atlas"]
            crop = atlas.crop((ax, ay, ax + w, ay + h))
            self.raw = crop
            self.any = crop.point(_ANY)
            self.solid = crop.point(_SOLID)
            bb = self.any.getbbox()
            if bb:
                self.box = [self.x + bb[0], self.y + bb[1], self.x + bb[2], self.y + bb[3]]
            else:
                self.any = None


def load_masks(path):
    with Image.open(path) as im:
        index = json.loads(im.text["index"])
        atlas = im.convert("L")
    return [Mask(e, atlas) for e in index]


def _place(img, m, region):
    return img.crop((region[0] - m.x, region[1] - m.y, region[2] - m.x, region[3] - m.y))


def _meet(a, b, clear):
    """Where mask a, grown by `clear` pixels, has a pixel in common with mask b. None when nowhere."""
    if a.any is None or b.any is None:
        return None
    g = _grow(a.box, clear)
    r = [max(g[0], b.box[0]), max(g[1], b.box[1]), min(g[2], b.box[2]), min(g[3], b.box[3])]
    if r[0] >= r[2] or r[1] >= r[3]:
        return None
    A = _place(a.any, a, _grow(r, clear))
    if clear:
        A = A.filter(ImageFilter.MaxFilter(2 * clear + 1)).crop((clear, clear, clear + r[2] - r[0], clear + r[3] - r[1]))
    hit = ImageChops.multiply(A, _place(b.any, b, r)).getbbox()
    return [r[0] + hit[0], r[1] + hit[1], r[0] + hit[2], r[1] + hit[3]] if hit else None


def _core(c, region, inset):
    """The solid inside of mask c, shrunk by `inset` pixels, over `region`."""
    C = _place(c.solid, c, _grow(region, inset))
    if inset:
        C = C.filter(ImageFilter.MinFilter(2 * inset + 1)).crop((inset, inset, inset + region[2] - region[0], inset + region[3] - region[1]))
    return C


def _outside(t, c, inset):
    """Where mask t has a pixel outside the solid inside of mask c shrunk by `inset`."""
    if t.any is None:
        return None
    if c.any is None:
        return t.box
    out = ImageChops.subtract(_place(t.any, t, t.box), _core(c, t.box, inset)).getbbox()
    return [t.box[0] + out[0], t.box[1] + out[1], t.box[0] + out[2], t.box[1] + out[3]] if out else None


def _inside(t, c, inset):
    """Where mask t has a pixel in the solid inside of mask c shrunk by `inset`."""
    if t.any is None or c.any is None:
        return None
    hit = ImageChops.multiply(_place(t.any, t, t.box), _core(c, t.box, inset)).getbbox()
    return [t.box[0] + hit[0], t.box[1] + hit[1], t.box[0] + hit[2], t.box[1] + hit[3]] if hit else None


def _footer_shape(text, size, spec):
    """The footer text of settings.json rendered here, at each of nine sub-pixel positions."""
    f = ImageFont.truetype(os.path.join(SKILL, "fonts", spec["file"]), int(round(size * 3)))
    if spec.get("variation"):
        f.set_variation_by_name(spec["variation"])
    l, t, r, b = f.getbbox(text, anchor="ls")
    w, h = (r - l) // 3 + 4, (b - t) // 3 + 4
    for ox in range(3):
        for oy in range(3):
            im = Image.new("L", (w * 3, h * 3), 0)
            ImageDraw.Draw(im).text((3 + ox - l, 3 + oy - t), text, font=f, fill=255, anchor="ls")
            im = im.reduce(3)
            bb = im.getbbox()
            if bb:
                yield im.crop(bb)


def _same_shape(a, b):
    """Share of pixels on which two L images agree in ink, counted over the ink of either."""
    if abs(a.size[0] - b.size[0]) > 2 or abs(a.size[1] - b.size[1]) > 2:
        return 0.0
    w, h = max(a.size[0], b.size[0]), max(a.size[1], b.size[1])
    A = Image.new("L", (w, h), 0)
    B = Image.new("L", (w, h), 0)
    A.paste(a.point(lambda v: 255 if v >= 128 else 0), (0, 0))
    B.paste(b.point(lambda v: 255 if v >= 128 else 0), (0, 0))
    both = ImageChops.multiply(A, B).histogram()[255]
    either = ImageChops.lighter(A, B).histogram()[255]
    return both / either if either else 0.0


def pixel_method(rep, masks, png, settings, names, body_font, ink):
    M = "pixels"
    slack = CLEAR["pixel_slack"]
    by_id = {m.id: m for m in masks}
    arrows = [m for m in masks if m.cls == "arrow"]
    boxes = [m for m in masks if m.cls == "box"]
    texts = [m for m in masks if m.cls == "text"]
    cards = [m for m in masks if m.cls == "card"]
    shadows = [m for m in masks if m.cls == "shadow"]

    # rule 1
    for i, a in enumerate(arrows):
        for b in arrows[i + 1:]:
            if a.card == b.card:
                rep.test(1, M)
                at = _meet(a, b, CLEAR["arrow_arrow"] - slack)
                if at:
                    rep.add(1, M, _where(a.card, names), f"the masks of arrows {a.id} and {b.id} come within {CLEAR['arrow_arrow']} px", at)

    # rule 2
    for a in arrows:
        card = by_id.get(a.card)
        rep.test(2, M)
        at = _outside(a, card, 4) if card else a.box
        if at:
            rep.add(2, M, _where(a.card, names), f"the mask of arrow {a.id} leaves its card", at)
        for b in boxes:
            if b.card != a.card:
                continue
            rep.test(2, M)
            if b.id in (a.src, a.dst):
                at = _inside(a, b, 3)
                if at:
                    rep.add(2, M, _where(a.card, names), f"the mask of arrow {a.id} runs into its own box {b.id}", at)
            else:
                at = _meet(a, b, CLEAR["arrow_box"] - slack)
                if at:
                    rep.add(2, M, _where(a.card, names), f"the masks of arrow {a.id} and box {b.id} come within {CLEAR['arrow_box']} px", at)

    # rule 3
    for a in arrows:
        for t in texts:
            if t.card == a.card:
                rep.test(3, M)
                at = _meet(a, t, CLEAR["arrow_text"] - slack)
                if at:
                    rep.add(3, M, _where(a.card, names), f"the masks of arrow {a.id} and text {t.id} come within {CLEAR['arrow_text']} px", at)

    # rule 4
    for t in texts:
        rep.test(4, M)
        if t.box is None:
            continue
        if t.container in ("page", "footer"):
            room = [0, 0, W, BAND_TOP] if t.container == "page" else [0, BAND_TOP, W, H]
            at = None if _in(t.box, room) else t.box
        elif t.container in by_id:
            c = by_id[t.container]
            at = _outside(t, c, 4 if c.cls == "card" else 3)
        else:
            at = t.box
        if at:
            rep.add(4, M, _where(t.card, names), f"the mask of text {t.id} has pixels outside {t.container}", at)

    # rule 5
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a.card == b.card:
                rep.test(5, M)
                at = _meet(a, b, CLEAR["box_box"] - slack)
                if at:
                    rep.add(5, M, _where(a.card, names), f"the masks of boxes {a.id} and {b.id} come within {CLEAR['box_box']} px", at)
        if a.card:
            rep.test(5, M)
            card = by_id.get(a.card)
            at = _outside(a, card, 3) if card else a.box
            if at:
                rep.add(5, M, _where(a.card, names), f"the mask of box {a.id} crosses the edge of its card", at)
    solids = cards + shadows
    for i, a in enumerate(solids):
        for b in solids[i + 1:]:
            if a.card != b.card:
                rep.test(5, M)
                at = _meet(a, b, CLEAR["card_card"] - slack)
                if at:
                    rep.add(5, M, f"{_where(a.card, names)} and {_where(b.card, names)}", f"the masks of {a.id} and {b.id} come within {CLEAR['card_card']} px", at)
        for b in boxes:
            if b.card is None:
                rep.test(5, M)
                at = _meet(a, b, CLEAR["card_card"] - slack)
                if at:
                    rep.add(5, M, _where(a.card, names), f"the masks of {a.id} and {b.id} come within {CLEAR['card_card']} px", at)

    # rule 6
    for m in masks:
        rep.test(6, M)
        if m.box is None:
            continue
        if not _in(m.box, [0, 0, W, H]):
            rep.add(6, M, _where(m.card, names), f"the mask of {m.cls} {m.id} has pixels off the canvas", m.box)
        elif m.kind != "footer" and m.box[3] > BAND_TOP:
            rep.add(6, M, _where(m.card, names), f"the mask of {m.cls} {m.id} has pixels in the footer band, which starts at y {BAND_TOP}", m.box)

    # rule 7
    rep.test(7, M)
    foot = [m for m in masks if m.kind == "footer" and m.box is not None]
    if len(foot) != 1:
        rep.add(7, M, "footer", f"the masks hold {len(foot)} footer texts with ink, there must be one")
    for f in foot:
        if not _in(f.box, [0, BAND_TOP, W, H]):
            rep.add(7, M, "footer", "the mask of the footer text is not inside the footer band", f.box)
        got = _place(f.raw, f, f.box)
        best = max((_same_shape(got, want) for want in _footer_shape(settings["footer"], f.size or 20, body_font)), default=0.0)
        if best < 0.9:
            rep.add(7, M, "footer", f"the footer in the picture does not read {settings['footer']!r} (shape match {best:.2f}, minimum 0.90)", f.box)
        for m in masks:
            if m is not f:
                at = _meet(f, m, 0)
                if at:
                    rep.add(7, M, "footer", f"the footer text is covered by {m.cls} {m.id}", at)
        if png is not None:
            solid = _place(f.solid, f, f.box)
            if solid.getbbox():
                seen = ImageStat.Stat(png.crop(tuple(f.box)), mask=solid).median
                if max(abs(a - b) for a, b in zip(seen, ink)) > 16:
                    rep.add(7, M, "footer", f"the footer text is painted over in the picture (colour {tuple(seen)})", f.box)

    # rule 15
    for i, a in enumerate(texts):
        for b in texts[i + 1:]:
            if a.card == b.card:
                rep.test(15, M)
                at = _meet(a, b, 0)
                if at:
                    rep.add(15, M, _where(a.card, names), f"the masks of texts {a.id} and {b.id} overlap", at)
        for b in boxes:
            if b.card == a.card and b.id != a.container:
                rep.test(15, M)
                at = _meet(a, b, 0)
                if at:
                    rep.add(15, M, _where(a.card, names), f"the masks of text {a.id} and box {b.id} overlap", at)


# ---------------------------------------------------------------------------------------------
# Rule 8 (contrast) and rule 14 (the files describe one drawing)
# ---------------------------------------------------------------------------------------------

def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lum(c):
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((_lum(_rgb(a)), _lum(_rgb(b))), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def contrast_rule(rep, G, masks, png, names):
    by_id = {m.id: m for m in masks} if masks else {}
    for e in G["elements"]:
        if e["cls"] not in ("text", "arrow"):
            continue
        rep.test(8, "colours")
        large = e["cls"] == "arrow" or e["size"] >= 24 or (e["bold"] and e["size"] >= 19)
        need = 3.0 if large else 4.5
        ratio = contrast(e["fill"], e["bg"])
        what = f"arrow {e['id']}" if e["cls"] == "arrow" else f"text {e['id']} {e['text']!r} ({e['size']:g} px{', bold' if e['bold'] else ''})"
        if ratio < need:
            rep.add(8, "colours", _where(e["card"], names), f"{what}: #{e['fill']} on #{e['bg']} is {ratio:.2f}:1, the minimum is {need}:1")
        m = by_id.get(e["id"])
        if png is None or m is None or m.box is None:
            continue
        # the colours named in geometry.json must be the colours in the picture
        rep.test(8, "pixels")
        region = [max(0, m.box[0] - 2), max(0, m.box[1] - 2), min(W, m.box[2] + 2), min(H, m.box[3] + 2)]
        if region[0] >= region[2] or region[1] >= region[3]:
            continue   # wholly off the canvas, which rule 6 reports
        crop = png.crop(tuple(region))
        solid = _place(m.solid, m, region)
        if solid.histogram()[255] >= 3:
            seen = ImageStat.Stat(crop, mask=solid).median
            if max(abs(a - b) for a, b in zip(seen, _rgb(e["fill"]))) > 24:
                rep.add(8, "pixels", _where(e["card"], names), f"{what}: the picture shows colour {tuple(seen)}, geometry.json says #{e['fill']}", m.box)
        if e["cls"] == "text":
            ground = ImageChops.invert(_place(m.any, m, region).filter(ImageFilter.MaxFilter(5)))
            if ground.histogram()[255] >= 3:
                # the most frequent colour around the letters: a flat fill wins over any edge pixel
                marker = (1, 254, 3)
                shown = Image.composite(crop, Image.new("RGB", crop.size, marker), ground)
                count, seen = max((c for c in shown.getcolors(crop.size[0] * crop.size[1]) if c[1] != marker), default=(0, marker))
                if count >= 4 and max(abs(a - b) for a, b in zip(seen, _rgb(e["bg"]))) > 6:
                    rep.add(8, "pixels", _where(e["card"], names), f"{what}: the picture shows background {tuple(seen)}, geometry.json says #{e['bg']}", m.box)


def integrity_rule(rep, folder, content, G, masks, png, names):
    M = "files"
    rep.test(14, M)
    if G.get("content_sha256") != _sha256(os.path.join(folder, "content.json")):
        rep.add(14, M, "content.json", "the content file changed after the picture was drawn, draw it again")
    if not (isinstance(G.get("attempt"), int) and 1 <= G["attempt"] <= MAX_ATTEMPTS):
        rep.add(14, M, "geometry.json", f"attempt {G.get('attempt')!r} is not between 1 and {MAX_ATTEMPTS}")
    gid = {e["id"]: e for e in G["elements"]}
    mid = {m.id: m for m in masks}
    for i in sorted(set(gid) ^ set(mid)):
        rep.add(14, M, i, "the element is in only one of geometry.json and masks.png")
    for i in sorted(set(gid) & set(mid)):
        e, m = gid[i], mid[i]
        rep.test(14, M)
        same = e["cls"] == m.cls and e["kind"] == m.kind and e["card"] == m.card and e.get("container") == m.container \
            and e.get("src") == m.src and e.get("dst") == m.dst
        if not same:
            rep.add(14, M, i, "geometry.json and masks.png disagree on what this element is or belongs to")
            continue
        ext = _extent(_arrow_rects(e)) if e["cls"] == "arrow" else e["rect"]
        if m.box is None:
            rep.add(14, M, i, "the element has no pixel in masks.png", ext)
        elif max(abs(a - b) for a, b in zip(ext, m.box)) > 3:
            rep.add(14, M, i, f"geometry.json puts the element at {[round(v, 1) for v in ext]}, its mask is at {m.box}", m.box)
    n = 0
    for sec in content.get("sections", []):
        for card in sec.get("cards", []):
            n += 1
            cid = f"c{n}"
            rep.test(14, M)
            if cid not in gid:
                rep.add(14, M, f'card {n} "{card.get("title", "")}"', "the card is in the content file and not in the drawing")
            elif card.get("type") == "flow":
                nb = sum(1 for e in G["elements"] if e["card"] == cid and e["kind"] == "node")
                na = sum(1 for e in G["elements"] if e["card"] == cid and e["cls"] == "arrow")
                if nb != len(card.get("nodes", [])) or na != len(card.get("edges", [])):
                    rep.add(14, M, _where(cid, names), f"the drawing holds {nb} boxes and {na} arrows, the content file holds {len(card.get('nodes', []))} and {len(card.get('edges', []))}")
    if sum(1 for e in G["elements"] if e["cls"] == "card") != n:
        rep.add(14, M, "geometry.json", "the drawing does not hold one card per card of the content file")
    # every string of the content file is drawn, word for word, and nothing else is
    drawn = {}
    for e in G["elements"]:
        if e["cls"] == "text":
            drawn.setdefault((e["card"], e["kind"]), []).append(e["text"])

    def words(card, kind, strings, wrapped=False):
        rep.test(14, M)
        got = drawn.pop((card, kind), [])
        strings = [" ".join(str(s).split()) for s in strings if str(s).strip()]
        if wrapped and got:
            got = [" ".join(" ".join(got).split())]
        if got != strings:
            rep.add(14, M, _where(card, names), f"the drawing shows {got!r} as {kind}, the content file says {strings!r}")

    secs = content.get("sections", [])
    words(None, "title", content.get("title", []))
    words(None, "subtitle", [content.get("subtitle", "")], True)
    words(None, "section-label", [s.get("label", "") for s in secs])
    words(None, "section-tag", [s.get("tag", "") for s in secs if s.get("label")])
    n = 0
    for sec in secs:
        for card in sec.get("cards", []):
            n += 1
            cid = f"c{n}"
            words(cid, "card-title", [card.get("title", "")])
            words(cid, "card-number", [f"{n:02d}"])
            words(cid, "description", [card.get("text", "")], True)
            words(cid, "example", [card.get("example") or ""], True)
            words(cid, "example-label", ["Example:"] if card.get("example") else [])
            words(cid, "node-label", [x.get("label", "") for x in card.get("nodes", [])] if card.get("type") == "flow" else [])
            steps = card.get("steps", []) if card.get("type") == "steps" else []
            words(cid, "step", steps)
            words(cid, "step-number", [str(i + 1) for i in range(len(steps))])
            words(cid, "stat-value", [card.get("value", "")] if card.get("type") == "stat" else [])
            words(cid, "stat-label", [card.get("label", "")] if card.get("type") == "stat" else [], True)
            sides = [card.get(s) or {} for s in ("left", "right")] if card.get("type") == "compare" else []
            words(cid, "panel-label", [s.get("label", "") for s in sides])
            words(cid, "panel-item", [i for s in sides for i in s.get("items", [])])
    for (card, kind), got in drawn.items():
        if kind != "footer":
            rep.add(14, M, _where(card, names), f"the drawing shows {got!r} as {kind}, which is not in the content file")
    if png is not None and png.size == (W, H):
        # every pixel of the picture that is not page background must belong to a mask
        rep.test(14, "pixels")
        cover = Image.new("L", (W, H), 0)
        for m in masks:
            if m.any is not None:
                cover.paste(255, (m.x, m.y), m.any)
        cover = cover.filter(ImageFilter.MaxFilter(3))
        diff = ImageChops.difference(png, Image.new("RGB", (W, H), _rgb(G["colors"]["bg"])))
        r, g, b = diff.split()
        ink = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > 12 else 0)
        stray = ImageChops.multiply(ink, ImageChops.invert(cover)).getbbox()
        if stray:
            rep.add(14, "pixels", "infographic.png", "the picture holds something that is in no mask", stray)
    gif = os.path.join(folder, "infographic.gif")
    if os.path.exists(gif) and png is not None:
        rep.test(14, "pixels")
        with Image.open(gif) as im:
            frames = getattr(im, "n_frames", 1)
            im.seek(frames - 1)
            last = im.convert("RGB")
        if last.size != png.size or frames != n + 1:
            rep.add(14, "pixels", "infographic.gif", f"the GIF has {frames} frames of size {last.size}, it must have {n + 1} of size {png.size}")
        elif max(ImageStat.Stat(ImageChops.difference(last, png)).mean) > 8:
            rep.add(14, "pixels", "infographic.gif", "the last frame of the GIF is not the checked picture")


# ---------------------------------------------------------------------------------------------
# The folder
# ---------------------------------------------------------------------------------------------

def check_folder(folder, settings=None, write=True):
    """Check one output folder. Returns the report and, unless write is False, saves it."""
    settings = settings or _load(os.path.join(SKILL, "settings.json"))
    rep = Report()
    picture = "infographic.png"
    for name in REQUIRED:
        rep.test(13, "files")
        if not os.path.exists(os.path.join(folder, name)):
            if name == "infographic.png" and os.path.exists(os.path.join(folder, "infographic.FAILED.png")):
                picture = "infographic.FAILED.png"
                rep.add(13, "files", name, "infographic.png is missing, the folder holds the failed picture infographic.FAILED.png")
            else:
                rep.add(13, "files", name, "the file is missing")

    def read(name, loader):
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            return None
        try:
            return loader(path)
        except Exception as err:   # an unreadable file is a finding, never a crash
            rep.add(13, "files", name, f"the file cannot be read: {type(err).__name__}: {err}")
            return None

    def open_png(path):
        with Image.open(path) as im:
            return im.convert("RGB")

    content = read("content.json", _load)
    sources = read("sources.json", _load)
    G = read("geometry.json", _load)
    masks = read("masks.png", load_masks)
    png = read(picture, open_png)
    if sources is not None and not (isinstance(sources, dict) and isinstance(sources.get("rows"), list)):
        rep.add(13, "files", "sources.json", "the file must hold an object with a list named rows")
    names = {}
    if isinstance(content, dict):
        n = 0
        for sec in content.get("sections", []):
            for card in sec.get("cards", []):
                n += 1
                names[f"c{n}"] = card.get("title", "")
        content_rules(rep, content, sources, G, settings)
    if png is not None:
        rep.test(10, "pixels")
        if png.size != (W, H):
            rep.add(10, "pixels", picture, f"the image is {png.size[0]} x {png.size[1]}, it must be {W} x {H}")
    if G is not None:
        try:
            geometry_method(rep, G, settings, names)
        except (KeyError, TypeError, IndexError, ValueError) as err:
            rep.add(13, "files", "geometry.json", f"the file is not a geometry file: {type(err).__name__}: {err}")
            G = None
    if masks is not None:
        fonts = _load(os.path.join(SKILL, "fonts", "fonts.json"))["pairs"]
        palettes = _load(os.path.join(SKILL, "palettes.json"))
        c = content if isinstance(content, dict) else {}
        pair = fonts.get(str(c.get("font") or settings["default_font"]).strip().lower().replace(" ", "-"), fonts["poppins"])
        pal = palettes.get(str(c.get("palette") or settings["default_palette"]).strip().lower(), palettes["signal"])
        pixel_method(rep, masks, png if png is not None and png.size == (W, H) else None, settings, names, pair["body"], _rgb(pal["ink"]))
    if G is not None:
        contrast_rule(rep, G, masks, png if png is not None and png.size == (W, H) else None, names)
        if masks is not None and isinstance(content, dict):
            integrity_rule(rep, folder, content, G, masks, png, names)
    g = G or {}
    attempt, n = g.get("attempt"), len(rep.findings)
    report = {
        "result": "fail" if n else "pass",
        "summary": f"{n} finding{'' if n == 1 else 's'} on attempt {attempt} of {MAX_ATTEMPTS}",
        "finding_count": n,
        "attempt": attempt,
        "max_attempts": MAX_ATTEMPTS,
        "variant": g.get("variant"),
        "earlier_attempts": g.get("earlier_attempts", []),
        "picture": picture,
        "findings": sorted(rep.findings, key=lambda f: (f["rule"], f["method"], f["where"])),
        "tests": dict(sorted(rep.tests.items(), key=lambda kv: (int(kv[0].split()[1]), kv[0]))),
        "clearances_px": CLEAR,
        "checked_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if write:
        write_report(folder, report)
    return report


def write_report(folder, report):
    with open(os.path.join(folder, "check-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
        f.write("\n")


def lines(report):
    out = []
    for f in report["findings"]:
        at = f" at {f['at']}" if f.get("at") else ""
        out.append(f"rule {f['rule']:>2} [{f['method']}] {f['where']}: {f['detail']}{at}")
    out.append(f"check: {report['result'].upper()}, {report['summary']}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check one infographic folder. Exit 1 on any finding.")
    ap.add_argument("folder")
    args = ap.parse_args(argv)
    folder = os.path.expanduser(args.folder)
    if not os.path.isdir(folder):
        print(f"check: {folder} is not a folder")
        return 1
    report = check_folder(folder)
    for line in lines(report):
        print(line)
    return 1 if report["findings"] else 0


if __name__ == "__main__":
    sys.exit(main())
