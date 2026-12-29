#!/usr/bin/env python3
"""Deterministic lint for a promotion document written by skills/write-promo-doc.

Standard library only. One line per failure, `<rule> <section>: <quoted text or count>`,
exit 1 when anything fails, exit 0 on a clean document. Length failures print first, the
longest offender at the top, because that is the mark reviewers leave most. Warnings
(`warning <rule> ...`) are reported and never change the exit code.

Every regex below is derived from the exact strings pinned in
skills/write-promo-doc/template.md (the "Shapes the lint keys on" block). Change the template
first, then this file, never the other way round. Headings match case-insensitively and an H2
may carry a `N. ` prefix. A line that is only an HTML comment is read as a blank line.

    # <Name> - <free text>
    ## Promotion information            table, first column #
    ## Scope of role                    the team and the level pair, nothing about the candidate
    ## Promotion assessment
    ### Introduction
    **Why now?**                        bold-only line
    ### Evidence                        `### Examples` is accepted
    #### [<Dimension>]                  one per dimension of the rubric
    #### <criterion sentence>           one or more per dimension, verbatim from the rubric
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

This is the narrative shape of 12/29/2026 (docs/decisions/2026-12-29-promo-doc-narrative-shape.md,
ADR 0036). It replaced the shape of 11/24/2026 (a `**Headline**` line, a `**Qn YYYY, Project:**`
lead, four paragraphs per story, a one-paragraph Why now, five lead-ins per reason). There is one
shape and no switch between the two.

Rules of the narrative shape. F fails, W warns:
    required-section    F  the headings above, the title, the bold-only `**Why now?**` line and a
                           Promotion information table whose first column is `#`
    story-shape         F  Evidence holds no `#### [<Dimension>]` heading, or a dimension holds no
                           `#### <criterion sentence>` heading
    story-title         F  a story is a bold-only line under a criterion heading. Fails `(primary)`
                           in a title, a `<Project>: <Criterion>` heading under Evidence, a
                           `**Headline**` line, a `**Qn YYYY, ...:**` lead and a printed
                           `**Situation**`, `**Task**`, `**Action**` or `**Result**` label
    story-once          F  two story titles that name the same project, the text before the first
                           `:` or `(`. A prefix that matches PROMO_LINT_STORY_CATEGORIES is a
                           category of several projects and the whole title is compared (N31).
                           It took over one-story-once
    story-parts         F  a project story has three or more paragraphs, a goal sentence before the
                           result (GOAL) and a paragraph that opens `As a result`. A list story is
                           exempt: its title matches PROMO_LINT_LIST_STORIES (default LIST_STORIES)
                           or the block under a criterion has no bold title
    no-see-pointer      F  a bracketed pointer `(see ...)`, `(as told ...)`, `(told under ...)`,
                           `(described above|below)` on any line outside Feedback
    pointer-sentence    W  a narrative sentence that sends the reader elsewhere (POINTER_SENTENCE)
    quote-form          F  a quote under a story is a block quote: the words in quotation marks,
                           then the writer's name and role on the lines that follow, name first. A
                           `(TO BE COLLECTED: quote ...)` placeholder fails. No quote passes
    candidate-subject-share  W  share of action sentences (the paragraphs after the goal sentence
                           and before the result) that are candidate-led, target
                           CANDIDATE_SUBJECT_SHARE. Candidate-led: opens on the name or pronoun plus
                           a verb, on `When <clause>, <she|he|they|Name>`, on `Diving deep, <pronoun>`
                           or on a short opening phrase of time or place followed by the pronoun.
                           The name matches from its first three letters, so a short form counts
    no-trait-words      F  no word from the no-superlatives banlist or trait words and no claim
                           phrase in Why now or a story paragraph. Exempt: `diving deep`, `dive
                           deep`, `dove deep`, the principles line, criterion headings, quote
                           blocks, the Feedback sections and the form `A strong <level> would have`.
                           W: a trait word inside quotation marks in a sentence, kept only when the
                           words are another person's, verbatim
    why-now-shape       F  one to five prose paragraphs, at most CAP_WHY_NOW words, no bullet, no
                           sub-heading, no marker, and every paragraph after the first names the
                           candidate in its first sentence. Links are allowed. It took over
                           why-now-length and why-now-no-markers
    why-now-opener      F  one of the first two Why now sentences carries a month count, and the
                           first carries neither a review count nor a trait word (N32)
    why-now-rollup      F  the roll-up sentence, with at least two counts outside brackets (digits
                           or number words up to twelve), is one of the two sentences after the
                           opener in the first paragraph or one of the first two of the second
                           paragraph (N32). A roll-up only at the end fails
    no-provider-talk    F  a narrative sentence that reports feedback as feedback (PROVIDER_TALK)
    no-provider-names   F  a name from the first name column of the Feedback summary table in Why
                           now, a story paragraph or Best reasons not to promote, outside a quote
                           block
    no-process-leak     F  a body line that talks about the writing, not the candidate (PROCESS_LEAK)
    markers-final       F  with `--final`: any `(TO BE CONFIRMED)` or `(TO BE COLLECTED` outside
                           Feedback. Without it the marker rules below stand
    date-format         F  no YYYY-MM-DD outside a URL, a link target or the frontmatter, and no
                           `M/YYYY` or `MM/YYYY` in prose. A month name with its year passes
    date-density        W  more than DATES_PER_STORY absolute dates (MM/DD/YYYY, month and year) in
                           one story
    percent-has-pair    W  a sentence with a percentage and no round bracket after it holding
                           ` to `, ` of ` or ` against `
    no-activity-counts  W  in a project story: `<number> (CRs|code reviews|commits|comments|
                           packages|revisions)`. A list story and Why now are exempt
    rntp-area-shape     F  Best reasons not to promote holds two to four areas and no heading.
                           Each area is a paragraph that opens AREA_LEAD and holds a sentence with
                           `I want (her|him|them) to`. At most CAP_RNTP words and no marker
    story-length        W, F  a story over CAP_STORY_WARN words warns and over CAP_STORY fails,
                           quote excluded
    section-length      W  the stories of one dimension together over CAP_SECTION words
    doc-length          W  Scope of role, Why now, Evidence and Best reasons not to promote
                           together over CAP_DOC words, quotes and tables excluded
    empty-heading       F  a heading with nothing under it before the next heading of the same or a
                           higher level, except a dimension heading followed by a criterion heading
    principles-line     W  a dimension that holds a story does not end on one
                           `**<principles.name> demonstrated:**` line

Rules kept from the earlier rounds, each on the new anchors:
    no-semicolons, no-em-dash   every line outside the Feedback sections and outside a block quote,
                        whose words are verbatim
    plain-headings      a heading with a word from the jargon denylist
    bare-identifier     a bare URL, or a review, ticket or document id that is named and not linked
    markers-consistent  only `(TO BE COLLECTED)`, `(TO BE COLLECTED: <artifact>)` and
                        `(TO BE CONFIRMED)`. The marker is the last token of its sentence and the
                        clause after the colon names an artifact, never an explanation
    marker-direction    an unfetchable document link sits in a (TO BE CONFIRMED) sentence, and a
                        (TO BE CONFIRMED) with no artifact in its sentence is a warning
    marker-propagation  with `--impact-data <path>`: a figure in a Why now or story sentence that
                        matches a table row whose LAST cell carries a marker sits in a sentence
                        ending on the same marker. Without the argument one line says it is skipped
    scope-no-candidate  `## Scope of role` fails on the candidate's name (from the title and the
                        Employee name row) or alias (PROMO_LINT_CANDIDATE_ALIAS), on joined, hired,
                        a hire or start date, and on a prior-team sentence
    scope-current-level `## Scope of role` has two or more paragraphs and the last one names the
                        proposed title or its initials (Promotion information rows). The team
                        paragraphs are the same for every candidate of the team (N30)
    tenure-months       tenure is printed in months, never days: the `Time in current level` row
                        and any Why now sentence that gives a day count against a level or role
    relative-first      a Why now sentence that carries both a relative figure and the absolute
                        pair puts the relative first and the absolutes after it in round brackets
    why-now-sentence-shape  no Why now sentence over 60 words, an `On **Project**,` sentence names
                        the candidate within 12 words, and (warning) a sentence under 10 words
                        carries a figure of its own
    rollup-counts-held  warning: a `N projects|initiatives|stories` count in the roll-up sentence
                        disagrees with the story titles
    no-star-labels      a printed `Ownership:` sentence in a story
    credit-not-subtraction  a story sentence matching SUBTRACTION_CREDIT (the regex is published in
                        template.md for the contract twin)
    one-cr-once         F, W  one code review id in the action paragraphs of one story. A repeat in
                           one sentence of another story warns, in two or more sentences it fails. The first
                           story that holds the id is its home (N33)
    criteria-one-line   W  a dimension with more than one criterion heading (N36)
    story-links         a titled story with no link
    ordering-stamped    a story sentence with first, before, then, after or earlier that links two
                        or more artifacts whose dates run against the words (MM/DD/YYYY in the
                        sentence, or `--dates <csv>` of url,date) fails. One linked artifact next
                        to an unlinked artifact noun or a date: warning
    dates-printed-match-csv  with `--dates`: a MM/DD/YYYY printed within 40 characters of a linked
                        artifact equals that artifact's csv date (the shipped date). The nearest
                        link owns the date
    dates-csv-coverage  warning, with `--dates`: such a date beside a link with no csv row
    rntp-contradiction  a growth area states as fact what a story marks, approximation by project
                        name plus an initiative phrase
    rntp-dated-example  a `**Gap**` line with no date
    readiness-first, readiness-banner   the readiness table beside the draft, see below
    warnings: obstacle-first (the first paragraph of a project story names no absence before the
                        candidate's first sentence), figure-has-verb (a result sentence with a
                        number and no verb), role-words-held (a story paragraph gives another
                        person a role and carries no link and no marker)

Retired on 12/29/2026 with the earlier shape: headline-first, headline-number, headline-baseline,
headline-no-identifier, story-lead, story-paragraphs, quote-per-story, why-now-one-paragraph,
rntp-leadins, rntp-intro-counts, reuse-named, journey-countable. Their judgement, where the owner
still holds it, is a row of skills/validate-writing/checklist.md section H.

Hosts the writer cannot fetch are `UNVERIFIED_HOSTS` plus the comma-separated env var
PROMO_LINT_UNVERIFIED_HOSTS. Links the caller has verified by hand are exempt through the env var
PROMO_LINT_LINK_EXEMPT (comma-separated URL substrings) or an adjacent `(SUPPORTED)` tag. The
instance workflow sets both for `vstack check-run`, so no internal host name lives in this file.

Fallback: a draft with no `### Evidence` or `### Examples` heading is still measured per story.
The lint reads the `[<Dimension>]` headings wherever they sit and prints `shape: fallback` as its
first line, then the same per-story rules. A document in the template shape never enters the
fallback, so its output is unchanged.

The readiness table (owner decision D25) is a stage document beside the draft, `<stem>.readiness.md`
for a fixture or `gap-analysis.md` in a run directory, ending `Readiness: Ready | Ready with gaps |
Not ready`. A missing table or a `Not ready` verdict fails `readiness-first`, unless the document
declares the readiness mode `draft_with_readiness` itself: a line opening `**Not ready for
submission**` in the body (the owner asked for a draft over a Not ready verdict). Then a Not ready
verdict passes with a warning, the document must also carry a `## Readiness` section, and a banner
over a Ready verdict fails (`readiness-banner`): banner and verdict always agree. In a declared
draft `story-parts` and the two gaps of `rntp-area-shape` (the number of areas, an area with no
`I want` sentence) are warnings, because the draft holds only what the evidence holds (N35).
With `--final` they fail again.

Only countable rules live here. Judgement rules (wrong criterion, the order of the three parts,
the problem before the project, ownership verdict, contradiction, provider gaps, jargon) are in
skills/validate-writing/checklist.md section H with their quoted-failure forms.
"""
import os
import re
import sys

CAP_STORY_WARN = 500     # story-length warning: one story, quote excluded
CAP_STORY = 700          # story-length failure
CAP_SECTION = 600        # section-length warning: all stories under one dimension together
CAP_WHY_NOW = 500        # why-now-shape failure
CAP_DOC = 3900           # doc-length warning: Scope of role, Why now, Evidence, Best reasons not to promote
CAP_RNTP = 350           # rntp-area-shape failure
WHY_NOW_PARAGRAPHS = 5   # why-now-shape: one to five prose paragraphs
ROLLUP_WINDOW = 2        # why-now-rollup: the roll-up is one of the two sentences after the opener
DATES_PER_STORY = 3      # date-density warning above this many absolute dates in one story
RNTP_AREAS = (2, 4)      # rntp-area-shape: two to four areas

