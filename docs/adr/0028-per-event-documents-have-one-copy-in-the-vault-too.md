---
title: 0028 Per-event documents have one copy in the vault too: folders listed live, one copy at record time
date: 2026-12-06
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0028 Per-event documents have one copy in the vault too: folders listed live, one copy at record time

## Context
ADR 0026 gave every rolling document of `documents.json` and every ADR one deterministic copy in the notes vault. A workflow that lands one document per event (a one-pager per ask, a talent card per report per cycle, a promotion draft per candidate, an OpsWin per tracker row, a weekly update per week, a sync-meeting doc per meeting) never lists its documents in `documents.json`: the document system's folder is the list. On 12/06/2026 the owner asked whether all those Chorus documents were synced to Obsidian as well and ruled that the backup must be easy, deterministic and usable by everybody who uses this package. Eight one-pagers, seventeen talent cards, sixteen promotion drafts, six OpsWins, the weekly updates, eleven sync-meeting docs and one deck had no vault copy.

## Decision
- `vault.json` gains `folders`, a list of `{chorus_folder_id, vault_subfolder, kind}`. `vstack vault sync` lists each folder live through the read connector's tool with `list_args` (following `next_cursor` pages) and writes every prose document to `<folder>/<vault_subfolder>/<title>.md`, the same sorted frontmatter as a rolling copy plus `workflow: <kind>` and the sub-folder slug appended to `tags`.
- `docs` may hold objects `{id, subfolder, kind, title}` for a single per-event document (a deck, one weekly update). `title` may be left out when the document sits in a configured folder, since the listing supplies it.
- One document has one copy. An id named statically (rolling or `docs`) is never written again from a folder listing, and `exclude` applies everywhere. Two titles that give one note name both take ` (<doc id>)` after the title, so the result never depends on listing order and the vault keeps its basenames unique.
- Each sub-folder is pruned the way ADR 0027 prunes the document folder: a copy the plan no longer names, carrying the mirror's own pointer, is removed and reported. A folder whose listing failed keeps every copy that run, since nothing there is known to be an orphan. Non-prose rows (spreadsheets, canvases) are left out, the read connector cannot return their markdown.
- `vstack record` reads the landed document id from `result.json` `landed`: a nested `doc_id`, a `url` or a string in the `doc_url` shape, or a bare id. When the id is not a rolling document and folders are configured, the hook lists the folders, finds the document and writes that one copy at once. A document in no configured folder is reported and not written.
- The engine still writes the vault clone only. Pushing stays with the instance's batch.

## Consequences
- A new one-pager reaches the vault the moment its run is recorded, without waiting for the next full sync.
- The number of vault files follows the Chorus folders. An instance that mirrors large folders should watch the size its vault syncs to a phone.
- The listing shape is Chorus's `list-content` reply (`docs[]` with `doc_id`, `title`, `doc_type`, `next_cursor`). A second document system needs the field names made configurable, noted as a shortcut in `vault_list_folder`.
- Reversing this means removing `folders`, the `subfolder` handling in `vault_plan_full` and the seven new behaviours of `scripts/vault-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/vault-selftest.py` landed-id, folders, folders-idempotent, folders-prune, folders-check, record-event and record-foreign: a paged fake listing lands under the sub-folders with the id suffix on a collision, a non-prose row, an excluded id and a rolling document are left out, the second sync writes nothing, a removed document loses its copy while a hand note and an unlisted folder keep theirs, `check` is `same`, and `record` on a run that landed a new per-event document creates that one copy. Run by `scripts/check.sh vault`.

## Source row
`decisions.md` row dated 2026-12-06 (per-event documents in the vault).
