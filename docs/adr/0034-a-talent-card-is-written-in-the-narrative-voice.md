---
title: 0034 A talent card is written in the narrative voice
date: 2026-12-29
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0034 A talent card is written in the narrative voice

## Context
`write-talent-card` fills the two narrative sections of a per-person review card. Until 12/29/2026 the skill asked for exactly four paragraphs in section 2: a major delivery and an operational contribution, each led by one bold principle, then a paragraph that begins `**Growth Areas:**` and one that begins `**Manager Support:**`. An instance had tightened that shape further, with one bold principle label at the head of each paragraph and an artifact link in brackets after each clause.

The owner of that instance read the cards of the earlier cycle beside a landed card of the current cycle and the same person's promotion document. The landed card read as a dated list. One section 2 held 15 exact dates and a bracketed link after nearly every clause. A reader got the artifacts and lost the year. The cards of the earlier cycle told the work by half-year, tied each principle to what the person did, and closed with the manager's asks and the manager's support.

The owner approved one rewritten section 2 and ruled that every card is written that way, that the writing and validation guidelines change with it, and that nothing is hard coded.

## Decision
- Section 2 is prose in this order: two work paragraphs (a third only when the caller allows it for a senior card), one operational paragraph, a line that holds only `**Growth Areas:**`, one growth paragraph, one support paragraph.
- The first sentence of the first work paragraph is the tenure sentence: first name, current title, time in role as the Background gives it.
- Work is told by period. Each work paragraph names its period in words, and for a full-year cycle the first covers the first half and the second the second half.
- A principle from the glossary is tied to an action inside the sentence, in bold. At most three in one paragraph, none as a label at the head of a paragraph.
- A link sits on the words it proves. A link in round brackets after a clause and a link whose label is only an identifier are findings. Identifiers belong to section 3.
- Time is told in words or as relative time computed from two source dates. An exact date stays only where a number needs its measurement window.
- Shared work names who led or designed it, by role, in the sentence of the person's part. Unfinished work is named as such with the one reason and what remains. One sentence says why the flagship mattered.
- A growth area is "<Name> should strengthen **<principle>** by <behaviour>", two or three of them. The "emerging" label applies to a claimed strength only.
- The support paragraph is first person, "I will support ... growth by ...", and ends with `(TO BE CONFIRMED)` when the plan is not in the manager's record. A caller who is not the person's manager supplies no plan and the card has no support paragraph.
- When the caller supplies last cycle's card, one sentence says which of its actions or growth areas this cycle closed, with a link to that card. No rating is copied from it.
- Section 3 is Feedback Providers, optional Shoutouts dated inside the cycle, and Key Deliverables as three to six groups, each one bold line (deliverable, role, period, a status when not delivered) over one to four bullets of one link each.
- The skill and the checklist name the shape and no value. The operational phrase, every word cap, every count and every word list are the caller's data.

## Rejected
- The story paragraphs of a promotion document, cut to the length of a card paragraph. At 120 words a story lost the numbers that carry a calibration.
- Keeping the dated list and adding a summary above it. The card would grow, and the reader of the room reads section 2 only.
- A principle label at the head of each paragraph with the narrative under it. The label reads as a filing key and one paragraph often shows two principles.

## Consequences
- A card in the earlier four-paragraph shape fails the gate's required-sections rule. An instance that holds such cards rewrites them before the next landing.
- The gate rule narrative-voice is a reader's judgement. An instance that wants a countable twin writes it against its own caps and lists, as it does for the word limits.
- The `sbi-structure` rule for a talent card now asks for the three parts as told sentences, so a labelled or listed example fails it.
- Reversing this means restoring the section formats of `skills/write-talent-card/SKILL.md` and `template.md` and the talent-card text of required-sections, two-examples and sbi-structure in `skills/validate-writing/checklist.md` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`skills/write-talent-card/SKILL.md` and `template.md` for the writer, `skills/validate-writing/checklist.md` rules required-sections, narrative-voice, two-examples and sbi-structure for the gate that the skill's built-in loop runs. `scripts/check.sh loop` proves the skill still carries that loop. No countable rule lives in this repository, because every cap and word list is the instance's data.

## Source row
`decisions.md` row dated 2026-12-29 (a talent card read as a dated list).
