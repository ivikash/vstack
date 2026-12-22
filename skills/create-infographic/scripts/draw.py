#!/usr/bin/env python3
"""Draw one infographic from one content file, check it, and redraw until the check is clean.

Usage:
    python3 draw.py FOLDER [--gif]

FOLDER holds content.json and sources.json. The program writes infographic.png, geometry.json,
masks.png and check-report.json into the same folder. It is the one drawing program for every
infographic: the author of a content file never gives a coordinate and never writes drawing code.

The redraw loop: after each drawing the checker (check.py) runs. When it reports a layout finding
the program draws again with the next arrangement, at most MAX_ATTEMPTS times. When the last
attempt still has a finding the picture is kept as infographic.FAILED.png, no infographic.png is
left in the folder and the exit code is 1.

Exit codes: 0 clean, 1 findings remain, 2 the content file cannot be read or drawn.
Pillow is the only dependency.
"""
import argparse
import hashlib
import itertools
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True   # keep the skill folder free of cache files

W, H = 1080, 1350          # the delivered size in pixels
S = 3                      # drawn at 3x and reduced
FOOTER_BAND = 60           # the bottom band that holds the footer text and nothing else
MAX_ATTEMPTS = 5
CARD_TYPES = ("flow", "text", "steps", "stat", "compare")
LAYOUT_RULES = (1, 2, 3, 4, 5, 6, 7, 15)   # the rules another arrangement can fix

# One arrangement per attempt. "font" scales every text size except the two fixed ones (card number,
# footer). 0.85 is the floor. "space" scales paddings and gaps down to fixed minimums. "back" is the
# preferred side for the channel of an edge that goes back. "lanes" picks the order in which lane
# orders are tried between two layers.
VARIANTS = [
    {"name": "roomy", "font": 1.0, "space": 1.0, "back": "below", "lanes": 0},
    {"name": "tight", "font": 1.0, "space": 0.8, "back": "below", "lanes": 0},
    {"name": "flipped", "font": 0.95, "space": 0.8, "back": "above", "lanes": 1},
    {"name": "small", "font": 0.9, "space": 0.7, "back": "below", "lanes": 1},
    {"name": "floor", "font": 0.85, "space": 0.6, "back": "above", "lanes": 0},
]

AW = 8 / S        # arrow line width
HL = 27 / S       # arrow head length
HH = 14 / S       # arrow head half width
PP = 14.0         # distance between two arrow ends on one side of a box
LP = 10.0         # distance between two vertical lanes between two layers
CP = 11.0         # distance between two channels above or below a diagram
C0 = HL + 6       # distance from the boxes to the first channel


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
    key = (spec["file"], spec.get("variation"), int(round(px * S)))
    if key not in _FONTS:
        f = ImageFont.truetype(os.path.join(SKILL, "fonts", spec["file"]), key[2])
        if spec.get("variation"):
            f.set_variation_by_name(spec["variation"])
        _FONTS[key] = f
    return _FONTS[key]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def palette_name(content, settings):
    return str(content.get("palette") or settings["default_palette"]).strip().lower()


def font_name(content, settings):
    return str(content.get("font") or settings["default_font"]).strip().lower().replace(" ", "-")


