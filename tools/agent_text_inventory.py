#!/usr/bin/env python3
"""Inventory of the unstructured agent-facing text in this repository.

Walks every file an agent reads as instruction before acting (the scope manifest
`tools/agent-text/scope.json` names them), splits the prose into claims (a sentence, bullet or
table row that tells an agent to do or not do something) and classifies each claim into exactly
one of three classes:

  R  restates code or types          -> delete, cite the code
  E  mechanically enforceable        -> write the enforcer, prove it red then green, delete the prose
  J  irreducible judgment            -> keep only if concise, candidate for the ablation

The class comes from `tools/agent-text/decisions.csv` when a row there matches the claim (file and
excerpt), else from the heuristics in `classify()`. The `reviewed` column says which.

Commands

  scan      write tools/agent-text/inventory.csv and print the totals (default)
  check     exit 1 when a root instruction file (scope.json `root_files`) holds a claim that is not
            a reviewed J claim of one sentence (under 40 words), or a decisions.csv row still names a
            claim it says was deleted. This is what keeps the root files from growing prose back.
  selftest  the extractor and the classifier on fixed inputs

Standard library only. No model calls.
"""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "agent-text"
EXCERPT = 120

DIRECTIVE = re.compile(
    r"\b(must|never|always|do not|don't|does not|should|shall|only|refuse[sd]?|required|forbidden|"
    r"not allowed|at least|at most|exactly|no more than|under \d|every|each|none|nothing|is not|are not|"
    r"cannot|can't|may not|no [a-z]+ (is|are)|fails?|blocker|instead|before|after)\b",
    re.I,
)
IMPERATIVE = re.compile(
    r"^(\*\*)?(read|write|run|use|keep|add|record|check|put|treat|name|cite|quote|delete|remove|verify|fetch|"
    r"land|draft|report|stop|refuse|apply|follow|start|open|copy|mark|list|count|return|save|rewrite|scan|"
    r"compare|confirm|include|exclude|lead|prefer|avoid|skip|hold|ask|tell|set|append|commit|push|pass|fail|"
    r"flag|note|label|classify|say|state|print|leave|hand|pin|wait|reuse|cut|drop|strip|search|pull|gather|"
    r"turn|rank|order|show|edit|fix|replace|file|send|post|create|generate|render|read back|do|cross-check|"
    r"look|find|take|give|place|map|match|group|merge|split|sort|choose|pick|select|decide|judge|score|"
    r"grade|rate|measure|compute|derive|expand|close|finish|end|begin|bring|carry|move|walk|iterate|loop|"
    r"re-run|rerun|re-read|reread)\b",
    re.I,
)
ENFORCER = re.compile(
    r"(check\.sh|vstack check\b|check-run|verify_contract|promo-lint|promo_lint|style-check|style_check|"
    r"--selftest|pre-commit|gen-estate|gen-adr|gen-roster|gen-documents|gen-doc-glossary|\.schema\.json|schema/|"
    r"test_[a-z_]+\.py|selftest|engine-selftest|trigger-eval|draft_contract|must_match|must_not_match|"
    r"invariant \d|`vstack [a-z-]+` (refuses|fails|requires|checks|prints|writes|appends)|unittest|pytest)",
    re.I,
)
MECHANICAL = re.compile(
    r"(\b\d+ (words?|lines?|passes|chars?|characters|days?|hours?|sections?|rows?|columns?|sentences?|items?|"
    r"bullets?|paragraphs?|points?|replicates?)\b|MM/DD/YYYY|YYYY-MM-DD|\bISO\b|\bexactly\b|\bat least\b|"
    r"\bat most\b|\bno more than\b|\bunder \d|\bsemicolons?\b|\bem[- ]dash(es)?\b|\bfirst line\b|\blast line\b|"
    r"\bone line\b|\bthree lines\b|\bfrontmatter\b|\bregex\b|\bnever (send|post|push|delete|fetch|share|react|"
    r"edit|resolve|comment|create|overwrite|replace|drop|run|call)\b|\bdo not (send|post|push|delete|fetch|share|"
    r"edit|overwrite|replace)\b|[\w./-]+\.(md|json|py|sh|jsonl|csv)\b|\bgit (push|commit|add)\b|\bexit [01]\b|"
    r"\bbranch\b|\bcommit\b|\bfile ?name\b|\bheading\b|\btitle\b|\btable\b)",
    re.I,
)
SHAPE = re.compile(
    r"(\b\d+ (words?|lines?|passes|chars?|characters|sections?|rows?|sentences?|bullets?|paragraphs?)\b|"
    r"MM/DD/YYYY|YYYY-MM-DD|\bsemicolons?\b|\bem[- ]dash(es)?\b|\bone line\b|\bthree lines\b)",
    re.I,
)
WORD = re.compile(r"[A-Za-z0-9][\w'/.-]*")


