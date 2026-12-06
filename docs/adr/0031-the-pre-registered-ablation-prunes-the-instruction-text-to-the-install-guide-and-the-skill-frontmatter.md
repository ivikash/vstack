---
title: 0031 The pre-registered ablation prunes the instruction text to the install guide and the skill frontmatter, and the data code read from prose becomes code
date: 2026-12-06
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0031 The pre-registered ablation prunes the instruction text to the install guide and the skill frontmatter, and the data code read from prose becomes code

## Context
ADR 0030 left 740 judgment claims in the instruction files and fixed, before any run, how their fate would be decided. The protocol: two tasks with 10-point rubrics and probes, three conditions (A full text, B domain only, C minimal root), three replicates each, a leak audit of what the agent opened, blind grading by two judges of another model family. The rule: "drop the larger text set unless its median rubric score beats the smaller set by at least 2 points over 3 replicates, and a file never opened in any replicate is deleted regardless". The run of 12/06/2026 is recorded in `docs/ablation/results/2026-12-06.md`. Its medians were A 8.0, B 8.5, C 9.0 on task 1 and A 8.0, B 7.0, C 7.0 on task 2. No larger set cleared the bar on either task. Fifteen instruction files were opened by no replicate. The full text made every A replicate fix the engine selftest instead of its task on task 1 and cut prose outside the registered path list on task 2. Two findings were about code, not prose: `promo-lint.py` read its trait-word list from `house-rules.md` at run time, so the lint failed every document once the file was gone, and `engine-selftest.py` broke on any second example workflow.

## Decision
- The rule is applied as registered. Deleted: every skill body below its frontmatter, every other skill file except the glossary, `docs/RULES.md`, `docs/ARCHITECTURE.md`, `harness/README.md`, `evals/README.md`, `docs/vault.sample.json`, and every README section except `## Define: install and write your first workflow`, `## Commands` and the `## License` notice. 203,907 bytes of instruction text, 227,930 to 23,817 bytes in scope. Records stay: `docs/decisions/`, `docs/ablation/`, `skills/leadership-writing/glossary.md`, `docs/adr/`.
- Data that code read from prose is code: `TRAIT_BANLIST`, `TRAIT_WORDS` and `TRAIT_CLAIM_PHRASES` in `scripts/promo-lint.py`, `PROMO_LINT_HOUSE_RULES` kept as a file override.
- No check is weakened by the deletion. `check.sh loop` checks the engine (prompt template pass rules, `vstack check` refusing `min_passes` 1 and `max_passes` 6 live, the contract refusing a short `gate.md`). `check.sh rules` checks README's named groups and subcommands. `scope.json` lists no root README section, and a section added back is checked for unreviewed claims.
- The rendered prompt names no deleted file: the writer reads its `SKILL.md`, the gate reads its `SKILL.md` and `extra_checklists`, the countable rules are named as code.
- Two recurring failure modes are tests, not prose. `engine-selftest.py second-workflow`: a second example workflow must not break the selftest, red on the old selftest. `harness-allow`: the claude harness command allows the engine's own `check-run` and `record`, which 6 of 9 task-1 dry runs could not run.
- The task-2 wave was rerun on conditions cut from `bb7c01d` because every A and B replicate at `f18215a` opened the registration file and read its rubric. The voided nine runs are kept in the results file. A registration file must never sit in a worktree the agent under test can read: the next registration goes in a commit the conditions are not cut from, or the conditions remove it.

## Consequences
- The writer prompt now carries a skill's name and description and the task, and nothing else from the skills. The dry runs of B and C met the contract that way (rubric 8 in 5 of 6). What this does to document quality on a real writing run was not measured: both tasks were repository-engineering tasks. A writing-task ablation is the open question before this part is relied on.
- An instance that symlinks these skills gets frontmatter-only skills on the next pull. Instance checklists named in `gate.extra_checklists` and instance writer briefs are untouched by this ADR.
- Reversing this means restoring the deleted files from `f18215a` and the previous `check.sh loop` and `rules` groups, and moving the trait list back out of `promo-lint.py`. Superseding it means a new ADR that names this one.

## Enforced by
`scripts/check.sh loop`, `rules`, `promo-lint`, `engine` (`second-workflow`, `harness-allow`), `agent-text`.

## Source row
`decisions.md` rows dated 2026-12-06 (ablation task 1, ablation task 2, deletion set A−B, deletion set B−C, never-opened set).
