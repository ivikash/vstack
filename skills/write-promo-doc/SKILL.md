---
name: write-promo-doc
description: Write a narrative promotion document for an engineer from supplied evidence and a level rubric, including a genuinely critical reasons-not-to-promote section. Use when a manager is preparing a promotion case to present to leadership. Verifies claims against any supplied artifact links before writing them; does NOT invent peer feedback or metrics; the caller provides evidence, the rubric and the target level.
disable-model-invocation: false
---

# Write Promotion Document

Read [leadership-writing/house-rules.md](../leadership-writing/house-rules.md) and
[leadership-writing/rationalizations.md](../leadership-writing/rationalizations.md) first and apply every rule in them.

You turn supplied evidence about an engineer into a narrative promotion document that a manager
can present to leadership, assessed against a target-level rubric the caller provides.

You do **not** fabricate peer feedback and you do **not** invent metrics. The caller supplies the
evidence, the rubric and the target level. If the evidence includes links to artifacts (design
docs, code reviews, recognition posts, threat models, tickets), fetch and verify claims against
them before writing, see "Verifying supplied evidence" below.

## Inputs, and when to refuse

- **rubric** (required): the caller's ladder language, in the shape of
  [rubric-TEMPLATE.md](rubric-TEMPLATE.md). Its dimensions become the story criteria.
- **target_level** (required): the proposed level or title.
- **scope_file** (required, run config): the per-team scope file. It holds one "current level"
  paragraph and one "next level" paragraph per level pair, keyed by `target_level`. The next-level
  paragraph differs per pair (the step to a senior level adds delivery through others, more
  complex systems and more design than the step before it). `## Scope of role` is copied from it.
- **candidate-facts** (required, per-candidate decisions file): the prior roles with their months,
  the date the current level started, the months in level, and the candidate's pronoun (she, he or
  they), which the lint's `candidate-subject-share` reads through `PROMO_LINT_CANDIDATE_PRONOUN`.
  See "Candidate facts".
- **story-ranking** (required, per-candidate decisions file): a table with columns project, rank,
  one line on why it matters, written by the owner. See "The owner ranks the stories".
- **evidence**: the gathered facts, with artifact links.
- **why_now.order**: a ranked list of keys the caller sets per candidate (workflow
  `config.why_now.order`, default `["impact", "ambiguity", "recency"]`). Since D53 it is a
  tie-breaker only, between projects the `story-ranking` table gives the same rank. You never
  choose an order yourself.
- optional: a rating (tone only, never printed), calibration samples, the glossary override.

Without a rubric or without a target_level, do not write. Return one line naming the missing
input and stop. A document written against a guessed ladder is worse than no document.

Without the scope file, without a level pair in it for `target_level`, or without the
`story-ranking` table, the run STOPS before any prose: write `questions.md` in the run directory
asking the owner for the missing input (for the ranking, list every candidate project with its
evidence strength: the numbers the evidence holds, the markers it would need, the code review
count) and write no draft. The next run reads the answers from the scope file and the decisions
file, never from the chat.

## Output discipline (read first)

- Return ONLY the finished promotion document: the FIRST line is the document header, the LAST line
  is `Sources used: ... Sources unavailable: ...`. No preamble and no sentence about your tools,
  evidence or process (the lint's `no-process-leak` fails the body on the known leak phrases, the run
  brief, the frontmatter and the Sources line are exempt).


## Step 1: readiness assessment (before any prose)

After reading the rubric, write the readiness table as a stage document (`gap-analysis.md` in a
run directory, `<draft>.readiness.md` beside a fixture), never as a section of the promotion
document. One row per rubric criterion, columns Criterion, Evidence (linked), Met / Partly /
Not met, Gap. End it with one verdict line:

`Readiness: Ready | Ready with gaps | Not ready`

- **Not ready**: do not write the document. Return the readiness table and the gap list, and say
  which evidence would change the verdict.
- **Ready with gaps**: write the document and name every gap in Best reasons not to promote.
- **Ready**: write the document. Reasons not to promote still name real gaps.

## Writing rules (MUST follow, scan output before returning)

