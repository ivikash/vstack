#!/usr/bin/env python3
"""Turn the `**name**` marks of linkedin.src.md into Unicode bold and write linkedin.txt.

  python3 format_post.py <output folder>

The source keeps plain letters, because the style checker and a screen reader read plain letters. The
network shows no markdown, so the copy the owner pastes carries the item names as mathematical
sans-serif bold letters and digits. Every other character is written as it is. Exit 1 when the source
is missing or a `**` mark is left unpaired.
"""
import re
import sys
from pathlib import Path

SOURCE = "linkedin.src.md"
TARGET = "linkedin.txt"
MARK = re.compile(r"\*\*(.+?)\*\*")

UPPER, LOWER, DIGIT = 0x1D5D4, 0x1D5EE, 0x1D7EC  # sans-serif bold A, a and 0


def bold(text):
    """The same text with A to Z, a to z and 0 to 9 as sans-serif bold. Other characters stay."""
    out = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(chr(UPPER + ord(ch) - ord("A")))
        elif "a" <= ch <= "z":
            out.append(chr(LOWER + ord(ch) - ord("a")))
        elif "0" <= ch <= "9":
            out.append(chr(DIGIT + ord(ch) - ord("0")))
        else:
            out.append(ch)
    return "".join(out)


def unbold(text):
    """The reverse of bold(): sans-serif bold letters and digits back to plain ones."""
    out = []
    for ch in text:
        o = ord(ch)
        if UPPER <= o < UPPER + 26:
            out.append(chr(ord("A") + o - UPPER))
        elif LOWER <= o < LOWER + 26:
            out.append(chr(ord("a") + o - LOWER))
        elif DIGIT <= o < DIGIT + 10:
            out.append(chr(ord("0") + o - DIGIT))
        else:
            out.append(ch)
    return "".join(out)


def format_source(source_text):
    """The text of linkedin.txt for a source text. Raises ValueError on an unpaired `**`."""
    post = MARK.sub(lambda m: bold(m.group(1)), source_text.rstrip("\n"))
    if "**" in post:
        line = next(i for i, l in enumerate(post.split("\n"), start=1) if "**" in l)
        raise ValueError(f"{SOURCE} line {line}: a ** mark has no partner")
    return post + "\n"


def main(argv):
    if len(argv) != 2:
        print("usage: format_post.py <output folder>", file=sys.stderr)
        return 2
    folder = Path(argv[1])
    src = folder / SOURCE
    if not src.is_file():
        print(f"format_post: {src} not found", file=sys.stderr)
        return 1
    try:
        post = format_source(src.read_text(encoding="utf-8"))
    except ValueError as e:
        print(f"format_post: {e}", file=sys.stderr)
        return 1
    (folder / TARGET).write_text(post, encoding="utf-8")
    names = len(MARK.findall(src.read_text(encoding="utf-8")))
    print(f"format_post: wrote {folder / TARGET} ({names} name(s) in Unicode bold)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
