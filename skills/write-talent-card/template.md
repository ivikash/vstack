# Template: Talent Card

This card fills a pre-existing per-person talent-review doc that already contains a
numbered skeleton. You write the two narrative sections and, when the caller supplies the
review prompts of the cycle, the optional last section at the end of this file. The rest of
the skeleton (Background, rating tables, Code Contributions, Appendix) is supplied by the
caller and left intact. Do NOT invent or restate the Background / rating tables; if the
caller gives you the existing doc, keep its sections 1, 4, and 5 verbatim and fill in
sections 2 and 3, then the optional last section when the caller asks for it.

The document title follows `levels.title_format` from the glossary (default `{LEVEL} - {NAME}`,
for example `Senior Engineer - Jane Doe`).

Section order (numbered headings, matching the house format):

## 1. Background
Supplied by the caller: profile/handle, months in role/level, job history, the Rating
table, and the Rating History table. Keep verbatim if present; never fabricate rating
numbers. The rating is shown here, in the table, exactly as the caller supplied it.

## 2. Rating Rationale / Key Talking Points
**Prose in the narrative voice, in this fixed order.** Do not add an orienting preamble
sentence, a bullet or a sub-heading. The card tells the person's cycle the way a manager
would tell it to a room: work by period, each principle tied to an action inside the
sentence, each link on the words it proves.

1. **Work paragraphs**, two (a third only when the caller allows it for a senior card). For
   a full-year cycle the first covers the first half and the second the second half.
   - The first sentence is the tenure sentence: "<Name> has been <title> in <organisation>
     for <time in role>." or "<Name> joined <organisation> <time in role> ago as <title>."
     The time is the one the Background gives. Leave the organisation out when the evidence
     does not hold it.
   - Each paragraph names its period in words: a half, a quarter, or a month with its year.
   - Each paragraph ties at least one principle from the glossary (`principles.name`, for
     example **`principles.example_1`**, **`principles.example_2`**) to what the person
     did, in bold, inside the sentence. At most three per paragraph, never as a label at
     the head of the paragraph.
   - One sentence says why the flagship mattered to a customer or the team, then what the
     person did, the scope (teams, services, regions) and the measured result.
2. **Operational paragraph**, one, opened with the caller's operational phrase: OE/COE
   items, on-call, alarms, deprecations, tooling/automation, reliability and security
   hardening, with quantified impact where the evidence allows, and any role the person
   held with its duration.
3. A line that holds only `**Growth Areas:**`.
4. **Growth paragraph**, one. Two or three sentences: "<Name> should strengthen
   **<principle>** by <the behaviour expected at the next level>." Honest and concrete. Do
   not soften a candid growth area into vague praise, and do not write it as a defect.
5. **Support paragraph**, one, first person: "I will support <his, her, their or Name's>
   growth by <two to four actions>." End it with `(TO BE CONFIRMED)` when the plan is not in
   the manager's record. Leave it out when the caller is not the person's manager.

Tell time in words or as relative time ("within two weeks"). Name shared work with who led
it, in the same sentence as the person's part. Name unfinished work as not delivered or in
review, with the one reason and what remains. When the caller supplies last cycle's card,
one sentence says which of its actions this cycle closed, linked to that card.

The rating itself lives in the Background table (section 1); section 2 argues the case
behind it in the language of the organisation's principles. If the person is ineligible for a rating this cycle (for
example, tenure), say so in the first work paragraph and note that no performance judgement is being
made and why (the order above still holds).

## 3. Key Deliverables & Achievements
**Bulleted** (NOT prose), in this order:

- `### Feedback Providers`: each provider as a bullet, the person, their relationship to
  the work, and `[TO BE COLLECTED: feedback text]`.
- Optional `### Shoutouts`, only for recognition dated inside the cycle: each bullet as
  "On <date>, [<Name> received a shout-out from <author or role>](<link>) for <what the
  page says it was for>."
- `### Key Deliverables` with three to six groups. Each group opens with one bold line,
  **<Deliverable>, <Owner / Lead / Contributor> (<period>)**. When the work is not
  delivered, its status stands after the closing bold marker in plain words, never inside
  the bold: `**<Deliverable>, <role> (<period>)** not delivered`. Under it, one to four
  bullets, each one link: `[<identifier or artifact type>: <what it is>](<link>)`. Keep
  each bullet to one line.

## 4. Code Contributions
Supplied by the caller (code activity + code-review stat links). Keep verbatim.

## 5. Appendix
Supplied by the caller (promotion status, pending actions). Keep verbatim.

## Optional last section: the review responses
Only when the caller supplies the written prompts of the cycle's review and asks for the
answers. The caller sets the heading and number of the section, the heading and text of
each prompt, the word cap of each answer and how many principles an answer selects.

```
## <the caller's heading>

### <prompt 1, what the person accomplished>
<plain text, inside the caller's cap>

### <prompt 2, principles shown as strengths>
<the caller's label> **<principle>**, **<principle>**
<plain text: a situation, what the person did, the outcome>

### <prompt 3, principles to grow in>
<the caller's label> **<principle>**
<plain text: a situation, what the person did and its outcome, the next behaviour>

### <prompt 4, actions for the next cycle>
<plain text: concrete actions, in step with the support paragraph>
```

Plain text ready to paste: no link, no list, no identifier, no marker (the last answer
ends with `(TO BE CONFIRMED)` only when the support paragraph does). Select only
principles that section 2 already argues. Add no fact and no number that sections 2 and 3
do not hold. Leave out what the person should not read. Write to the person when the
manager answers, and in the first person when the answers are the person's own. Leave the
section out when the caller is not the person's manager.

Placeholders: `{NAME}` person name, `{HANDLE}` username/handle, `{LEVEL}` their level.

If the supplied evidence is sparse, mark sections 2 and 3 clearly as preliminary
rather than inventing content.
