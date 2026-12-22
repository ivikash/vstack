#!/usr/bin/env python3
"""Check the LinkedIn post and the X post of one output folder. Model-free.

  python3 check_post.py <output folder>

Reads content.json and sources.json (the contract shared with create-infographic), linkedin.src.md,
linkedin.txt and x.txt. Writes post-report.json into the same folder: one entry per rule with pass or
fail, the measured value and the text at fault. Prints one line per rule.

A verdict in sources.json vouches for a text. Rules 9 to 11 hold the folder to the read stamp that
stamp_read.py wrote at the end of the second reader's read: rule 9 the digest of the two posts, rule 10 the
digest of content.json, rule 11 that the stamp is there at all. A text changed after the read fails.

Exit 0 when every rule passes, 1 on any finding, 2 when a file is missing or cannot be read.

The twelve rules and the decisions behind them are listed in RULES at the foot of this file. The
style rules of rule 8 are run by the repository's scripts/style-check.py with post-rules.json. That
script is found from this file's real path, since the skill is reached through a symlink.
"""
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
from format_post import bold, format_source, unbold  # noqa: E402
from stamp_read import StampError, content_sha256, posts_sha256  # noqa: E402

POST_RULES = HERE.parent / "post-rules.json"
STYLE_CHECK = HERE.parent.parent.parent / "scripts" / "style-check.py"

OPENING_MAX = 140
LINKEDIN_MAX = 2200
STYLED_SHARE_MAX = 0.10
LINKEDIN_TAGS_MAX = 3
X_MAX = 280
X_LINK_WEIGHT = 23
X_TAGS_MAX = 1
VERDICTS = ("correct", "wrong", "cannot tell")

HASHTAG = re.compile(r"(?<!\w)#\w+")
EXAMPLE_LINE = re.compile(r"\s*Example:")
EXAMPLE_WORD = re.compile(r"\bexamples?\b", re.I)
PER_ITEM_WORD = re.compile(r"\b(each|every|per)\b", re.I)
PRACTICAL = re.compile(r"\b(practical|hands-on|how to|you can (use|apply|try|run|build))\b", re.I)
# a numbered part of a thread at the start or the end of a line (1/, 2/5, (3/5)), or the thread emoji
THREAD = re.compile(r"^\s*\(?\d{1,2}/(\d{1,2})?\)?(\s|$)|(^|\s)\(?\d{1,2}/(\d{1,2})?\)?\s*$|\U0001F9F5")
# words that point the reader at a picture: "in one picture", "see the image", "the infographic below"
PICTURE_FILE = "infographic.png"
PICTURE_NOUN = r"(?:picture|image|infographic|graphic)"
PICTURE = re.compile(rf"\b(?:in|see)\s+(?:the|this|one)\s+{PICTURE_NOUN}\b"
                     rf"|\b(?:the|this)\s+{PICTURE_NOUN}\s+(?:shows|lists|maps|explains)\b"
                     rf"|\b{PICTURE_NOUN}\s+(?:below|above|attached)\b|\battached\s+{PICTURE_NOUN}\b", re.I)
DESCRIPTION = " (description)"  # the id of a row for a card's text is the card's title plus this
# the finding for a read stamp that is missing or is not the digest of the files as they are now
STALE = "the text changed after the second reader read it, it needs a new read"

# letter-like styled forms outside the Mathematical Alphanumeric Symbols block (first, last code point)
STYLED_RANGES = (
    (0x1D400, 0x1D7FF),  # mathematical bold, italic, script, fraktur, double-struck, sans-serif, monospace
    (0xFF10, 0xFF19), (0xFF21, 0xFF3A), (0xFF41, 0xFF5A),  # fullwidth digits and letters
    (0x24B6, 0x24E9),  # circled letters
    (0x1F130, 0x1F149), (0x1F150, 0x1F169), (0x1F170, 0x1F189),  # squared, negative circled, negative squared letters
    (0x1F1E6, 0x1F1FF),  # regional indicator letters, two of them draw a flag
)


class InputError(Exception):
    """A file of the output folder is missing or does not have the shape of the shared contract."""


# ---- text measures ------------------------------------------------------------------------------

