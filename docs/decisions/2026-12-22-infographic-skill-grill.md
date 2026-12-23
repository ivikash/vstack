# Decision log: infographic skill grill, 2026-12-22

Every decision from the interview that shapes the `create-infographic` skill, as a code artifact.
One row per decision. "Enforced by" names the check that fails when the decision is broken, or
"instruction only" when nothing fails yet. A row whose status is "decided, not built" has no code
behind it yet, and its enforcer is the one the build must deliver.

## Round 1, settled 12/22/2026

| # | Decision | Why (one line) | Enforced by | Status |
|---|---|---|---|---|
| D1 | The picture of boxes and arrows is a **flow diagram**. "Workflow" keeps its vstack meaning (one recurring document as one JSON file). The skill is named `create-infographic` | one word per thing, and the README already owns "workflow" | `scripts/check.sh frontmatter` for the skill name, the skill text for the term | decided, not built |
| D2 | One infographic is one content file (title, sections, cards, and for a flow diagram its boxes and arrows). One shared drawing program places everything and one shared checker measures it. The agent never writes a new drawing script per infographic | a check that runs every time needs one program that knows where every line and box sits | the checker reads the geometry the drawing program writes, and refuses an image with no geometry file | decided, not built |
| D3 | The overlap check fails the image on any of six things: an arrow crosses an arrow, an arrow runs through a box it does not start or end at, an arrow runs through text, text spills out of its box or card, two boxes or two cards touch, anything runs into the footer or off the edge. No tolerance. The check is computed from the geometry and confirmed on the rendered pixels | "lines must not overlap" has to be a count of zero, never a judgement | the checker, with one failing sample image per rule | decided, not built |
| D4 | The default output is one PNG at 1080 x 1350 (4:5 portrait). An animated GIF is made only on request. Other sizes are later presets | 4:5 portrait is the feed size the 2026 size guides name for the two target networks | the checker reads the image size | decided, not built |
| D5 | Colours come from a small set of named palettes, never one fixed look and never free choice. The cream, green and ink look of the first example is the default. The checker measures contrast on every text and background pair and fails the image below the accessibility minimum. The skill picks a palette per topic, and the caller can name one | the colour studies read name no single winning colour, so the rule is what they do support: contrast, one accent, few colours | the checker (contrast per pair, palette is one of the named set) | decided, not built |
| D6 | The footer text is a setting in one file and its shipped default is the repository owner's name. The checker fails an image whose footer is missing, changed or covered | the owner's images always carry the name, and another user changes one line | the checker | decided, not built |
| D7 | The skill does not stop for approval before drawing. It prints the outline in the chat and draws | a redraw is one command, so a correction after the picture is cheap | instruction only | decided, not built |
| D8 | The skill is a folder in `skills/` that carries its own drawing program and checker. Pillow is its one dependency. No workflow file, because an infographic is made on request and not on a schedule | the existing skill links carry the folder to every harness | `scripts/check.sh` gains a group that runs the checker's own self-test | decided, not built |
| D9 | The same run also writes a LinkedIn post and an X post for the infographic. The LinkedIn post raises curiosity in its first three lines and those lines carry the key takeaway. The next lines tell the reader the content is practical and that every item comes with an example. The LinkedIn post uses Unicode formatting. After writing, the run validates that every example is correct and that the post follows the house rules | the image is published with text, and an example that is wrong costs more than no example | the shape of each check is a Round 2 question | decided, shape settled in D13 to D17 |

## Round 2, settled 12/22/2026