def validate(content, settings):
    """Return the reasons the content file cannot be drawn. An empty list means it can."""
    errs = []
    palettes = load_json(os.path.join(SKILL, "palettes.json"))
    pairs = load_json(os.path.join(SKILL, "fonts", "fonts.json"))["pairs"]
    t = content.get("title")
    if not (isinstance(t, list) and 1 <= len(t) <= 2 and all(isinstance(s, str) and s.strip() for s in t)):
        errs.append("title must be a list of one or two strings")
    for key in ("subtitle", "takeaway"):
        if not isinstance(content.get(key), str):
            errs.append(f"{key} must be a string")
    if not isinstance(content.get("examples"), bool):
        errs.append("examples must be true or false")
    if palette_name(content, settings) not in palettes:
        errs.append(f"palette must be one of {', '.join(sorted(palettes))}")
    if font_name(content, settings) not in pairs:
        errs.append(f"font must be one of {', '.join(sorted(pairs))}")
    secs = content.get("sections")
    if not (isinstance(secs, list) and 1 <= len(secs) <= 2):
        return errs + ["sections must be a list of one or two sections"]
    for si, sec in enumerate(secs, 1):
        cards = sec.get("cards") if isinstance(sec, dict) else None
        if not (isinstance(cards, list) and cards):
            errs.append(f"section {si} needs a list of cards")
            continue
        for ci, card in enumerate(cards, 1):
            where = f"section {si} card {ci}"
            typ = card.get("type")
            if typ not in CARD_TYPES:
                errs.append(f"{where}: type {typ!r} is not one of {', '.join(CARD_TYPES)}")
                continue
            for key in ("title", "text"):
                if not (isinstance(card.get(key), str) and card[key].strip()):
                    errs.append(f"{where}: {key} must be a non-empty string")
            if typ == "flow":
                nodes, edges = card.get("nodes"), card.get("edges")
                if not (isinstance(nodes, list) and nodes and isinstance(edges, list)):
                    errs.append(f"{where}: a flow card needs nodes and edges")
                    continue
                ids = [n.get("id") for n in nodes]
                if len(set(ids)) != len(ids) or not all(isinstance(n.get("label"), str) and n["label"] for n in nodes):
                    errs.append(f"{where}: every node needs its own id and a label")
                seen = set()
                for e in edges:
                    pair = (e.get("from"), e.get("to"))
                    if pair[0] not in ids or pair[1] not in ids or pair[0] == pair[1] or pair in seen:
                        errs.append(f"{where}: edge {pair[0]!r} to {pair[1]!r} must join two different nodes once")
                    seen.add(pair)
            elif typ == "steps":
                if not (isinstance(card.get("steps"), list) and card["steps"] and all(isinstance(s, str) for s in card["steps"])):
                    errs.append(f"{where}: a steps card needs a list of step strings")
            elif typ == "stat":
                if not (isinstance(card.get("value"), str) and card["value"] and isinstance(card.get("label"), str)):
                    errs.append(f"{where}: a stat card needs value and label strings")
            elif typ == "compare":
                for side in ("left", "right"):
                    col = card.get(side)
                    if not (isinstance(col, dict) and isinstance(col.get("label"), str) and isinstance(col.get("items"), list) and col["items"]):
                        errs.append(f"{where}: a compare card needs {side} with a label and items")
    return errs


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
    """The palette, the font pair and the arrangement of one attempt."""

    def __init__(self, content, settings, attempt):
        self.v = VARIANTS[attempt - 1]
        self.palette = palette_name(content, settings)
        self.pal = load_json(os.path.join(SKILL, "palettes.json"))[self.palette]
        self.font_pair = font_name(content, settings)
        self.pair = load_json(os.path.join(SKILL, "fonts", "fonts.json"))["pairs"][self.font_pair]

    def fs(self, px):
        return round(px * self.v["font"] * S) / S

    def sp(self, px):
        return px * self.v["space"]

    def width(self, s, role, px):
        return font(self.pair[role], px).getlength(s) / S

    def cap(self, role, px):
        return -font(self.pair[role], px).getbbox("H", anchor="ls")[1] / S

    def wrap(self, s, role, px, maxw, first_indent=0.0, max_lines=None):
        def greedy(width):
            lines, cur = [], ""
            for word in s.split():
                trial = (cur + " " + word).strip()
                limit = width - (first_indent if not lines else 0)
                if cur and self.width(trial, role, px) > limit:
                    lines.append(cur)
                    cur = word
                else:
                    cur = trial
            return lines + [cur] if cur else lines

        lines = greedy(maxw)
        if len(lines) > 1 and not (max_lines and len(lines) > max_lines):
            # Same number of lines, as narrow as it goes: no last line of one short word.
            lo, hi = maxw / 2, maxw
            for _ in range(12):
                mid = (lo + hi) / 2
                if len(greedy(mid)) <= len(lines):
                    hi = mid
                else:
                    lo = mid
            lines = greedy(hi)
        if max_lines and len(lines) > max_lines:
            # No silent cut: the surplus stays on the last line, spills, and the checker reports it.
            lines = lines[:max_lines - 1] + [" ".join(lines[max_lines - 1:])]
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
    """Set a text element's rect from its font, size, text and position."""
    l, t, r, b = font(el["font"], el["size"]).getbbox(el["text"], anchor="ls")
    el["rect"] = [el["x"] + l / S, el["y"] + t / S, el["x"] + r / S, el["y"] + b / S]
    return el