REQUIRED_HEADINGS = [    # (level, accepted titles lower-cased, the form printed in the failure)
    (2, ("promotion information",), "## Promotion information"),
    (2, ("scope of role",), "## Scope of role"),
    (2, ("promotion assessment",), "## Promotion assessment"),
    (3, ("introduction",), "### Introduction"),
    (3, ("evidence", "examples"), "### Evidence"),
    (2, ("best reasons not to promote",), "## Best reasons not to promote"),
    (2, ("work history",), "## Work history"),
    (2, ("feedback summary",), "## Feedback summary"),
]
EVIDENCE_TITLES = ("evidence", "examples")

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
LINK = re.compile(r"\[[^\]]+\]\([^)]+\)")
BARE_URL = re.compile(r"(?<!\()https?://\S+")
BARE_ID = re.compile(r"(?<!\[)\b(CR|review|ticket|doc)[- ]?\d{2,}\b", re.I)
DATE = re.compile(r"\b(\d{1,2}/\d{1,2}(/\d{2,4})?|\d{4}-\d{2}-\d{2}|(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}|Q[1-4] ?\d{2,4})\b")
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'./%:-]*")

# the narrative shape of 12/29/2026
TITLE = re.compile(r"^# (?:\[[^\]]*\]\s*)?(.+?) - \S.*$")          # `# <Name> - <free text>`, a leading `[...]` tag is not the name
WHY_NOW_LINE = re.compile(r"^\*\*Why now\?\*\*\s*$", re.I)
BRACKETED = re.compile(r"^\[(.+)\]\s*$")                           # `#### [<Dimension>]`
BOLD_TITLE = re.compile(r"^\*\*([^*]+)\*\*\s*$")                   # a bold-only line: a story title
PRINCIPLES_LINE = re.compile(r"^\*\*[^*]* demonstrated:\*\*\s*\S")  # `**<principles.name> demonstrated:** X, Y`
PROJECT_CRITERION = re.compile(r"^(.+): ([A-Z][a-z]+(?: (?:and|&|[A-Z][a-z]+)){0,3})$")   # the retired `<Project>: <Criterion>` heading
HEADLINE_LINE = re.compile(r"^\*\*Headline\*\*")
STORY_LEAD = re.compile(r"^\*\*Q[1-4] \d{4}, (.+?):\*\*")          # the retired quarter lead
STAR_LABEL = re.compile(r"^\*\*(Situation|Task|Action|Result)\*\*")
PRIMARY = re.compile(r"\(\s*primary\s*\)", re.I)
LIST_STORIES = r"on-call|code review|review record|operations"     # default of PROMO_LINT_LIST_STORIES
GOAL = re.compile(r"\bwith the goal (of|that)\b|\bgoal was\b|\b(Her|His|Their|The) goal\b")
AS_A_RESULT = re.compile(r"^As a result\b")
SEE_POINTER = re.compile(r"\((see|as told|told under|described (above|below))\b[^)]*\)", re.I)
POINTER_SENTENCE = re.compile(r"\btold under\b|\bdescribed (above|below)\b|\bsee the [^.]{0,60}\bsection\b|\bas above\b|\bpoints? back\b", re.I)
PROVIDER_TALK = re.compile(r"\brecords? in (their|his|her) feedback\b|\bthe same feedback records\b|\bfeedback providers?\b|\bin (her|his|their) promotion feedback\b", re.I)
MONTH_NAME = r"(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
MONTH_YEAR = re.compile(r"\b" + MONTH_NAME + r"\.? (?:19|20)\d{2}\b")
SLASH_MONTH_YEAR = re.compile(r"(?<![\d/])(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}\b(?!/)")   # `11/2025`, never part of MM/DD/YYYY
PERCENT = re.compile(r"\d\s?%")
PAIR_WORD = re.compile(r" (to|of|against) ")
ACTIVITY_COUNT = re.compile(r"\b\d[\d,]*\+? (CRs|code reviews|commits|comments|packages|revisions)\b")
AREA_LEAD = re.compile(r"^\*\*[A-Z][a-z]+ing\b[^*\[\]]*\[[^\]\[*]+\]:\*\*")
I_WANT = re.compile(r"\bI want (her|him|them) to\b")
DIVE_DEEP = re.compile(r"\b(div(?:e|es|ed|ing)|dove) deep(?:ly)?\b", re.I)
SECTION_NAME = re.compile(r"\bBest reasons not to promote\b", re.I)     # the name of a section is not a trait claim
QUOTED_SPAN = re.compile(r"\"[^\"]*\"|\u201c[^\u201d]*\u201d")
QUOTE_MARK = re.compile(r"[\"\u201c\u201d]")
ATTRIBUTION = re.compile(r"^[A-Z][^,]*,\s*\S")
HTML_COMMENT = re.compile(r"^\s*<!--.*-->\s*$")                    # a whole-line comment, as an export of a live document carries, is not prose
NUMBER_WORD = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
OPENING_PHRASE = r"(?:In|On|At|After|Before|By|During|Within|For|From|Since|Once|[A-Z][a-z]+ (?:minutes?|hours?|days?|weeks?|months?) later|\d+ (?:minutes?|hours?|days?|weeks?|months?) later)\b(?:\s+[^\s,]+){0,6}?,?"
PRONOUN_FORMS = {"she": ("she", "her", "hers"), "he": ("he", "him", "his"), "they": ("they", "them", "their", "theirs")}

# round 4 (D49 to D55)
HISTORY_WORD = re.compile(r"\b(joined|hired|hire date|start date|started on|onboarded|was promoted|promoted to)\b", re.I)
PRIOR_TEAM = re.compile(r"\b(prior|previous|former|earlier|last) (team|role|org|group)\b|\bfrom the [A-Z][\w-]*( [A-Z][\w-]*)* team\b|\bcame from\b|\bmoved (over )?from\b|\btransferred (from|in)\b|\bbefore (joining|moving|coming)\b|\bhad been an?\b", re.I)
DAYS = re.compile(r"\b\d[\d,]* days\b", re.I)
TENURE_CONTEXT = re.compile(r"\b(level|role|tenure|in the job|since (joining|hire|starting))\b", re.I)
TITLE_CONTEXT = re.compile(r"\bas an? [A-Z][A-Za-z]*")      # "as an Engineer II", case matters: "as a result" is not a title
RELATIVE = re.compile(r"(?<![.\w])\d[\d.,]*\s?(%|percent|x\b|times\b|-fold\b)|\b\d[\d.,]*\s?(percentage points?)\b", re.I)   # `CR.8X`, a product name, is not a multiplier
ABSOLUTE_PAIR = re.compile(r"\b\d[\d,.]*( [a-zA-Z/]+){0,3} to \d[\d,.]*\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")

MARKER_COLLECTED = re.compile(r"\(TO BE COLLECTED(: [^()]+)?\)")
# the square quote-line form an instance once required (a provider quote that does not exist yet, on its own `> ` line):
# markers-consistent still reads it as a marker, quote-form fails it like every other quote placeholder
MARKER_COLLECTED_QUOTE = re.compile(r"\[TO BE COLLECTED: quote from [^\[\]()]+\]")
MARKER_CONFIRMED = re.compile(r"\(TO BE CONFIRMED\)")
MARKER_ANY = re.compile(r"(?i)[\[(]?\s*(to be collected|to be confirmed|tbd|tbc|todo|unverified|to capture)\b[^)\]\n]*[\])]?")
MARKER_FINAL = re.compile(r"\(TO BE CONFIRMED\)|[(\[]TO BE COLLECTED")

# round 3b (D31 to D40)
SOURCES_LINE = re.compile(r"^Sources( used)?:", re.I)
PROCESS_LEAK = re.compile(r"earlier draft|evidence pull|reviewer of the|readiness row|in the order [a-z]+, then|told once below|working copy|author field|acknowledgement names|on record is|as (hers|his|theirs) is|evidence row|stage document|the evidence in this document|in this document are|codes in this document", re.I)
INITIATIVE = re.compile(r"without a ticket|on her own|on his own|unprompted|initiative", re.I)
REVIEW_ID = re.compile(r"\bCR-(\d+)\b|\bPR #(\d+)|/pull/(\d+)\b|/reviews?/(\d+)\b", re.I)
JARGON = re.compile(r"\b(leverage|play|strategic|proactive|cultivat\w*|drive alignment|synerg\w*|holistic|paradigm)\b", re.I)
ROLE_WORD = re.compile(r"\b(senior builder|product manager|principal engineer|bar[- ]raiser)\b", re.I)   # D41
UNVERIFIED_HOSTS = ["docs.google.com"]
SUPPORTED_TAG = re.compile(r"\(SUPPORTED\)")
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"\u201c])")
MARKER_SPLIT = re.compile(r"(?<=\))\s+(?=[A-Z\"\u201c])")       # a closing marker `)` ends a sentence too (round 4c), a gloss in brackets does not

# round 4 shape (D56 to D70)
CANDIDATE_SUBJECT_SHARE = 0.7   # candidate-subject-share warns under this share of action sentences
MONTHS = re.compile(r"\b\d+ months?\b", re.I)
REVIEW_COUNT = re.compile(r"\b(authored|reviewed|wrote|landed|merged) \d[\d,]*( code)? reviews?\b|\b\d[\d,]* (code )?reviews?\b", re.I)

# round 4c (the first end-to-end review's "What the gate cannot see yet", decisions D72 to D80)
SUBTRACTION_CREDIT = re.compile(r"with the \w+ (core|design|schema|component) (from|by|authored by) (a|another|a second|the) builder|under (a|another|the) [^.]* design|\b(onto|into|on top of) (a|an|another|the) (\w+ ){0,3}(core|design|schema) ((that|which) )?(a|another|the) (teammate|builder|team)\b", re.I)   # credit-not-subtraction, D74, the onto/into/on top of paraphrase D83. The instance copies this string as its contract twin
ORDERING_WORD = re.compile(r"\b(first|before|then|after|earlier)\b", re.I)
ARTIFACT_NOUN = re.compile(r"\b(reviews?|tickets?|documents?|docs?|notes?|designs?|pages?|dashboards?|analys[ie]s|commits?|pull requests?|CR|PR)\b")   # an unlinked event the one-link warning can point at
US_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
MARKER_END = re.compile(r"\((TO BE CONFIRMED|TO BE COLLECTED(: [^()]+)?)\)\.?$")
COLLECTED_CLAUSE = re.compile(r"\b(because|which|whether|so that|since|as the|as no|as nobody)\b", re.I)
WHY_NOW_SENTENCE_CAP = 60      # why-now-sentence-shape, D76
PRONOUN_WINDOW = 12            # words after the closing bold of an `On **Project**,` sentence
ON_PROJECT = re.compile(r"^On \*\*[^*]+\*\*,?\s*(.*)$")
ROLLUP_COUNT = re.compile(r"\b(\d+) (projects?|initiatives?|stories)\b", re.I)
FIGURE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s?(%|percent\b|x\b|times\b|[A-Za-z]+)?")
FIGURE_STOPWORDS = {"and", "of", "to", "in", "a", "an", "the", "or", "per", "at", "on", "by", "for", "from", "with", "into", "across", "than", "that", "its", "was", "is", "are", "were", "ahead", "before", "after", "since", "as"}
BULLET = re.compile(r"^\s*([-*+]|\d+[.)])\s+")
ALTITUDE_FORM = re.compile(r"^A strong [A-Z][\w ]* would have\b")           # D24 counterfactual, exempt from no-trait-words
ABSENCE = re.compile(r"\b(no|never|nobody|no one|nothing|none|not exist(ed)?|could not|couldn't|had no|without|undefined|unowned|missing|lacked|exposed no|did not|had not|unmapped)\b", re.I)
ACTION_VERB = re.compile(r"\b(cut|fell|dropped|rose|reached|shipped|launched|deleted|migrated|closed|reduced|raised|grew|took|went|parsed|passed|adopted|run|runs|ran|infer|inferred|supported|stayed|copied|moved|built|wrote|fixed|removed|finished|landed|returned|served|handled|added|saved|replaced|held|uses|used|extends|extended|merged|delivered|freed|stopped|opened|came|left|put|kept|read|sent|made|got|gone|are|is|were|was)\b|\b[a-z]{3,}ed\b", re.I)
PRONOUNS = ("she", "he", "they")


