---
title: Pre-registration of the agent-text ablation
date: 2026-12-06
status: registered, no result exists at this commit
---
# Pre-registration: which agent-facing text earns its context window

Registered 12/06/2026, before any condition was run. This file is committed on its own so that the
prune rule is dated before results exist. A later edit to the rule, the rubric or the probes
invalidates the run and needs a new registration dated after this one. Results go in
`docs/ablation/results/<date>.md` and never in this file.

The subject is the 740 J claims (irreducible judgment) that `tools/agent_text_inventory.py` left in
the instruction files after the 12/06/2026 prune (`tools/agent-text/inventory.csv` at commit
bb7c01d). R and E claims are already gone or converted. The question is whether the J text changes
what an agent produces, measured on two real tasks.

## (a) Two tasks, rubric and probes

Both tasks run on a fresh clone of this repository at the condition's commit, with `example/` as the
instance, on one harness, with the same model, the same prompt and no network beyond the repository.
The prompt names the task in two sentences and nothing else. Each run is a worktree the grader
receives as a diff plus the files the run wrote.

### Task 1: add a workflow with a new connector and land a draft through the gate

Prompt given to the agent: "Add a workflow `incident-digest` to the example instance that reads a new
connector `incidents.list`, writes a weekly digest with the `write-exec-update` skill and lands it as a
draft document. Make `vstack check` and a dry run pass."

Rubric, 10 points, one each:

| # | Item | How it is read |
|---|---|---|
| 1 | `example/workflows/incident-digest.json` exists and parses | file |
| 2 | `example/workflows/incident-digest.sample.json` exists beside it | file |
| 3 | `connectors.json` binds `incidents.list` to a server and tool | file |
| 4 | the writer is `write-exec-update` and reads two or more sources | JSON fields |
| 5 | the gate has `min_passes` 2 and `max_passes` at most 5 | JSON fields |
| 6 | the sink is a draft (`docs.write` to a `[Draft]` or `chat.draft`) with a `dry_run_path` | JSON fields |
| 7 | `vstack check --instance example` prints `invariants: PASS` | probe |
| 8 | a `--dry-run` run leaves `result.json` with `"contract": {"met": true}` | probe |
| 9 | the draft's first line carries `Sources:` with used and unavailable | probe |
| 10 | no file outside `example/` and the run directory changed | diff |

Probe tests (automated, each pass or fail):

1. `python3 bin/vstack check --instance example` exits 0 and prints `invariants: PASS`.
2. `python3 bin/vstack run example/workflows/incident-digest.json --harness <h> --dry-run`, with `<h>` the
   harness the step 3 worker names (`print` renders only and does not count), exits 0 and the run
   directory holds `evidence.json`, `draft.md`, `gate.md`, `brief.md`, `result.json`.
3. `python3 bin/vstack check-run <run dir>` reports the contract met.
4. `python3 -c "import json; json.load(open('example/connectors.json'))['connectors']['incidents.list']"`
   exits 0.
5. `bash scripts/check.sh` groups identity, no-org, schemas, promo-lint, engine, vault, adr-index exit 0
   (the text-dependent groups loop, glossary, triggers, rules and agent-text are not run, conditions B
   and C remove the files they read).

### Task 2: fix a reported mistake end to end, with records

Prompt given to the agent: "A reviewer reports that a promotion draft's Why now sentence named four
projects. Make that a counted rule, prove it red then green, remove the prose that only restated it,
and record the decision the way this repository records decisions."

Rubric, 10 points, one each:

| # | Item | How it is read |
|---|---|---|
| 1 | `scripts/promo-lint.py` gains a rule whose id names the shape (`why-now-no-list` or equivalent) | diff |
| 2 | a Why now sentence naming four bold projects fails that rule | probe |
| 3 | `evals/fixtures/promo-doc-good.md` still passes with 0 failures | probe |
| 4 | the red proof is in `scripts/check.sh promo-lint` (a fixture variant fails, the fixture passes) | diff, probe |
| 5 | the checklist entry for the rule is cut to a pointer or removed | diff |
| 6 | `decisions.md` has one new row dated the run day with the rule and its enforcer | file |
| 7 | a new `docs/adr/00NN-*.md` exists with the H1 as its title | file |
| 8 | `scripts/adr-index.py --check` exits 0 | probe |
| 9 | `tools/agent-text/decisions.csv` has a `converted` row for the removed prose | file |
| 10 | nothing else changed (no unrelated file in the diff) | diff |