| # | Decision | Why (one line) | Enforced by | Status |
|---|---|---|---|---|
| D10 | Four palettes ship: Paper (default), Midnight, Signal, Ember. Paper keeps the cream and ink of the first example and darkens its green to `#2F8A60`, because the example's green measured 2.89:1 on the cream and large text needs 3:1. One font pair for every palette: Poppins Bold for headings, Poppins Medium for body. The font files ship inside the skill folder | every machine draws the same picture, and the default passes its own contrast check | the checker (palette is one of the four, contrast per pair, the font files are the shipped ones) | decided, not built |
| D11 | Five card types in the first version: flow diagram, plain text, numbered steps, one big number, two-column comparison. Every card carries one "Example:" strip of one line. A card with no example fails unless the content file switches examples off for that infographic | the reader is promised a practical example per item, so a missing one is a defect | the checker (card type is one of the five, example present per card) | decided, not built |
| D12 | When the overlap check fails, the drawing program redraws with another arrangement, at most 5 attempts. If attempt 5 fails, no finished image is delivered: the picture is saved with FAILED in its name and the report names the rule and the place | a failing image reported as done is the mistake the loop exists to stop | the drawing program's exit code and the file name, proven by a content file that cannot be drawn clean | decided, not built |
| D13 | LinkedIn post order: line 1 raises a question, line 2 gives the key takeaway, line 3 says the content is practical and every item has an example, then one short block per item (name, what it is, its example), then one closing question and at most 3 hashtags. The first three lines total at most 140 characters. The post is at most 2,200 characters | the mobile feed cuts a post at about 140 characters, so the question and the takeaway must sit above the cut | the post checker counts lines, characters and hashtags | decided, not built |
| D14 | Unicode bold is used on item names only, never in the first three lines and never in the takeaway. Plain symbols carry structure. A post where more than 10% of the characters are styled fails | screen readers and search do not read the styled letters, so the key message stays in plain letters | the post checker counts styled characters and their positions | decided, not built |
| D15 | The X post is one plain-text post of at most 280 weighted characters (a link counts 23, an emoji 2) with the image attached. No thread unless asked. No Unicode bold | one post fits a standard account, and the weighted count is the one the network applies | the post checker computes the weighted count | decided, not built |
| D16 | An example is correct when two things hold. First, it has a row in a sources file: the example, a link the run opened, and the sentence in that source that supports it. An example with no source is rewritten or dropped. Second, a reader that did not write the content marks it correct, wrong or cannot tell, and anything other than correct blocks the run. The image and both posts take their examples from the one content file | the author's own reading is not evidence, and two copies of an example drift | the checker (every example has a sources row, every row has a verdict of correct, post examples equal the content file's) | decided, not built |
| D17 | The house rules apply unchanged to the LinkedIn post, the X post and the text on the image, with one change: a sentence in a post is at most 20 words. The banned-word list stays. The check runs at least two and at most five passes with `scripts/style-check.py` | one voice in every artifact, enforced by the checker that already exists | `scripts/style-check.py` with a post profile, `scripts/check.sh loop` extended to the new writer skill | decided, not built |
| D18 | Two skills behind one request. `create-infographic` draws and checks the picture. `write-social-post` writes and checks the LinkedIn and X text and also works alone. Asking for an infographic runs both | a post with no picture is a likely request, and the routing eval keeps the two descriptions apart | `scripts/check.sh frontmatter` and `triggers` with cases for both skills | decided, not built |
| D19 | Each infographic gets one folder under a configured output root, holding the content file, the PNG, the check report, the LinkedIn text, the X text and the sources file. Nothing is posted: the owner copies the text and uploads the image | publishing is a human action, and one folder is what a reviewer opens | the checker lists the folder and fails on a missing file | decided, not built |
| D20 | Each of the six overlap rules, the footer rule and the contrast rule has one deliberately broken sample image, and the repository check fails if the checker passes any of them | a rule with no failing sample is a wish | `scripts/check.sh` group for the infographic checker | decided, not built |
| D21 | The skill picks the palette from the topic, and the request can name one | the caller keeps the last word without having to choose every time | instruction only | decided, not built |

## Round 3, settled 12/22/2026

The owner saw the palette and font samples and a full sample of both posts, then answered.

