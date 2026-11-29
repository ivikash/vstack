---
title: 0021 Reflect skips superseded runs and refuses to file a suspect edit ratio
date: 2026-11-29
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0021 Reflect skips superseded runs and refuses to file a suspect edit ratio

## Context
Stage 7 (`vstack reflect`, ADR 0003, span and markup fixed by ADR 0020) reads a landed document back 24 h after landing and turns the differences from the run's draft.md into contract proposals, mistakes rows, deletion counts and auto-applied `must_not_match` rules. The second scheduled pass, 11/29/2026, scored 233 runs while the owner was away and nobody had edited a document. It filed 915 proposals, marked 607 applied, appended 336 mistakes rows across four workflows and auto-applied about two thousand lines of `must_not_match` rules into five workflow files. The instance reverted the whole sweep.

Two causes, read from the reflect ledger against the run ledger:

- 211 of the 233 runs were superseded. A document of the per-person kinds is re-landed by every later run of the same workflow (review rounds, a shape change, a corrected intro): one document had eight landings in 35 hours. `reflect --due` listed every landing older than 24 h with no reflect file, so each older run's draft was diffed against the newest run's text. The difference between two drafts of one section reads as the owner rewriting the section whole: owner_edit_ratio 1.0 on 174 of the 211, every differing block a filed rule, and the same regex from the sibling runs of one document repeated and auto-applied.
- The remaining 22 runs were the newest landing of their document. 15 had a ratio under 0.02 (read-back artifacts, a separate class). 7 had a ratio of 1.0: five documents of one kind rewritten by a later worker outside a run, one whose read-back was another document, one with no document id at all. A ratio that high is never an owner's hand. The engine filed from them all the same.

## Decision
- `superseded_by(rows, run_id, workflow, doc_id, heading)`: a run is superseded when the run ledger holds a later landed run (not a dry run, not no-publish, a document id present) of the same workflow on the same document whose draft's first `## ` heading equals this run's, or either side has no heading. Later means a greater run id: the id carries the start time, a re-landing copies `started` from the run it replaced. A rolling document's later run writes a new section under its own heading, so it supersedes nothing.
- `reflect --due` records a superseded run itself (`reflect-<age>.json` status `superseded` with `superseded_by`, one `reflect.jsonl` line with the same two fields and no ratio) and lists it to no worker, so the document is never read back for a run that no longer owns its section. `reflect <run_dir>` on a superseded run writes the same record and scores nothing. `--dry-run` prints the status and writes nothing.
- `REFLECT_SUSPECT_RATIO = 0.5`: a diff whose owner_edit_ratio is at or above it is recorded as `suspect` (`reflect-<age>.json` keeps the diff and a note naming the ratio and the threshold, the `reflect.jsonl` line carries status and ratio), the scorecard's owner_edit_ratio is left alone, and nothing is filed or auto-applied. The threshold is a constant in `bin/vstack` and named in RULES.md. Half the characters of a section changed means the comparison base is wrong (a stale draft, a read-back of another section, a document rewritten outside a run), not that the owner rewrote half of a document the writers produce for a reader with little time.
- `reflect` expands `${instance}` in `record.post_record` the way `record` does. The scheduled pass logged exit 2 from every post-record hook because the literal `${instance}` reached the shell.

## Consequences
- A re-landed document is scored once, from its newest run. The older runs' drafts stay in their run dirs as history, with a reflect file that names the run that replaced them.
- A document rewritten by a later worker outside a run, or a read-back of the wrong document, no longer teaches the contract anything. The suspect record is the signal a reader follows up on.
- An owner who does rewrite more than half of a section is also recorded as suspect and files nothing. The proposals the engine would have filed from such a rewrite were never worth having: a rewrite that large is a new document, and the contract learns it from the owner's words, not from a diff.
- The 15 low-ratio filings from the newest runs (an untrusted-content tag the reader appended, an escaped asterisk, a truncated sources line) are read-back artifacts the span and markup rules do not cover. Not addressed here.
- Reversing this means changing `superseded_by`, `REFLECT_SUSPECT_RATIO`, the `--due` branch and the reflect-superseded and reflect-suspect behaviours of `scripts/engine-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py` reflect-superseded (an older landing of the same section is superseded by the newer one, a later run writing a new section of the rolling document supersedes nothing, `--dry-run` writes nothing, the real run writes status `superseded` with no ratio in the reflect file, the scorecard and the ledger line, files no proposal, and `--due` records it and lists only the two live runs) and reflect-suspect (a read-back sharing almost nothing with the draft is status `suspect` with ratio at or above 0.5, `would_file` all zero, scorecard untouched, no proposal, no mistakes row, no workflow change, the ledger line carries the status), run by `scripts/check.sh engine`. Both fail on the engine before this commit (the function is missing, the ratio 1.0 fixture filed). Replayed over the 233 run dirs of 11/29/2026 in a scratch copy of the ledger with `--dry-run`: 211 superseded, 7 suspect, 15 ok, 0 filed from the 218.

## Source row
`decisions.md` row dated 2026-11-29 (superseded runs and the suspect ratio), and the private instance's `context/factory/decisions.md` row 93, 11/29/2026
