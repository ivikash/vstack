---
title: 0023 A workflow runs its own counting script inside the contract: draft_contract.checks
date: 2026-12-01
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0023 A workflow runs its own counting script inside the contract: draft_contract.checks

## Context
A `draft_contract` rule is a regex: `must_match` hits once, `must_not_match` never hits. That covers a header, a column order, a banned word, an empty cell. It does not cover a rule that counts across rows or reads a second file: every person on a roster owns one row in one table and at least one flagged row in another, and the status line's counts agree with what the tables show. A writer brief promised that coverage for a weekly per-person report and nothing checked it, so a report with two bare 'No activity' cells and no sources passed `check-run` and landed, and a complete report was called complete on nobody's evidence.

The engine already runs two scripts on a draft as part of the contract: `scripts/promo-lint.py` for every promotion-document writer and `scripts/style-check.py` with the instance's rules JSON. Both are the engine's own scripts. An instance had no way to add a countable rule of its own without a regex.

## Decision
- `draft_contract.checks` is a list of `{script, why, args?}`. `verify_contract` runs each as `python <script> <draft.md> [args...]` after the regex rules, through `check_draft_checks`. Exit 0 is met. On a non-zero exit every stdout line becomes one unmet item prefixed with the script name, the same shape as a style finding, so `vstack check-run` prints it and `vstack record` counts it in `contract_unmet`. A script that is missing is itself one unmet item, never a silent pass.
- `${instance}` expands in `script` and `args`, the same way it does in every other workflow field.
- `vstack check` fails a rule whose script does not exist once `${instance}` expands, and a rule with no `why`. A renamed or deleted script cannot drop a counted rule without the instance failing its own invariants.
- The rendered prompt lists each check under the Done-means block and tells the writer to run it inside the gate loop, so the writer and the engine read the same findings.
- The script is the instance's: it may read the roster, the previous draft, or any private file. The engine knows only the path, the arguments and the exit code.

## Consequences
- A rule that counts rows, or reads two tables against a third file, is enforced instead of remembered, with the same red-or-green evidence a regex rule has.
- Scripts run with the engine's interpreter and the engine's permissions. The instance owns what they do, and `vstack check` only proves they exist. An instance that ships a slow script slows every `check-run` and `record` of that workflow.
- The two engine scripts (promo-lint, style-check) keep their own hooks and gates. This decision adds a third path for the instance, it does not move them.
- Reversing this means removing `check_draft_checks`, the `checks` key in the schema, the `check` validation and the `script-checks` behaviour of `scripts/engine-selftest.py` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py` script-checks: a rule with a script that exists passes `check` and renders into the Done-means block with `${instance}` expanded, a draft the script rejects makes `check-run` exit 1 with the script's line as an unmet item, a draft it accepts adds no item, a missing script and a rule with no `why` each fail `check`. Run by `scripts/check.sh engine`. Red on fdf8bf0 (the selftest stops at the Done-means render, the old engine ignores the key).

## Source row
`decisions.md` row dated 2026-12-01 (counting checks), and the private instance's `context/people-pulse/decisions.md` row 39
