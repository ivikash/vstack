#!/usr/bin/env python3
"""Prove the post checker. Model-free, no network, a few seconds.

  python3 selftest.py

Copies the green fixture (tests/green) into a temp directory, breaks one thing per copy and runs
check_post on it. A green copy must pass with zero findings. A red copy must fail exactly the rules
named for it, and the text at fault must carry the expected words. Every rule from 1 to 11 needs a
red copy. Prints one line per case and exits 1 when a case behaves another way.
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

SKILL = HERE.parent
GREEN = SKILL / "tests" / "green"
SEMICOLON, EM_DASH = chr(0x3B), chr(0x2014)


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
    (set(), "green", "tests/green as it is", lambda f: None, ""),
    (set(), "plain", "examples off, no example anywhere", lambda f: None, ""),
    (set(), "green", "no closing rule and no closing row", no_closing_rule, ""),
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
    ({7}, "green", "X post over 280 weighted characters", lambda f: swap(f, "x.txt", "each with an example.", "each with an example. The picture shows where each pattern fits and what each one costs to run."), "weighted characters over"),
    ({7}, "green", "a styled word in the X post", lambda f: swap(f, "x.txt", "10 patterns", "10 " + format_post.bold("patterns")), "styled letters in the X post"),
    ({7}, "green", "two hashtags in the X post", lambda f: swap(f, "x.txt", "today?", "today?\n\n#AIAgents #LLM"), "2 hashtags"),
    ({7}, "green", "a thread marker in the X post", lambda f: swap(f, "x.txt", "today?", "today? 1/"), "thread marker"),
    ({8}, "green", "a semicolon in the LinkedIn post", lambda f: source(f, "use a tool, read", "use a tool" + SEMICOLON + " read"), "semicolon"),
    ({8}, "green", "a banned word in the X post", lambda f: swap(f, "x.txt", "in one picture", "in one very clear picture"), "weasel-word"),
    ({8}, "green", "an em-dash in the X post", lambda f: swap(f, "x.txt", "5 loops, 5 graphs", "5 loops " + EM_DASH + " 5 graphs"), "em-dash"),
    ({8}, "green", "a sentence of 22 words", lambda f: source(f, "Each call feeds the next in a fixed order.", LONG), "sentence-length"),
    ({8}, "green", "linkedin.txt not written from the source", stale_text, "format_post.py"),
    ({9}, "green", "no opening row", lambda f: drop_row(f, "opening"), "no row with id 'opening'"),
    ({9}, "green", "a closing rule and no closing row", lambda f: drop_row(f, "closing"), "no row with id 'closing'"),
    ({9}, "green", "the opening row has no quote", lambda f: row(f, "opening", quote=""), "no quote"),
    ({9}, "green", "the opening row vouches for another text", lambda f: row(f, "opening", claim="Why does an agent keep running?"), "vouches for"),
    ({9}, "green", "the X post opens with an unsourced line", lambda f: swap(f, "x.txt", "What stops an agent that runs in a loop?", "What stops an agent in a loop?"), "X post opens with"),
    ({10}, "green", "an example with no sources row", lambda f: drop_row(f, "Routing"), "'Routing' has no sources row"),
    ({10}, "green", "an example row with no link", lambda f: row(f, "Routing", url=""), "no url"),
    ({11}, "green", "a verdict of cannot tell on a spare row", lambda f: add_row(f, id="spare", claim="c", url="https://example.com/", quote="q", verdict="cannot tell"), "'spare': the reader's verdict is 'cannot tell'"),
    ({11}, "green", "a verdict that is no verdict", lambda f: add_row(f, id="spare", claim="c", url="https://example.com/", quote="q", verdict="pending"), "'spare'"),
    ({10, 11}, "green", "a verdict of wrong on an example", lambda f: row(f, "Tree Search", verdict="wrong"), "'Tree Search': the reader's verdict is 'wrong'"),
    ({9, 11}, "green", "a verdict of cannot tell on the opening", lambda f: row(f, "opening", verdict="cannot tell"), "'opening': the reader's verdict is 'cannot tell'"),
]


def fresh(tmp, base, n):
    folder = Path(tmp) / f"case-{n}"
    shutil.copytree(GREEN, folder)
    if base == "plain":
        examples_off(folder)
    return folder


def run_cases(tmp):
    bad, covered = 0, set()
    for n, (want, base, label, edit, words) in enumerate(CASES):
        folder = fresh(tmp, base, n)
        edit(folder)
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
    missing = sorted(set(range(1, 12)) - covered)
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
    case("check_post.py on the green fixture", run.returncode == 0 and passes == ["pass"] * 11 and report.get("findings") == 0,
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
