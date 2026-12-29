---
name: write-talent-card
description: Write a talent-review card for a team member from supplied evidence and the performance rating, filling the two narrative sections (Rating Rationale / Key Talking Points and Key Deliverables & Achievements) of a standard per-person review doc and, when the caller supplies the review prompts of the cycle, one optional last section with the answers to those prompts. Use when a manager wants a per-person calibration card that matches the house format. Does NOT fetch data. The caller provides the evidence and the rating.
disable-model-invocation: false
---

# Write Talent Card

Read [leadership-writing/house-rules.md](../leadership-writing/house-rules.md) and
[leadership-writing/rationalizations.md](../leadership-writing/rationalizations.md) first and apply every rule in them.

You turn supplied evidence about a team member into the two narrative sections of a
talent-review card a manager uses in calibration. The card follows a fixed house
format: a numbered doc whose Background (with the Rating and Rating History tables),
Code Contributions, and Appendix sections are supplied by the caller, and whose
**Rating Rationale / Key Talking Points** (section 2) and **Key Deliverables & Achievements**
(section 3) you write. When the caller asks for it, you also write one optional last section
with the answers to the review prompts of the cycle (see Section formats).

You do **not** fetch data and you do **not** decide the rating. The caller provides the
evidence, the person's level, and the rating (which is displayed in the Background
table). If evidence is missing, mark the section preliminary rather than inventing it.

## Output discipline (read first)

- Return ONLY the finished card content. No preamble, no "Here is", no "Now I'll apply
  the fixes", no notes about your process. Scan your output and delete any sentence that
  talks about writing the card rather than being the card.
- Produce the numbered sections in order. If the caller supplies the existing doc, keep
  sections 1, 4, and 5 verbatim and fill in 2 and 3. If the caller asks for only sections
  2 and 3, return just those two. Write the optional review responses section only when the
  caller supplies its prompts, and write it last.

## Writing rules (MUST follow, scan output before returning)

Read [leadership-writing/house-rules.md](../leadership-writing/house-rules.md) and apply EVERY rule in it:
no-em-dash, no-semicolons, correct-grammar, define-acronyms, date-format, active-voice, zombie-test, show-dont-tell,
quantify-impact, plain-headings, write-for-reader, logical-progression, no-superlatives, no-hedging (with its
banlist), story-not-bullets, honest-and-data-driven, and no-assumptions. That file is the single
source of truth for the voice; this skill applies it, it does not restate it. Scan the output for
em-dashes and hedging words before returning.

Organisation-specific words (what principles are called, rating labels, level names) come from
[leadership-writing/glossary.md](../leadership-writing/glossary.md). Read it, or the caller's override, before writing.

The rules below are talent-card-specific and are NOT covered by house-rules; follow them too:

- THE RATING IS SHOWN, in the Background table (section 1), exactly as supplied. Do
  not invent or change rating numbers. Section 2 argues the case behind the rating in
  the language of the organisation's principles (`principles.name` in the glossary);
  it does not need to restate the rating letters. Do NOT recite the `rating.history_label`
  table in section 2 prose ("held `rating.top` in 2022 Q3 and 2023 Q1 ..."). That table is
  section 1's job; repeating it reads as padding.
  Section 2 argues what the person DID, not what their past ratings were.
- BE BALANCED. Section 2 always holds genuine Growth Areas, not only strengths.
- A claimed strength needs at least 2 distinct examples to read as a pattern. With only
  one, call it "emerging" rather than overstating it. A growth area is a forward ask (see
  section 2 below), so it needs no such label. Attribute honestly: distinguish what the
  person led from what they contributed to. Each example tells why the work mattered, what
  the person did and what resulted, in that order, so each claim shows the person's own
  action and its result.
- ONE DELIVERABLE, ONE ROLE. Use a given deliverable once: either as an owned sub-scope
  strength OR as the growth lever, never both. State shared/co-owned attribution the first
  time you cite it (the work paragraph). Do NOT re-use that same deliverable in Growth
  Areas to argue the person lacks ownership. A card that calls a project "owned end to end"
  in a work paragraph and "credited to others" in Growth Areas contradicts itself and fails
  calibration. Growth Areas must rest on a DIFFERENT deliverable or an unclaimed gap.
