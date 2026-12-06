#!/usr/bin/env python3
"""docs/adr/README.md is rendered from the ADR files, the H1 of each file is the title (ADR 0029).

One source of truth: the first `# ` heading of every `docs/adr/NNNN-*.md`, with its leading number dropped, is the
row the index shows. Nothing is cut, nothing is read from another file, so two renders of the same tree are one
text and a second run writes zero bytes. A frontmatter `title:` that disagrees with the H1 is a check failure,
because the vault mirror shows that field and the two would name one decision twice.

  python3 scripts/adr-index.py            rewrite docs/adr/README.md (prints `unchanged` or `written`)
  python3 scripts/adr-index.py --check    exit 1 when the committed index or a frontmatter title disagrees
  python3 scripts/adr-index.py --selftest prove idempotence, H1 as the source, a long title kept whole
  python3 scripts/adr-index.py --dir D    render the index of another ADR folder (the instance generator uses this)
"""
import pathlib, re, shutil, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_DIR = HERE / "docs" / "adr"
HEAD = ["# Decisions", "",
        "One decision, one file, written once. Status is in the frontmatter (`proposed`, `accepted`, `superseded`). "
        "A superseding decision is a new file that names the old one.", "",
        "| ADR | Title | Status |", "|---|---|---|"]


def adr_files(adr_dir):
    return sorted(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md"))


def title_of(text):
    """The H1 without its `NNNN ` number. A file with no H1 is an error, never a guessed title."""
    m = re.search(r"^# (.+?)\s*$", text, re.M)
    if not m:
        raise ValueError("no H1")
    return re.sub(r"^\d{4} ", "", m.group(1))


def frontmatter_title(text):
    m = re.search(r"^title: (.*)$", text, re.M)
    return re.sub(r"^\d{4} ", "", m.group(1).strip()) if m else None


def status_of(text):
    m = re.search(r"^status: (.*)$", text, re.M)
    return m.group(1).strip() if m else "accepted"


def render(adr_dir):
    lines = list(HEAD)
    for f in adr_files(adr_dir):
        t = f.read_text(encoding="utf-8")
        lines.append(f"| [{f.name[:4]}]({f.name}) | {title_of(t)} | {status_of(t)} |")
    return "\n".join(lines) + "\n"


def title_mismatches(adr_dir):
    """[(file, frontmatter title, H1 title)] where the two disagree."""
    out = []
    for f in adr_files(adr_dir):
        t = f.read_text(encoding="utf-8")
        fm, h1 = frontmatter_title(t), title_of(t)
        if fm is not None and fm != h1:
            out.append((f.name, fm, h1))
    return out


def write(adr_dir):
    """Write README.md only when its bytes would change. Returns `written` or `unchanged`."""
    target = adr_dir / "README.md"
    text = render(adr_dir)
    if target.exists() and target.read_text(encoding="utf-8") == text:
        return "unchanged"
    target.write_text(text, encoding="utf-8")
    return "written"


def check(adr_dir, quiet=False):
    say = (lambda *a: None) if quiet else (lambda m: print(m, file=sys.stderr))
    bad = title_mismatches(adr_dir)
    for name, fm, h1 in bad:
        say(f"adr-index: {name} frontmatter title `{fm}` is not its H1 `{h1}`")
    target = adr_dir / "README.md"
    if not target.exists() or target.read_text(encoding="utf-8") != render(adr_dir):
        say(f"adr-index: {target} is not what the ADR files render, run python3 scripts/adr-index.py")
        return 1
    return 1 if bad else 0


def selftest():
    def ok(name, cond, detail=""):
        if not cond:
            sys.exit(f"FAIL {name}: {detail}")
        print(f"ok {name}")
    long_title = "A reusing run never refreshes the gather cache: the cache clock measures the last real gather, " \
                 "and a wake that read no source cannot renew a cache older than its ttl"
    with tempfile.TemporaryDirectory() as d:
        adr = pathlib.Path(d)
        (adr / "0001-short.md").write_text("---\ntitle: 0001 Short one\nstatus: accepted\n---\n# 0001 Short one\n\nbody\n")
        (adr / "0002-long.md").write_text(f"---\ntitle: 0002 {long_title}\nstatus: proposed\n---\n# 0002 {long_title}\n\nbody\n")
        (adr / "0003-legacy.md").write_text("# ADR 0003: legacy heading, no frontmatter\n\nbody\n")
        ok("first-write", write(adr) == "written")
        text = render(adr)
        ok("h1-is-title", f"| [0001](0001-short.md) | Short one | accepted |" in text, text)
        ok("long-title-whole", f"| [0002](0002-long.md) | {long_title} | proposed |" in text, text)
        ok("legacy-h1-kept", "| [0003](0003-legacy.md) | ADR 0003: legacy heading, no frontmatter | accepted |" in text, text)
        before = (adr / "README.md").stat().st_mtime_ns
        ok("idempotent", write(adr) == "unchanged" and (adr / "README.md").stat().st_mtime_ns == before)
        ok("check-same", check(adr) == 0)
        (adr / "0001-short.md").write_text("---\ntitle: 0001 Short one\nstatus: accepted\n---\n# 0001 Short one, now with a clause\n\nbody\n")
        ok("check-frontmatter-drift", check(adr, quiet=True) == 1 and title_mismatches(adr)[0][0] == "0001-short.md")
        (adr / "0001-short.md").write_text("---\ntitle: 0001 Short one\nstatus: accepted\n---\n# 0001 Short one\n\nbody\n")
        (adr / "README.md").write_text(text.replace("| Short one |", "| Short |"))
        ok("check-index-drift", check(adr, quiet=True) == 1)
        ok("rewrite-repairs", write(adr) == "written" and check(adr) == 0)
    ok("repo-index", check(DEFAULT_DIR) == 0, "docs/adr/README.md is not what the files render")


def main(argv):
    adr_dir = DEFAULT_DIR
    if "--dir" in argv:
        adr_dir = pathlib.Path(argv[argv.index("--dir") + 1]).resolve()
    if "--selftest" in argv:
        selftest(); return 0
    if "--check" in argv:
        return check(adr_dir)
    print(f"adr-index: {adr_dir / 'README.md'} {write(adr_dir)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