| # | Decision | Why (one line) | Enforced by | Status |
|---|---|---|---|---|
| D22 | Amends D10. Signal is the default palette. Paper, Midnight and Ember stay as named palettes. Three font pairs ship: Poppins, Inter and Plus Jakarta Sans. Space Grotesk does not ship. Poppins is the default pair until the owner names another, and the request can name any of the three | the owner picked these from rendered samples | the checker (palette is one of the four, font pair is one of the three, the defaults are read from the settings file) | decided, not built |
| D23 | Amends D11. The "Example:" strip is optional and is decided per topic. The content file says whether the infographic carries examples. When it does, every card carries one and a card without one fails. When it does not, no card carries one and the LinkedIn post drops the promise of an example per item | some topics have no honest example per item, and a half-filled set reads as a defect | the checker (examples on: one per card, examples off: none), the post checker reads the same switch | decided, not built |
| D24 | The first three lines of the LinkedIn post and the X post's opening are held to the same rule as an example: a sources row with a link the run opened and the supporting sentence, and a verdict of correct from a reader that did not write them | the opening is the most-read part of the post, and the first sample's opening claim had no source | the post checker (a sources row for the opening and for the closing rule, each with a verdict of correct) | decided, not built |
| D25 | An example or an opening that is still not correct after the fifth read fails the run and names the item. The run never drops the example silently and never publishes it with a warning | the same rule as a picture that cannot be drawn clean (D12) | the checker's exit code, proven by a sources file that holds a verdict of wrong | decided, not built |
| D26 | An example may illustrate the core of its pattern without showing every step of the description | the reader passed such an example with a note, and a stricter rule would remove honest examples | instruction only | decided, not built |

## Build, 12/22/2026

Both skills are built. Every row above that reads "decided, not built" is built as of this section, with
the enforcer below. The rows of the tables above are left as written, so the log stays a record of what was
decided and when.

| # | Decisions | Enforced by | Proof |
|---|---|---|---|
| 1 | D1, D2, D8 | `skills/create-infographic/` holds the skill text, `scripts/draw.py`, `scripts/check.py` and `scripts/selftest.py`. `scripts/check.sh frontmatter` and `triggers` cover the name and the routing | `scripts/check.sh` group `infographic` |
| 2 | D3, D12, D20 | checker rules 1 to 7 and 15, each tested from the geometry and from the pixel masks, with one broken sample per rule drawn at selftest time. A tampered geometry file fails by pixels. A content file that cannot be drawn clean ends as `infographic.FAILED.png` after attempt 5 of 5 with exit code 1 | selftest: 41 cases, 0 failed |
| 3 | D4, D5, D6, D10, D22 | checker rules 7 to 10 and `settings.json` (footer, output root, default palette `signal`, default font `poppins`), `palettes.json` (four palettes), `fonts/` (three pairs with their licence texts) | selftest fixtures in three palettes and three fonts |
| 4 | D11, D23 | checker rule 11: five card types, examples all on or all off | selftest |
| 5 | D13, D14, D15 | `skills/write-social-post/scripts/check_post.py` rules 1 to 7 | `scripts/check.sh` group `social-post`: 40 broken samples, 3 green fixtures |
| 6 | D16, D24, D25 | picture checker rule 12 and post checker rules 9, 10 and 11: a source row with one link, a quote and a verdict of correct for every example, for the opening and for the closing rule | both selftests |
| 7 | D17 | post checker rule 8 runs `scripts/style-check.py` with `post-rules.json` (20 words, the banned words and the trait words of the house rules), and `scripts/check.sh loop` lists `write-social-post` | `scripts/check.sh` group `loop`: 7 writer skills |
| 8 | D18, D19 | two skill folders, one output folder that both checkers read | end-to-end run on one folder: picture 0 findings on attempt 2 of 5, posts 0 findings in 11 rules |
| 9 | D7, D21, D26 | instruction only, in the two skill texts | none |

Found during the build, each one open until the owner rules or a check exists:

| # | Finding | State |
|---|---|---|
| 1 | D11 says the example strip is one line. Six of the ten examples of the first infographic do not fit on one line at a readable size, so the strip wraps to two lines | open, owner's ruling |
| 2 | D13 says line 1 of the LinkedIn post raises a question. A reference the owner shared says a question opener costs reach and puts the question at the close | open, owner's ruling |
| 3 | The two builders read the shared sources file differently: one wrote two links in one `url` field, the other requires one link per row. The end-to-end run failed on it. The data now holds one link per row | open, the picture checker does not yet refuse a `url` that is not one link |
| 4 | With examples off, ten bold titles are more than 10% of a short post, so the bold limit and the one-block-per-card rule pull against each other | open, the skill text tells the writer to add plain lines |
| 5 | The checks ran on one host (Python 3.9, Pillow 11.3). Another font engine can move a text edge by a pixel (TO BE CONFIRMED) | open |