# ---------------------------------------------------------------------------------------------
# Flow diagram: layers left to right, right-angle connectors, back edges in their own channels
# ---------------------------------------------------------------------------------------------

def _lane_conflicts(paths):
    """Count pairs of connectors between two layers that come closer than the arrow clearance."""
    m = AW / 2 + 2.5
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


def flow(p, cid, card, width):
    """Lay out one flow diagram in a block `width` wide. Returns (elements, height)."""
    pal = p.pal
    nodes = card["nodes"]
    ids = [n["id"] for n in nodes]
    nf = p.fs(13.5)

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
    chains = {}
    for k, u, v in fwd:   # a forward edge that skips a layer gets a pass-through slot in it
        chain = [u]
        for m in range(layer[u] + 1, layer[v]):
            d = ("pass", k, m)
            cols[m].append(d)
            layer[d] = m
            chain.append(d)
        chain.append(v)
        chains[k] = chain

    def real(n):
        return not isinstance(n, tuple)

    # 3. A back edge takes a channel below or above. It leaves and enters through the side that
    #    faces the channel when nothing stands in the way, else through a lane beside the layer.
    def clear(n, side):
        col = cols[layer[n]]
        return col[-1] == n if side == "below" else col[0] == n

    pref = p.v["back"]
    alt = "above" if pref == "below" else "below"
    routes = {}
    for k, u, v in back:
        cost = {s: (not clear(u, s)) + (not clear(v, s)) for s in (pref, alt)}
        side = pref if cost[pref] <= cost[alt] else alt
        routes[k] = (side, clear(u, side), clear(v, side))

    # 4. Every arrow end gets its own point (port) on its box.
    ports = {}
    for k, chain in chains.items():
        for a, b in zip(chain, chain[1:]):
            if real(a):
                ports.setdefault((a, "right"), []).append((k, "s", b))
            if real(b):
                ports.setdefault((b, "left"), []).append((k, "t", a))
    for k, u, v in back:
        side, direct_out, direct_in = routes[k]
        face = "bottom" if side == "below" else "top"
        ports.setdefault((u, face if direct_out else "right"), []).append((k, "s", v))
        ports.setdefault((v, face if direct_in else "left"), []).append((k, "t", u))

    # 5. Sizes.
    base = max(p.sp(30), 24.0)
    vg = max(p.sp(10), 8.0)

    def nh(n):
        if not real(n):
            return LP
        m = max(len(ports.get((n, "left"), [])), len(ports.get((n, "right"), [])))
        return max(base, (m - 1) * PP + 16)

    stack = [sum(nh(n) for n in c) + vg * (len(c) - 1) for c in cols]
    core = max(stack)
    bw = max(max(p.width(n["label"], "heading", nf) for n in nodes) + 2 * max(p.sp(13), 9), 56.0)
    out_n, in_n, hop_n = {}, {}, {}
    for k, u, v in back:
        side, direct_out, direct_in = routes[k]
        if not direct_out:
            out_n[layer[u]] = out_n.get(layer[u], 0) + 1
        if not direct_in:
            in_n[layer[v]] = in_n.get(layer[v], 0) + 1
    for chain in chains.values():
        for a in chain[:-1]:
            hop_n[layer[a]] = hop_n.get(layer[a], 0) + 1
    rm = 12 + LP * (out_n[L - 1] - 1) + 4 if out_n.get(L - 1) else 0.0
    lm = 15 + LP * (in_n[0] - 1) + 4 if in_n.get(0) else 0.0
    need = [26 + LP * max(0, hop_n.get(g, 0) + out_n.get(g, 0) + in_n.get(g + 1, 0) - 1) for g in range(L - 1)]
    gap = 0.0
    if L > 1:
        gap = min((width - lm - rm - L * bw) / (L - 1), max(p.sp(96), max(need)))
        if gap < max(need):
            gap = max(need)
            bw = max((width - lm - rm - (L - 1) * gap) / L, 20.0)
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
            lane_out[k] = q(cx(u) + bw / 2 + 12 + j * LP)
        if not direct_in:
            j = used_in.get(layer[v], 0)
            used_in[layer[v]] = j + 1
            lane_in[k] = q(cx(v) - bw / 2 - 15 - j * LP)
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

    # 9. Forward connectors: straight when both ends are level, else one vertical lane between
    #    the two layers. Every lane order is tried and the first one with no conflict is kept.
    gaps = {}
    for k, chain in chains.items():
        for i, (a, b) in enumerate(zip(chain, chain[1:])):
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

        orders = list(itertools.islice(itertools.permutations(range(len(zs))), 720))
        if p.v["lanes"]:
            orders.reverse()
        best = None
        for order in orders:
            cand = paths(order)
            bad = _lane_conflicts(list(cand.values()))
            if best is None or bad < best[0]:
                best = (bad, cand)
            if bad == 0:
                break
        hop_pts.update(best[1])

    # 10. Elements.
    els = []
    tints = pal["tints"]
    num = {i: k + 1 for k, i in enumerate(ids)}
    for n in nodes:
        r = pos[n["id"]]
        bid = f"{cid}.n{num[n['id']]}"
        fill = tints[0] if n.get("emphasis") else tints[1]
        els.append({"id": bid, "cls": "box", "kind": "node", "card": cid, "rect": list(r), "radius": 6,
                    "fill": fill, "border": pal["ink"], "border_w": 2})
        els.append(p.text(f"{cid}.lb{num[n['id']]}", "node-label", n["label"], (r[0] + r[2]) / 2, r[1], r[3] - r[1],
                          "heading", nf, pal["ink"], fill, bid, cid, "m"))

    def arrow(k, u, v, pts):
        return {"id": f"{cid}.e{k + 1}", "cls": "arrow", "card": cid, "src": f"{cid}.n{num[u]}", "dst": f"{cid}.n{num[v]}",
                "points": tidy(pts), "width": AW, "head": [HL, HH], "fill": pal["accent"], "bg": pal["card"]}

    for k, u, v in fwd:
        chain = chains[k]
        pts = []
        for i, b in enumerate(chain[1:]):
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


