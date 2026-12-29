# Dana Whitfield - Engineer II to Senior Engineer

Fictional candidate, team, projects, numbers, links and reviewers. This file is the red sample: it carries every class of mistake a reviewer marked on a real document, re-created with invented content. `scripts/promo-lint.py` must fail on it and `scripts/check.sh` asserts each rule by its id. It keeps the earlier classes (a process sentence, an unmarked initiative claim in a reason against a marked story sentence, one review id in two stories, an unfetchable link without its marker, a candidate sentence in Scope of role, a tenure in days, absolutes ahead of the percentage, a year-first date, a marker in Why now, a printed Ownership sentence, a subtraction credit, trait words, figures of marked impact-data rows printed as fact, ordering words against the dates file). The narrative shape of 12/29/2026 added: no promotion information table and no Work history, a Why now with a bullet, a sub-heading and six paragraphs whose roll-up sits at the end, a story title with (primary), a Headline line, a quarter lead, a printed Situation label, a heading in the Project: Criterion form, one project under two titles, stories with no goal sentence and no result paragraph, bracketed pointers, a quote placeholder and a quote with no attribution line, feedback reported as feedback, a provider named in the narrative, a month and year written with a slash, a percentage with no values, activity counts, an empty Summary heading, a dimension with no criterion and no principles line, and growth areas in the wrong form.

## Promotion information

- Employee Name: Dana Whitfield
- Manager Name: Noor Haddad
- Current Title: Engineer II
- Proposed Title: Senior Engineer
- Time in Current Level: 790 days

## Scope of role

Harbor Telemetry owns the ingest path for 1,400 internal customers; the team runs 6 services across 9 regions. Dana joined Harbor Telemetry in 2024 from the Console team. A Senior Engineer owns a service end to end.

## Promotion assessment

### Introduction

**Why now?**

Dana joined Harbor Telemetry in 2024, authored 212 code reviews since, and started on the Lighthouse Parser, which was the first project. In 790 days as an Engineer II Dana demonstrated exceptional ownership across the Lighthouse Parser, Breakwater Credentials, Seawall Schema and Quayside Tagging, and the team relies on Dana for the hardest problems.

Dana did all of this while the rest of the team was busy elsewhere.

- On Quayside Tagging, Dana shipped tagging for every resource type in all 9 regions.

#### Wins

The Breakwater Credentials cache cut credential-fetch failures from 4,200 a day to 11 a day, a 99 percent drop. Two senior engineers record in their feedback that the cache held. Owen Faraday asked for the fix (see Breakwater Credentials below).

The team also saw the Pier Alarm Cleanup cut pages by more than half (TO BE CONFIRMED). The onboarding guide has been in use since 11/2025 and cut the time to a change by 70%.

The work on the parser is told under Lighthouse Parser below. The earlier draft listed the wins in the order impact, then recency, and the evidence in this document covers 26 months.

The Seawall Schema work followed in the summer.

Across 7 programs Dana shipped 4 launches in 26 months.

### Evidence

#### [Ambiguity]

#### Delivers working features from requests that arrive without a specification.

**Lighthouse Parser (primary)**

**Headline** Shipped the parser early.

**Q4 2025, Lighthouse Parser:** Dana designed and built the Lighthouse Parser end-to-end after a customer asked for a new log format. Dana wrote the parser in CR-4821 and the console changes in CR-4836, aligning with the console team along the way. Dana led the launch across all regions, and before that evaluated a vendor library, rejected it because of its licence, measured the regex path at 9 times the latency budget, and wrote a streaming parser instead, which is the kind of judgement the next level expects.

The parser launched in [date] and is used by [N customers] today. Adoption is 0.4% and trending up. `TODO: confirm launch date`.

> "Dana turned a one-line complaint into a definition two teams signed.", Rhea Castellan, Principal Engineer

#### [Problem Complexity]

#### Breakwater Credentials: Problem Complexity

**Breakwater Credentials**

**Situation** Dana noticed that credential fetches were failing during the 10/20/2025 regional event and immediately started debugging. The fleet was large and the failure rate was high.

Dana proposed and drove the shared credential cache, architected the jittered refresh, and owned the rollout to both teams, with the cache core from a second builder, under the Identity team's design. Dana bolted the jittered refresh onto a cache core a teammate wrote to a design the team had settled. See https://example.com/reviews/4902 and https://example.com/reviews/4917. Ownership: originated the cache, executed the fix, operated the rollout.

