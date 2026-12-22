#!/usr/bin/env python3
"""Prove the post checker. Model-free, no network, a few seconds.

  python3 selftest.py

Copies the green fixture (tests/green) into a temp directory, breaks one thing per copy and runs
check_post on it. A green copy must pass with zero findings. A red copy must fail exactly the rules
named for it, and the text at fault must carry the expected words. Every rule from 1 to 12 needs a
red copy. Prints one line per case and exits 1 when a case behaves another way.

An edit stands for one pass of the writer followed by a new read, so the copy is stamped again with
stamp_read after the edit. An edit wrapped in unread() is made after the read and gets no new stamp:
those are the cases of a text that changed and kept its verdicts.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
import check_post  # noqa: E402
import format_post  # noqa: E402
import stamp_read  # noqa: E402

SKILL = HERE.parent
GREEN = SKILL / "tests" / "green"
SEMICOLON, EM_DASH = chr(0x3B), chr(0x2014)
STALE = "the text changed after the second reader read it, it needs a new read"
PAGE_A, PAGE_B = "https://example.com/a", "https://example.com/b"
# the shared contract's two digests on a text small enough to hash by hand: printf '...' | sha256sum
KNOWN_CONTENT = {"title": ["T"], "palette": "signal", "font": "inter", "b": 1, "a": "é"}
KNOWN_CONTENT_SHA256 = "69704e81a9b35e011fe298319d7b987d5d168d61b64692b755ae1d7a72c03fd0"  # {"a":"é","b":1,"title":["T"]}
KNOWN_POSTS = (b"A\r\n\r\n", b" B \n")
KNOWN_POSTS_SHA256 = "9367566f30fffcc22370ed0e54b9055e649728d68f48af13e7cbc7fd0c71d6b3"  # A\n---\nB
# the second retest's urls: True is exactly one link
LINKS = [
    (PAGE_A + " " + PAGE_B, False), (PAGE_A + "," + PAGE_B, False), ("see https://example.com/page", False),
    (PAGE_A + SEMICOLON + PAGE_B, False), (PAGE_A + "|" + PAGE_B, False), ("ftp://example.com/x", False),
    ("https://", False), ("", False), (PAGE_A + " and " + PAGE_B, False), (PAGE_A + PAGE_B, False),
    ("https://example.com/page (opened today)", False), ("javascript:alert(1)//https://example.com", False),
    (PAGE_A + ",HTTP://example.com/b", False),
    ("https://example.com/go?next=https://example.com/b", True), ("HTTPS://Example.com/Page", True),
    ("https://en.wikipedia.org/wiki/Bicycle_(disambiguation)", True), ("https://example.com/page#section-2", True),
    ("https://example.com/maps/@49.28,-123.12,12z", True),
    ("https://web.archive.org/web/2026/https://example.com/page", True),
    ("http://example.com:8080/a?b=c&d=e%20f", True), ("https://example.com/page" + SEMICOLON + "jsessionid=AB12?x=1", True),
    ("  https://example.com/page\n", True),
]


# ---- edits on a copy of the fixture ---------------------------------------------------------------

def read(folder, name):
    return (folder / name).read_text(encoding="utf-8")


def write(folder, name, text):
    (folder / name).write_text(text, encoding="utf-8")


def swap(folder, name, old, new):
    text = read(folder, name)
    assert old in text, f"selftest edit: {old!r} is not in {name}"
    write(folder, name, text.replace(old, new, 1))


def reformat(folder):
    write(folder, "linkedin.txt", format_post.format_source(read(folder, "linkedin.src.md")))


def source(folder, old, new):
    """Edit linkedin.src.md and write linkedin.txt from it, as the writer does."""
    swap(folder, "linkedin.src.md", old, new)
    reformat(folder)


def rows(folder, change):
    data = json.loads(read(folder, "sources.json"))
    data["rows"] = change(data["rows"])
    write(folder, "sources.json", json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def row(folder, row_id, **fields):
    def change(items):
        for item in items:
            if item["id"] == row_id:
                item.update(fields)
        return items
    rows(folder, change)


def drop_row(folder, row_id):
    rows(folder, lambda items: [i for i in items if i["id"] != row_id])


def add_row(folder, **fields):
    rows(folder, lambda items: items + [fields])


def unread(edit):
    """Mark an edit as made after the read: the copy keeps the stamp it had and gets no new one."""
    def after_the_read(folder):
        edit(folder)
    after_the_read.unread = True
    return after_the_read


def read_stamp(folder, change):
    """Change the `read` object of sources.json by hand. change gets the whole file as a dict."""
    data = json.loads(read(folder, "sources.json"))
    change(data)
    write(folder, "sources.json", json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def top_level(folder, **fields):
    """Set top-level keys of content.json, such as the palette and the font of the picture."""
    content = json.loads(read(folder, "content.json"))
    content.update(fields)
    write(folder, "content.json", json.dumps(content, indent=2, ensure_ascii=False) + "\n")


def card(folder, title, **fields):
    """Change one card of content.json, as an author who rewords a card does."""
    content = json.loads(read(folder, "content.json"))
    for section in content["sections"]:
        for item in section["cards"]:
            if item["title"] == title:
                item.update(fields)
    write(folder, "content.json", json.dumps(content, indent=2, ensure_ascii=False) + "\n")


def reword_example(folder):
    """An example reworded in content.json and in the post after the read. The sources row is left as it was."""
    card(folder, "Prompt Chaining", example="write sales copy, then translate it")
    source(folder, "Example: write marketing copy, then translate it.", "Example: write sales copy, then translate it.")


def reword_text(folder):
    """A card text reworded in content.json and in the post after the read of its description row."""
    card(folder, "Handoff Swarm", text="One agent passes the conversation to another agent.")
    source(folder, "One agent hands the conversation to another agent.", "One agent passes the conversation to another agent.")


def with_picture(folder):
    """The folder as create-infographic leaves it: a picture is there, and the X post points at it."""
    (folder / "infographic.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    swap(folder, "x.txt", "agents and workflows:", "agents and workflows in one picture:")


def styled_in_text(folder, code_point):
    """One letter of a description line in another styled form: fullwidth, circled, squared and so on."""
    source(folder, "Decide, use a tool", chr(code_point) + "ecide, use a tool")


def opening(folder, line1=None, line2=None, line3=None):
    """Rewrite the opening in the LinkedIn post, the X post and the opening row, so one edit breaks one rule."""
    lines = read(folder, "linkedin.src.md").split("\n")
    new = [line1 or lines[0], line2 or lines[1], line3 or lines[2]]
    write(folder, "linkedin.src.md", "\n".join(new + lines[3:]))
    reformat(folder)
    x_lines = read(folder, "x.txt").split("\n")
    x_lines[0], x_lines[2] = new[0], new[1]
    write(folder, "x.txt", "\n".join(x_lines))
    row(folder, "opening", claim="\n".join(new))


def examples_off(folder):
    """The same post for a topic with no examples: the switch off, no example on a card or in a post."""
    content = json.loads(read(folder, "content.json"))
    content["examples"] = False
    titles = []
    for section in content["sections"]:
        for card in section["cards"]:
            del card["example"]
            titles.append(card["title"])
    write(folder, "content.json", json.dumps(content, indent=2, ensure_ascii=False) + "\n")
    kept = [l for l in read(folder, "linkedin.src.md").split("\n") if not l.startswith("Example: ")]
    write(folder, "linkedin.src.md", "\n".join(kept))
    swap(folder, "x.txt", ", each with an example.", ".")
    rows(folder, lambda items: [i for i in items if i["id"] not in titles])
    opening(folder, line3="10 patterns you can use today ↓")
    # without its example lines the post is short enough that the ten bold titles pass 10% of it (rule 6),
    # so the post gains three plain lines, as a writer would add them
    source(folder, "\nLOOPS →", "\n" + INTRO + "\nLOOPS →")


def block(title, text, example):
    return f"**{title}**\n{text}\nExample: {example}\n\n"


CHAIN = block("Prompt Chaining", "Each call feeds the next in a fixed order.", "write marketing copy, then translate it.")
ROUTE = block("Routing", "Classify the request, then send it to one specialist.",
              "refund requests and technical support go to different prompts.")
INTRO = ("The 5 loops repeat a step, then check the result.\n"
         "The 5 graphs connect calls, then coordinate the work.\n"
         "Read the list top to bottom, then pick one to try this week.\n")
QUESTION = "Which pattern runs in your product today?"
CLOSING = "Give every loop a stopping condition, such as a maximum number of iterations.\n\n"
LONG = ("Each call feeds the next call in a fixed order that the builder writes down before the first call ever "
        "runs today.")


def no_closing_rule(folder):
    source(folder, CLOSING, "")
    drop_row(folder, "closing")


def stale_text(folder):
    swap(folder, "linkedin.src.md", "Decide, use a tool", "Choose, use a tool")


# (rules that must fail, base, what is broken, the edit, words the text at fault must carry)
CASES = [
    (set(), "green", "tests/green as it is, with the read stamp it holds on disk", unread(lambda f: None), ""),
    (set(), "plain", "examples off, no example anywhere", lambda f: None, ""),
    (set(), "green", "the palette and the font changed after the read", unread(lambda f: top_level(f, palette="ember", font="inter")), ""),
    (set(), "green", "x.txt saved with CRLF line ends and a blank last line after the read", unread(lambda f: write(f, "x.txt", read(f, "x.txt").replace("\n", "\r\n") + "\r\n")), ""),
    (set(), "green", "a url with the scheme in capitals", lambda f: row(f, "Routing", url="HTTPS://Example.com/Page"), ""),
    (set(), "green", "a url with a second link in its query string", lambda f: row(f, "Routing", url="https://example.com/go?next=" + PAGE_B), ""),
    (set(), "green", "an archive url with the archived link after /web/", lambda f: row(f, "Routing", url="https://web.archive.org/web/2026/https://example.com/page"), ""),
    (set(), "green", "no closing rule and no closing row", no_closing_rule, ""),
    (set(), "green", "infographic.png in the folder and an X post that says in one picture", with_picture, ""),
    (set(), "green", "an example row whose claim differs in letter case and a final full stop", lambda f: row(f, "Routing", claim="Refund requests and technical support go to different prompts."), ""),
    ({1}, "green", "line 1 is a statement", lambda f: opening(f, line1="An agent that runs in a loop needs a stop."), "question mark"),
    ({1}, "green", "line 2 is not the takeaway", lambda f: opening(f, line2="A stopping rule, such as a maximum number of iterations."), "takeaway"),
    ({1}, "green", "examples on, line 3 promises none", lambda f: opening(f, line3="10 patterns you can use today ↓"), "does not promise"),
    ({1}, "plain", "examples off, line 3 promises an example", lambda f: opening(f, line3="10 patterns, each with an example ↓"), "examples off"),
    ({1}, "plain", "examples off, line 3 is not practical", lambda f: opening(f, line3="10 patterns ↓"), "practical"),
    ({2}, "green", "first three lines are 141 characters", lambda f: opening(f, line1="What stops an AI agent that runs in a loop?"), "What stops an AI agent"),
    ({3}, "green", "post over 2,200 characters", lambda f: source(f, "Each call feeds the next in a fixed order.\n", "Each call feeds the next in a fixed order.\n" * 10), "over"),
    ({4}, "green", "the block of one card is missing", lambda f: source(f, ROUTE, ""), "no block for the card 'Routing'"),
    ({4}, "green", "two blocks out of order", lambda f: source(f, CHAIN + ROUTE, ROUTE + CHAIN), "blocks run"),
    ({4}, "green", "an example differs from content.json", lambda f: source(f, "then translate it.", "then translate it twice."), "content.json says"),
    ({4}, "green", "a card title in plain letters", lambda f: source(f, "**Routing**", "Routing"), "no block for the card 'Routing'"),
    ({4}, "green", "a block with no Example line", lambda f: source(f, "Example: write marketing copy, then translate it.\n", ""), "0 `Example:` lines"),
    ({4}, "plain", "examples off, one Example line", lambda f: source(f, "Each call feeds the next in a fixed order.\n", "Each call feeds the next in a fixed order.\nExample: write marketing copy, then translate it.\n"), "examples off"),
    ({5}, "green", "four hashtags", lambda f: source(f, "#SoftwareEngineering", "#SoftwareEngineering #Agents"), "4 hashtags"),
    ({5}, "green", "no closing question", lambda f: source(f, QUESTION + "\n\n", ""), "0 closing questions"),
    ({5}, "green", "two closing questions", lambda f: source(f, QUESTION, QUESTION + "\nWhich one comes next?"), "2 closing questions"),
    ({5}, "green", "text after the closing question", lambda f: source(f, QUESTION, QUESTION + "\nTell me below."), "follows the closing question"),
    ({6}, "green", "a styled letter in line 2, the takeaway", lambda f: source(f, "A stopping condition", "**A** stopping condition"), "line 2"),
    ({6}, "green", "a styled word outside a card title", lambda f: source(f, "Decide, use a tool", "**Decide**, use a tool"), "outside a card title"),
    ({6}, "green", "over 10% of the post styled", lambda f: (source(f, "Write the plan, run the steps, re-plan if the result falls short.", "**Write the plan, run the steps, re-plan if the result falls short**."), source(f, "Run branches at the same time, then merge or compare the results.", "**Run branches at the same time, then merge or compare the results**.")), "% of the post is styled"),
    ({6}, "green", "a fullwidth letter in a description", lambda f: styled_in_text(f, 0xFF24), "outside a card title"),
    ({6}, "green", "a circled letter in a description", lambda f: styled_in_text(f, 0x24B9), "outside a card title"),
    ({6}, "green", "a squared letter in a description", lambda f: styled_in_text(f, 0x1F133), "outside a card title"),
    ({6}, "green", "a regional indicator letter in a description", lambda f: styled_in_text(f, 0x1F1E9), "outside a card title"),
    ({6}, "green", "an italic letter of the Letterlike Symbols block in a description", lambda f: styled_in_text(f, 0x210E), "outside a card title"),
    ({7}, "green", "X post over 280 weighted characters", lambda f: swap(f, "x.txt", "each with an example.", "each with an example. The list shows where each pattern fits. It also shows what each one costs to run in a real product today."), "weighted characters over"),
    ({7}, "green", "a fullwidth letter in the X post", lambda f: swap(f, "x.txt", "10 patterns", "10 " + chr(0xFF50) + "atterns"), "styled letters in the X post"),
    ({7}, "plain", "examples off, the X post promises an example", lambda f: swap(f, "x.txt", "5 graphs.", "5 graphs, each with an example."), "the X post promises examples"),
    ({7}, "green", "a styled word in the X post", lambda f: swap(f, "x.txt", "10 patterns", "10 " + format_post.bold("patterns")), "styled letters in the X post"),
    ({7}, "green", "two hashtags in the X post", lambda f: swap(f, "x.txt", "today?", "today?\n\n#AIAgents #LLM"), "2 hashtags"),
    ({7}, "green", "a thread marker in the X post", lambda f: swap(f, "x.txt", "today?", "today? 1/"), "thread marker"),
    ({8}, "green", "a semicolon in the LinkedIn post", lambda f: source(f, "use a tool, read", "use a tool" + SEMICOLON + " read"), "semicolon"),
    ({8}, "green", "a banned word in the X post", lambda f: swap(f, "x.txt", "10 patterns for", "10 very clear patterns for"), "weasel-word"),
    ({8}, "green", "an em-dash in the X post", lambda f: swap(f, "x.txt", "5 loops, 5 graphs", "5 loops " + EM_DASH + " 5 graphs"), "em-dash"),
    ({8}, "green", "a sentence of 22 words", lambda f: source(f, "Each call feeds the next in a fixed order.", LONG), "sentence-length"),
    ({8}, "green", "linkedin.txt not written from the source", stale_text, "format_post.py"),
    ({9}, "green", "no opening row", lambda f: drop_row(f, "opening"), "no row with id 'opening'"),
    ({9}, "green", "a closing rule and no closing row", lambda f: drop_row(f, "closing"), "no row with id 'closing'"),
    ({9}, "green", "the opening row has no quote", lambda f: row(f, "opening", quote=""), "no quote"),
    ({9}, "green", "the opening row vouches for another text", lambda f: row(f, "opening", claim="Why does an agent keep running?"), "vouches for"),
    ({9}, "green", "the X post opens with an unsourced line", lambda f: swap(f, "x.txt", "What stops an agent that runs in a loop?", "What stops an agent in a loop?"), "X post opens with"),
    ({9}, "green", "one word changed in a line of the LinkedIn post after the read", unread(lambda f: source(f, "Decide, use a tool", "Choose, use a tool")), STALE + ": read.posts_sha256 of sources.json is not the digest of linkedin.src.md and x.txt"),
    ({9}, "green", "one word changed in the X post after the read", unread(lambda f: swap(f, "x.txt", "in your product today?", "in your product now?")), STALE + ": read.posts_sha256"),
    ({9}, "green", "a read stamp made before the posts were written", unread(lambda f: read_stamp(f, lambda d: d["read"].update(posts_sha256=""))), STALE + ": sources.json holds no read.posts_sha256"),
    ({9}, "green", "the opening row's url holds two links with a comma between", lambda f: row(f, "opening", url=PAGE_A + "," + PAGE_B), "the opening: the url is not exactly one http or https link"),
    ({10}, "green", "an example with no sources row", lambda f: drop_row(f, "Routing"), "'Routing' has no sources row"),
    ({10}, "green", "an example row with no link", lambda f: row(f, "Routing", url=""), "no url"),
    ({10}, "green", "an example row whose url holds two links", lambda f: row(f, "Routing", url="https://www.anthropic.com/engineering/building-effective-agents https://arxiv.org/abs/2210.03629"), "not exactly one http or https link"),
    ({10}, "green", "an example reworded after the read keeps a verdict of correct", reword_example, "'Prompt Chaining' changed after it was read and needs a new read"),
    ({10}, "green", "a card text reworded after the read of its description row", reword_text, "the description of 'Handoff Swarm' changed after it was read and needs a new read"),
    ({10}, "plain", "examples off, a card text reworded after the read of its description row", reword_text, "the description of 'Handoff Swarm' changed after it was read"),
    ({10}, "green", "a description row for a card that is gone", lambda f: add_row(f, id="Router (description)", claim="c", url="https://example.com/", quote="q", verdict="correct"), "names no card"),
    ({10}, "green", "one word changed in a card text that has no (description) row, after the read", unread(lambda f: card(f, "Reflection", text="Attempt, never on the feedback, retry with the notes.")), STALE + ": read.content_sha256 of sources.json is not the digest of content.json"),
    ({10}, "plain", "examples off, one word changed in a card text that has no (description) row, after the read", unread(lambda f: card(f, "Reflection", text="Attempt, never on the feedback, retry with the notes.")), STALE + ": read.content_sha256"),
    ({10}, "green", "the subtitle changed in content.json after the read", unread(lambda f: top_level(f, subtitle="5 loops and 5 graphs")), STALE + ": read.content_sha256"),
    ({9, 10}, "green", "a read stamp with no digests in it", unread(lambda f: read_stamp(f, lambda d: d.update(read={}))), STALE + ": sources.json holds no read.content_sha256"),
    ({10}, "green", "two links in one url with a comma between", lambda f: row(f, "Routing", url=PAGE_A + "," + PAGE_B), "not exactly one http or https link"),
    ({10}, "green", "two links in one url with a semicolon between", lambda f: row(f, "Routing", url=PAGE_A + SEMICOLON + PAGE_B), "not exactly one http or https link"),
    ({10}, "green", "two links in one url with a bar between", lambda f: row(f, "Routing", url=PAGE_A + "|" + PAGE_B), "not exactly one http or https link"),
    ({10}, "green", "two links in one url with nothing between", lambda f: row(f, "Routing", url=PAGE_A + PAGE_B), "not exactly one http or https link"),
    ({10}, "green", "a description row whose url holds two links", lambda f: row(f, "Handoff Swarm (description)", url=PAGE_A + "," + PAGE_B), "the description of 'Handoff Swarm': the url is not exactly one http or https link"),
    ({11}, "green", "a verdict of cannot tell on a spare row", lambda f: add_row(f, id="spare", claim="c", url="https://example.com/", quote="q", verdict="cannot tell"), "'spare': the reader's verdict is 'cannot tell'"),
    ({11}, "green", "a verdict that is no verdict", lambda f: add_row(f, id="spare", claim="c", url="https://example.com/", quote="q", verdict="pending"), "'spare'"),
    ({10, 11}, "green", "a verdict of wrong on an example", lambda f: row(f, "Tree Search", verdict="wrong"), "'Tree Search': the reader's verdict is 'wrong'"),
    ({9, 11}, "green", "a verdict of cannot tell on the opening", lambda f: row(f, "opening", verdict="cannot tell"), "'opening': the reader's verdict is 'cannot tell'"),
    ({9, 10, 11}, "green", "no read stamp in sources.json", unread(lambda f: read_stamp(f, lambda d: d.pop("read"))), STALE + ": sources.json holds no `read` object"),
    ({9, 10, 11}, "green", "a read stamp that is a string, not an object", unread(lambda f: read_stamp(f, lambda d: d.update(read="read on 12/22/2026"))), STALE + ": sources.json holds no `read` object"),
    ({12}, "green", "the X post says in one picture and the folder holds no infographic.png", lambda f: swap(f, "x.txt", "agents and workflows:", "agents and workflows in one picture:"), "x.txt points at a picture"),
    ({12}, "green", "the LinkedIn post names a picture and the folder holds no infographic.png", lambda f: source(f, "\nLOOPS →", "\nSee the picture below.\n\nLOOPS →"), "linkedin.txt points at a picture"),
]


def fresh(tmp, base, n):
    folder = Path(tmp) / f"case-{n}"
    shutil.copytree(GREEN, folder)
    if base == "plain":
        examples_off(folder)
        stamp_read.stamp(folder)
    return folder


def run_cases(tmp):
    bad, covered = 0, set()
    for n, (want, base, label, edit, words) in enumerate(CASES):
        folder = fresh(tmp, base, n)
        edit(folder)
        if not getattr(edit, "unread", False):
            stamp_read.stamp(folder)
        report = check_post.check(folder)
        failed = {e["rule"] for e in report["rules"] if e["result"] == "fail"}
        faults = " | ".join(f for e in report["rules"] if e["rule"] == max(want, default=0) for f in e["at_fault"])
        ok = failed == want and words in faults
        bad += not ok
        if not want:
            head = "green     "
            tail = f"passed, {report['findings']} findings" if not failed else f"FAILED rules {sorted(failed)}"
        else:
            head = f"rule {max(want):>2}   "
            tail = f"failed rule(s) {', '.join(str(r) for r in sorted(failed)) or 'none'}"
            if ok:
                covered |= want if len(want) == 1 else {max(want)}
        print(f"{'ok  ' if ok else 'BAD '}  {head}{'red: ' if want else ''}{label} [{base}]  ->  {tail}")
        if not ok:
            print(f"        expected rules {sorted(want)} and the words {words!r}, the text at fault was: {faults}")
    missing = sorted(set(range(1, len(check_post.RULES) + 1)) - covered)
    if missing:
        bad += 1
        print(f"BAD   no red sample fails rule(s) {missing}")
    return bad


def cli(script, *args):
    return subprocess.run([sys.executable, str(script), *[str(a) for a in args]], capture_output=True, text=True, encoding="utf-8")


def run_cli(tmp):
    """The same checker from the command line: exit codes, the report file, a missing file, a missing style-check.py."""
    results = []

    def case(label, ok, detail):
        results.append(ok)
        print(f"{'ok  ' if ok else 'BAD '}  cli       {label}  ->  {detail}")

    green = fresh(tmp, "green", "cli-green")
    run = cli(HERE / "check_post.py", green)
    report = json.loads(read(green, "post-report.json")) if (green / "post-report.json").is_file() else {}
    passes = [e["result"] for e in report.get("rules", [])]
    case("check_post.py on the green fixture", run.returncode == 0 and passes == ["pass"] * len(check_post.RULES) and report.get("findings") == 0,
         f"exit {run.returncode}, post-report.json holds {len(passes)} rules, {report.get('findings')} findings")

    red = fresh(tmp, "green", "cli-red")
    row(red, "Tree Search", verdict="wrong")
    run = cli(HERE / "check_post.py", red)
    report = json.loads(read(red, "post-report.json"))
    named = [f for e in report["rules"] if e["rule"] == 11 for f in e["at_fault"]]
    case("check_post.py on a verdict of wrong", run.returncode == 1 and report["result"] == "fail" and "Tree Search" in " ".join(named),
         f"exit {run.returncode}, the report names {named}")

    gone = fresh(tmp, "green", "cli-missing")
    (gone / "x.txt").unlink()
    run = cli(HERE / "check_post.py", gone)
    named = "x.txt not found" in run.stderr
    case("check_post.py with no x.txt", run.returncode == 2 and named, f"exit {run.returncode}, the message names x.txt: {named}")

    alone = Path(tmp) / "alone" / "skills" / "write-social-post"
    shutil.copytree(HERE, alone / "scripts")
    shutil.copy(SKILL / "post-rules.json", alone / "post-rules.json")
    tried = Path(tmp).resolve() / "alone" / "scripts" / "style-check.py"
    run = cli(alone / "scripts" / "check_post.py", fresh(tmp, "green", "cli-alone"))
    case("check_post.py with no style-check.py to find", run.returncode == 1 and f"path tried: {tried}" in run.stdout,
         f"exit {run.returncode}, names the path tried (.../alone/scripts/style-check.py)")

    link = Path(tmp) / "linked-skill"
    link.symlink_to(SKILL, target_is_directory=True)
    run = cli(link / "scripts" / "check_post.py", fresh(tmp, "green", "cli-link"))
    case("check_post.py reached through a symlink to the skill", run.returncode == 0 and "0 finding(s)" in run.stdout,
         f"exit {run.returncode}, {run.stdout.strip().splitlines()[-1] if run.stdout.strip() else run.stderr.strip()}")

    made = fresh(tmp, "green", "cli-format")
    (made / "linkedin.txt").unlink()
    run = cli(HERE / "format_post.py", made)
    same = (made / "linkedin.txt").is_file() and read(made, "linkedin.txt") == read(GREEN, "linkedin.txt")
    case("format_post.py writes the fixture's linkedin.txt", run.returncode == 0 and same, f"exit {run.returncode}, same text: {same}")
    swap(made, "linkedin.src.md", "**ReAct**", "**ReAct")
    run = cli(HERE / "format_post.py", made)
    case("format_post.py on an unpaired ** mark", run.returncode == 1 and "no partner" in run.stderr, f"exit {run.returncode}, {run.stderr.strip()}")

    # stamp_read.py: the read stamp of the shared contract
    known = Path(tmp) / "known"
    known.mkdir()
    (known / "linkedin.src.md").write_bytes(KNOWN_POSTS[0])
    (known / "x.txt").write_bytes(KNOWN_POSTS[1])
    got = (stamp_read.content_sha256(KNOWN_CONTENT), stamp_read.posts_sha256(known))
    case("the two digests equal the ones sha256sum gives for the contract's byte strings",
         got == (KNOWN_CONTENT_SHA256, KNOWN_POSTS_SHA256), f"content {got[0][:12]}, posts {got[1][:12]}")

    wrong = [url for url, want in LINKS if check_post.is_one_link(url) != want]
    case(f"the one-link rule on {len(LINKS)} urls, 20 of them the second retest's", not wrong, f"{len(wrong)} judged wrongly {wrong}")

    bare = fresh(tmp, "green", "cli-stamp")
    read_stamp(bare, lambda d: (d.pop("read"), d.update(note="kept")))
    before = json.loads(read(bare, "sources.json"))
    run = cli(HERE / "stamp_read.py", bare)
    after = json.loads(read(bare, "sources.json"))
    kept = after.get("rows") == before["rows"] and after.get("note") == "kept"
    same = after.get("read") == json.loads(read(GREEN, "sources.json"))["read"]
    passes = cli(HERE / "check_post.py", bare).returncode == 0
    case("stamp_read.py stamps an unstamped copy of the fixture", run.returncode == 0 and kept and same and passes,
         f"exit {run.returncode}, rows and other keys kept: {kept}, the stamp of tests/green: {same}, check_post passes: {passes}")
    text = read(bare, "sources.json")
    run = cli(HERE / "stamp_read.py", bare)
    case("stamp_read.py run twice writes the same file", run.returncode == 0 and read(bare, "sources.json") == text,
         f"exit {run.returncode}, same file: {read(bare, 'sources.json') == text}")

    picture_only = fresh(tmp, "green", "cli-stamp-no-posts")
    for name in ("linkedin.src.md", "linkedin.txt", "x.txt"):
        (picture_only / name).unlink()
    run = cli(HERE / "stamp_read.py", picture_only)
    stamped = json.loads(read(picture_only, "sources.json"))["read"]
    case("stamp_read.py in a folder with no posts", run.returncode == 0 and stamped["posts_sha256"] == ""
         and stamped["content_sha256"] == after["read"]["content_sha256"],
         f"exit {run.returncode}, posts_sha256 {stamped['posts_sha256']!r}, content_sha256 as with posts")

    half = fresh(tmp, "green", "cli-stamp-one-post")
    (half / "x.txt").unlink()
    text = read(half, "sources.json")
    run = cli(HERE / "stamp_read.py", half)
    case("stamp_read.py in a folder with one post of two", run.returncode == 2 and "x.txt not found" in run.stderr
         and read(half, "sources.json") == text, f"exit {run.returncode}, sources.json untouched: {read(half, 'sources.json') == text}")

    for name, label in (("sources.json", "with no sources.json"), ("content.json", "with no content.json")):
        folder = fresh(tmp, "green", "cli-stamp-" + name)
        (folder / name).unlink()
        run = cli(HERE / "stamp_read.py", folder)
        case(f"stamp_read.py {label}", run.returncode == 2 and f"{name} not found" in run.stderr and "Traceback" not in run.stderr,
             f"exit {run.returncode}, the message names {name}: {f'{name} not found' in run.stderr}")

    skill_text = " ".join((SKILL / "SKILL.md").read_text(encoding="utf-8").split())
    wanted = [STALE, "changed after it was read and needs a new read: the sources row vouches for",
              'set it to the empty string `""`', "/scripts/stamp_read.py <output folder>",
              "only when you gave every row a verdict in this read"]
    absent = [w for w in wanted if w not in skill_text]
    case("SKILL.md uses the checker's own words, says how to clear a verdict and when to stamp", not absent,
         f"{len(wanted) - len(absent)} of {len(wanted)} phrases found{', missing: ' + repr(absent) if absent else ''}")

    listed = fresh(tmp, "green", "cli-stamp-list")
    write(listed, "content.json", "[1, 2]\n")
    run = cli(HERE / "stamp_read.py", listed)
    case("stamp_read.py on a content.json that holds a list", run.returncode == 2 and "must hold an object" in run.stderr,
         f"exit {run.returncode}, {run.stderr.strip()[-40:]}")
    return results.count(False), len(results)


def main():
    with tempfile.TemporaryDirectory(prefix="write-social-post-selftest-") as tmp:
        bad = run_cases(tmp)
        cli_bad, cli_cases = run_cli(tmp)
        bad += cli_bad
    greens = sum(1 for c in CASES if not c[0])
    print(f"selftest: {len(CASES) - greens} red samples and {greens} green fixtures, {cli_cases} command-line cases, "
          f"{bad} unexpected result(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
