---
title: 0033 A reference in a run prompt is expanded or declared, and check refuses the rest
date: 2026-12-13
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0033 A reference in a run prompt is expanded or declared, and check refuses the rest

## Context
A workflow names a value by a reference: `${config.<key>}` for a key of its own `config` block, `${instance}`, `${run_id}`, `${run_dir}`, `${harness}`. `render` expands them and writes the run prompt. A run works from that prompt alone ([ADR 0032](0032-the-act-stage-renders-every-action-of-the-workflow-into-the-prompt.md)).

On 12/13/2026 twelve of the 38 workflows of a private instance rendered a prompt that still held a `${config.<key>}` as text. Three causes, and the engine caught none of them.

- `expand` is one pass. A config value that itself holds a reference (a window text that names two files of the same config, a path built from another key) reached the prompt with the inner reference as text. Seven workflows.
- A workflow named a key its config does not define. `expand` leaves an unknown name as it stands and `check` did not read references. Four workflows, two keys.
- A workflow that runs once per person and per period has values no file holds. The instance wrote them as config keys with a placeholder text and described them in an `args` block the engine never read. Four workflows.

A run that meets a reference as text guesses the value or looks it up by its own judgement. `vstack new-workflow` had the same fault: it copied the source refs of the nearest workflow and none of the config keys those refs name, so the first prompt of a new workflow held references as text.

## Decision
- A config value is resolved to any depth before anything is expanded from it (`resolve_config`). Each key is resolved once, the keys it names first. A name that is not `config.<key>` inside a config value is expanded from the same names as everywhere else.
- A config value that names itself, directly or through another key, is not expanded and does not grow. Its reference stays as text and `check` reports it.
- Every place that expands a workflow uses the same step (`expand_cell`): `render`, `check-run`, `style-check`, `record`, the cache folder of `run` and the rolling title `check` compares.
- A workflow declares a value of the run in its `args` block, as an object with `what` (the value in plain words) and `from` (where the run gets it). Config does not define such a key. Its reference stays in the prompt as the name of the value, and the prompt carries a section `Values of this run`, after the stage 0 rules, with one line per declared value its text holds: the reference, `what`, and `Where this run gets it:` with `from`. The section tells the run to settle every value before stage 1 and to stop with a recorded gap when it cannot.
- The section lists only the values the prompt of that mode holds. A prompt that holds none has no section and is byte for byte what it was.
- An `args` entry that is a plain string stays legal. It describes an argument and declares nothing the prompt can carry.
- An empty config value expands to nothing, as before.
- `vstack check` renders every workflow as a live run, a dry run and a no-publish run, with no connector map and no glossary, and prints one line per workflow and name for every reference left in a prompt that `args` does not declare (`check_refs`): a key config does not define, a name nothing expands, a value that names itself, a key of an object value that is not there, an `args` entry that is a plain string. A declared value that config also defines is a finding too. `run` and `render` run `check` on the workflow first, so a refused workflow renders no prompt.
- `new-workflow` carries into the new config every key of the nearest workflow that the new workflow names, and the keys those values name.

## Rejected
- A second pass of `expand` over the prompt. Two levels would work and three would not, and a value that names itself would grow on every pass.
- Expanding a value of the run to its placeholder text. The prompt of the private instance then read as a path with a bracketed note in the middle of it, in up to 52 places, and never said where the run gets the value.
- A `render --set key=value` option that fills the value before the prompt is written. A scheduled job of the private instance renders one prompt and loops over the people, so one render has no single value to set. The option can be added beside this decision without changing it.
- Reading the references in the workflow file and not in the rendered prompt. A field no prompt carries would be a finding, and a field the prompt carries through a new render path would not.
- An escape form for a literal `${...}`. No workflow needs one today. A workflow that does is refused by `check` and the form is decided then.

## Consequences
- On the private instance of 12/13/2026 the engine change alone settles eight of the twelve workflows and `check` refuses the other four until the instance defines their two keys. With the instance change 28 of 114 prompts changed (38 workflows in three modes), all of them prompts of the twelve workflows, and 86 rendered the same bytes with run ids normalised.
- A workflow that held a reference to a key nobody defined no longer renders. That is the point of the check, and it is a hard stop for an instance that moves its pin without reading `vstack check` first.
- `check` renders each workflow three times. On 38 workflows it runs in under one second.
- A reference to an empty config value still leaves a hole in the prompt. The check does not read values. An instance that fills a key per run declares it in `args`.
- The glossary text is the organisation's own and is not read for references.
- Reversing this means removing `resolve_config`, `expand_cell`, `per_run_of`, `per_run_text`, `check_refs` and the `per_run` field of `PROMPT` in `bin/vstack` and the prompt-refs behaviour of `scripts/engine-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py` prompt-refs, run by `scripts/check.sh engine`: a reference expands in a source ref, a window text, `gather.order`, `draft_contract`, `writer.extra_inputs`, an action field and a list and an object inside an action, to three levels and through `${instance}`. An empty value expands to nothing. A declared value keeps its reference and is named in the section, in the modes whose prompt holds it. `check` prints one line and `render` stops for each refused shape. A workflow with no such reference renders the same bytes before and after. Red on f45ef40 (the nested reference reaches the prompt as text and `check` passes a typo of a key). The new-workflow behaviour of the same self-test is red without the carried keys. `vstack check` invariant `check_refs` in `bin/vstack`.

## Source row
`decisions.md` row dated 2026-12-13 (a reference in a run prompt).
