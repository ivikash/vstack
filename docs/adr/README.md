# Decisions

One decision, one file, written once. Status is in the frontmatter (`proposed`, `accepted`, `superseded`). A superseding decision is a new file that names the old one.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-star-replaces-sbi.md) | ADR 0001: STAR replaces SBI in the promotion document | accepted |
| [0002](0002-two-markers-round-brackets.md) | ADR 0002: two markers, round brackets, spelled exactly | accepted |
| [0003](0003-how-the-factory-sees-edits.md) | How the factory sees edits | accepted |
| [0004](0004-what-a-run-measures.md) | What a run measures | accepted |
| [0005](0005-adrs.md) | ADRs | accepted |
| [0006](0006-adding-a-workflow.md) | Adding a workflow | accepted |
| [0007](0007-every-writing-workflow-loops.md) | Every writing workflow loops | accepted |
| [0008](0008-one-record-per-run-steps-instance-no-schedule.md) | One record per run, gather steps, the instance variable, dry runs never schedule | accepted |
| [0009](0009-readiness-mode-draft-with-readiness.md) | Readiness mode draft_with_readiness, the document declares it | accepted |
| [0010](0010-countable-style-rules-every-writer-runs.md) | Countable style rules every writer runs | accepted |
| [0011](0011-four-more-countable-style-rules.md) | Four more countable style rules: hedges, marker form, comparatives, spans | accepted |
| [0012](0012-three-more-countable-style-rules.md) | Three more countable style rules: the marker as a verb, unclosed brackets, a space before punctuation | accepted |
| [0013](0013-cut-title-rule-and-link-labels-keep-their-spacing.md) | A cut title in a title cell is a finding, and a link label keeps its source's spacing | accepted |
| [0014](0014-cut-title-reads-openers-and-fragments-never-length.md) | cut-title reads openers and fragments, never length | accepted |
| [0015](0015-style-exempt-lines-per-workflow.md) | A workflow names the lines its countable style rules skip | accepted |
| [0016](0016-owner-review-rules-brackets-units-figure-dates-hash-column.md) | Four countable rules from an owner's document review: bracket spans, quantity units, figure dates, the # column | accepted |
| [0017](0017-explicit-subjects-bare-terms-link-dates-span-units.md) | Explicit subjects, bare known terms, no date after an identifier link, a unit after every span | accepted |
| [0018](0018-style-options-per-workflow-and-units-on-both-span-numbers.md) | A workflow switches a style rule key for its own drafts, and a bracket span carries its unit on both numbers | accepted |
| [0019](0019-the-intake-command-exists-vstack-new-workflow-is-built-decis.md) | The intake command exists: `vstack new-workflow` is built, decision 7 is no longer a record without a mechanism | accepted |
| [0020](0020-reflect-scores-the-written-span-and-one-link-spelling.md) | Reflect scores the span the run wrote and one spelling of an emphasised link | accepted |
| [0021](0021-reflect-skips-superseded-runs-and-refuses-a-suspect-ratio.md) | Reflect skips superseded runs and refuses to file a suspect edit ratio | accepted |
| [0022](0022-reflect-canonicalises-the-read-back-before-the-diff.md) | Reflect canonicalises the read-back before the diff: reader lines and reader escapes are not edits | accepted |
| [0023](0023-a-workflow-runs-its-own-counting-script-inside-the-contract.md) | A workflow runs its own counting script inside the contract: draft_contract.checks | accepted |
| [0024](0024-a-compose-box-write-reads-the-box-first-and-never-replaces-the-owners-text.md) | A compose-box write reads the box first and never replaces the owner's text | accepted |
| [0025](0025-a-reusing-run-never-refreshes-the-gather-cache.md) | A reusing run never refreshes the gather cache: the cache clock measures the last real gather | accepted |
| [0026](0026-every-landed-document-and-every-adr-has-one-deterministic-copy-in-the-vault.md) | Every landed document and every ADR has one deterministic copy in the notes vault | accepted |
| [0027](0027-the-vault-mirror-removes-its-own-orphans.md) | The vault mirror removes its own orphans | accepted |
| [0028](0028-per-event-documents-have-one-copy-in-the-vault-too.md) | Per-event documents have one copy in the vault too: folders listed live, one copy at record time | accepted |
| [0029](0029-the-adr-index-is-rendered-from-the-files-h1-lines.md) | The ADR index is rendered from the files' H1 lines: nothing cut, nothing written twice | accepted |
| [0030](0030-agent-facing-prose-is-inventoried-classified-and-pruned.md) | Agent-facing prose is inventoried, classified and pruned to the judgment claims, the ablation is pre-registered | accepted |
| [0031](0031-a-pre-registered-prune-names-the-task-classes-that-exercise-every-file-in-scope.md) | A pre-registered prune names the task classes that exercise every file in scope, the 12/06/2026 result is recorded and nothing is pruned | accepted |
| [0032](0032-the-act-stage-renders-every-action-of-the-workflow-into-the-prompt.md) | The act stage renders every action of the workflow into the prompt, and check refuses act without actions | accepted |
| [0033](0033-a-reference-in-a-run-prompt-is-expanded-or-declared-and-check-refuses-the-rest.md) | A reference in a run prompt is expanded or declared, and check refuses the rest | accepted |
| [0034](0034-a-talent-card-is-written-in-the-narrative-voice.md) | A talent card is written in the narrative voice | accepted |
| [0035](0035-a-talent-card-may-hold-the-answers-to-the-review-prompts-of-the-cycle.md) | A talent card may hold the answers to the review prompts of the cycle | accepted |
| [0036](0036-a-promotion-document-has-one-narrative-shape.md) | A promotion document has one narrative shape, and the lint enforces it | accepted |
| [0037](0037-an-instance-may-name-a-pack-and-every-lookup-reads-the-private-folder-first.md) | An instance may name a pack, and every lookup reads the private folder first | accepted |
| [0038](0038-setup-and-doctor-read-their-questions-and-company-checks-from-the-pack.md) | Setup and doctor read their questions and company checks from the pack | accepted |
| [0039](0039-a-pack-workflow-takes-its-post-record-step-and-its-time-zone-from-the-private-folder.md) | A pack workflow takes its post-record step and its time zone from the private folder | accepted |
| [0040](0040-a-command-that-is-given-an-instance-exports-it-to-the-programs-it-starts.md) | A command that is given an instance exports it to the programs it starts | accepted |
| [0041](0041-an-optional-team-value-stays-out-of-team-json-and-a-pack-key-must-name-a-pack.md) | An optional team value stays out of team.json, and a pack key must name a pack | accepted |
| [0042](0042-a-harness-that-is-not-installed-is-one-line-and-a-prompt-says-to-skip-a-value-that-is-not-set.md) | A harness that is not installed is one line, and a prompt says to skip a value that is not set | accepted |
| [0043](0043-reflect-compares-what-the-owner-can-change.md) | Reflect compares what the owner can change, and never learns from the factory's own writes | accepted |