def words(s):
    return len(WORD.findall(s))


def excerpt(s):
    """The first EXCERPT characters, cut at a word boundary so a truncated word never forms a new token."""
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) <= EXCERPT:
        return s
    cut = s[:EXCERPT]
    return cut[: cut.rfind(" ")] if " " in cut else cut


def sentences(text):
    """Split a prose unit into sentences, keeping abbreviations and decimals together."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z`*\"(\[])", text)
    return [p.strip() for p in parts if p.strip()]


def is_claim(sentence):
    s = sentence.strip().lstrip("*-• ").strip()
    if words(s) < 3:
        return False
    if s.startswith(("|", "![", "<", "http")):
        return False
    if DIRECTIVE.search(s) or IMPERATIVE.match(s) or SHAPE.search(s) or "MUST" in s or "NEVER" in s:
        return True
    return False


def classify(sentence):
    """Heuristic class and the reason. A decisions.csv row overrides this."""
    if ENFORCER.search(sentence):
        return "R", "names an enforcer that exists"
    if MECHANICAL.search(sentence):
        return "E", "has a countable or pattern shape"
    return "J", "judgment"


def md_units(path, text):
    """Yield (line_no, unit_text) for a markdown file: bullets with their continuation lines, table
    rows, paragraphs and the frontmatter description. Fenced code is skipped."""
    lines = text.split("\n")
    i, n = 0, len(lines)
    in_fence = False
    if lines and lines[0].strip() == "---":
        j = 1
        while j < n and lines[j].strip() != "---":
            m = re.match(r"^description:\s*(.+)$", lines[j])
            if m:
                yield j + 1, m.group(1)
            j += 1
        i = j + 1
    buf, buf_line = [], 0

    def flush():
        nonlocal buf, buf_line
        if buf:
            yield_text = " ".join(x.strip() for x in buf)
            buf = []
            return buf_line, yield_text
        return None

    while i < n:
        line = lines[i]
        if line.strip().startswith("```"):
            in_fence = not in_fence
            f = flush()
            if f:
                yield f
            i += 1
            continue
        if in_fence:
            i += 1
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            f = flush()
            if f:
                yield f
            i += 1
            continue
        if stripped.startswith("|"):
            f = flush()
            if f:
                yield f
            if not re.fullmatch(r"\|[\s|:-]+\|", stripped):
                yield i + 1, " ".join(c.strip() for c in stripped.strip("|").split("|"))
            i += 1
            continue
        if re.match(r"^\s*([-*•]|\d+[.)])\s+", line):
            f = flush()
            if f:
                yield f
            buf, buf_line = [re.sub(r"^\s*([-*•]|\d+[.)])\s+", "", line)], i + 1
            i += 1
            while i < n and lines[i].startswith((" ", "\t")) and lines[i].strip() and not re.match(r"^\s*([-*•]|\d+[.)])\s+", lines[i]):
                buf.append(lines[i])
                i += 1
            f = flush()
            if f:
                yield f
            continue
        if not buf:
            buf_line = i + 1
        buf.append(line)
        i += 1
    f = flush()
    if f:
        yield f


def json_units(path, text, field_patterns):
    """Yield (line_no, text) for every string value whose dotted path matches one of the patterns."""
    data = json.loads(text)
    pats = [re.compile(p) for p in field_patterns]
    lines = text.split("\n")

    def line_of(value):
        needle = json.dumps(value)[1:-1][:40]
        for k, l in enumerate(lines):
            if needle and needle in l:
                return k + 1
        return 0

    def walk(o, p):
        if isinstance(o, dict):
            for k, v in o.items():
                yield from walk(v, f"{p}.{k}")
        elif isinstance(o, list):
            for v in o:
                yield from walk(v, p + "[]")
        elif isinstance(o, str) and any(pt.search(p) for pt in pats) and " " in o:
            yield line_of(o), o

    yield from walk(data, "")


def shell_units(path, text, var_regex):
    """Yield (line_no, text) for the quoted message literals of a shell script, by one regex or a
    list of them, each capturing the literal in group 1 (the cron messages of a setup script).
    shortcut: a literal that spans lines is read up to its first line end, upgrade when a message
    needs to be classified past that."""
    rxs = [re.compile(r) for r in ([var_regex] if isinstance(var_regex, str) else var_regex)]
    for k, l in enumerate(text.split("\n")):
        for rx in rxs:
            m = rx.search(l)
            if m and m.group(1).strip():
                yield k + 1, m.group(1)
                break


def load_scope():
    scope = json.loads((DATA / "scope.json").read_text())
    files = []
    seen = set()
    for entry in scope["include"]:
        for g in entry["globs"]:
            for p in sorted(ROOT.glob(g)):
                if not p.is_file():
                    continue
                rel = p.relative_to(ROOT).as_posix()
                if any(re.search(x, rel) for x in scope.get("exclude", [])) or rel in seen:
                    continue
                seen.add(rel)
                files.append((rel, entry["role"], entry.get("json_fields"), entry.get("shell_message_regex")))
    return scope, files


def record_ranges(scope, rel):
    """Line ranges of an instruction file that are records kept by owner ruling (scope.json
    record_sections: {file: [heading, ...]}), counted in bytes and never classified."""
    heads = scope.get("record_sections", {}).get(rel)
    if not heads:
        return []
    return root_ranges({"root_files": [{"file": rel, "sections": heads}]}).get(rel, [])


def load_decisions():
    f = DATA / "decisions.csv"
    rows = []
    if f.exists():
        with f.open(newline="") as fh:
            rows = list(csv.DictReader(fh))
    by_key = {}
    for r in rows:
        by_key[(r["file"], excerpt(r["excerpt"]))] = r
    return rows, by_key


def claims_of(rel, role, json_fields, shell_rx, skip_ranges=()):
    p = ROOT / rel
    text = p.read_text(errors="replace")
    nbytes, nlines = len(text.encode()), text.count("\n") + 1
    out = []
    if role != "instruction":
        return nbytes, nlines, out
    if rel.endswith(".json"):
        units = json_units(p, text, json_fields or [])
    elif rel.endswith(".sh"):
        units = shell_units(p, text, shell_rx or r'^\s*\[[^]]*\]="(.*)"\s*$')
    else:
        units = md_units(p, text)
    for line, unit in units:
        if any(a <= line <= b for a, b in skip_ranges):
            continue
        for s in sentences(unit):
            if is_claim(s):
                out.append((line, s))
    return nbytes, nlines, out


def scan(write=True):
    scope, files = load_scope()
    decisions, by_key = load_decisions()
    rows = []
    totals = {}
    seen_keys = set()
    for rel, role, jf, srx in files:
        skip = record_ranges(scope, rel)
        nbytes, nlines, claims = claims_of(rel, role, jf, srx, skip)
        if skip:
            lines_all = (ROOT / rel).read_text(errors="replace").split("\n")
            kept = sum(len(("\n".join(lines_all[a - 1:b])).encode()) for a, b in skip)
            rec = totals.setdefault("record", {"files": 0, "bytes": 0, "lines": 0, "claims": 0, "R": 0, "E": 0, "J": 0, "bytes_R": 0, "bytes_E": 0, "bytes_J": 0})
            rec["bytes"] += kept
            rec["lines"] += sum(b - a + 1 for a, b in skip)
            nbytes -= kept
        t = totals.setdefault(role, {"files": 0, "bytes": 0, "lines": 0, "claims": 0, "R": 0, "E": 0, "J": 0, "bytes_R": 0, "bytes_E": 0, "bytes_J": 0})
        t["files"] += 1
        t["bytes"] += nbytes
        t["lines"] += nlines
        for line, s in claims:
            ex = excerpt(s)
            key = (rel, ex)
            seen_keys.add(key)
            d = by_key.get(key)
            if d:
                cls, why, reviewed = d["class"], d["enforcer_or_reason"], "yes"
            else:
                cls, why = classify(s)
                reviewed = "heuristic"
            t["claims"] += 1
            t[cls] += 1
            t["bytes_" + cls] += len(s.encode())
            rows.append({"file": rel, "line": line, "excerpt": ex, "class": cls, "enforcer_or_reason": why, "reviewed": reviewed, "words": words(s)})
    gone = [d for d in decisions if (d["file"], excerpt(d["excerpt"])) not in seen_keys]
    if write:
        DATA.mkdir(exist_ok=True)
        with (DATA / "inventory.csv").open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["file", "line", "excerpt", "class", "enforcer_or_reason", "reviewed", "words"])
            w.writeheader()
            w.writerows(rows)
    return scope, files, rows, totals, decisions, gone


def print_totals(files, rows, totals, decisions, gone):
    print(f"{'file':70} {'bytes':>7} {'lines':>5} {'R':>4} {'E':>4} {'J':>4}  role")
    per_file = {}
    for r in rows:
        per_file.setdefault(r["file"], {"R": 0, "E": 0, "J": 0})[r["class"]] += 1
    for rel, role, _, _ in files:
        p = ROOT / rel
        t = p.read_text(errors="replace")
        c = per_file.get(rel, {"R": 0, "E": 0, "J": 0})
        print(f"{rel[:70]:70} {len(t.encode()):7} {t.count(chr(10)) + 1:5} {c['R']:4} {c['E']:4} {c['J']:4}  {role}")
    print()
    for role, t in totals.items():
        print(f"{role}: {t['files']} files, {t['bytes']} bytes, {t['lines']} lines, {t['claims']} claims "
              f"(R {t['R']} / {t['bytes_R']} B, E {t['E']} / {t['bytes_E']} B, J {t['J']} / {t['bytes_J']} B)")
    reviewed = sum(1 for r in rows if r["reviewed"] == "yes")
    print(f"reviewed claims (a decisions.csv row): {reviewed} of {len(rows)}; decisions.csv rows: {len(decisions)}, "
          f"of which no longer in the tree (deleted or converted): {len(gone)}")
    by_status = {}
    for d in gone:
        by_status[d.get("status", "")] = by_status.get(d.get("status", ""), 0) + 1
    if by_status:
        print("  " + ", ".join(f"{k or 'unstated'}: {v}" for k, v in sorted(by_status.items())))


def root_ranges(scope):
    """{file: [(first_line, last_line), ...]} for scope.json root_files. A bare path is the whole file, an
    object {file, sections: [heading, ...]} is the lines under those headings up to the next heading of
    the same or a higher level (README sections addressed to agents, not the install guide)."""
    out = {}
    for entry in scope.get("root_files", []):
        if isinstance(entry, str):
            out[entry] = [(1, 10 ** 9)]
            continue
        lines = (ROOT / entry["file"]).read_text(errors="replace").split("\n")
        ranges = []
        for h in entry["sections"]:
            level = len(h) - len(h.lstrip("#"))
            for k, l in enumerate(lines):
                if l.strip() == h:
                    end = len(lines)
                    for m in range(k + 1, len(lines)):
                        if re.match(r"^#{1,%d} " % level, lines[m]):
                            end = m
                            break
                    ranges.append((k + 1, end))
        out[entry["file"]] = ranges
    return out


def in_root(ranges, rel, line):
    return rel in ranges and any(a <= int(line) <= b for a, b in ranges[rel])


def check():
    scope, files, rows, totals, decisions, gone = scan(write=False)
    bad = []
    roots = root_ranges(scope)
    for r in rows:
        if in_root(roots, r["file"], r["line"]):
            if r["reviewed"] != "yes":
                bad.append(f"{r['file']}:{r['line']} unreviewed claim (no decisions.csv row): {r['excerpt']}")
            elif r["class"] != "J":
                bad.append(f"{r['file']}:{r['line']} class {r['class']} claim still in a root file: {r['excerpt']}")
            elif r["words"] >= 40:
                bad.append(f"{r['file']}:{r['line']} J claim of {r['words']} words (limit 40): {r['excerpt']}")
    present = {(r["file"], r["excerpt"]) for r in rows}
    for d in decisions:
        if d.get("status") in ("deleted", "converted") and (d["file"], excerpt(d["excerpt"])) in present:
            bad.append(f"{d['file']} decisions.csv says {d['status']} but the claim is back: {excerpt(d['excerpt'])}")
    for b in bad:
        print("FAIL " + b)
    if bad:
        return 1
    print(f"agent-text ok ({len(roots)} root files hold only reviewed one-sentence J claims, "
          f"{sum(1 for d in decisions if d.get('status') in ('deleted', 'converted'))} deleted or converted claims stay gone)")
    return 0


def selftest():
    md = "---\nname: x\ndescription: Use when a manager needs a card. Never invent a metric.\n---\n# T\n\nA paragraph that tells. Dates are MM/DD/YYYY. The writer never fetches.\n\n- Read the rubric first and apply every rule.\n  continuation line\n- plain note\n\n| Rule | Enforced by |\n|---|---|\n| Every writer runs the gate | `scripts/check.sh loop` |\n\n```\nnever inside code\n```\n"
    units = list(md_units(Path("x.md"), md))
    texts = [u[1] for u in units]
    assert any("Never invent a metric" in t for t in texts), texts
    assert any(t.startswith("Read the rubric first") and "continuation" in t for t in texts), texts
    assert not any("inside code" in t for t in texts), texts
    assert any(t.startswith("Every writer runs the gate") for t in texts), texts
    claims = [s for _, u in units for s in sentences(u) if is_claim(s)]
    assert "Dates are MM/DD/YYYY." in claims, claims
    assert "The writer never fetches." in claims, claims
    assert "A paragraph that tells." not in claims, claims
    assert classify("Every writer runs the gate `scripts/check.sh loop`")[0] == "R"
    assert classify("Dates are MM/DD/YYYY.")[0] == "E"
    assert classify("Lead with the point the reader needs.")[0] == "J"
    js = '{"writer": {"extra_inputs": ["the template contract in x: it REPLACES the list"]}, "draft_contract": {"must_match": [{"pattern": "^#", "why": "title shape of the kind"}]}}'
    ju = list(json_units(Path("w.json"), js, [r"writer\.extra_inputs"]))
    assert len(ju) == 1 and "REPLACES" in ju[0][1], ju
    su = list(shell_units(Path("s.sh"), 'x=1\n  [people-pulse-daily]="vstack render a.json --harness kirocrew"\n', r'^\s*\[[^]]*\]="(.*)"\s*$'))
    assert su == [(2, "vstack render a.json --harness kirocrew")], su
    su2 = list(shell_units(Path("s.sh"), 'X_MSG="Do the thing. Never send."\nadd_cron "n" "k" "$(wf_cron w)" "$(wf_msg w \'Draft only, never post\')"\n', [r'_MSG="(.*)"\s*$', r"wf_msg [a-z-]+ '([^']*)"]))
    assert [u[1] for u in su2] == ["Do the thing. Never send.", "Draft only, never post"], su2
    assert words("one two three-four 5") == 4
    print("agent_text_inventory selftest ok")


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "scan"
    if cmd == "scan":
        scope, files, rows, totals, decisions, gone = scan()
        print_totals(files, rows, totals, decisions, gone)
        return 0
    if cmd == "check":
        return check()
    if cmd == "selftest":
        selftest()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
