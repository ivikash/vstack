---
title: 0024 A compose-box write reads the box first and never replaces the owner's text
date: 2026-12-02
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0024 A compose-box write reads the box first and never replaces the owner's text

## Context
A chat draft connector lands a message in the compose box of a channel or direct message, where the owner reads it, edits it and presses send. A compose box holds one attached draft. The tool's default write replaces whatever is there, including a message the owner typed by hand, and says so only in its reply (`replacedExisting`, `previousText`).

On 12/02/2026 a workflow wrote eight such drafts. One box already held a message the owner had typed five days earlier. The write replaced it. The worker read the reply, noticed, and re-filed the owner's text in the Drafts list, so nothing was lost. The rule that would have prevented it lived nowhere: not in the connector entry, not in the rendered prompt, not in the contract. Six workflows share the connector, so any of them could do the same on any run.

## Decision
- A connectors.json entry may carry a `compose_box` guard: `read` (server, tool, args, match: how an entry of the read is recognised as the target's box), `keep_with` (the write arguments that file the draft beside the owner's text instead of over it) and `why`. `schema/connectors.schema.json` describes the block.
- When the sink connector carries the guard, the rendered LAND stage (`compose_box_text`) tells the worker to read every target box once before the first write. An empty box is written as before and recorded as `landed.compose_box[<target>] = {"state": "empty"}`. A non-empty box is never written with the default location: the draft goes out with `keep_with`, the record is `{"state": "kept", "kept": "<first 8 words of the owner's text>", "draft": "<returned id>"}`, and draft.md gains one Known Gaps line, `compose box kept: <the same words>`. A write whose reply reports a replaced draft is a contract failure, not a thing to repair afterwards.
- `check_compose_box` runs inside `verify_contract`, so `vstack check-run` and `vstack record` apply it. A live landing (result.json `landed` is an object) is unmet when `landed.replaced_existing` is present, when `landed.compose_box` is missing or empty, when a target named in `landed.drafts` has no entry, when a state is not `empty` or `kept`, or when a kept entry is not echoed in draft.md. A dry-run or no-publish landing (a path) and a connector with no guard are not checked.
- `check-run` and `record` load the instance connectors themselves (`connectors_of`), the same single-file lookup `--instance` already does for a run, so the guard needs no new flag.

## Consequences
- The rule is inherited: every workflow whose sink is the guarded connector gets the read-first LAND text and the contract check, with no edit to the workflow.
- The worker still performs the read and the write. The engine proves the record afterwards, it does not call the tool. A worker that skips the read cannot pass the contract without inventing a `compose_box` record, and a `replaced_existing` record is unmet whatever else it writes.
- Older run directories of guarded connectors that recorded `replaced_existing` or no `compose_box` become unmet when re-recorded. That is the true verdict for them.
- Reversing this means removing `compose_box_guard`, `compose_box_text`, `check_compose_box` and `connectors_of`, the schema block and the `compose-box` behaviour of `scripts/engine-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py` compose-box: with the guard on the example connector the LAND render names the read tool and the keep location, a result with `replaced_existing` and no `compose_box` is two unmet items, a kept entry with no Known Gaps line is one unmet item, a recorded and echoed box is met, a dry-run path is not checked, and a sink with no guard is not checked. Run by `scripts/check.sh engine`. Red on 7e4abf4 (the selftest stops at the LAND render, the old engine ignores the key).

## Source row
`decisions.md` row dated 2026-12-02 (compose box), and the private instance's `context/factory/decisions.md` row 95