def is_styled(ch):
    """A letter-like styled form: a mathematical alphanumeric symbol, a fullwidth, circled or squared letter,
    a regional indicator letter, or a letter of the Letterlike Symbols block that only changes the font of a
    plain one (the italic h, the script B). Circled digits are not counted, they number a list."""
    o = ord(ch)
    if any(first <= o <= last for first, last in STYLED_RANGES):
        return True
    return 0x2100 <= o <= 0x214F and unicodedata.decomposition(ch).startswith("<font>")


def styled_count(text):
    return sum(1 for ch in text if is_styled(ch))


def linkedin_length(text):
    """Length as the network counts it: UTF-16 units, so a styled letter counts as two."""
    return len(text.encode("utf-16-le")) // 2


def x_weight(text):
    """Weighted length as the network counts it: a link is 23, a character outside the light ranges is 2."""
    text = re.sub(r"https?://\S+", "\0" * X_LINK_WEIGHT, text)
    weight = 0
    for ch in text:
        o = ord(ch)
        light = ch == "\0" or o <= 4351 or 8192 <= o <= 8205 or 8208 <= o <= 8223 or 8242 <= o <= 8247
        weight += 1 if light else 2
    return weight


def plain(text):
    """Text for a comparison of names: plain letters and single spaces."""
    return " ".join(unbold(text).split())


def norm(text):
    """Text for a comparison of sentences: plain letters, single spaces, no final full stop."""
    text = plain(text)
    return text[:-1] if text.endswith(".") else text


def same_text(a, b):
    """Two texts are one claim when only letter case and a final full stop differ."""
    return norm(str(a)).casefold() == norm(str(b)).casefold()


def is_tag_line(line):
    words = line.split()
    return bool(words) and all(HASHTAG.fullmatch(w) for w in words)


# ---- reading the folder -------------------------------------------------------------------------

def read_text(folder, name):
    path = folder / name
    if not path.is_file():
        raise InputError(f"{path} not found")
    return path.read_text(encoding="utf-8")


def read_json(folder, name):
    try:
        return json.loads(read_text(folder, name))
    except json.JSONDecodeError as e:
        raise InputError(f"{folder / name} is not JSON: {e}")


def load(folder):
    """Everything the rules read, as one dict. Raises InputError on a missing or misshapen file."""
    content = read_json(folder, "content.json")
    sources = read_json(folder, "sources.json")
    if not isinstance(content, dict) or not isinstance(content.get("sections"), list):
        raise InputError("content.json has no list `sections`")
    if not isinstance(content.get("examples"), bool):
        raise InputError("content.json `examples` must be true or false")
    if not isinstance(content.get("takeaway"), str) or not content["takeaway"].strip():
        raise InputError("content.json has no `takeaway` sentence")
    cards = []
    for section in content["sections"]:
        for card in (section.get("cards") if isinstance(section, dict) else None) or []:
            if not isinstance(card, dict) or not str(card.get("title", "")).strip():
                raise InputError("content.json holds a card with no `title`")
            cards.append(card)
    if not cards:
        raise InputError("content.json holds no card")
    rows = sources.get("rows") if isinstance(sources, dict) else None
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise InputError("sources.json has no list `rows` of objects")
    source = read_text(folder, "linkedin.src.md")
    post = read_text(folder, "linkedin.txt").rstrip("\n")
    x_post = read_text(folder, "x.txt").rstrip("\n")
    try:
        now = {"content_sha256": content_sha256(content), "posts_sha256": posts_sha256(folder)}
    except StampError as e:
        raise InputError(str(e))
    ctx = {"folder": folder, "content": content, "cards": cards, "examples": content["examples"], "rows": rows,
           "source": source, "post": post, "x": x_post, "lines": post.split("\n"),
           "read": sources.get("read"), "now": now}
    ctx.update(parse_linkedin(ctx["lines"]))
    return ctx


