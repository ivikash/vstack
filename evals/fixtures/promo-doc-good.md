# Dana Whitfield - Engineer II to Senior Engineer

Fictional candidate, team, projects, numbers, links and reviewers. This file is the green sample for `scripts/promo-lint.py` and the promo-doc rules in `skills/validate-writing/checklist.md`. Nothing in it describes a real person or organisation. Its companion files sit beside it: `promo-doc-good.readiness.md`, `promo-doc-good.ownership.md`, `promo-doc-good.impact-data.md` (read with `--impact-data`) and `promo-doc-good.dates.csv` (read with `--dates`). It carries no marker outside Feedback, so it also passes with `--final`.

## Promotion information

| # | Field | Value |
|---|---|---|
| 1 | Employee name | Dana Whitfield |
| 2 | Manager name | Noor Haddad |
| 3 | Current title | Engineer II |
| 4 | Proposed title | Senior Engineer |
| 5 | Time in current level | 26 months |

## Scope of role

Harbor Telemetry owns the ingest path that turns raw device logs into queryable tables for 1,400 internal customers. The team runs 6 services across 9 regions, receives 2.1 billion events a day, and carries a one-week on-call rotation shared by 7 builders.

An Engineer II on this team owns a component inside one service, ships changes a senior engineer has scoped, carries the on-call rotation, and reviews changes to the code they own.

A Senior Engineer on this team owns a service end to end, sets the design for problems that cross two or more services, is the reviewer other builders ask before a risky change ships, and brings the next problem to the team before anyone assigns it.

## Promotion assessment

### Introduction

**Why now?**

Dana has 26 months in level as an Engineer II after 14 months as an Engineer I on the same team. She contributed to 2 goals of the organisation, shipped 3 launches and closed 12 of the team's 19 noisy alarms while carrying one of its 7 on-call slots.

