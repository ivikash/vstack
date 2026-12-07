---
title: 0031 A pre-registered prune names the task classes that exercise every file in scope, the 12/06/2026 result is recorded and nothing is pruned
date: 2026-12-07
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0031 A pre-registered prune names the task classes that exercise every file in scope, the 12/06/2026 result is recorded and nothing is pruned

## Context
The ablation registered in `docs/ablation/PREREGISTRATION.md` ([ADR 0030](0030-agent-facing-prose-is-inventoried-classified-and-pruned.md)) ran on 12/06/2026 with two tasks: add a workflow with a new connector and land a draft through the gate, and fix a reported mistake end to end with records. Both are repository-engineering tasks. The pre-registered rule has two clauses: drop the larger text set unless its median beats the smaller by 2 points, and delete regardless any file never opened in any replicate. Applied to the 18 valid replicates, clause 2 named fifteen files: `docs/ARCHITECTURE.md`, `harness/README.md`, `skills/leadership-writing/rationalizations.md`, `skills/write-exec-update/format.md`, `skills/write-promo-doc/rubric-TEMPLATE.md`, `skills/write-talent-card/template.md`, `skills/write-work-summary/template.md`, the bodies of `gather-evidence`, `leadership-writing`, `rewrite`, `rewrite-and-validate`, `score-gate`, `write-talent-card` and `write-work-summary`, and `docs/ablation/PREREGISTRATION.md` itself, which is a record and was already kept. With the pairwise clause the prune came to 33 items and 203,907 bytes, committed on `cos/2026-12-06-agent-text-prune` (39f661f, records 07e2d70).

The merge was held. The production writing workflows of the private instance (talent card, work summary, exec update and the 28 workflows built on it, People Pulse nightly, promo doc) load exactly those skill bodies and templates: the rendered writer prompt reads `<skills_dir>/leadership-writing/house-rules.md` and `<skills_dir>/<writer_skill>/SKILL.md` and every file it names next to it, and the gate reads the gate skill and its checklist, through `~/.kiro/crew/skills` to `~/.agents/skills` to `vstack/skills`. No writing task ran in the ablation, so `never opened` measured which files the two engineering tasks reach, not whether the text earns its context window in the runs that read it. The results file said so under Uncertain. The owner ruled on 12/07/2026: "Keep all fifteen, record the result only".

## Decision
- Nothing is pruned on the 12/06/2026 result. Every file the rule named stays as it is at `002839d`.
- The result is the record. `docs/ablation/results/2026-12-06.md` carries a dated Disposition section that closes the pre-registration with `result recorded, no prune applied`. The existing text of the results file and of the pre-registration does not move.
- The branch `cos/2026-12-06-agent-text-prune` stays unmerged by this ruling and is not deleted. It is the reversible record of what the rule would have removed. Its own records commit carries an ADR numbered 0031 that is superseded by this file and never enters `main`.
- Rule for the next pre-registration: a prune rule names the task classes that exercise every file in scope (an engineering task for the repository files, a writing run per writer skill for the skill bodies and templates, a gate run for the checklist and format files). A file that no registered task class exercises is out of scope for that prune, whatever the leak audit shows. A clause of the kind `never opened is deleted regardless` applies only inside the files its task classes reach.

## Consequences
- The 740 J claims keep their context-window cost until an ablation whose tasks include a writing run per writer skill is registered and run.
- A later prune of the skill bodies needs a new pre-registration dated after this ADR that lists its task classes per file, and a results file whose Disposition names which files were in scope.
- Reversing this ruling means merging `cos/2026-12-06-agent-text-prune` after such an ablation, with a new results file, never on the 12/06/2026 result.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
Review of `docs/ablation/PREREGISTRATION.md` against this ADR before the registration commit of the next ablation. No script checks it yet.

## Source row
`decisions.md` row dated 2026-12-07 (the prune ruling).