def parse_linkedin(lines):
    """Split the post after its first three lines into paragraphs. A paragraph whose first line carries a
    styled letter is the block of one item. The tail is every line after the last block."""
    paragraphs, current = [], []
    for line in lines[3:]:
        if line.strip():
            current.append(line)
        elif current:
            paragraphs.append(current)
            current = []
    if current:
        paragraphs.append(current)
    blocks = [p for p in paragraphs if styled_count(p[0])]
    last = max((i for i, p in enumerate(paragraphs) if styled_count(p[0])), default=-1)
    tail = [line for p in paragraphs[last + 1:] for line in p]
    plain_tail = [line for line in tail if not is_tag_line(line)]
    questions = [line for line in plain_tail if line.rstrip().endswith("?")]
    if questions:
        cut = max(i for i, line in enumerate(plain_tail) if line.rstrip().endswith("?"))
        closing_rule, after = plain_tail[:cut], plain_tail[cut + 1:]
        closing_rule = [line for line in closing_rule if not line.rstrip().endswith("?")]
    else:
        closing_rule, after = plain_tail, []
    return {"opening": lines[:3], "blocks": blocks, "questions": questions,
            "closing_rule": " ".join(l.strip() for l in closing_rule), "after_question": after}


def rows_for(ctx, row_id):
    return [r for r in ctx["rows"] if r.get("id") == row_id]


def is_one_link(url):
    """A sources url is exactly one link. After stripping it matches ^https?://\\S+$ without regard to
    letter case, and it holds no second http:// or https:// after position 0, unless that second one comes
    after a `?` (a link in a query string) or follows `/web/` (an archive link)."""
    url = str(url).strip()
    if not re.match(r"^https?://\S+$", url, re.I):
        return False
    for second in re.finditer(r"https?://", url, re.I):
        before = url[:second.start()]
        if second.start() > 0 and "?" not in before and "/web/" not in before:
            return False
    return True


def row_faults(row, what):
    """What a sources row lacks: exactly one link, the supporting sentence, a verdict of correct."""
    faults = []
    url = str(row.get("url", "")).strip()
    if not url:
        faults.append(f"{what}: the sources row has no url")
    elif not is_one_link(url):
        faults.append(f"{what}: the url is not exactly one http or https link: {url!r}")
    if not str(row.get("quote", "")).strip():
        faults.append(f"{what}: the sources row has no quote")
    if row.get("verdict") != "correct":
        faults.append(f"{what}: the verdict is {row.get('verdict')!r}, it must be 'correct'")
    return faults


def stale_row(row, what, text):
    """The one finding for a row whose claim is not the text as it reads now."""
    return (f"{what} changed after it was read and needs a new read: the sources row vouches for "
            f"{row.get('claim')!r}, it now reads {text!r}")


def stale_faults(row, what, text):
    """A row vouches for the text the reader read. When the text now differs from the row's claim (letter
    case and a final full stop apart), the verdict belongs to another text and the row needs a new read."""
    return [] if same_text(row.get("claim", ""), text) else [stale_row(row, what, text)]


def stamp_faults(ctx, key, files):
    """The read stamp of sources.json (written by stamp_read.py at the end of a read) against the files as
    they are now. A missing digest and one that differs are the same finding: no reader read this text."""
    read = ctx["read"] if isinstance(ctx["read"], dict) else {}
    stamped = read.get(key)
    if isinstance(stamped, str) and stamped == ctx["now"][key]:
        return []
    if isinstance(stamped, str) and stamped.strip():
        why = f"read.{key} of sources.json is not the digest of {files} as it reads now"
    else:
        why = f"sources.json holds no read.{key} for {files}"
    return [f"{STALE}: {why}"]


def line1_fault(line):
    """The one test on line 1 of the LinkedIn post (D13): it ends with a question mark. None when it holds."""
    if line.rstrip().endswith("?"):
        return None
    return f"line 1 does not end with a question mark: {line!r}"


# ---- the rules: each returns (measured value, list of texts at fault) ------------------------------

