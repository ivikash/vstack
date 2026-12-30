---
title: 0040 A command that is given an instance exports it to the programs it starts
date: 2026-12-30
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0040 A command that is given an instance exports it to the programs it starts

## Context
ADR 0037 split an instance into a private folder and a pack. A script that ships in a pack finds its own code beside itself. It finds the people, the team file and the state of one manager in the private folder, which it reads from `$VSTACK_INSTANCE`. The engine starts such scripts in three places: a `draft_contract.checks` rule inside `check-run`, the post-record step, and the harness of a run. It passed them the environment of the shell that called it. A caller who wrote `--instance <folder>` and never exported the name gave the script no private folder. A check script of a pack then read the pack as if it were the private folder. It judged a draft with no team values and passed or failed for the wrong reason.

## Decision
- **The export.** A command that is given `--instance <folder>` sets `VSTACK_INSTANCE` to the absolute path of that folder in its own process, before it does anything else. Every program the command starts inherits it.
- **What it leaves alone.** A command with no `--instance` changes nothing. `$VSTACK_INSTANCE` of the shell is read as before. `doctor` still builds the environment of a declared check itself.
- **Which value wins.** `--instance` wins over a `$VSTACK_INSTANCE` the shell already holds, as it already did for the command itself.

## Rejected
- Passing the folder to each check script as an argument. Every script of every instance would need a new parameter, and the post-record command is one shell line.
- Deriving the folder from the workflow path when there is no `--instance`. A pack workflow named by its path has no private folder to derive.
- Writing the folder into `meta.json` of the run for scripts to read. A script that runs outside a run folder would not find it.

## Consequences
- A one-root instance behaves as before. Its scripts sit in the folder `--instance` names, so the name they read is the folder they already used.
- A prompt is the same bytes: no reference reads the environment.
- A script of a pack can rely on `$VSTACK_INSTANCE` whenever the engine was called with `--instance`.
- Reversing this means removing five lines after the argument parse in `bin/vstack` and the behaviour `check-instance-env`.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
- `scripts/engine-selftest.py` behaviour `check-instance-env`: a check script that reads `$VSTACK_INSTANCE` gets the folder of `--instance` when the calling shell never set the name.

## Source row
`decisions.md` row dated 2026-12-30 (a command that is given an instance exports it).