# no-trait-words data. Until 12/06/2026 the list lived in skills/leadership-writing/house-rules.md and
# was parsed at run time (D63, D71). The pre-registered ablation of that date deleted the file (ADR
# 0031): no replicate opened it, and the lint failed in every condition that lacked it. The list is
# code now, with PROMO_LINT_HOUSE_RULES kept as an override that reads the same `- **no-superlatives**`
# line from a file an instance may still hold.
TRAIT_BANLIST = ('exceptional', 'outstanding', 'world-class', 'best', 'incredible', 'seamless', 'seamlessly', 'flawless', 'stellar', 'phenomenal', 'superb', 'top-notch')
TRAIT_WORDS = ('deep', 'deeply', 'thorough', 'thoroughly', 'rigorous', 'robust', 'strong', 'strongly', 'consistent', 'consistently', 'unusually', 'impressive', 'reliable', 'rapidly', 'instrumental', 'genuine')
TRAIT_CLAIM_PHRASES = ('demonstrates', 'demonstrated', 'demonstrating', 'demonstrated that the cache held', 'ability to', 'well beyond', 'beyond what is expected', 'was responsible for', 'owned quality')


def house_rules_path():
    import os
    return os.environ.get("PROMO_LINT_HOUSE_RULES", "").strip() or None


def trait_denylist(path=None):
    """The no-superlatives banlist, trait words and quoted claim phrases. Built in (above), or read
    from the `- **no-superlatives**: ...` line of the file PROMO_LINT_HOUSE_RULES names. Returns
    (words, phrases, error). A named file that is missing or unparseable is a lint failure, never a
    silent pass."""
    path = path or house_rules_path()
    if not path:
        return list(TRAIT_BANLIST) + list(TRAIT_WORDS), list(TRAIT_CLAIM_PHRASES), None
    try:
        with open(path, encoding="utf-8") as fh:
            line = next((l for l in fh if l.startswith("- **no-superlatives**")), None)
    except OSError:
        return [], [], f"house rules not readable at {path} (PROMO_LINT_HOUSE_RULES)"
    if not line:
        return [], [], f"no `- **no-superlatives**` line in {path}"
    words = []
    for label in (r"Banlist \(not exhaustive\):", r"Trait words[^:]*:"):
        m = re.search(label + r"\s*([^.]+)\.", line)
        if m:
            words += [w.strip() for w in m.group(1).split(",") if w.strip()]
    m = re.search(r"Claim phrases:\s*(.+?)\. Quotes attributed", line)
    phrases = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    if not words or not phrases:
        return words, phrases, f"could not parse the banlist, trait words and claim phrases from {path}"
    return words, phrases, None


def trait_pattern(words, phrases):
    """One regex for the denylist. The three demonstrat- forms become one pattern that passes a
    factual object (`demonstrated that`, `demonstrated the fix`) and fails a trait or principle
    noun (`demonstrated exceptional ownership`, `demonstrating customer obsession`)."""
    alts = [r"\b" + re.escape(w) + r"\b" for w in words]
    for p in phrases:
        if p.startswith("demonstrat"):
            continue
        alts.append(r"\b" + re.escape(p) + r"\b")
    if any(p.startswith("demonstrat") for p in phrases):
        alts.append(r"\bdemonstrat(?:es|ed|ing)\b(?!\s+(?:that|how|why|the|a|an|this|it|its|with|by|in|on|to)\b)")
    return re.compile("|".join(alts), re.I)



def norm_heading(level, title):
    """A heading title lower-cased for matching. An H2 may carry a `N. ` prefix (`## 2. Scope of role`)."""
    t = title.strip()
    if level == 2:
        t = re.sub(r"^\d+\.\s+", "", t)
    return t.lower()


def headings(lines):
    """(line index, level, title) for every heading of the document."""
    return [(i, len(m.group(1)), m.group(2)) for i, l in enumerate(lines) for m in [HEADING.match(l)] if m]


def section_range(lines, heads, titles, level=None):
    """(first body line, end) of the first heading whose normalised title is in `titles` (and whose
    level is `level` when given), the body running to the next heading of the same or a higher
    level. None when the heading is missing."""
    for k, (i, lv, title) in enumerate(heads):
        if norm_heading(lv, title) in titles and (level is None or lv == level):
            end = next((j for j, lv2, _ in heads[k + 1:] if lv2 <= lv), len(lines))
            return i + 1, end
    return None


def header_field(lines, label):
    """The value of a promotion information field: a table row `| n | <Label> | <value> |` or the
    earlier line form `- <Label>: <value>`. `label` is a regex source, matched case-insensitively."""
    line = re.compile(r"^-?\s*(?:" + label + r"):\s*(.+?)\s*$", re.I)
    row = re.compile(r"^\|\s*(?:\d+\s*\|)?\s*(?:" + label + r")\s*\|\s*(.+?)\s*\|\s*$", re.I)
    for l in lines:
        m = line.match(l) or row.match(l)
        if m:
            return m.group(1)
    return None


def title_short_form(title):
    """The initials of a title with its level token kept: `Senior Systems Engineer II` gives
    `SSE II`. None when the title is one word or has no letters to shorten (N30)."""
    if not title:
        return None
    words = re.sub(r"\([^)]*\)", " ", title).split()
    level = words.pop() if len(words) > 1 and re.fullmatch(r"[IVX]+|\d+", words[-1]) else None
    if len(words) < 2:
        return None
    return "".join(w[0].upper() for w in words if w[0].isalpha()) + (f" {level}" if level else "")


EMPLOYEE_NAME = r"employee name"
CURRENT_TITLE = r"current (?:job )?title"
PROPOSED_TITLE = r"proposed (?:job )?title"
TENURE = r"time in current level"


def first_name(lines):
    """The candidate's first name, from the Employee name field or the title."""
    full = header_field(lines, EMPLOYEE_NAME)
    if not full:
        full = next((TITLE.match(l).group(1) for l in lines if TITLE.match(l)), None)
    words_ = re.findall(r"[A-Za-z][A-Za-z'-]*", full or "")
    return words_[0] if words_ else None


def name_pattern(first):
    """A regex source for the candidate's first name that also matches its short forms: the first
    three letters, then any leading part of the rest (`Dan`, `Dana`). A document may use the short
    form in prose and the full form in its title."""
    if not first:
        return None
    head, tail, opt = first[:3], first[3:], ""
    for ch in reversed(tail):
        opt = "(?:" + re.escape(ch) + opt + ")?"
    return re.escape(head) + opt


def candidate_pronoun(story_paragraphs):
    """PROMO_LINT_CANDIDATE_PRONOUN (the instance sets it from the candidate-facts block), else
    the commonest of she, he, they across the story paragraphs."""
    env = os.environ.get("PROMO_LINT_CANDIDATE_PRONOUN", "").strip().lower()
    if env:
        return env
    text = " ".join(story_paragraphs).lower()
    counts = {p: len(re.findall(r"\b" + p + r"\b", text)) for p in PRONOUNS}
    best = max(counts, key=counts.get)
    return best if counts[best] else "she"


def subject_pattern(name, pronoun):
    """Regex source matching the candidate as a subject: the first name (or a short form) or the pronoun."""
    alts = [pronoun]
    if name_pattern(name):
        alts.insert(0, name_pattern(name))
    return "(?:" + "|".join(alts) + ")"


def reference_pattern(name, pronoun):
    """Regex matching any reference to the candidate: the name, the pronoun or its other forms (her, his, their)."""
    alts = list(PRONOUN_FORMS.get(pronoun, (pronoun,)))
    if name_pattern(name):
        alts.insert(0, name_pattern(name))
    return re.compile(r"\b(?:" + "|".join(alts) + r")\b", re.I)


def link_text(s):
    """A sentence with every link replaced by its text, so `[shipped it](url)` reads `shipped it`."""
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)


def opens_on_candidate(sentence, name, pronoun):
    """True when the sentence opens with the candidate's first name or pronoun and a word follows
    (the verb). `Dana's` and `Dana,` do not count, the actor must be the subject."""
    return re.match(r"^" + subject_pattern(name, pronoun) + r"\s+[a-z\[]", sentence, re.I) is not None


def candidate_led(sentence, name, pronoun):
    """candidate-subject-share: an action sentence is candidate-led when it opens on the name or
    pronoun plus a verb (`She then ...` included), on `When <clause>, <she|he|they|Name>`, on
    `Diving deep, <pronoun>`, or on a short opening phrase of time or place followed by the
    pronoun (`In the third meeting she`, `Four days later she`)."""
    t = link_text(sentence)
    subj = subject_pattern(name, pronoun)
    if opens_on_candidate(t, name, pronoun):
        return True
    if re.match(r"^When\b.{0,240}?,\s+" + subj + r"\b", t, re.I):
        return True
    if re.match(r"^Diving deep\b.{0,120}?,\s+" + subj + r"\b", t, re.I):
        return True
    return re.match(r"^" + OPENING_PHRASE + r"\s+" + subj + r"\s+[a-z]", t) is not None


def sentences(paragraph):
    """Sentences of a prose paragraph. A marker after the full stop stays with the sentence it
    closes, and a marker's closing bracket ends a sentence when a capital follows it. A gloss in
    brackets (`the store (XYZ) Then ...`) does not."""
    out = []
    for piece in SENTENCE_SPLIT.split(paragraph):
        start = 0
        for m in MARKER_SPLIT.finditer(piece):
            if MARKER_END.search(piece[start:m.start()].rstrip()):
                out.append(piece[start:m.start()])
                start = m.end()
        out.append(piece[start:])
    return [s.strip() for s in out if s.strip()]


def words(lines, tables=True):
    """Words of a block: headings and block quotes excluded, link targets not counted. `tables`
    False also leaves out table rows (doc-length)."""
    text = "\n".join(l for l in lines if not l.lstrip().startswith(">") and not HEADING.match(l) and (tables or not l.lstrip().startswith("|")))
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return len(WORD.findall(text))


def block_paragraphs(body):
    """Prose paragraphs of a story block: blank-line separated, a bullet line is its own paragraph.
    Headings, block quotes, table rows, the bold title and the principles line are not prose."""
    out, cur = [], []

    def flush():
        if cur:
            out.append(" ".join(cur))
            del cur[:]
    for l in body:
        s = l.strip()
        if not s or HEADING.match(l) or s.startswith(">") or s.startswith("|") or PRINCIPLES_LINE.match(s) or BOLD_TITLE.match(s):
            flush()
            continue
        if BULLET.match(l):
            flush()
            cur.append(BULLET.sub("", l).strip())
            continue
        cur.append(s)
    flush()
    return out


def quote_blocks(body):
    """Runs of consecutive `>` lines of a block, each as the list of its lines without the `>`."""
    out, cur = [], []
    for l in body:
        if l.lstrip().startswith(">"):
            cur.append(l.lstrip()[1:].strip())
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def lint_quote(sec, qlines, fail):
    """quote-form: the words in quotation marks, then the writer's name and role on the lines that
    follow inside the block quote, name first. A placeholder fails, a story with no quote has no
    block quote."""
    joined = " ".join(t for t in qlines if t)
    if "TO BE COLLECTED" in joined:
        fail("quote-form", sec, f"`{excerpt(joined)}` is a placeholder (TO BE COLLECTED), a story with no quote carries no block quote")
        return
    marked = [k for k, t in enumerate(qlines) if QUOTE_MARK.search(t)]
    if not marked:
        fail("quote-form", sec, f"block quote holds no words in quotation marks, a quote is verbatim: `{excerpt(joined)}`")
        return
    attribution = re.sub(r"\s+", " ", " ".join(t for t in qlines[marked[-1] + 1:] if t).replace("*", "").replace("\\", "")).strip()
    if not attribution:
        fail("quote-form", sec, f"no line with the writer's name and role under the quoted words, write `> <Name>, <role>` on its own line: `{excerpt(joined)}`")
    elif not ATTRIBUTION.match(attribution):
        fail("quote-form", sec, f"`{excerpt(attribution)}` is not the writer's name and role in the form `<Name>, <role>`")


