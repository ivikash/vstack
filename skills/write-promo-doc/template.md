# Template: Promotion Document

Build a story across the whole document. Do not restate a work summary as bullets. Two readers:
the "Why now?" introduction is for a VP who reads for two minutes, the stories are for a panel that
reads every line.

## Shapes the lint keys on (exact strings)

`scripts/promo-lint.py` and a workflow's `draft_contract` derive their patterns from this block.
Change a string here first, then the lint, never the other way round. Headings match
case-insensitively, and an H2 may carry a `N. ` prefix (`## 2. Scope of role`).

```
# <Name> - <free text>
## Promotion information            table, first column #
## Scope of role                    the team and the level pair, nothing about the candidate
## Promotion assessment
### Introduction
**Why now?**                        bold-only line
### Evidence                        `### Examples` is accepted
#### [<Dimension>]                  one per dimension of the rubric
#### <criterion sentence(s)>        verbatim from the rubric, the criteria of a dimension on one heading line
**<Project title>**                 bold-only line, the plain project name, optional gloss in round brackets
<context paragraph(s)>              ends in a goal sentence
<action paragraph(s)>
<result paragraph>                  opens "As a result"
> "<quote>"                         optional block quote, verbatim, then a line with the writer's name and role
**<principles.name> demonstrated:** X, Y     one line closes each dimension
### Summary                         optional, fails when present and empty
## Best reasons not to promote
## Work history
## Feedback summary
## Cheat sheet                      optional, outside every word count
Sources used: ... Sources unavailable: ...   last line of a workflow draft
```

| Element | Exact form |
|---|---|
| Title | `# <Name> - <free text>`, for example `# Dana Whitfield - Engineer II to Senior Engineer` |
| Sections | `## Promotion information`, `## Scope of role`, `## Promotion assessment` (holding `### Introduction`, `### Evidence` or `### Examples`, optional `### Summary`), `## Best reasons not to promote`, `## Work history`, `## Feedback summary`, optional `## Feedback` with the providers' words, optional `## Cheat sheet`, optional `## Appendix` (lint required-section) |
| Promotion information | a table whose first column is `#`, one row per field. The lint reads the rows `Employee name`, `Current title`, `Proposed title` and `Time in current level` (lint required-section, scope-no-candidate, scope-current-level, tenure-months) |
| Introduction | the bold-only line `**Why now?**` under `### Introduction`, then one to five prose paragraphs |
| Dimension | `#### [<Dimension>]`, the dimension name from the rubric in square brackets (`#### [Ambiguity]`) |
| Criterion | `#### <criterion sentence>` under its dimension, the rubric's sentence word for word. Write the criteria of one dimension on one heading line, the sentences following one another. A document with one heading per criterion still passes and warns (lint story-shape, criteria-one-line) |
| Story title | a bold-only line under a criterion heading, the plain project name with an optional gloss in round brackets: `**Breakwater Credentials (shared credential cache)**`. No `(primary)`, no criterion in the title, no `### <Project>: <Criterion>` heading, no `**Headline**` line, no `**Qn YYYY, <Project>:**` lead, no printed `**Situation**`, `**Task**`, `**Action**` or `**Result**` label (lint story-title) |
| Story once | two story titles never name the same project. The project is the title text before its first `:` or `(`. A prefix the caller declares as a category of several projects (`PROMO_LINT_STORY_CATEGORIES`) is not a project, and the whole title is compared (lint story-once) |
| Story parts | three or more prose paragraphs with no labels: context that ends in a goal sentence (`with the goal of`, `with the goal that`, `Her goal was`, `His goal was`, `Their goal was`, `The goal was`), action, and a result paragraph that opens `As a result` (lint story-parts) |
| List story | a criterion that is a list by nature (review record, on-call record) is a short list of examples, not a story in three parts. The lint treats a block as a list story when its title matches `PROMO_LINT_LIST_STORIES` (default `on-call\|code review\|review record\|operations`) or when the block under the criterion has no bold title |
| Quote | optional. A block quote under its story with the words in quotation marks, then the writer's name and role on the lines that follow, name first: `> "<verbatim words>"`, `>`, `> <Name>, <role>`. No `(TO BE COLLECTED: quote ...)` placeholder, a story with no quote has no quote block (lint quote-form) |
| Principles line | `**<principles.name> demonstrated:** X, Y` as the last line of each dimension that holds a story (glossary `principles.print_line`, lint principles-line) |
| No pointers | no bracketed pointer `(see ...)`, `(as told ...)`, `(told under ...)`, `(described above)`, `(described below)` outside Feedback (lint no-see-pointer), and no sentence that sends the reader elsewhere (lint pointer-sentence warning) |
| Shared work | credited by function or role in the same sentence as the candidate's act, never as a subtraction. The subtraction form the lint fails (credit-not-subtraction), as one regex the instance copies into its `draft_contract.must_not_match` twin: `with the \w+ (core\|design\|schema\|component) (from\|by\|authored by) (a\|another\|a second\|the) builder\|under (a\|another\|the) [^.]* design\|\b(onto\|into\|on top of) (a\|an\|another\|the) (\w+ ){0,3}(core\|design\|schema) ((that\|which) )?(a\|another\|the) (teammate\|builder\|team)\b` (case-insensitive) |
| People | the narrative names other people by role. A name from the first name column of the Feedback summary table never appears in Why now, a story paragraph or Best reasons not to promote, outside a quote block (lint no-provider-names). No sentence reports feedback as feedback (lint no-provider-talk) |
| Markers | `(TO BE COLLECTED)` or `(TO BE COLLECTED: <artifact>)` when the data does not exist yet, `(TO BE CONFIRMED)` at the end of a sentence whose number or source is unconfirmed. The marker is the LAST token of its sentence, and the clause after `TO BE COLLECTED:` names the artifact only. No other form (lint markers-consistent). A document that goes to the panel carries no marker outside Feedback (lint markers-final with `--final`) |
| Sources line | `Sources used: ... Sources unavailable: ...` as the LAST line of a workflow draft, no semicolon |
| Heading words | no heading contains leverage, play, strategic, proactive, cultivat-, drive alignment, synerg-, holistic or paradigm (lint plain-headings) |
| Empty headings | no heading with nothing under it before the next heading of the same or a higher level. A dimension heading followed by its criterion heading is the one exception (lint empty-heading) |
| Review ids | a code review id (`CR-<n>`, `PR #<n>`, a `/pull/<n>` or `/reviews/<n>` link) sits in the action paragraphs of one story. A repeat in a second story is one sentence at most: one sentence warns, two or more fail (lint one-cr-once) |
| Unfetchable links | a link to a document host the writer cannot fetch sits in a sentence ending `(TO BE CONFIRMED)` or carrying `(SUPPORTED)` after the ownership audit verified it (lint marker-direction) |
| Scope of role | the team and the level pair only, copied from the scope file. Two or more paragraphs: the team and its scale in as many paragraphs as the team needs, then one last paragraph on what the proposed level does on this team, which names the proposed title or its initials (lint scope-current-level). No candidate name or alias, no hire or join date, no "joined" or "hired", no prior-team sentence (lint scope-no-candidate) |
| Tenure | the `Time in current level` row carries a month count, and every tenure figure in Why now is in months. Never days (lint tenure-months) |
| Percentages | a sentence with a percentage carries the values behind it in round brackets after it, with ` to `, ` of ` or ` against `: `cut failures by 99.7% (4,200 a day to 11 a day)`, `40% (120 of 300 pipelines)` (lint percent-has-pair warning, and relative-first in Why now) |
| Dates | a kept date is a month name with its year (`November 2025`) or MM/DD/YYYY. No YYYY-MM-DD outside a URL, a link target or the frontmatter, and no `M/YYYY` or `MM/YYYY` in prose (lint date-format). At most three absolute dates in one story (lint date-density warning) |
| Activity counts | a project story gives no count of code reviews, commits, comments, packages or revisions as proof (lint no-activity-counts warning) |
| Why now | one to five prose paragraphs, at most 500 words, no bullet, no sub-heading, no marker. Links sit on the words they prove. One of the first two sentences carries the months in level, and sentence one carries neither a review count nor a trait word (lint why-now-opener). The roll-up sentence, with at least two counts by type outside brackets, is one of the two sentences after the opener in the first paragraph, or one of the first two of the second paragraph (lint why-now-rollup). Every later paragraph names the candidate in its first sentence (lint why-now-shape). No sentence over 60 words (lint why-now-sentence-shape) |
| Trait words | no word from the `no-superlatives` banlist or trait words and no claim phrase in Why now or a story paragraph. The phrases `diving deep`, `dive deep` and `dove deep`, the principles line, criterion headings and quote blocks are exempt. A trait word inside quotation marks in a sentence is a warning (lint no-trait-words) |
| Ordering words | a story sentence with first, before, then, after or earlier links two or more artifacts only when their dates (MM/DD/YYYY in the sentence, or the run's `--dates` csv) agree with the words (lint ordering-stamped) |
| Printed dates beside links | the `--dates` csv holds the SHIPPED date of each artifact, and a MM/DD/YYYY printed within 40 characters of a linked artifact equals that artifact's csv date (lint dates-printed-match-csv, dates-csv-coverage warning) |
| Best reasons not to promote | two to four areas, no `###` heading. Each area is a paragraph that opens `**<verb ending in ing> ... [<principle>]:**` and holds a sentence with `I want her to`, `I want him to` or `I want them to`. At most 350 words, no marker (lint rntp-area-shape) |
| Cheat sheet | optional table, the last section, one row per story, columns `#`, `Category`, `Project title`, `Description`, `Why is this <target level> scope and not <level below>`, `What was the ambiguity`, `What was the complexity`, `Great points`, `Growth areas` |

Lengths, quotes excluded. A story over 500 words is a warning and over 700 a failure (lint
story-length). The stories of one dimension together over 600 words are a warning (lint
section-length). Scope of role, Why now, Evidence and Best reasons not to promote together over
3,900 words, tables excluded, are a warning (lint doc-length). Which story is cut is a
per-candidate decision kept in the instance, never in this skill.

Exact strings for an instance's `draft_contract` twins (the table above escapes `|` as `\|`, these
are the regexes as the lint holds them, all case-insensitive):

