#!/usr/bin/env python3
"""Draw one infographic from one content file, check it, and redraw until the check is clean.

Usage:
    python3 draw.py FOLDER [--gif]

FOLDER holds content.json and sources.json. The program writes infographic.png, geometry.json,
masks.png and check-report.json into the same folder. It is the one drawing program for every
infographic: the author of a content file never gives a coordinate and never writes drawing code.

Every run first removes the outputs of an earlier run. Then the content file is validated. A file
that cannot be drawn ends the run with exit code 2 and one line per fault that names the place.

The redraw loop: each attempt is drawn under the working name infographic.attempt.png and checked
by check.py. On a layout finding the program draws again with the next arrangement, at most
MAX_ATTEMPTS times. Only a picture that passed is given the name infographic.png. A picture that
still has a finding is kept as infographic.FAILED.png and the exit code is 1.

Exit codes:
    0  clean
    1  the picture failed its check
    2  content.json or sources.json cannot be read or cannot be drawn
    3  the program stopped itself: the time limit, or an error inside the program
    130  the run was interrupted (Ctrl-C). Nothing is delivered and no working picture is left

Pillow is the only package to install. The check of the text on the image (rule 18) also needs two
files of this repository: scripts/style-check.py and skills/write-social-post/post-rules.json.
"""
import argparse
import hashlib
import itertools
import json
import math
import os
import sys
import time

from PIL import Image, ImageDraw, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True   # keep the skill folder free of cache files

import check   # noqa: E402

W, H = 1080, 1350          # the delivered size in pixels
S = 3                      # drawn at 3x and reduced
FOOTER_BAND = 60           # the bottom band that holds the footer text and nothing else
MAX_ATTEMPTS = 5
DRAW_SECONDS = 120         # draw.py ends within this time on any valid content file
LAYOUT_RULES = (1, 2, 3, 4, 5, 6, 7, 15, 16, 17)   # the rules another arrangement can fix
ZOOM_MAX = 2.0             # a page with little content is drawn up to this much larger
HEAD_ZOOM_MAX = 1.25       # the title block and the section headers grow less
WORK = "infographic.attempt.png"
OUTPUTS = ("infographic.png", "infographic.FAILED.png", "infographic.gif", WORK, WORK[:-4] + ".gif",
           "masks.png", "geometry.json", "check-report.json")

# One arrangement per attempt. "font" scales every text size except the two fixed ones (card number,
# footer). 0.85 is the floor. "space" scales paddings and gaps down to fixed minimums. "back" is the
# preferred side for the channel of an edge that goes back. "lanes" picks the order in which lane
# orders are tried between two layers. "rows" wraps a chain of six or more boxes into that many
# more rows than its width needs. No text is ever drawn smaller than check.MIN_TEXT.
VARIANTS = [
    {"name": "roomy", "font": 1.0, "space": 1.0, "back": "below", "lanes": 0, "rows": 0},
    {"name": "tight", "font": 1.0, "space": 0.8, "back": "below", "lanes": 0, "rows": 0},
    {"name": "flipped", "font": 0.95, "space": 0.8, "back": "above", "lanes": 1, "rows": 1},
    {"name": "small", "font": 0.9, "space": 0.7, "back": "below", "lanes": 1, "rows": 0},
    {"name": "floor", "font": 0.85, "space": 0.6, "back": "above", "lanes": 0, "rows": 1},
]


def q(v):
    """Snap a coordinate to the 1/S pixel grid so the 3x drawing lands on whole pixels."""
    return round(v * S) / S


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_settings():
    return load_json(os.path.join(SKILL, "settings.json"))


_FONTS = {}


def font(spec, px):
    key = (spec["file"], spec.get("weight"), int(round(px * S)))
    if key not in _FONTS:
        _FONTS[key] = check.load_font(spec, key[2])
    return _FONTS[key]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def palette_name(content, settings):
    return str(content.get("palette") or settings["default_palette"]).strip().lower()


def font_name(content, settings):
    return str(content.get("font") or settings["default_font"]).strip().lower().replace(" ", "-")


def shift(el, dx, dy):
    """Move one element. Used by the layout and by the selftest to build broken samples."""
    if "rect" in el:
        r = el["rect"]
        el["rect"] = [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy]
    if "points" in el:
        el["points"] = [[x + dx, y + dy] for x, y in el["points"]]
    if el["cls"] == "text":
        el["x"] += dx
        el["y"] += dy
    return el


def tidy(pts):
    """Drop repeated points and points in the middle of a straight run."""
    out = []
    for x, y in pts:
        if out and abs(out[-1][0] - x) < 0.01 and abs(out[-1][1] - y) < 0.01:
            continue
        out.append([x, y])
    i = 1
    while i < len(out) - 1:
        a, b, c = out[i - 1], out[i], out[i + 1]
        if (abs(a[0] - b[0]) < 0.01 and abs(b[0] - c[0]) < 0.01) or (abs(a[1] - b[1]) < 0.01 and abs(b[1] - c[1]) < 0.01):
            del out[i]
        else:
            i += 1
    return out


class Page:
    """The palette, the font pair, the arrangement and the zoom of one layout."""

    def __init__(self, content, settings, attempt, zoom=1.0):
        self.v = VARIANTS[attempt - 1]
        self.zoom = zoom
        self.head = min(zoom, HEAD_ZOOM_MAX)
        self.over = False      # something does not fit at this zoom
        self.palette = palette_name(content, settings)
        self.pal = load_json(os.path.join(SKILL, "palettes.json"))[self.palette]
        self.font_pair = font_name(content, settings)
        self.numbers = content.get("numbers", True) is not False     # the card numbers 01, 02, ... are drawn unless the file says false
        self.pair = load_json(os.path.join(SKILL, "fonts", "fonts.json"))["pairs"][self.font_pair]

    def fs(self, px):
        return max(float(check.MIN_TEXT), round(px * self.v["font"] * self.zoom * S) / S)

    def sp(self, px, floor=0.0):
        return max(px * self.v["space"], floor) * self.zoom

    def hs(self, px):
        """A text size of the title block or a section header."""
        return max(float(check.MIN_TEXT), round(px * self.v["font"] * self.head * S) / S)

    def hp(self, px, floor=0.0):
        return max(px * self.v["space"], floor) * self.head

    def fit(self, need, room):
        if need > room + 0.01:
            self.over = True

    def width(self, s, role, px):
        return font(self.pair[role], px).getlength(s) / S

    def cap(self, role, px):
        return -font(self.pair[role], px).getbbox("H", anchor="ls")[1] / S

    def wrap(self, s, role, px, maxw, first_indent=0.0, max_lines=None):
        """Break a text into lines as wide as the room allows."""
        lines, cur = [], ""
        for word in s.split():
            trial = (cur + " " + word).strip()
            if cur and self.width(trial, role, px) > maxw - (first_indent if not lines else 0):
                lines.append(cur)
                cur = word
            else:
                cur = trial
        if cur:
            lines.append(cur)
        if len(lines) > 1 and " " not in lines[-1] and lines[-2].count(" ") >= 2:
            # no last line of one word: the last word of the line before joins it
            head, last = lines[-2].rsplit(" ", 1)
            lines[-2:] = [head, last + " " + lines[-1]]
        if max_lines and len(lines) > max_lines:
            # No silent cut: the surplus stays on the last line, spills, and the checker reports it.
            lines = lines[:max_lines - 1] + [" ".join(lines[max_lines - 1:])]
            self.over = True
        return lines

    def text(self, id, kind, s, x, top, lh, role, px, fill, bg, container, card, anchor="l"):
        w = self.width(s, role, px)
        if anchor == "m":
            x -= w / 2
        elif anchor == "r":
            x -= w
        return {"id": id, "cls": "text", "kind": kind, "text": s, "x": x, "y": top + (lh + self.cap(role, px)) / 2,
                "role": role, "size": px, "fill": fill, "bg": bg, "container": container, "card": card}

    def finish(self, el):
        el.pop("zone", None)
        if el["cls"] == "text":
            el["x"], el["y"] = q(el["x"]), q(el["y"])
            el["font"] = self.pair[el["role"]]
            measure(el)
        elif "rect" in el:
            el["rect"] = [q(v) for v in el["rect"]]
        if "points" in el:
            el["points"] = [[q(x), q(y)] for x, y in el["points"]]
        return el


