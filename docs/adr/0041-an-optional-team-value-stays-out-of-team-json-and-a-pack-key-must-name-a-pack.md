---
title: 0041 An optional team value stays out of team.json, and a pack key must name a pack
date: 2026-12-30
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0041 An optional team value stays out of team.json, and a pack key must name a pack

## Context
ADR 0038 lets a pack ask its questions through `setup.json`. A question that is not required may be left empty, and setup then stores nothing. A workflow of the pack that names that key as `${team.<key>}` then failed `check`, and a render stopped before the prompt. So a pack stored a filler word under every such key, and a prompt read the filler as a value. A new manager could not tell a set value from a filler.

ADR 0037 reads the pack from the `pack` key of `team.json`. Any folder that exists was accepted, a parent folder and the private folder itself included. A typing mistake passed `check` as a pack with no workflow.

A first run on a new machine also stopped at the skills. Doctor printed one line per missing skill and no line said what to run.

## Decision
- **An optional value.** A key that a question of the pack's `setup.json` stores, where the question is not `required`, is optional. When `team.json` lacks it, `${team.<key>}` reads as `(not set)` in every command. The file is never changed.
- **Doctor names it.** `doctor` prints one `warn team-keys` line per unset optional key, with the key and the question. `workflow-keys` no longer fails on such a key.
- **Every other key is as before.** A key that a required question stores, or that no question stores, still fails `check` and `doctor` when a workflow names it and `team.json` lacks it.
- **The pack marker.** `check` fails when the `pack` key names a folder that holds neither a `setup.json` nor a `workflows` folder, and when it names the private folder itself.
- **The skills line.** After the lines of the missing skills, `doctor` prints one more `FAIL skills` line with the `vstack link-skills` command that links them from the engine checkout into the folders that lack them.

## Rejected
- Storing an empty text under the key. A prompt would then hold a sentence with a hole in it, and doctor could not tell an empty answer from a missing one.
- Letting a pack declare a default text per key. The filler word came back under another name.
- Requiring `setup.json` alone as the marker. A pack with workflows and no questions is a pack under ADR 0038.
- Linking the skills inside `setup`. Setup writes only inside the private folder, and a skill folder is outside it.

## Consequences
- A one-root instance and an instance that holds every key behave as before. A prompt is the same bytes.
- A pack must ask a question for every optional value a workflow names. A value nobody asks for stays an error.
- A workflow must read well with `(not set)` in the place of an optional value.
- Reversing this means removing `unset_optional_keys`, `check_pack_marker` and the last skills line in `bin/vstack`, and the behaviours `optional-team-value` and `pack-marker`.
- Superseding this decision means a new ADR that names this one, never an edit here.