def rule_opening_order(ctx):
    """1. Line 1 is a question, line 2 is the takeaway, line 3 says the content is practical (D13, D23)."""
    faults, opening = [], ctx["opening"]
    if len(opening) < 3 or not all(l.strip() for l in opening):
        return "fewer than three opening lines", [f"the post opens with {opening!r}, it needs three lines of text"]
    if line1_fault(opening[0]):
        faults.append(line1_fault(opening[0]))
    takeaway = ctx["content"]["takeaway"]
    if norm(opening[1]) != norm(takeaway):
        faults.append(f"line 2 is {opening[1]!r}, the takeaway of content.json is {takeaway!r}")
    promise = bool(EXAMPLE_WORD.search(opening[2]))
    if ctx["examples"]:
        if not (promise and PER_ITEM_WORD.search(opening[2])):
            faults.append(f"line 3 does not promise an example for each item: {opening[2]!r}")
    else:
        if promise:
            faults.append(f"content.json has examples off and line 3 promises examples: {opening[2]!r}")
        if not PRACTICAL.search(opening[2]):
            faults.append(f"line 3 does not say the content is practical: {opening[2]!r}")
    return f"examples {'on' if ctx['examples'] else 'off'}, line 3 {opening[2]!r}", faults


def rule_opening_length(ctx):
    """2. The first three lines total at most 140 characters, newlines included (D13)."""
    text = "\n".join(ctx["opening"])
    n = linkedin_length(text)
    return f"{n} of {OPENING_MAX} characters", ([text] if n > OPENING_MAX else [])


def rule_post_length(ctx):
    """3. At most 2,200 characters in UTF-16 units, so a bold letter counts as two (D13)."""
    n = linkedin_length(ctx["post"])
    twice = sum(1 for ch in ctx["post"] if ord(ch) > 0xFFFF)
    measured = f"{n} of {LINKEDIN_MAX:,} characters ({twice} characters counted as two)"
    return measured, ([f"the post is {n - LINKEDIN_MAX} characters over"] if n > LINKEDIN_MAX else [])


def rule_blocks(ctx):
    """4. One block per card in the order of content.json, the title in Unicode bold, and with examples
    on one `Example:` line that equals the card's example (D13, D16, D23)."""
    faults = []
    cards = {c["title"].strip(): c for c in ctx["cards"]}
    want = list(cards)
    have = [plain(b[0]) for b in ctx["blocks"]]
    for title in want:
        if title not in have:
            faults.append(f"no block for the card {title!r}")
        elif have.count(title) > 1:
            faults.append(f"the card {title!r} has {have.count(title)} blocks")
    for title in have:
        if title not in cards:
            faults.append(f"the block {title!r} is not a card of content.json")
    if sorted(have) == sorted(want) and have != want:
        faults.append(f"the blocks run {have}, content.json runs {want}")
    in_blocks = 0
    for block in ctx["blocks"]:
        title = plain(block[0])
        card = cards.get(title)
        if card is None:
            continue
        if block[0].strip() != bold(title):
            faults.append(f"the title line {block[0]!r} is not {title!r} in Unicode bold")
        example_lines = [l for l in block[1:] if EXAMPLE_LINE.match(unbold(l))]
        in_blocks += len(example_lines)
        if len(block) - 1 - len(example_lines) < 1:
            faults.append(f"the block {title!r} has no line that says what the item is")
        if not ctx["examples"]:
            continue
        if len(example_lines) != 1:
            faults.append(f"the block {title!r} has {len(example_lines)} `Example:` lines, it needs one")
            continue
        if not str(card.get("example", "")).strip():
            faults.append(f"the card {title!r} has no `example` in content.json")
        elif norm(unbold(example_lines[0]).split("Example:", 1)[1]) != norm(card["example"]):
            faults.append(f"{title!r}: the post says {example_lines[0]!r}, content.json says {card['example']!r}")
    all_examples = [l for l in ctx["lines"] if EXAMPLE_LINE.match(unbold(l))]
    if ctx["examples"] and len(all_examples) != in_blocks:
        faults.append(f"{len(all_examples) - in_blocks} `Example:` line(s) stand outside an item's block")
    if not ctx["examples"]:
        faults.extend(f"content.json has examples off and the post carries {l!r}" for l in all_examples)
    return f"{len(have)} block(s) for {len(want)} card(s), {len(all_examples)} `Example:` line(s)", faults