def measure(el):
    """Set a text element's rect to the box of its ink, from its font, size, text and position."""
    f = font(el["font"], el["size"])
    ink, (ox, oy) = f.getmask2(el["text"], anchor="ls")
    box = ink.getbbox()
    l, t, r, b = (ox + box[0], oy + box[1], ox + box[2], oy + box[3]) if box else f.getbbox(el["text"], anchor="ls")
    el["rect"] = [el["x"] + l / S, el["y"] + t / S, el["x"] + r / S, el["y"] + b / S]
    return el


# ---------------------------------------------------------------------------------------------
# Flow diagram: layers left to right, right-angle connectors, back edges in their own channels
# ---------------------------------------------------------------------------------------------

def _lane_conflicts(paths, m):
    """Count pairs of connectors between two layers that come closer than the arrow clearance."""
    rects = []
    for path in paths:
        rs = []
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            rs.append((min(ax, bx) - m, min(ay, by) - m, max(ax, bx) + m, max(ay, by) + m))
        rects.append(rs)
    n = 0
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            if any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] for a in rects[i] for b in rects[j]):
                n += 1
    return n


def _narrow(p, label, nf, k):
    """A label broken into at most k lines, as narrow as it goes. Returns the width of its widest line."""
    words = label.split()
    n = len(words)
    k = max(1, min(k, n))
    best = None
    for cuts in itertools.combinations(range(1, n), k - 1):
        w = max(p.width(" ".join(words[a:b]), "heading", nf) for a, b in zip((0,) + cuts, cuts + (n,)))
        if best is None or w < best:
            best = w
    return best


def _fill(p, label, nf, room):
    """The lines of a label, each as long as `room` allows."""
    lines, cur = [], ""
    for word in label.split():
        trial = (cur + " " + word).strip()
        if cur and p.width(trial, "heading", nf) > room + 0.01:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


def _node(p, cid, n, number, rect, lines, nf):
    """The box of one node and the lines of its label."""
    pal = p.pal
    bid = f"{cid}.n{number}"
    fill = pal["tints"][0] if n.get("emphasis") else pal["tints"][1]
    els = [{"id": bid, "cls": "box", "kind": "node", "card": cid, "rect": list(rect), "radius": 6,
            "fill": fill, "border": pal["ink"], "border_w": 2}]
    lh = nf * 1.25
    top = (rect[1] + rect[3]) / 2 - len(lines) * lh / 2
    for j, line in enumerate(lines):
        els.append(p.text(f"{cid}.lb{number}" + ("" if j == 0 else f".{j + 1}"), "node-label", line, (rect[0] + rect[2]) / 2,
                          top + j * lh, lh, "heading", nf, pal["ink"], fill, bid, cid, "m"))
    return els