# ---------------------------------------------------------------------------------------------
# The other card bodies
# ---------------------------------------------------------------------------------------------

def steps(p, cid, card, width):
    pal = p.pal
    fs = p.fs(14)
    rh = max(fs * 1.35, 26.0)
    gap = max(p.sp(7), 6.0)
    bsz = 26.0
    els, y = [], 0.0
    for i, s in enumerate(card["steps"], 1):
        by = y + (rh - bsz) / 2
        bid = f"{cid}.b{i}"
        els.append({"id": bid, "cls": "box", "kind": "badge", "card": cid, "rect": [0, by, bsz, by + bsz], "radius": bsz / 2,
                    "fill": pal["tints"][0], "border": pal["ink"], "border_w": 2})
        els.append(p.text(f"{cid}.k{i}", "step-number", str(i), bsz / 2, by, bsz, "heading", p.fs(12.5), pal["ink"],
                          pal["tints"][0], bid, cid, "m"))
        els.append(p.text(f"{cid}.s{i}", "step", s, bsz + 10, y, rh, "body", fs, pal["ink"], pal["card"], cid, cid))
        y += rh + gap
    return els, y - gap


def stat(p, cid, card, width):
    pal = p.pal
    vs = p.fs(44)
    vh = vs * 1.1
    vw = p.width(card["value"], "heading", vs)
    ls = p.fs(15)
    ll = ls * 1.3
    lines = p.wrap(card["label"], "body", ls, width - vw - 18, max_lines=3)
    h = max(vh, len(lines) * ll)
    els = [p.text(f"{cid}.v", "stat-value", card["value"], 0, (h - vh) / 2, vh, "heading", vs, pal["accent"], pal["card"], cid, cid)]
    y = (h - len(lines) * ll) / 2
    for i, s in enumerate(lines, 1):
        els.append(p.text(f"{cid}.vl{i}", "stat-label", s, vw + 18, y, ll, "body", ls, pal["ink"], pal["card"], cid, cid))
        y += ll
    return els, h