```
credit-not-subtraction, must_not_match:
with the \w+ (core|design|schema|component) (from|by|authored by) (a|another|a second|the) builder|under (a|another|the) [^.]* design|\b(onto|into|on top of) (a|an|another|the) (\w+ ){0,3}(core|design|schema) ((that|which) )?(a|another|the) (teammate|builder|team)\b

no-process-leak phrases, must_not_match:
earlier draft|evidence pull|reviewer of the|readiness row|in the order [a-z]+, then|told once below|working copy|author field|acknowledgement names|on record is|as (hers|his|theirs) is|evidence row|stage document|the evidence in this document|in this document are|codes in this document

no-see-pointer, must_not_match:
\((see|as told|told under|described (above|below))\b[^)]*\)

no-provider-talk, must_not_match:
records? in (their|his|her) feedback|the same feedback records|feedback providers?|in (her|his|their) promotion feedback

goal sentence (story-parts), the forms a context paragraph ends on:
with the goal (of|that)|goal was|(Her|His|Their|The) goal

area lead (rntp-area-shape), the form every area opens on:
^\*\*[A-Z][a-z]+ing\b[^*\[\]]*\[[^\]\[*]+\]:\*\*

marker end, the form every marker sentence ends on:
\((TO BE CONFIRMED|TO BE COLLECTED(: [^()]+)?)\)\.?$

environment the lint reads: PROMO_LINT_CANDIDATE_PRONOUN, PROMO_LINT_CANDIDATE_ALIAS,
PROMO_LINT_LIST_STORIES, PROMO_LINT_HOUSE_RULES, PROMO_LINT_UNVERIFIED_HOSTS, PROMO_LINT_LINK_EXEMPT
arguments: --final (markers-final), --impact-data <impact-data.md> (marker-propagation), --dates <url,date csv of SHIPPED dates> (ordering-stamped, dates-printed-match-csv, window 40 characters), --counts
```