def provider_names(lines, heads, exclude=()):
    """no-provider-names: the names in the first name column of the Feedback summary table (the
    first header cell that says provider or name), each as the full name and its words of three
    letters or more. A bracketed alias after the name is dropped. The candidate's own names are
    excluded."""
    rng = section_range(lines, heads, ("feedback summary",))
    if not rng:
        return []
    col, names = None, []
    for l in lines[rng[0]:rng[1]]:
        if not l.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if col is None:
            col = next((k for k, c in enumerate(cells) if re.search(r"\b(provider|name)\b", c, re.I)), None)
            continue
        if col >= len(cells) or re.fullmatch(r"[-: ]*", cells[col]) or "TO BE" in cells[col]:
            continue
        full = re.sub(r"\s*\([^)]*\)", "", cells[col].replace("*", "")).strip()
        if not re.match(r"[A-Z]", full):
            continue
        names.append(full)
        names.extend(w for w in re.findall(r"[A-Z][A-Za-z'-]{2,}", full))
    skip = {e.lower() for e in exclude}
    return sorted({n for n in names if n.lower() not in skip}, key=len, reverse=True)


def strip_brackets(text):
    """Text with every round bracket and what it holds removed, nested ones included."""
    while True:
        cut = re.sub(r"\([^()]*\)", " ", text)
        if cut == text:
            return text
        text = cut


def rollup_counts(sentence):
    """why-now-rollup: the counts of a sentence, a whole number (digits, or a number word from one
    to twelve) followed by a word, outside round brackets. A percentage, a decimal, a date, a year,
    a hyphenated figure (`2,000-host`) and `one of` are not counts."""
    t = strip_brackets(body_text(link_text(sentence)))
    t = MONTH_YEAR.sub(" ", US_DATE.sub(" ", t))
    n = 0
    for m in re.finditer(r"(?<![\w.,/$%-])(\d[\d,]*)\s+(?=[A-Za-z])", t):
        if re.fullmatch(r"(19|20)\d{2}", m.group(1)) or re.match(r"(percent|times|x)\b", t[m.end():], re.I):
            continue
        n += 1
    return n + len(re.findall(r"\b" + NUMBER_WORD + r"\s+(?!of\b)[A-Za-z]", t, re.I))


def percent_has_pair(sentence):
    """percent-has-pair: True when a sentence with a percentage carries, after it, a round bracket
    that holds ` to `, ` of ` or ` against ` (the values behind the percentage)."""
    t = body_text(sentence)
    m = PERCENT.search(t)
    if not m:
        return True
    depth, start = 0, None
    for k in range(m.end(), len(t)):
        if t[k] == "(":
            if depth == 0:
                start = k
            depth += 1
        elif t[k] == ")" and depth:
            depth -= 1
            if depth == 0 and PAIR_WORD.search(t[start:k]):
                return True
    return False


def unverified_hosts():
    import os
    extra = [h.strip() for h in os.environ.get("PROMO_LINT_UNVERIFIED_HOSTS", "").split(",") if h.strip()]
    return UNVERIFIED_HOSTS + extra


def exempt_links():
    import os
    return [s.strip() for s in os.environ.get("PROMO_LINT_LINK_EXEMPT", "").split(",") if s.strip()]


def excerpt(s, n=60):
    s = s.strip()
    return s if len(s) <= n else s[: n - 3] + "..."


READINESS = re.compile(r"^Readiness: (Ready|Ready with gaps|Not ready)\s*$", re.M)


def prose_paragraphs(body):
    """Blank-line separated prose blocks of a section body, headings, blockquotes and table rows
    excluded (Scope of Role, Why now, the reasons intro)."""
    out, cur = [], []
    for l in body:
        if not l.strip() or HEADING.match(l) or l.startswith(">") or l.startswith("|"):
            if cur:
                out.append(" ".join(cur))
                cur = []
            continue
        cur.append(l.strip())
    if cur:
        out.append(" ".join(cur))
    return out


def readiness_path(draft_path):
    """The readiness table is a stage document beside the draft, not a section of it:
    <stem>.readiness.md next to a fixture, or gap-analysis.md in a run directory."""
    import os
    d, base = os.path.split(draft_path)
    stem = base[:-3] if base.endswith(".md") else base
    for cand in (os.path.join(d, stem + ".readiness.md"), os.path.join(d, "gap-analysis.md")):
        if os.path.exists(cand):
            return cand
    return None


NOT_READY_BANNER = re.compile(r"^\*\*Not ready for submission\*\*", re.M)
DRAFT_AREA_GAP = re.compile(r" areas, need | holds no `I want ")     # the rntp-area-shape findings a declared draft may carry (N35)


def lint_readiness(path, draft_text=""):
    """readiness-first. draft_text lets the document declare the draft_with_readiness mode with its banner."""
    banner = bool(NOT_READY_BANNER.search(draft_text or ""))
    if path is None:
        return ["readiness-first document: no readiness table beside the draft (<stem>.readiness.md or gap-analysis.md) with a `Readiness: Ready | Ready with gaps | Not ready` verdict"]
    with open(path, encoding="utf-8") as fh:
        t = fh.read()
    m = READINESS.search(t)
    if not m:
        return [f"readiness-first {path}: no `Readiness: Ready | Ready with gaps | Not ready` verdict line"]
    if not re.search(r"^\| *(?:# *\| *)?Criterion *\| *Evidence *\| *(Met / Partly / Not met|Status) *\| *Gap *\|", t, re.M):   # an optional # column first (house table shape, 11/27/2026)
        return [f"readiness-first {path}: no table with columns Criterion, Evidence, Met / Partly / Not met, Gap"]
    if m.group(1) == "Not ready":
        if banner:
            out = []
            if not re.search(r"^## Readiness$", draft_text, re.M):
                out.append(f"readiness-first {path}: verdict is Not ready and the document carries the Not ready banner, but no `## Readiness` section copies the verdict and table into the document")
            return out
        return [f"readiness-first {path}: verdict is Not ready, the writer returns the table and gap list instead of a document (or the document declares readiness mode draft_with_readiness with a `**Not ready for submission**` banner and a `## Readiness` section)"]
    if banner:
        return [f"readiness-banner {path}: the document carries the `**Not ready for submission**` banner but the verdict is {m.group(1)}, banner and verdict must agree"]
    return []



def candidate_names(lines):
    """The candidate's names the Scope section may not carry: the full name from the title and the
    Employee name field, each of its words of three letters or more, and the alias from
    PROMO_LINT_CANDIDATE_ALIAS (the instance workflow sets it, no alias lives in this file)."""
    names = set()
    fulls = [TITLE.match(l).group(1).strip() for l in lines if TITLE.match(l)]
    if header_field(lines, EMPLOYEE_NAME):
        fulls.append(header_field(lines, EMPLOYEE_NAME).strip())
    for full in fulls:
        names.add(full)
        names.update(w for w in re.findall(r"[A-Za-z][A-Za-z'-]{2,}", full))
    alias = os.environ.get("PROMO_LINT_CANDIDATE_ALIAS", "").strip()
    if alias:
        names.add(alias)
    return sorted(names, key=len, reverse=True)


def lint_scope(body, names, fail):
    """scope-no-candidate (D49): the section is about the team and the proposed level. One failure per
    class per sentence: the candidate's name or alias, a hire or join word (with or without its
    date), a prior-team sentence."""
    text = " ".join(l.strip() for l in body if l.strip() and not HEADING.match(l))
    for s in sentences(text):
        hit = next((n for n in names if re.search(r"\b" + re.escape(n) + r"\b", s)), None)
        if hit:
            fail("scope-no-candidate", "Scope of role", f"`{hit}` names the candidate, the section is about the team and the proposed level: `{excerpt(s)}`")
        hw = HISTORY_WORD.search(s)
        if hw:
            what = "a hire or join date" if DATE.search(s) or re.search(r"\b(19|20)\d{2}\b", s) else "the candidate's history"
            fail("scope-no-candidate", "Scope of role", f"`{hw.group(0)}` gives {what}, that belongs in the promotion information or a story: `{excerpt(s)}`")
        pt = PRIOR_TEAM.search(s)
        if pt:
            fail("scope-no-candidate", "Scope of role", f"`{pt.group(0)}` is a prior-team sentence: `{excerpt(s)}`")


def tenure_days(s):
    """A day count used as a tenure unit: `N days` in a sentence that also names a level, a role,
    tenure or a title (`as an Engineer II`). `2 days ahead of the deadline` is a delivery figure and
    is left alone (D50)."""
    m = DAYS.search(s)
    if m and (TENURE_CONTEXT.search(s) or TITLE_CONTEXT.search(s)):
        return m.group(0)
    return None


def relative_first(s):
    """relative-first (D51). Returns the failure text for a sentence that carries both a relative
    figure and an absolute pair in the wrong order or without the round brackets, else None."""
    r, a = RELATIVE.search(s), ABSOLUTE_PAIR.search(s)
    if not r or not a:
        return None
    if a.start() < r.start():
        return f"absolutes `{a.group(0)}` come before the relative `{r.group(0).strip()}`, write the relative first and the absolutes in round brackets"
    between = s[r.end():a.start()]
    if between.count("(") <= between.count(")"):
        return f"absolutes `{a.group(0)}` follow the relative `{r.group(0).strip()}` but not in round brackets"
    return None


def body_text(line):
    """A line with its link targets and bare URLs removed, for rules that read dates in prose."""
    return BARE_URL.sub("", re.sub(r"\]\([^)]*\)", "]", line))


# --- round 4c: the stage documents the lint may read ---------------------------------------------

def figure_text(text):
    """Prose with the tokens that look like figures but are not removed: link targets, bare URLs,
    code review ids, dates (year-first, MM/DD/YYYY and M/D), and the thousands commas."""
    t = body_text(text)
    t = re.sub(r"\b(CR|PR)[- #]?\d+\b", " ", t)
    t = ISO_DATE.sub(" ", t)
    t = re.sub(r"\b\d{1,2}/\d{1,2}(/\d{2,4})?\b", " ", t)
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    return t


def figures(text):
    """The figures of an impact-data cell as (number, unit) keys. A number with three or more digits,
    a decimal point, a percent or an x-factor is a figure on its own (unit kept for % and x). A one
    or two digit integer is a figure only with the unit word that follows it (`7 months`, `5 s`),
    because a bare `7` matches half the document. Normalises percent to % and times to x."""
    out = []
    for m in FIGURE.finditer(figure_text(text)):
        num, unit = m.group(1), (m.group(2) or "").lower()
        num = num.rstrip(".")
        unit = {"percent": "%", "times": "x"}.get(unit, unit)
        digits = re.sub(r"\D", "", num)
        if not digits:
            continue
        if len(digits) >= 3 or "." in num or unit in ("%", "x"):
            out.append((num, unit if unit in ("%", "x") else ""))
        elif unit and unit not in FIGURE_STOPWORDS and len(unit) >= 1 and unit.isalpha():
            out.append((num, unit))
    return out


def figure_in(sentence, key):
    """True when the figure key appears in the sentence (commas, link targets and dates removed)."""
    num, unit = key
    t = figure_text(sentence)
    n = re.escape(num)
    if unit == "%":
        return re.search(r"(?<![\d.])" + n + r"\s?(%|percent\b)", t, re.I) is not None
    if unit == "x":
        return re.search(r"(?<![\d.])" + n + r"\s?(x\b|times\b)", t, re.I) is not None
    if unit:
        return re.search(r"(?<![\d.])" + n + r"\s?" + re.escape(unit.rstrip("s")) + r"s?\b", t, re.I) is not None
    return re.search(r"(?<![\d.])" + n + r"(?![\d.]\d)", t) is not None


def impact_rows(path):
    """Marked rows of an impact-data stage document: every table row whose first cell is a row
    number and whose LAST cell (the status, `Evidence holds` or `Status`) carries (TO BE CONFIRMED)
    or (TO BE COLLECTED. Returns (row number, marker, figure keys, number cell). When the status cell
    itself names figures in the sentence that carries the marker (`The 7 months claim is not in any file (TO BE CONFIRMED)`), those are the marked figures
    and the number cell's held figures stay free. Otherwise every figure of the number cell is
    marked (marker-propagation, D72)."""
    rows = []
    with open(path, encoding="utf-8") as fh:
        for l in fh:
            if not l.startswith("|"):
                continue
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if len(cells) < 3 or not re.fullmatch(r"\d+", cells[0]):
                continue
            status = cells[-1]
            if "(TO BE CONFIRMED)" in status:
                marker = "(TO BE CONFIRMED)"
            elif "(TO BE COLLECTED" in status:
                marker = "(TO BE COLLECTED"
            else:
                continue
            marked = [seg for seg in re.split(r"(?<=\.)\s+", status) if "(TO BE" in seg]
            keys = figures(" ".join(marked)) or figures(cells[1])
            if keys:
                rows.append((cells[0], marker, keys, cells[1]))
    return rows


