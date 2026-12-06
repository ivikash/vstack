---
title: 0026 Every landed document and every ADR has one deterministic copy in the notes vault
date: 2026-12-06
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0026 Every landed document and every ADR has one deterministic copy in the notes vault

## Context
The owner of an instance keeps a notes vault (a folder of markdown that syncs to a bucket and to phones). Until 12/06/2026 one landed document had a copy there, written by one bespoke script that copied one rendered file to one allowlisted path. The other fifteen rolling documents and every decision record of both repositories had no copy. A vault rebuilt from the bucket on a new machine therefore held one page of the factory's output and nothing of its decisions, and setting the copy up meant reading that script.

The owner's ruling on 12/06/2026 was that the backup to the vault must be easy to set up, deterministic, and usable by anyone who runs this package.

## Decision
- The engine owns the mirror. `<instance>/vault.json` (sample in `docs/vault.sample.json`) names the vault clone, the folder, the documents (`all` from documents.json, with `exclude`), the ADR folder, the read connector and its arguments, and the frontmatter keys the vault's own contract wants.
- `vstack vault init --path <vault> --folder <folder>` writes `vault.json`, creates the folder and prints the dry-run list of files a sync would write. `vstack vault sync` writes them. `vstack vault check` reports drift between the document system and the copies, exit 1 on any.
- One file per document: `<folder>/<title>.md`, the title from documents.json with the characters a filesystem or a wiki link refuses dropped, overwritten in place. The frontmatter is one sorted key block: `title`, `kind: ai-artifact`, `document: <system> <doc id> <url>`, `source` (the vault contract's writer key when the configured frontmatter names one, else the system), `workflow`, `generated` as `MM/DD/YYYY HH:MM UTC`, `status: landed`, plus the configured keys.
- The body is read through the connector the land stages read documents with, started on stdio by the engine, and cleaned of the reader's own lines (ADR 0022). When the document system cannot be read, the latest landed draft of that document is used and the copy says `status: landed-from-draft`.
- Same inputs give byte-identical files apart from `generated`, which is compared out, so `generated` says when the content last changed and a second run writes zero bytes and moves no mtime.
- Every ADR of the instance (`adr/`) and of the engine (`docs/adr/`) is mirrored to `<adr_folder>/<label>/<label> ADR <file>`, with one index note per label, the vault's keys winning over the record's `realm` and `area`, the record keeping its title, date, status and tags.
- `vstack record` refreshes the copy of the document the run landed in, never fatally.
- The engine writes the clone only. Pushing the clone wherever it syncs is the instance's own batch, which runs `vstack vault sync` between its pull and its push. No second independent writer.

## Consequences
- A new machine rebuilds the vault copies from the two repositories, the document system and three commands.
- A document whose vault copy must live elsewhere (the instance's one earlier copy) is listed in `exclude`, so basenames stay unique in the vault.
- Reversing this means removing the `vault` subcommand, `vault_after_record` and `scripts/vault-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/vault-selftest.py`: filename determinism, frontmatter shape, init dry run, idempotence (second run writes zero bytes), two empty vaults get byte-identical files, draft fallback, check drift, record refresh. Run by `scripts/check.sh vault`.

## Source row
`decisions.md` row dated 2026-12-06 (vault mirror), and the private instance's `context/factory/decisions.md` row of 12/06/2026 that supersedes its one-file limit.