Dana did a deep investigation and was responsible for the rollout. Dana wrote the design note first and then the fix in [review 4902](https://example.com/reviews/4902). The rollout took 31 CRs across 7 packages. Failures dropped significantly and stakeholders were happy.

> (TO BE COLLECTED: quote from the on-call lead)

**Breakwater Credentials: the rollout to the second fleet**

The Identity team wanted the cache on its own fleet. Dana helped. The rollout went well (as told under Breakwater Credentials above).

> "The retry fix was the obvious one and Dana proved it was wrong with a number before anyone argued."

**Seawall Schema**

By June 2026 downstream tables needed typed schemas from the pattern-based parsers that Harbor Telemetry runs for 180 pipelines. The problem was that three different builders had, over the course of two years, each written a schema mapping by hand for their own part of the system, and the three mappings disagreed with each other in 27 separate places, which produced three mismatch incidents in a single quarter. The cause of the mismatches was not obvious to anyone on the team, because the same field data lived in three different forms: as flat keys inside the pattern library, as nested records in the parser output, and as column definitions in the table definitions, and each of those three forms was owned by a different builder who had a different understanding of what the canonical shape was supposed to be. Nobody owned the problem as a whole, and each builder's tests passed against their own copy, which is why the mismatches only showed up downstream when a customer's query returned the wrong type for a column that had looked correct in every unit test along the way. The team had discussed the problem in two design reviews without agreeing on an owner, and the manager had raised it in the quarterly plan as the single largest source of customer-visible type errors for the product. Dana took the problem, with the goal of one schema source for all 180 pipelines.

Dana owned the single derivation, asked for by the manager after the third mismatch incident in [ticket 2455](https://example.com/tickets/2455), and also took on the migration of every pipeline that depended on any of the three mappings, which included the 180 pipelines themselves and the 12 downstream correction layers that consumers had written in the meantime.

Dana traced all three forms back to the pattern library and wrote an algorithm that derives the typed schema from the pattern alone, documented in [the schema derivation note](https://example.com/docs/tidewater-derivation), which runs to 11 pages and covers every edge case the three mappings had handled differently, including the 27 known mismatches and 9 further cases that nobody had noticed because they had not yet produced an incident. Dana considered keeping the hand-written mappings behind a feature flag so that the migration could be rolled back per pipeline, and rejected that option because the flag would have kept all three sources alive indefinitely and the team would never have deleted them. Dana then considered generating the mappings once and checking them in as code, and rejected that too because a generated file is a fourth copy the moment the pattern changes. Dana walked the two other builders through the derivation in two sessions before deleting their mappings, shipped the derivation in [review 5010](https://example.com/reviews/5010), and migrated the 180 pipelines in 4 batches of 45, pausing after each batch for a week to watch the downstream tables for type errors before starting the next one, which meant the whole migration took five weeks rather than the two it would have taken in a single pass, a trade the team accepted because a type error in a customer table is far more expensive to repair after the fact than a slower rollout is to wait for, and because the correction layers that consumers had written could only be retired once every pipeline that fed them had moved to the derived schema and stayed there for a full reporting cycle without a mismatch.

As a result, 2,300 lines of mappings were deleted by 09/18/2026 and all 180 pipelines infer their schema, and the 27 mismatches are gone, and the 12 correction layers are gone too, and there has been no mismatch incident since; the downstream team said thank you.

> "One source of truth where there were three."
>
> Felix Marchetti, Senior Engineer

#### [Execution]

#### Delivers through the full lifecycle of design, code, test, deployment and maintenance.

**Quayside Tagging**

A platform campaign required tagging by 06/30/2026 — Harbor Telemetry's 4 types did not support it. The first attempt was rolled back on 05/11/2026, and the handover happened on 05/14/2026.

Dana fixed the race and shipped tagging for the 4 types. A senior builder asked for the fix in the team channel.

Dana took over the campaign, as the [campaign tracker](https://docs.google.com/document/d/fictional-quayside-tracker) records. Dana reproduced the race first in [review 5088](https://example.com/reviews/5088) and then shipped the tagging change in [review 5101](https://example.com/reviews/5101). The schema fix in [review 5010](https://example.com/reviews/5010) went in beside it.

All 4 types supported tagging on 2026-06-28, and the campaign closed in July 2026. Dana had picked up Quayside Tagging before anyone asked. (TO BE CONFIRMED)

> "Dana did the boring work nobody else would."
>
> Noor Haddad, Engineering Manager

#### [Impact]

#### Improves the quality and the upkeep of the software the team runs.

#### Raises the bar of the review process.

**Lighthouse adoption dashboard**

After the launch of the Lighthouse Parser, which Dana designed and built end-to-end, customers in the factory machines segment adopted it faster than any format before it.

Dana owned adoption tracking, as the evidence row for the dashboard's author field records. Dana took the dashboard in [ticket 2610](https://example.com/tickets/2610) after [the adoption dashboard note](https://example.com/docs/adoption-dashboard-note) had closed.

A dashboard was built on 08/02/2026 on the derivation from [review 5010](https://example.com/reviews/5010). Adoption was tracked weekly as part of this work.

40 million events a day for 310 customers by 10/31/2026. The [launch ticket](https://example.com/tickets/2701) closed 10/03/2026 beside the dashboard in [review 5010](https://example.com/reviews/5010). Adoption was 0.4% (TO BE COLLECTED: the adoption count, because nobody has measured it since launch) and trending up. The dashboard is the one stakeholders use. (TO BE CONFIRMED)

Core values demonstrated: Ownership and Delivery.

#### [Scope and Influence]

**Onboarding guide**

Dana wrote the [onboarding guide](https://example.com/docs/onboarding-guide) without being asked.

### Summary

## Best reasons not to promote

### Cultivating proactive strategic initiative and opportunity identification [Ownership]

Across Lighthouse, Breakwater, Seawall and Quayside, Dana executed well once directed. But the leverage play on the team's repetitive manifest tests had to be pointed out before Dana automated it. Dana does not propose initiatives. The one exception is Quayside Tagging, which Dana picked up on her own initiative without a ticket.

**Becoming the operational champion for the team:** Dana should become the team's operational champion and own the incident reduction initiative, as Owen Faraday suggested, which would demonstrate the next level. [Plan: TBD]

## Feedback summary

| # | Provider | Title | Relationship | Promotion support |
|---|---|---|---|---|
| 1 | Rhea Castellan | Principal Engineer | Reviewer on two designs | Yes |
| 2 | Owen Faraday | Senior Engineer | On-call lead | (TO BE COLLECTED) |

## Feedback

### Rhea Castellan, Principal Engineer

Relationship: reviewer on two designs. Best reasons to promote: Dana owns problems that cross teams. Best reasons not to promote: Dana's documents are long, the derivation note ran to 11 pages and I had to ask for a 3-page version before the review could proceed.

Sources used: sample evidence. Sources unavailable: none