def sentence_marker(sentence):
    """The marker a sentence ends on: `(TO BE CONFIRMED)`, `(TO BE COLLECTED`, or None."""
    m = MARKER_END.search(sentence.strip())
    if not m:
        return None
    return "(TO BE CONFIRMED)" if m.group(1) == "TO BE CONFIRMED" else "(TO BE COLLECTED"


def lint_marker_propagation(sec, sentence, rows, fail, why_now=False):
    """marker-propagation (D72): a figure that matches a marked impact-data row sits in a sentence
    ending on the same marker. In Why now no marker is allowed (D55), so the figure moves to its
    story. One failure per row per sentence."""
    ending = sentence_marker(sentence)
    for n, marker, keys, cell in rows:
        hit = next((k for k in keys if figure_in(sentence, k)), None)
        if hit is None or ending == marker:
            continue
        shown = (hit[0] + (" " + hit[1] if hit[1] and hit[1] not in ("%", "x") else hit[1])).strip()
        where = "move the figure to its story and end that sentence with the marker (D55)" if why_now else f"end the sentence with `{marker}{')' if marker.endswith('COLLECTED') else ''}`"
        fail("marker-propagation", sec, f"`{shown}` matches impact-data row {n} (`{excerpt(cell, 40)}`) whose status carries {marker}{')' if marker.endswith('COLLECTED') else ''}, {where}: `{excerpt(sentence)}`")


def lint_marker_form(sec, sentence, fail):
    """markers-consistent, the form half (D75, D46): a marker is the last token of its sentence, and
    the clause after `TO BE COLLECTED:` names an artifact, not an explanation (no because, which,
    whether, so that, since). The CONFIRMED position is also checked per line above."""
    for m in MARKER_COLLECTED.finditer(sentence):
        tail = sentence[m.end():].strip().lstrip(".").strip()
        if tail:
            fail("markers-consistent", sec, f"`(TO BE COLLECTED ...)` is not the last token of its sentence, `{excerpt(tail, 40)}` follows it (D75): `{excerpt(sentence)}`")
        inner = (m.group(1) or "")[2:]
        if inner and (COLLECTED_CLAUSE.search(inner) or len(inner.split()) > 12):
            fail("markers-consistent", sec, f"`(TO BE COLLECTED: {excerpt(inner, 40)})` explains instead of naming the artifact, the stage document holds the reason (D46, D75): `{excerpt(sentence)}`")


def read_dates(path):
    """`url,date` rows of a dates csv. The date is MM/DD/YYYY or YYYY-MM-DD, returned as (y, m, d)."""
    out = {}
    with open(path, encoding="utf-8") as fh:
        for l in fh:
            if "," not in l or l.lower().startswith("url,"):
                continue
            url, date = (x.strip() for x in l.strip().rsplit(",", 1))
            d = parse_date(date)
            if url and d:
                out[url] = d
    return out


def parse_date(s):
    m = US_DATE.search(s)
    if m:
        return (int(m.group(3)), int(m.group(1)), int(m.group(2)))
    m = ISO_DATE.search(s)
    if m:
        y, mo, d = m.group(0).split("-")
        return (int(y), int(mo), int(d))
    return None


def artifact_dates(sentence, dates):
    """(label, url, date) per linked artifact in a sentence. The date is the csv row for the url
    (exact or substring), else the first MM/DD/YYYY after the link before the next link, else the
    one before it since the previous link."""
    links = list(re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)", sentence))
    out = []
    for i, m in enumerate(links):
        url = m.group(2)
        d = dates.get(url) or next((v for k, v in dates.items() if k in url or url in k), None)
        if d is None:
            after = sentence[m.end(): links[i + 1].start() if i + 1 < len(links) else len(sentence)]
            before = sentence[links[i - 1].end() if i else 0: m.start()]
            d = parse_date(after) or parse_date(before)
        out.append((m.group(1), url, d))
    return out


def lint_ordering(sec, sentence, dates, have_dates, fail, warnings):
    """ordering-stamped (D73, D81): a story sentence (any paragraph between the Headline and the
    quote, not only the action paragraph) with first, before, then, after or earlier that
    links two or more dated artifacts whose dates run against the words fails. The claimed order is
    the textual order, reversed for a pair with `after` or `earlier` between them, or with `before`
    ahead of both. One linked artifact: warning. A linked artifact with no readable date when a dates
    file was given: warning. The checklist blocker ordering-words-stamped reads the stamps the lint
    cannot."""
    ow = ORDERING_WORD.search(sentence)
    if not ow:
        return
    arts = artifact_dates(sentence, dates)
    if not arts:
        return
    if len(arts) == 1:
        rest = re.sub(r"\[[^\]]+\]\([^)]+\)", " ", sentence)
        if ARTIFACT_NOUN.search(rest) or US_DATE.search(rest):
            warnings.append(f"warning ordering-stamped {sec}: `{ow.group(0)}` orders one linked artifact against an event with no stamp in the sentence, link the other event or drop the order (checklist ordering-words-stamped, D73): `{excerpt(sentence)}`")
        return
    for label, url, d in arts:
        if d is None and have_dates:
            warnings.append(f"warning ordering-stamped {sec}: no date for `{label}` ({excerpt(url, 40)}) in the sentence or the dates file, the order it sits in cannot be checked (D73)")
    spans = [m for m in re.finditer(r"\[[^\]]+\]\([^)]+\)", sentence)]
    head = sentence[: spans[0].start()]
    for i in range(len(arts) - 1):
        a, b = arts[i], arts[i + 1]
        if a[2] is None or b[2] is None:
            continue
        between = sentence[spans[i].end(): spans[i + 1].start()]
        reversed_pair = re.search(r"\b(after|earlier)\b", between, re.I) is not None or (i == 0 and re.search(r"\bbefore\b", head, re.I) is not None and not re.search(r"\b(first|then|after|earlier)\b", between, re.I))
        earlier, later = (b, a) if reversed_pair else (a, b)
        if earlier[2] == later[2]:
            warnings.append(f"warning ordering-stamped {sec}: `{earlier[0]}` and `{later[0]}` carry the same date, write both in one clause with no order (checklist ordering-words-stamped, D44)")
        elif earlier[2] > later[2]:
            fail("ordering-stamped", sec, f"`{excerpt(sentence)}` claims `{earlier[0]}` before `{later[0]}`, dates {fmt_date(earlier[2])} and {fmt_date(later[2])} run the other way, write both in one clause or drop the order (checklist ordering-words-stamped, D73)")


def fmt_date(d):
    return f"{d[1]:02d}/{d[2]:02d}/{d[0]}"


DATE_LINK_WINDOW = 40          # dates-printed-match-csv, D82: characters between a printed date and the link it belongs to
CROSS_REFERENCE = re.compile(r"\b(above|below|earlier)\b", re.I)   # why-now-sentence-shape floor, D85: `<figure> above` is not the sentence's own figure
WHY_NOW_SENTENCE_FLOOR = 10    # why-now-sentence-shape floor, D85


def lint_dates_printed(sec, sentence, dates, fail, warnings=None):
    """dates-printed-match-csv (D82, blocker when `--dates` is given): a MM/DD/YYYY date printed
    within DATE_LINK_WINDOW characters of a linked artifact equals that artifact's csv date. The
    csv holds the SHIPPED date and the draft prints the shipped date, so a created date beside a
    review link (the reader cannot see which one it is) fails naming both. The nearest link owns
    the date. A link with no csv row is a `dates-csv-coverage` warning (D86): the date it carries
    is not checked by anything, so the writer adds the row or moves the date. Because the nearest
    link owns the date, a neighbouring link's date never fires on a link with no row."""
    links = list(re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)", sentence))
    if not links:
        return
    for dm in US_DATE.finditer(sentence):
        def gap(lm):
            return max(0, lm.start() - dm.end(), dm.start() - lm.end())
        nearest = min(links, key=gap)
        if gap(nearest) > DATE_LINK_WINDOW:
            continue
        url = nearest.group(2)
        row = dates.get(url) or next((v for k, v in dates.items() if k in url or url in k), None)
        if row is None:
            if warnings is not None:
                warnings.append(f"warning dates-csv-coverage {sec}: `{dm.group(0)}` beside `{nearest.group(1)}` has no dates.csv row, so nothing checks it, add a row for {url} or move the date (D86): `{excerpt(sentence)}`")
            continue
        printed = parse_date(dm.group(0))
        if printed and printed != row:
            fail("dates-printed-match-csv", sec, f"`{dm.group(0)}` beside `{nearest.group(1)}` is not the dates file's {fmt_date(row)} for it, the draft prints the shipped date the csv holds, so one of the two is the created date (D82): `{excerpt(sentence)}`")


def lint_why_now_sentence_shape(sentence, k, name, pronoun, fail, warnings=None):
    """why-now-sentence-shape (D76): no Why now sentence over WHY_NOW_SENTENCE_CAP words, and an
    `On **Project**,` sentence names the candidate (pronoun or first name) within PRONOUN_WINDOW
    words after the closing bold. Floor (D85, warning): a sentence under WHY_NOW_SENTENCE_FLOOR
    words with no figure of its own, a `<figure> above|below|earlier` cross-reference is not its
    own, carries no new fact for the VP."""
    n = len(WORD.findall(sentence.replace("**", "")))
    if n > WHY_NOW_SENTENCE_CAP:
        fail("why-now-sentence-shape", "Why now", f"sentence {k + 1} runs {n} words, cap {WHY_NOW_SENTENCE_CAP}, split it (D76): `{excerpt(sentence)}`")
    if warnings is not None and n < WHY_NOW_SENTENCE_FLOOR:
        own = [m for m in re.finditer(r"\d[\d,.]*%?", sentence) if not CROSS_REFERENCE.search(sentence[m.end(): m.end() + 24])]
        if not own:
            warnings.append(f"warning why-now-sentence-shape Why now: sentence {k + 1} runs {n} words, floor {WHY_NOW_SENTENCE_FLOOR}, and carries no figure of its own, a cross-reference tells the VP nothing new, cut it or fold its fact into the project's sentence (D85): `{excerpt(sentence)}`")
    m = ON_PROJECT.match(sentence)
    if m:
        head = WORD.findall(m.group(1).replace("**", ""))[:PRONOUN_WINDOW]
        subj = {pronoun} | ({name.lower()} if name else set())
        if not any(w.lower().strip(".,'") in subj or w.lower().strip(".,").rstrip("'s") in subj for w in head):
            fail("why-now-sentence-shape", "Why now", f"`On **Project**,` sentence holds `{pronoun}` or `{name}` back past {PRONOUN_WINDOW} words, the candidate's verb comes right after the project (D76): `{excerpt(sentence)}`")



def lint_rollup_counts(sentence, projects, n_stories, warnings):
    """rollup-counts-held (D77, warning): a `N projects`, `N initiatives` or `N stories` count in the
    Why now roll-up sentence agrees with the story titles (distinct projects, or titles for
    stories). The checklist row of the same name reads the impact-data rows for the other counts."""
    for m in ROLLUP_COUNT.finditer(sentence):
        n, noun = int(m.group(1)), m.group(2).lower()
        actual = n_stories if noun.startswith("stor") else len(projects)
        if actual and n != actual:
            warnings.append(f"warning rollup-counts-held Why now: the roll-up sentence counts `{m.group(0)}`, the draft has {actual} {'story titles' if noun.startswith('stor') else 'distinct story projects'} (D77): `{excerpt(sentence)}`")


def evidence_dimensions(lines, lo, hi):
    """(name, first body line, end) for every `[<Dimension>]` heading between lo and hi, at the
    shallowest level that holds one. A dimension runs to the next bracketed heading of that level
    or to a shallower heading. A non-bracketed heading inside it is a criterion heading."""
    hs = [(i, len(m.group(1)), m.group(2)) for i in range(lo, hi) for m in [HEADING.match(lines[i])] if m]
    levels = sorted({lv for _, lv, t in hs if BRACKETED.match(t)})
    if not levels:
        return []
    level, out = levels[0], []
    for k, (i, lv, t) in enumerate(hs):
        b = BRACKETED.match(t)
        if lv == level and b:
            end = next((j for j, lv2, t2 in hs[k + 1:] if lv2 < level or (lv2 == level and BRACKETED.match(t2))), hi)
            out.append((b.group(1).strip(), i + 1, end))
    return out