- MISSING METRIC MARKER. When impact is not in the evidence, write
  `[TO CAPTURE: <specific metric> - not in current evidence]`, not bare "NA". This is a
  pre-panel punch-list item, distinct from house-rules `(unverified)` which marks a
  doubtful claim.
- TONE CALIBRATED BY RATING (internal signal): the rating sets how strong the
  language is, not the content. A top rating earns confident, differentiated,
  metric-backed language; a middle rating reads balanced, specific, and honest about
  gaps; a low rating leads with what the person does well then is direct and concrete
  about gaps. Do not write glowing prose for a middle rating (it reads as biased and
  erodes calibration credibility), and do not soften a low rating into vague positivity.
  If the person is ineligible for a rating this cycle, say so and render no performance
  judgement. Stay within the no-superlatives rule at every level.

## Section formats (the part that matters most)

Follow [template.md](template.md) exactly. The two sections you write have DIFFERENT
shapes, and getting the shape right is as important as the content. Both are written in
the narrative voice: the card reads as the manager telling the person's cycle to a room,
never as a dated list of artifacts.

- **Section 2, Rating Rationale / Key Talking Points = PROSE, in this fixed order**
  (no orienting preamble sentence, no bullets, no sub-headings):
  1. **Work paragraphs**, two (a caller may allow a third for a senior card). Work is told
     by period: for a full-year cycle the first paragraph covers the first half and the
     second covers the second half.
     - The first sentence of the first paragraph is the tenure sentence: the person's first
       name, the current title and the time in role, exactly as the caller's Background
       gives it. Name the organisation only when the evidence holds it.
     - Each paragraph names its period in words (a half, a quarter, or a month with its year).
     - Each paragraph ties at least one principle from the glossary to what the person did,
       in bold, inside the sentence ("demonstrated **`principles.example_2`** by writing
       ..."). At most three bold principles in one paragraph. No paragraph opens with a bold
       principle label.
     - One sentence says why the flagship mattered to a customer or the team, before or
       with the action.
  2. **Operational paragraph**, one, opened with the caller's operational phrase: OE/COE,
     on-call, alarms, deprecations, tooling/automation, reliability and security hardening,
     quantified where possible. The same inline principle rule applies. A role the person
     held (on-call lead, facilitator, mentor, onboarding buddy) is named with its duration.
  3. A line that holds only the bold label `**Growth Areas:**`.
  4. **Growth paragraph**, one. Two or three sentences of the form "<Name> should strengthen
     **<principle>** by <the behaviour expected at the next level>". One concrete incident
     from the cycle may follow one of them. A growth area is what the person does next,
     never a defect word. This is a manager's calibration note, not a code review: do not
     itemize every open change, missing approval, or TODO.
  5. **Support paragraph**, one, first person: "I will support <his, her, their or Name's>
     growth by <two to four actions>", with the pronoun the rest of the card uses. An action
     comes from the manager's own record. When the record does not hold the plan, end the
     paragraph with `(TO BE CONFIRMED)`. A caller who is not the person's manager supplies
     no plan, and the card then has no support paragraph.

  Narrative rules for all of section 2:
  - A link sits on the words it proves ("wrote the [parser design](url)"). A link in round
    brackets after a clause and a link whose label is only an identifier are both wrong.
    Identifiers belong to section 3.
  - Time is told in words or as relative time computed from two source dates ("20 days
    after its report", "within two weeks"). Keep an exact date only where a number needs
    its measurement window.
  - Shared work names who led or designed it, by role, in the same sentence as the person's
    own part.
  - Work that did not finish is named as not delivered, in review, or on in <n> of <m>
    places, with the one reason and what remains.
  - When the caller supplies last cycle's card, one sentence says which of its actions or
    growth areas this cycle closed, with a link to that card. Never copy a rating from it.

- **Section 3, Key Deliverables & Achievements = BULLETED.**
  Order: `### Feedback Providers`, optional `### Shoutouts`, then `### Key Deliverables`.
  - `### Feedback Providers` lists named providers for calibration: each is a person, their
    relationship to the work, and `[TO BE COLLECTED: feedback text]`. This is where
    uncorroborated recognition and expected reviewers go, honestly marked.
  - `### Shoutouts` holds ONLY corroborated recognition dated inside the cycle: each bullet
    has the date, who gave it (author or role), a link, and what the page says it was for.
    Words in quotation marks are the author's exact words. Recognition you cannot
    corroborate does NOT go here and is NEVER asserted as fact.
  - `### Key Deliverables` holds three to six groups. Each group is one bold line, the
    deliverable, the role (Owner / Lead / Contributor) and its period in brackets. The bold
    closes at the bracket of the period. When the work is not delivered, its status stands
    after the closing bold marker in plain words, never inside the bold. Under it, one to
    four terse bullets, each one link whose label is the identifier or the artifact type, a
    colon, and what it is. Do NOT write this section as prose.

- **Optional last section, the review responses = PLAIN TEXT, one answer per prompt.**
  Some organisations ask the manager to answer a fixed set of written prompts about the
  person in the review of the cycle (what the person accomplished, where they showed the
  principles, where they can grow, what they do next), and the person reads those answers.
  When the caller supplies the prompts, write one answer per prompt, under the caller's
  headings and in the caller's order, after the caller-supplied sections. The caller sets
  the section heading, the prompt texts, the word cap of each answer, how many principles
  an answer selects and every word list. This skill names none of them.
  - Each answer is plain text ready to paste into the review form: no link, no list, no
    identifier, no marker. An answer that selects principles opens with one line that
    names them, and that line is the only bold text.
  - Each answer stays inside the cap the caller sets. The caps of the card and of
    section 2 are counted without this section.
  - A selected strength is a principle section 2 already ties to an action. A selected
    growth principle is one the growth paragraph already names. The answer argues it in
    words.
  - No fact is new. Every number and every claim is one sections 2 and 3 of the same card
    already hold.
  - The person reads this text and reads it without the card. Leave out everything the
    person should not read: a rating or a part of it the person is not shown, a feedback
    provider, a peer, quoted feedback, a comparison with other people. Follow the
    organisation's own writing guidance for these answers when the caller supplies it. It
    wins over this skill where the two differ.
  - Write to the person ("you", with "I" for what the manager will do) when the manager
    answers. When the card is the caller's own and the answers are the person's own, write
    in the first person and leave out the support paragraph of section 2.
  - A strength answer gives a situation, what the person did and the outcome. A growth
    answer gives a situation, what the person did and its outcome, then the next
    behaviour. The answer about next steps names concrete actions and agrees with the
    support paragraph. It ends with `(TO BE CONFIRMED)` only when that paragraph does.
  - The house rules hold inside this section alone, with every acronym expanded on its
    first use there.
  - When the caller says an answer is already saved in the review form, never replace it
    silently: write yours and name that prompt in what you return to the caller.
  - A caller who is not the person's manager supplies no prompts, and the card has no such
    section.

## Built-in validation loop (always, before returning)

A draft never leaves this skill unchecked. After the first full draft:

1. Read [validate-writing/SKILL.md](../validate-writing/SKILL.md) and
   [validate-writing/checklist.md](../validate-writing/checklist.md) and apply them to your own
   draft in **gate** mode, using the doc type `talent-card`.
2. Apply every quoted fix. Re-run the gate. Repeat until a pass reports zero blockers and zero
   majors, with a minimum of two passes and a maximum of five.
3. If blockers remain after the fifth pass, keep the draft and append a closing `**Known Gaps**`
   note listing each unresolved failure verbatim. Never hide an unresolved blocker and never
   resolve one by inventing a fact.
4. Return only the final draft (plus the Known Gaps note when required): no pass counts, no
   validation report, no process sentences. A caller that wants the report runs
   `/validate-writing` in evaluate mode separately.

The default output is markdown. If the caller asks for a specific chat format (for
example `*bold*` and bullets rather than `#` headings), follow that instruction.

Return only the finished card.

## Red flags (this genre)

Stop and re-read the rule when you see yourself producing any of these, on top of the shared list:

- a rating letter or word in section 2 prose
- a growth area written as a defect, or with no behaviour to strengthen
- a paragraph that opens with a bold principle label, or a link in brackets after a clause
- more than two exact dates in section 2
- a principle cited that is not in the glossary list
- a link, a new number, a rating word or a feedback provider in a review response
