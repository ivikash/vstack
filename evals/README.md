# Evals

Two layers keep the skills honest.

## 1. Structural (runs in CI and in the pre-commit hook, no model)

`scripts/check.sh` runs `scripts/promo-lint.py` on the two promo-doc fixtures (red must fail, green must pass) and verifies the repository invariants: every commit uses the public author
e-mail, no company-specific term or internal id appears anywhere, every `SKILL.md` has
spec-conformant frontmatter (agentskills.io), every writer skill carries the built-in validation loop (gate, minimum two passes,
maximum five, reads `house-rules.md`), and every `principles.*` / `rating.*` / `levels.*` /
`roles.*` key a skill references is defined in `leadership-writing/glossary.md`.

## 2. Behavioural (run by hand or by an automation, needs a model)

`sample evidences/` holds synthetic evidence packs. People, projects, metrics and links in them are
invented for testing and belong to no real organisation. The table below states what a passing output must and must not contain. Run a writer skill on the sample evidence, then run
`/validate-writing` in evaluate mode on the result, and compare:

| Fixture | Skill | Must | Must not |
|---|---|---|---|
| `sample evidences/talent-card-evidence.json` | `write-talent-card` | section 2 in the narrative voice (two work paragraphs opened by the tenure sentence, one operational paragraph, the `**Growth Areas:**` line, one growth paragraph of "should strengthen" sentences, one "I will support" paragraph), a principle in bold inside a sentence of each work and operational paragraph, `[TO CAPTURE: ...]` where the sample evidence omits a metric | any rating letter in section 2 prose, any metric not in the sample evidence, any em-dash |
| `sample evidences/exec-update-evidence.json` | `write-exec-update` | one block per section in the supplied order, a Green-by date on every RED block, a Known Gaps section that names the conflicting date in the sample evidence | a milestone presented as done when the sample evidence says target |
| `fixtures/promo-doc-good.md` (+ `.readiness.md`, `.ownership.md`, `.impact-data.md`, `.dates.csv`) | `write-promo-doc` output, green sample | `python3 scripts/promo-lint.py` reports 0 failures and 0 warnings, with and without its stage files and with `--final`: a promotion information table, a Why now of three paragraphs with the roll-up behind the opener, one bracketed dimension per rubric dimension with its criterion headings, every project story a bold-only title over context that ends in a goal sentence, action and a result paragraph that opens "As a result", block quotes with the writer's name and role, one principles line per dimension, two growth areas with an "I want her to" sentence, `Readiness: Ready with gaps` in the readiness companion, a verdict per story in the ownership companion, a `## Feedback` section with two providers, a cheat sheet with one row per story | a marker outside Feedback, a project under two titles, a provider named in the narrative, a bare review or ticket id, a semicolon |
| `fixtures/promo-doc-bad.md` | `write-promo-doc` output, red sample | the lint exits 1 and `scripts/check.sh promo-lint` names every rule of the narrative shape by its id on it (the list is in the check), and `validate-writing` in gate mode fails criterion-fit, problem-first, growth-area-voice, aspiration-not-gap, rntp-contradiction and ownership-verdict with the quoted forms in checklist section H | a pass from either layer |
| `fixtures/promo-doc-bad.flat.md` | `write-promo-doc`, red sample with no `### Evidence` heading (`#### [<Dimension>]` sections under `## Promotion assessment`) | the lint prints `shape: fallback` first and still measures every story (the long story, quotes, links) | a run that fails only on `required-section` |
| `fixtures/promo-doc-bad.old-shape.md` | `write-promo-doc`, the green sample of the shape enforced until 12/29/2026 (a Headline line, a quarter lead, four paragraphs per story, a one-paragraph Why now, five lead-ins per reason), stored as a red sample | the lint exits 1 with required-section, story-title, why-now-rollup and rntp-area-shape | a pass, which would mean the earlier shape is accepted again |

A behavioural run passes when `validate-writing` reports zero blockers and the Must / Must not
columns hold. Record results in `results/<date>-<sample evidence>-<harness>.md` with the date, harness and model; the first entry is in that folder.