def compare(p, cid, card, width):
    pal = p.pal
    g = 12.0
    pw = (width - g) / 2
    hs, bs = p.fs(13.5), p.fs(13)
    hl, bl = hs * 1.5, bs * 1.38
    pad = max(p.sp(9), 7.0)
    rows = max(len(card["left"]["items"]), len(card["right"]["items"]))
    h = 2 * pad + hl + rows * bl
    els = []
    for j, side in enumerate(("left", "right")):
        x = j * (pw + g)
        fill = pal["tints"][1 + j]
        bid = f"{cid}.p{j + 1}"
        els.append({"id": bid, "cls": "box", "kind": "panel", "card": cid, "rect": [x, 0, x + pw, h], "radius": 6,
                    "fill": fill, "border": pal["ink"], "border_w": 2})
        els.append(p.text(f"{bid}.h", "panel-label", card[side]["label"], x + 12, pad, hl, "heading", hs, pal["ink"], fill, bid, cid))
        y = pad + hl
        for i, s in enumerate(card[side]["items"], 1):
            els.append(p.text(f"{bid}.i{i}", "panel-item", s, x + 12, y, bl, "body", bs, pal["ink"], fill, bid, cid))
            y += bl
    return els, h


BODIES = {"flow": flow, "steps": steps, "stat": stat, "compare": compare}


def card_elements(p, cid, num, card, bw):
    """Lay out one card at (0, 0), `bw` wide. Returns (elements, natural height)."""
    pal = p.pal
    pad = max(p.sp(18), 12.0)
    inner = bw - 2 * pad
    g = max(p.sp(8), 5.0)
    y = max(p.sp(12), 8.0)
    ts = p.fs(21)
    th = ts * 1.3
    els = [dict(p.text(f"{cid}.title", "card-title", card["title"], pad, y, th, "heading", ts, pal["ink"], pal["card"], cid, cid), zone="head"),
           dict(p.text(f"{cid}.num", "card-number", f"{num:02d}", bw - pad, y, th, "heading", 20, pal["accent"], pal["card"], cid, cid, "r"), zone="head")]
    y += th + g
    if card["type"] in BODIES:
        body, hb = BODIES[card["type"]](p, cid, card, inner)
        for e in body:
            e["zone"] = "body"
            els.append(shift(e, q(pad), q(y)))
        y += hb + g
    ds = p.fs(15)
    dl = ds * 1.3
    for i, s in enumerate(p.wrap(card["text"], "body", ds, inner, max_lines=8 if card["type"] == "text" else 3), 1):
        els.append(dict(p.text(f"{cid}.d{i}", "description", s, pad, y, dl, "body", ds, pal["muted"], pal["card"], cid, cid), zone="tail"))
        y += dl
    if card.get("example"):
        y += g
        es = p.fs(13)
        el = es * 1.32
        spx, spy = 10.0, max(p.sp(6), 4.0)
        sx0, sx1 = pad - 6, bw - pad + 6
        lw = p.width("Example:", "heading", es) + p.width(" ", "body", es) + 1
        lines = p.wrap(card["example"], "body", es, sx1 - sx0 - 2 * spx, first_indent=lw, max_lines=2)
        hs = len(lines) * el + 2 * spy
        sid = f"{cid}.x"
        tint = pal["tints"][2]
        els.append({"id": sid, "cls": "box", "kind": "strip", "card": cid, "rect": [sx0, y, sx1, y + hs], "radius": 7,
                    "fill": tint, "border": None, "border_w": 0, "zone": "tail"})
        els.append(dict(p.text(f"{cid}.xl", "example-label", "Example:", sx0 + spx, y + spy, el, "heading", es, pal["ink"], tint, sid, cid), zone="tail"))
        for i, s in enumerate(lines, 1):
            x = sx0 + spx + (lw if i == 1 else 0)
            els.append(dict(p.text(f"{cid}.x{i}", "example", s, x, y + spy + (i - 1) * el, el, "body", es, pal["ink"], tint, sid, cid), zone="tail"))
        y += hs
    return els, y + max(p.sp(12), 8.0)