## The document

1. **Title and promotion information**: `# {NAME} - {CURRENT_TITLE} to {PROPOSED_TITLE}`, then
   `## Promotion information`, a table with the columns `#`, `Field`, `Value` and the rows
   Employee name, Manager name ({MANAGER}), Current title ({CURRENT_TITLE}), Proposed title
   ({PROPOSED_TITLE}), Time in current level ({TIME_IN_LEVEL}, a month count from the
   `candidate-facts` block). An instance adds the rows its own form asks for.

2. `## Scope of role`: what the team owns and its scale, then what the CURRENT level does on this
   team, then what the PROPOSED level is expected to be. The text the run config's `scope_file`
   holds for the level pair (`target_level`), copied. It is the same for every candidate of the
   team with that level pair. Nothing about the candidate. Without the file or the level pair the
   run stops and asks.

3. `## Promotion assessment`, `### Introduction`, then the bold-only line `**Why now?**`: for
   the VP reader, written last from the finished stories.

   - Paragraph one opens with the months in level and the prior experience in one sentence.
     The roll-up sentence follows: counts by type of what the candidate delivered (goals of
     the organisation, launches, recognised wins), only the counts the sources hold.
   - Each program gets one or two sentences that lead with the candidate's verb and end on the
     result with its number. A link sits on the words it proves.
   - A closing paragraph covers operations and review work: tickets, on-call reports, review
     counts, tools.
   - Programs appear in the `story-ranking` order. The writer never picks the order.

