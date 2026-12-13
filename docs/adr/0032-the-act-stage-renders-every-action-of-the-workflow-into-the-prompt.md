---
title: 0032 The act stage renders every action of the workflow into the prompt, and check refuses act without actions
date: 2026-12-13
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0032 The act stage renders every action of the workflow into the prompt, and check refuses act without actions

## Context
A workflow can make side effects besides its landing: a private hold on the owner's own calendar, a draft in a compose box. An instance writes them as an `actions` block (a `note` and one entry per action with its connector, tool, `when` and the fields the action needs) and lists `act` in `stages.order`, after the gate and before the contract check.

The engine read neither. `render` wrote `gather.order`, the `gather.step_N` lines and `sink.ref` into the prompt and never the `actions` block, and no file under `bin`, `tools`, `harness` or `scripts` named it. On 12/13/2026 a run of such a workflow in a private instance received a prompt that held none of the three entries of its `actions` block. The gather order told the run there was an act stage. The run opened the workflow file itself to learn what the actions were. A run that does not think to open the file makes no action, or makes one from memory. The prompt also carried the runner contract of stage 0, which allows one write outside the run directory, the landing, so the prompt forbade the actions the workflow ordered.

## Decision
- The engine reads one name in `stages.order`, `act`. A workflow whose `stages.order` lists `act` and whose `actions` block names an action gets stage `4a. ACT` in its prompt, between `4. GATE` and `4b. CONTRACT CHECK`.
- Stage 4a carries the block whole, nothing summarised: the `note`, then each action in file order with its connector bound to the server and tool of `connectors.json` the way a source is bound, then `tool`, then `when`, then every other field as the workflow gives it. A string is rendered as written, `${...}` references expanded by the same pass as the rest of the workflow, backticks and braces kept. An object or a list is rendered as JSON. An action with no `when` reads `when: every run`. The key `note` is never an action.
- The runner contract of stage 0 names both kinds of write for such a workflow: the actions of stage 4a, each through the connector it names, and the landing of stage 5.
- A dry run and a no-publish run list the actions and order the run to make none, the same rule the landing follows.
- An action whose connector carries a `compose_box` guard ([ADR 0024](0024-a-compose-box-write-reads-the-box-first-and-never-replaces-the-owners-text.md)) renders the read-first rule beside it: read the box, write to an empty box, keep a box that is not empty.
- A workflow with no act stage renders byte for byte as before. The stage text and the second form of the runner contract are format fields that are empty or unchanged without one.
- `vstack check` refuses the two halves apart, one line per finding that opens with the workflow id: `act` in `stages.order` with no `actions` block, an `actions` block with no `act` in `stages.order`, an `actions` value that is empty, null or a note alone, an action that is not an object, an action with no namespaced connector, and `act` placed before `gate` or after `contract-check` or `land`. `run` and `render` run `check` on the workflow first, so a refused workflow renders no prompt.

## Consequences
- The prompt of a workflow with actions grows by the size of its `actions` block. On the private instance of 12/13/2026 two of 38 workflows changed and the other 36 rendered the same bytes in live, no-publish and dry-run mode.
- The act stage orders the actions and no contract check reads their result. `check-run` still reads the run directory for the landing only. A workflow that needs an action counted names a `draft_contract` rule on the line the action leaves in `draft.md`.
- The compose-box rule of an action is prompt text. `check_compose_box` reads `result.json` for the sink connector alone.
- `stages.order` stays the instance's own list. The engine does not render the other names in it and does not reorder its fixed stages from it.
- Reversing this means removing `act_text`, `check_act` and the two format fields of `PROMPT` in `bin/vstack` and the act-stage behaviour of `scripts/engine-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py` act-stage, run by `scripts/check.sh engine`: the stage sits between the gate and the contract check, every field of an invented `actions` block is in it, a workflow with no act stage renders the same bytes before and after an act stage came and went, and `check` prints one line for each of the refused shapes. Red on 6e802e4 (the rendered prompt has no stage 4a). `vstack check` invariant `check_act` in `bin/vstack`.

## Source row
`decisions.md` row dated 2026-12-13 (the act stage and its actions).
