#!/usr/bin/env python3
"""Check one infographic folder. Any finding fails the folder.

Usage:
    python3 check.py FOLDER

Reads content.json, sources.json, infographic.png, geometry.json and masks.png, writes
check-report.json and prints one line per finding.

Exit codes:
    0  no finding
    1  the picture failed its check
    2  content.json or sources.json cannot be read or has the wrong shape (the line names the place)
    3  the program stopped itself: the time limit, or an error inside the program
    130  the run was interrupted (Ctrl-C)

Rules 1 to 7, 15 and 16 are measured twice, by two methods that share no measuring code:

  geometry  arithmetic on the rectangles and arrow paths the drawing program listed in geometry.json
  pixels    the per-element masks in masks.png, grown by the clearance and tested against each other,
            the canvas edge and the footer band. The picture itself is rebuilt from those masks and
            compared with infographic.png, so paint that is in no mask fails too

Either method alone fails the folder. The two methods share the report, the clearance table, the place
label and the clock, and nothing else.

Pillow is the only package to install. Rule 18 also needs two files of this repository:
scripts/style-check.py and skills/write-social-post/post-rules.json. When either is not found the
rule fails. It never passes unchecked.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import time
import traceback
import unicodedata

import PIL
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat, features

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
# The repository is found through the real path of this file, so a linked skill home still finds it.
REPO = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
STYLE_CHECK = os.path.join(REPO, "scripts", "style-check.py")
POST_RULES = os.path.join(REPO, "skills", "write-social-post", "post-rules.json")

PILLOW_MIN = (8, 2)        # rounded_rectangle arrived in 8.2. The selftest was run on this version
W, H = 1080, 1350
FOOTER_BAND = 60
BAND_TOP = H - FOOTER_BAND
MAX_ATTEMPTS = 5
CHECK_SECONDS = 30         # check.py ends within this time on any valid content file
PALETTES = ("paper", "midnight", "signal", "ember")
FONT_PAIRS = ("poppins", "inter", "plus-jakarta-sans")
CARD_TYPES = ("flow", "text", "steps", "stat", "compare")

# What one content file may hold. More than this cannot be drawn readably on 1080 x 1350.
LIMITS = {
    "sections": 2,     # columns on a page
    "cards": 8,        # cards in one section
    "boxes": 12,       # boxes in one flow diagram
    "arrows": 14,      # arrows in one flow diagram
    "steps": 8,        # steps in one steps card
    "items": 6,        # items in one panel of a compare card
    "chars": 400,      # characters in one text field
}

# Minimum clearances in pixels of the 1080 x 1350 picture.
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
MIN_STEP = 10           # the shortest allowed run between two bends of a connector, in pixels
MIN_TEXT = 14           # no text on the picture is drawn smaller than this, in pixels
EMPTY_REACH = 60        # a place further than this from any text, box or arrow is empty
EMPTY_LIMIT = 0.50      # the largest allowed empty share of the page above the footer band

# Every tolerance of the checker. SKILL.md lists the same values and the selftest compares the two.
TOLERANCES = {
    "arrow_end_on_edge_px": 0.7,        # rule 1, geometry: how far an arrow end may sit from the edge of its box
    "arrow_reaches_box_px": 2,          # rule 1, pixels: how far an arrow mask may end from the mask of its box
    "step_pixel_slack_px": 1,           # rule 16, pixels: tested one pixel under the minimum step
    "geometry_vs_mask_px": 2,           # rule 14: extent in geometry.json against the extent of the mask
    "picture_vs_masks_levels": 16,      # rule 14: no pixel of the picture may differ from its masks by more than this, per channel
    "picture_flat_levels": 3,           # rule 14: a pixel that differs by more than this counts towards an area
    "picture_flat_pixels": 12,          # rule 14: the largest area that may differ by more than that
    "text_size_slack_px": 1.5,          # rule 20, pixels: the ink of a text against the same text at the minimum size
    "ink_colour_levels": 24,            # rule 8: the colour of text or an arrow in the picture against geometry.json
    "ground_colour_levels": 6,          # rule 8: the colour behind text in the picture against geometry.json
    "footer_shape_match": 0.90,         # rule 7: share of footer ink that must match the settings text
    "gif_last_frame_levels": 8,         # rule 14: mean colour difference between the last GIF frame and the picture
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
    12: "an example has no row in sources.json, its verdict is not correct, its url is not one link, or the text changed after the read",
    13: "a file of the output folder is missing, unreadable or does not hold the expected object",
    14: "the picture, the masks, the geometry and the content file do not describe the same drawing",
    15: "a text block overlaps another text block or a box it does not belong to",
    16: "a connector has a step shorter than the minimum",
    17: "too much of the page is empty",
    18: "text on the image breaks a house rule",
    19: "the content file or the footer setting is over a limit or holds a character that cannot be drawn",
    20: "a text is smaller than the minimum text size",
}

DEADLINE = None            # a time.monotonic() value. draw.py and main() set it
RAQM = features.check("raqm")   # the text layout library that joins the letters of scripts such as Devanagari


class TimeUp(Exception):
    """The time limit passed. The run stops and no picture is delivered."""


def tick():
    if DEADLINE is not None and time.monotonic() > DEADLINE:
        raise TimeUp("the time limit passed")


class Report:
    def __init__(self):
        self.findings = []
        self.tests = {}
        self.inputs = []       # content.json and sources.json errors: exit code 2
        self.empty_share = None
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


def _kind(v):
    if isinstance(v, bool):
        return "true or false"
    return {dict: "an object", list: "a list", str: "a string", type(None): "null"}.get(type(v), "a number")


def _palette_name(content, settings):
    return str(content.get("palette") or settings["default_palette"]).strip().lower()


def _font_name(content, settings):
    return str(content.get("font") or settings["default_font"]).strip().lower().replace(" ", "-")


def load_font(spec, size):
    """One shipped font at a size in pixels. A variable font is set by its weight axis. Every
    Pillow from 8.2 on draws that the same way. Setting it by the name of the weight draws the
    wrong weight with FreeType older than 2.13."""
    f = ImageFont.truetype(os.path.join(SKILL, "fonts", spec["file"]), size)
    if spec.get("weight"):
        f.set_variation_by_axes([spec["weight"] if a["name"] in (b"Weight", "Weight") else a["default"] for a in f.get_variation_axes()])
    return f


# ---------------------------------------------------------------------------------------------
# The content file and the sources file: shape, limits and characters. draw.py calls these first.
# ---------------------------------------------------------------------------------------------

_CMAPS = {}


def font_covers(path):
    """The set of code points a font file can draw, read from its own character map (cmap table)."""
    if path in _CMAPS:
        return _CMAPS[path]
    with open(path, "rb") as f:
        d = f.read()
    covered = set()
    for i in range(struct.unpack(">H", d[4:6])[0]):
        tag, _, off, _ = struct.unpack(">4sIII", d[12 + 16 * i:28 + 16 * i])
        if tag != b"cmap":
            continue
        for j in range(struct.unpack(">H", d[off + 2:off + 4])[0]):
            platform, encoding, sub = struct.unpack(">HHI", d[off + 4 + 8 * j:off + 12 + 8 * j])
            if not (platform == 0 or (platform == 3 and encoding in (1, 10))):
                continue
            t = off + sub
            fmt = struct.unpack(">H", d[t:t + 2])[0]
            if fmt == 4:
                n = struct.unpack(">H", d[t + 6:t + 8])[0] // 2
                ends = struct.unpack(f">{n}H", d[t + 14:t + 14 + 2 * n])
                p0 = t + 16 + 2 * n
                starts = struct.unpack(f">{n}H", d[p0:p0 + 2 * n])
                deltas = struct.unpack(f">{n}H", d[p0 + 2 * n:p0 + 4 * n])
                at = p0 + 4 * n
                offsets = struct.unpack(f">{n}H", d[at:at + 2 * n])
                for s in range(n):
                    for c in range(starts[s], ends[s] + 1):
                        if c == 0xFFFF:
                            continue
                        if offsets[s] == 0:
                            glyph = (c + deltas[s]) & 0xFFFF
                        else:
                            g = at + 2 * s + offsets[s] + 2 * (c - starts[s])
                            glyph = struct.unpack(">H", d[g:g + 2])[0]
                            if glyph:
                                glyph = (glyph + deltas[s]) & 0xFFFF
                        if glyph:
                            covered.add(c)
            elif fmt == 12:
                for g in range(struct.unpack(">I", d[t + 12:t + 16])[0]):
                    a, b, glyph = struct.unpack(">III", d[t + 16 + 12 * g:t + 28 + 12 * g])
                    covered.update(c for c in range(a, b + 1) if glyph + c - a)
    _CMAPS[path] = covered
    return covered


_CONTROL = {0x09: "a tab", 0x0A: "a newline", 0x0D: "a carriage return"}


def validate_content(content, settings):
    """Why a content file cannot be drawn. A list of (kind, place, message), empty when it can.

    kind is `shape` (not the expected object or type), `choice` (a palette, font pair or card type
    that does not exist) or `content` (over a limit, a control character, a character the font
    cannot draw). No field is read before its type is known, so no input raises an error here.
    """
    errs, texts = [], []

    def bad(kind, place, msg):
        errs.append((kind, place, msg))

    def text(place, role, v, empty_ok=False):
        if isinstance(v, str) and (empty_ok or v.strip()):
            texts.append((place, role, v))
            return True
        bad("shape", place, f"must be a {'' if empty_ok else 'non-empty '}string, it is {'empty' if isinstance(v, str) else _kind(v)}")
        return False

    if not isinstance(content, dict):
        return [("shape", "the file", f"must hold an object, it holds {_kind(content)}")]
    palettes = _load(os.path.join(SKILL, "palettes.json"))
    pairs = _load(os.path.join(SKILL, "fonts", "fonts.json"))["pairs"]
    title = content.get("title")
    if isinstance(title, list) and 1 <= len(title) <= 2 and all(isinstance(s, str) and s.strip() for s in title):
        texts += [(f"title line {i}", "heading", s) for i, s in enumerate(title, 1)]
    else:
        bad("shape", "title", "must be a list of one or two non-empty strings")
    text("subtitle", "body", content.get("subtitle"), empty_ok=True)
    text("takeaway", None, content.get("takeaway"), empty_ok=True)
    if not isinstance(content.get("examples"), bool):
        bad("shape", "examples", f"must be true or false, it is {_kind(content.get('examples'))}")
    if "numbers" in content and not isinstance(content["numbers"], bool):
        bad("shape", "numbers", f"must be true or false, it is {_kind(content['numbers'])}")
    pair = pair_name = None
    for key, known, namer in (("palette", palettes, _palette_name), ("font", pairs, _font_name)):
        v = content.get(key)
        if v is not None and not isinstance(v, str):
            bad("shape", key, f"must be a string, it is {_kind(v)}")
            continue
        name = namer(content, settings)
        if name not in known:
            bad("choice", key, f"{name!r} is not one of {', '.join(sorted(known))}")
        elif key == "font":
            pair, pair_name = pairs[name], name

    secs = content.get("sections")
    if not (isinstance(secs, list) and 1 <= len(secs) <= LIMITS["sections"]):
        bad("shape", "sections", "must be a list of one or two sections")
        secs = []
    for si, sec in enumerate(secs, 1):
        sp = f"section {si}"
        if not isinstance(sec, dict):
            bad("shape", sp, f"must be an object, it is {_kind(sec)}")
            continue
        for key in ("label", "tag"):
            if sec.get(key) is not None:
                text(f"{sp} {key}", "heading", sec[key], empty_ok=True)
        cards = sec.get("cards")
        if not (isinstance(cards, list) and cards):
            bad("shape", f"{sp} cards", "must be a non-empty list of cards")
            continue
        if len(cards) > LIMITS["cards"]:
            bad("content", f"{sp} cards", f"holds {len(cards)} cards, the limit is {LIMITS['cards']} in one section")
        for ci, card in enumerate(cards, 1):
            cp = f"{sp} card {ci}"
            if not isinstance(card, dict):
                bad("shape", cp, f"must be an object, it is {_kind(card)}")
                continue
            typ = card.get("type")
            if not isinstance(typ, str):
                bad("shape", f"{cp} type", f"must be a string, it is {_kind(typ)}")
                continue
            if typ not in CARD_TYPES:
                bad("choice", f"{cp} type", f"{typ!r} is not one of {', '.join(CARD_TYPES)}")
                continue
            text(f"{cp} title", "heading", card.get("title"))
            text(f"{cp} text", "body", card.get("text"))
            if card.get("example") is not None:
                text(f"{cp} example", "body", card["example"], empty_ok=True)
            if typ == "flow":
                nodes, edges = card.get("nodes"), card.get("edges")
                if not (isinstance(nodes, list) and nodes):
                    bad("shape", f"{cp} nodes", "must be a non-empty list of boxes")
                    continue
                if not isinstance(edges, list):
                    bad("shape", f"{cp} edges", "must be a list of arrows")
                    continue
                ids = []
                for ni, n in enumerate(nodes, 1):
                    if not (isinstance(n, dict) and isinstance(n.get("id"), str) and n["id"]):
                        bad("shape", f"{cp} box {ni}", "must be an object with an id and a label, both non-empty strings")
                        continue
                    if n["id"] in ids:
                        bad("shape", f"{cp} box {ni}", f"repeats the id {n['id']!r}")
                    ids.append(n["id"])
                    text(f"{cp} box {ni} label", "heading", n.get("label"))
                seen = set()
                for ei, e in enumerate(edges, 1):
                    if not (isinstance(e, dict) and isinstance(e.get("from"), str) and isinstance(e.get("to"), str)):
                        bad("shape", f"{cp} arrow {ei}", "must be an object with from and to, both box ids")
                        continue
                    ends = (e["from"], e["to"])
                    if ends[0] not in ids or ends[1] not in ids or ends[0] == ends[1] or ends in seen:
                        bad("shape", f"{cp} arrow {ei}", f"{ends[0]!r} to {ends[1]!r} must join two different boxes of this card once")
                    seen.add(ends)
                if len(nodes) > LIMITS["boxes"]:
                    bad("content", f"{cp} nodes", f"holds {len(nodes)} boxes, the limit is {LIMITS['boxes']} in one flow diagram")
                if len(edges) > LIMITS["arrows"]:
                    bad("content", f"{cp} edges", f"holds {len(edges)} arrows, the limit is {LIMITS['arrows']} in one flow diagram")
            elif typ == "steps":
                steps = card.get("steps")
                if not (isinstance(steps, list) and steps):
                    bad("shape", f"{cp} steps", "must be a non-empty list of strings")
                    continue
                for i, s in enumerate(steps, 1):
                    text(f"{cp} step {i}", "body", s)
                if len(steps) > LIMITS["steps"]:
                    bad("content", f"{cp} steps", f"holds {len(steps)} steps, the limit is {LIMITS['steps']}")
            elif typ == "stat":
                text(f"{cp} value", "heading", card.get("value"))
                text(f"{cp} label", "body", card.get("label"), empty_ok=True)
            elif typ == "compare":
                for side in ("left", "right"):
                    col = card.get(side)
                    if not (isinstance(col, dict) and isinstance(col.get("items"), list) and col["items"]):
                        bad("shape", f"{cp} {side}", "must be an object with a label and a non-empty list of items")
                        continue
                    text(f"{cp} {side} label", "heading", col.get("label"), empty_ok=True)
                    for i, s in enumerate(col["items"], 1):
                        text(f"{cp} {side} item {i}", "body", s)
                    if len(col["items"]) > LIMITS["items"]:
                        bad("content", f"{cp} {side}", f"holds {len(col['items'])} items, the limit is {LIMITS['items']}")

    for place, role, s in texts:
        for msg in text_faults(s, pair, pair_name, role):
            bad("content", place, msg)
    return errs


def text_faults(s, pair, pair_name, role):
    """Why a string cannot be drawn: too long, a control character, a character its font lacks."""
    out = []
    if len(s) > LIMITS["chars"]:
        out.append(f"is {len(s)} characters long, the limit is {LIMITS['chars']}")
    control = [c for c in s if unicodedata.category(c) == "Cc"]
    if control:
        c = control[0]
        return out + [f"holds {_CONTROL.get(ord(c), 'a control character')} (U+{ord(c):04X}), remove it"]
    path = os.path.join(SKILL, "fonts", pair[role]["file"]) if pair and role else None
    if path and os.path.exists(path):
        covered = font_covers(path)
        missing = []
        for c in s:
            if not c.isspace() and ord(c) not in covered and c not in missing:
                missing.append(c)
        if missing:
            shown = ", ".join(f"{c!r} (U+{ord(c):04X})" for c in missing[:4])
            more = f" and {len(missing) - 4} more" if len(missing) > 4 else ""
            out.append(f"holds {shown}{more}, which the {pair_name} {role} font cannot draw")
        elif not RAQM and any(unicodedata.category(c) in ("Mn", "Mc") for c in s):
            out.append("holds letters that must be joined, and this Pillow was built without the raqm layout library that joins them")
    return out


def validate_settings(settings, content):
    """Why the footer of settings.json cannot be drawn. A list of (kind, place, message).

    The footer is drawn in the body weight of the font pair of the content file, so it is held to
    the same rules as every string of the content file.
    """
    footer = settings.get("footer") if isinstance(settings, dict) else None
    if not isinstance(footer, str) or not footer.strip():
        return [("shape", "footer", "must be a non-empty string")]
    pairs = _load(os.path.join(SKILL, "fonts", "fonts.json"))["pairs"]
    named = content.get("font") if isinstance(content, dict) else None
    name = _font_name({"font": named if isinstance(named, str) else None}, settings)
    return [("content", "footer", msg) for msg in text_faults(footer, pairs.get(name), name, "body")]


def content_digest(content):
    """What the second reader read: the SHA-256 of the content file without the two keys that only
    choose its look. The same definition as skills/write-social-post/scripts/stamp_read.py."""
    obj = {key: value for key, value in content.items() if key not in ("palette", "font")}
    try:
        return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
    except UnicodeEncodeError:
        return ""


def one_link(url):
    """A sources url is exactly one link: after stripping it matches ^https?://\\S+$ without regard
    to case, and no second http:// or https:// follows, unless that one comes after a `?` (a link
    in a query string) or after `/web/` (an archive link)."""
    url = url.strip()
    if not re.match(r"^https?://\S+$", url, re.I):
        return False
    for second in re.finditer(r"https?://", url, re.I):
        before = url[:second.start()]
        if second.start() > 0 and "?" not in before and "/web/" not in before:
            return False
    return True


def validate_sources(sources):
    """Why a sources file does not have the shared shape. A list of (kind, place, message)."""
    if not isinstance(sources, dict) or not isinstance(sources.get("rows"), list):
        return [("shape", "the file", "must hold an object with a list named rows")]
    errs = []
    read = sources.get("read")
    if read is not None and not (isinstance(read, dict) and all(isinstance(read.get(key, ""), str) for key in ("content_sha256", "posts_sha256"))):
        errs.append(("shape", "read", "must be an object with the strings content_sha256 and posts_sha256"))
    for i, row in enumerate(sources["rows"], 1):
        if not isinstance(row, dict):
            errs.append(("shape", f"row {i}", f"must be an object, it is {_kind(row)}"))
            continue
        for key in ("id", "claim", "url", "quote", "verdict"):
            if not isinstance(row.get(key), str):
                errs.append(("shape", f"row {i} {key}", f"must be a string, it is {'missing' if key not in row else _kind(row[key])}"))
    return errs


_HEX = re.compile(r"[0-9A-Fa-f]{6}\Z")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _nums(v, n):
    return isinstance(v, list) and len(v) == n and all(_num(x) for x in v)


def _hex(v):
    return isinstance(v, str) and bool(_HEX.match(v))


def geometry_errors(G):
    """Why a geometry file is not one. A list of messages, empty when it is."""
    if not isinstance(G, dict):
        return [f"the file must hold an object, it holds {_kind(G)}"]
    errs = []
    colors = G.get("colors")
    if not (isinstance(colors, dict) and all(_hex(colors.get(k)) for k in ("bg", "card", "ink", "muted", "accent"))
            and isinstance(colors.get("tints"), list) and all(_hex(t) for t in colors["tints"])):
        errs.append("colors must hold the colours of the palette")
    if not (isinstance(G.get("palette"), str) and isinstance(G.get("font"), str) and isinstance(G.get("footer"), str)):
        errs.append("palette, font and footer must be strings")
    fonts = G.get("fonts")
    if not (isinstance(fonts, list) and all(isinstance(f, dict) and isinstance(f.get("file"), str) and isinstance(f.get("sha256"), str) for f in fonts)):
        errs.append("fonts must be a list of font files with their hashes")
    if not isinstance(G.get("attempt"), int) or isinstance(G.get("attempt"), bool):
        errs.append("attempt must be a whole number")
    if not isinstance(G.get("earlier_attempts", []), list):
        errs.append("earlier_attempts must be a list")
    els = G.get("elements")
    if not isinstance(els, list):
        return errs + ["elements must be a list"]
    seen = set()
    for i, e in enumerate(els, 1):
        ok = (isinstance(e, dict) and isinstance(e.get("id"), str) and e["id"] not in seen and isinstance(e.get("kind"), str)
              and e.get("cls") in ("card", "shadow", "box", "text", "arrow") and (e.get("card") is None or isinstance(e["card"], str)))
        if ok and e["cls"] == "arrow":
            ok = (isinstance(e.get("src"), str) and isinstance(e.get("dst"), str) and isinstance(e.get("points"), list)
                  and len(e["points"]) >= 2 and all(_nums(p, 2) for p in e["points"]) and _num(e.get("width"))
                  and _nums(e.get("head"), 2) and _hex(e.get("fill")) and _hex(e.get("bg")))
        elif ok:
            ok = _nums(e.get("rect"), 4) and _hex(e.get("fill"))
            if ok and e["cls"] == "text":
                ok = (isinstance(e.get("container"), str) and isinstance(e.get("text"), str) and _num(e.get("size"))
                      and isinstance(e.get("bold"), bool) and _hex(e.get("bg")))
            elif ok:
                ok = (e.get("border") is None or _hex(e["border"])) and _num(e.get("border_w", 0))
        if not ok:
            errs.append(f"element {i} is not a card, shadow, box, text or arrow with its own id and its fields")
            if len(errs) >= 5:
                break
        else:
            seen.add(e["id"])
    return errs


# ---------------------------------------------------------------------------------------------
# Content rules (9, 11, 12, 18): the content file, the sources file, the shipped palettes and fonts
# ---------------------------------------------------------------------------------------------

def _norm(s):
    return " ".join(str(s).split()).rstrip(".").casefold()


def content_rules(rep, content, sources, geometry, settings):
    palettes = _load(os.path.join(SKILL, "palettes.json"))
    fonts = _load(os.path.join(SKILL, "fonts", "fonts.json"))
    pal = _palette_name(content, settings)
    pair = _font_name(content, settings)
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
    if examples is True:
        rep.test(12, "content")
        stamp = (sources or {}).get("read")
        stamp = stamp.get("content_sha256") if isinstance(stamp, dict) else None
        if not stamp or stamp != content_digest(content):
            why = "the read stamp of sources.json is not the digest of content.json as it is now" if stamp else "sources.json holds no read stamp"
            rep.add(12, "content", "sources.json", f"the text changed after the second reader read it, it needs a new read ({why})")
    rows = {}
    for row in (sources or {}).get("rows", []):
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
                    if not one_link(r.get("url", "")):
                        rep.add(12, "content", where, f"the url of the example's row must be exactly one http or https link, it is {r.get('url', '')[:120]!r}")
                    if not r.get("quote", "").strip():
                        rep.add(12, "content", where, "the example's row has no quote")


def image_strings(content):
    """Every string of the content file that the house rules apply to, with its place."""
    out = [(f"title line {i}", s) for i, s in enumerate(content.get("title", []), 1)]
    out += [("subtitle", content.get("subtitle", "")), ("takeaway", content.get("takeaway", ""))]
    for si, sec in enumerate(content.get("sections", []), 1):
        out += [(f"section {si} {key}", sec.get(key) or "") for key in ("label", "tag")]
        for ci, card in enumerate(sec.get("cards", []), 1):
            cp = f"section {si} card {ci}"
            out += [(f"{cp} {key}", card.get(key) or "") for key in ("title", "text", "example")]
            typ = card.get("type")
            if typ == "flow":
                out += [(f"{cp} box {i} label", n.get("label", "")) for i, n in enumerate(card.get("nodes", []), 1)]
            elif typ == "steps":
                out += [(f"{cp} step {i}", s) for i, s in enumerate(card.get("steps", []), 1)]
            elif typ == "stat":
                out.append((f"{cp} value and label", f"{card.get('value', '')} {card.get('label', '')}"))
            elif typ == "compare":
                for side in ("left", "right"):
                    col = card.get(side) or {}
                    out.append((f"{cp} {side} label", col.get("label", "")))
                    out += [(f"{cp} {side} item {i}", s) for i, s in enumerate(col.get("items", []), 1)]
    return [(place, " ".join(str(s).split())) for place, s in out if str(s).strip()]


_STYLE = {}
_FRACTION = re.compile(r"(\d{1,2})/(\d{1,2})\Z")
_ADVICE = {
    "weasel-word": "the word {w!r} is on the banned word list. Remove it, or say the fact it stands for",
    "hedge-word": "the word {w!r} hedges. Say it plainly or leave it out",
    "comparative-without-number": "the word {w!r} compares with no number. Add the number, or drop the comparison",
    "semicolon": "it holds a semicolon. Split it into two sentences",
    "em-dash": "it holds an em-dash. Use a comma, or split the sentence",
    "sentence-length": "one sentence has {w}. Split it, the limit is 20 words",
    "date-without-year": "{w!r} reads as a date with no year. Write the year (MM/DD/YYYY), or reword it",
    "iso-date": "{w!r} is a date written year first. Write it as MM/DD/YYYY",
}


def style_rule(rep, content):
    """Rule 18: the repository's style-check.py with the post rules, over every string on the image.

    One difference from the posts: on the image a/b with a smaller than b and b up to 10 is read
    as a fraction (1/2 cup), not as a date without a year.
    """
    strings = image_strings(content)
    rep.test(18, "style", len(strings))
    for path in (STYLE_CHECK, POST_RULES):
        if not os.path.exists(path):
            rep.add(18, "style", "house rules", f"the house rules could not be checked: {path} was not found")
            return
    key = tuple(s for _, s in strings)
    if key not in _STYLE:
        with tempfile.TemporaryDirectory() as tmp:
            draft = os.path.join(tmp, "image-text.md")
            with open(draft, "w", encoding="utf-8") as f:
                f.write("".join(f"- {s}\n" for s in key))
            left = max(1.0, DEADLINE - time.monotonic()) if DEADLINE is not None else CHECK_SECONDS
            try:
                run = subprocess.run([sys.executable, STYLE_CHECK, draft, "--rules", POST_RULES, "--json"],
                                     capture_output=True, text=True, timeout=left)
                _STYLE[key] = json.loads(run.stdout)
            except (OSError, ValueError, subprocess.SubprocessError) as err:
                _STYLE[key] = f"style-check.py gave no result: {type(err).__name__}: {str(err)[:200]}"
    found = _STYLE[key]
    if not isinstance(found, list):
        rep.add(18, "style", "house rules", str(found))
        return
    for f in found:
        line = f.get("line") if isinstance(f, dict) else None
        rule, quote = str(f.get("rule")), str(f.get("quote"))
        word = quote.split(": ", 1)[0]
        fraction = _FRACTION.match(word)
        if rule == "date-without-year" and fraction and int(fraction.group(1)) < int(fraction.group(2)) <= 10:
            continue      # 1/2 cup is a fraction
        known = isinstance(line, int) and 1 <= line <= len(strings)
        place, text = strings[line - 1] if known else ("content.json", quote)
        shown = text if len(text) <= 90 else text[:87] + "..."
        advice = _ADVICE[rule].format(w=word) if rule in _ADVICE else f"it breaks the house rule {rule}: {quote}"
        rep.add(18, "style", "content.json", f"{place} {shown!r}: {advice}")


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
    edge = TOLERANCES["arrow_end_on_edge_px"]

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
        tick()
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
            r = box.get("rect") if box else None
            on = r is not None and _in([pt[0], pt[1], pt[0], pt[1]], _grow(r, edge)) and not (
                r[0] + edge < pt[0] < r[2] - edge and r[1] + edge < pt[1] < r[3] - edge)
            if not on:
                rep.add(1, M, _where(a["card"], names), f"the {end} of arrow {a['id']} is not on the edge of its box {bid}", [pt[0], pt[1], pt[0], pt[1]])
    ends = [(a, pt) for a in arrows for pt in (a["points"][0], a["points"][-1])]
    for i, (a, pa) in enumerate(ends):
        for b, pb in ends[i + 1:]:
            if a is not b and a["card"] == b["card"] and max(abs(pa[0] - pb[0]), abs(pa[1] - pb[1])) < CLEAR["arrow_arrow"]:
                rep.add(1, M, _where(a["card"], names), f"arrows {a['id']} and {b['id']} share a point on a box", [pa[0], pa[1], pb[0], pb[1]])

    # rule 2
    for a in arrows:
        tick()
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
        tick()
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
        elif c in by_id and by_id[c]["cls"] in ("card", "box"):
            room = _grow(by_id[c]["rect"], -(max(by_id[c]["border_w"], 2) + CLEAR["text_inset"]))
        else:
            rep.add(4, M, _where(t["card"], names), f"text {t['id']} {t['text']!r} names a box {c!r} that is not in the drawing", t["rect"])
            continue
        if not _in(t["rect"], room):
            rep.add(4, M, _where(t["card"], names), f"text {t['id']} {t['text']!r} spills out of {c}", t["rect"])

    # rule 5
    for i, a in enumerate(boxes):
        tick()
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
        tick()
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

    # rule 16
    for a in arrows:
        pts = a["points"]
        for i in range(1, len(pts) - 2):
            rep.test(16, M)
            run = abs(pts[i + 1][0] - pts[i][0]) + abs(pts[i + 1][1] - pts[i][1])
            if run < MIN_STEP:
                rep.add(16, M, _where(a["card"], names), f"arrow {a['id']} has a step of {run:.1f} px between two bends, the minimum is {MIN_STEP} px",
                        [min(pts[i][0], pts[i + 1][0]), min(pts[i][1], pts[i + 1][1]), max(pts[i][0], pts[i + 1][0]), max(pts[i][1], pts[i + 1][1])])

    # rule 20
    for t in texts:
        rep.test(20, M)
        if t["size"] < MIN_TEXT - 0.01:
            rep.add(20, M, _where(t["card"], names), f"text {t['id']} {t['text']!r} is {t['size']:g} px, the minimum is {MIN_TEXT} px", t["rect"])


# ---------------------------------------------------------------------------------------------
# Method 2, pixels: the masks in masks.png and the picture. geometry.json is not read here, and
# no helper of method 1 is called here.
# ---------------------------------------------------------------------------------------------

_ANY = [0] + [255] * 255
_SOLID = [0] * 250 + [255] * 6
_HALF = [0] * 128 + [255] * 128


def _p_rgb(h):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _p_pad(box, m):
    return [box[0] - m, box[1] - m, box[2] + m, box[3] + m]


def _p_within(box, room):
    return box[0] >= room[0] and box[1] >= room[1] and box[2] <= room[2] and box[3] <= room[3]


class Mask:
    """One element of masks.png: where it is, its colour layers, and its silhouette."""

    def __init__(self, entry, atlas):
        self.id, self.cls, self.kind, self.card = str(entry["id"]), entry["cls"], entry["kind"], entry["card"]
        self.container, self.src, self.dst = entry.get("container"), entry.get("src"), entry.get("dst")
        self.size = entry.get("size")
        self.text, self.font = entry.get("text"), entry.get("font")
        self.x, self.y = int(entry["at"][0]), int(entry["at"][1])
        self.layers = []
        for layer in entry["layers"]:
            ax, ay, w, h = (int(v) for v in layer["atlas"])
            _p_rgb(layer["colour"])
            self.layers.append((atlas.crop((ax, ay, ax + w, ay + h)), layer["colour"]))
        self.raw = self.any = self.box = self._solid = None
        if self.layers:
            self.raw = self.layers[0][0]
            bb = self.raw.getbbox()
            if bb:
                self.any = self.raw.point(_ANY)
                self.box = [self.x + bb[0], self.y + bb[1], self.x + bb[2], self.y + bb[3]]

    @property
    def solid(self):
        """The fully covered pixels of the silhouette."""
        if self._solid is None and self.raw is not None:
            self._solid = self.raw.point(_SOLID)
        return self._solid


def load_masks(path):
    """Read masks.png. Returns the page colour and the masks in the order they were painted."""
    with Image.open(path) as im:
        index = json.loads(im.text["index"])
        atlas = im.convert("L")
    _p_rgb(index["bg"])
    return index["bg"], [Mask(e, atlas) for e in index["elements"]]


def _place(img, m, region):
    return img.crop((region[0] - m.x, region[1] - m.y, region[2] - m.x, region[3] - m.y))


def _meet(a, b, clear):
    """Where mask a, grown by `clear` pixels, has a pixel in common with mask b. None when nowhere."""
    if a.any is None or b.any is None:
        return None
    g = _p_pad(a.box, clear)
    r = [max(g[0], b.box[0]), max(g[1], b.box[1]), min(g[2], b.box[2]), min(g[3], b.box[3])]
    if r[0] >= r[2] or r[1] >= r[3]:
        return None
    A = _place(a.any, a, _p_pad(r, clear))
    if clear:
        A = A.filter(ImageFilter.MaxFilter(2 * clear + 1)).crop((clear, clear, clear + r[2] - r[0], clear + r[3] - r[1]))
    hit = ImageChops.multiply(A, _place(b.any, b, r)).getbbox()
    return [r[0] + hit[0], r[1] + hit[1], r[0] + hit[2], r[1] + hit[3]] if hit else None


def _core(c, region, inset):
    """The solid inside of mask c, shrunk by `inset` pixels, over `region`."""
    C = _place(c.solid, c, _p_pad(region, inset))
    if inset and C.getextrema() in ((0, 0), (255, 255)):
        return C.crop((inset, inset, inset + region[2] - region[0], inset + region[3] - region[1]))    # nothing to shrink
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


_INK = re.compile(rb"\xff+")


def _tracks(img):
    """The straight runs of an arrow mask along its rows: stretches of at least 12 columns in which
    the ink of every column is the same interval. Each is [first column, last column, top, bottom].
    A head, a corner or a line that runs the other way never gives 12 such columns."""
    cols = img.point(_HALF).transpose(Image.TRANSPOSE)      # one row of this image is one column of the mask
    w, h = cols.size
    data = cols.tobytes()
    live, found = [], []
    for x in range(h):
        nxt = []
        for hit in _INK.finditer(data[x * w:(x + 1) * w]):
            a, b = hit.start(), hit.end()
            track = next((t for t in live if abs(t[2] - a) <= 1 and abs(t[3] - b) <= 1), None)
            if track is None:
                track = [x, x, a, b]
                found.append(track)
            else:
                track[1] = x
            nxt.append(track)
        live = nxt
    return [t for t in found if t[1] - t[0] + 1 >= 12]


def _short_step(m):
    """A step of an arrow mask shorter than the minimum: two parallel runs of the same thickness
    that meet end to end, or lie side by side, less than the minimum apart."""
    limit = MIN_STEP - TOLERANCES["step_pixel_slack_px"]
    for img, turned in ((m.raw, False), (m.raw.transpose(Image.TRANSPOSE), True)):
        tracks = _tracks(img)
        for i, a in enumerate(tracks):
            for b in tracks[i + 1:]:
                apart = abs(a[2] - b[2])
                if 2 <= apart < limit and max(a[0], b[0]) - min(a[1], b[1]) <= 10 and abs((a[3] - a[2]) - (b[3] - b[2])) <= 1:
                    box = [min(a[0], b[0]), min(a[2], b[2]), max(a[1], b[1]) + 1, max(a[3], b[3])]
                    if turned:
                        box = [box[1], box[0], box[3], box[2]]
                    return apart, [m.x + box[0], m.y + box[1], m.x + box[2], m.y + box[3]]
    return None


_EDGE = [0] + [1] * 254 + [0]


def _rebuild(masks, bg):
    """The picture as the masks describe it: every colour layer pasted in the order it was painted."""
    img = Image.new("RGB", (W, H), _p_rgb(bg))
    for m in masks:
        for crop, colour in m.layers:
            img.paste(_p_rgb(colour), (m.x, m.y), crop)
    return img


def _joints(masks, off):
    """The pixels where the edges of two elements meet (an arrow end on its box). The order of the
    two edges inside such a pixel is not in the masks, so those pixels are not compared. Only the
    masks that touch a differing pixel of `off` are looked at."""
    edges = Image.new("L", (W, H), 0)
    for m in masks:
        if m.box is None:
            continue
        room = [max(0, m.box[0]), max(0, m.box[1]), min(W, m.box[2]), min(H, m.box[3])]
        if room[0] < room[2] and room[1] < room[3] and off.crop(tuple(room)).getbbox():
            edges.paste(ImageChops.add(edges.crop(tuple(room)), _place(m.raw, m, room).point(_EDGE)), tuple(room[:2]))
    edges = edges.point([0, 0] + [255] * 254)
    area = edges.getbbox()
    if area:      # grown by one pixel, only where there is anything to grow
        area = (max(0, area[0] - 2), max(0, area[1] - 2), min(W, area[2] + 2), min(H, area[3] + 2))
        edges.paste(edges.crop(area).filter(ImageFilter.MaxFilter(3)), area[:2])
    return edges


_SMALLEST = {}


def _smallest(text, spec):
    """The width and height of the ink of a text drawn at the minimum text size in a shipped font."""
    key = (text, spec.get("file"), spec.get("weight"))
    if key not in _SMALLEST:
        try:
            f = load_font({"file": os.path.basename(str(spec.get("file"))), "weight": spec.get("weight")}, MIN_TEXT * 3)
        except OSError:
            return None      # not a font of the skill folder
        ink = f.getmask2(text, anchor="ls")[0].getbbox()
        _SMALLEST[key] = ((ink[2] - ink[0]) / 3, (ink[3] - ink[1]) / 3) if ink else (0.0, 0.0)
    return _SMALLEST[key]


def _empty_share(masks):
    """The share of the page above the footer band that is far from any text, box or arrow."""
    cover = Image.new("L", (W, BAND_TOP), 0)
    for m in masks:
        if m.any is not None and m.cls in ("text", "box", "arrow"):
            cover.paste(255, (m.x, m.y), m.any)
    cell = 10
    near = cover.reduce(cell).point(_ANY).filter(ImageFilter.MaxFilter(2 * (EMPTY_REACH // cell) + 1))
    return near.histogram()[0] / (near.size[0] * near.size[1])


def _footer_shape(text, size, spec):
    """The footer text of settings.json rendered here, at each of nine sub-pixel positions."""
    f = load_font(spec, int(round(size * 3)))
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
    A.paste(a.point(_HALF), (0, 0))
    B.paste(b.point(_HALF), (0, 0))
    both = ImageChops.multiply(A, B).histogram()[255]
    either = ImageChops.lighter(A, B).histogram()[255]
    return both / either if either else 0.0


def pixel_method(rep, masks, bg, png, settings, names, footer_fonts):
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
        tick()
        for b in arrows[i + 1:]:
            if a.card == b.card:
                rep.test(1, M)
                at = _meet(a, b, CLEAR["arrow_arrow"] - slack)
                if at:
                    rep.add(1, M, _where(a.card, names), f"the masks of arrows {a.id} and {b.id} come within {CLEAR['arrow_arrow']} px", at)
        for bid in (a.src, a.dst):
            rep.test(1, M)
            box = by_id.get(bid)
            if box is None or _meet(a, box, TOLERANCES["arrow_reaches_box_px"]) is None:
                rep.add(1, M, _where(a.card, names), f"the mask of arrow {a.id} does not reach its box {bid}", a.box)

    # rule 2
    for a in arrows:
        tick()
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
        tick()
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
            at = None if _p_within(t.box, room) else t.box
        elif t.container in by_id:
            c = by_id[t.container]
            at = _outside(t, c, 4 if c.cls == "card" else 3)
        else:
            at = t.box
        if at:
            rep.add(4, M, _where(t.card, names), f"the mask of text {t.id} has pixels outside {t.container}", at)

    # rule 5
    for i, a in enumerate(boxes):
        tick()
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
        tick()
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
        if not _p_within(m.box, [0, 0, W, H]):
            rep.add(6, M, _where(m.card, names), f"the mask of {m.cls} {m.id} has pixels off the canvas", m.box)
        elif m.kind != "footer" and m.box[3] > BAND_TOP:
            rep.add(6, M, _where(m.card, names), f"the mask of {m.cls} {m.id} has pixels in the footer band, which starts at y {BAND_TOP}", m.box)

    # rule 7
    rep.test(7, M)
    foot = [m for m in masks if m.kind == "footer" and m.box is not None]
    if len(foot) != 1:
        rep.add(7, M, "footer", f"the masks hold {len(foot)} footer texts with ink, there must be one")
    for f in foot:
        if not _p_within(f.box, [0, BAND_TOP, W, H]):
            rep.add(7, M, "footer", "the mask of the footer text is not inside the footer band", f.box)
        got = _place(f.raw, f, f.box)
        size = f.size if isinstance(f.size, (int, float)) and 4 <= f.size <= 200 else 20
        best = max((_same_shape(got, want) for spec in footer_fonts for want in _footer_shape(settings["footer"], size, spec)), default=0.0)
        if best < TOLERANCES["footer_shape_match"]:
            rep.add(7, M, "footer", f"the footer in the picture does not read {settings['footer']!r} (shape match {best:.2f}, minimum {TOLERANCES['footer_shape_match']:.2f})", f.box)
        for m in masks:
            if m is not f:
                at = _meet(f, m, 0)
                if at:
                    rep.add(7, M, "footer", f"the footer text is covered by {m.cls} {m.id}", at)

    # rule 15
    for i, a in enumerate(texts):
        tick()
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

    # rule 16
    for a in arrows:
        if a.raw is None:
            continue
        tick()
        rep.test(16, M)
        step = _short_step(a)
        if step:
            rep.add(16, M, _where(a.card, names), f"the mask of arrow {a.id} has a step of about {step[0]:.0f} px between two bends, the minimum is {MIN_STEP} px", step[1])

    # rule 20
    slack = TOLERANCES["text_size_slack_px"]
    for t in texts:
        if t.box is None:
            continue
        rep.test(20, M)
        if not (isinstance(t.text, str) and isinstance(t.font, dict)):
            rep.add(20, M, _where(t.card, names), f"the mask of text {t.id} does not say what it reads, so its size cannot be measured. Draw the picture again", t.box)
            continue
        least = _smallest(t.text, t.font)
        if least is None:
            rep.add(20, M, _where(t.card, names), f"the mask of text {t.id} names a font that does not ship with the skill, so its size cannot be measured", t.box)
            continue
        w, h = least
        got = (t.box[2] - t.box[0], t.box[3] - t.box[1])
        if got[0] < w - slack or got[1] < h - slack:
            rep.add(20, M, _where(t.card, names), f"the mask of text {t.id} is {got[0]} x {got[1]} px, the same text at the minimum size of {MIN_TEXT} px is {w:.0f} x {h:.0f} px", t.box)

    # rule 17
    rep.test(17, M)
    rep.empty_share = round(_empty_share(masks), 3)
    if rep.empty_share > EMPTY_LIMIT:
        rep.add(17, M, "page", f"{rep.empty_share:.0%} of the page is further than {EMPTY_REACH} px from any text, box or arrow, the limit is {EMPTY_LIMIT:.0%}. Add cards or text")

    # The picture itself: rebuilt from the masks, it must be the picture. Paint that is in no mask
    # is reported with the box or the text it lies on, under the rule for that overlap.
    if png is not None:
        tick()
        rep.test(14, M)
        r, g, b = ImageChops.difference(png, _rebuild(masks, bg)).split()
        worst = ImageChops.lighter(ImageChops.lighter(r, g), b)
        faint, level = TOLERANCES["picture_flat_levels"], TOLERANCES["picture_vs_masks_levels"]
        off = worst.point([0] * (faint + 1) + [255] * (255 - faint))
        if off.getbbox():
            off = ImageChops.subtract(off, _joints(masks, off))
        count = off.histogram()[255]
        far = ImageChops.multiply(off, worst.point([0] * (level + 1) + [255] * (255 - level))).histogram()[255]
        if far or count > TOLERANCES["picture_flat_pixels"]:
            rep.add(14, M, "infographic.png", f"{count} pixels of the picture are not what the masks describe", off.getbbox())
            for m in masks:
                if m.box is None or m.cls not in ("box", "text"):
                    continue
                room = [max(0, m.box[0]), max(0, m.box[1]), min(W, m.box[2]), min(H, m.box[3])]
                if room[0] >= room[2] or room[1] >= room[3]:
                    continue
                here = off.crop(tuple(room))
                if m.cls == "box":
                    here = ImageChops.multiply(here, _place(m.solid, m, room))
                hit = here.getbbox()
                if not hit:
                    continue
                at = [room[0] + hit[0], room[1] + hit[1], room[0] + hit[2], room[1] + hit[3]]
                if m.kind == "footer":
                    rep.add(7, M, "footer", "the picture shows paint over the footer text that is in no mask", at)
                elif m.cls == "box":
                    rep.add(2, M, _where(m.card, names), f"the picture shows paint in box {m.id} that is in no mask", at)
                else:
                    rep.add(3, M, _where(m.card, names), f"the picture shows paint over text {m.id} that is in no mask", at)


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
            if max(abs(a - b) for a, b in zip(seen, _rgb(e["fill"]))) > TOLERANCES["ink_colour_levels"]:
                rep.add(8, "pixels", _where(e["card"], names), f"{what}: the picture shows colour {tuple(seen)}, geometry.json says #{e['fill']}", m.box)
        if e["cls"] == "text":
            ground = ImageChops.invert(_place(m.any, m, region).filter(ImageFilter.MaxFilter(5)))
            if ground.histogram()[255] >= 3:
                # the most frequent colour around the letters: a flat fill wins over any edge pixel
                marker = (1, 254, 3)
                shown = Image.composite(crop, Image.new("RGB", crop.size, marker), ground)
                count, seen = max((c for c in shown.getcolors(crop.size[0] * crop.size[1]) if c[1] != marker), default=(0, marker))
                if count >= 4 and max(abs(a - b) for a, b in zip(seen, _rgb(e["bg"]))) > TOLERANCES["ground_colour_levels"]:
                    rep.add(8, "pixels", _where(e["card"], names), f"{what}: the picture shows background {tuple(seen)}, geometry.json says #{e['bg']}", m.box)


def integrity_rule(rep, folder, content, G, bg, masks, png, names, gif):
    M = "files"
    rep.test(14, M)
    if G.get("content_sha256") != _sha256(os.path.join(folder, "content.json")):
        rep.add(14, M, "content.json", "the content file changed after the picture was drawn, draw it again")
    if not 1 <= G["attempt"] <= MAX_ATTEMPTS:
        rep.add(14, M, "geometry.json", f"attempt {G['attempt']!r} is not between 1 and {MAX_ATTEMPTS}")
    if G["colors"]["bg"].upper() != bg.upper():
        rep.add(14, M, "geometry.json", "geometry.json and masks.png disagree on the colour of the page")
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
        if e["cls"] == "text" and m.text is not None and m.text != e["text"]:
            rep.add(14, M, i, "geometry.json and masks.png disagree on what this text reads")
        named = [e["border"], e["fill"]] if e.get("border") and e.get("border_w") else [e["fill"]]
        if m.layers and [c.upper() for c in named] != [c.upper() for _, c in m.layers]:
            rep.add(14, M, i, "geometry.json and masks.png disagree on the colours of this element")
        ext = _extent(_arrow_rects(e)) if e["cls"] == "arrow" else e["rect"]
        if m.box is None:
            rep.add(14, M, i, "the element has no pixel in masks.png", ext)
        elif max(abs(a - b) for a, b in zip(ext, m.box)) > TOLERANCES["geometry_vs_mask_px"]:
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
        if wrapped:      # a string drawn on several lines is compared as one
            got = [" ".join(" ".join(got).split())] if got else []
            strings = [" ".join(strings)] if strings else []
        if got != strings:
            rep.add(14, M, _where(card, names), f"the drawing shows {got!r} as {kind}, the content file says {strings!r}")

    secs = content.get("sections", [])
    words(None, "title", content.get("title", []))
    words(None, "subtitle", [content.get("subtitle", "")], True)
    words(None, "section-label", [s.get("label") or "" for s in secs])
    words(None, "section-tag", [s.get("tag") or "" for s in secs if s.get("label")])
    n = 0
    for sec in secs:
        for card in sec.get("cards", []):
            n += 1
            cid = f"c{n}"
            words(cid, "card-title", [card.get("title", "")], True)
            words(cid, "card-number", [f"{n:02d}"] if content.get("numbers", True) is not False else [])
            words(cid, "description", [card.get("text", "")], True)
            words(cid, "example", [card.get("example") or ""], True)
            words(cid, "example-label", ["Example:"] if card.get("example") else [])
            words(cid, "node-label", [x.get("label", "") for x in card.get("nodes", [])] if card.get("type") == "flow" else [], True)
            steps = card.get("steps", []) if card.get("type") == "steps" else []
            words(cid, "step", steps, True)
            words(cid, "step-number", [str(i + 1) for i in range(len(steps))])
            words(cid, "stat-value", [card.get("value", "")] if card.get("type") == "stat" else [])
            words(cid, "stat-label", [card.get("label", "")] if card.get("type") == "stat" else [], True)
            sides = [card.get(s) or {} for s in ("left", "right")] if card.get("type") == "compare" else []
            words(cid, "panel-label", [s.get("label", "") for s in sides], True)
            words(cid, "panel-item", [i for s in sides for i in s.get("items", [])], True)
    for (card, kind), got in drawn.items():
        if kind != "footer":
            rep.add(14, M, _where(card, names), f"the drawing shows {got!r} as {kind}, which is not in the content file")
    if os.path.exists(gif) and png is not None:
        rep.test(14, "pixels")
        with Image.open(gif) as im:
            frames = getattr(im, "n_frames", 1)
            im.seek(frames - 1)
            last = im.convert("RGB")
        if last.size != png.size or frames != n + 1:
            rep.add(14, "pixels", os.path.basename(gif), f"the GIF has {frames} frames of size {last.size}, it must have {n + 1} of size {png.size}")
        elif max(ImageStat.Stat(ImageChops.difference(last, png)).mean) > TOLERANCES["gif_last_frame_levels"]:
            rep.add(14, "pixels", os.path.basename(gif), "the last frame of the GIF is not the checked picture")


# ---------------------------------------------------------------------------------------------
# The folder
# ---------------------------------------------------------------------------------------------

_MISSING = object()


def check_folder(folder, settings=None, write=True, picture="infographic.png"):
    """Check one output folder. Returns the report and, unless write is False, saves it.

    `picture` is the file name the picture has at this moment. draw.py checks each attempt under
    a working name and gives it the name infographic.png only after a pass.
    """
    settings = settings or _load(os.path.join(SKILL, "settings.json"))
    rep = Report()
    for name in ("content.json", picture, "geometry.json", "masks.png", "sources.json"):
        rep.test(13, "files")
        if not os.path.exists(os.path.join(folder, name)):
            if name == "infographic.png" and os.path.exists(os.path.join(folder, "infographic.FAILED.png")):
                rep.add(13, "files", name, "infographic.png is missing, the folder holds the failed picture infographic.FAILED.png")
            else:
                rep.add(13, "files", name, "the file is missing")
    if not os.path.exists(os.path.join(folder, picture)) and os.path.exists(os.path.join(folder, "infographic.FAILED.png")):
        picture = "infographic.FAILED.png"

    def read(name, loader):
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            return _MISSING
        try:
            return loader(path)
        except Exception as err:   # an unreadable file is a finding, never a crash
            detail = f"the file cannot be read: {type(err).__name__}: {str(err)[:200]}"
            rep.add(13, "files", name, detail)
            if name in ("content.json", "sources.json"):
                rep.inputs.append(f"{name}: {detail}")
            return _MISSING

    def shape(name, errs):
        """Report the shape errors of an input file. True when the file can be used."""
        for kind, place, msg in errs:
            rep.inputs.append(f"{name}: {place}: {msg}")      # none of these can be drawn: exit code 2
            if kind == "shape":
                rep.add(13, "files", name, f"{place}: {msg}")
            elif kind == "content":
                rep.add(19, "content", name, f"{place}: {msg}")
            # a "choice" (palette, font pair, card type) is reported by rule 9 or 11
        return not any(kind == "shape" for kind, _, _ in errs)

    def guard(name, fn, *args):
        try:
            fn(*args)
        except (KeyError, TypeError, IndexError, ValueError, AttributeError, ZeroDivisionError) as err:
            rep.add(13, "files", name, f"the file does not describe a drawing: {type(err).__name__}: {str(err)[:200]}")

    def open_png(path):
        with Image.open(path) as im:
            if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
                if im.convert("RGBA").getchannel("A").getextrema()[0] < 255:
                    rep.add(14, "pixels", picture, "the picture holds pixels that are not fully opaque")
            return im.convert("RGB")

    content = read("content.json", _load)
    if content is not _MISSING and not shape("content.json", validate_content(content, settings)):
        content = _MISSING
    sources = read("sources.json", _load)
    if sources is not _MISSING and not shape("sources.json", validate_sources(sources)):
        sources = _MISSING
    shape("settings.json", validate_settings(settings, None if content is _MISSING else content))
    G = read("geometry.json", _load)
    if G is not _MISSING:
        errs = geometry_errors(G)
        for msg in errs:
            rep.add(13, "files", "geometry.json", msg)
        if errs:
            G = _MISSING
    loaded = read("masks.png", load_masks)
    bg, masks = loaded if loaded is not _MISSING else (None, None)
    png = read(picture, open_png)
    if png is not _MISSING:
        rep.test(10, "pixels")
        if png.size != (W, H):
            rep.add(10, "pixels", picture, f"the image is {png.size[0]} x {png.size[1]}, it must be {W} x {H}")
            png = _MISSING
    png = None if png is _MISSING else png

    names = {}
    fonts = _load(os.path.join(SKILL, "fonts", "fonts.json"))["pairs"]
    footer_fonts = [pair["body"] for pair in fonts.values()]
    if content is not _MISSING:
        n = 0
        for sec in content["sections"]:
            for card in sec["cards"]:
                n += 1
                names[f"c{n}"] = card.get("title", "") if isinstance(card, dict) else ""
        content_rules(rep, content, None if sources is _MISSING else sources, None if G is _MISSING else G, settings)
        style_rule(rep, content)
        if _font_name(content, settings) in fonts:
            footer_fonts = [fonts[_font_name(content, settings)]["body"]]
    if G is not _MISSING:
        guard("geometry.json", geometry_method, rep, G, settings, names)
    if masks is not None:
        guard("masks.png", pixel_method, rep, masks, bg, png, settings, names, footer_fonts)
    if G is not _MISSING:
        guard("geometry.json", contrast_rule, rep, G, masks, png, names)
        if masks is not None and content is not _MISSING:
            guard("geometry.json", integrity_rule, rep, folder, content, G, bg, masks, png, names,
                  os.path.join(folder, picture[:-4] + ".gif"))
    g = G if G is not _MISSING else {}
    attempt, n = g.get("attempt"), len(rep.findings)
    count = f"{n} finding{'' if n == 1 else 's'}"
    report = {
        "result": "fail" if n else "pass",
        "summary": f"{count} on attempt {attempt} of {MAX_ATTEMPTS}" if attempt else f"{count}, the attempt is not known because geometry.json could not be used",
        "finding_count": n,
        "attempt": attempt,
        "max_attempts": MAX_ATTEMPTS,
        "variant": g.get("variant"),
        "zoom": g.get("zoom"),
        "earlier_attempts": g.get("earlier_attempts", []),
        "picture": picture,
        "empty_share": rep.empty_share,
        "findings": sorted(rep.findings, key=lambda f: (f["rule"], f["method"], f["where"])),
        "input_errors": rep.inputs,
        "tests": dict(sorted(rep.tests.items(), key=lambda kv: (int(kv[0].split()[1]), kv[0]))),
        "clearances_px": CLEAR,
        "tolerances": TOLERANCES,
        "limits": dict(LIMITS, min_step_px=MIN_STEP, empty_reach_px=EMPTY_REACH, empty_limit=EMPTY_LIMIT),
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


def exit_code(report):
    return 2 if report["input_errors"] else 1 if report["findings"] else 0


def pillow_ok():
    return tuple(int(x) for x in re.findall(r"\d+", PIL.__version__)[:2]) >= PILLOW_MIN


def stopped(tool, err):
    """The one line for a run that stopped itself. Exit code 3."""
    if isinstance(err, TimeUp):
        return f"{tool}: stopped, {err}. Nothing was delivered"
    last = traceback.extract_tb(err.__traceback__)[-1]
    return f"{tool}: stopped by an error inside the program, {type(err).__name__}: {err} ({os.path.basename(last.filename)} line {last.lineno}). Nothing was delivered"


def main(argv=None):
    global DEADLINE
    ap = argparse.ArgumentParser(description="Check one infographic folder. Exit 1 on any finding.")
    ap.add_argument("folder")
    args = ap.parse_args(argv)
    folder = os.path.expanduser(args.folder)
    if not pillow_ok():
        print(f"check: Pillow {PIL.__version__} is too old, {PILLOW_MIN[0]}.{PILLOW_MIN[1]} or later is needed")
        return 3
    if not os.path.isdir(folder):
        print(f"check: {folder} is not a folder")
        return 2
    if os.path.exists(os.path.join(folder, "check-report.json")):
        os.remove(os.path.join(folder, "check-report.json"))      # an earlier report never outlives this run
    DEADLINE = time.monotonic() + CHECK_SECONDS
    try:
        report = check_folder(folder)
    except KeyboardInterrupt:
        print("check: interrupted. No report was written")
        return 130
    except Exception as err:
        print(stopped("check", err))
        return 3
    finally:
        DEADLINE = None
    for line in lines(report):
        print(line)
    return exit_code(report)


if __name__ == "__main__":
    sys.exit(main())