def rule_closing(ctx):
    """5. One closing question and at most 3 hashtags (D13)."""
    faults = []
    tags = HASHTAG.findall(ctx["post"])
    if len(ctx["questions"]) != 1:
        faults.append(f"{len(ctx['questions'])} closing questions after the last item, it needs one: {ctx['questions']!r}")
    if ctx["after_question"]:
        faults.append(f"text follows the closing question: {ctx['after_question']!r}")
    if len(tags) > LINKEDIN_TAGS_MAX:
        faults.append(f"{len(tags)} hashtags: {' '.join(tags)}")
    return f"{len(ctx['questions'])} closing question(s), {len(tags)} hashtag(s)", faults


def rule_styled_letters(ctx):
    """6. No styled letter in the first three lines or in the takeaway, at most 10% of the post styled,
    only card titles styled (D14)."""
    faults = []
    post = ctx["post"]
    for i, line in enumerate(ctx["opening"], start=1):
        if styled_count(line):
            faults.append(f"line {i} carries a styled letter: {line!r}")
    takeaway = ctx["content"]["takeaway"]
    if styled_count(takeaway):
        faults.append(f"the takeaway of content.json carries a styled letter: {takeaway!r}")
    titles = {bold(c["title"].strip()) for c in ctx["cards"]}
    for line in ctx["lines"][3:]:
        if not styled_count(line):
            continue
        if norm(takeaway) in norm(line):
            faults.append(f"the takeaway carries a styled letter: {line!r}")
        elif line.strip() not in titles:
            faults.append(f"styled letters outside a card title: {line!r}")
    n, total = styled_count(post), max(len(post), 1)
    if n / total > STYLED_SHARE_MAX:
        faults.append(f"{100 * n / total:.1f}% of the post is styled, the cap is {100 * STYLED_SHARE_MAX:.0f}%")
    return f"{n} of {total} characters styled, {100 * n / total:.1f}%", faults


def rule_x_post(ctx):
    """7. One X post of at most 280 weighted characters, no styled letter, at most 1 hashtag (D15). With
    examples off it promises no example, as line 3 of the LinkedIn post (D23)."""
    faults, x_post = [], ctx["x"]
    weight = x_weight(x_post)
    tags = HASHTAG.findall(x_post)
    if not x_post.strip():
        faults.append("x.txt is empty")
    if weight > X_MAX:
        faults.append(f"the post is {weight - X_MAX} weighted characters over")
    for line in x_post.split("\n"):
        if styled_count(line):
            faults.append(f"styled letters in the X post: {line!r}")
        if THREAD.search(line):
            faults.append(f"a thread marker, the X post is one post: {line!r}")
        if not ctx["examples"] and EXAMPLE_WORD.search(line):
            faults.append(f"content.json has examples off and the X post promises examples: {line!r}")
    if len(tags) > X_TAGS_MAX:
        faults.append(f"{len(tags)} hashtags: {' '.join(tags)}")
    return f"{weight} of {X_MAX} weighted characters, {len(tags)} hashtag(s)", faults


def style_findings(path):
    """The findings of scripts/style-check.py with post-rules.json on one file, as texts at fault."""
    env = dict(os.environ, PYTHONUTF8="1")
    run = subprocess.run([sys.executable, str(STYLE_CHECK), str(path), "--rules", str(POST_RULES), "--json"],
                         capture_output=True, text=True, encoding="utf-8", env=env)
    try:
        found = json.loads(run.stdout)
    except json.JSONDecodeError:
        return [f"{path.name}: style-check.py printed no result (exit {run.returncode}): {run.stderr.strip()[-300:]}"]
    return [f"{path.name} line {f['line']}: {f['rule']} -> {f['quote']}" for f in found]


def rule_style(ctx):
    """8. Zero findings from style-check.py with post-rules.json on the plain-letter text of both posts (D17)."""
    if not STYLE_CHECK.is_file():
        return "style-check.py not found", [f"style-check.py not found, path tried: {STYLE_CHECK}"]
    if not POST_RULES.is_file():
        return "post-rules.json not found", [f"post-rules.json not found, path tried: {POST_RULES}"]
    faults = []
    try:
        in_step = format_source(ctx["source"]).rstrip("\n") == ctx["post"]
    except ValueError as e:
        in_step, faults = True, [str(e)]
    if not in_step:
        faults.append("linkedin.txt is not what format_post.py writes from linkedin.src.md, "
                      "so the plain-letter text checked is not the text posted: run format_post.py")
    faults += style_findings(ctx["folder"] / "linkedin.src.md")
    faults += style_findings(ctx["folder"] / "x.txt")
    return f"{len(faults)} finding(s) on linkedin.src.md and x.txt", faults