4. `### Evidence`: one `#### [<Dimension>]` section per dimension of the rubric, in the rubric's
   order. Under it, the criteria of that dimension on one `#### <criterion sentences>` heading
   line, word for word from the rubric, then the stories that prove them.

   - Each project is told once, in one story, with all of its work merged. A criterion with no
     story of its own stays out when the alternative is a repeat.
   - The title is a bold-only line: the plain project name, with a short gloss in round brackets
     when the name alone says nothing to a reader outside the team.
   - Context: the problem in plain words before the project, why it mattered and what made it
     hard, with a number that shows scale. Its last sentence is the goal sentence: "Dana took
     the report, with the goal of ...", "Her goal was ...".
   - Action: every sentence leads with the candidate's verb. A problem is told as "When X
     happened, she did Y". "Diving deep, she found ..." and "She then ..." carry the sequence.
     Shared work names who led or designed it, by role, in the sentence of the candidate's part.
     Every artifact is linked on the words it proves.
   - Result: one paragraph that opens "As a result". Each number sits beside the action that
     produced it, with its before and after values. It ends on a measured gain, a credit, or
     the named follow-on work.
   - Quote: when a provider or a recognition post said it, the words as a block quote under the
     story, verbatim, then the writer's name and role. No placeholder when there is none.
   - A criterion that is a list by nature (the review record, the on-call record) is a short
     list of examples that opens `Examples:`, not a story in three parts.
   - The last line of the dimension is `**<principles.name> demonstrated:** X, Y` (glossary).

5. `### Summary` (optional): leave the heading out when there is nothing to put under it.

6. `## Best reasons not to promote`: two to four growth areas in the manager's own voice, one
   paragraph each, no `###` heading. An area opens with a bold lead that starts with a verb
   ending in ing and ends with one principle in square brackets and a colon:
   `**Proposing the next improvement before being asked [Ownership and Delivery]:**`. Then the
   candidate's strongest pattern with named examples, the gap with one situation, and one
   sentence that starts the ask with "I want her to ..." (or him, or them). At most 350 words
   for the section, no provider named, no marker, nothing that contradicts a story.

7. `## Work history`: one table per employer group, first column `#`.

8. `## Feedback summary`: a table, first column `#`, then the provider's name, title,
   relationship and whether they support the promotion. Rows are `(TO BE COLLECTED)` until real
   feedback exists.

9. `## Feedback` (only once the caller supplies real feedback): one subsection per provider, in
   the summary table's order, in their own words. Never summarise, soften or merge.

10. `## Cheat sheet` (optional, on request): the table of the shapes block, one row per story.
    Every fact in it comes from the document. It sits outside every word count.

11. `## Appendix` (optional): supplementary real evidence that does not earn its own story.

12. Last line of a workflow draft: `Sources used: ... Sources unavailable: ...`.

Placeholders `{NAME}`, `{MANAGER}`, `{CURRENT_TITLE}`, `{PROPOSED_TITLE}`, `{TIME_IN_LEVEL}` are
filled from the supplied evidence. A worked, fictional example that passes the lint is
`evals/fixtures/promo-doc-good.md`.
