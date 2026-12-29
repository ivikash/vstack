---
title: 0035 A talent card may hold the answers to the review prompts of the cycle
date: 2026-12-29
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0035 A talent card may hold the answers to the review prompts of the cycle

## Context
`write-talent-card` fills the two narrative sections of a per-person review card (ADR 0034). Some organisations also ask the manager to answer a fixed set of written prompts about the person in the review of the cycle: what the person accomplished, where they showed the principles, where they can grow, and what they do next. The person reads those answers.

An instance wrote those answers by hand, from the card, into the review form. The card and the answers could then name different principles and different numbers, and no gate read the answers. The cards of its earlier cycle had held the answers as a last section.

The owner of that instance ruled on 12/29/2026 that every card holds the answers as a section, that they are written by the organisation's own writing guidance, and that nothing is hard coded. He also asked for his own card, whose answers are his own.

## Decision
- A talent card may hold one optional last section with one answer per review prompt of the cycle. The writer writes it only when the caller supplies the prompts, and writes it last.
- The caller sets the heading of the section, the heading and text of each prompt, the word cap of each answer, how many principles an answer selects and every word list. The skill and the checklist name the shape and no value.
- Each answer is plain text ready to paste into the review form: no link, no list, no identifier, no marker. An answer that selects principles names them on one line, the only bold text.
- A selected strength is a principle section 2 already ties to an action. A selected growth principle is one the growth paragraph already names.
- No fact is new: every number and every claim is one sections 2 and 3 of the same card hold.
- Nothing the person should not read stands in an answer: a rating the person is not shown, a feedback provider, a peer, quoted feedback, a comparison with other people.
- The manager writes to the person. When the card is the caller's own, the answers are the person's own, in the first person, and section 2 has no support paragraph.
- A strength answer gives a situation, what the person did and the outcome. A growth answer adds the next behaviour. The answer about next steps names concrete actions and agrees with the support paragraph, and ends with `(TO BE CONFIRMED)` only when that paragraph does.
- The house rules hold inside the section alone, because the person reads the answers without the card.
- An answer already saved in the review form is never replaced silently. The writer names that prompt in what it returns.
- The organisation's own writing guidance for these answers wins where it differs from the skill.
- A caller who is not the person's manager supplies no prompts, and the card has no such section.

## Rejected
- A separate document for the answers. One gate can hold the answers to sections 2 and 3 only inside one document.
- Links kept in the answers. A review form takes plain text, and the person reads the answers without the card.
- The prompts, the caps or the organisation's guidance written into the skill. They belong to one organisation and one cycle, so they are the caller's data.
- A second skill for a person's own answers. The shape is the same, and the voice is one rule of the section.

## Consequences
- The gate rule review-responses is a reader's judgement. An instance that wants countable twins writes them against its own caps and lists, as it does for the narrative voice.
- A card with no such section passes as before. The rule reads the section only when the card holds it.
- The caps of the card and of section 2 are counted without this section, so a card that gains it does not fail a cap it met before.
- Reversing this means removing the optional section from `skills/write-talent-card/SKILL.md` and `template.md` and the review-responses rule from `skills/validate-writing/checklist.md` together.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`skills/write-talent-card/SKILL.md` and `template.md` for the writer, `skills/validate-writing/checklist.md` rule review-responses for the gate that the skill's built-in loop runs. `scripts/check.sh loop` proves the skill still carries that loop. No countable rule lives in this repository, because every cap and word list is the instance's data.

## Source row
`decisions.md` row dated 2026-12-29 (a manager wrote the answers to the review prompts by hand).
