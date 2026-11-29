---
title: 0022 Reflect canonicalises the read-back before the diff: reader lines and reader escapes are not edits
date: 2026-11-29
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0022 Reflect canonicalises the read-back before the diff: reader lines and reader escapes are not edits

## Context
After ADR 0021 the scheduled reflect pass scores a document once, from its newest run, and refuses a suspect ratio. The dry-run replay of the 233 runs of 11/29/2026 left 15 runs with status `ok` and ratios under 0.02 that would still have filed 13 rows (3 proposals, 9 mistakes, 1 deletion) on the next real pass, with the owner away and no document edited. Every one of the 13 came from what the reader adds to a read-back, not from the document:

- The document tool wraps what it returns in `<untrusted-content nonce=...>` and `</untrusted-content nonce=...>`. The worker copies the closing line into `landed-<age>.md`, on 14 of the 15 runs. When it trails the last paragraph with no blank line the paragraph becomes one block with it, and the nonce digits make `classify_block` call the paragraph a changed fact: 9 mistakes rows, one per promotion document, each saying the Sources paragraph changed a fact. As its own block it is a structure change that files nothing and still counts in the ratio.
- The reader escapes a bare markdown character of the document: `resource.attributes.*` comes back as `resource.attributes.\*`, `COUNT(*)` as `COUNT(\*)`. One architecture document: a wording proposal from a paragraph, and a table row counted as one deletion plus one structure change because its key no longer matched.
- The brief also named a truncated Sources line. The 15 landed files hold no line that is a strict prefix of a draft line (the one candidate is a table separator row, which `_norm` already collapses), and no truncation cap is known. No rule was written for it.

One class remains and is left alone on purpose: the store splits an italic run at a link boundary, so `*Figure 1: ..., [graph](u)*` comes back as `*Figure 1: ...,* *[graph](u)*` (2 wording proposals on one operational-wins document). It is a rendering of emphasis like ADR 0020, with a different shape, and gets its own decision when it recurs.

## Decision
- `canon_readback(landed, draft)` runs on the read-back side only, before the span cut and the diff. It drops the reader's own lines (`READER_LINE_RX`: a block id comment, which the prompt asks the worker to keep, and an `untrusted-content` opening or closing tag on a line of its own), and it undoes the five escapes the reader adds (`READER_ESCAPES`, `\*` `\_` `\[` `\]` `\#`) only where the draft itself contains no such escaped sequence. A draft that spells `\*` keeps it on both sides. The draft side is never rewritten.
- `reflect` applies it where the comment filter used to be, so the span, the classification, the proposed regex, the edit ratio and the filed before and after text never see a reader artifact.
- The rule is narrow by design: these two classes, as observed on the read-backs of 11/27/2026 and 11/28/2026. A truncation rule without a known cap and the italic split are named and not caught, so no equality is invented that the data did not show.

## Consequences
- The 15 ok runs of the 11/29/2026 replay now file 2 rows instead of 13, both from the italic split. Their ratios fall (the promotion documents from about 0.017 to about 0.014, the architecture document from 0.0121 to 0.0089, the four documents whose only artifact was the closing tag to 0.0).
- A paragraph the reader trails with the closing tag is no longer a changed fact, and a mistakes row that says "the Sources paragraph changed a fact" is a signal of a real edit again.
- An owner who types a literal `\*` into a document where the draft had `*` will have the edit read as no edit. The writers do not produce escaped markdown and the owner has not typed one, so this is accepted.
- Repeated identical blocks (a boilerplate line that appears under several stories) still pair the second copy with the first, leaving a structure change with no before text. It files nothing and only moves the ratio. Not addressed here.
- Reversing this means removing `canon_readback` and the reflect-readback behaviour of `scripts/engine-selftest.py` together, and restoring the comment filter in `reflect`.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py` reflect-readback: the wrapper as its own line and trailing the last paragraph gives 0 changes and ratio 0 through `reflect_diff` (and the same text without the step still gives a fact row, so the fixture reproduces the cause), the five escapes where the draft has the bare character canonicalise to the draft exactly, an escape the draft spells is kept and a bare character is never escaped, the block id comment is a reader line, and end to end `vstack reflect --dry-run` on a one-section run read back with the wrapper, the escapes and the comments is status `ok`, 0 changes, ratio 0, `would_file` all zero, while a real wording edit beside the artifacts is still the one change, with no escape and no tag in its after text. Run by `scripts/check.sh engine`. Red on fbab7b5 (the selftest stops at `canon_readback` missing, and the end-to-end fixture run with the fbab7b5 engine scores ratio 0.8068, status suspect, one each of wording, fact, structure and deletion). Replayed over the 233 run dirs of 11/29/2026 in a scratch copy of the ledger with `--dry-run`: 211 superseded, 7 suspect, 15 ok, 2 proposals, 0 mistakes, 0 deletions from the 15 (13 rows before).

## Source row
`decisions.md` row dated 2026-11-29 (read-back artifacts), and the private instance's `context/factory/decisions.md` row of the same date
