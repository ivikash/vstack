---
title: 0030 Agent-facing prose is inventoried, classified and pruned to the judgment claims, the ablation is pre-registered
date: 2026-12-06
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0030 Agent-facing prose is inventoried, classified and pruned to the judgment claims, the ablation is pre-registered

## Context
Every rule in this repository was supposed to have an enforcer, and most did. The prose kept growing anyway: `docs/RULES.md` carried 54 table rows that only repeated what `scripts/check.sh`, the selftests and `vstack check` already fail on, the README repeated the check groups and the seven invariants, `skills/write-promo-doc/SKILL.md` explained 36 rules that `scripts/promo-lint.py` counts, `house-rules.md` explained three style checks, and the gate rule `why-now-rollup` was countable but lived only in the checklist. Each repetition costs context window on every run and drifts from the code it describes. On 12/06/2026 the owner asked for an audit of all unstructured agent-facing text, its replacement with code, types, lints and tests where possible, and an empirical test of what text earns its place.

## Decision
- `tools/agent_text_inventory.py` is the inventory. `tools/agent-text/scope.json` names every file an agent reads as instruction (role `instruction`) and every record kept by owner ruling (role `record`, counted in bytes, never classified). The script splits prose into claims and classifies each as R (restates code or types, delete and cite the code), E (mechanically enforceable, write the enforcer, prove it red then green, delete the prose) or J (irreducible judgment, keep only if concise).
- `tools/agent-text/decisions.csv` is the per-claim ledger: file, excerpt, class, enforcer or reason, status (kept, deleted, converted) and commit. A row there overrides the heuristic class. `tools/agent-text/inventory.csv` is the current scan.
- The root instruction files (the README sections addressed to agents, `docs/RULES.md`) hold only reviewed J claims of one sentence under 40 words. `docs/RULES.md` lists the rules nothing enforces yet and nothing else.
- An E claim becomes code before its prose goes: `why-now-rollup` is now a `promo-lint.py` rule with a red-then-green proof in `check.sh promo-lint`.
- The ablation that decides the fate of the remaining J claims is pre-registered in `docs/ablation/PREREGISTRATION.md` (tasks, rubric, probes, three conditions, the prune rule, the leak audit, blind grading) in a commit that predates every result.

## Consequences
- A new rule written as prose in a root file fails `check.sh agent-text` until it has a decisions row, and a row that names an existing enforcer is refused there: the rule goes into code and the prose into one pointer sentence.
- A deleted claim that is pasted back fails the same check, which is how the prune holds.
- The skill files outside the root keep their heuristic classification until a reviewer adds decisions rows, and the counts per class in the inventory are the measure of what is left.
- Reversing this means removing `tools/agent_text_inventory.py`, `tools/agent-text/` and the `agent-text` group together, and restoring the prose from this commit's parent.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/check.sh agent-text` (`tools/agent_text_inventory.py selftest` and `check`), `scripts/check.sh promo-lint` (why-now-rollup red then green).

## Source row
`decisions.md` row dated 2026-12-06 (agent-facing prose audit).
