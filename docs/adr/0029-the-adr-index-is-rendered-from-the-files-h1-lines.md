---
title: 0029 The ADR index is rendered from the files' H1 lines: nothing cut, nothing written twice
date: 2026-12-06
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0029 The ADR index is rendered from the files' H1 lines: nothing cut, nothing written twice

## Context
`docs/adr/README.md` was written by the private instance's ADR generator as a side effect of every private regeneration, from each file's frontmatter `title:`. Records 0025 and 0028 carried a cut title in the file (`A reusing run never refreshes the gather cache`) while the committed index carried the full one (`...: the cache clock measures the last real gather`), so every private run flipped the two rows and left this checkout dirty. On 12/06/2026 four workers restored the same two rows by hand. A generator that writes a target nobody asked for, from a source that disagrees with the committed result, is not idempotent and nobody owns the drift.

## Decision
- The engine owns its index: `scripts/adr-index.py` renders `docs/adr/README.md` from the ADR files. The first `# ` heading of each file, with its `NNNN ` number dropped, is the title in full. Nothing is cut and nothing is read from another file.
- The frontmatter `title:` is that H1. `--check` fails when the two disagree, because the vault mirror shows the frontmatter field and the index shows the H1, and one decision would then carry two names.
- The renderer compares before it writes and writes zero bytes when the index already matches, so a second run never moves a byte or an mtime.
- An instance generator calls `scripts/adr-index.py --dir <engine>/docs/adr` only when that run wrote a public record or was asked with `--engine-index`. A private regeneration never touches the engine checkout.
- The two cut titles in 0025 and 0028 were corrected in the files. The committed index was right and did not move.

## Consequences
- A record whose title is edited in the file is picked up by the next render, and a hand edit to the index alone fails `scripts/check.sh adr-index`.
- A new public record needs one render, `python3 scripts/adr-index.py`, before its commit, or the check names the missing row.
- Reversing this means removing `scripts/adr-index.py` and the `adr-index` group of `scripts/check.sh` together with the instance generator's call.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/adr-index.py --selftest` (first-write, h1-is-title, long-title-whole, legacy-h1-kept, idempotent, check-same, check-frontmatter-drift, check-index-drift, rewrite-repairs, repo-index) and `--check`, run by `scripts/check.sh adr-index`.

## Source row
`decisions.md` row dated 2026-12-06 (ADR index drift).
