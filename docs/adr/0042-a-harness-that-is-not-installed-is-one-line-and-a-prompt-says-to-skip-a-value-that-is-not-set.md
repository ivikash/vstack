---
title: 0042 A harness that is not installed is one line, and a prompt says to skip a value that is not set
date: 2026-12-30
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0042 A harness that is not installed is one line, and a prompt says to skip a value that is not set

## Context
`run` starts the program of the harness the caller names. On a machine without that program the command ended in a traceback, and the smoke test of `doctor` said only that the dry run printed no result. A new manager could not tell what to install.

ADR 0041 lets a workflow read an optional team value that is unset as `(not set)`. A prompt then showed `(not set)` where a channel or a search term stands, and no line told the agent what to do with it.

## Decision
- **A missing harness.** Before `run` starts a harness, it looks for the program of that harness on the path. When the program is not there, `run` prints one line that names the program and the harness, says to install it or to use `--harness print`, and exits 1.
- **The smoke test.** `doctor` makes the same test before the dry run of the smoke test. Its `smoke-test` line then carries that sentence.
- **The rule in the prompt.** A prompt that shows `(not set)` carries one more rule above `Done means`. It says to skip the search, the channel or the step that needs the value. It says to name in the result what was skipped. It forbids `(not set)` as a name, a query or an address.
- **Every other prompt is the same bytes.** A prompt that shows no `(not set)` gains no line.

## Rejected
- Leaving the reference out of the prompt when the value is unset. The sentence around it would then read as if nothing stood there, and the agent could not report the gap.
- A rule in each workflow of a pack. Every pack would write it again, and a new workflow would forget it.
- Catching the error of the operating system after the start. The line would then depend on the words of the operating system.

## Consequences
- A one-root instance and an instance that holds every value behave as before.
- A pack need not write a rule about unset values. Its workflows must still read well with `(not set)` in place.
- The table of harness programs in `bin/vstack` gains a row with each new harness.
- Reversing this means removing `missing_harness`, `NOT_SET_RULE` and the behaviour `harness-missing`.
- Superseding this decision means a new ADR that names this one, never an edit here.