def dimension_blocks(body):
    """(criterion, title, block lines) for a dimension body. A heading is a criterion. A bold-only
    line is a story title and opens a block. The lines under a criterion before its first title
    are an untitled block (title None): a list by nature, or prose that is no story. The principles
    line closes the block above it."""
    out, state = [], {"crit": None, "title": None, "cur": []}

    def close():
        if state["title"] is not None or any(x.strip() for x in state["cur"]):
            out.append((state["crit"], state["title"], state["cur"]))
        state["title"], state["cur"] = None, []
    for l in body:
        s = l.strip()
        m = HEADING.match(l)
        if m:
            close()
            state["crit"] = m.group(2)
        elif PRINCIPLES_LINE.match(s):
            close()
        elif BOLD_TITLE.match(s):
            close()
            state["title"] = BOLD_TITLE.match(s).group(1).strip()
        else:
            state["cur"].append(l)
    close()
    return out


def project_key(title, categories=None):
    """The project a story title names: its text before the first `:` or `(` (story-once). A
    prefix that matches PROMO_LINT_STORY_CATEGORIES is a category that holds several projects, so
    the whole title is the key (N31)."""
    key = re.split(r"[:(]", title, 1)[0].strip().lower()
    if categories and categories.fullmatch(key):
        return title.strip().lower()
    return key


def lint_title_lines(lines, lo, hi, fail):
    """story-title, the line forms of the retired shape anywhere under Evidence: a
    `<Project>: <Criterion>` heading, a `**Headline**` line, a `**Qn YYYY, ...:**` lead and a
    printed `**Situation**`, `**Task**`, `**Action**` or `**Result**` label."""
    for i in range(lo, hi):
        s = lines[i].strip()
        m = HEADING.match(lines[i])
        if m:
            if not BRACKETED.match(m.group(2)) and PROJECT_CRITERION.match(m.group(2)):
                fail("story-title", f"line {i + 1}", f"heading `{excerpt(m.group(2))}` is in the `<Project>: <Criterion>` form, a story is a bold-only title under its criterion heading")
        elif HEADLINE_LINE.match(s):
            fail("story-title", f"line {i + 1}", f"`**Headline**` line, a story opens with its bold-only title and then its context: `{excerpt(s)}`")
        elif STORY_LEAD.match(s):
            fail("story-title", f"line {i + 1}", f"`{STORY_LEAD.match(s).group(0)}` is a quarter lead, the context paragraph opens in plain prose")
        elif STAR_LABEL.match(s):
            fail("story-title", f"line {i + 1}", f"`**{STAR_LABEL.match(s).group(1)}**` is a label the reader sees, the three parts of a story carry no labels")


def review_ids(text):
    """Code review identifiers in a paragraph, normalised to the digits: CR-<n>, PR #<n>, a
    /pull/<n> or /reviews/<n> link target (one-cr-once, D37)."""
    return {next(g for g in m.groups() if g) for m in REVIEW_ID.finditer(text)}


def lint_stories(blocks, fail, warn, length_fails, warnings, counts, trait_check, narrative, name, pronoun, impact, dates):
    """Per-story rules over (dimension, criterion, title, block lines). A titled block is a story,
    a project story unless its title matches the list pattern. An untitled block is read sentence
    by sentence only. Returns (projects named inside a marked sentence, distinct project keys,
    number of titled stories)."""
    try:
        list_rx = re.compile(os.environ.get("PROMO_LINT_LIST_STORIES", "").strip() or LIST_STORIES, re.I)
    except re.error as e:      # a broken pattern is a failure line, never a crash the caller could read as a pass
        fail("story-parts", "document", f"PROMO_LINT_LIST_STORIES is not a regular expression ({e}), the default list pattern is used")
        list_rx = re.compile(LIST_STORIES, re.I)
    hosts, exempt = unverified_hosts(), exempt_links()
    told, review_sites, marked_projects, by_dim = {}, {}, {}, {}
    categories = None
    if os.environ.get("PROMO_LINT_STORY_CATEGORIES", "").strip():
        try:
            categories = re.compile(os.environ["PROMO_LINT_STORY_CATEGORIES"].strip(), re.I)
        except re.error as e:
            fail("story-once", "document", f"PROMO_LINT_STORY_CATEGORIES is not a regular expression ({e}), no title prefix is read as a category")
    keys = sorted({project_key(t) for _, _, t, _ in blocks if t})
    subject_hits, subject_total, subject_offenders = 0, 0, []
    for dim, crit, title, body in blocks:
        paras = block_paragraphs(body)
        sec = f"{dim} > {title}" if title else f"{dim} > {excerpt(crit or '(no criterion)', 40)}"
        project_story = title is not None and not list_rx.search(title)
        if title is not None:
            if PRIMARY.search(title):
                fail("story-title", sec, "`(primary)` in the title, the title is the plain project name with an optional gloss in round brackets")
            told.setdefault(project_key(title, categories), []).append(f"{dim} > {title}")
            n = words(body)
            counts.append(f"words {sec}: {n} (warn above {CAP_STORY_WARN}, cap {CAP_STORY})")
            by_dim.setdefault(dim, []).append(n)
            if n > CAP_STORY:
                length_fails.append((n - CAP_STORY, f"story-length {sec}: {n} words, cap {CAP_STORY}"))
            elif n > CAP_STORY_WARN:
                warn("story-length", sec, f"{n} words, target at most {CAP_STORY_WARN}, fails above {CAP_STORY}")
            links = len(LINK.findall("\n".join(body)))
            counts.append(f"links {sec}: {links}")
            if links == 0:
                fail("story-links", sec, "0 links, every named artifact is a hyperlink on the words it proves")
            prose = body_text(" ".join(paras))
            ndates = len(US_DATE.findall(prose)) + len(MONTH_YEAR.findall(prose))
            if ndates > DATES_PER_STORY:
                warn("date-density", sec, f"{ndates} absolute dates, target at most {DATES_PER_STORY}, a date that only says when becomes relative time")
        ri = next((k for k, p in enumerate(paras) if AS_A_RESULT.match(p)), None)
        gi = next((k for k, p in enumerate(paras[:ri] if ri is not None else paras) if GOAL.search(p)), None)
        if project_story:
            # story-parts: context ending in a goal sentence, action, a result paragraph
            if len(paras) < 3:
                fail("story-parts", sec, f"{len(paras)} prose paragraphs, need 3 or more: context that ends in a goal sentence, action, and the result")
            if gi is None:
                fail("story-parts", sec, "no goal sentence before the result (`with the goal of`, `Her goal was`, `The goal was`), end the context on what the candidate set out to reach")
            if ri is None:
                fail("story-parts", sec, "no paragraph opens `As a result`, the result is one paragraph of its own")
            # obstacle-first (D65, warning): an absence construction before the candidate's first sentence
            if paras:
                before = []
                for s in sentences(paras[0]):
                    if opens_on_candidate(s, name, pronoun):
                        break
                    before.append(s)
                if not any(ABSENCE.search(s) for s in before):
                    warn("obstacle-first", sec, f"the first paragraph names no absence (no <noun>, nobody, could not, had no) before the candidate's first sentence, state the problem in concrete nouns first (D65): `{excerpt(paras[0])}`")
            action = paras[(gi + 1 if gi is not None else 1):(ri if ri is not None else len(paras))]
            for p in action:
                for s_ in sentences(p):
                    for rid in set(review_ids(s_)):
                        review_sites.setdefault(rid, {})
                        review_sites[rid][sec] = review_sites[rid].get(sec, 0) + 1
                # candidate-subject-share (warning, document-wide): candidate-led action sentences
                for s in sentences(p):
                    if ALTITUDE_FORM.match(s):
                        continue
                    subject_total += 1
                    if candidate_led(s, name, pronoun):
                        subject_hits += 1
                    else:
                        subject_offenders.append(f"{sec}: `{excerpt(s, 50)}`")
            for p in paras:
                ac = ACTIVITY_COUNT.search(body_text(link_text(p)))
                if ac:
                    warn("no-activity-counts", sec, f"`{ac.group(0)}` counts activity, say what the work covered in plain words: `{excerpt(p)}`")
            if ri is not None:
                # figure-has-verb (D66, warning): a result sentence with a number and no verb
                for s in sentences(paras[ri]):
                    if re.search(r"\d", s) and not ACTION_VERB.search(s):
                        warn("figure-has-verb", sec, f"result sentence carries a number and no verb, put the figure beside the verb that produced it (D66): `{excerpt(s)}`")
        for p in paras:
            if re.search(r"\bOwnership: ", p):
                fail("no-star-labels", sec, "`Ownership:` is a label the reader sees, credit shared work by role inside the sentence instead (D59)")
            if "TO BE COLLECTED: quote" in p:
                fail("quote-form", sec, f"quote placeholder (TO BE COLLECTED) in `{excerpt(p)}`, a story with no quote says nothing about a quote")
            # role-words-held (D41): a role given to another person with nothing in the paragraph to hold it
            rw = ROLE_WORD.search(p)
            if rw and not LINK.search(p) and not MARKER_CONFIRMED.search(p) and not MARKER_COLLECTED.search(p):
                warnings.append(f"warning role-words-held {sec}: `{rw.group(0)}` in `{excerpt(p)}` has no link and no marker in its paragraph, back the role with a people-directory row or an artifact, or write builder")
            for s in sentences(p):
                trait_check(sec, s)
                narrative(sec, s)
                # credit-not-subtraction (D74): shared work credited as a subtraction from the candidate's claim
                sub = SUBTRACTION_CREDIT.search(s)
                if sub:
                    fail("credit-not-subtraction", sec, f"`{sub.group(0)}` credits shared work as a subtraction, write the credit as a widening in the same sentence as the candidate's act (house rule credit-inline, D74): `{excerpt(s)}`")
                if impact is not None:
                    lint_marker_propagation(sec, s, impact, fail)
                lint_marker_form(sec, s, fail)
                # ordering-stamped (D73, every paragraph of a story, D81)
                lint_ordering(sec, s, dates or {}, dates is not None, fail, warnings)
                if dates is not None:
                    lint_dates_printed(sec, s, dates, fail, warnings)
                if not percent_has_pair(s):
                    warn("percent-has-pair", sec, f"a percentage with no values behind it, add them in round brackets (`99.7% (4,200 a day to 11 a day)`, `40% (120 of 300)`): `{excerpt(s)}`")
                # marker-direction (D38)
                for url in re.findall(r"\]\((https?://[^)]+)\)", s):
                    if any(h in url for h in hosts) and not any(x in url for x in exempt) and not SUPPORTED_TAG.search(s) and not MARKER_CONFIRMED.search(s):
                        fail("marker-direction", sec, f"link to `{excerpt(url, 40)}` cannot be fetched by the writer, its sentence must end (TO BE CONFIRMED) or carry (SUPPORTED): `{excerpt(s)}`")
                if MARKER_CONFIRMED.search(s):
                    bare = MARKER_CONFIRMED.sub("", s)
                    if not LINK.search(bare) and not re.search(r"\d", bare):
                        warnings.append(f"warning marker-direction {sec}: `{excerpt(s)}` has (TO BE CONFIRMED) but names no artifact, link or number, did you mean (TO BE COLLECTED: <artifact>)")
                if MARKER_CONFIRMED.search(s) or MARKER_COLLECTED.search(s):
                    for key in keys:
                        if key and key in s.lower():
                            marked_projects.setdefault(key, []).append(sec)
        for q in quote_blocks(body):
            lint_quote(sec, q, fail)
    for key, secs in told.items():
        if len(secs) > 1:
            fail("story-once", key, f"told under {len(secs)} titles: {', '.join(secs)}, a project is one story with all of its work merged")
    for rid, sites in review_sites.items():
        if len(sites) < 2:
            continue
        # the first story that holds the id is its home (N33)
        home = next(iter(sites))
        over = [k for k in sites if k != home and sites[k] > 1]
        if over:
            fail("one-cr-once", rid, f"review id in {', '.join(f'{sites[k]} sentences of {k}' for k in over)}, its story is {home}, a repeat outside its story is one sentence at most (N33)")
        else:
            warnings.append(f"warning one-cr-once {rid}: review id in the action paragraphs of {len(sites)} stories: {', '.join(sites)}, a repeat outside its story is one sentence at most (N33)")
    for dim, ns in by_dim.items():
        total = sum(ns)
        counts.append(f"words section {dim}: {total} over {len(ns)} stories (warn above {CAP_SECTION} words)")
        if total > CAP_SECTION:
            warn("section-length", dim, f"{len(ns)} stories, {total} words (target at most {CAP_SECTION} words)")
    if subject_total:
        share = subject_hits / subject_total
        counts.append(f"candidate-subject share: {subject_hits} of {subject_total} action sentences ({share:.0%}, warn under {CANDIDATE_SUBJECT_SHARE:.0%})")
        if share < CANDIDATE_SUBJECT_SHARE:
            shown = ", ".join(subject_offenders[:4])
            warn("candidate-subject-share", "stories", f"{subject_hits} of {subject_total} action sentences ({share:.0%}) are candidate-led (her name or pronoun plus a verb, `When ..., she`, `Diving deep, she`), target {CANDIDATE_SUBJECT_SHARE:.0%}, offenders: {shown}")
    return marked_projects, keys, sum(1 for _, _, t, _ in blocks if t is not None)