def build(content, settings, attempt):
    """Place every element of the page for one attempt. Returns the scene."""
    p = Page(content, settings, attempt)
    pal = p.pal
    M, G, SH = 36.0, 22.0, 6.0
    band_top = H - FOOTER_BAND
    els = []
    y = 24.0
    ts = p.fs(46)
    tl = ts * 1.17
    for i, line in enumerate(content["title"][:2], 1):
        els.append(p.text(f"title.{i}", "title", line, W / 2, y, tl, "heading", ts, pal["accent"] if i == 2 else pal["ink"], pal["bg"], "page", None, "m"))
        y += tl
    if content.get("subtitle"):
        y += p.sp(4)
        ss = p.fs(18)
        els.append(p.text("subtitle", "subtitle", content["subtitle"], W / 2, y, ss * 1.4, "body", ss, pal["muted"], pal["bg"], "page", None, "m"))
        y += ss * 1.4
    y += max(p.sp(14), 8.0)
    sections = content["sections"]
    n = len(sections)
    colw = (W - 2 * M - (n - 1) * G) / n
    bw = colw - SH
    if any(s.get("label") for s in sections):
        ph = max(p.sp(38), 30.0)
        for i, s in enumerate(sections, 1):
            if not s.get("label"):
                continue
            x = M + (i - 1) * (colw + G)
            pid = f"s{i}.pill"
            tint = pal["tints"][i % 3]
            els.append({"id": pid, "cls": "box", "kind": "pill", "card": None, "rect": [x, y, x + bw, y + ph], "radius": 9,
                        "fill": tint, "border": pal["ink"], "border_w": 2.5})
            els.append(p.text(f"s{i}.label", "section-label", s["label"], x + 16, y, ph, "heading", p.fs(20), pal["ink"], tint, pid, None))
            if s.get("tag"):
                els.append(p.text(f"s{i}.tag", "section-tag", s["tag"], x + bw - 16, y, ph, "heading", p.fs(13.5), pal["ink"], tint, pid, None, "r"))
        y += ph + max(p.sp(12), 8.0)
    top = y
    div_y = band_top - 14
    bottom = div_y - max(p.sp(12), 8.0)
    gapc = max(p.sp(14), 9.0)
    num = 0
    for i, s in enumerate(sections):
        x = q(M + i * (colw + G))
        plans = []
        for card in s["cards"]:
            num += 1
            plans.append((f"c{num}",) + card_elements(p, f"c{num}", num, card, bw))
        k = len(plans)
        spare = max(0.0, (bottom - top - k * SH - (k - 1) * gapc - sum(pl[2] for pl in plans)) / k)
        yy = top
        for cid, cels, nat in plans:
            extra = min(spare, 0.6 * nat)
            h = nat + extra
            y0 = q(yy)
            els.append({"id": f"{cid}.shadow", "cls": "shadow", "kind": "shadow", "card": cid,
                        "rect": [x + SH, y0 + SH, x + bw + SH, y0 + h + SH], "radius": 14, "fill": pal["ink"], "border": None, "border_w": 0})
            els.append({"id": cid, "cls": "card", "kind": "card", "card": cid, "rect": [x, y0, x + bw, y0 + h], "radius": 14,
                        "fill": pal["card"], "border": pal["ink"], "border_w": 3})
            # Spare height goes around the body. A card with no body keeps its text in the middle.
            has_body = any(e.get("zone") == "body" for e in cels)
            for e in cels:
                zone = e.get("zone")
                down = extra / 2 if zone == "body" or (zone == "tail" and not has_body) else extra if zone == "tail" else 0
                els.append(shift(e, x, y0 + q(down)))
            yy += h + SH + gapc
    els.append({"id": "divider", "cls": "box", "kind": "divider", "card": None, "rect": [M, div_y, W - M, div_y + 2], "radius": 0,
                "fill": pal["muted"], "border": None, "border_w": 0})
    els.append(p.text("footer", "footer", settings["footer"], W / 2, band_top, FOOTER_BAND, "body", 20, pal["ink"], pal["bg"], "footer", None, "m"))
    for e in els:
        p.finish(e)
    used = sorted({p.pair[r]["file"] for r in ("heading", "body")})
    return {"canvas": [W, H], "footer_band": [0, band_top, W, H], "footer": settings["footer"], "palette": p.palette,
            "colors": pal, "font": p.font_pair,
            "fonts": [{"file": f, "sha256": sha256(os.path.join(SKILL, "fonts", f))} for f in used],
            "attempt": attempt, "max_attempts": MAX_ATTEMPTS, "variant": p.v["name"], "earlier_attempts": [], "elements": els}


