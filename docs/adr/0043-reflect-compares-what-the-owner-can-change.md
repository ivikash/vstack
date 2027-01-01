---
title: 0043 Reflect compares what the owner can change, and never learns from the factory's own writes
date: 2027-01-01
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0043 Reflect compares what the owner can change, and never learns from the factory's own writes

## Context
Reflect reads a landed document back and takes every difference from the draft as the owner's correction (ADR 0003). The pass of 01/01/2027 on one instance filed four fact rows and counted 22 deletions while the owner had edited one document. The files of the runs showed four causes, and none of them is an owner edit the code could learn from as it stood:

- An image the writer draws on its own machine lands in the document store, and the store returns it under a path of its own, `/api/docs/<document id>/media/<hex digest>`. The draft block was counted as a deletion and the landed block as a new block. Over the recorded passes 155 deletions were an image line, and all 155 had a landed image with the same alt text in the same pass. At the third count reflect wrote a rule into the workflow that told the writer to stop drawing the image, and went on counting it each night (52 by 01/01/2027).
- A second workflow wrote cells into the section a first workflow had landed (a manager's columns in a weekly table). The first workflow's reflect read those cells as the owner's: two fact rows and one proposal. The second workflow's reflect compared its own small draft with the whole document and was suspect at ratio 1.0 in six of seven passes.
- A fact row cut both sides at 140 characters from character 0. Where the two sides differ later, the row read "X became X". That held for 169 of 552 recorded fact changes, so the row named no fact.
- A fact row went into the workflow's mistakes log with a fixed rule sentence ("every number, date and link is read from evidence.json, never typed. Check the source this one came from"). Reflect cannot tell the owner's hand from another writer's, so the sentence was wrong for every case above, and a line that only the working copy holds blocked the next update of that file.

## Decision
- `canon_images` runs on the landed blocks before the pairing. A landed block that is one image with a media target pairs with the first draft block not yet taken that is one image with the same alt text and a target that is no http address. Two images with one alt text pair in document order. An image whose http target differs, whose alt text differs, or that stands inside a paragraph is left as it reads.
- A deletion whose key a "do not write section" entry of the workflow names is marked `"learned": true` in the record. It moves no count, is not in `filed.deletions`, and never rewrites the workflow file.
- `fact_cells` cuts both sides of a fact change to `REFLECT_FACT_CUT` (140 characters, starting 40 before the first character that differs). A cut that does not start at character 0 opens with `... `. When the two cells are still equal no row is written, the change stays in the record, and one line on standard error names the run and the block.
- A fact change is a row of `context/<name>/reflect-facts.md`, with a status cell that opens as `open`. `vstack reflect --facts --instance <folder>` prints the open rows. Reflect no longer writes the mistakes log. A reader rules on a row and writes the mistake by hand.
- `sink.document.inside` names the workflow whose document this one lands in. Exactly one workflow owns a rolling title, and `vstack check` fails with one line that names the title and the files when two workflows name one title and none or more than one is the owner. The inner workflow has one of two shapes:
  - It writes cells into the outer workflow's section. `sink.document.columns` lists the table headers it writes under. Its own runs are recorded `not_compared` and file nothing, and `reflect --due` records them without a read-back. A run of the outer workflow that the inner one landed in afterwards is compared with those columns left out of both sides. With no columns declared, or with none of them in a table of the draft section, that run is `not_compared`.
  - It writes a section of its own. `sink.document.own_section` is true. The span cut of ADR 0020 already keeps the two apart, so reflect compares the runs of both workflows as it did before. `own_section` together with `columns` fails `vstack check`.
- Reflect reads workflow files only. When the file of the run's workflow, or another file that names the same title or the workflow, cannot be read, nothing is written, one line on standard error names the file, the printed status is `not_judged` and the exit is 0, so `reflect --due` lists the run again.
- `reflect-<age>.json` is written once more after the filing, so the run folder records `filed`. The key `mistakes` of `filed` and of `would_file` is now `facts`.

## Rejected
- Skipping the image by the "do not write section" rule alone. The rule was itself a false learning, and skipping by it would keep a sentence in the workflow file that says the owner deleted an image the owner never deleted.
- Writing no row when the cut texts are equal, with the cut left at character 0. The texts behind the seven equal rows on file all differ. The cut hid the difference.
- Refusing a comparison because two workflows write one document. A workflow that writes a section of its own is compared correctly by its span, and its read-back files real rows.
- Reading the list of documents of the instance to find the owner. That file is generated from the workflow files, and a reflect that depends on it stops when it cannot be read.

## Consequences
- An unedited document with one image scores 0 changes and ratio 0. Before, it scored one deletion, one new block and a ratio near 0.02.
- A real edit of a fact is one open row. The row shows both sides around the first character that differs. Each cell holds up to 140 characters of its side and starts 40 characters before that character, or at character 0 when the difference lies nearer to the start. A change that runs past that window is cut in the row, and a second change further on in the block is not in the row. The whole texts of both sides are in `reflect-<age>.json` of the run folder. A reader who rules on a row opens that file when the row does not show the fact.
- The cut starts at the first difference of any kind. When an earlier difference in the block is a wording edit, or two spaces against one, the row shows that difference, and the changed fact can lie outside both cells. The row is still written.
- A table row whose cell count is not its header's is left whole when the columns of an inner workflow are left out. A row with a bare pipe in a cell is such a row. A write of the inner workflow into it reads as a change of the owner.
- The order of an inner run and an outer run is the order of their run ids, which carry the start time. An inner run that started before the outer run and landed after it is not seen as inside the section.
- An owner edit inside a column an inner workflow declares is not seen in a section the inner workflow landed in. The inner workflow owns those cells.
- One file drawn twice in one document is two equal blocks, the class ADR 0022 names and leaves: the second copy pairs with the first and leaves one new block with no before text. It files nothing.
- A deletion is still counted once per pass, not once per document, so a key can reach three from two documents. Not addressed here.
- Reversing this means removing `canon_images`, `learned_keys`, `fact_cells`, `doc_owner`, `compare_plan` and the four behaviours of `scripts/engine-selftest.py` together, and restoring the mistakes row in `reflect`.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py`, run by `scripts/check.sh engine`:

- reflect-image: the media pair is 0 changes and ratio 0 through `reflect_diff` and end to end, the same pair the other way round still gives a deletion and a new block, an http target in the draft, another alt text and an image inside a paragraph stay changes, two images with one alt text pair in order, and one file drawn twice files nothing.
- reflect-learned: a workflow with no rule counts three deletions, a workflow that learned two keys (one cut at 80 characters) counts one, the record holds the two with `learned`, the workflow file keeps its bytes, `reflect-<age>.json` holds `filed`, and a rule for a section the draft does not hold prints nothing.
- reflect-fact-cut: a difference past character 140 shows in both cells behind `... `, an escaped pipe stays whole, a newline against a space gives two equal cells, the row lands in `reflect-facts.md` as `open` and not in the mistakes log, `--facts` prints it and prints nothing once it is read, and a fact change with equal cells writes no row and names the run and the block on standard error.
- reflect-inside: an outer run no inner run wrote into is compared whole, with an inner landing its declared columns leave both sides and an edit outside them is still seen, a later section of the outer workflow ends the reach of the inner run, the inner run is `not_compared` and `--due` records it, an inner workflow with no columns or with columns no table holds makes the outer run `not_compared`, an inner workflow with `own_section` leaves both workflows compared as before and fails `check` beside `columns`, a per-event document and a broken document list change nothing, two owners, no owner, an `inside` that names the wrong workflow or another title and a `columns` value that is no list each fail `check` with one line, and an unreadable workflow file gives `not_judged`, exit 0, no file and one line on standard error.

Red on 9b8dfcb: the selftest stops at reflect-span, on the key `facts` of `would_file`.

## Source row
`decisions.md` row dated 2027-01-01 (reflect learned from the factory's own writes), and the private instance's `context/factory/decisions.md` row of the same date