## Fix round after the independent reads, 12/22/2026

Three readers that did not build the skills ran on the first commit: a fact reader (14 of 14 source rows
correct), a reviewer (one must-fix, eight should-fix) and a tester (no overlap passed the checker in any
picture, three other defects passed as clean, five inputs crashed or misbehaved). Each finding below now
has code that fails and a selftest case.

| # | Class of mistake | Rule | Enforced by |
|---|---|---|---|
| 1 | An example reworded after its fact check kept the old verdict of correct and passed | A sources row vouches only for the text as it reads now. A row whose claim is not the card's example, or the card's text for a description row, fails and asks for a new read | post checker rule 10, selftest "an example reworded after the read keeps a verdict of correct" |
| 2 | Emoji and scripts the font cannot draw came out as empty boxes and passed | A character the chosen font cannot draw is a content error before drawing, naming the card, the field and the character | `draw.py` validation from the font's real coverage, selftest |
| 3 | A run that crashed or was killed left a picture that never passed named `infographic.png` | A picture gets that name only after it passes. Every run first removes the earlier picture, masks, geometry and report | `draw.py`, selftest |
| 4 | A diagram of 14 boxes and 91 arrows ran for minutes | A flow diagram holds at most 12 boxes and 14 arrows, checked at validation, and both programs end within a stated time (exit code 3) | `draw.py` and `check.py`, selftest |
| 5 | A wrong-shaped content or sources file ended in a traceback with the exit code of a failed picture | Exit code 2 and one line naming the place for any content error, exit code 1 only for a picture that failed its check. A control character in a text field is a content error | both programs, selftest |
| 6 | Arrows with a 3 to 4 pixel step read as broken lines | No connector has a run between bends under the stated minimum | checker rule 16, by geometry and by pixels |
| 7 | Text wrapped short of its card, the example strip floated mid-card, a one-card page was 60% empty | Text wraps to the card width, the strip sits at the card bottom, the page is scaled to its content, and the empty share of the page has a limit | `draw.py` layout, checker rule 17 |
| 8 | The pixel method measured the masks the drawing program wrote, not the delivered picture | The pixel method measures `infographic.png` itself, and a picture edited after drawing fails with clean masks and geometry | `check.py`, selftest |
| 9 | The house rules did not reach the titles, subtitle and card text on the image (D17) | Every string of the content file goes through `scripts/style-check.py` with the post rules | checker rule 18 |
| 10 | Changing the footer in the settings file broke the repository check | The stored samples are checked against the footer they were drawn with | selftest "a changed footer keeps the selftest green" |
| 11 | The selftest did not prove the 4.5:1 minimum for small text | A small-text sample between 3:1 and 4.5:1 fails, and the same colours at large size pass | selftest |
| 12 | The company-term scan skipped the new script folders | The scan reads `skills/*/scripts/*.py` | `scripts/check.sh no-org` |
| 13 | Two links in one `url` field passed the picture checker and failed the post checker | A sources `url` is exactly one link, in both checkers | checker rule 12, post checker rules 9 and 10 |

Row 8 above says more than the code does: the pixel method ties the delivered picture to the masks and
fails any pixel that differs, so an edit to the picture fails, and the overlap tests themselves read the masks.

## Fix round 3 after the second independent reads, 12/22/2026

A second reviewer and a second tester ran on the fix round. The reviewer found 18 of 21 earlier items closed
and one new must-fix. The tester ran 38 cases: no overlap passed the checker, four other defects passed as
clean, one input crashed and three honest inputs were refused.