# ---------------------------------------------------------------------------------------------
# Rendering: the picture, and one mask per element drawn by the same calls
# ---------------------------------------------------------------------------------------------

def _p(v):
    return int(round(v * S))


def paint(d, el, ox, oy, mask):
    """Draw one element at 3x. With mask=True the same shape is drawn in white for its mask."""
    cls = el["cls"]
    if cls in ("card", "shadow", "box"):
        x0, y0, x1, y1 = (_p(v) for v in el["rect"])
        box = [x0 - ox, y0 - oy, x1 - ox - 1, y1 - oy - 1]
        if box[2] < box[0] or box[3] < box[1]:
            return
        r = _p(el.get("radius", 0))
        if mask:
            d.rounded_rectangle(box, radius=r, fill=255)
        else:
            d.rounded_rectangle(box, radius=r, fill=rgb(el["fill"]), outline=rgb(el["border"]) if el.get("border") else None,
                                width=_p(el.get("border_w", 0)))
    elif cls == "text":
        d.text((_p(el["x"]) - ox, _p(el["y"]) - oy), el["text"], font=font(el["font"], el["size"]),
               fill=255 if mask else rgb(el["fill"]), anchor="ls")
    elif cls == "arrow":
        fill = 255 if mask else rgb(el["fill"])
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


def render(scene, frames=False):
    """Return (picture, masks, frames). masks is a list of (element, x, y, L image or None)."""
    els = scene["elements"]
    img = Image.new("RGB", (W * S, H * S), rgb(scene["colors"]["bg"]))
    d = ImageDraw.Draw(img)
    shots = []
    for e in els:
        if e["card"] is None:
            paint(d, e, 0, 0, False)
    cards = [e["id"] for e in els if e["cls"] == "card"]
    if frames:
        shots.append(img.reduce(S))
    for cid in cards:
        for e in els:
            if e["card"] == cid:
                paint(d, e, 0, 0, False)
        if frames:
            shots.append(img.reduce(S))
    masks = []
    for e in els:
        b = _bbox(e)
        x0, y0, x1, y1 = math.floor(b[0]), math.floor(b[1]), math.ceil(b[2]), math.ceil(b[3])
        m = Image.new("L", (max(1, x1 - x0) * S, max(1, y1 - y0) * S), 0)
        paint(ImageDraw.Draw(m), e, x0 * S, y0 * S, True)
        m = m.reduce(S)
        bb = m.getbbox()
        masks.append((e, x0 + bb[0], y0 + bb[1], m.crop(bb)) if bb else (e, x0, y0, None))
    return img.reduce(S), masks, shots


def _geometry(scene, content_sha):
    def r2(v):
        return round(v, 2)

    out = {k: scene[k] for k in ("canvas", "footer_band", "footer", "palette", "colors", "font", "fonts", "attempt",
                                 "max_attempts", "variant", "earlier_attempts")}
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


def _atlas(masks):
    """Pack every mask into one image. The index travels in the PNG text chunk `index`."""
    items = sorted(range(len(masks)), key=lambda i: -(masks[i][3].size[1] if masks[i][3] else 0))
    AWIDTH = 2048
    x = y = row = 0
    place = {}
    for i in items:
        m = masks[i][3]
        if m is None:
            continue
        w, h = m.size
        if x + w > AWIDTH:
            x, y, row = 0, y + row, 0
        place[i] = (x, y)
        x += w
        row = max(row, h)
    atlas = Image.new("L", (AWIDTH, max(1, y + row)), 0)
    index = []
    for i, (e, mx, my, m) in enumerate(masks):
        entry = {"id": e["id"], "cls": e["cls"], "kind": e.get("kind", e["cls"]), "card": e["card"], "at": [mx, my], "atlas": None}
        for key in ("container", "src", "dst", "size"):
            if key in e:
                entry[key] = round(e[key], 2) if key == "size" else e[key]
        if m is not None:
            atlas.paste(m, place[i])
            entry["atlas"] = [place[i][0], place[i][1], m.size[0], m.size[1]]
        index.append(entry)
    return atlas, index