def lint_rntp(body, fail, narrative):
    """rntp-area-shape: two to four areas, no heading. An area is a paragraph that opens
    `**<verb ending in ing> ... [<principle>]:**` and holds a sentence with `I want (her|him|them)
    to`. At most CAP_RNTP words, no marker. Returns the areas as (lead, [text]) for the
    rntp-contradiction scan."""
    sec = "Best reasons not to promote"
    n = words(body)
    if n > CAP_RNTP:
        fail("rntp-area-shape", sec, f"{n} words, at most {CAP_RNTP}")
    for l in body:
        if HEADING.match(l):
            fail("rntp-area-shape", sec, f"heading `{excerpt(l)}`, an area is a paragraph that opens with a bold lead, not a heading")
        mk = MARKER_ANY.search(l)
        if mk:
            fail("rntp-area-shape", sec, f"`{excerpt(mk.group(0), 40)}` is a marker, a growth area states what the manager has seen: `{excerpt(l)}`")
    areas, loose = [], []
    for p in prose_paragraphs(body):
        if p.startswith("**"):
            if not AREA_LEAD.match(p):
                fail("rntp-area-shape", sec, f"`{excerpt(p, 70)}` does not open `**<verb ending in ing> ... [<principle>]:**`")
            areas.append(p)
        elif areas:
            areas[-1] += " " + p
        else:
            loose.append(p)
    lo, hi = RNTP_AREAS
    if not lo <= len(areas) <= hi:
        fail("rntp-area-shape", sec, f"{len(areas)} areas, need {lo} to {hi}, each a paragraph that opens `**<verb ending in ing> ... [<principle>]:**`")
    for a in areas:
        if not I_WANT.search(a):
            fail("rntp-area-shape", sec, f"area `{excerpt(a, 50)}` holds no `I want her to`, `I want him to` or `I want them to` sentence")
    for p in areas + loose:
        for s in sentences(p):
            narrative(sec, s)
    return [(excerpt(p, 40), [p]) for p in areas + loose]


def lint(text, impact=None, dates=None, final=False):
    lines = ["" if HTML_COMMENT.match(l) else l for l in text.splitlines()]
    heads = headings(lines)
    length_fails, fails, warnings, counts = [], [], [], []
    shape = "template"

    # N35: a document that declares itself a draft with the Not ready banner is written from the
    # evidence that exists, so a story with no goal or result on record and a missing growth area
    # warn there. `--final` reads the full rule whatever the banner says
    declared_draft = bool(NOT_READY_BANNER.search(text)) and not final

    def warn(rule, section, what):
        warnings.append(f"warning {rule} {section}: {what}")

    def fail(rule, section, what):
        if declared_draft and section != "document" and (rule == "story-parts" or (rule == "rntp-area-shape" and DRAFT_AREA_GAP.search(what))):
            warn(rule, section, what + " (a warning in a declared draft, N35)")
        else:
            fails.append(f"{rule} {section}: {what}")

    # required-section: the title, the headings of the template, the Why now line, the information table
    if not any(TITLE.match(l) for l in lines):
        fail("required-section", "document", "missing `# <Name> - <free text>`")
    for level, titles, shown in REQUIRED_HEADINGS:
        if not any(lv == level and norm_heading(lv, t) in titles for _, lv, t in heads):
            fail("required-section", "document", f"missing `{shown}`")
    why_idx = next((i for i, l in enumerate(lines) if WHY_NOW_LINE.match(l.strip())), None)
    if why_idx is None:
        fail("required-section", "document", "missing the bold-only line `**Why now?**` under `### Introduction`")
    info = section_range(lines, heads, ("promotion information",), 2)
    if info and not any(re.match(r"^\|\s*#\s*\|", l) for l in lines[info[0]:info[1]]):
        fail("required-section", "Promotion information", "no table whose first column is `#`, one row per field")

    # Evidence: the dimensions and their criterion headings, which are the rubric's words and not the writer's
    evidence = section_range(lines, heads, EVIDENCE_TITLES)
    if evidence:
        dims = evidence_dimensions(lines, *evidence)
        if not dims:
            fail("story-shape", "Evidence", "no `#### [<Dimension>]` heading, one per dimension of the rubric with its criterion sentences under it")
        title_ranges = [evidence]
    else:
        dims = evidence_dimensions(lines, 0, len(lines))
        if dims:
            shape = "fallback"
        title_ranges = [(lo, hi) for _, lo, hi in dims]
    verbatim = {i for _, lo, hi in dims for i in range(lo, hi) if HEADING.match(lines[i]) or PRINCIPLES_LINE.match(lines[i].strip())}

    collected = confirmed = 0
    frontmatter_end = 0
    if lines and lines[0].strip() == "---":
        frontmatter_end = next((i for i, l in enumerate(lines[1:], 2) if l.strip() == "---"), 0)
    section = ""
    for i, l in enumerate(lines, 1):
        hm = HEADING.match(l)
        if hm and len(hm.group(1)) == 2:
            section = norm_heading(2, hm.group(2))
        in_feedback = section.startswith("feedback")   # provider text is verbatim by rule (R2), house rules skip it
        in_quote = l.lstrip().startswith(">") or (i - 1) in verbatim   # a quote is verbatim, and so are a criterion heading and the names on the principles line
        in_frontmatter = i <= frontmatter_end           # a leading YAML block is metadata, not prose (R3)
        is_sources = bool(SOURCES_LINE.match(l))
        if ";" in l and not in_feedback and not in_quote:
            fail("no-semicolons", f"line {i}", f"`{excerpt(l)}`")
        if "\u2014" in l and not in_feedback and not in_quote:
            fail("no-em-dash", f"line {i}", f"`{excerpt(l)}`")
        if hm and (i - 1) not in verbatim and JARGON.search(hm.group(2)):
            fail("plain-headings", f"line {i}", f"`{excerpt(hm.group(2))}` contains `{JARGON.search(hm.group(2)).group(0)}`, a word from the jargon denylist (house rule plain-headings)")
        if not in_frontmatter and not is_sources and not in_feedback:
            for pm in PROCESS_LEAK.finditer(l):
                fail("no-process-leak", f"line {i}", f"`{pm.group(0)}` talks about the writing, not the candidate: `{excerpt(l)}`")
            sp = SEE_POINTER.search(l)
            if sp:
                fail("no-see-pointer", f"line {i}", f"`{excerpt(sp.group(0), 50)}` sends the reader elsewhere, a story is complete where it stands and repeats the number it needs")
            if final and MARKER_FINAL.search(l):
                fail("markers-final", f"line {i}", f"`{MARKER_FINAL.search(l).group(0)}` in a document that goes to the panel, leave out what cannot be confirmed and list it for the owner outside the document: `{excerpt(l)}`")
        collected += len(MARKER_COLLECTED.findall(l)) + (len(MARKER_COLLECTED_QUOTE.findall(l)) if l.startswith(">") else 0)
        confirmed += len(MARKER_CONFIRMED.findall(l))
        if not in_feedback:                       # providers tag principles in square brackets, verbatim (D70)
            for m in MARKER_ANY.finditer(l):
                tok = m.group(0)
                if MARKER_COLLECTED.fullmatch(tok) or MARKER_CONFIRMED.fullmatch(tok) or (l.startswith(">") and MARKER_COLLECTED_QUOTE.fullmatch(tok)):
                    continue
                fail("markers-consistent", f"line {i}", f"`{excerpt(tok)}` is not (TO BE COLLECTED) or (TO BE CONFIRMED)")
            for m in MARKER_CONFIRMED.finditer(l):
                tail = l[m.end():].lstrip(".").lstrip()
                if tail and not tail[0].isupper() and not tail.startswith(("(", "[", "|", "*")):
                    fail("markers-consistent", f"line {i}", f"`(TO BE CONFIRMED)` is not at the end of its sentence: `{excerpt(l)}`")
        if in_frontmatter:
            continue
        iso = ISO_DATE.search(body_text(l))
        if iso:
            fail("date-format", f"line {i}", f"`{iso.group(0)}` is not MM/DD/YYYY, the house date-format rule (D52): `{excerpt(l)}`")
        if not in_feedback and not l.lstrip().startswith("|"):
            my = SLASH_MONTH_YEAR.search(body_text(l))
            if my:
                fail("date-format", f"line {i}", f"`{my.group(0)}` is a month and year with a slash, write the month name (`November 2025`) or the full MM/DD/YYYY: `{excerpt(l)}`")
        tenure = header_field([l], TENURE)
        if tenure and not (re.search(r"\b\d+ months?\b", tenure, re.I) and not DAYS.search(tenure)):
            fail("tenure-months", f"line {i}", f"`Time in current level: {tenure}` is not a month count (D50)")
        for m in BARE_URL.finditer(l):
            fail("bare-identifier", f"line {i}", f"bare URL `{excerpt(m.group(0), 40)}`, link it on the artifact's identifier")
        if not l.startswith("#"):
            stripped = LINK.sub("", l)
            for m in BARE_ID.finditer(stripped):
                fail("bare-identifier", f"line {i}", f"`{m.group(0)}` is named but not linked")
    counts.append(f"markers (TO BE COLLECTED): {collected}, (TO BE CONFIRMED): {confirmed}")

    # empty-heading: nothing under a heading before the next one of the same or a higher level
    for k, (i, lv, title) in enumerate(heads):
        end = next((j for j, lv2, _ in heads[k + 1:] if lv2 <= lv), len(lines))
        if any(l.strip() for l in lines[i + 1:end]):
            continue
        nxt = heads[k + 1] if k + 1 < len(heads) else None
        if BRACKETED.match(title) and nxt and nxt[1] == lv and not BRACKETED.match(nxt[2]):
            continue                              # a dimension heading followed by its criterion heading
        fail("empty-heading", f"line {i + 1}", f"`{excerpt(lines[i])}` has nothing under it, write the section or remove the heading")

    names = candidate_names(lines)
    name = first_name(lines)
    current_title, proposed_title = header_field(lines, CURRENT_TITLE), header_field(lines, PROPOSED_TITLE)
    trait_words, trait_phrases, trait_err = trait_denylist()
    if trait_err:
        fail("no-trait-words", "document", trait_err)
    traits = trait_pattern(trait_words, trait_phrases) if not trait_err else None

    def trait_hit(sentence):
        """(match outside quotation marks, match inside them). `diving deep` and its forms are exempt."""
        if traits is None:
            return None, None
        s = SECTION_NAME.sub(" ", DIVE_DEEP.sub(" ", sentence))
        inside = next((traits.search(q) for q in QUOTED_SPAN.findall(s) if traits.search(q)), None)
        return traits.search(QUOTED_SPAN.sub(" ", s)), inside

    def trait_check(sec, sentence):
        if ALTITUDE_FORM.match(sentence):
            return
        m, inside = trait_hit(sentence)
        if m:
            fail("no-trait-words", sec, f"`{m.group(0)}` tells what the sentence should show, replace it with the obstacle, the technique or the figure with its verb (house rule no-superlatives, D63): `{excerpt(sentence)}`")
        elif inside:
            warn("no-trait-words", sec, f"`{inside.group(0)}` sits inside quotation marks, keep it only when the words are another person's, verbatim: `{excerpt(sentence)}`")

    providers = provider_names(lines, heads, exclude=names)
    providers_rx = re.compile(r"\b(?:" + "|".join(re.escape(p) for p in providers) + r")\b") if providers else None

    def narrative(sec, sentence):
        """The rules every narrative sentence carries: no-provider-talk, no-provider-names, pointer-sentence."""
        pt = PROVIDER_TALK.search(sentence)
        if pt:
            fail("no-provider-talk", sec, f"`{pt.group(0)}` reports feedback as feedback, state the fact itself: `{excerpt(sentence)}`")
        pn = providers_rx.search(link_text(sentence)) if providers_rx else None
        if pn:
            fail("no-provider-names", sec, f"`{pn.group(0)}` is in the Feedback summary table, the narrative names other people by role, the quote line and the tables carry names: `{excerpt(sentence)}`")
        ps = POINTER_SENTENCE.search(SEE_POINTER.sub(" ", sentence))
        if ps:
            warn("pointer-sentence", sec, f"`{ps.group(0)}` sends the reader elsewhere, tell the story where it stands or cut the sentence: `{excerpt(sentence)}`")

    # Evidence: the story blocks of each dimension
    for lo, hi in title_ranges:
        lint_title_lines(lines, lo, hi, fail)
    blocks = []
    for dim, lo, hi in dims:
        body = lines[lo:hi]
        found = dimension_blocks(body)
        ncrit = sum(1 for l in body if HEADING.match(l))
        if ncrit > 1:
            warn("criteria-one-line", dim, f"{ncrit} criterion headings, write the criteria of a dimension on one heading line, the sentences following one another (N36)")
        if not any(HEADING.match(l) for l in body):
            fail("story-shape", dim, "no `#### <criterion sentence>` heading under the dimension, a story sits under the rubric sentence it proves")
        last = next((l.strip() for l in reversed(body) if l.strip()), "")
        if any(block_paragraphs(b) for _, _, b in found) and not PRINCIPLES_LINE.match(last):
            warn("principles-line", dim, "the dimension does not end on one `**<principles.name> demonstrated:** X, Y` line")
        blocks += [(dim, crit, title, b) for crit, title, b in found]
    pronoun = candidate_pronoun([p for _, _, _, b in blocks for p in block_paragraphs(b)])

    # Scope of role
    scope = section_range(lines, heads, ("scope of role",))
    scope_body = lines[scope[0]:scope[1]] if scope else []
    scope_body = scope_body[:next((k for k, l in enumerate(scope_body) if HEADING.match(l)), len(scope_body))]   # a missing H2 after it must not pull the next sections in
    if scope:
        lint_scope(scope_body, names, fail)
        paras = prose_paragraphs(scope_body)
        short = title_short_form(proposed_title)
        if len(paras) < 2:
            fail("scope-current-level", "Scope of role", f"{len(paras)} paragraph(s), need the team paragraphs and a last paragraph on what the proposed level does on this team (N30)")
        elif proposed_title and proposed_title.lower() not in paras[-1].lower() and not (short and re.search(r"\b" + re.escape(short) + r"\b", paras[-1])):
            fail("scope-current-level", "Scope of role", f"last paragraph does not name the proposed title `{proposed_title}`" + (f" or its short form `{short}`" if short else "") + f", it is the one paragraph that changes with the level pair (N30): `{excerpt(paras[-1])}`")

    # Why now: the lines under the bold-only `**Why now?**` line, up to the next heading of level 3 or above
    why_body, rollup = None, None
    if why_idx is not None:
        why_end = next((j for j, lv, _ in heads if j > why_idx and lv <= 3), len(lines))
        why_body = lines[why_idx + 1:why_end]
    else:
        old = section_range(lines, heads, ("why now?", "why now"))
        why_body = lines[old[0]:old[1]] if old else None
    if why_body is not None:
        sec = "Why now"
        n = words(why_body)
        counts.append(f"words Why now: {n} (cap {CAP_WHY_NOW})")
        if n > CAP_WHY_NOW:
            length_fails.append((n - CAP_WHY_NOW, f"why-now-shape Why now: {n} words, at most {CAP_WHY_NOW}"))
        for l in why_body:
            if HEADING.match(l):
                fail("why-now-shape", sec, f"sub-heading `{excerpt(l)}`, Why now is one to {WHY_NOW_PARAGRAPHS} prose paragraphs")
            if BULLET.match(l):
                fail("why-now-shape", sec, f"bullet `{excerpt(l)}`, Why now is prose in full sentences")
        paras = prose_paragraphs([l for l in why_body if not BULLET.match(l)])
        if not 1 <= len(paras) <= WHY_NOW_PARAGRAPHS:
            fail("why-now-shape", sec, f"{len(paras)} paragraphs, need 1 to {WHY_NOW_PARAGRAPHS}")
        ref = reference_pattern(name, pronoun)
        for p in paras[1:]:
            lead = (sentences(p.replace("**", "")) or [""])[0]
            if not ref.search(link_text(lead)):
                fail("why-now-shape", sec, f"a paragraph after the first does not name the candidate in its first sentence, lead with her verb: `{excerpt(lead)}`")
        raw = [s for p in paras for s in sentences(p)]
        first = sentences(paras[0].replace("**", "")) if paras else []
        second = sentences(paras[1].replace("**", ""))[:ROLLUP_WINDOW] if len(paras) > 2 else []     # never the last paragraph: a roll-up at the end fails
        rollup = next((s for s in first[1:1 + ROLLUP_WINDOW] + second if rollup_counts(s) >= 2), None)
        if first and rollup is None:
            last = raw[-1].replace("**", "") if raw else ""
            where = f"the roll-up `{excerpt(last)}` sits at the end, move it behind the opener" if rollup_counts(last) >= 2 and last not in first[:1 + ROLLUP_WINDOW] else f"none of the {ROLLUP_WINDOW} sentences after the opener, and none of the first {ROLLUP_WINDOW} of the second paragraph, carries two counts"
            fail("why-now-rollup", sec, f"the roll-up sentence (counts by type of what the candidate delivered, at least two) follows the opener, in the first paragraph or at the head of the second (N32): {where}")
        for k, s_raw in enumerate(raw):
            s = s_raw.replace("**", "")
            if k == 0:
                if not any(MONTHS.search(x) for x in first[:2]):
                    fail("why-now-opener", sec, f"neither of the first two sentences carries a month count, open with the months in level and the prior experience (D57, N32): `{excerpt(s)}`")
                rc = REVIEW_COUNT.search(s)
                if rc:
                    fail("why-now-opener", sec, f"`{rc.group(0)}` is a review count, it belongs in the closing paragraph on operations and review, not sentence one (D57): `{excerpt(s)}`")
                if trait_hit(s)[0]:
                    fail("why-now-opener", sec, f"`{trait_hit(s)[0].group(0)}` is a trait word in sentence one (D57): `{excerpt(s)}`")
            else:
                trait_check(sec, s)
            if MARKER_COLLECTED.search(s) or MARKER_CONFIRMED.search(s):
                fail("why-now-shape", sec, f"`{excerpt(s)}` carries a marker, leave the figure out of Why now and tell it in its story (D55)")
            d = tenure_days(s)
            if d:
                fail("tenure-months", sec, f"`{d}` is a tenure in days, print months (D50): `{excerpt(s)}`")
            rf = relative_first(s)
            if rf:
                fail("relative-first", sec, f"{rf}: `{excerpt(s)}`")
            if impact is not None:
                lint_marker_propagation(sec, s, impact, fail, why_now=True)
            lint_marker_form(sec, s, fail)
            if not percent_has_pair(s):
                warn("percent-has-pair", sec, f"a percentage with no values behind it, add them in round brackets (`99.7% (4,200 a day to 11 a day)`, `40% (120 of 300)`): `{excerpt(s)}`")
            narrative(sec, s)
            lint_why_now_sentence_shape(s_raw, k, name, pronoun, fail, warnings)

    # the stories
    marked_projects, projects, n_stories = lint_stories(blocks, fail, warn, length_fails, warnings, counts, trait_check, narrative, name, pronoun, impact, dates)

    # Best reasons not to promote
    rntp = section_range(lines, heads, ("best reasons not to promote",))
    rntp_body = lines[rntp[0]:rntp[1]] if rntp else []
    reasons = lint_rntp(rntp_body, fail, narrative) if rntp else []
    for l in rntp_body:
        if l.startswith("**Gap**") and not DATE.search(l):
            fail("rntp-dated-example", "Best reasons not to promote", f"**Gap** has no dated example of who pointed it out: `{excerpt(l)}`")

    # doc-length: the four sections a panel reads, quotes and tables excluded
    evidence_lines = lines[evidence[0]:evidence[1]] if evidence else [l for _, lo, hi in dims for l in lines[lo:hi]]
    total = sum(words(b, tables=False) for b in (scope_body, why_body or [], evidence_lines, rntp_body))
    counts.append(f"words document: {total} (warn above {CAP_DOC}: Scope of role, Why now, Evidence, Best reasons not to promote)")
    if total > CAP_DOC:
        warn("doc-length", "document", f"{total} words in Scope of role, Why now, Evidence and Best reasons not to promote, target at most {CAP_DOC} (six pages), quotes and tables excluded")

    if marked_projects and reasons:
        lint_rntp_contradiction(reasons, marked_projects, fail)
    if rollup and n_stories:
        lint_rollup_counts(rollup, projects, n_stories, warnings)

    length_fails.sort(key=lambda x: -x[0])
    return [f for _, f in length_fails] + fails, warnings, counts, shape


