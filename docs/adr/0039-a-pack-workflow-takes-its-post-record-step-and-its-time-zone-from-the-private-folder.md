---
title: 0039 A pack workflow takes its post-record step and its time zone from the private folder
date: 2026-12-30
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0039 A pack workflow takes its post-record step and its time zone from the private folder

## Context
ADR 0037 let managers share workflows in a pack, and ADR 0038 gave them `setup` and `doctor`. The first real pack showed four gaps. A workflow file of a pack still had to carry two things that belong to one manager. One is the command run after a record, such as a dashboard render. The other is the time zone of its schedule. `check` listed a README and an ignore file as overrides, because both folders held a file of that name. And `run` printed the post-record line before its JSON, so `doctor` read a failed post-record step as a smoke test with no result.

## Decision
- **The post-record step.** The command a run executes after it is recorded is `record.post_record` of the workflow. When the workflow has none, it is `post_record` of `team.json` of the private folder, with `${instance}`, `${data}` and `${team.<key>}` expanded. A workflow's own step wins and the private step does not run a second time. `run`, `record` and `reflect` read it through one function.
- **Reserved keys.** `pack` and `post_record` are the two keys of `team.json` the engine reads itself. Neither is a team value, neither reaches a prompt or the environment of a declared check, and `setup` refuses to store under either.
- **The post-record line.** `post_record: exit <n> (<command>)` goes to standard error. Standard output of `run` is one JSON object. `doctor` reads the smoke test from the last JSON object of the output.
- **The contract of `run`.** `run` judges the contract with the references of the workflow's config expanded, as `check-run` and `record` do. Before, a pattern that named `${config.<key>}` was judged as text, so the smoke test of such a workflow never passed.
- **The schedule.** `gen-cron` expands `${team.<key>}` in `trigger.cron` and `trigger.timezone`.
- **The time zone rule.** A pack asks every manager for a time zone with a `setup.json` question whose default is `${timezone}`. The question stores the answer under a key. `check` then refuses a workflow file of the pack that has a `trigger.cron` and whose `trigger.timezone` is not `${team.<that key>}`. The line names the workflow, the value wanted and the value found.
- **What the rule leaves alone.** A workflow file of the private folder and an instance with no pack are not read. Nor are a pack with no `setup.json`, a pack that asks for no zone, and a workflow with no schedule.
- **What setup prints last.** `setup.json` may hold `next`, a list of lines. `setup` prints each after its own `next: vstack doctor` line as `then: <line>`, with `${folder}` and `${pack}` filled in. A pack with no `next` ends as before, with the doctor command.
- **The override list.** `check` walks only `workflows/` and `context/` of the pack, the root files the engine reads through the lookup (`gate-policy.json`, `documents.json`, `mcp-servers.json`) and the two one-file patterns. Any other file that both roots hold is not an override.

## Rejected
- A new file in the private folder for the post-record command. `team.json` is already the one file a manager writes, and one reserved key costs no new file.
- Running the private step after the workflow's own step. A manager whose own workflows already render the dashboard would render it twice.
- A per-workflow post-record map in the private folder. No pack needs one yet.
- A zone default in the engine, such as the host zone when the workflow names none. A schedule would then change with the host that generates it.
- Refusing every literal zone in a pack. A pack whose managers share one zone asks no zone question and keeps its literal.
- Listing every file both roots hold. The list is read by a person, and a README in it hides the overrides that matter.

## Consequences
- An instance with one root and no `post_record` key behaves as before. Its prompts are the same bytes.
- A pack that asks for a time zone must write `${team.<key>}` in every scheduled workflow, or `check` fails for every manager of the pack.
- A file under another folder of the pack, such as a tools folder, is still found by `${instance}/<path>`. It is no longer listed when the private folder holds the same path. A pack keeps what a workflow reads under `context/`.
- A script that read `post_record:` from the standard output of `run` or `record` must read standard error.
- Reversing this means removing `post_record_of`, `json_tail`, `zone_key_of` and `check_team_zone` from `bin/vstack`, the reserved key, the `next` lines of setup and the five behaviours named below.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py`, run by `scripts/check.sh engine`: override-walk, private-post-record, cron-team-zone, run-json and setup-next. The first failed with four files listed as overrides. `scripts/check.sh two-roots` and `scripts/check.sh setup` run `example-two-roots/`, whose workflow takes its zone from `team.json`.

## Source row
`decisions.md` row dated 2026-12-30 (a pack workflow carries nothing of one manager).
