# Writing Checklist

The rules a leadership-writing document must satisfy. The validator checks each one and fails the
document on any real violation. Edit this file to change "the way it should be written"; the
validator enforces whatever is here.

Document types: `talent-card`, `work-summary`, `promo-doc` (people-review), and `exec-update`
(leadership status update). Rules note which type(s) they apply to; a rule with no type note
applies to all. The generic voice rules are shared across every type and live in
[leadership-writing/house-rules.md](../leadership-writing/house-rules.md) - read that file and enforce it in
addition to the type-specific rules here.

Severity key: **blocker** = unfit to share, **major** = weakens the doc, **minor** = polish.

## A. Integrity (blockers)

- **no-em-dash**: No em-dash characters anywhere. Use commas, periods, parentheses, or a
  spaced hyphen " - " instead.
- **no-semicolons**: No semicolons anywhere. Split the clauses into two sentences, or join
  them with a comma and a conjunction.
- **correct-grammar**: No grammar, spelling, punctuation, subject-verb agreement, verb
  tense, or article errors. Sentences are complete, modifiers sit next to what they modify,
  and items in a list keep parallel structure.
- **date-format**: Dates in body text are MM/DD/YYYY. A YYYY-MM-DD outside a URL, a link target
  or the frontmatter is a violation in every genre (the promo-doc lint fails it as `date-format`).
- **rating-placement** (doc-type specific):
  - talent-card: the rating lives in the Background Rating / Rating History tables,
    exactly as supplied by the caller. Do NOT invent or alter rating numbers. The Rating
    Rationale (section 2) argues the case in the language of the glossary's principles and need not
    restate the rating letters, but stating them is not a violation for a talent card.
  - work-summary and promo-doc: no performance rating or tier is printed, named, or
    paraphrased. Fail on a header rating field, a "Rating" section, a tier name, or a
    paraphrase that stands in for a rating ("a top performer", "exceeds at this level").
    The proposed level/title in a promotion doc is allowed; a performance rating tier is not.
- **no-fabrication / no-assumptions**: Every metric, quote, link, ID, and date must be
  traceable to the supplied evidence. Flag anything invented, unsupported, or that reads
  like a plausible-sounding assumption filling a gap. An unverifiable claim must be
  labeled "(unverified)" or recorded as a gap, never asserted as fact.
- **label-projected**: Any projection or test-only figure must be labeled as such, not
  presented as a realized production result.
- **no-invented-feedback**: Peer or stakeholder feedback must be left as a clearly marked
  placeholder (talent-card: `[TO BE COLLECTED: feedback text]`, promo-doc: `(TO BE COLLECTED)`
  in round brackets, see section H markers-consistent). Named reviewers or quoted feedback that
  was not supplied is a blocker.
- **attribution-honest**: Distinguish "led" from "contributed to". Do not overstate scope
  or ownership beyond what the evidence supports.

## B. Structure (blockers / major)