On Breakwater Credentials she traced a failure nobody owned across two teams' code and disproved the retry fix with a reproduction. She shipped a [shared credential cache](https://example.com/docs/breakwater-design) that cut credential-fetch failures by 99.7% (4,200 a day to 11 a day), and the Identity team adopted it for its own 2,000-host fleet. On Lighthouse Parser she turned one customer's one-line request into a 14-field [format definition](https://example.com/docs/lighthouse-format) that two teams signed. She wrote the ingest half and the console half herself and launched in all 9 regions 3 weeks ahead of the committed date. On Tidewater Schema she replaced three hand-written schema mappings with [one derivation](https://example.com/docs/tidewater-derivation) and deleted 2,300 lines of mappings across 180 pipelines.

Beyond these programs, Dana classified the team's 19 noisy alarms and closed 12 of them in one quarter, which cut pages by 60% (45 a week to 18 a week). She wrote the [onboarding guide](https://example.com/docs/onboarding-guide) that 3 new builders used to ship a change in 11, 9 and 14 days.

### Evidence

#### [Ambiguity]

#### Delivers working features from requests that arrive without a specification.

**Lighthouse Parser (a vendor log format)**

A customer running factory machines asked Harbor Telemetry to accept a vendor log format the team had never seen. The ticket said "support our logs" and held no sample files, no field list and no agreed owner. In October 2025 Dana took the request, with the goal of a parser that turns the vendor format into queryable fields in all 9 regions.

She obtained 3 sample files from the customer and wrote a one-page [format definition](https://example.com/docs/lighthouse-format) with 14 fields. When the existing regex path measured 9 times over the latency budget on a 1 MB file, she ruled it out. She evaluated a vendor library and rejected it because its licence barred redistribution. She wrote a streaming parser in [review 4821](https://example.com/reviews/4821). When nobody on the console team had picked up the user-facing change, she agreed the field list with that team's two reviewers and wrote the 2 console changes in [review 4836](https://example.com/reviews/4836).

As a result, Lighthouse Parser launched in all 9 regions in February 2026, 3 weeks ahead of the committed date. It parsed 40 million events a day for 310 customers by October 2026. The console team reused her field list for its next two formats.

> "Dana turned a one-line complaint into a definition two teams signed, and then built both halves so nobody waited. That is what I expect from a senior engineer."
>
> Rhea Castellan, Principal Engineer

**Core values demonstrated:** Ownership and Delivery, Simplicity

#### [Problem Complexity]

#### Solves problems whose cause is not obvious and that carry visible risk.

**Breakwater Credentials (shared credential cache)**

In a regional event in October 2025 the 8,000-host processing fleet refreshed its credentials at once. On that day 4,200 fetches failed, and 300 customers saw delayed data. Nobody owned the token path as a whole, because it crossed code owned by Harbor Telemetry and by the Identity team, and each team's dashboard showed its own half as healthy. More retries had already been tried and had made the spike worse. The on-call lead asked Dana to own the cause across both code bases. Her goal was a fix that holds under the next regional event.

She reproduced the spike in a test region with 400 hosts and showed that retries amplified it by 3 times. Diving deep, she read the Identity team's client and found that every host fetched independently. When a per-host backoff only delayed the storm in her test, she ruled it out. She proposed a shared cache with jittered refresh in the [credential cache design](https://example.com/docs/breakwater-design), which the Identity team's senior owner reviewed. She shipped it in [review 4902](https://example.com/reviews/4902) and [review 4917](https://example.com/reviews/4917).

As a result, credential-fetch failures fell by 99.7% (4,200 a day to 11 a day) within seven weeks. The next regional event, in February 2026, passed with no customer-visible delay. The Identity team adopted the cache for its own 2,000-host fleet.

> "The retry fix was the obvious one and Dana proved it was wrong with a number before anyone argued."
>
> Owen Faraday, Senior Engineer

**Tidewater Schema (one schema source)**

Downstream tables needed typed schemas from pattern-based parsers. No single source held the schema: three builders had each written a mapping by hand, and the three disagreed in 27 places. In June 2026, when the third mismatch incident had closed, Dana took the problem, with the goal of one schema source for all 180 pipelines.

Diving deep, she traced all three mappings to the pattern library. She wrote an algorithm that derives the typed schema from the pattern alone and documented it in the [schema derivation note](https://example.com/docs/tidewater-derivation). When keeping the hand-written mappings behind a flag would have kept all three sources alive, she rejected it. She walked the two other builders through the derivation, shipped it in [review 5010](https://example.com/reviews/5010) and migrated the 180 pipelines in 4 batches.

As a result, the schema sources fell from 3 to 1 and 2,300 lines of mappings were deleted. All 180 pipelines infer their schema from the pattern, and the 27 mismatches are gone. The downstream analytics team runs its new tables from the derived schema.

> "One source of truth where there were three. Dana saw the shape of the problem before writing a line."
>
> Felix Marchetti, Senior Engineer

**Core values demonstrated:** Ownership and Delivery, Simplicity

#### [Execution]

#### Delivers through the full lifecycle of design, code, test, deployment and maintenance. Takes an active part in the team's review process and gives feedback that changes the work.

**Quayside Tagging (tags on 4 resource types)**

A platform campaign required every resource type to support tagging by the end of June 2026, and Harbor Telemetry's 4 types did not. Another builder's attempt produced 90 deletion errors a week for customers, and no test covered the delete path. When that change was rolled back, Dana took over the campaign for the team's 4 types. Her goal was tagging on all 4 types ahead of the campaign date with no deletion errors.

When the errors looked like a permissions gap, she reproduced them with full permissions and ruled that out. Diving deep, she found a race in the delete handler, where a tag write could land while a delete was in flight. She fixed the race in [review 5088](https://example.com/reviews/5088), with the builder of the rolled-back change as reviewer. She shipped tagging for the 4 types in [review 5101](https://example.com/reviews/5101) and tested each partition.

As a result, all 4 types supported tagging 2 days ahead of the campaign date. Deletion errors fell from 90 a week to 0. The platform team's campaign guide points other teams at her race fix.

**Code review**

Dana reviews the changes to the ingest path and asks for review on her own designs ahead of the code. Examples:

- She identified that a builder's [retry change](https://example.com/reviews/5140) dropped the backoff cap. The author restored it in the next revision.
- She flagged that a senior engineer's [alarm change](https://example.com/reviews/5162) paged on a metric no customer could see. The author moved the metric to a dashboard.

**Core values demonstrated:** Ownership and Delivery

#### [Impact]

#### Improves the quality and the upkeep of the software the team runs.

**Pier Alarm Cleanup (fewer pages)**

The on-call rotation received 45 pages a week, and 19 alarms fired without a customer-facing cause. No alarm had an owner or a documented check, and builders had started to ignore pages. In January 2026 a real incident went unnoticed for 40 minutes. Dana volunteered for the cleanup, and her manager put it in the quarterly plan. Her goal was that every page left names a customer-facing cause.

She pulled the 90-day page history and classified all 19 alarms by whether a customer could tell the difference. When 2 of the 19 turned out to have paged on real incidents, she ruled out muting them wholesale. She agreed the delete list with the on-call lead. She deleted 7 alarms, retuned 5 with the 90 days of data, and rewrote the on-call guide in [review 5130](https://example.com/reviews/5130), so each alarm left names the check to run.

As a result, pages fell by 60% (45 a week to 18 a week) in one quarter. Harbor Telemetry's 7 on-call builders run the guide on every page.

> "Our on-call stopped dreading the phone. Dana did the boring work nobody else would."
>
> Tomas Okafor, Senior Engineer on the rotation

**Core values demonstrated:** Ownership and Delivery

#### [Scope and Influence]

#### Works independently on software the team owns and helps new builders start.

**On-call and onboarding**

Dana carries one of the team's 7 on-call slots. She wrote the [onboarding guide](https://example.com/docs/onboarding-guide) while onboarding a new builder in January 2026 and turned its 31 steps into a checked script in [review 5155](https://example.com/reviews/5155).

The 3 builders who joined in 2026 shipped a change in 11, 9 and 14 days, where the average had been 6 weeks. Two other teams copied the guide format.

**Core values demonstrated:** Ownership and Delivery

## Best reasons not to promote

**Proposing the next improvement before being asked [Ownership and Delivery]:** Dana's strongest pattern is finishing a problem once it is named, as Breakwater Credentials and Quayside Tagging show. She has not yet shown the same on work nobody has named. In May 2026 a senior engineer had to point out that the team's repeated manifest tests could be automated, and she built the automation well once it was named. At the next level, I want her to bring one proposal a quarter that nobody asked for.

**Writing shorter decision documents [Simplicity]:** Dana's design documents are complete, as the credential cache design and the schema derivation note show. They are not yet written for a reader with five minutes. Her derivation note ran to 11 pages, and a reviewer asked for a 3-page version so the review could proceed. I want her to lead with the decision and the one number that supports it.

## Work history

| # | Team | Position | Start date | End date |
|---|---|---|---|---|
| 1 | Harbor Telemetry | Engineer II | 09/02/2024 | present |
| 2 | Harbor Telemetry | Engineer I | 07/03/2023 | 09/02/2024 |

## Feedback summary

| # | Provider | Title | Relationship | Promotion support |
|---|---|---|---|---|
| 1 | Felix Marchetti | Senior Engineer | Reviewer on the Tidewater Schema design | Yes |
| 2 | Owen Faraday | Senior Engineer | On-call lead and peer on Breakwater Credentials | Yes |

Both providers gave their feedback in writing. Their words are reproduced in Feedback without editing.

## Feedback

### Felix Marchetti, Senior Engineer

Relationship: reviewed the schema derivation note and two other designs by Dana in 2026. Best reasons to promote: Dana saw that three mappings were one problem and removed two sources instead of patching 27 mismatches. [Simplicity] Best reasons not to promote: Dana's documents run long. The derivation note was 11 pages and I asked on 08/12/2026 for a 3-page version before the review could proceed.

### Owen Faraday, Senior Engineer

Relationship: on-call lead during the 10/20/2025 regional event and peer on Breakwater Credentials. Best reasons to promote: Dana disproved the retry fix with a number before anyone argued and changed another team's client to fix ours. [Ownership and Delivery] Best reasons not to promote: Dana waits for someone to point at the next improvement. The repeated manifest tests were automated well, but only after I named them on 05/06/2026.

## Cheat sheet

| # | Category | Project title | Description | Why is this Senior Engineer scope and not Engineer II | What was the ambiguity | What was the complexity | Great points | Growth areas |
|---|---|---|---|---|---|---|---|---|
| 1 | Ambiguity | Lighthouse Parser (a vendor log format) | A parser for a vendor log format, launched in all 9 regions. | She started from a one-line request, wrote the format definition and got two teams to sign it. | No sample files, no field list and no agreed owner. | The existing regex path measured 9 times over the latency budget. | Launched 3 weeks ahead of the committed date. It parsed 40 million events a day for 310 customers. | None specific to this project. |
| 2 | Problem Complexity | Breakwater Credentials (shared credential cache) | A shared credential cache for the 8,000-host processing fleet. | She owned the cause across two teams' code and changed the other team's client. | Nobody owned the token path as a whole. | Retries amplified the spike by 3 times. A per-host backoff only delayed it. | Failures fell by 99.7% (4,200 a day to 11 a day). The Identity team adopted the cache. | The Identity team's senior owner reviewed the design. |
| 3 | Problem Complexity | Tidewater Schema (one schema source) | One derivation replaces three hand-written schema mappings. | She removed two of three sources instead of patching 27 mismatches. | No single source held the schema. | The three mappings disagreed in 27 places across 180 pipelines. | Schema sources fell from 3 to 1 and 2,300 lines of mappings were deleted. | Her derivation note ran to 11 pages. |
| 4 | Execution | Quayside Tagging (tags on 4 resource types) | Tagging on the team's 4 resource types for a platform campaign. | She took over a rolled-back change and found the race the earlier attempt missed. | The errors looked like a permissions gap. | A tag write could land while a delete was in flight. | All 4 types supported tagging 2 days ahead of the campaign date. Deletion errors fell from 90 a week to 0. | None specific to this project. |
| 5 | Impact | Pier Alarm Cleanup (fewer pages) | A cleanup of the team's 19 noisy alarms. | She decided which 7 alarms the team could live without and agreed the list with the on-call lead. | No alarm had an owner or a documented check. | 2 of the 19 alarms had paged on real incidents. | Pages fell by 60% (45 a week to 18 a week) in one quarter. | She has not yet proposed work nobody has named. |
| 6 | Scope and Influence | On-call and onboarding | One of 7 on-call slots and the onboarding guide. | Two other teams copied the guide format. | Not applicable. | 31 setup steps turned into a checked script. | The 3 builders who joined in 2026 shipped a change in 11, 9 and 14 days. | None specific to this project. |

Sources used: sample evidence. Sources unavailable: none