def rule_opening_sources(ctx):
    """9. A sources row `opening`, and a row `closing` when the post has a closing rule, each with a url,
    a quote and a verdict of correct. The X post opens with the same two lines, so the row covers it. The
    read stamp of sources.json is the digest of the two posts as they read now (D24)."""
    faults = stamp_faults(ctx, "posts_sha256", "linkedin.src.md and x.txt")
    measured = [f"read stamp of the posts {'does not match' if faults else 'matches'}"]
    wanted = [("opening", " ".join(ctx["opening"]))]
    if ctx["closing_rule"]:
        wanted.append(("closing", ctx["closing_rule"]))
    for row_id, text in wanted:
        rows = rows_for(ctx, row_id)
        if not rows:
            faults.append(f"sources.json has no row with id {row_id!r} for {text!r}")
            measured.append(f"{row_id} row missing")
            continue
        for row in rows:
            faults += row_faults(row, f"the {row_id}")
            if norm(str(row.get("claim", ""))) != norm(text):
                faults.append(stale_row(row, f"the {row_id}", text))
        measured.append(f"{row_id} row {rows[0].get('verdict')!r}")
    if not ctx["closing_rule"]:
        measured.append("no closing rule in the post")
    x_lines = [l for l in ctx["x"].split("\n") if l.strip()][:2]
    if [norm(l) for l in x_lines] != [norm(l) for l in ctx["opening"][:2]]:
        faults.append(f"the X post opens with {x_lines!r}, the sourced opening is {ctx['opening'][:2]!r}")
    return ", ".join(measured), faults


def rule_example_sources(ctx):
    """10. With examples on, every `Example:` line has a sources row whose verdict is correct and whose claim
    is the example as it reads now. A `<title> (description)` row is held to the card's text the same way,
    with examples on or off. A row whose claim is another text was read before a rewording. The read stamp
    of sources.json is the digest of content.json as it reads now, which covers every card text, with or
    without a description row (D16, D25)."""
    faults, good, described = stamp_faults(ctx, "content_sha256", "content.json"), 0, 0
    stamp = f"read stamp of content.json {'does not match' if faults else 'matches'}"
    cards = {c["title"].strip(): c for c in ctx["cards"]}
    for row in ctx["rows"]:
        row_id = str(row.get("id", ""))
        if row_id in cards or not row_id.endswith(DESCRIPTION):
            continue
        described += 1
        title = row_id[:-len(DESCRIPTION)]
        if title not in cards:
            faults.append(f"the row {row_id!r} names no card of content.json, so its verdict vouches for nothing")
            continue
        faults += row_faults(row, f"the description of {title!r}")
        faults += stale_faults(row, f"the description of {title!r}", cards[title].get("text", ""))
    if not ctx["examples"]:
        return f"examples off, {described} description row(s), {stamp}", faults
    in_post = {}
    for block in ctx["blocks"]:
        lines = [unbold(l).split("Example:", 1)[1] for l in block[1:] if EXAMPLE_LINE.match(unbold(l))]
        if lines:
            in_post.setdefault(plain(block[0]), lines[0])
    titles = list(cards) + [t for t in in_post if t not in cards]
    for title in titles:
        example = str(cards.get(title, {}).get("example") or "").strip() or in_post.get(title, "").strip()
        rows = rows_for(ctx, title)
        found = []
        for row in rows:
            found += row_faults(row, f"the example of {title!r}")
            if example:
                found += stale_faults(row, f"the example of {title!r}", example)
        if not rows:
            found = [f"the example of {title!r} has no sources row"]
        good += not found
        faults += found
    return f"{len(titles)} example(s), {good} with a correct row, {described} description row(s), {stamp}", faults


