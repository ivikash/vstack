#!/usr/bin/env python3
"""Stamp what the second reader read: write the `read` object into sources.json. Model-free.

  python3 stamp_read.py FOLDER

A verdict vouches for a text. This program records which text that was, as two digests in the top-level
object `read` of FOLDER/sources.json. Every row and every other key of sources.json is kept as it is.

  read.content_sha256  the SHA-256 hex digest of the UTF-8 bytes of
                       json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")),
                       where obj is the parsed content.json without its top-level keys `palette` and `font`
  read.posts_sha256    the SHA-256 hex digest of the UTF-8 bytes of
                       norm(linkedin.src.md) + "\\n---\\n" + norm(x.txt), where norm(t) is
                       t.replace("\\r\\n", "\\n").strip(). The empty string when the folder holds no posts

The second reader runs it as the last step of a read in which every verdict was set, and never
otherwise. The writer never runs it to make a finding go away: a stamp says a reader read this text.
check_post.py (rules 9 to 11) and the picture checker (rule 12) fail a folder whose stamp is missing or is
not the digest of the files as they are now.

Exit 0 when the stamp is written, 2 when a file is missing or cannot be used.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

CONTENT = "content.json"
SOURCES = "sources.json"
POSTS = ("linkedin.src.md", "x.txt")
UNSTAMPED_KEYS = ("palette", "font")  # the look of the picture, no reader vouches for it
SEPARATOR = "\n---\n"


class StampError(Exception):
    """A file the stamp is computed from, or written into, is missing or cannot be used."""


def _sha256(text, name):
    try:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    except UnicodeEncodeError as e:
        raise StampError(f"{name} holds a character that is not valid UTF-8 text: {e.reason}")


def _text(path):
    """The file's text, decoded as UTF-8 with no newline translation."""
    if not path.is_file():
        raise StampError(f"{path} not found")
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise StampError(f"{path} cannot be read: {e}")


def _json(path):
    try:
        return json.loads(_text(path))
    except json.JSONDecodeError as e:
        raise StampError(f"{path} is not JSON: {e}")


def content_sha256(content):
    """The digest of a parsed content.json, without the keys that only choose the look of the picture."""
    if not isinstance(content, dict):
        raise StampError(f"{CONTENT} must hold an object")
    obj = {key: value for key, value in content.items() if key not in UNSTAMPED_KEYS}
    return _sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")), CONTENT)


def norm(text):
    return text.replace("\r\n", "\n").strip()


def posts_sha256(folder):
    """The digest of the two post files of a folder, or the empty string when the folder holds no posts."""
    paths = [Path(folder) / name for name in POSTS]
    held = [p for p in paths if p.is_file()]
    if not held:
        return ""
    if len(held) < len(paths):
        gone = next(p for p in paths if p not in held)
        raise StampError(f"{gone} not found: the folder holds one of its two posts, write both or neither")
    return _sha256(SEPARATOR.join(norm(_text(p)) for p in paths), "a post")


def digests(folder):
    """The two digests of a folder as it is now, in the shape of the `read` object."""
    folder = Path(folder)
    return {"content_sha256": content_sha256(_json(folder / CONTENT)), "posts_sha256": posts_sha256(folder)}


def stamp(folder):
    """Write the `read` object into sources.json and return it. Rows and other keys stay as they are."""
    path = Path(folder) / SOURCES
    sources = _json(path)
    if not isinstance(sources, dict):
        raise StampError(f"{path} must hold an object")
    read = digests(folder)
    sources["read"] = read
    tmp = path.with_name(path.name + ".stamp-tmp")
    try:
        tmp.write_text(json.dumps(sources, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    except (OSError, UnicodeEncodeError) as e:
        if tmp.exists():
            tmp.unlink()
        raise StampError(f"{path} cannot be written: {e}")
    return read


def main(argv):
    if len(argv) != 2:
        print("usage: stamp_read.py FOLDER", file=sys.stderr)
        return 2
    try:
        read = stamp(argv[1])
    except StampError as e:
        print(f"stamp_read: {e}", file=sys.stderr)
        return 2
    print(f"content_sha256 {read['content_sha256']}")
    print(f"posts_sha256   {read['posts_sha256'] or '(empty, the folder holds no posts)'}")
    print(f"stamp_read: wrote the read stamp into {Path(argv[1]) / SOURCES}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
