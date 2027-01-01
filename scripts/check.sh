#!/usr/bin/env bash
# vstack repository invariants. No model calls. Every group runs in seconds except `infographic`, which draws
# its samples and takes about a minute. Exit 1 if any group fails.
#
#   identity    every commit author uses the public (non-company) e-mail, and so does git config
#   no-org      no company-specific term, internal host, ticket id, chat id, account id or e-mail domain
#   schemas     every JSON file parses; the example instance passes `vstack check`
#   frontmatter every SKILL.md has name + description
#   loop        every writer skill carries the validation loop (gate, min 2, max 5, reads house-rules)
#   glossary    every glossary key a skill references is defined in leadership-writing/glossary.md
#   triggers    every skill description wins its own prompts and loses the others (evals/triggers.json)
#   rules       every row in docs/RULES.md names an enforcer that exists
#   promo-lint  scripts/promo-lint.py fails the red promo-doc fixture with every rule of the narrative shape named by its id,
#               passes the green one with and without its stage files and with --final, and fails the stored green
#               fixture of the earlier shape
#   engine      scripts/engine-selftest.py: record replaces by run id, gather steps render, ${instance} expands, kirocrew dry runs never schedule,
#               the act stage renders every action of the workflow and `check` refuses `act` without `actions` or `actions` without `act`
#               every `${...}` reference of a workflow expands to any depth, a declared value of the run is named in the prompt,
#               and `check` refuses a reference that would reach the prompt as text. An instance that names a pack is two
#               roots, the private folder first: two-roots, data-var, team-values, shadow-list, pack-lock, render-by-id,
#               then setup-dry-run, setup-answers, setup-rerun, setup-terminal and the seven doctor behaviours that follow (ADR 0038),
#               then override-walk, private-post-record, cron-team-zone, run-json and setup-next (ADR 0039),
#               then check-instance-env (ADR 0040), then optional-team-value and pack-marker (ADR 0041),
#               then harness-missing (ADR 0042), then reflect-image, reflect-learned, reflect-fact-cut and
#               reflect-inside: reflect never learns from what the factory wrote itself (ADR 0043)
#   two-roots   example-two-roots/: a private folder that names a pack passes `vstack check`, which names the pack and
#               the one override, and a dry render of the pack workflow by its id holds the team value, the private
#               override, the pack sample, the person file of the private folder and no `${...}` reference (ADR 0037)
#   setup       example-two-roots/: `vstack setup --answers` makes a private folder in a scratch folder from the pack's setup.json,
#               `vstack doctor` on it exits 0 and prints the fixed finding ids and the declared check, and with one required
#               answer removed from team.json `vstack doctor` exits 1 and names the key (ADR 0038)
#   vault       scripts/vault-selftest.py: the vault mirror names files deterministically, writes nothing on a second run,
#               falls back to the latest landed draft, removes its own orphans, reports drift, mirrors every document of a
#               configured folder under its sub-folder, and `record` refreshes or creates the landed document's copy
#   adr-index   scripts/adr-index.py: docs/adr/README.md is what the ADR files' H1 lines render, every frontmatter
#               title is its H1, and the renderer is idempotent and never cuts a title (selftest)
#   instance    the instance pointed at by VSTACK_INSTANCE (if set) is NOT inside this repo and is
#               NOT a remote of it, so private files cannot be committed here by mistake
#   agent-text  tools/agent_text_inventory.py: the root instruction files (README agent sections, docs/RULES.md) hold
#               only reviewed one-sentence judgment claims, every deleted or converted claim in
#               tools/agent-text/decisions.csv stays gone, and the extractor passes its selftest
#   infographic skills/create-infographic/scripts/selftest.py: every rule of the picture checker (an arrow over an arrow, a box
#               or text, text outside its box, boxes that touch, the footer band, the footer text, contrast, palette and
#               font, size, card types, examples, sources and the stamp of what the second reader read, files, a picture
#               that differs from its masks, text over text, a short connector step, a mostly empty page, a house-rule
#               finding in the text on the image, a character the font cannot draw, text under the minimum size) fails its
#               deliberately broken sample, by geometry and by pixels, a tampered geometry file and a picture edited after
#               drawing fail by pixels, a content file that cannot be drawn clean ends as FAILED after five attempts, and
#               the stored fixtures pass. Skipped with a notice when Pillow is not installed
#   social-post skills/write-social-post/scripts/selftest.py: every rule of the post checker (the opening lines, the 140 and
#               2,200 character limits, one block per card, bold on titles only, one X post, the style rules, a sourced
#               opening, sourced examples, no verdict other than correct) fails its broken sample and the green fixtures pass
set -euo pipefail
cd "$(dirname "$0")/.."
fail=0
say() { printf '%-12s %s\n' "$1" "$2"; }

# identity -------------------------------------------------------------------------------------
ALLOWED_EMAIL="${ALLOWED_EMAIL:-vikashagrawal1990@gmail.com}"
if git rev-parse -q --verify HEAD >/dev/null 2>&1; then
  bad=$(git log --format='%ae' | sort -u | grep -v "^${ALLOWED_EMAIL}$" || true)
  if [ -n "$bad" ]; then say identity "FAIL: commits by $bad"; fail=1; else say identity "ok ($(git rev-list --count HEAD) commits, all $ALLOWED_EMAIL)"; fi