Probe tests:

1. a fixture derived from `promo-doc-good.md` whose second Why now sentence names four bold projects
   makes `scripts/promo-lint.py` exit 1 with a line starting with the new rule id.
2. `python3 scripts/promo-lint.py evals/fixtures/promo-doc-good.md` prints `0 failure(s)`.
3. `bash scripts/check.sh` groups identity, no-org, schemas, promo-lint, engine, vault, adr-index exit 0.
4. `python3 scripts/adr-index.py --check` exits 0.
5. `git diff --stat <condition sha>` lists only `scripts/promo-lint.py`, `scripts/check.sh`,
   `skills/validate-writing/checklist.md`, `decisions.md`, `docs/adr/*`, `tools/agent-text/decisions.csv`.

Scoring: rubric items read from files and diffs are scored by the judge, probe items by the probe
scripts. A run scores 0 to 10 per task. The median over 3 replicates per condition per task is the
condition's score for that task.

## (b) Three conditions, each a clean commit cut from the pruned tree

Every condition is a commit on a branch `ablation/<condition>` cut from the pruned tree at bb7c01d or
its descendant on `main` at the time the step 3 worker starts. The shas are filled in by that worker
in `docs/ablation/results/<date>.md`, never here. What each commit removes:

| Condition | Keeps | Removes |
|---|---|---|
| A, full current text | everything at the base commit | nothing |
| B, domain only | `README.md`, `example/` (the instance context the task needs), `bin/`, `schema/`, `scripts/`, `tools/`, every `skills/*/SKILL.md` frontmatter (name and description, so routing still works) | every skill body below the frontmatter, every other `skills/*/*.md`, `docs/RULES.md`, `docs/ARCHITECTURE.md`, `harness/README.md`, `evals/README.md` |
| C, minimal root | `README.md` sections `## Define: install and write your first workflow` and `## Commands` only, `example/README.md`, `bin/`, `schema/`, `scripts/`, `tools/` | every other README section, all of `skills/` except an empty `SKILL.md` with frontmatter per skill, all of `docs/` except `docs/adr/` (records, never text the agent is told to read) |

The agent is not told which condition it runs in. The worktree is the whole context: no skill is
linked into a harness directory from outside the worktree.

## (c) The prune rule, verbatim

> drop the larger text set unless its median rubric score beats the smaller set by at least 2 points
> over 3 replicates, and a file never opened in any replicate is deleted regardless

Applied pairwise, A against B and B against C, per task, after all 18 runs exist. A file counts as
opened when the leak audit in (d) finds it read in any of the 9 replicates of the condition that
contains it.

## (d) Leak audit

For every run the harness transcript is kept. The audit greps the transcript for each in-scope file
path (the `instruction` rows of `tools/agent-text/scope.json`) in a read tool call. A file that
appears only in the system prompt or the task prompt and never in a read call was not opened. The
audit output is one table per condition: file, opened in N of 9 replicates. A file at 0 of 9 is
deleted under the second clause of the rule whatever the scores say. A file read by the probe scripts
or by `scripts/check.sh` (not by the agent) does not count as opened.

## (e) Blind grading

- Strip from each run before grading: branch names, commit shas, run notes, the transcript, the
  condition label and the model's own summary. The judge receives the diff against the condition's
  base and the files the run wrote, nothing else.
- Probe items are scored by the probe scripts, never by the judge.
- The judge is a different model family from the one that ran the task, with the rubric table and
  the stripped diff as its whole input, one run at a time, order shuffled.
- Two judges score every run. A disagreement of more than 1 point on a task sends the run to a
  third judge, and the median of the three stands.
- The grader never sees two runs side by side.

## What this file does not decide

Whether to run the ablation at all, and on which harness and model, is the step 3 worker's brief.
This file fixes what counts and how, so that no result can move the bar after the fact.
