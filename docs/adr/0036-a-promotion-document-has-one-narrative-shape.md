---
title: 0036 A promotion document has one narrative shape, and the lint enforces it
date: 2026-12-29
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0036 A promotion document has one narrative shape, and the lint enforces it

## Context
`write-promo-doc`, `scripts/promo-lint.py` and section H of the validation checklist described the shape settled on 11/24/2026 (ADR 0001 with its amendments): a `**Headline**` line, a bold quarter lead, four unlabelled paragraphs per story, a one-paragraph Why now with no link, a quote line or a quote placeholder under every story, and five labelled parts per reason not to promote.

In December 2026 the owner of an instance reviewed three promotion documents by hand, outside the workflow, and approved them. They were written in another shape. Each project is told once under a plain bold title. A story has context that ends in a goal sentence, action in which every sentence leads with the candidate's verb, and a result paragraph that opens "As a result". Why now runs to several paragraphs with links on the words they prove. Growth areas are three paragraphs in the manager's own voice. The stories sit under the rubric's criterion sentences, grouped by dimension.

The lint of 11/24/2026 gave 81, 102 and 176 findings on those three documents. A gate that rejects what the owner approves is not a gate anyone runs, so the next document would again be written by hand and the rulings would again live in a chat.

## Decision
- There is one shape, the narrative shape, and no switch that keeps the earlier one. The template, the lint, the skill, the checklist and the fixtures move in one change.
- The document is a title, a Promotion information table, Scope of role, Promotion assessment (an Introduction that holds the bold-only `**Why now?**` line, then Evidence), Best reasons not to promote, Work history and Feedback summary. Summary and Cheat sheet are optional.
- Evidence holds one `#### [<Dimension>]` section per rubric dimension. Under it the dimension's criterion sentences are headings, word for word, and the stories follow. One principles line closes the dimension.
- A story is a bold-only project title, then three parts with no labels: context that ends in a goal sentence, action, and a result paragraph that opens "As a result". A project is told once. No pointer sends the reader to another section.
- A criterion that is a list by nature, such as the review record, is a short list of examples and is exempt from the three parts.
- A quote is optional. When present it is a block quote with the writer's name and role. No placeholder stands in for a missing one.
- Why now is one to five paragraphs and at most 500 words. It opens with the months in level, the roll-up sentence in counts follows the opener, and links are allowed.
- The narrative states facts, never that feedback says so, and names other people by role. A feedback provider's name appears only in a quote line and in the tables.
- Best reasons not to promote holds two to four areas, each a paragraph with a bold lead (a verb ending in ing, one principle in square brackets) and one "I want her to" sentence.
- A document that goes to the panel carries no marker outside Feedback. The lint checks this behind `--final`. A draft keeps the two markers.
- A countable rule is a lint rule. A rule that needs judgement is one row of checklist section H that quotes the offending text. The lint's header and the decision log list every rule id.

## Rejected
- A switch between the two shapes. Two shapes mean two gates, two fixtures and a caller who must know which one a document is in. No approved document uses the earlier shape.
- Loosening the earlier rules to warnings. The earlier shape would still be what the skill writes, and the approved shape would pass only by having its findings ignored.
- Keeping the Headline line above the new title. The outcome with its number belongs in the result paragraph, where the action that produced it is in view.
- A quote placeholder as a reminder. A placeholder under every story read as a gap in the case. What is missing is listed for the owner outside the document.

## Consequences
- A document in the earlier shape fails the lint. The stored fixture `evals/fixtures/promo-doc-bad.old-shape.md` proves it, and an instance that holds such drafts rewrites them before the next gate run.
- An instance `draft_contract` that keys on the Headline line, the quarter lead, the four paragraphs, the one-paragraph Why now or the five lead-ins of a reason must drop those patterns in the same change that takes this engine commit.
- Twelve rule ids are retired, and three more print under a new id. A script that greps the lint's output for a retired id finds nothing.
- The earlier ask for a dated result is withdrawn. A story now warns above three absolute dates.
- `principles.print_line` defaults to `true`. An instance that set it to `false` on purpose keeps its own glossary value.
- The house rule reuse-named still asks every genre to end a result on a named user or on the sentence that no reuse is on record. The promotion skill no longer does. The house rule text is unchanged and the difference is recorded as open in the decision log.
- scope-current-level asks for two or more paragraphs in Scope of role and reads the proposed title, or its initials, in the last one. A scope text with one paragraph fails it.
- Reversing this means restoring the template, the lint, the two fixtures, the skill sections and checklist section H together, from the commit before this change.
- Superseding this decision means a new ADR that names this one, never an edit here. This ADR supersedes the story shape of ADR 0001 and its amendments. ADR 0002 (two markers) stands for a draft.

## Enforced by
`scripts/promo-lint.py` for every countable rule, `scripts/check.sh promo-lint` for the proof (the red fixture names each rule by its id, the green fixture passes with and without its stage files and with `--final`, the stored fixture of the earlier shape fails, a retired id never prints), `skills/write-promo-doc/template.md` for the exact strings, and `skills/validate-writing/checklist.md` section H for the judgement rows the skill's built-in loop runs.

## Source row
`decisions.md` row dated 2026-12-29 (the gate rejected the promotion documents the owner approved), and `docs/decisions/2026-12-29-promo-doc-narrative-shape.md` rows N1 to N30.