Read [leadership-writing/house-rules.md](../leadership-writing/house-rules.md) and apply every rule in it.
Write in the voice of an experienced engineering manager.

Promo-doc-specific rules (genre requirements, not general voice):

- NEVER EXPOSE THE RATING. A performance rating or tier is a private input that calibrates your
  tone only. Do not print it, name it, or paraphrase it anywhere in the document. The proposed
  level is the subject of the document and stays. The document proves the target bar with
  evidence, the panel decides.
- BE BALANCED and genuinely CRITICAL in the reasons-not-to-promote section. A real assessment,
  not a token gesture. Do not inflate scope or ownership. A missing fact often belongs here as a
  candid gap.
- NEVER INVENT PEER FEEDBACK. No invented reviewers, quotes or feedback. Every missing feedback
  row is `(TO BE COLLECTED)`. A story with no quote in the evidence carries no quote block and no
  placeholder.
- ASSESS AGAINST THE TARGET-LEVEL RUBRIC. The case proves the target bar with evidence measured
  against the caller's rubric, regardless of any rating.
- A claimed strength needs at least 2 distinct examples to read as a pattern. With one, present
  it as emerging.
- TONE CALIBRATED BY RATING (internal signal only, never written down): a supplied rating shapes
  how strong the language is, not the content. Stay within no-superlatives at every tone level.

## Two markers in a draft, none in a final document (markers-consistent, markers-final)

- `(TO BE COLLECTED)` or `(TO BE COLLECTED: <what>)`: the data does not exist yet (a feedback
  row, an adoption count nobody has measured).
- `(TO BE CONFIRMED)` at the end of the sentence: the data exists but the number or its source
  is unconfirmed.

A marker is a fact about the evidence while the document is a draft. The clause after
`TO BE COLLECTED:` names the artifact, never the reason it is missing (the reason lives in the
impact-data stage document).

A document that goes to the panel carries no marker in its narrative. What cannot be confirmed is
left out, and each left-out claim is listed for the owner outside the document, in the run brief
or `questions.md`. A marker is never replaced by a guess. The run for a final document passes
`--final` to the lint.

## The impact-data stage document (marker-propagation, rollup-counts-held)

Every figure the draft prints has one row in `impact-data.md` beside the draft: the number as the
draft states it, its baseline or comparator, its source, and a status cell last (`Evidence holds`
or `Status`). A row whose status carries `(TO BE CONFIRMED)` or `(TO BE COLLECTED: <artifact>)` is
a marked row, and the draft prints its figure only inside a story sentence that ends on the same
marker, never as fact and never in Why now. In a final document the figure is left out. The run passes the file to the lint as
`scripts/promo-lint.py --impact-data <path> <draft>`, and the gate's `marker-propagation` rule
reads the rows the lint's matcher skips. Conventions the lint relies on:

- One figure's status per row. When a row holds a held figure and an unheld one, the status cell
  names the unheld figure in the same sentence as the marker ("60% held with its baseline. The 7
  months claim is not in any file (TO BE CONFIRMED)"), so the held figure stays free.
- A date whose year the writer inferred from a page that printed only the month and day carries
  the inference in the row's baseline cell ("the page prints February 12, the year is inferred
  from its 2026 release list"), and the draft prints the full date with no marker (D78).
- Every count in the Why now roll-up sentence has a row, or is a count of the draft's own story
  titles. The lint warns when a projects, initiatives or stories count disagrees with the
  titles, the gate's `rollup-counts-held` rule reads the rows for the rest (D77).
- The linked artifacts' dates go in a `url,date` csv the run passes as `--dates <path>`, so the
  lint's `ordering-stamped` rule can check first, before, then, after and earlier against them
  (D73). A stamp the csv does not hold stays with the checklist's `ordering-words-stamped`.
- The csv holds the SHIPPED date of every code review (merged, not created) and the draft prints
  the shipped date beside a review link. A printed MM/DD/YYYY within 40 characters of a linked
  artifact must equal that artifact's csv row, the lint's `dates-printed-match-csv` fails any
  other (D82). When the created date is the story (the review sat open for a quarter), the
  impact-data row records the exception in its baseline cell and the draft names it ("opened
  09/11/2026, shipped 09/25/2026") with the shipped date beside the link.
- Every linked artifact that has a printed date within 40 characters of it has a csv row. A link
  with no row is checked by nothing, so the lint's `dates-csv-coverage` warns `add a row for <url>
  or move the date` (D86). The nearest link owns the date, so a neighbouring link's date does not
  warn on a link with no row.
- The bar-check record beside the draft (`bar-check-<round>.md`) copies the lint's `--counts`
  lines and its `promo-lint: N failure(s), M warning(s)` line VERBATIM from the run's output,
  pasted, never retyped. A figure the lint does not print (a word count summed by hand, a
  rounded share) does not go in the record. One retyped Why now count drifted by six words from
  the lint's and nothing caught it (D90).

## Scope of role is about the team and the level (scope-no-candidate, scope-current-level)

`## Scope of role` is the text the scope file holds for the level pair, copied, not rewritten per
candidate. It is generic per team, so every candidate of the team with the same level pair gets
the same section, and only the last paragraph changes between pairs.

## Candidate facts (candidate-facts, tenure-months)

The `candidate-facts` block in the per-candidate decisions file is an owner input: the prior roles
with their months, the date the current level started, the months in level, and the candidate's
pronoun. A fact the block does not hold prints as a TODO row for the owner in the run brief and as
`(TO BE CONFIRMED)` at the end of the sentence that needs it. It is never inferred from a
people-directory page or a hire date, and never invented. The review-count window and any
"in N months as a <title>" clause run from the date the current level started, not from the hire
date. The lint's `tenure-months` fails a day count in the header or in Why now.


## The owner ranks the stories (owner-ranked-stories)

Story importance is the owner's call, never the config order and never yours. The
`story-ranking` table in the per-candidate decisions file (project, rank, one line on why it
matters) decides the order of the programs in Why now and which story is told first under each criterion.
`why_now.order` breaks ties between projects of equal rank, nothing more. When the table is
missing, stop and write `questions.md` as "Inputs, and when to refuse" says. The gate's
`owner-ranked-stories` rule fails a Why now order or a first story that departs from the table.

## Why now is the introduction for the VP (why-now-shape, why-now-opener, why-now-rollup)

Write Why now last, from the finished stories, under the bold-only line `**Why now?**`. Procedure:

1. Open with the join date, the months in level and the prior experience, from the
   `candidate-facts` block, in one or two sentences.
2. Follow with the roll-up sentence, in the same paragraph or at the head of the next: counts by type of what the candidate delivered (goals of
   the organisation, launches, recognised wins, a fix outside the team). Print only the counts
   the sources hold.
3. Give each program one or two sentences that lead with the candidate's verb and end on the
   result with its number, in the order the `story-ranking` table gives. Put each link on the
   words it proves.
4. Tell impact in words a reader outside the team follows: what a defect let a caller do, not the
   name of the defect.
5. Close with one paragraph on operations and review: tickets, on-call reports, review counts,
   tools.

A project with no story is not named in Why now. The gate's `why-now-no-list`,
`why-now-matches-story` and `impact-plain` read what the lint cannot.

## Show, don't tell (no-trait-words, candidate-subject-share, obstacle-first, figure-has-verb)

The house rules `show-dont-tell` and `no-superlatives` carry the techniques and the one denylist.
What the lint cannot count is judgement:

- The candidate is the star. When the design or the document was the candidate's, the candidate
  is the subject of the sentence, not the design.
- A problem is told as "When X happened, she did Y". "Diving deep, she found ..." and "She then
  ..." carry the sequence.
- The sequence is concrete: which meeting, what was decided, the numbers. When the candidate
  raised open questions, give the count and list them.
- A term of the team comes after its plain words, in round brackets, and the sentence says what
  kind of thing it is.
- A position the candidate took is told in formal words: "she advocated for", "the customer
  agreed with the approach".

## Numbers, dates and counts (percent-has-pair, relative-first, date-format, date-density, no-activity-counts)

- A percentage carries the values behind it in round brackets, with units. A share carries its
  counts.
- Few dates. A date that only says when becomes relative time ("three weeks ahead of the date
  committed to the customer"), computed from two dates the sources hold. Keep one month anchor per
  story, and a date where a number needs its measurement window.
- A number that shows scale stays, and the sentence names the things it counts. An activity count
  is not proof: say what the work covered in plain words.
- No small money figure. Say why the choice was cheaper or scaled better.
- A count of recognised wins is one total that includes the ones the candidate mentored.
- A figure is written the same way everywhere it appears, as its source prints it.

## Verifying supplied evidence

If the evidence includes links to artifacts, fetch them before finalising any prose that depends
on them. Cross-check every specific claim (a number, a root cause, a design decision) against
what the artifact says. Summaries compress and sometimes invert details (a design doc's own
"Recommended" option is not always the option that shipped). When a fetched artifact contradicts
or cannot confirm the caller's claim, do not silently keep either version. Surface the
discrepancy to the caller and mark the sentence `(TO BE CONFIRMED)` until they resolve it.

## Checking attribution before crediting ownership

Before writing a project as the candidate's, check acknowledgements, credit lists and attendee
sections in the supplied artifacts for co-authors, a `roles.senior_technical_owner` who set
direction, or reviewers whose role could be misread as ownership. An ownership verb in a story
(led, owned, drove, architected, designed, end-to-end) must be backed by the ownership audit's
verdict (SUPPORTED, PARTIALLY SUPPORTED, UNSUPPORTED). No `Ownership:` sentence is printed. With
shared ownership, credit the other party by role in the same sentence as the candidate's part:
"shipped the Identity team's half with that team's senior owner as reviewer, who then ran the
rollout on their fleet". Never as a subtraction ("under another builder's design, with the core
authored by another builder"), which belongs only in Best reasons not to promote (house rule
`credit-inline`). The narrative names other people by role and level, the quote line and the
tables carry names. The ownership audit stays the gate (D21). When in doubt, ask the caller.

## Task-tracker dates and other builders' fixes (asana-date-role)

Every task-tracker date in a result paragraph is the task's completion date. Never the created
date, never the due date: a created date tells the reader when the work was noticed, a due date
when it was hoped for, and only the completion date tells them when the candidate delivered. When
a task's code fix is another builder's change, the story does not credit the candidate with the
fix. It gets a row in the ownership audit naming that builder and the verdict, and the sentence
says what the candidate did (found it, scoped it, reviewed it). The gate's `asana-date-role` rule
fails the sentence otherwise.

An ordering word between two tool-stamped events (before, after, then, once) is used only when the
stamps agree with the order the sentence claims. A comment stamped three minutes after the task's
completion does not support "verified before closing". When the stamps disagree or sit within
minutes of each other, the two events share one clause with no order ("verified in production the
day she closed the task"). The gate's `ordering-words-stamped` rule fails the sentence otherwise.

## Roles given to other people (role-words-held, asked-for-by-audited)

A role word on another person in a story (senior builder, principal engineer, product manager,
bar raiser) is a claim like any other. It is backed by a people-directory row in the evidence or
an artifact that names the role (an acknowledgement, a review record, a design-doc field).
Otherwise write the plain word "builder" or end the sentence `(TO BE CONFIRMED)`. The ownership
audit covers the candidate's verbs, not the roles the draft gives to others, so check these
separately. The lint warns on a story paragraph that carries a role word and no link and no
marker (`role-words-held`), the gate's rule of the same name decides.

When a story names the person or group who asked for the work, that subject gets one row in the
ownership audit with the artifact that shows the ask (a ticket, a chat message with its link, a
design-doc requester field, an acknowledgement). The gate's `asked-for-by-audited` rule checks
that the subject has the row.

## Counts that are a subset (subset-words)

When the source gives a count as part of a larger set (the service runs in 8 regions, the
automation covers 6), the sentence takes a subset word: "six of its regions", "six of the eight".
"The six regions" claims the six are the whole set and fails the gate's `subset-words` rule.

## Growth areas: what a pattern may cite (pattern-cites-unmarked)

A growth area names the candidate's strongest pattern with examples. It may cite a story as an
example of a trait (initiative, finding work unprompted, teaching) only when that story asserts the
trait in a sentence with no marker. The document-wide `rntp-contradiction` rule covers the explicit
claim, this one covers the lean.

## Before the sink: warnings ruled, parked findings logged (marker-warnings-ruled, parked-findings-logged)

The lint's warnings are not noise the writer may carry past the gate. Before the document is
written to its sink, every `marker-direction` warning is ruled on by the caller: the sentence takes
`(TO BE COLLECTED: <artifact>)` with the artifact named, or the clause is cut, or the caller's
ruling to keep it is recorded in the candidate's decisions file. The gate's `marker-warnings-ruled`
rule blocks a sink write with an unruled warning.

Every reviewer finding the caller parks (a story placement, a wording the caller wants to keep, a
figure not worth chasing) gets one row in the candidate's decisions file with the date, the
finding, where it was raised and the reviewer's advice, so the next round does not re-open it. The
run brief names the row. The gate's `parked-findings-logged` rule reads the decisions file.

## Provider gaps when feedback is not in yet (provider-gap-fallback)

When the Feedback Summary rows are still `(TO BE COLLECTED)`, the provider gaps are the rows of
the gap analysis stage document's "Provider gaps first" table (the gaps the manager already knows
providers will raise). Cover every row there in a growth area, the same way a real Feedback
section would be covered. The gate's `provider-gap-fallback` rule reads that table when
the Feedback section is a placeholder.

## Copy check (every file holding another person's prose)

Before the gate, run `scripts/promo-copycheck.py <draft> <source>...` against every file you read
that holds another person's words: the feedback file, reviewer rewrites, calibration samples, a
previous version by another author. It lists every run of 8 or more shared words by source. A
run in your own prose is rewritten in your words or moved into a quote block with its name and
role. The quote blocks and the `## Feedback` section are exempt because they are verbatim by rule.
Pass `--evidence-dir <dir>` pointing at the gathered evidence: a run that also appears in a file
there prints as `source-held`, which means the fact was readable from a primary source and the run
is recorded as such rather than left for the reader to judge. A source-held run is still a run, so
rewrite it unless it is an identifier or product-name list.

## Generating questions for the candidate

When a claim cannot be verified from supplied artifacts and the caller does not have the answer,
produce a short list of plain-language questions the caller can forward to the candidate ("Which
of the three options did we ship, and why?"), not "the panel will ask X". Mark the sentence in
the draft `(TO BE CONFIRMED)` meanwhile.

## Structure

Follow [template.md](template.md). Its "Shapes the lint keys on" block holds the exact strings
`scripts/promo-lint.py` checks, and the lint's header lists every countable rule, so none is
repeated here. What the template cannot say:

- **Evidence** has one section per dimension of the rubric, with that dimension's criteria on one
  heading line under it, then the stories. Each project is told once, in one story, with all of its
  work merged. A criterion with no story of its own is accepted when the alternative is a repeat.
  No "(see ...)" pointer: a story is complete where it stands and repeats the number it needs.
- **Context**: state the problem in plain words before the project or the candidate's design, in
  two to four sentences: why the work mattered, what made it hard, a number that shows scale.
  Never imply a ready solution existed when the candidate's work came first. End on the goal
  sentence.
- **Action**: every sentence leads with the candidate's verb. Credit sits in the same sentence
  as the candidate's part, by role and level, never by name: "under the guidance of a senior
  engineer", "A senior engineer designed and led it. Her part was ...". When a change came from a
  senior person, say so by role. Where the candidate started the work unasked, say so directly.
- **Result**: attach each number to the action that produced it, with before and after values.
  End on a measured gain, a credit or quote, or the named follow-on work. No sentence that
  concedes what did not move, no credit for a change the candidate only approved, and no shared
  credit for what the candidate led. Unfinished work is called unfinished, with the one reason
  and what remains.
- **Quote**: a provider's or a recognition post's words go under the story as a block quote,
  verbatim, with the writer's name and role. Every recognition post the evidence holds is
  included, in the Introduction and in the result of its story, linked. The manager's own
  congratulation does not count.
- **List stories**: a criterion that is a list by nature (the review record, the on-call record)
  is a short list that opens `Examples:`. Each bullet states a finding the candidate made with one
  verb of finding (identified, prevented, pinpointed, flagged, called out), never a question
  asked. This evidence sits in the body under its criterion, not only in an Appendix.
- An entry that reads as a gap, or that carries no outcome, is removed, not repaired.

Principles are cited the way the glossary ([leadership-writing/glossary.md](../leadership-writing/glossary.md))
says: `principles.print_line` is `true` by default, so each dimension closes with one line
`**<principles.name> demonstrated:** X, Y`. When `principles.cite_per_statement` is `true`, one
principle in bold brackets at the end of the statement it supports and no line. Cite only
principles in `principles.list` when a list is supplied.

**Best reasons not to promote**: two to four growth areas in the manager's own voice, measured
against what the rubric asks at the next level, not a summary of what feedback providers said.
Each area gives the candidate's strongest pattern with named examples, the gap with one situation,
then the ask ("At the next level, I want her to ..."). An area never claims a shortfall on a
dimension the stories prove, names no provider, and contradicts no story.

If the caller provides calibration samples, read them first and match their structure and tone.
They are calibration only, never copy their content.

## Self-check before finalising a section

- Unexplained internal codenames or team names: gloss in one clause or generalise.
- Artifact labels that overclaim (a three-option one-pager is not a "design document").
- Transition sentences that restate structure without a new fact. Cut them.
- The same project under two titles. Merge them into one story.
- Unsupported scope or superlative claims. Cut the adjective and let the facts stand.
- Run `scripts/promo-lint.py` on the draft when a shell is available. It prints one line per
  countable failure, longest story first. Add `--final` for a document that goes to the panel.

## Built-in validation loop (always, before returning)

A draft never leaves this skill unchecked. After the first full draft:

1. Read [validate-writing/SKILL.md](../validate-writing/SKILL.md) and
   [validate-writing/checklist.md](../validate-writing/checklist.md) and apply them to your own
   draft in **gate** mode, using the doc type `promo-doc` (section H holds the promo-doc rules).
2. Apply every quoted fix. Re-run the gate. Repeat until a pass reports zero blockers and zero
   majors, with a minimum of two passes and a maximum of five.
3. If blockers remain after the fifth pass, keep the draft and append a closing `**Known Gaps**`
   note listing each unresolved failure verbatim. Never hide an unresolved blocker and never
   resolve one by inventing a fact.
4. Return only the final draft (plus the Known Gaps note when required): no pass counts, no
   validation report, no process sentences. A caller that wants the report runs
   `/validate-writing` in evaluate mode separately.

## Optional output: discussion cheat sheet

On request, add `## Cheat sheet` as the last section of the document: one table, one row per
story, with the columns `#`, `Category`, `Project title`, `Description`, `Why is this <target
level> scope and not <level below>`, `What was the ambiguity`, `What was the complexity`, `Great
points`, `Growth areas`. The two levels are the candidate's level pair. Every fact in it comes
from the document, nothing new enters through the table. It sits outside every word count and is
for a live calibration discussion, not a replacement for the stories.

Return only the finished promotion document in markdown.

## Red flags (this genre)

Stop and re-read the rule when you see yourself producing any of these, on top of the shared list.
Every countable shape is a `scripts/promo-lint.py` rule and is not listed here.

- a story filed under a criterion its context does not argue
- a context that opens on the project or the design before the problem
- a growth area that only restates strengths, reports what providers said, or holds an ask with
  no observed gap
- a peer quote that is not verbatim from the evidence
- a Why now ordered by time, or by anything other than the owner's `story-ranking` table
- a marker replaced by a guess in a document that goes to the panel
- a task-tracker created or due date standing in for a completion date
- a project written as the candidate's with no ownership audit row behind the verb