def flow(p, cid, card, width):
    """Lay out one flow diagram in a block `width` wide. Returns (elements, height).

    The diagram is drawn at the zoom of the page when it fits the width of the card. When it does
    not, these are tried in this order before the diagram is drawn smaller: box labels on two
    lines, a chain wrapped into two to four rows (a snake), box labels on three lines.
    """
    pal = p.pal
    nodes = card["nodes"]
    ids = [n["id"] for n in nodes]

    # 1. An edge that would close a cycle goes back. Every other edge goes forward.
    adj = {i: [] for i in ids}

    def reach(a, b):
        seen, todo = set(), [a]
        while todo:
            n = todo.pop()
            if n == b:
                return True
            if n not in seen:
                seen.add(n)
                todo.extend(adj[n])
        return False

    fwd, back = [], []
    for k, e in enumerate(card["edges"]):
        u, v = e["from"], e["to"]
        if reach(v, u):
            back.append((k, u, v))
        else:
            fwd.append((k, u, v))
            adj[u].append(v)

    # 2. Layers: a box sits one layer right of its furthest forward source.
    layer = {i: 0 for i in ids}
    for _ in ids:
        for k, u, v in fwd:
            layer[v] = max(layer[v], layer[u] + 1)
    L = max(layer.values()) + 1
    cols = [[i for i in ids if layer[i] == m] for m in range(L)]
    chain = all(len(c) == 1 for c in cols) and all(layer[v] == layer[u] + 1 for k, u, v in fwd)
    chains = {}
    for k, u, v in fwd:   # a forward edge that skips a layer gets a pass-through slot in it
        hops = [u]
        for m in range(layer[u] + 1, layer[v]):
            d = ("pass", k, m)
            cols[m].append(d)
            layer[d] = m
            hops.append(d)
        hops.append(v)
        chains[k] = hops

    def real(n):
        return not isinstance(n, tuple)

    # 3. A back edge takes a channel below or above. It leaves and enters through the side that
    #    faces the channel when nothing stands in the way, else through a lane beside the layer.
    def clear(n, side):
        col = cols[layer[n]]
        return col[-1] == n if side == "below" else col[0] == n

    pref = p.v["back"]
    alt = "above" if pref == "below" else "below"
    routes, reach_of = {}, {}
    for k, u, v in back:
        cost = {s: (not clear(u, s)) + (not clear(v, s)) for s in (pref, alt)}
        side = pref if cost[pref] <= cost[alt] else alt
        lo, hi = sorted((layer[u], layer[v]))

        def clash(s):
            """Another back edge on side s that interleaves with this one: each lands inside the reach of the other."""
            return any(routes[j][0] == s and (a < lo < b < hi or lo < a < hi < b) for j, (a, b) in reach_of.items())

        other = alt if side == pref else pref
        if cost[pref] == cost[alt] and clash(side) and not clash(other):
            side = other      # two interleaving back edges cross on one side and do not on two
        routes[k] = (side, clear(u, side), clear(v, side))
        reach_of[k] = (lo, hi)

    # 4. Every arrow end gets its own point (port) on its box.
    ports = {}
    for k, hops in chains.items():
        for a, b in zip(hops, hops[1:]):
            if real(a):
                ports.setdefault((a, "right"), []).append((k, "s", b))
            if real(b):
                ports.setdefault((b, "left"), []).append((k, "t", a))
    for k, u, v in back:
        side, direct_out, direct_in = routes[k]
        face = "bottom" if side == "below" else "top"
        ports.setdefault((u, face if direct_out else "right"), []).append((k, "s", v))
        ports.setdefault((v, face if direct_in else "left"), []).append((k, "t", u))

    # 5. Sizes. The zoom, the lines of a label and the rows of a chain are chosen together.
    out_n, in_n, hop_n = {}, {}, {}
    for k, u, v in back:
        side, direct_out, direct_in = routes[k]
        if not direct_out:
            out_n[layer[u]] = out_n.get(layer[u], 0) + 1
        if not direct_in:
            in_n[layer[v]] = in_n.get(layer[v], 0) + 1
    for hops in chains.values():
        for a in hops[:-1]:
            hop_n[layer[a]] = hop_n.get(layer[a], 0) + 1
    seen = {}

    def box(z, k):
        """The label size and the box width at zoom z with labels on at most k lines."""
        nf = max(float(check.MIN_TEXT), round(14 * p.v["font"] * z * S) / S)
        if (nf, k) not in seen:
            seen[(nf, k)] = max(_narrow(p, n["label"], nf, k) for n in nodes)
        return nf, seen[(nf, k)], max(seen[(nf, k)] + 2 * max(13 * p.v["space"], 9) * z, 56.0 * z)

    def across(z, k):
        """One row of layers: the widest lane need, the two margins and the width all of it takes."""
        bw = box(z, k)[2]
        rm = 12 * z + 10.0 * z * (out_n[L - 1] - 1) + 4 if out_n.get(L - 1) else 0.0
        lm = 15 * z + 10.0 * z * (in_n[0] - 1) + 4 if in_n.get(0) else 0.0
        need = max([26 * z + 10.0 * z * max(0, hop_n.get(g, 0) + out_n.get(g, 0) + in_n.get(g + 1, 0) - 1) for g in range(L - 1)], default=0.0)
        return need, lm, rm, L * bw + (L - 1) * need + lm + rm

    order = [c[0] for c in cols]

    def needs(z, k, rows):
        if rows == 1:
            return across(z, k)[3]
        per = math.ceil(L / rows)
        lanes = sum(1 for e in _snake_plan(order, back, per) if e["kind"] == "lane")
        return (15 * z + (lanes - 1) * 10.0 * z + 4 if lanes else 0.0) + per * box(z, k)[2] + (per - 1) * 26 * z

    most = min(4, L // 2) if chain else 1      # a row of a snake holds at least two boxes
    options = [(1, 1), (2, 1)] + [(k, r) for r in range(2, most + 1) for k in (1, 2)] + [(3, r) for r in range(1, most + 1)]
    z, pick = p.zoom, None
    while True:
        pick = next((o for o in options if needs(z, *o) <= width + 0.01), None)
        if pick or z <= 1.0:
            break
        z = max(1.0, z - 0.04)
    if pick is None:      # too wide even at its own size: the boxes shrink, the labels spill, the checker reports it
        p.over = True
        pick = min(options, key=lambda o: needs(z, *o))
    k, rows = pick
    if chain and L >= 6 and p.v["rows"]:      # this arrangement wraps a chain into one more row
        rows = min(most, rows + p.v["rows"])
    nf, wide, bw = box(z, k)
    lines = {n["id"]: _fill(p, n["label"], nf, wide) for n in nodes}
    if rows > 1:
        return _snake(p, cid, card, width, z, nf, bw, lines, order, fwd, back, math.ceil(L / rows))
    need, lm, rm, total = across(z, k)
    AW, HL, HH = round(8 * z) / S, round(27 * z) / S, round(14 * z) / S   # arrow line width, head length, head half width
    PP = 14.0 * z      # distance between two arrow ends on one side of a box
    LP = 10.0 * z      # distance between two vertical lanes between two layers
    CP = 11.0 * z      # distance between two channels above or below a diagram
    C0 = HL + 6 * z    # distance from the boxes to the first channel
    base = max(30 * p.v["space"], 24) * z
    vg = max(10 * p.v["space"], 8) * z

    def nh(n):
        if not real(n):
            return LP
        m = max(len(ports.get((n, "left"), [])), len(ports.get((n, "right"), [])))
        return max(base, (m - 1) * PP + 16 * z, len(lines[n]) * nf * 1.25 + 10 * z)

    stack = [sum(nh(n) for n in c) + vg * (len(c) - 1) for c in cols]
    core = max(stack)
    gap = 0.0
    if total > width + 0.01:
        bw = max((width - lm - rm - (L - 1) * need) / L, 20.0)
        gap = need
    elif L > 1:
        gap = min((width - lm - rm - L * bw) / (L - 1), max(96 * p.v["space"] * z, need))
    x0 = lm + (width - lm - rm - (L * bw + (L - 1) * gap)) / 2

    # 6. Channels: a back edge that reaches further takes a channel further out.
    def cx(n):
        return x0 + layer[n] * (bw + gap) + bw / 2

    lane_out, lane_in = {}, {}
    used_out, used_in = {}, {}
    for k, u, v in back:
        side, direct_out, direct_in = routes[k]
        if not direct_out:
            j = used_out.get(layer[u], 0)
            used_out[layer[u]] = j + 1
            lane_out[k] = q(cx(u) + bw / 2 + 12 * z + j * LP)
        if not direct_in:
            j = used_in.get(layer[v], 0)
            used_in[layer[v]] = j + 1
            lane_in[k] = q(cx(v) - bw / 2 - 15 * z - j * LP)
    span = {k: sorted((lane_out.get(k, cx(u)), lane_in.get(k, cx(v)))) for k, u, v in back}
    level, nlev = {}, {"below": 0, "above": 0}
    for side in ("below", "above"):
        placed = []
        for k in sorted((k for k, u, v in back if routes[k][0] == side), key=lambda k: (span[k][1] - span[k][0], k)):
            lv = 0
            for j in placed:
                if span[j][0] <= span[k][1] and span[k][0] <= span[j][1]:
                    lv = max(lv, level[j] + 1)
            level[k] = lv
            placed.append(k)
            nlev[side] = max(nlev[side], lv + 1)
    top = q(C0 + (nlev["above"] - 1) * CP + AW) if nlev["above"] else 0.0
    bot = q(C0 + (nlev["below"] - 1) * CP + AW) if nlev["below"] else 0.0
    core = q(core)
    height = top + core + bot

    def chan(k):
        if routes[k][0] == "below":
            return q(top + core + C0 + level[k] * CP)
        return q(top - C0 - level[k] * CP)

    # 7. Box positions.
    pos = {}
    for m, c in enumerate(cols):
        y = top + (core - stack[m]) / 2
        for n in c:
            x = x0 + m * (bw + gap)
            pos[n] = [q(x), q(y), q(x + bw), q(y + nh(n))]
            y += nh(n) + vg

    def cy(n):
        return q((pos[n][1] + pos[n][3]) / 2)

    # 8. Port positions. On a left or right side the ends are ordered by where the other end sits,
    #    so two connectors of one box never cross. On a top or bottom side the longer back edge
    #    takes the point further from the side its other end is on, so channels nest.
    pt = {}
    edge_uv = {k: (u, v) for k, u, v in back}
    for (n, side), lst in ports.items():
        bx0, by0, bx1, by1 = pos[n]
        if side in ("left", "right"):
            def key(item):
                k, end, other = item
                if k in routes:
                    return (1e9 if routes[k][0] == "below" else -1e9, k)
                return ((pos[other][1] + pos[other][3]) / 2, k)
            lst.sort(key=key)
            for i, (k, end, other) in enumerate(lst):
                pt[(k, end)] = (bx0 if side == "left" else bx1, q((by0 + by1) / 2 + (i - (len(lst) - 1) / 2) * PP))
        else:
            nx = (bx0 + bx1) / 2

            def key(item):
                k, end, other = item
                u, v = edge_uv[k]
                ox = lane_in.get(k, cx(v)) if end == "s" else lane_out.get(k, cx(u))
                return (0, abs(ox - nx), k) if ox < nx else (1, -abs(ox - nx), k)
            lst.sort(key=key)
            pitch = min(PP, (bw - 24) / max(1, len(lst) - 1))
            for i, (k, end, other) in enumerate(lst):
                pt[(k, end)] = (q(nx + (i - (len(lst) - 1) / 2) * pitch), by0 if side == "top" else by1)

    # 9. No short step. A forward connector whose two ends differ by less than the minimum step is
    #    made straight by moving one end along its box side, or the step is widened to the minimum.
    #    An end stays on the flat part of its side, keeps its order and keeps its distance.
    step = float(check.MIN_STEP)

    def can_move(n, side, key, y):
        if not pos[n][1] + 6 <= y <= pos[n][3] - 6:
            return False
        pitch = PP if side == "left" else 8.0 * z      # arrow heads need more room than tails
        now = pt[key][1]
        for k2, end2, _ in ports[(n, side)]:
            if (k2, end2) != key:
                other = pt[(k2, end2)][1]
                if abs(y - other) < pitch - 0.01 or (other < now) != (other < y):
                    return False
        return True

    for _ in range(3):
        for k, hops in chains.items():
            for a, b in zip(hops, hops[1:]):
                ys = pt[(k, "s")][1] if real(a) else cy(a)
                yt = pt[(k, "t")][1] if real(b) else cy(b)
                d = yt - ys
                if abs(d) < 0.01 or abs(d) >= step:
                    continue
                away = step if d > 0 else -step
                for n, side, key, y in ((b, "left", (k, "t"), ys), (a, "right", (k, "s"), yt),
                                        (b, "left", (k, "t"), q(ys + away)), (a, "right", (k, "s"), q(yt - away))):
                    if real(n) and can_move(n, side, key, y):
                        pt[key] = (pt[key][0], y)
                        break

    # 10. Forward connectors: straight when both ends are level, else one vertical lane between
    #     the two layers. Every lane order is tried and the first one with no conflict is kept.
    gaps = {}
    for k, hops in chains.items():
        for i, (a, b) in enumerate(zip(hops, hops[1:])):
            hop = {"k": k, "i": i, "xa": pos[a][2], "xb": pos[b][0],
                   "ys": pt[(k, "s")][1] if real(a) else cy(a), "yt": pt[(k, "t")][1] if real(b) else cy(b)}
            gaps.setdefault(layer[a], []).append(hop)
    hop_pts = {}
    for g, hops in gaps.items():
        zs = [h for h in hops if abs(h["ys"] - h["yt"]) > 0.01]
        mid = (hops[0]["xa"] + hops[0]["xb"]) / 2
        xs = [q(mid + (i - (len(zs) - 1) / 2) * LP) for i in range(len(zs))]

        def paths(order):
            out = {}
            zi = 0
            for h in hops:
                if abs(h["ys"] - h["yt"]) > 0.01:
                    lx = xs[order[zi]]
                    zi += 1
                    out[(h["k"], h["i"])] = [(h["xa"], h["ys"]), (lx, h["ys"]), (lx, h["yt"]), (h["xb"], h["yt"])]
                else:
                    out[(h["k"], h["i"])] = [(h["xa"], h["ys"]), (h["xb"], h["yt"])]
            return out

        orders = list(itertools.islice(itertools.permutations(range(len(zs))), 120))
        if p.v["lanes"]:
            orders.reverse()
        best = None
        for order in orders:
            cand = paths(order)
            bad = _lane_conflicts(list(cand.values()), AW / 2 + 2.5)
            if best is None or bad < best[0]:
                best = (bad, cand)
            if bad == 0:
                break
        hop_pts.update(best[1])

    # 11. Elements.
    els = []
    num = {i: k + 1 for k, i in enumerate(ids)}
    for n in nodes:
        els += _node(p, cid, n, num[n["id"]], pos[n["id"]], lines[n["id"]], nf)

    def arrow(k, u, v, pts):
        return {"id": f"{cid}.e{k + 1}", "cls": "arrow", "card": cid, "src": f"{cid}.n{num[u]}", "dst": f"{cid}.n{num[v]}",
                "points": tidy(pts), "width": AW, "head": [HL, HH], "fill": pal["accent"], "bg": pal["card"]}

    for k, u, v in fwd:
        hops = chains[k]
        pts = []
        for i, b in enumerate(hops[1:]):
            pts.extend(hop_pts[(k, i)])
            if not real(b):
                pts.append((pos[b][2], cy(b)))
        els.append(arrow(k, u, v, pts))
    for k, u, v in back:
        side, direct_out, direct_in = routes[k]
        (sx, sy), (tx, ty), c = pt[(k, "s")], pt[(k, "t")], chan(k)
        pts = [(sx, sy)]
        pts += [(sx, c)] if direct_out else [(lane_out[k], sy), (lane_out[k], c)]
        pts += [(tx, c)] if direct_in else [(lane_in[k], c), (lane_in[k], ty)]
        pts.append((tx, ty))
        els.append(arrow(k, u, v, pts))
    return els, height


def _snake_plan(order, back, per):
    """How each back edge of a chain is routed when the chain is wrapped into rows of `per` boxes.

    An even row runs left to right and an odd row right to left. The gap below an even row holds
    the turn to the next row at its right end, so that gap is free towards the left margin. A back
    edge within one row runs under its row (`same`). A back edge between two rows runs through the
    left margin (`lane`): a box in the first column uses its left side, any other box of an even
    row its bottom, of an odd row its top. Two rows that share that gap need no lane (`direct`).
    """
    at = {n: i for i, n in enumerate(order)}

    def row(n):
        return at[n] // per

    def col(n):
        return at[n] % per if row(n) % 2 == 0 else per - 1 - at[n] % per

    def gap(n):
        return row(n) if row(n) % 2 == 0 else row(n) - 1

    plan = []
    for k, u, v in back:
        e = {"k": k, "u": u, "v": v, "row": row, "col": col, "gap": gap}
        if row(u) == row(v):
            e["kind"] = "same"
        else:
            e["su"], e["sv"] = col(u) == 0, col(v) == 0
            e["kind"] = "direct" if not e["su"] and not e["sv"] and gap(u) == gap(v) else "lane"
        plan.append(e)
    return plan


def _snake(p, cid, card, width, z, nf, bw, lines, order, fwd, back, per):
    """Lay out a chain wrapped into rows of `per` boxes. Returns (elements, height)."""
    pal = p.pal
    AW, HL, HH = round(8 * z) / S, round(27 * z) / S, round(14 * z) / S
    PP, LP, CP = 14.0 * z, 10.0 * z, 11.0 * z
    C0 = HL + 6 * z
    L = len(order)
    rows = math.ceil(L / per)
    at = {n: i for i, n in enumerate(order)}
    row = {n: at[n] // per for n in order}
    col = {n: (at[n] % per if row[n] % 2 == 0 else per - 1 - at[n] % per) for n in order}
    plan = _snake_plan(order, back, per)
    lanes = [e for e in plan if e["kind"] == "lane"]

    def gap_of(n):
        return row[n] if row[n] % 2 == 0 else row[n] - 1

    # ports: where every arrow end sits. A turn (the arrow from the last box of a row down to the
    # first box of the next row) has no far end. Every other end knows where its track runs to.
    ports = {}

    def port(n, side, k, end, far):
        ports.setdefault((n, side), []).append({"k": k, "end": end, "far": far})

    lm = 15 * z + (len(lanes) - 1) * LP + 4 if lanes else 0.0
    gap = min((width - lm - per * bw) / (per - 1), max(96 * p.v["space"] * z, 26 * z))
    if gap < 26 * z - 0.01:
        p.over = True
        gap = 26 * z
    x0 = lm + (width - lm - (per * bw + (per - 1) * gap)) / 2

    def bx(n):
        return q(x0 + col[n] * (bw + gap))

    def mid(n):
        return bx(n) + bw / 2

    for i, n in enumerate(order[:-1]):
        if row[order[i + 1]] != row[n]:
            port(n, "bottom", ("turn", i), "s", None)
            port(order[i + 1], "top", ("turn", i), "t", None)
    for e in plan:
        k, u, v = e["k"], e["u"], e["v"]
        if e["kind"] == "same":
            port(u, "bottom", k, "s", mid(v))
            port(v, "bottom", k, "t", mid(u))
        elif e["kind"] == "direct":
            port(u, "top", k, "s", mid(v))
            port(v, "bottom", k, "t", mid(u))
        else:
            for n, end, by_side in ((u, "s", e["su"]), (v, "t", e["sv"])):
                if by_side:
                    port(n, "left", k, end, None)
                else:
                    port(n, "bottom" if row[n] % 2 == 0 else "top", k, end, -1e9)
    sides = max([len(v) for (n, side), v in ports.items() if side == "left"], default=1)
    bh = q(max(max(30 * p.v["space"], 24) * z, max(len(lines[n]) for n in order) * nf * 1.25 + 10 * z, (sides - 1) * PP + 16 * z))

    # the x of every end on a top or bottom side. A turn sits near the outer end of its box, the
    # same on both boxes. The other ends follow inwards: the nearest far end first.
    X = {}
    for (n, side), lst in ports.items():
        if side == "left":
            continue
        c = mid(n)
        turn = [e for e in lst if e["far"] is None]
        rest = [e for e in lst if e["far"] is not None]
        seq = sorted((e for e in rest if e["far"] < c), key=lambda e: (c - e["far"], str(e["k"]))) \
            + sorted((e for e in rest if e["far"] >= c), key=lambda e: (-(e["far"] - c), str(e["k"])))
        if turn:
            out = 1 if col[n] == per - 1 else -1
            tx = c + out * (bw / 2 - 14 * z)
            X[(turn[0]["k"], turn[0]["end"])] = q(tx)
            pitch = min(PP, (bw - 28 * z) / max(1, len(seq)))
            for i, e in enumerate(seq):
                X[(e["k"], e["end"])] = q(tx - (len(seq) - i) * pitch if out > 0 else tx + (i + 1) * pitch)
        else:
            pitch = min(PP, (bw - 24 * z) / max(1, len(seq) - 1))
            for i, e in enumerate(seq):
                X[(e["k"], e["end"])] = q(c + (i - (len(seq) - 1) / 2) * pitch)

    # tracks: the level runs in the gap below each row. A track with an end on the row above must
    # run above every track that passes under that end, and the other way round for the row below.
    tracks = {g: [] for g in range(rows)}
    straight = set()
    for e in plan:
        k, u, v = e["k"], e["u"], e["v"]
        if e["kind"] == "same":
            xs = [X[(k, "s")], X[(k, "t")]]
            tracks[row[u]].append({"k": k, "end": "both", "x0": min(xs), "x1": max(xs), "ups": xs, "downs": []})
        elif e["kind"] == "direct":
            xu, xv = X[(k, "s")], X[(k, "t")]
            if abs(xu - xv) < 0.01:
                straight.add(k)
            else:
                tracks[gap_of(u)].append({"k": k, "end": "both", "x0": min(xu, xv), "x1": max(xu, xv), "ups": [xv], "downs": [xu]})
        else:
            for n, end, by_side in ((u, "s", e["su"]), (v, "t", e["sv"])):
                if not by_side:
                    x = X[(k, end)]
                    up = row[n] % 2 == 0
                    tracks[gap_of(n)].append({"k": k, "end": end, "x0": -1e9, "x1": x, "ups": [x] if up else [], "downs": [] if up else [x]})

    def under(t, x):
        return t["x0"] + 0.01 < x < t["x1"] - 0.01

    def above(a, b):
        return any(under(b, x) for x in a["ups"]) or any(under(a, x) for x in b["downs"])

    level = {}
    for g, ts in tracks.items():
        todo = sorted(ts, key=lambda t: (t["x1"] - max(t["x0"], -1e5), str(t["k"])))
        n = 0
        while todo:
            free = [t for t in todo if not any(above(o, t) for o in todo if o is not t)]
            t = (free or todo)[0]
            level[(g, t["k"], t["end"])] = n
            n += 1
            todo.remove(t)
    gh = []
    for g in range(rows):
        n = len(tracks[g])
        if g < rows - 1:
            gh.append(max(30 * z, 2 * C0 + (n - 1) * CP) if n else 30 * z)
        else:
            gh.append(C0 + (n - 1) * CP + AW if n else 0.0)
    tops = [q(sum(bh + gh[r] for r in range(g))) for g in range(rows)]
    height = q(rows * bh + sum(gh))

    def track_y(g, k, end):
        return q(tops[g] + bh + C0 + level[(g, k, end)] * CP)

    def box_y(n, side):
        return tops[row[n]] + (bh if side == "bottom" else 0)

    def cy(n):
        return q(tops[row[n]] + bh / 2)

    # the y of every end on a left side: the ends whose lane goes up sit above the others
    Y = {}
    for (n, side), lst in ports.items():
        if side == "left":
            lst.sort(key=lambda e: (e["end"] != "s", str(e["k"])))
            for i, e in enumerate(lst):
                Y[(e["k"], e["end"])] = q(cy(n) + (i - (len(lst) - 1) / 2) * PP)

    # lanes in the left margin: a lane that lies within the reach of another runs nearer the boxes
    def reach(e):
        ys = []
        for n, end, by_side in ((e["u"], "s", e["su"]), (e["v"], "t", e["sv"])):
            ys.append(Y[(e["k"], end)] if by_side else track_y(gap_of(n), e["k"], end))
        return ys

    lane_x = {}
    for i, e in enumerate(sorted(lanes, key=lambda e: (abs(reach(e)[0] - reach(e)[1]), e["k"]))):
        lane_x[e["k"]] = q(x0 - 15 * z - i * LP)

    els = []
    num = {n["id"]: i + 1 for i, n in enumerate(card["nodes"])}
    for n in card["nodes"]:
        x, y = bx(n["id"]), tops[row[n["id"]]]
        els += _node(p, cid, n, num[n["id"]], [x, y, q(x + bw), q(y + bh)], lines[n["id"]], nf)

    def arrow(k, u, v, pts):
        return {"id": f"{cid}.e{k + 1}", "cls": "arrow", "card": cid, "src": f"{cid}.n{num[u]}", "dst": f"{cid}.n{num[v]}",
                "points": tidy(pts), "width": AW, "head": [HL, HH], "fill": pal["accent"], "bg": pal["card"]}

    for k, u, v in fwd:
        if row[u] == row[v]:
            if row[u] % 2 == 0:
                pts = [(q(bx(u) + bw), cy(u)), (bx(v), cy(v))]
            else:
                pts = [(bx(u), cy(u)), (q(bx(v) + bw), cy(v))]
        else:
            tx = X[(("turn", at[u]), "s")]
            pts = [(tx, q(box_y(u, "bottom"))), (tx, q(box_y(v, "top")))]
        els.append(arrow(k, u, v, pts))
    for e in plan:
        k, u, v = e["k"], e["u"], e["v"]
        if e["kind"] == "same":
            y = track_y(row[u], k, "both")
            pts = [(X[(k, "s")], q(box_y(u, "bottom"))), (X[(k, "s")], y), (X[(k, "t")], y), (X[(k, "t")], q(box_y(v, "bottom")))]
        elif e["kind"] == "direct":
            if k in straight:
                pts = [(X[(k, "s")], q(box_y(u, "top"))), (X[(k, "t")], q(box_y(v, "bottom")))]
            else:
                y = track_y(gap_of(u), k, "both")
                pts = [(X[(k, "s")], q(box_y(u, "top"))), (X[(k, "s")], y), (X[(k, "t")], y), (X[(k, "t")], q(box_y(v, "bottom")))]
        else:
            lx = lane_x[k]
            if e["su"]:
                pts = [(bx(u), Y[(k, "s")]), (lx, Y[(k, "s")])]
            else:
                y = track_y(gap_of(u), k, "s")
                pts = [(X[(k, "s")], q(box_y(u, "bottom" if row[u] % 2 == 0 else "top"))), (X[(k, "s")], y), (lx, y)]
            if e["sv"]:
                pts += [(lx, Y[(k, "t")]), (bx(v), Y[(k, "t")])]
            else:
                y = track_y(gap_of(v), k, "t")
                pts += [(lx, y), (X[(k, "t")], y), (X[(k, "t")], q(box_y(v, "bottom" if row[v] % 2 == 0 else "top")))]
        els.append(arrow(k, u, v, pts))
    return els, height


# ---------------------------------------------------------------------------------------------
# The other card bodies
# ---------------------------------------------------------------------------------------------

def steps(p, cid, card, width):
    pal = p.pal
    fs = p.fs(14)
    lh = fs * 1.35
    bsz = 26.0 * p.zoom
    first = max(bsz, lh)      # the height of the line that holds the badge
    gap = p.sp(7, 6)
    indent = bsz + 10 * p.zoom
    els, y = [], 0.0
    for i, s in enumerate(card["steps"], 1):
        by = y + (first - bsz) / 2
        bid = f"{cid}.b{i}"
        els.append({"id": bid, "cls": "box", "kind": "badge", "card": cid, "rect": [0, by, bsz, by + bsz], "radius": bsz / 2,
                    "fill": pal["tints"][0], "border": pal["ink"], "border_w": 2})
        els.append(p.text(f"{cid}.k{i}", "step-number", str(i), bsz / 2, by, bsz, "heading", p.fs(14), pal["ink"],
                          pal["tints"][0], bid, cid, "m"))
        lines = p.wrap(s, "body", fs, width - indent, max_lines=3)      # a long step wraps under its first line
        for j, line in enumerate(lines):
            els.append(p.text(f"{cid}.s{i}" + ("" if j == 0 else f".{j + 1}"), "step", line, indent, y + (first - lh) / 2 + j * lh, lh,
                              "body", fs, pal["ink"], pal["card"], cid, cid))
            p.fit(p.width(line, "body", fs), width - indent)
        y += max(first, (first - lh) / 2 + len(lines) * lh) + gap
    return els, y - gap


def stat(p, cid, card, width):
    pal = p.pal
    vs = p.fs(44)
    vh = vs * 1.1
    vw = p.width(card["value"], "heading", vs)
    p.fit(vw, width * 0.6)
    side = 18 * p.zoom
    ls = p.fs(15)
    ll = ls * 1.3
    lines = p.wrap(card["label"], "body", ls, width - vw - side, max_lines=3)
    h = max(vh, len(lines) * ll)
    els = [p.text(f"{cid}.v", "stat-value", card["value"], 0, (h - vh) / 2, vh, "heading", vs, pal["accent"], pal["card"], cid, cid)]
    y = (h - len(lines) * ll) / 2
    for i, s in enumerate(lines, 1):
        els.append(p.text(f"{cid}.vl{i}", "stat-label", s, vw + side, y, ll, "body", ls, pal["ink"], pal["card"], cid, cid))
        y += ll
    return els, h


def compare(p, cid, card, width):
    pal = p.pal
    g = 12.0 * p.zoom
    inset = 12.0 * p.zoom      # the same padding on the left and on the right of every line
    between = 3.0 * p.zoom     # between two items, so a wrapped item reads as one
    pw = (width - g) / 2
    room = pw - 2 * inset
    hs, bs = p.fs(14), p.fs(14)
    hl, bl = hs * 1.5, bs * 1.38
    pad = p.sp(9, 7)
    panels = []
    for side in ("left", "right"):
        label = p.wrap(card[side]["label"], "heading", hs, room, max_lines=2) if card[side]["label"].strip() else []
        items = [p.wrap(s, "body", bs, room, max_lines=3) for s in card[side]["items"]]
        panels.append((label, items, 2 * pad + max(1, len(label)) * hl + sum(len(i) for i in items) * bl + (len(items) - 1) * between))
    h = max(pl[2] for pl in panels)
    els = []
    for j, (label, items, _) in enumerate(panels):
        x = j * (pw + g)
        fill = pal["tints"][1 + j]
        bid = f"{cid}.p{j + 1}"
        els.append({"id": bid, "cls": "box", "kind": "panel", "card": cid, "rect": [x, 0, x + pw, h], "radius": 6,
                    "fill": fill, "border": pal["ink"], "border_w": 2})
        y = pad
        for n, line in enumerate(label):
            els.append(p.text(f"{bid}.h" + ("" if n == 0 else f".{n + 1}"), "panel-label", line, x + inset, y + n * hl, hl, "heading", hs,
                              pal["ink"], fill, bid, cid))
            p.fit(p.width(line, "heading", hs), room)
        y += max(1, len(label)) * hl
        for i, lines in enumerate(items, 1):
            for n, line in enumerate(lines):
                els.append(p.text(f"{bid}.i{i}" + ("" if n == 0 else f".{n + 1}"), "panel-item", line, x + inset, y, bl, "body", bs,
                                  pal["ink"], fill, bid, cid))
                p.fit(p.width(line, "body", bs), room)
                y += bl
            y += between
    return els, h


BODIES = {"flow": flow, "steps": steps, "stat": stat, "compare": compare}


def card_elements(p, cid, num, card, bw):
    """Lay out one card at (0, 0), `bw` wide. Returns (elements, natural height).

    Every element carries a zone: head (title and number), body (the diagram, steps, number or
    panels), desc (the description) and strip (the example strip, always at the card bottom).
    """
    pal = p.pal
    pad = p.sp(18, 12)
    inner = bw - 2 * pad
    g = p.sp(8, 5)
    y = p.sp(12, 8)
    ts = p.fs(21)
    th = ts * 1.3
    ns = q(20 * max(1.0, p.zoom))      # the card number never shrinks
    room = inner - (p.width(f"{num:02d}", "heading", ns) + 12 * p.zoom if p.numbers else 0)
    els = []
    if p.numbers:
        els.append(dict(p.text(f"{cid}.num", "card-number", f"{num:02d}", bw - pad, y, th, "heading", ns, pal["accent"], pal["card"], cid, cid, "r"), zone="head"))
    titles = p.wrap(card["title"], "heading", ts, room, max_lines=2)
    for j, line in enumerate(titles):
        els.insert(j, dict(p.text(f"{cid}.title" + ("" if j == 0 else f".{j + 1}"), "card-title", line, pad, y + j * th, th, "heading", ts,
                                  pal["ink"], pal["card"], cid, cid), zone="head"))
        p.fit(p.width(line, "heading", ts), room)
    y += len(titles) * th + g
    if card["type"] in BODIES:
        body, hb = BODIES[card["type"]](p, cid, card, inner)
        for e in body:
            e["zone"] = "body"
            els.append(shift(e, q(pad), q(y)))
        y += hb + g
    ds = p.fs(15)
    dl = ds * 1.3
    for i, s in enumerate(p.wrap(card["text"], "body", ds, inner, max_lines=8 if card["type"] == "text" else 3), 1):
        els.append(dict(p.text(f"{cid}.d{i}", "description", s, pad, y, dl, "body", ds, pal["muted"], pal["card"], cid, cid), zone="desc"))
        y += dl
    if str(card.get("example") or "").strip():
        y += g
        es = p.fs(14)
        el = es * 1.32
        spx, spy = 10.0 * p.zoom, p.sp(6, 4)
        sx0, sx1 = pad - 6, bw - pad + 6
        lw = p.width("Example:", "heading", es) + p.width(" ", "body", es) + 1
        lines = p.wrap(card["example"], "body", es, sx1 - sx0 - 2 * spx, first_indent=lw, max_lines=2)
        hs = len(lines) * el + 2 * spy
        sid = f"{cid}.x"
        tint = pal["tints"][2]
        els.append({"id": sid, "cls": "box", "kind": "strip", "card": cid, "rect": [sx0, y, sx1, y + hs], "radius": 7,
                    "fill": tint, "border": None, "border_w": 0, "zone": "strip"})
        els.append(dict(p.text(f"{cid}.xl", "example-label", "Example:", sx0 + spx, y + spy, el, "heading", es, pal["ink"], tint, sid, cid), zone="strip"))
        for i, s in enumerate(lines, 1):
            x = sx0 + spx + (lw if i == 1 else 0)
            els.append(dict(p.text(f"{cid}.x{i}", "example", s, x, y + spy + (i - 1) * el, el, "body", es, pal["ink"], tint, sid, cid), zone="strip"))
        y += hs
    return els, y + p.sp(12, 8)


def _layout(p, content, settings):
    """Place every element of the page at the zoom of `p`. Returns (elements, fits)."""
    pal = p.pal
    M, G, SH = 36.0, 22.0, 6.0
    band_top = H - FOOTER_BAND
    els = []
    y = 24.0
    ts = p.hs(46)
    tl = ts * 1.17
    for i, line in enumerate(content["title"][:2], 1):
        els.append(p.text(f"title.{i}", "title", line, W / 2, y, tl, "heading", ts, pal["accent"] if i == 2 else pal["ink"], pal["bg"], "page", None, "m"))
        p.fit(p.width(line, "heading", ts), W - 2 * M)
        y += tl
    if content.get("subtitle", "").strip():
        y += p.hp(4)
        ss = p.hs(18)
        els.append(p.text("subtitle", "subtitle", content["subtitle"], W / 2, y, ss * 1.4, "body", ss, pal["muted"], pal["bg"], "page", None, "m"))
        p.fit(p.width(content["subtitle"], "body", ss), W - 2 * M)
        y += ss * 1.4
    y += p.hp(14, 8)
    sections = content["sections"]
    n = len(sections)
    colw = (W - 2 * M - (n - 1) * G) / n
    bw = colw - SH
    if any((s.get("label") or "").strip() for s in sections):
        ph = p.hp(38, 30)
        for i, s in enumerate(sections, 1):
            if not (s.get("label") or "").strip():
                continue
            x = M + (i - 1) * (colw + G)
            pid = f"s{i}.pill"
            tint = pal["tints"][i % 3]
            els.append({"id": pid, "cls": "box", "kind": "pill", "card": None, "rect": [x, y, x + bw, y + ph], "radius": 9,
                        "fill": tint, "border": pal["ink"], "border_w": 2.5})
            els.append(p.text(f"s{i}.label", "section-label", s["label"], x + 16, y, ph, "heading", p.hs(20), pal["ink"], tint, pid, None))
            used = p.width(s["label"], "heading", p.hs(20))
            if (s.get("tag") or "").strip():
                els.append(p.text(f"s{i}.tag", "section-tag", s["tag"], x + bw - 16, y, ph, "heading", p.hs(14), pal["ink"], tint, pid, None, "r"))
                used += p.width(s["tag"], "heading", p.hs(14)) + 16
            p.fit(used, bw - 32)
        y += ph + p.hp(12, 8)
    top = y
    div_y = band_top - 14
    bottom = div_y - p.hp(12, 8)
    gapc = p.sp(14, 9)
    num = 0
    columns = []
    for s in sections:
        plans = []
        for card in s["cards"]:
            num += 1
            plans.append((f"c{num}",) + card_elements(p, f"c{num}", num, card, bw))
        k = len(plans)
        columns.append((plans, bottom - top - k * SH - (k - 1) * gapc - sum(pl[2] for pl in plans)))
    fits = all(spare >= -0.01 for _, spare in columns)
    # Spare height is spread evenly. The column with the least spare sets one margin, used above
    # the title and below the last card. Each of its cards takes two margins, one above its body
    # and one below. The cards of a column with more spare take all of it, so the columns end level.
    plans, spare = min(columns, key=lambda c: c[1])
    margin = q(max(0.0, spare) / (2 * len(plans) + 2))
    for e in els:
        shift(e, 0, margin)
    for i, (plans, spare) in enumerate(columns):
        x = q(M + i * (colw + G))
        extra = max(0.0, spare - 2 * margin) / len(plans)
        yy = top + margin
        for cid, cels, nat in plans:
            h = nat + extra
            y0 = q(yy)
            els.append({"id": f"{cid}.shadow", "cls": "shadow", "kind": "shadow", "card": cid,
                        "rect": [x + SH, y0 + SH, x + bw + SH, y0 + h + SH], "radius": 14, "fill": pal["ink"], "border": None, "border_w": 0})
            els.append({"id": cid, "cls": "card", "kind": "card", "card": cid, "rect": [x, y0, x + bw, y0 + h], "radius": 14,
                        "fill": pal["card"], "border": pal["ink"], "border_w": 3})
            # The body sits in the middle of the spare height. The description stays above the
            # strip, or in the middle when the card has no body. The strip sits at the bottom.
            has_body = any(e.get("zone") == "body" for e in cels)
            down = {"head": 0.0, "body": extra / 2, "desc": extra if has_body else extra / 2, "strip": extra}
            for e in cels:
                els.append(shift(e, x, y0 + q(down[e.get("zone", "head")])))
            yy += h + SH + gapc
    els.append({"id": "divider", "cls": "box", "kind": "divider", "card": None, "rect": [M, div_y, W - M, div_y + 2], "radius": 0,
                "fill": pal["muted"], "border": None, "border_w": 0})
    els.append(p.text("footer", "footer", settings["footer"], W / 2, band_top, FOOTER_BAND, "body", 20, pal["ink"], pal["bg"], "footer", None, "m"))
    return els, fits


def build(content, settings, attempt):
    """Place every element of the page for one attempt. Returns the scene.

    The arrangement of the attempt is laid out at its own size first. When everything fits, the
    page is laid out again at the largest zoom up to ZOOM_MAX at which everything still fits, so a
    page with little content uses the canvas.
    """
    def at(zoom):
        check.tick()
        p = Page(content, settings, attempt, zoom)
        els, fits = _layout(p, content, settings)
        return p, els, fits and not p.over

    p, els, ok = at(1.0)
    if ok:
        best = at(ZOOM_MAX)
        if best[2]:
            p, els = best[:2]
        else:
            lo, hi = 1.0, ZOOM_MAX
            for _ in range(7):
                mid = (lo + hi) / 2
                cand = at(mid)
                if cand[2]:
                    lo, p, els = mid, cand[0], cand[1]
                else:
                    hi = mid
    for e in els:
        p.finish(e)
    used = sorted({p.pair[r]["file"] for r in ("heading", "body")})
    return {"canvas": [W, H], "footer_band": [0, H - FOOTER_BAND, W, H], "footer": settings["footer"], "palette": p.palette,
            "colors": p.pal, "font": p.font_pair,
            "fonts": [{"file": f, "sha256": sha256(os.path.join(SKILL, "fonts", f))} for f in used],
            "attempt": attempt, "max_attempts": MAX_ATTEMPTS, "variant": p.v["name"], "zoom": round(p.zoom, 3),
            "earlier_attempts": [], "elements": els}


# ---------------------------------------------------------------------------------------------
# Rendering: the picture, and the colour layers of every element drawn by the same calls
# ---------------------------------------------------------------------------------------------

def _p(v):
    return int(round(v * S))


def paint(d, el, ox, oy, layer=None):
    """Draw one element at 3x. With a layer name the same shape is drawn in white for its mask:
    `outer` is the whole silhouette, `inner` is what lies inside the border."""
    cls = el["cls"]
    if cls in ("card", "shadow", "box"):
        x0, y0, x1, y1 = (_p(v) for v in el["rect"])
        box = [x0 - ox, y0 - oy, x1 - ox - 1, y1 - oy - 1]
        if box[2] < box[0] or box[3] < box[1]:
            return
        r = _p(el.get("radius", 0))
        if layer == "outer":
            d.rounded_rectangle(box, radius=r, fill=255)
        elif layer == "inner":
            d.rounded_rectangle(box, radius=r, fill=255, outline=0, width=_p(el["border_w"]))
        else:
            d.rounded_rectangle(box, radius=r, fill=rgb(el["fill"]), outline=rgb(el["border"]) if el.get("border") else None,
                                width=_p(el.get("border_w", 0)))
    elif cls == "text":
        d.text((_p(el["x"]) - ox, _p(el["y"]) - oy), el["text"], font=font(el["font"], el["size"]),
               fill=255 if layer else rgb(el["fill"]), anchor="ls")
    elif cls == "arrow":
        fill = 255 if layer else rgb(el["fill"])
        pts = [(_p(x) - ox, _p(y) - oy) for x, y in el["points"]]
        w = _p(el["width"])
        h0, h1 = w // 2, w - w // 2
        tip, prev = pts[-1], pts[-2]
        dx = (tip[0] > prev[0]) - (tip[0] < prev[0])
        dy = (tip[1] > prev[1]) - (tip[1] < prev[1])
        hl, hh = _p(el["head"][0]), _p(el["head"][1])
        base = (tip[0] - dx * hl, tip[1] - dy * hl)
        line = pts[:-1] + [base]
        for i in range(len(line) - 1):
            (ax, ay), (bx, by) = line[i], line[i + 1]
            ja, jb = i > 0, i < len(line) - 2          # a joint gets a square corner, an end does not
            if ay == by:
                lo, hi = (ja, jb) if ax <= bx else (jb, ja)
                box = [min(ax, bx) - (h0 if lo else 0), ay - h0, max(ax, bx) + (h1 if hi else 0) - 1, ay + h1 - 1]
            else:
                lo, hi = (ja, jb) if ay <= by else (jb, ja)
                box = [ax - h0, min(ay, by) - (h0 if lo else 0), ax + h1 - 1, max(ay, by) + (h1 if hi else 0) - 1]
            if box[2] >= box[0] and box[3] >= box[1]:
                d.rectangle(box, fill=fill)
        d.polygon([tip, (base[0] - dy * hh, base[1] + dx * hh), (base[0] + dy * hh, base[1] - dx * hh)], fill=fill)


def _bbox(el):
    if el["cls"] == "arrow":
        m = max(el["head"][1], el["width"]) + 1
        xs = [x for x, y in el["points"]]
        ys = [y for x, y in el["points"]]
        return [min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m]
    m = 3 if el["cls"] == "text" else 1
    r = el["rect"]
    return [r[0] - m, r[1] - m, r[2] + m, r[3] + m]


def paint_order(els):
    """The elements in the order they are painted: the page first, then card by card."""
    cards = [e["id"] for e in els if e["cls"] == "card"]
    order = [e for e in els if e["card"] is None]
    for cid in cards:
        order += [e for e in els if e["card"] == cid]
    return order + [e for e in els if e["card"] is not None and e["card"] not in cards], cards


def render(scene, frames=False):
    """Return (picture, masks, frames). masks is a list of (element, x, y, [(L image, colour)])."""
    order, cards = paint_order(scene["elements"])
    img = Image.new("RGB", (W * S, H * S), rgb(scene["colors"]["bg"]))
    d = ImageDraw.Draw(img)
    shots = []
    seen = 0
    for e in order:
        if frames and e["card"] in cards and cards.index(e["card"]) >= seen:
            shots.append(img.reduce(S))      # the page so far, before this card is painted
            seen += 1
        paint(d, e, 0, 0)
    picture = img.reduce(S)
    if frames:
        shots.append(picture)
    masks = []
    for e in order:
        b = _bbox(e)
        x0, y0, x1, y1 = math.floor(b[0]), math.floor(b[1]), math.ceil(b[2]), math.ceil(b[3])
        size = (max(1, x1 - x0) * S, max(1, y1 - y0) * S)
        bordered = e["cls"] in ("card", "box") and e.get("border") and e.get("border_w")
        layers = []
        for name, colour in ((("outer", e["border"]), ("inner", e["fill"])) if bordered else (("outer", e["fill"]),)):
            m = Image.new("L", size, 0)
            paint(ImageDraw.Draw(m), e, x0 * S, y0 * S, name)
            layers.append((m.reduce(S), colour))
        bb = layers[0][0].getbbox()
        if bb:
            masks.append((e, x0 + bb[0], y0 + bb[1], [(m.crop(bb), colour) for m, colour in layers]))
        else:
            masks.append((e, x0, y0, []))
    return picture, masks, shots


def _geometry(scene, content_sha):
    def r2(v):
        return round(v, 2)

    out = {k: scene[k] for k in ("canvas", "footer_band", "footer", "palette", "colors", "font", "fonts", "attempt",
                                 "max_attempts", "variant", "zoom", "earlier_attempts")}
    out["content_sha256"] = content_sha
    out["elements"] = []
    for e in scene["elements"]:
        g = {"id": e["id"], "cls": e["cls"], "kind": e.get("kind", e["cls"]), "card": e["card"]}
        if e["cls"] == "arrow":
            g.update(src=e["src"], dst=e["dst"], points=[[r2(x), r2(y)] for x, y in e["points"]], width=r2(e["width"]),
                     head=[r2(e["head"][0]), r2(e["head"][1])], fill=e["fill"], bg=e["bg"])
        else:
            g["rect"] = [r2(v) for v in e["rect"]]
            if e["cls"] == "text":
                g.update(container=e["container"], text=e["text"], size=r2(e["size"]), bold=e["role"] == "heading",
                         fill=e["fill"], bg=e["bg"])
            else:
                g.update(fill=e["fill"], border=e.get("border"), border_w=e.get("border_w", 0))
        out["elements"].append(g)
    return out


def _atlas(masks, bg):
    """Pack every mask layer into one image. The index travels in the PNG text chunk `index`."""
    crops = [(i, j, m) for i, (_, _, _, layers) in enumerate(masks) for j, (m, _) in enumerate(layers)]
    crops.sort(key=lambda c: -c[2].size[1])
    AWIDTH = 2048
    x = y = row = 0
    place = {}
    for i, j, m in crops:
        w, h = m.size
        if x + w > AWIDTH:
            x, y, row = 0, y + row, 0
        place[(i, j)] = (x, y)
        x += w
        row = max(row, h)
    atlas = Image.new("L", (AWIDTH, max(1, y + row)), 0)
    index = []
    for i, (e, mx, my, layers) in enumerate(masks):
        entry = {"id": e["id"], "cls": e["cls"], "kind": e.get("kind", e["cls"]), "card": e["card"], "at": [mx, my], "layers": []}
        for key in ("container", "src", "dst", "size", "text", "font"):
            if key in e:
                entry[key] = round(e[key], 2) if key == "size" else e[key]
        for j, (m, colour) in enumerate(layers):
            atlas.paste(m, place[(i, j)])
            entry["layers"].append({"atlas": [place[(i, j)][0], place[(i, j)][1], m.size[0], m.size[1]], "colour": colour})
        index.append(entry)
    return atlas, {"bg": bg, "elements": index}


def write(scene, folder, content_sha=None, gif=False, name="infographic.png"):
    """Write the picture under `name`, and geometry.json and masks.png, for one scene."""
    if content_sha is None:
        content_sha = sha256(os.path.join(folder, "content.json"))
    img, masks, shots = render(scene, frames=gif)
    img.save(os.path.join(folder, name))
    with open(os.path.join(folder, "geometry.json"), "w", encoding="utf-8") as f:
        json.dump(_geometry(scene, content_sha), f, indent=1)
        f.write("\n")
    atlas, index = _atlas(masks, scene["colors"]["bg"])
    info = PngImagePlugin.PngInfo()
    info.add_text("index", json.dumps(index))
    atlas.save(os.path.join(folder, "masks.png"), pnginfo=info)
    if gif:
        shots = [shot.quantize(256) for shot in shots]      # each frame gets its own 256 colours
        shots[0].save(os.path.join(folder, name[:-4] + ".gif"), save_all=True, append_images=shots[1:],
                      duration=[700] * (len(shots) - 1) + [3000], loop=0)
    return img


def outline(content):
    lines = [" / ".join(content["title"]), "  " + content.get("subtitle", "")]
    n = 0
    for sec in content["sections"]:
        lines.append(f"  {sec.get('label') or ''}  {sec.get('tag') or ''}".rstrip())
        for card in sec["cards"]:
            n += 1
            lines.append(f"    {n:02d} {card['title']} ({card['type']})")
    return lines


def _remove(path):
    if os.path.exists(path):
        os.remove(path)


def _read(folder, name, validator, settings=None):
    """The value of one input file and the reasons it cannot be used."""
    path = os.path.join(folder, name)
    try:
        value = load_json(path)
    except FileNotFoundError:
        return None, [f"{name}: the file is missing"]
    except (OSError, ValueError, RecursionError) as err:
        return None, [f"{name}: the file cannot be read: {type(err).__name__}: {str(err)[:200]}"]
    errs = validator(value, settings) if settings is not None else validator(value)
    return value, [f"{name}: {place}: {msg}" for _, place, msg in errs]


def run(folder, gif=False, settings=None, say=print, seconds=None):
    """Validate, then the redraw loop. Returns the exit code."""
    settings = settings or load_settings()
    if not os.path.isdir(folder):
        say(f"draw: {folder} is not a folder")
        return 2
    if not os.path.isfile(os.path.join(folder, "content.json")):
        say(f"draw: {folder} holds no content.json. Nothing was removed and nothing was drawn")
        return 2
    for name in OUTPUTS:      # nothing of an earlier run survives, whatever happens next
        _remove(os.path.join(folder, name))
    content, errs = _read(folder, "content.json", check.validate_content, settings)
    if os.path.exists(os.path.join(folder, "sources.json")):
        errs += _read(folder, "sources.json", check.validate_sources)[1]
    errs += [f"settings.json: {place}: {msg}" for _, place, msg in check.validate_settings(settings, content)]
    if errs:
        for e in errs:
            say(f"draw: {e}")
        return 2
    for line in outline(content):
        say(line)
    content_sha = sha256(os.path.join(folder, "content.json"))
    work, work_gif = os.path.join(folder, WORK), os.path.join(folder, WORK[:-4] + ".gif")
    failed = os.path.join(folder, "infographic.FAILED.png")
    own_clock = check.DEADLINE is None
    if own_clock:
        check.DEADLINE = time.monotonic() + (DRAW_SECONDS if seconds is None else seconds)
    earlier, report = [], None
    try:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            scene = build(content, settings, attempt)
            scene["earlier_attempts"] = earlier
            write(scene, folder, content_sha, gif=gif, name=WORK)
            report = check.check_folder(folder, settings=settings, write=False, picture=WORK)
            found = report["findings"]
            rules = sorted({f["rule"] for f in found})
            say(f"attempt {attempt} of {MAX_ATTEMPTS} ({scene['variant']}): {len(found)} finding(s)" + (f", rules {rules}" if rules else ""))
            if not found or not any(f["rule"] in LAYOUT_RULES for f in found):
                break
            earlier = earlier + [{"attempt": attempt, "variant": scene["variant"], "findings": len(found), "rules": rules}]
        if report["findings"]:
            os.replace(work, failed)
            _remove(work_gif)
            report["picture"] = "infographic.FAILED.png"
        else:
            os.replace(work, os.path.join(folder, "infographic.png"))     # only a picture that passed gets this name
            if os.path.exists(work_gif):
                os.replace(work_gif, os.path.join(folder, "infographic.gif"))
            report["picture"] = "infographic.png"
        check.write_report(folder, report)
    except BaseException:
        # A crash, an interrupt or the time limit: no working picture, no drawing file and no report is left.
        for name in (WORK, WORK[:-4] + ".gif", "masks.png", "geometry.json", "check-report.json"):
            _remove(os.path.join(folder, name))
        raise
    finally:
        if own_clock:
            check.DEADLINE = None
    if report["findings"]:
        for line in check.lines(report):
            say(line)
        say(f"draw: FAILED, the picture is {failed}")
        return 1
    say(f"draw: clean on attempt {report['attempt']} of {MAX_ATTEMPTS}, {os.path.join(folder, 'infographic.png')}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Draw one infographic from FOLDER/content.json and check it.")
    ap.add_argument("folder", help="the output folder, or the path of its content.json")
    ap.add_argument("--gif", action="store_true", help="also write infographic.gif, which reveals the cards one at a time")
    args = ap.parse_args(argv)
    if not check.pillow_ok():
        print(f"draw: this Pillow is too old, {check.PILLOW_MIN[0]}.{check.PILLOW_MIN[1]} or later is needed")
        return 3
    folder = os.path.expanduser(args.folder)
    if os.path.isfile(folder):
        folder = os.path.dirname(os.path.abspath(folder))
    try:
        return run(folder, gif=args.gif)
    except KeyboardInterrupt:
        print("draw: interrupted. Nothing was delivered and no working picture is left")
        return 130
    except Exception as err:
        print(check.stopped("draw", err))
        return 3


if __name__ == "__main__":
    sys.exit(main())
