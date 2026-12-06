---
title: 0025 A reusing run never refreshes the gather cache: the cache clock measures the last real gather
date: 2026-12-03
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0025 A reusing run never refreshes the gather cache: the cache clock measures the last real gather

## Context
The GATHER stage of every rendered prompt opens with the cache rule: when `<cache>/last-evidence.json` is newer than `cache.ttl_hours`, reuse it, otherwise fetch. The DIFF stage then read "Then copy evidence.json to last-evidence.json", on every run.

A workflow on a 30-minute cron lowered its cache to 20 minutes so that each wake would read its sources. On 12/03/2026 the 01:45Z wake gathered fresh and finished at 01:57Z. The 02:15Z wake found the cache 18 minutes old, reused it, and then copied its evidence.json over the cache as the DIFF stage told it to. The copy gave the cache a new mtime although nothing had been gathered. Two faults compounded: a cache that only has to be younger than the cron step is still reused when the gather itself takes a third of the step, and a reusing wake renewed the cache clock, so a stale cache could renew itself on every wake that followed.

## Decision
- The rendered DIFF stage copies evidence.json to `last-evidence.json` only when the run fetched fresh evidence.
- A run that reused the cache leaves `last-evidence.json` untouched, content and mtime. The age the GATHER stage compares against `cache.ttl_hours` is always the age of the last real gather, never the age of the last run.
- The bound an instance sets on `cache.ttl_hours` is its own: the engine keeps hours as the unit and the instance proves its cadence with its own test. The instance that found this sets the cache under the cron step minus its longest gather.

## Consequences
- A wake that reuses the cache produces an empty diff and lands the same document, and the next wake sees the true age of the evidence.
- The worker still performs the copy. The engine states the condition in the prompt and the self-test proves the prompt states it. A contract check on the cache file's mtime is not added here: the run directory does not record whether the gather fetched or reused, and adding that record is a wider change than this fault needs.
- Reversing this means restoring the unconditional copy in `PROMPT` stage 2 and removing the cache-clock behaviour of `scripts/engine-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py` cache-clock: the rendered DIFF stage names the fresh-only copy and tells a reusing run to leave `last-evidence.json` untouched. Run by `scripts/check.sh engine`. Red on 4318a53 (the DIFF stage copies the cache on every run).

## Source row
`decisions.md` row dated 2026-12-03 (gather cache clock), and the private instance's `context/slack-inbox/decisions.md` row 16