| # | Class of mistake | Rule | Enforced by |
|---|---|---|---|
| 1 | The footer of the settings file was drawn with no check that the font can draw it | The footer is validated against the font's coverage like every other drawn string | `draw.py` validation, selftest with a footer in another script |
| 2 | A card text reworded after the fact read kept its verdict when no row quoted it | `sources.json` carries a stamp of what the second reader read: a digest of the content file and one of the posts, written by `skills/write-social-post/scripts/stamp_read.py`. Any later change to the text fails until a new read | picture checker rule 12, post checker rules 9 to 11 |
| 3 | Two links in one `url` field passed when no space separated them, and a link with a capital scheme was refused | One definition of "one link" in both checkers | picture checker rule 12, post checker `is_one_link` |
| 4 | The empty-page rule refused a chain of 9 to 12 boxes alone on a page | A chain wider than its card wraps into rows, and the redraw loop tries its other arrangements first | `draw.py` layout, selftest chains of 9, 10 and 12 boxes |
| 5 | Text of 13 px passed, and one long line set the size of the whole page | No drawn text is under 14 px at 1080 wide, and long entries wrap | checker rule 20, by geometry and by pixels |
| 6 | A faint band painted on the picture passed | Inside flat fills the picture is compared with the expected fill colour | checker rule 14 |
| 7 | Ctrl-C ended in a traceback | An interrupt ends cleanly with its own exit code and leaves no working picture | `draw.py`, selftest |
| 8 | A fraction on the image read as a date without a year | `a/b` with a below b and b up to 10 is a fraction on the image | checker rule 18, stated in the skill text as a difference from the post rules |

Known limits after round 3, stated in the skill text: one box feeding six or more boxes, and two return
arrows of a wrapped chain that interleave, end as FAILED and never as a picture with crossing arrows. The
pixel side of the text-size rule has 1.5 px of slack. No shipped font draws emoji, Chinese, Japanese or
Arabic. Against D8: Pillow is no longer the only dependency of the picture skill, because rule 18 needs
the repository's `scripts/style-check.py` and the sister skill's `post-rules.json`.

## Third independent reads, 12/22/2026

A third reviewer returned VERDICT: PASS by reading (no must-fix, four should-fix, ten notes). A third tester
ran 40 cases: 35 ok, no overlap passed the checker, no crash. Three of the four should-fix findings were
sentences in the two skill texts and are corrected (the empty-page rule does go through every arrangement,
the stamp shows the text is unchanged and not who wrote it, the read and the stamp come before the draw).

Open after three rounds, none of them a picture with overlapping lines:

| # | Finding | Kind |
|---|---|---|
| 1 | A long section label or a long stat row still sets the size of the whole page, so a page with 15 px text and a third of it empty passes | layout quality |
| 2 | Wrapped entries of a compare card have no marker and read as one run of lines | layout quality |
| 3 | A section label and tag that are both long are drawn over each other and the run ends as FAILED. A long stat value with a long label is refused in two columns. No stated limit covers either | refuses honest content |
| 4 | Two links in one `url` still pass in three shapes (after a `?`, after `/web/`, a second link with no scheme), and `https://.` passes as a link | sources rule |
| 5 | Two returns that end on the left side of one box cross when listed nearer source first, and the run ends as FAILED | routing limit |
| 6 | The fraction rule lets a date written `1/2` pass on the image | owner's ruling |
| 7 | The two digest implementations are not pinned to one shared object in the selftests | test gap |
| 8 | The stamp can be written by the writer. Only the skill text forbids it | instruction only |

Still open: the owner's rulings on D11 (the example strip wraps to two lines) and D13 (a
question as line 1), a source for the subtitle of a picture, proof on a second host, and three points that
stay instruction only (the reader is a second reader, the count of passes, a claim copied forward by hand).

## Owner ruling on the second infographic, 12/23/2026

| # | Decision | Why | Enforcer | Status |
|---|---|---|---|---|
| D27 | The content file takes an optional `numbers` field. `false` leaves the card numbers 01, 02 and so on off the picture. The default stays `true`, so every earlier folder draws as before | the owner read a page of Why, What, How and practice cards and ruled the numbers add nothing there | `draw.py` draws no number, `check.py` rule 14 expects none and rule 13 refuses a value that is not true or false, selftest cases `numbers-false-draws-no-card-number` and `numbers-not-boolean` | built |