def write(scene, folder, content_sha=None, gif=False):
    """Write infographic.png, geometry.json and masks.png for one scene."""
    if content_sha is None:
        content_sha = sha256(os.path.join(folder, "content.json"))
    img, masks, shots = render(scene, frames=gif)
    img.save(os.path.join(folder, "infographic.png"))
    with open(os.path.join(folder, "geometry.json"), "w", encoding="utf-8") as f:
        json.dump(_geometry(scene, content_sha), f, indent=1)
        f.write("\n")
    atlas, index = _atlas(masks)
    info = PngImagePlugin.PngInfo()
    info.add_text("index", json.dumps(index))
    atlas.save(os.path.join(folder, "masks.png"), pnginfo=info)
    if gif:
        shots[0].save(os.path.join(folder, "infographic.gif"), save_all=True, append_images=shots[1:],
                      duration=[700] * (len(shots) - 1) + [3000], loop=0)
    return img


def outline(content):
    lines = [" / ".join(content["title"]), "  " + content.get("subtitle", "")]
    n = 0
    for sec in content["sections"]:
        lines.append(f"  {sec.get('label', '')}  {sec.get('tag', '')}".rstrip())
        for card in sec["cards"]:
            n += 1
            lines.append(f"    {n:02d} {card['title']} ({card['type']})")
    return lines


def run(folder, gif=False, settings=None, say=print):
    """The redraw loop. Returns the exit code."""
    import check
    settings = settings or load_settings()
    path = os.path.join(folder, "content.json")
    try:
        content = load_json(path)
    except (OSError, ValueError) as err:
        say(f"draw: cannot read {path}: {err}")
        return 2
    errs = validate(content, settings)
    if errs:
        for e in errs:
            say(f"draw: {e}")
        return 2
    for line in outline(content):
        say(line)
    for name in ("infographic.png", "infographic.FAILED.png", "infographic.gif"):
        if os.path.exists(os.path.join(folder, name)):
            os.remove(os.path.join(folder, name))
    content_sha = sha256(path)
    earlier, report = [], None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        scene = build(content, settings, attempt)
        scene["earlier_attempts"] = earlier
        write(scene, folder, content_sha, gif=gif)
        report = check.check_folder(folder, settings=settings)
        found = report["findings"]
        rules = sorted({f["rule"] for f in found})
        say(f"attempt {attempt} of {MAX_ATTEMPTS} ({scene['variant']}): {len(found)} finding(s)" + (f", rules {rules}" if rules else ""))
        if not found or not any(f["rule"] in LAYOUT_RULES for f in found):
            break
        earlier = earlier + [{"attempt": attempt, "variant": scene["variant"], "findings": len(found), "rules": rules}]
    if report["findings"]:
        os.replace(os.path.join(folder, "infographic.png"), os.path.join(folder, "infographic.FAILED.png"))
        if os.path.exists(os.path.join(folder, "infographic.gif")):
            os.remove(os.path.join(folder, "infographic.gif"))
        report["picture"] = "infographic.FAILED.png"
        check.write_report(folder, report)
        for line in check.lines(report):
            say(line)
        say(f"draw: FAILED, the picture is {os.path.join(folder, 'infographic.FAILED.png')}")
        return 1
    say(f"draw: clean on attempt {report['attempt']} of {MAX_ATTEMPTS}, {os.path.join(folder, 'infographic.png')}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Draw one infographic from FOLDER/content.json and check it.")
    ap.add_argument("folder", help="the output folder, or the path of its content.json")
    ap.add_argument("--gif", action="store_true", help="also write infographic.gif, which reveals the cards one at a time")
    args = ap.parse_args(argv)
    folder = os.path.expanduser(args.folder)
    if os.path.isfile(folder):
        folder = os.path.dirname(os.path.abspath(folder))
    return run(folder, gif=args.gif)


if __name__ == "__main__":
    sys.exit(main())