def rule_verdicts(ctx):
    """11. A verdict of wrong or cannot tell anywhere fails the run and names the item. Verdicts with no
    read stamp at all fail too: nothing says which text they were given to (D16, D25)."""
    faults = []
    for row in ctx["rows"]:
        verdict = row.get("verdict")
        if verdict in ("wrong", "cannot tell"):
            faults.append(f"{row.get('id')!r}: the reader's verdict is {verdict!r}")
        elif verdict != "correct":
            faults.append(f"{row.get('id')!r}: the verdict is {verdict!r}, it must be one of {VERDICTS}")
    measured = f"{len(ctx['rows'])} row(s), {len(faults)} not correct"
    if not isinstance(ctx["read"], dict):
        faults.append(f"{STALE}: sources.json holds no `read` object, so no verdict is tied to a text. "
                      "The second reader runs stamp_read.py as the last step of a read")
    return f"{measured}, read stamp {'present' if isinstance(ctx['read'], dict) else 'absent'}", faults


def rule_picture(ctx):
    """12. A post points at a picture only when the folder holds infographic.png (D15, D18)."""
    held = (ctx["folder"] / PICTURE_FILE).is_file()
    named = [(name, line) for name, text in (("linkedin.txt", unbold(ctx["post"])), ("x.txt", ctx["x"]))
             for line in text.split("\n") if PICTURE.search(line)]
    faults = [] if held else [f"{name} points at a picture and the folder holds no {PICTURE_FILE}: {line!r}"
                              for name, line in named]
    return f"{PICTURE_FILE} {'present' if held else 'absent'}, {len(named)} line(s) point at a picture", faults


RULES = [
    (1, "LinkedIn: question, takeaway, practical line", "D13, D23", rule_opening_order),
    (2, "LinkedIn: first three lines within 140 characters", "D13", rule_opening_length),
    (3, "LinkedIn: at most 2,200 characters", "D13", rule_post_length),
    (4, "LinkedIn: one block per card, title in bold, example equal", "D13, D16, D23", rule_blocks),
    (5, "LinkedIn: one closing question, at most 3 hashtags", "D13", rule_closing),
    (6, "LinkedIn: styled letters on card titles only, at most 10%", "D14", rule_styled_letters),
    (7, "X: one post, 280 weighted characters, plain, 1 hashtag", "D15", rule_x_post),
    (8, "Both posts: zero style-check findings", "D17", rule_style),
    (9, "Sources: opening and closing rows are correct", "D24", rule_opening_sources),
    (10, "Sources: every example has a correct row for its text as it reads now", "D16, D25", rule_example_sources),
    (11, "Sources: no verdict of wrong or cannot tell", "D16, D25", rule_verdicts),
    (12, "Both posts: a picture is named only when the folder holds one", "D15, D18", rule_picture),
]


def check(folder):
    """Run every rule on one output folder and return the report. Raises InputError when a file is unusable."""
    ctx = load(Path(folder))
    entries = []
    for number, name, decisions, rule in RULES:
        measured, faults = rule(ctx)
        entries.append({"rule": number, "name": name, "decisions": decisions,
                        "result": "fail" if faults else "pass", "measured": measured, "at_fault": faults})
    findings = sum(len(e["at_fault"]) for e in entries)
    return {"result": "fail" if findings else "pass", "findings": findings, "errors": [], "rules": entries}


def write_report(folder, report):
    path = Path(folder) / "post-report.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def main(argv):
    if len(argv) != 2:
        print("usage: check_post.py <output folder>", file=sys.stderr)
        return 2
    folder = Path(argv[1])
    try:
        report = check(folder)
    except InputError as e:
        print(f"post-check: {e}", file=sys.stderr)
        if folder.is_dir():
            write_report(folder, {"result": "fail", "findings": 0, "errors": [str(e)], "rules": []})
        return 2
    write_report(folder, report)
    for entry in report["rules"]:
        print(f"{entry['result'].upper()}  {entry['rule']:>2}  {entry['name']}  [{entry['measured']}]")
        for fault in entry["at_fault"]:
            print(f"          {fault}")
    failed = [e["rule"] for e in report["rules"] if e["result"] == "fail"]
    print(f"post-check: {report['findings']} finding(s) in {len(failed)} of {len(report['rules'])} rules")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
