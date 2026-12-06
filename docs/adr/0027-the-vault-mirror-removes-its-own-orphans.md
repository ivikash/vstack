---
title: 0027 The vault mirror removes its own orphans
date: 2026-12-06
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0027 The vault mirror removes its own orphans

## Context
ADR 0026 made every landed document and every ADR one deterministic copy in the notes vault, overwritten in place. On 12/06/2026 two branches took the same ADR number, one was renumbered, and the vault kept the copy of the old number beside the copy of the new one. A mirror that only writes leaves a stale note for every renamed or renumbered source, and the index note stops naming it, so the orphan is both wrong and invisible.

## Decision
- After a full sync, the mirror removes, in each folder it owns (`<folder>` and `<adr_folder>/<label>/`), every `.md` the plan no longer names whose frontmatter says `kind: ai-artifact` and whose `document:` pointer starts with the mirror's own prefix (`<source> ` for documents, `<label> adr` for records).
- A note without that pointer is never touched: a note the owner wrote into the folder by hand, or another writer's, stays.
- Each removal is reported as `state: removed` and, with `--json`, under `removed`, so the instance's batch can delete the same keys wherever the vault syncs.
- The one-document refresh after `vstack record` writes only and prunes nothing. Only a full `vstack vault sync` removes.

## Consequences
- A renumber or rename leaves no stale copy after the next sync, and a second sync removes nothing.
- A document taken out of `documents.json` or listed in `exclude` loses its vault copy on the next sync. That is the intent: the vault mirrors the plan.
- Reversing this means removing `vault_prune` and the `prune` behaviours of `scripts/vault-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/vault-selftest.py` prune and prune-idempotent: a renamed record and an excluded document lose their copies, a hand-written note and another writer's note in the same folders stay, the index names only the new record, the second sync removes nothing. Run by `scripts/check.sh vault`.

## Source row
`decisions.md` row dated 2026-12-06 (vault mirror orphans).