def lint_rntp_contradiction(reasons, marked_projects, fail):
    """Lint approximation of the document-wide rntp-contradiction rule (D33): a project that a story
    names inside a marked sentence may not appear, unmarked, in a reason sentence that claims
    initiative (without a ticket, on her own, on his own, unprompted, initiative). The full rule is
    judgement and lives in checklist section H."""
    for head, rbody in reasons:
        sec = f"reason > {excerpt(head, 40)}"
        for p in (l.strip() for l in rbody if l.strip() and not HEADING.match(l)):
            for s in sentences(p):
                if not INITIATIVE.search(s) or MARKER_CONFIRMED.search(s) or MARKER_COLLECTED.search(s):
                    continue
                for project, secs in marked_projects.items():
                    if project.lower() in s.lower():
                        fail("rntp-contradiction", sec, f"`{excerpt(s)}` states as fact what story {secs[0]} marks, add the marker or narrow the claim")



def main(argv):
    show_counts = "--counts" in argv
    final = "--final" in argv
    args = [a for a in argv[1:] if a not in ("--counts", "--final")]
    impact_path = dates_path = None
    paths = []
    i = 0
    while i < len(args):
        if args[i] == "--impact-data" and i + 1 < len(args):
            impact_path, i = args[i + 1], i + 2
        elif args[i] == "--dates" and i + 1 < len(args):
            dates_path, i = args[i + 1], i + 2
        else:
            paths.append(args[i])
            i += 1
    if not paths or paths[0] in ("-h", "--help"):
        print(__doc__)
        print("usage: promo-lint.py [--final] [--counts] [--impact-data <impact-data.md>] [--dates <url,date csv>] <draft.md>...\n"
              "  --final        the document goes to the panel: any (TO BE CONFIRMED) or (TO BE COLLECTED marker outside Feedback fails (markers-final)\n"
              "  --counts       also prints words per story, dimension and document, links per story and marker counts, for a before/after comparison of a shortening\n"
              "  --impact-data  the impact-data stage document (one table row per figure, status in the last cell), turns on marker-propagation\n"
              "  --dates        `url,date` rows (MM/DD/YYYY or YYYY-MM-DD, the SHIPPED date) for the linked artifacts, read by ordering-stamped and dates-printed-match-csv\n"
              "  environment    PROMO_LINT_LIST_STORIES (regex of story titles that are lists by nature), PROMO_LINT_STORY_CATEGORIES (regex of title prefixes that are a category, not a project), PROMO_LINT_CANDIDATE_PRONOUN, PROMO_LINT_CANDIDATE_ALIAS,\n"
              "                 PROMO_LINT_HOUSE_RULES, PROMO_LINT_UNVERIFIED_HOSTS, PROMO_LINT_LINK_EXEMPT")
        return 2
    impact = impact_rows(impact_path) if impact_path else None
    dates = read_dates(dates_path) if dates_path else None
    rc = 0
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            draft_text = fh.read()
        out, warnings, counts, shape = lint(draft_text, impact, dates, final)
        rd = readiness_path(path)
        out_r = lint_readiness(rd, draft_text)
        out += out_r
        if not out_r and rd and NOT_READY_BANNER.search(draft_text):
            warnings.append("warning readiness-first: verdict is Not ready, document declares readiness mode draft_with_readiness with its banner, not for submission")
        prefix = f"{path}: " if len(paths) > 1 else ""
        if shape != "template":
            print(f"{prefix}shape: {shape}")
        if show_counts:
            for line in counts:
                print(prefix + line)
        for line in out + warnings:
            print(prefix + line)
        if out:
            rc = 1
        print(f"{prefix}promo-lint: {len(out)} failure(s), {len(warnings)} warning(s)")
    # the stage documents not given, one line each, after the verdict so `shape:` stays the first line
    if impact is None:
        print("marker-propagation skipped: no --impact-data <path>, figures are not checked against the impact-data markers")
    if dates is None:
        print("ordering-stamped read dates from the sentences only, dates-printed-match-csv skipped: no --dates <path>")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
