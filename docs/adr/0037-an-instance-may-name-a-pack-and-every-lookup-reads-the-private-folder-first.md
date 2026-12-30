---
title: 0037 An instance may name a pack, and every lookup reads the private folder first
date: 2026-12-30
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0037 An instance may name a pack, and every lookup reads the private folder first

## Context
An instance was one folder. It held the workflows, their context folders, the rules, the scripts and the files about the people of one team. A second manager who wanted the same workflows had to copy the whole folder, people files included, and edit paths by hand. Nothing in the engine could name a file as shared or as private.

Sharing needs three layers: this engine, one shared pack with no people data, and one private folder per manager. Five facts of the engine at `fc66332` stood in the way.

- `${instance}` meant one directory and was passed at eight call sites.
- `check` derived the instance from the workflows folder, so it could not see a second folder.
- The lock parser took the last word of the whole file. A second line would have been read as the engine pin.
- `connectors*.json` and `glossary*.md` had to match exactly one file in one folder.
- `render` took a path only. A workflow that was not there ended in a traceback.

## Decision
- **The pack pointer.** `team.json` in the private folder holds `"pack": "<dir>"`. The path is absolute, starts with `~`, or is relative to the private folder. An instance without that key is one root and behaves as it did. A pack that is named and missing stops the command with one line (`roots_of`).
- **The lookup order.** Every lookup under the instance reads the private folder first and the pack second. That covers workflow files, sample twins, `connectors*.json`, `glossary*.md`, `gate-policy.json`, `documents.json`, `mcp-servers.json`, rules files, checklists and the scripts of `draft_contract.checks`. A private file of the same relative path replaces the pack file. Nothing is merged.
- **`${instance}` with two roots.** `${instance}/<path>` is a lookup (`overlay`). It expands to the private path when the private folder holds it. Else it expands to the pack path when the pack holds it. Else it expands to the private path, so a file a run creates is never written into the pack. A full stop that ends a sentence is not part of the path. `${instance}` with no path after it is the private folder.
- **`${data}`.** It is always the private folder, for run-time state and people files. In an instance with one root `${data}` and `${instance}` are the same directory.
- **`${team.<key>}`.** It is a value of `team.json`, to any depth. The `pack` key is the pointer and is not a team value. `expand` and `resolve_config` did not change: the values are one more entry of the names they already read (`ref_env`). `check` prints one line per workflow and missing key, and `render` stops at pre-flight.
- **The override list.** `vstack check` on an instance with a pack prints `pack: <dir>` and one `override <path>` line per pack file the private folder replaces (`overrides`). A private connectors or glossary file under another name is listed with the file it stands in for. `vstack.lock` and `team.json` belong to each root and are never an override.
- **The lock.** `vstack.lock` holds `vstack <commit>` and may hold `pack <commit>`. A line whose first word is `pack` pins the pack. The engine pin is the last word of the rest of the file, which is what a lock of one line gave (`lock_pins`). A pack checkout at another commit prints a warning in the form of the engine warning.
- **A workflow by its id.** `render` and `run` take a workflow id as well as a path (`workflow_path`). The id is looked up as `workflows/<id>.json` in the roots. A path under the private folder whose file only the pack holds finds the pack file. A workflow nobody holds is one line that names the id and the folders searched, with exit 1.
- **The commands of the prompt.** The prompt of a pack workflow adds `--instance <private folder>` to its `check-run`, `record` and `style-check` lines, and `gen-cron` does the same. A workflow the private folder holds finds both roots from its own path and renders the same bytes as before.

## Rejected
- A merged view of symlinks, as `new-workflow --out` builds. The prompt would name paths in a temporary folder, a new file would land in the view, and an override would be silent.
- Two named roots with every reference rewritten to `${pack}` or `${data}`. That is one change across every workflow of a live instance. The lookup order moves one workflow at a time.
- The pack path on the lock line. The lock is the list of commits a dry run was made against. The path says where a folder is, which `team.json` already does for the team.
- A third small file for the pointer alone. The private folder needs `team.json` for its team values, so the pointer costs one key and no file.
- Merging the connectors of the two roots. The private file replaces the pack file as every other file does, and `check` lists it.
- Rewriting every expanded path that starts with the private folder. `${data}` paths and literal text would be rewritten too.

## Consequences
- On a private instance of 38 workflows, `vstack check` prints the same bytes before and after, and all 38 rendered prompts are identical with run ids normalised. With one workflow, its sample and its context folder moved into a pack, 37 prompts are identical. The prompt of the moved workflow differs in five lines, each of which names a moved file.
- `data` and `team` are names the engine expands, as `instance` is. A workflow string that held `${data}` as text for another program, a shell variable in `record.post_record` for one, is expanded now.
- `team.json` at the root of an instance is the engine's file. A file of that name that is not a JSON object stops the command.
- `${instance}` kept in a config value and joined to a path later is the private folder. A pack workflow writes `${instance}/<path>` in full where it wants the lookup.
- The lookup is by path. A directory that both roots hold expands to the private one, and the pack's other files in it are reached by their full paths.
- The engine never writes into the pack. `reflect` files its rows under the private folder and adds a rule only to a workflow file the private folder holds.
- A pack workflow rendered by its path with no `--instance` is an instance of one root, the pack. The id, or `--instance`, gives both roots.
- Reversing this means removing the roots block of `bin/vstack` (`roots_of` to `inst_path`), `lock_pins`, `sample_twin` and `workflow_path`, and the six behaviours named below, together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py`, run by `scripts/check.sh engine`: two-roots, data-var, team-values, shadow-list, pack-lock and render-by-id. Each was red before its code was written. `check` counted 0 workflows. `${data}` and `${team.<key>}` reached the prompt as text. `check` named no pack and `lock_pins` did not exist. `render` of an id ended in a traceback on `fc66332`. `scripts/check.sh two-roots` runs `vstack check` and a dry render by id on `example-two-roots/`.

## Source row
`decisions.md` row dated 2026-12-30 (an instance may name a pack).