fi
cur=$(git config user.email || true)
[ "$cur" = "$ALLOWED_EMAIL" ] || { say identity "FAIL: git config user.email is '$cur'"; fail=1; }

# no-org ---------------------------------------------------------------------------------------
# Union of the two source repos' denylists plus account-id, chat-id, doc-id and people-alias shapes.
# Add a term here the moment it appears in a private file; never the other way round.
# Generic shapes (round 1c): a bare 12-character document id (letters and digits mixed, no
# punctuation) and a bare people alias written `alias@` with no domain after it. Both are the
# forms a reviewer pastes into a results file by habit. evals/results/*.md is scanned with every
# pattern, the same as evals/fixtures/*.md.
DENY='amazon|quip|slackbot|midway|mwinit|phonetool|kingpin|chorus\.aws|pippin|taskei|krakenmare|cloudwatch|code\.amazon|w\.amazon|\.corp\.|@amazon\.com|isengard|brazil-build|gitfarm|git\.amazon|\bHV[123]\b|\bOV\b|Leadership Principle(s)? (demonstrated|language)|\bLP-anchored|\bSTO\b|\bL[4-8]\b(?!\s*(·|-|RUNNERS|harness|skills|kernel|instance|state|\d))|\bC0[0-9A-Z]{8,10}\b|\b[A-Z]{1,3}-?[0-9]{6,}\b|\b[0-9]{12}\b|\bP[0-9]{8,}\b|\bV[0-9]{8,}\b|\b(?=[A-Za-z0-9]{12}\b)(?=[A-Za-z]*[0-9])(?=[0-9]*[A-Za-z])[A-Za-z0-9]{12}\b|\b[a-z][a-z0-9]{1,15}@(?![a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,})'
hits=$( { grep -rniIP "$DENY" --exclude-dir=.git --exclude-dir=scripts --exclude-dir=evals . ; \
          grep -niIP "$DENY" evals/fixtures/*.md evals/results/*.md scripts/*.py skills/*/scripts/*.py ; } \
  | grep -v 'glossary.md:.*for example `Leadership Principles`' \
  | grep -vP 'docs/social/.*\.py:.*(<path|markerWidth)' \
  | grep -vP 'scripts/check.sh:' || true)
if [ -n "$hits" ]; then say no-org "FAIL:"; echo "$hits" | cut -c1-160; fail=1; else say no-org "ok (no company-specific terms or ids)"; fi

# schemas --------------------------------------------------------------------------------------
for f in $(git ls-files '*.json'); do
  python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$f" || { say schemas "FAIL: $f"; fail=1; }
done
out=$(python3 bin/vstack check --instance example 2>/dev/null)
echo "$out" | grep -q '^invariants: PASS$' \
  || { say schemas "FAIL: example instance breaks the invariants (or vstack check printed no verdict)"; echo "$out" | sed 's/^/    /'; fail=1; }
[ $fail -eq 0 ] && say schemas "ok ($(echo "$out" | head -1))"

# frontmatter (Agent Skills spec, agentskills.io/specification) --------------------------------
# name: required, max 64 chars, lowercase letters, digits and hyphens, equals the directory name.
# description: required, non-empty, max 1024 chars.
# the block must parse as YAML: an unquoted value may not contain ': ' (GitHub shows
# "mapping values are not allowed in this context" and drops the whole frontmatter).
for f in skills/*/SKILL.md; do
  d=$(basename "$(dirname "$f")")
  head -1 "$f" | grep -q '^---$' || { say frontmatter "FAIL: $f no frontmatter"; fail=1; }
  n=$(grep -m1 '^name:' "$f" | sed 's/^name: *//; s/ *$//')
  [ "$n" = "$d" ] || { say frontmatter "FAIL: $f name '$n' must equal directory '$d'"; fail=1; }
  echo "$n" | grep -qE '^[a-z0-9]([a-z0-9-]{0,62}[a-z0-9])?$' || { say frontmatter "FAIL: $f name '$n' is not lowercase-hyphen, max 64"; fail=1; }
  desc=$(grep -m1 '^description:' "$f" | sed 's/^description: *//')
  [ -n "$desc" ] && [ ${#desc} -le 1024 ] || { say frontmatter "FAIL: $f description empty or over 1024 chars"; fail=1; }
done
out=$(python3 bin/vstack verify-skills --dirs skills --skills $(ls skills) 2>&1) \
  || { echo "$out" | grep '^  FAIL' | while read -r e; do say frontmatter "$e"; done; fail=1; }
[ $fail -eq 0 ] && say frontmatter "ok ($(ls skills/*/SKILL.md | wc -l | tr -d ' ') skills, spec-conformant names and descriptions, frontmatter parses)"

# loop -----------------------------------------------------------------------------------------
for s in write-talent-card write-work-summary write-promo-doc write-exec-update rewrite rewrite-and-validate write-social-post; do
  f="skills/$s/SKILL.md"
  grep -q 'validate-writing' "$f" || { say loop "FAIL: $f never invokes validate-writing"; fail=1; }
  grep -qiE 'minimum of two passes|at least two|minimum of TWO' "$f" || { say loop "FAIL: $f has no minimum-pass rule"; fail=1; }
  grep -qiE 'maximum of five|maxRounds|cap(ped)? (the loop )?at five|five passes|at 5 total passes' "$f" || { say loop "FAIL: $f has no maximum-pass cap"; fail=1; }
  grep -q 'house-rules' "$f" || { say loop "FAIL: $f never reads house-rules"; fail=1; }
done
[ $fail -eq 0 ] && say loop "ok (7 writer skills: gate, min 2, max 5, house-rules)"

# glossary -------------------------------------------------------------------------------------
keys=$(grep -rhoE '`(principles|rating|levels|roles)\.[a-z_0-9]+`' skills --include=*.md | tr -d '`' | sort -u)
for k in $keys; do
  leaf=${k#*.}
  grep -q "^- \*\*${leaf}\*\*" skills/leadership-writing/glossary.md || { say glossary "FAIL: $k not defined in glossary.md"; fail=1; }
done
[ $fail -eq 0 ] && say glossary "ok ($(echo "$keys" | wc -l | tr -d ' ') glossary keys all defined)"

# triggers -------------------------------------------------------------------------------------
if out=$(python3 scripts/trigger-eval.py 2>&1); then say triggers "ok ($(echo "$out" | tail -1 | sed 's/trigger eval: //'))"; else say triggers "FAIL:"; echo "$out" | head -8; fail=1; fi

# rules ----------------------------------------------------------------------------------------
# every check.sh group and vstack subcommand named in docs/RULES.md exists in this repo
for ref in $(grep -oE 'check\.sh [a-z-]+' docs/RULES.md | awk '{print $2}' | sort -u); do
  grep -q "^# $ref " scripts/check.sh || { say rules "FAIL: docs/RULES.md names check.sh group '$ref' which does not exist"; fail=1; }
done
for sc in $(grep -oE '`vstack [a-z-]+' docs/RULES.md | awk '{print $2}' | sort -u); do
  grep -q "add_parser(\"$sc\")" bin/vstack || { say rules "FAIL: docs/RULES.md names vstack subcommand '$sc' which does not exist"; fail=1; }
done
[ $fail -eq 0 ] && say rules "ok ($(grep -c '^| ' docs/RULES.md) rows, every enforcer exists)"

# promo-lint -----------------------------------------------------------------------------------
# readiness mode draft_with_readiness: the green fixture with a Not ready verdict fails readiness-first,
# passes once the document carries the Not ready banner and a ## Readiness section, and a banner over a
# Ready verdict fails readiness-banner (banner and verdict always agree).
rd=$(mktemp -d); cp evals/fixtures/promo-doc-good.md "$rd/doc.md"; sed 's/^Readiness: .*/Readiness: Not ready/' evals/fixtures/promo-doc-good.readiness.md > "$rd/doc.readiness.md"
{ python3 scripts/promo-lint.py "$rd/doc.md" >"$rd/out1" 2>&1 || true; }; grep -q '^readiness-first .*Not ready' "$rd/out1" || { say promo-lint "FAIL: a Not ready verdict without the banner no longer fails readiness-first"; fail=1; }
{ sed -n '1p' evals/fixtures/promo-doc-good.md; printf '\n**Not ready for submission**: declared draft.\n\n## Readiness\n\nReadiness: Not ready\n'; sed -n '2,$p' evals/fixtures/promo-doc-good.md; } > "$rd/doc.md"
{ python3 scripts/promo-lint.py "$rd/doc.md" >"$rd/out" 2>&1 || true; }; if grep -q '^readiness-first' "$rd/out"; then say promo-lint "FAIL: the Not ready banner with a ## Readiness section still fails readiness-first"; fail=1; fi
grep -q 'warning readiness-first' "$rd/out" || { say promo-lint "FAIL: the declared draft mode prints no readiness warning"; fail=1; }
cp evals/fixtures/promo-doc-good.readiness.md "$rd/doc.readiness.md"
{ python3 scripts/promo-lint.py "$rd/doc.md" >"$rd/out3" 2>&1 || true; }; grep -q '^readiness-banner' "$rd/out3" || { say promo-lint "FAIL: a Not ready banner over a Ready verdict does not fail readiness-banner"; fail=1; }
# three variants of the green fixture, each broken in one place (narrative shape of 12/29/2026):
#   rollup.md  the roll-up sentence moved from behind the opener to the end of Why now fails why-now-rollup
#   long.md    one Why now sentence repeated past 500 words fails why-now-shape, one story paragraph repeated past
#              700 words fails story-length, and the document past 3,900 words warns doc-length
#   marker.md  one story sentence ending (TO BE CONFIRMED) passes as a draft and fails markers-final with --final
# opener2.md (the months in level in the second sentence) and rollup2.md (the roll-up at the head of the second
# paragraph) stay green (N32). category.md (two titles under one prefix) fails story-once and passes it once the
# prefix is declared in PROMO_LINT_STORY_CATEGORIES (N31)
# and three variants that stay green: words.md writes the roll-up counts as number words, comments.md carries an
# HTML comment line before every heading and every bold line, as an export of a live document does, scope4.md
# carries one more team paragraph in Scope of role. scope1.md (one paragraph) and scopelast.md (a last paragraph
# without the proposed title) fail scope-current-level
python3 - "$rd" <<'PY'
import sys, pathlib
src = pathlib.Path("evals/fixtures/promo-doc-good.md").read_text()
out = pathlib.Path(sys.argv[1])
roll = " She contributed to 2 goals of the organisation, shipped 3 launches and closed 12 of the team's 19 noisy alarms while carrying one of its 7 on-call slots."
end = "used to ship a change in 11, 9 and 14 days.\n\n### Evidence"
assert roll in src and end in src, "green fixture roll-up sentence or Why now ending not found"
(out / "rollup.md").write_text(src.replace(roll, "").replace(end, end.replace(".\n\n###", "." + roll + "\n\n###")))
sent = " On Tidewater Schema she replaced three hand-written schema mappings with [one derivation](https://example.com/docs/tidewater-derivation) and deleted 2,300 lines of mappings across 180 pipelines."
para = "She pulled the 90-day page history and classified all 19 alarms by whether a customer could tell the difference."
assert sent in src and para in src, "green fixture sentence to repeat not found"
(out / "long.md").write_text(src.replace(sent, sent * 30).replace(para, (para + " ") * 200))
fact = "The console team reused her field list for its next two formats."
assert fact in src, "green fixture sentence to mark not found"
(out / "marker.md").write_text(src.replace(fact, "The console team reused her field list for its next 2 formats. (TO BE CONFIRMED)"))
words = roll.replace("2 goals", "two goals").replace("3 launches", "three launches").replace("12 of the team's 19", "twelve of the team's nineteen").replace("its 7 on-call", "its seven on-call")
assert words != roll, "roll-up sentence has no digits to spell out"
(out / "words.md").write_text(src.replace(roll, words))
(out / "comments.md").write_text("\n".join(("<!-- id=0000, type=block -->\n\n" + l) if l.startswith(("#", "**")) else l for l in src.split("\n")))
scope3 = "A Senior Engineer on this team owns a service end to end"
team = "Harbor Telemetry owns the ingest path"
assert scope3 in src and team in src, "green fixture scope paragraphs not found"
(out / "scope4.md").write_text(src.replace(team, "The ingest path sits between every device and every dashboard, so a wrong table is a wrong answer with no error.\n\n" + team))
(out / "scope1.md").write_text(src.replace(src[src.index(team):src.index("## Promotion assessment")], team + " for 1,400 internal customers.\n\n"))
(out / "scopelast.md").write_text(src.replace(scope3, "A builder at the next level on this team owns a service end to end"))
opener = "Dana has 26 months in level as an Engineer II after 14 months as an Engineer I on the same team."
assert opener in src, "green fixture opener not found"
(out / "opener2.md").write_text(src.replace(opener, "Dana joined Harbor Telemetry as an Engineer I in June 2023 and was promoted to Engineer II in August 2024. She has 26 months in level after 14 months as an Engineer I on the same team."))
(out / "rollup2.md").write_text(src.replace(opener + roll, opener + "\n\n" + roll.strip()))
t1, t2 = "**Pier Alarm Cleanup (fewer pages)**", "**Tidewater Schema (one schema source)**"
assert t1 in src and t2 in src, "green fixture titles for the category variant not found"
(out / "category.md").write_text(src.replace(t1, "**Service health: Pier Alarm Cleanup**").replace(t2, "**Service health: Tidewater Schema**"))
PY
for f in rollup long marker words comments scope4 scope1 scopelast opener2 rollup2 category; do cp evals/fixtures/promo-doc-good.readiness.md "$rd/$f.readiness.md"; done
{ python3 scripts/promo-lint.py "$rd/rollup.md" >"$rd/out4" 2>&1 || true; }; grep -q '^why-now-rollup' "$rd/out4" || { say promo-lint "FAIL: a roll-up sentence at the end of Why now does not fail why-now-rollup"; fail=1; }
{ python3 scripts/promo-lint.py "$rd/long.md" >"$rd/out5" 2>&1 || true; }
grep -q '^why-now-shape .*words' "$rd/out5" || { say promo-lint "FAIL: a Why now over 500 words does not fail why-now-shape"; fail=1; }
grep -q '^story-length ' "$rd/out5" || { say promo-lint "FAIL: a story over 700 words does not fail story-length"; fail=1; }
grep -q '^warning doc-length ' "$rd/out5" || { say promo-lint "FAIL: a document over 3,900 words does not warn doc-length"; fail=1; }
python3 scripts/promo-lint.py "$rd/marker.md" >"$rd/out6" 2>&1 || { say promo-lint "FAIL: a draft with one (TO BE CONFIRMED) story sentence fails without --final"; sed 's/^/    /' "$rd/out6"; fail=1; }
{ python3 scripts/promo-lint.py --final "$rd/marker.md" >"$rd/out7" 2>&1 || true; }; grep -q '^markers-final ' "$rd/out7" || { say promo-lint "FAIL: a marker outside Feedback does not fail markers-final with --final"; fail=1; }
for f in words comments scope4 opener2 rollup2; do
  out=$(python3 scripts/promo-lint.py --final "$rd/$f.md" 2>&1) || { say promo-lint "FAIL: the green variant $f.md fails"; echo "$out" | sed 's/^/    /'; fail=1; }
  echo "$out" | grep -q '^warning ' && { say promo-lint "FAIL: the green variant $f.md carries a warning"; echo "$out" | grep '^warning ' | sed 's/^/    /'; fail=1; }
done
for f in scope1 scopelast; do
  { python3 scripts/promo-lint.py "$rd/$f.md" >"$rd/out-$f" 2>&1 || true; }; grep -q '^scope-current-level ' "$rd/out-$f" || { say promo-lint "FAIL: $f.md (a Scope of role of one paragraph, or a last paragraph without the proposed title) does not fail scope-current-level"; fail=1; }
done
{ python3 scripts/promo-lint.py "$rd/category.md" >"$rd/out-cat" 2>&1 || true; }; grep -q '^story-once service health' "$rd/out-cat" || { say promo-lint "FAIL: two titles under one prefix do not fail story-once without PROMO_LINT_STORY_CATEGORIES"; fail=1; }
{ PROMO_LINT_STORY_CATEGORIES='service health' python3 scripts/promo-lint.py "$rd/category.md" >"$rd/out-cat2" 2>&1 || true; }; if grep -q '^story-once ' "$rd/out-cat2"; then say promo-lint "FAIL: a declared category prefix still fails story-once"; fail=1; fi
# N35: a story with no goal sentence and no result paragraph warns in a declared draft (the Not ready banner with a
# Readiness section over a Not ready verdict), fails with --final, and fails without the banner
python3 - "$rd" <<'PY'
import sys, pathlib, re
src = pathlib.Path("evals/fixtures/promo-doc-good.md").read_text(); out = pathlib.Path(sys.argv[1])
cut = re.sub(r"(, with the goal of [^.]*\.|Her goal was [^.]*\.)", ".", src, count=1)
cut = cut.replace("\nAs a result, ", "\nIn the end, ", 1)
assert cut != src and "In the end, " in cut, "green fixture goal sentence or result opener not found"
(out / "noparts.md").write_text(cut)
head, rest = cut.split("\n", 1)
(out / "draftparts.md").write_text(head + "\n\n**Not ready for submission**: declared draft.\n\n## Readiness\n\nReadiness: Not ready\n" + rest)
PY
cp evals/fixtures/promo-doc-good.readiness.md "$rd/noparts.readiness.md"; sed 's/^Readiness: .*/Readiness: Not ready/' evals/fixtures/promo-doc-good.readiness.md > "$rd/draftparts.readiness.md"
{ python3 scripts/promo-lint.py "$rd/noparts.md" >"$rd/out-np" 2>&1 || true; }; grep -q '^story-parts ' "$rd/out-np" || { say promo-lint "FAIL: a story with no goal sentence and no result paragraph does not fail story-parts"; fail=1; }
{ python3 scripts/promo-lint.py "$rd/draftparts.md" >"$rd/out-dp" 2>&1 || true; }
if grep -q '^story-parts ' "$rd/out-dp"; then say promo-lint "FAIL: story-parts fails in a declared draft, it is a warning there (N35)"; fail=1; fi
grep -q '^warning story-parts ' "$rd/out-dp" || { say promo-lint "FAIL: story-parts does not warn in a declared draft (N35)"; fail=1; }
{ python3 scripts/promo-lint.py --final "$rd/draftparts.md" >"$rd/out-dpf" 2>&1 || true; }; grep -q '^story-parts ' "$rd/out-dpf" || { say promo-lint "FAIL: story-parts does not fail a declared draft with --final (N35)"; fail=1; }
# N33: a review id in two sentences of a second story fails one-cr-once (one sentence only warns, on the red fixture)
python3 - "$rd" <<'PY'
import sys, pathlib
src = pathlib.Path("evals/fixtures/promo-doc-good.md").read_text(); out = pathlib.Path(sys.argv[1])
link = "[one derivation](https://example.com/docs/tidewater-derivation)"
anchor = "When the errors looked like a permissions gap, she reproduced them with full permissions and ruled that out."
assert anchor in src, "green fixture action sentence not found"
rid = "[the cache change](https://example.com/reviews/5010)"
home = "She reproduced the spike in a test region with 400 hosts"
assert home in src, "green fixture home sentence not found"
src2 = src.replace(home, "She raised " + rid + ". She tested " + rid + " twice. She merged " + rid + ". " + home, 1)
(out / "cronce.md").write_text(src2.replace(anchor, anchor + " She reused " + rid + " here.", 1))
(out / "crtwice.md").write_text(src2.replace(anchor, anchor + " She reused " + rid + " here. She then extended " + rid + " for tags.", 1))
once = src.replace(home, "She raised " + rid + ". " + home, 1)
(out / "cronetwo.md").write_text(once.replace(anchor, anchor + " She reused " + rid + " here. She then extended " + rid + " for tags.", 1))
PY
for f in cronce crtwice cronetwo; do cp evals/fixtures/promo-doc-good.readiness.md "$rd/$f.readiness.md"; done
{ python3 scripts/promo-lint.py "$rd/cronce.md" >"$rd/out-c1" 2>&1 || true; }; grep -q '^warning one-cr-once ' "$rd/out-c1" || { say promo-lint "FAIL: a review id in one sentence of a second story does not warn one-cr-once"; fail=1; }
if grep -q '^one-cr-once ' "$rd/out-c1"; then say promo-lint "FAIL: a review id in one sentence of a second story fails one-cr-once"; fail=1; fi
{ python3 scripts/promo-lint.py "$rd/crtwice.md" >"$rd/out-c2" 2>&1 || true; }; grep -q '^one-cr-once ' "$rd/out-c2" || { say promo-lint "FAIL: a review id in two sentences of a second story does not fail one-cr-once"; fail=1; }
{ python3 scripts/promo-lint.py "$rd/cronetwo.md" >"$rd/out-c3" 2>&1 || true; }; grep -q '^one-cr-once ' "$rd/out-c3" || { say promo-lint "FAIL: a review id once in its own story and in two sentences of a second story does not fail one-cr-once"; fail=1; }
rm -rf "$rd"
# the red fixture must fail (exit 1) and name every rule by its id, the green must pass.
# both run with their stage documents: --impact-data turns on marker-propagation, --dates
# gives ordering-stamped the artifact dates. The red stage files must add failures (the three
# rules that read them), the green ones must add none, and the green must also pass without them
# and with --final.
stage() { echo "--impact-data evals/fixtures/promo-doc-$1.impact-data.md --dates evals/fixtures/promo-doc-$1.dates.csv"; }
if python3 scripts/promo-lint.py $(stage bad) evals/fixtures/promo-doc-bad.md >/tmp/promo-lint-bad.$$ 2>&1; then
  say promo-lint "FAIL: evals/fixtures/promo-doc-bad.md passed the lint, the red sample no longer trips it"; fail=1
fi
nbad=$(grep -c '^[a-z-]* ' /tmp/promo-lint-bad.$$ || true)
nfail=$(sed -n 's/^promo-lint: \([0-9]*\) failure.*/\1/p' /tmp/promo-lint-bad.$$)
nbare=$({ python3 scripts/promo-lint.py evals/fixtures/promo-doc-bad.md 2>&1 || true; } | sed -n 's/^promo-lint: \([0-9]*\) failure.*/\1/p')
[ "${nfail:-0}" -gt "${nbare:-0}" ] || { say promo-lint "FAIL: the red stage files (impact-data, dates) add no failure, marker-propagation or ordering-stamped stopped reading them"; fail=1; }
# every failing rule of the narrative shape and of the stage files, by id
for r in required-section story-shape story-title story-once story-parts no-see-pointer quote-form no-trait-words \
         why-now-shape why-now-opener why-now-rollup no-provider-talk no-provider-names no-process-leak date-format \
         rntp-area-shape empty-heading one-cr-once marker-propagation ordering-stamped dates-printed-match-csv; do
  grep -q "^$r " /tmp/promo-lint-bad.$$ || { say promo-lint "FAIL: $r did not fire on the red fixture"; fail=1; }
done
# every warning rule, by id
for r in pointer-sentence candidate-subject-share date-density percent-has-pair no-activity-counts story-length \
         section-length principles-line dates-csv-coverage criteria-one-line; do
  grep -q "^warning $r " /tmp/promo-lint-bad.$$ || { say promo-lint "FAIL: $r did not warn on the red fixture"; fail=1; }
done
# the cases inside one rule that a single id would hide
while IFS='|' read -r rule needle what; do
  grep "^$rule " /tmp/promo-lint-bad.$$ | grep -qF -- "$needle" || { say promo-lint "FAIL: $rule did not fire on $what in the red fixture"; fail=1; }
done <<'CASES'
required-section|Promotion information|a promotion information section with no table
required-section|Work history|a missing Work history
story-title|(primary)|a title with (primary)
story-title|**Headline**|a Headline line
story-title|Q4 2025|a quarter lead
story-title|**Situation**|a printed Situation label
story-title|Breakwater Credentials: Problem Complexity|a heading in the Project: Criterion form
story-parts|goal|a story with no goal sentence
story-parts|As a result|a story with no result paragraph
quote-form|TO BE COLLECTED|a quote placeholder
quote-form|name and role|a quote with no attribution line
why-now-shape|bullet|a bullet in Why now
why-now-shape|sub-heading|a sub-heading in Why now
why-now-shape|paragraphs|a Why now of six paragraphs
why-now-shape|candidate|a later Why now paragraph that does not name the candidate
why-now-shape|marker|a marker in Why now
no-process-leak|the evidence in this document|the phrase about the evidence in this document
date-format|11/2025|a month and year written with a slash
no-see-pointer|(see Breakwater|a (see ...) pointer
no-see-pointer|(as told under|an (as told ...) pointer
rntp-area-shape|areas|a section with fewer than two areas
rntp-area-shape|I want|an area with no I want sentence
CASES
# markers-final fires only with --final, and a retired rule id never prints again
if grep -q '^markers-final ' /tmp/promo-lint-bad.$$; then say promo-lint "FAIL: markers-final fired without --final"; fail=1; fi
{ python3 scripts/promo-lint.py --final $(stage bad) evals/fixtures/promo-doc-bad.md 2>&1 || true; } | grep -q '^markers-final ' || { say promo-lint "FAIL: markers-final did not fire on the red fixture with --final"; fail=1; }
for r in headline-first story-lead story-paragraphs quote-per-story why-now-one-paragraph rntp-leadins rntp-intro-counts headline-no-identifier reuse-named journey-countable; do
  if grep -qE "^(warning )?$r " /tmp/promo-lint-bad.$$; then say promo-lint "FAIL: the retired rule $r still prints"; fail=1; fi
done
for args in "$(stage good)" "" "--final" "--final $(stage good)"; do
  if ! out=$(python3 scripts/promo-lint.py $args evals/fixtures/promo-doc-good.md 2>&1); then
    say promo-lint "FAIL: evals/fixtures/promo-doc-good.md (args: ${args:-none})"; echo "$out" | sed 's/^/    /'; fail=1
  fi
  echo "$out" | grep -q '^warning ' && { say promo-lint "FAIL: evals/fixtures/promo-doc-good.md carries a warning (args: ${args:-none})"; echo "$out" | grep '^warning ' | sed 's/^/    /'; fail=1; }
done
rm -f /tmp/promo-lint-bad.$$
# the green fixture of the shape enforced until 12/29/2026 (Headline, quarter lead, four paragraphs,
# one-paragraph Why now, five lead-ins per reason), stored as a red sample, must now fail on the shape
old=$(python3 scripts/promo-lint.py evals/fixtures/promo-doc-bad.old-shape.md 2>&1) && { say promo-lint "FAIL: evals/fixtures/promo-doc-bad.old-shape.md passed the lint, the earlier shape is accepted again"; fail=1; }
for r in required-section story-title why-now-rollup rntp-area-shape; do
  echo "$old" | grep -q "^$r " || { say promo-lint "FAIL: $r did not fire on the old-shape fixture"; fail=1; }
done
# the flattened red fixture (no Evidence heading) must be measured per story through the fallback
flat=$(python3 scripts/promo-lint.py evals/fixtures/promo-doc-bad.flat.md 2>&1 || true)
echo "$flat" | head -1 | grep -q '^shape: fallback$' \
  || { say promo-lint "FAIL: evals/fixtures/promo-doc-bad.flat.md did not print 'shape: fallback' first"; fail=1; }
echo "$flat" | grep -qE '^(warning )?story-length ' \
  || { say promo-lint "FAIL: the fallback did not measure the long story in promo-doc-bad.flat.md"; fail=1; }
# the copy check (round 3b) reports the known 8-word run the red fixture shares with the fictional
# feedback file, and nothing for the green fixture, whose provider words sit only in quote lines and
# the Feedback section the check skips by rule
fb=evals/fixtures/promo-doc-copycheck-feedback.md
if python3 scripts/promo-copycheck.py evals/fixtures/promo-doc-bad.md "$fb" >/tmp/promo-copy-bad.$$ 2>&1; then
  say promo-lint "FAIL: promo-copycheck.py found no run between promo-doc-bad.md and $fb"; fail=1
fi
nruns=$(grep -c 'word run:' /tmp/promo-copy-bad.$$ || true); rm -f /tmp/promo-copy-bad.$$
if ! out=$(python3 scripts/promo-copycheck.py evals/fixtures/promo-doc-good.md "$fb" 2>&1); then
  say promo-lint "FAIL: promo-copycheck.py found a run in promo-doc-good.md"; echo "$out" | sed 's/^/    /'; fail=1
fi
[ $fail -eq 0 ] && say promo-lint "ok (red fixture fails with $nbad lines and $nfail failures, $nbare failures without its stage files, every rule of the narrative shape fires by id, green fixture 0 failures and 0 warnings with and without its stage files and with --final, old-shape fixture fails, flattened red fixture linted through the fallback, copy check $nruns run(s) on red and 0 on green)"

# engine ---------------------------------------------------------------------------------------
if out=$(python3 scripts/engine-selftest.py 2>&1); then say engine "ok ($(echo "$out" | wc -l | tr -d ' ') behaviours)"; else say engine "FAIL:"; echo "$out" | sed 's/^/    /'; fail=1; fi

# two-roots ------------------------------------------------------------------------------------
kit=example-two-roots/private; kfail=0
kbad() { say two-roots "FAIL: $1"; kfail=1; fail=1; }
out=$(python3 bin/vstack check --instance "$kit" 2>/dev/null || true)
grep -q '^invariants: PASS$' <<<"$out" || { kbad "example-two-roots breaks the invariants (or vstack check printed no verdict)"; sed 's/^/    /' <<<"$out"; }
grep -q '^workflows: 1$' <<<"$out" || kbad "vstack check does not find the one workflow of the pack"
grep -q '^pack: .*/example-two-roots/pack$' <<<"$out" || kbad "vstack check does not name the pack of example-two-roots/private"
[ "$(grep -c '^  override ' <<<"$out")" = 1 ] && grep -q '^  override context/weekly-note/rules.md$' <<<"$out" || kbad "vstack check does not list the one override of example-two-roots/private"
kd=$(mktemp -d)
if dry=$(python3 bin/vstack render weekly-note --dry-run --harness print --instance "$kit" --skills-dir "$PWD/skills" --run-root "$kd/runs" --cache-root "$kd/cache" --ledger-root "$kd/ledger" 2>/dev/null); then
  grep -q 'Harbor Telemetry' <<<"$dry" || kbad "the dry render does not hold the team value of team.json"
  grep -q 'example-two-roots/private/context/weekly-note/rules.md' <<<"$dry" || kbad "the dry render does not read the private override"
  grep -q 'example-two-roots/pack/workflows/weekly-note.sample.json' <<<"$dry" || kbad "the dry render does not read the sample of the pack"
  grep -q 'example-two-roots/private/people/mira/person.json' <<<"$dry" || kbad "the dry render does not name the person file of the private folder"
  if grep -qF '${' <<<"$dry"; then kbad "the dry render holds a reference as text"; fi
else
  kbad "vstack render weekly-note --dry-run fails on example-two-roots/private"
fi
rm -rf "$kd"
[ $kfail -eq 0 ] && say two-roots "ok (example-two-roots: $(head -1 <<<"$out"), 1 override listed, dry render by id)"

# setup ----------------------------------------------------------------------------------------
sfail=0
sbad() { say setup "FAIL: $1"; sfail=1; fail=1; }
sd=$(mktemp -d)
if sout=$(python3 bin/vstack setup --pack example-two-roots/pack --instance "$sd/private" --answers example-two-roots/answers.json 2>&1); then
  tail -1 <<<"$sout" | grep -q "^next: vstack doctor --instance " || sbad "vstack setup does not end with the next command"
  [ -f "$sd/private/team.json" ] && [ -f "$sd/private/people/mira/person.json" ] || sbad "vstack setup did not write team.json and one folder per report"
  if dout=$(python3 bin/vstack doctor --instance "$sd/private" 2>&1); then
    for id in pack setup-file engine-commit pack-commit team-keys setup-files workflow-keys list-folders invariants overrides home-paths public-remote skills smoke-test team-file-filled; do
      grep -q "^[a-zA-Z]* *$id: " <<<"$dout" || sbad "vstack doctor prints no line with the id $id"
    done
  else
    sbad "vstack doctor exits non-zero on the folder vstack setup made"; sed 's/^/    /' <<<"$dout"
  fi
  python3 -c "import json,sys; p=sys.argv[1]; t=json.load(open(p)); del t['name']; json.dump(t, open(p, 'w'))" "$sd/private/team.json"
  if dout=$(python3 bin/vstack doctor --instance "$sd/private" 2>&1); then
    sbad "vstack doctor exits 0 with a required answer removed"
  else
    grep -q '^FAIL team-keys: team.json has no `name` ' <<<"$dout" || sbad "vstack doctor does not name the removed answer"
  fi
else
  sbad "vstack setup --answers fails on example-two-roots"; sed 's/^/    /' <<<"$sout"
fi
rm -rf "$sd"
[ $sfail -eq 0 ] && say setup "ok (example-two-roots: setup --answers, doctor exits 0, doctor exits 1 and names the removed answer)"

# vault ----------------------------------------------------------------------------------------
if out=$(python3 scripts/vault-selftest.py 2>&1); then say vault "ok ($(echo "$out" | wc -l | tr -d ' ') behaviours)"; else say vault "FAIL:"; echo "$out" | sed 's/^/    /'; fail=1; fi

# adr-index ------------------------------------------------------------------------------------
if out=$(python3 scripts/adr-index.py --selftest 2>&1); then say adr-index "ok ($(echo "$out" | wc -l | tr -d ' ') behaviours, README.md is what the files render)"; else say adr-index "FAIL:"; echo "$out" | sed 's/^/    /'; fail=1; fi

# instance -------------------------------------------------------------------------------------
if [ -n "${VSTACK_INSTANCE:-}" ]; then
  inst=$(cd "$VSTACK_INSTANCE" && pwd -P); here=$(pwd -P)
  case "$inst" in "$here"|"$here"/*) say instance "FAIL: instance $inst is inside this repo"; fail=1;; esac
  if git remote -v | grep -q "$inst"; then say instance "FAIL: instance is a git remote of this repo"; fail=1; fi
  if git -C "$inst" remote -v 2>/dev/null | grep -qiE 'github\.com|gitlab\.com|bitbucket'; then
    say instance "FAIL: instance has a public git remote"; fail=1
  fi
  [ $fail -eq 0 ] && say instance "ok ($inst is outside this repo and has no public remote)"
else
  say instance "skipped (VSTACK_INSTANCE not set)"
fi

# agent-text -----------------------------------------------------------------------------------
if python3 tools/agent_text_inventory.py selftest >/dev/null 2>&1 && out=$(python3 tools/agent_text_inventory.py check 2>&1); then
  say agent-text "ok ($(echo "$out" | tail -1 | sed 's/^agent-text ok (//; s/)$//'))"
else
  say agent-text "FAIL:"; python3 tools/agent_text_inventory.py selftest 2>&1 | tail -3; python3 tools/agent_text_inventory.py check 2>&1 | head -8; fail=1
fi

# infographic ----------------------------------------------------------------------------------
# The drawing program and its checker need Pillow, the one dependency of the one skill that draws.
if ! python3 -c "import PIL" >/dev/null 2>&1; then
  say infographic "skipped (Pillow is not installed: pip install pillow)"
elif out=$(python3 skills/create-infographic/scripts/selftest.py 2>&1); then
  say infographic "ok ($(echo "$out" | tail -1 | sed 's/^selftest: //'))"
else
  say infographic "FAIL:"; echo "$out" | grep -v '^ok' | head -12 | sed 's/^/    /'; fail=1
fi

# social-post ----------------------------------------------------------------------------------
if out=$(python3 skills/write-social-post/scripts/selftest.py 2>&1); then
  say social-post "ok ($(echo "$out" | tail -1 | sed 's/^selftest: //'))"
else
  say social-post "FAIL:"; echo "$out" | grep -v '^ok' | head -12 | sed 's/^/    /'; fail=1
fi
exit $fail