- **required-sections** (blocker): All sections required by the document's template are
  present and in the specified order.
  - talent-card: numbered house format, in order: 1. Background (with Rating and Rating
    History tables), 2. Rating Rationale / Key Talking Points, 3. Key Deliverables &
    Achievements, 4. Code Contributions, 5. Appendix. Section 2 is PROSE in the narrative
    voice, in this fixed order: (1) two work paragraphs (a third only when the caller allows
    it), the first opening with the tenure sentence, (2) one operational paragraph opened
    with the caller's operational phrase, (3) a line that holds only `**Growth Areas:**`,
    (4) one growth paragraph, (5) one support paragraph in the first person ("I will support
    ..."), left out only when the caller is not the person's manager. Fail if a part is
    missing or out of order, if a paragraph opens with a bold principle label, if section 2
    adds an orienting preamble sentence, a sub-heading or a bullet, or if a
    `**Manager Support:**` label is printed. Section 3 is BULLETED: Feedback Providers,
    optional Shoutouts, then Key Deliverables as three to six groups, each one bold line
    (deliverable, role, period) over one to four one-link bullets. The status of a group
    whose work is not delivered stands after the closing bold marker of that line: fail,
    quoting the line, when a status stands inside the bold. Sections 1, 4, and 5 are
    caller-supplied, and the writer fills 2 and 3. A card may hold one optional last section
    after section 5, with the answers to the review prompts of the cycle: when it does, the
    writer fills that section too and the review-responses row below reads it. Growth Areas
    and the support paragraph live inside section 2, not as separate numbered sections.
  - talent-card, **narrative-voice** (major): section 2 reads as a told cycle, never as a
    dated list. Fail, quoting the sentence, when: a work paragraph names no period in words
    (a half, a quarter, a month with its year), a paragraph ties no principle to an action
    inside a sentence or holds more than three bold principles, a link sits in round
    brackets after a clause or its label is only an identifier, more than two exact dates
    stand in section 2, shared work does not name who led or designed it in the sentence of
    the person's part, unfinished work is not named as such with its reason and what
    remains, no sentence says why the flagship mattered to a customer or the team, a growth
    area is not a "should strengthen **<principle>** by <behaviour>" sentence, or last
    cycle's card was supplied and no sentence says what this cycle closed from it.
  - talent-card, **review-responses** (major, only when the card holds the optional last
    section with the answers to the review prompts of the cycle): each answer is text the
    person reads, pasted as it stands. Fail, quoting the text, when: an answer holds a
    link, a list, an identifier or a marker (the last answer may end with
    `(TO BE CONFIRMED)` only when the support paragraph of section 2 does), an answer runs
    past the cap the caller sets, an answer that selects principles has no line naming
    them or selects one that section 2 does not argue, an answer holds a number or a claim
    that sections 2 and 3 do not hold, an answer holds something the person should not
    read (a rating the person is not shown, a feedback provider, a peer, quoted feedback,
    a comparison with other people), an answer is not in the voice of its writer (to the
    person when the manager answers, the first person when the answers are the person's
    own), a strength or growth answer gives no situation with what the person did and the
    outcome, a growth answer judges the person where it could name the next behaviour, or
    the answer about next steps names no concrete action or contradicts the support
    paragraph. The section is absent, and that is no finding, when the caller is not the
    person's manager or supplies no prompts.
  - work-summary: a Summary table at the very top (columns Category, Project Title,
    Project Summary, Impact, Collaborators; sorted by impact, highest first), then the
    detail sections in that same order, then a Known Gaps and Honest Assessment section.
    Each project has Summary, Timeline, Task, Challenges, Action, Result, Artifacts, in
    that order.
  - promo-doc: the title, `## Promotion information`, `## Scope of role`, `## Promotion
    assessment` (`### Introduction` with the `**Why now?**` line, `### Evidence` with one
    `#### [<Dimension>]` section per rubric dimension, its criterion headings and one bold-titled
    story per project), `## Best reasons not to promote`, `## Work history`, `## Feedback
    summary`, optional `## Feedback`, `## Cheat sheet` and `## Appendix`. Exact strings in
    write-promo-doc/template.md.
- **balance** (blocker for talent-card and promo-doc): Includes genuine growth areas
  (talent card) or a candid, specific "reasons not to promote" (promo doc). A section that
  is empty, hand-wavy, or purely positive fails this rule.

## C. Writing quality (major)

All the generic writing-voice rules live in [leadership-writing/house-rules.md](../leadership-writing/house-rules.md):
claim-has-artifact (as honest-and-data-driven), quantify-impact, no-superlatives (with its banlist, trait words and claim phrases), write-for-reader,
logical-progression, show-dont-tell (with its seven techniques), credit-inline, reuse-named, active-voice, zombie-test, no-hedging (with its banlist),
define-acronyms, date-format, link-artifacts, plain-headings (and quantify-impact's relative-first line), and story-not-bullets. Read that file and enforce every rule in it
as a checker (fail a real violation). This section adds only the people-review-specific quality
rules that are NOT generic voice:

- **no-trait-words** (major, every genre): no word from the house `no-superlatives` banlist or trait
  words, and no claim phrase from the same line, in the author's prose. The list lives in the house
  rule and nowhere else. A quote attributed to a named provider and a verbatim feedback section are
  exempt. The promo-doc lint fails the words it can match, this rule reads the paraphrased tells the
  list misses ("went the extra mile", "left no stone unturned"). Prints: `no-trait-words -> "<word
  or phrase>" in "<sentence>" -> replace with the fact that shows it (the obstacle, the technique,
  the figure with its verb)`.
- **credit-inline** (major, every genre): shared work is credited by function in the same sentence
  as the actor's act, never as a subtraction in the narrative ("under X's design", "with the core
  authored by Y", "executed inside a goal someone else framed"). The subtraction belongs only in a
  reasons-not-to-promote or gaps section. Prints: `credit-inline -> "<sentence>" subtracts -> name
  who did what in the actor's sentence ("with the security reviewers", "across three teams")`.

- **link-artifacts**: When the evidence supplies a URL for a referenced artifact (code review,
  design doc, ticket, dashboard, recognition post), the reference is a descriptive inline
  hyperlink, not a bare artifact name or a raw pasted URL. Flag a named artifact that has a URL in
  the evidence but is left unlinked, and flag a raw `https://...` dropped into prose instead of
  linked text. Do NOT flag a reference whose URL is absent from the evidence (linking it would be
  fabrication), and never treat a missing link as license to invent one.

- **two-examples**: A claimed strength needs at least 2 distinct examples to
  count as a pattern. One example is "emerging" or "one-time," not a demonstrated strength;
  label it that way rather than overstating. (Applies to talent-card strengths and
  promo-doc capability claims. A talent-card growth area is a forward ask in the
  "should strengthen" form and takes no such label.)
- **sbi-structure** (talent-card, work-summary): Each evidence example should map to Situation ->
  Behavior -> Impact, with Behavior (what THIS person specifically did) as the bulk and Situation
  kept short. Flag examples that are all context and no distinct individual behavior. In a
  talent card the three run as told sentences in that order (why the work mattered, what the
  person did with the principle tied to it, the measured result), never as labels and never as a
  list of dated artifacts. A promo-doc story has three parts instead: context, action and result
  (section H, three-parts-order and problem-first).
- **principle-citation** (promo-doc): follow `principles.print_line` and
  `principles.cite_per_statement` in the glossary. `print_line` `true` (default) and
  `cite_per_statement` `false`: one line `**<principles.name> demonstrated:** X, Y, Z` closes
  each dimension and no per-statement tags appear. `print_line` `false`: no principles line.
  `cite_per_statement` `true`: one principle in bold brackets at
  the end of the statement it supports, e.g. `[**principles.example_1**]`, never stacked, never
  forced onto every sentence. Fail a principle that is not in `principles.list` when a list exists. Weave role-guideline "Moving to"
  phrases as short *italic* fragments, never quoted verbatim.

## D. Length and tone (minor)

- **section-length**: No single section is a wall of text. Talent card stays scannable;
  work-summary fields are tight; promo-doc paragraphs are focused, not padded. The promo-doc
  lengths are the lint's (section H, section-length). Rough guidance on the number of stories
  (advisory, by target level): 3-5 for a `levels.mid` case, 4-6 for `levels.senior` and above (glossary).
- **specific-over-generic**: Prefer concrete specifics over generic praise
  ("strong engineer", "great team player") that could apply to anyone.

## E. Failure patterns (flag if the whole document fits one)

Beyond line-level rules, flag the document if it matches a known failure shape:

| Pattern | Tell | Fix |
|---|---|---|
| **resume-doc** | Lists accomplishments with no Situation/Behavior/Impact (or STAR in a promo-doc) | Rewrite each example as SBI (STAR for a promo-doc), show complexity and individual action |
| **hero-doc** | Superlatives everywhere ("exceptional", "world-class"); no metrics | Cut every superlative (see no-superlatives); let numbers carry it; this reads as biased |
| **team-doc** | "We" throughout; the individual is invisible | Use the person's actions; specify what THEY did vs the team |
| **shallow-breadth** | Many thin examples, none deep | Consolidate to fewer, fuller examples that show sustained depth |
| **soft-gaps** | Growth / reasons-not-to-promote dismissed or absent | Name real gaps with specific examples and a coaching plan |
| **feedback-mismatch** | Stated gaps contradict the feedback themes provided | Align the gap narrative with the actual feedback signals |

## F. Reviewer bias self-check (note any the draft may exhibit)

- **recency**: over-weighting recent events; expect dated examples across the full period.
- **halo / horn**: one trait coloring everything; each strength/gap should stand on its own
  evidence.
- **similarity**: praising style/approach that mirrors the author rather than outcomes.
- **central-tendency**: hedged, middle-of-the-road language that avoids a real judgment.
- **confirmation**: only evidence that confirms a pre-picked conclusion; look for counter-evidence.

Note any suspected bias as a flag (not necessarily a failure) so the manager can check it.
(Sections E and F apply to people-review documents.)

## G. Exec-update rules (`exec-update` only)

For a leadership status update, in addition to the shared house rules, enforce:

- **claim-cites-artifact** (major): every significant status claim is backed by a concrete artifact
  in the evidence (a metric, ticket, review, source-document cell, message, or dated meeting note).
  A bare claim with no artifact fails.
- **label-projected** (blocker): a projection, load-test, or target figure is labeled as such, not
  presented as a realized result.
- **green-by-when-red** (blocker): every RED or AT RISK section carries a `Green by: mm/dd` recovery
  date (or `Green by: (unverified)` with a matching Known Gap). GREEN / ON TRACK sections must NOT
  carry the line.
- **green-by-future** (blocker): a `Green by` date is strictly after the report date. A date on or
  before today is a blocker; the correct value is `Green by: (unverified)` with a Known Gap noting
  the slip.
- **date-has-justification** (blocker): every `Green by` date, and every projected/new date that
  differs from the source's original, is followed by a "(because ...)" reason grounded in evidence.
- **top-risks-present** (blocker): a consolidated Top Risks section is present (or an explicit
  "none open").
- **section-coverage** (major): every section the caller listed appears as a block, in order, with
  no invented sections.
- **date-conflict-surfaced** (major): when two sources disagree, the more recent dated source is
  used and the conflict is noted under Known Gaps.

## H. Promo-doc rules (`promo-doc` only)

Judgement rules the gate applies to a promotion document, on top of sections A to F. The
countable twins live in `scripts/promo-lint.py` and run before the gate. Its header lists every
rule id, so no count is repeated here. Each rule below names the quoted-failure form the gate
prints, in the shape `[severity] rule -> offending -> fix`, and every finding quotes the offending
text. Vocabulary: a dimension is a `#### [<Dimension>]` section of the caller's rubric, a criterion
is a rubric sentence under it, a story is the block under a bold-only project title. A story has
three parts with no labels: context (ending in the goal sentence), action, and the result
paragraph that opens "As a result". A list story is a criterion that is a list by nature (the
review record, the on-call record).

Document and stories:

- **readiness-first** (blocker): the run holds a readiness table (one row per rubric criterion,
  columns Criterion, Evidence, Met / Partly / Not met, Gap) ending `Readiness: Ready | Ready with
  gaps | Not ready`, and no document exists for a `Not ready` verdict. Prints: `readiness-first ->
  no readiness verdict in the run (or: verdict Not ready at "<line>") -> write gap-analysis.md
  first, return the table and gap list instead of a document when Not ready`.
- **criterion-fit** (blocker): a story sits under the criterion its context argues. Prints:
  `criterion-fit -> story "<title>" under "<criterion>" argues <other criterion> ("<sentence>") ->
  move the story under <other criterion> or rewrite the context`.
- **story-merged** (major): a project is told once, with all of its work in one story. A
  criterion with no story of its own stays without one when the alternative is a repeat. A second
  mention elsewhere is at most one sentence that repeats the number it needs. The lint's
  `story-once` reads the titles, this rule reads a project retold under another title. Prints:
  `story-merged -> "<project>" told again in "<sentence or title>" -> merge it into the story
  "<title>"`.
- **review-evidence-in-body** (major): the review record and the on-call record sit in the body
  under the criterion that asks for them, never only in an Appendix. Prints:
  `review-evidence-in-body -> criterion "<criterion>" has its evidence only in "<appendix
  heading>" -> move the examples under the criterion`.
- **gap-entries-removed** (major): an entry that reads as a gap, or that carries no outcome, is
  removed, not repaired. A criterion heading left with nothing is filled with one full story or
  taken out. Prints: `gap-entries-removed -> "<entry>" states a gap (or: has no outcome) -> remove
  it, the growth areas hold the gaps`.
- **three-parts-order** (blocker): the paragraphs of a story read as context, action and result
  in that order. Fail when a paragraph carries another part's content or two parts share one
  paragraph. Prints: `three-parts-order -> paragraph <n> "<first sentence>" reads as <part>,
  expected <part> -> move it (or: split it)`.
- **problem-first** (major): the first paragraph states the problem in plain words before the
  project or the candidate's design: why the work mattered and what made it hard, with a number
  that shows scale, in two to four sentences. The lint's `obstacle-first` warns when no absence
  precedes the candidate's first sentence, this rule judges whether a reader could say the
  problem back. Prints: `problem-first -> story "<title>" opens "<first sentences>" -> state the
  problem and its scale before "<the candidate's first verb>"`.
- **no-ready-solution** (major): the context never implies a ready solution existed when the
  candidate's work came first. Prints: `no-ready-solution -> "<sentence>" implies <solution>
  existed -> say what existed when the candidate started`.
- **candidate-is-subject** (major): the candidate is the grammatical subject of what the
  candidate did. A design, a document or a system is never the subject of a sentence about the
  candidate's own decision. The lint's `candidate-subject-share` counts openings, this rule reads
  the sentence. Prints: `candidate-is-subject -> "<sentence>" gives the act to <subject> -> write
  "<name or pronoun> <verb> ..."`.
- **sequence-told** (major): the action tells the sequence in concrete steps: which meeting, what
  was decided, with the numbers. When the candidate raised open questions, the sentence gives
  their count and lists them. Prints: `sequence-told -> "<sentence>" names no step (or: counts
  "<n> questions" and lists none) -> name what happened at each step, list the questions`.
- **result-attached** (major): each number in the result sits beside the action that produced it,
  with its before and after values. The result ends on a measured gain, a credit or quote, or the
  named follow-on work. The lint's `figure-has-verb` and `percent-has-pair` warn on the countable
  half. Prints: `result-attached -> "<sentence>" -> write "<verb> ... <figure> (<before> to
  <after>)" (or: end on the gain, the credit or the follow-on)`.
- **no-concession** (major): the result holds no sentence that concedes what did not move, and no
  sentence that credits the candidate with a change the candidate only approved. Prints:
  `no-concession -> "<sentence>" concedes (or: credits an approval as the work) -> remove it, a
  real gap goes to the growth areas`.
- **unfinished-named** (major): unfinished work is called unfinished, with the one reason and
  what remains. Prints: `unfinished-named -> "<sentence>" reads as finished, the evidence shows
  <state> -> say it is unfinished, why, and what remains`.
- **review-list-findings** (major): the review list opens `Examples:`, and each bullet states a
  finding the candidate made with one verb of finding (identified, prevented, pinpointed, flagged,
  called out). A bullet that only reports a question asked fails. Prints: `review-list-findings ->
  "<bullet>" -> state what the candidate found and what changed`.
- **shout-outs-included** (major): every recognition post the evidence holds for the candidate is
  in the document, linked: in the Introduction and in the result of its story. The manager's own
  congratulation does not count. The lint's `quote-form` reads the block quotes, this rule reads
  the evidence for one that is missing. Prints: `shout-outs-included -> "<recognition artifact>"
  is not in the document -> add it to the result of "<story>" and to the Introduction`.
- **show-not-tell** (major): the judgement twin of the lint's `no-trait-words`: a paraphrased tell
  the denylist misses ("went the extra mile", "raised the bar", "a safe pair of hands") in Why now
  or a story paragraph, or a sentence that asserts a trait the surrounding sentences do not show.
  Prints: `show-not-tell -> "<sentence>" tells <trait> -> replace with the obstacle, the fork, the
  technique or the figure with its verb that shows it`.
- **plain-words-first** (major): a term of the team is written in plain words first, with the
  team's term in round brackets after it, and the sentence says what kind of thing it is. Prints:
  `plain-words-first -> "<term>" in "<sentence>" -> write "<plain words> (<term>)"`.
- **tenure-asides** (minor): a short tenure aside ("five months in") stays only where the owner
  dictated it. Prints: `tenure-asides -> "<aside>" in "<sentence>" -> remove it, or record the
  owner's ruling in the decisions file`.
- **vp-read** (blocker): after reading Why now and the first two stories, the reviewer can state
  in one sentence, quoting the draft, what the candidate did that nobody else on the team was
  doing and why it was hard. When no such sentence can be written, fail, naming the story that
  should have carried it. Prints: `vp-read -> after Why now and stories "<title A>" and
  "<title B>" no draft sentence says what only the candidate did and why it was hard -> add it
  to story "<title>"`.
- **owner-ranked-stories** (blocker): the per-candidate decisions file holds a `story-ranking`
  table (project, rank, one line on why it matters) written by the owner. The order of the
  programs in Why now and the first story under each criterion follow it. A run with no table
  writes `questions.md` listing every candidate project with its evidence strength and no draft.
  Prints: `owner-ranked-stories -> no story-ranking table in the decisions file (or: story
  "<title>" is first under <criterion>, the table ranks "<project>" above it) -> stop and write
  questions.md (or: reorder to the table)`.

Numbers, dates and people:

- **relative-time-computed** (major): every relative time ("three weeks ahead of the committed
  date", "five months in") is computed from two dates the sources hold. The lint's `date-density`
  warns on too many absolute dates, this rule checks the arithmetic of the relative ones. Prints:
  `relative-time-computed -> "<relative time>" has no two source dates (or: the dates give
  <other value>) -> compute it from <date A> and <date B>, or drop it`.
- **scale-numbers-named** (major): a number that shows scale stays, and the sentence names the
  things it counts. Prints: `scale-numbers-named -> "<count> <noun>" in "<sentence>" does not say
  which -> name them`.
- **no-small-money** (minor): no small money figure as proof. The sentence says why the choice
  was cheaper or scaled better. Prints: `no-small-money -> "<figure>" in "<sentence>" -> say why
  the choice cost less or scaled better`.
- **one-total** (major): a count of recognised wins is one total that includes the ones the
  candidate mentored: "delivered six wins (A, B, C, D), including mentoring for two (E, F)".
  Prints: `one-total -> "<sentence>" splits the count -> write one total and name the mentored
  ones inside it`.
- **subset-words** (major): a count that is a subset in its source takes a subset word ("six of
  its", "six of the eight"), never the definite article alone. Prints: `subset-words -> "<the N
  things>" where the source gives <M> in total -> write "N of its M" or "N of the M"`.
- **credit-same-sentence** (blocker, the house rule credit-inline): credit for shared work sits
  in the same sentence as the candidate's part, by role: "under the guidance of a senior
  engineer", "A senior engineer designed and led it. Her part was ...". The lint's
  `credit-not-subtraction` fails the subtraction forms it can match, this rule reads the
  paraphrases, and each credit clause carries its own verb. Prints: `credit-same-sentence ->
  "<sentence>" -> name who led or designed it, by role, in the sentence of the candidate's part`.
- **seniority-named** (major): when feedback or a design change came from a senior person, the
  sentence says so by role ("a principal engineer pointed out"), never "the review found", and a
  group of reviewers carries its seniority ("eight builders, including two senior engineers"). The
  role words are backed per `role-words-held`. Prints: `seniority-named -> "<sentence>" hides who
  said it -> name the role of the person, or the seniority of the group`.
- **no-shared-result** (major): the result does not share the credit for what the candidate led.
  Prints: `no-shared-result -> "<sentence>" shares the result -> write what the candidate led,
  the credit for others sits in the action`.
- **self-started-stated** (major): where the candidate started the work unasked, the story says
  so directly, and only when the ownership audit supports it. Prints: `self-started-stated ->
  story "<title>" does not say who started the work, the evidence shows the candidate did ->
  say so in the context`.
- **role-words-held** (major): a role word on another person in a story (senior builder, principal
  engineer, product manager, bar raiser) attached to a specific act is backed by a people-directory
  row in the evidence or an artifact naming the role. Otherwise the sentence takes `(TO BE
  CONFIRMED)` or the plain word "builder". The lint warns on a story paragraph with a role word and
  no link and no marker, this rule reads the evidence for the rest. Prints: `role-words-held ->
  "<role word>" in "<sentence>" has no directory row or artifact -> write builder, or end the
  sentence (TO BE CONFIRMED), or add the row`.
- **ownership-verdict** (blocker): every ownership verb in a story (led, owned, drove, architected,
  designed, end-to-end) is backed by an attribution line in the ownership audit (a stage document
  beside the draft, `ownership-audit.md` in a run directory or `<stem>.ownership.md` beside a
  fixture) with a verdict SUPPORTED, PARTIALLY SUPPORTED or UNSUPPORTED. A PARTIALLY SUPPORTED
  verdict is carried as a credit by role in the sentence of the candidate's part. Prints:
  `ownership-verdict -> "<verb>" in "<sentence>" has no audit row (or: audit says UNSUPPORTED, or:
  PARTIALLY SUPPORTED with no credit in the sentence) -> qualify the verb, add the attribution, or
  credit the other party in the sentence`.
- **asked-for-by-audited** (major): the person or group a story names as the one who asked for the
  work has one row in the ownership audit with the artifact that shows the ask. Prints:
  `asked-for-by-audited -> "<who asked>" in story "<title>" has no audit row -> add the row with
  the artifact, or name the subject the evidence holds`.
- **asana-date-role** (blocker): every task-tracker date in a result is the task's completion
  date, never its created or due date, and a task whose code fix is another builder's change has
  a row in the ownership audit naming that builder and the verdict. Prints: `asana-date-role ->
  "<sentence>" carries a <created|due> date as the result (or: task "<title>" fixed by another
  builder has no ownership-audit row) -> use the completion date (or: add the audit row and
  qualify the verb)`.
- **ordering-words-stamped** (major): an ordering word between two tool-stamped events (before,
  after, then, once) is used only when the stamps agree with the order claimed. When the stamps
  disagree or sit within minutes of each other, the two events share one clause with no order.
  The lint's `ordering-stamped`, `dates-printed-match-csv` and `dates-csv-coverage` read the dates
  the sentence or the run's `--dates` csv holds, this rule reads the stamps they cannot (a
  tracker's created time, a page's history). Prints: `ordering-words-stamped -> "<sentence>"
  claims <event A> before <event B>, stamps <stamp A> and <stamp B> -> write both in one clause,
  or drop the order`.
- **links-kept** (major): every code review, document or ticket named in a story is a hyperlink
  on the words it proves, and a shortened story keeps every link the longer version had (compare
  `promo-lint.py --counts` before and after). Prints: `links-kept -> story "<title>" dropped <n>
  links in the rewrite (or: "<identifier>" is bare) -> restore the links`.
- **one-cr-once** (major): a code review named in words sits in the action of one story. A repeat
  in a second story is one sentence at most. The lint warns on one sentence and fails on more, for the ids it can parse. Prints: `one-cr-once -> "<review>" in "<story A>" and
  "<story B>" -> keep it where the claim lives`.

Introduction (Why now):

- **why-now-order** (blocker): the programs of Why now follow the owner's `story-ranking` table,
  with `why_now.order` from the caller's config breaking ties only, never the writer's choice and
  never time. Prints: `why-now-order -> programs are ordered <observed> against ranking <order> ->
  reorder by <order>`.
- **why-now-matches-story** (blocker): every Why now clause about a project is a subset of a
  sentence in that project's story. A scope the story limits (one region, one account, one wave)
  is not widened in Why now. Prints: `why-now-matches-story -> Why now "<clause>" widens story
  "<title>" sentence "<sentence>" from <story scope> to <Why now scope> -> narrow the clause to
  the story's scope, or add the wider fact to the story with its evidence`.
- **why-now-no-list** (major): no Why now sentence names more than three projects, and a project
  with no story in Evidence is not named in Why now. Prints: `why-now-no-list -> "<sentence>"
  names <n> projects (or: names "<project>", which has no story) -> split it, or take the project
  out`.
- **impact-plain** (major): a result in Why now is told in words a reader outside the team
  follows: what a defect let a caller do, not the name of the defect. Prints: `impact-plain ->
  "<sentence>" names <term> and not its effect -> say what changed for the customer or the
  caller`.
- **rollup-counts-held** (major): every count in the Why now roll-up sentence has one impact-data
  row, or is a count of the draft's own story titles. Only counts the sources hold are printed.
  The lint warns when a title count disagrees, this rule reads the impact-data file for the rest.
  Prints: `rollup-counts-held -> the roll-up counts "<N noun>" -> add the impact-data row that
  holds it, or count what the draft shows`.
- **scope-no-candidate** (blocker): `## Scope of role` describes the team and the level pair and
  is the scope file's text. The lint fails the candidate's name or alias, a hire or join word and
  a prior-team sentence, this rule reads the rest: a sentence about what the candidate did, or a
  next-level paragraph that is the current-level one with the title changed. Prints:
  `scope-no-candidate -> "<sentence>" is about the candidate (or: the next-level paragraph repeats
  the current-level one) -> replace with the scope file's paragraphs for <level pair>`.
- **candidate-facts** (blocker): the tenure, every "in N months as a <title>" clause and the
  review-count window come from the `candidate-facts` block (prior roles with months, level start
  date, months in level) and run from the level start, never the hire date. A fact the block does
  not hold is a TODO row for the owner, never a guess. The lint fails a day count, this rule reads
  the source. Prints: `candidate-facts -> "<figure>" in "<sentence>" is not in the candidate-facts
  block (or: counts from the hire date) -> take it from the block, or leave it out and add the
  TODO row`.

Best reasons not to promote:

- **growth-area-voice** (blocker): each growth area is the manager's own observation, measured
  against what the rubric asks at the next level, not a summary of what feedback providers said.
  It holds the candidate's strongest pattern with named examples, the gap with one situation,
  then the ask. The lint's `rntp-area-shape` reads the form. Prints: `growth-area-voice -> area
  "<lead>" reports feedback (or: holds no situation for the gap) -> state what the manager saw, in
  one situation, then the ask`.
- **growth-area-themes** (blocker): a growth area never claims a shortfall on a rubric dimension
  that the document's own Evidence proves. It names what the next level asks beyond this one. An
  instance may hold the list of themes its owner accepts. Prints: `growth-area-themes -> area
  "<lead>" says the candidate falls short on <dimension>, which the stories prove -> name what the
  next level adds, from the rubric's next-level lines`.
- **aspiration-not-gap** (blocker): an area that is only the ask, with no observed gap and no
  situation behind it, is an aspiration. Prints: `aspiration-not-gap -> area "<lead>" is an ask
  with no observed gap -> add the situation that shows the gap, or drop the area`.
- **rntp-contradiction** (blocker, document-wide): no area's stated gap is contradicted by a
  story, and no area states as fact a claim that any story marks `(TO BE CONFIRMED)` or `(TO BE
  COLLECTED)`. The scan covers every area against every story. The lint approximates the second
  half by project name plus an initiative phrase, this rule reads every claim. Prints:
  `rntp-contradiction -> gap "<gap sentence>" vs story "<story sentence>" -> narrow the gap to what
  the stories support, or remove the contradicting claim`.
- **pattern-cites-unmarked** (blocker): an area cites a story as an example of a trait only when
  that story asserts the trait in a sentence with no marker. Prints: `pattern-cites-unmarked ->
  area "<sentence>" cites story "<title>" for <trait>, which the story marks "<marked sentence>"
  -> cite a story that asserts it, or drop the example`.
- **provider-gap-addressed** (blocker): every gap a feedback provider states in `## Feedback` is
  covered by one growth area, in the manager's words and with no provider named. Providers change,
  so the check reads the Feedback section present in the document, never a fixed list of names.
  Prints: `provider-gap-addressed -> provider gap "<sentence>" has no growth area -> cover it in an
  area, or record in the decisions file why it is left out`.
- **provider-gap-fallback** (blocker): when the Feedback section is a placeholder (its table rows
  are `(TO BE COLLECTED)` markers), the provider gaps are read from the gap analysis stage
  document's "Provider gaps first" table instead. Prints: `provider-gap-fallback -> gap-analysis
  row "<gap>" has no growth area -> cover it in an area, or record why it is left out`.
- **plain-headings** (major): story titles and area leads are plain words, no abstract nouns
  stacked ("Cultivating proactive strategic opportunity identification"). The lint fails a heading
  with a word from the house denylist, this rule judges titles and leads. A criterion heading is
  the rubric's sentence and is not judged. Prints: `plain-headings -> "<title or lead>" -> rewrite
  in plain words`.

Markers, process and sink:

- **no-process-leak** (blocker): no sentence in the body talks about the writing of the document
  (an earlier draft, an evidence pull, the window the evidence covers, a note that explains the
  document's own codes, what is or is not on record). The reader meets the work, never the
  evidence pipeline. The lint fails the phrases it can match, this rule reads the rest. The
  frontmatter, the run brief and the Sources line are exempt. Prints: `no-process-leak ->
  "<sentence>" -> delete it, the document is the document`.
- **markers-consistent** (blocker): exactly two markers, in round brackets: `(TO BE COLLECTED)`
  or `(TO BE COLLECTED: <what>)` when the data does not exist yet, `(TO BE CONFIRMED)` at the end
  of a sentence whose number or source is unconfirmed. A document that goes to the panel carries
  neither outside Feedback (lint `markers-final`): what cannot be confirmed is left out and listed
  for the owner outside the document, and a marker is never replaced by a guess. Prints:
  `markers-consistent -> "<token>" -> use (TO BE COLLECTED) or (TO BE CONFIRMED) in a draft, leave
  the claim out of a final document`.
- **marker-direction** (major): a link to a document the writer could not fetch sits in a sentence
  ending `(TO BE CONFIRMED)`, unless the ownership audit verified it and the sentence carries
  `(SUPPORTED)` or the workflow config exempts the link. A sentence with the marker and no link,
  number or document title means the data does not exist yet, so the marker is `(TO BE COLLECTED:
  <artifact>)`. The lint fails the first and warns on the second, this rule decides the warnings.
  Prints: `marker-direction -> "<sentence>" -> end it (TO BE CONFIRMED) (or: replace the marker
  with (TO BE COLLECTED: <artifact>))`.
- **marker-propagation** (blocker): a figure the impact-data stage document marks sits in a story
  sentence ending on the same marker, never as fact, and never in Why now. The lint fails every
  match it can read with `--impact-data`, this rule reads the figures the lint's matcher skips (a
  one or two digit count with no unit word). Prints: `marker-propagation -> "<sentence>" prints
  <figure> as fact, impact-data row <n> marks it -> end the sentence with the row's marker, or
  take it out of Why now`.
- **marker-warnings-ruled** (blocker, before the sink write): every lint `marker-direction` warning
  on the draft is ruled on before the document is written to its sink: the sentence takes `(TO BE
  COLLECTED: <artifact>)`, the clause is cut, or the caller's decision to keep it is a row in the
  candidate's decisions file. Prints: `marker-warnings-ruled -> warning "<sentence>" has no ruling
  -> name the artifact, cut the clause, or record the ruling before the sink write`.
- **parked-findings-logged** (major): every reviewer finding the caller parks has one row in the
  candidate's decisions file with the date, the finding, where it was raised and the reviewer's
  advice. Prints: `parked-findings-logged -> finding "<finding>" parked in <file> has no decisions
  row -> add the row with date and the reviewer's advice`.
- **copy-check** (blocker): no run of 8 or more words in the author's prose is shared with a file
  that holds another person's words (the feedback file, reviewer rewrites, calibration samples).
  `scripts/promo-copycheck.py <draft> <source>... --evidence-dir <dir>` lists runs by source, the
  quote lines and the Feedback section are exempt because they are verbatim by rule. A run the
  script prints as `source-held` is recorded as such and passes when it is an identifier,
  data-format or product-name list, and is rewritten when it is a sentence of argument. Prints:
  `copy-check -> "<run>" from <source> -> rewrite in the author's words or move it into a quote
  block with its name and role`.
- **section-length** (major): the lint measures every length (`story-length`, `section-length`,
  `doc-length`, the Why now and growth-area caps). The gate prints the longest offender first and
  says what to cut: `section-length -> "<title>" <n> words -> cut <what> and keep every link`.

> To extend: add rules under the right severity, or add a doc-type note in
> required-sections. Keep rule ids short and stable so verdicts are easy to scan.
