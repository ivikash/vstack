---
name: create-infographic
description: Turn a topic into one checked infographic image, a 1080 x 1350 PNG made of cards such as flow diagrams of boxes and arrows, numbered steps, one big number or a two-column comparison. Use when the user asks for an infographic, a visual explainer, a one-page picture of patterns or concepts, or a diagram image for a social feed. One shared drawing program places every box, arrow and label from a content file, a checker fails the image on any overlapping arrow, box or text, on low contrast and on a missing footer, and the program redraws up to five times.
disable-model-invocation: false
---

# Create Infographic

Turn a topic into one picture that has been measured, not eyeballed. You write one content file. One
shared drawing program places everything. One shared checker measures the result and fails it on any
finding. You never write a drawing script for a single infographic and you never give a coordinate.

## When to use

- The user asks for an infographic, a visual explainer, or a one-page picture of a set of patterns,
  steps, numbers or comparisons.
- The picture is made of cards. Five card types exist: `flow`, `text`, `steps`, `stat`, `compare`.
- Asking for an infographic also asks for its post text. After the picture is clean, run the
  `write-social-post` skill on the same folder. A request for post text alone goes to that skill.

Words: a picture of boxes and arrows is a **flow diagram**. Do not call it a workflow. In this
repository "workflow" means one recurring document described by one JSON file.

## What ships in this folder

| # | File | What it is |
|---|---|---|
| 1 | `settings.json` | `footer`, `output_root`, `default_palette`, `default_font`. Another user changes this one file |
| 2 | `scripts/draw.py` | the drawing program, with the redraw loop |
| 3 | `scripts/check.py` | the checker, which also validates the content file |
| 4 | `scripts/selftest.py` | proves both programs with one broken sample per rule |
| 5 | `palettes.json` | the four palettes: `signal`, `paper`, `midnight`, `ember` |
| 6 | `fonts/` | the three font pairs (`poppins`, `inter`, `plus-jakarta-sans`), their licence files and `fonts.json` |
| 7 | `content-format.md` | the content file reference, with one example per card type |
| 8 | `fixtures/` | three finished folders that cover the other card types, palettes and font pairs |

Pillow is the only package to install. The check of the text on the image (rule 18) also needs two
files of this repository, `scripts/style-check.py` and `skills/write-social-post/post-rules.json`, so
the skill works from its place in the repository or through a link to it, and not as a copied
folder. The scripts need Pillow 8.2 or later, because they call
`rounded_rectangle`. The selftest was run on Pillow 8.2.0, 9.0.0 and 11.3.0. Both programs stop
with one line when the installed Pillow is older.

## Steps

Run every command from the skill folder, the folder that holds this file. From another place give
the full path, for example `python3 <skill folder>/scripts/draw.py <folder>`.

1. Read `settings.json`. The output folder is `<output_root>/<YYYY-MM-DD>-<slug>/`. Read the date from
   the clock. The slug is the topic in lowercase words joined by hyphens. Create the folder.
2. Plan the page: a title of one or two lines, a subtitle, a one-sentence takeaway, one or two
   sections, and the cards of each section. Two sections are drawn as two columns.
3. Print the outline in the chat: the title, the sections and one line per card. Do not stop for
   approval. A redraw is one command, so a correction after the picture is cheap.
4. Decide whether this topic carries examples. Set `examples` to true only when every card has an
   honest one-sentence example. With `examples` true, every card needs one. With `examples` false, no
   card has one. An example may show the core of its item without showing every step.
5. Pick the palette and the font pair (next two sections).
6. Write `content.json` in the folder. The format and its limits are in
   [content-format.md](content-format.md). Every string follows the house rules (see "The text on
   the image").
7. Write `sources.json` in the folder. With `examples` false it is `{"rows": []}`. With `examples`
   true it holds one row per example (see "Examples and sources").
8. Draw: `python3 scripts/draw.py <folder>`. Add `--gif` only when the user asks for an animation.
9. Check: `python3 scripts/check.py <folder>`. The exit code must be 0.
10. Open `infographic.png` with your image reader and look at every arrow, label and example strip.
    If you see a defect the checker passed, report it as a missing rule. Do not deliver the picture.
11. Report the path of the PNG and the summary line of `check-report.json`
    (for example `0 findings on attempt 2 of 5`).
12. Run `write-social-post` on the same folder unless the user asked for the picture alone.

Nothing is posted anywhere. The user uploads the image.

## Picking a palette

The request can name a palette. When it does not, pick from the topic. `settings.json` names the
default.

| # | Palette | Look | Pick it for |
|---|---|---|---|
| 1 | `signal` (default) | cool white, navy text, blue accent | software, data, engineering, product explainers, anything with no closer fit |
| 2 | `paper` | cream page, black text, green accent | writing, teaching, people and process topics, a printed-page feel |
| 3 | `midnight` | dark navy, light text, amber accent | security, operations, infrastructure, a picture that sits beside dark screenshots |
| 4 | `ember` | warm white, brown text, red-orange accent | warnings, mistakes to avoid, launches, deadlines |

No other colour is allowed. The checker fails a palette that is not one of the four.

## Picking a font pair

`poppins` is the default. The request can name `inter` or `plus-jakarta-sans`. Each pair has a heavy
weight for headings and a medium weight for body text. The font files ship in `fonts/` so every
machine draws the same picture. The checker compares their hashes.

A font draws only the characters it holds. The drawing program reads the character map of the font
file and refuses a content file with a character the chosen pair cannot draw. The message names the
card, the field and the character. No shipped font draws emoji, Chinese, Japanese or Arabic. Greek
and Cyrillic need `inter`. Hindi needs `poppins`. Accented Latin letters work in all three.

## The text on the image

The house rules apply to the text on the image as they do to the posts. The checker runs the
repository's `scripts/style-check.py` with `skills/write-social-post/post-rules.json` over every
string of `content.json`: the title, the subtitle, the takeaway, the section labels and tags, and
every card's title, text, example, box labels, steps, labels and items. A banned word, a semicolon,
an em-dash, a comparison with no number or a sentence over 20 words fails the picture with rule 18.
The value of a stat card is read together with its label as one sentence, so `40%` beside
`fewer incidents` is a comparison with its number.

Each rule 18 line names the string, quotes the words at fault and says what to do, for example
`section 1 card 1 text 'A very robust loop that repeats.': the word 'robust' is on the banned word
list. Remove it, or say the fact it stands for`.

One difference from the post rules: on the image `a/b` with a smaller than b and b up to 10 is read
as a fraction, so `1/2 cup` passes. In a post it is a date without a year. `12/22` fails in both.
The report names the field and quotes the words. Rewrite the string and draw again.

Both files are found through the real path of `scripts/check.py`, so the skill works through a
linked skill home. When either file cannot be found the check fails. It never passes unchecked.

## Examples and sources

An example is correct only when two things hold.

1. It has a row in `sources.json`: `id` (the card's `title`), `claim` (the example, word for word),
   `url` (exactly one http or https link to a page you opened in this run), `quote` (the sentence on
   that page that supports it). An example with no source is rewritten or dropped, and then every
   card still needs one.
2. A reader that did not write the content sets `verdict` to `correct`, `wrong` or `cannot tell`.
   Use a fresh context for that reader. Give it the rows, the pages and the content file, and not
   the writer's reasoning. The reader, never the writer, runs `stamp_read.py` when every verdict is
   set. The read and the stamp come before the draw, because with `examples` true the draw fails
   rule 12 without them. The stamp shows the text has not changed since it was written. It does not
   show who wrote it.

Anything other than `correct` blocks the run. Rewrite the example and have it read again, at most
five reads per example. If it is still not `correct`, stop, fail the run and name the card. Never
drop an example silently and never deliver it with a warning.

A second supporting page gets its own row with its own `id`. Two links or any other words in one
`url` fail rule 12. `sources.json` is shared with `write-social-post`, which adds rows with the ids
`opening` and `closing`. Keep its rows when you rewrite the file.

A verdict vouches for a text. `sources.json` therefore carries a stamp of what the second reader
read: the object `read` with `content_sha256` and `posts_sha256`. The second reader writes it with
`skills/write-social-post/scripts/stamp_read.py <folder>` as the last step of a read in which every
verdict was set. The writer never runs it. With `examples` true the picture checker fails rule 12
when the stamp is missing or is not the digest of `content.json` as it is now, with the words "the
text changed after the second reader read it, it needs a new read". The palette and the font are
not part of the digest, so changing the look needs no new read.

## What a run does

`draw.py` works in this order.

1. It removes what an earlier run left in the folder: `infographic.png`, `infographic.FAILED.png`,
   `infographic.gif`, `masks.png`, `geometry.json` and `check-report.json`. This happens on every
   run, also on one that ends in step 2.
2. It validates `content.json` and `sources.json`. A file that cannot be drawn ends the run with
   exit code 2 and one line per fault that names the place, for example
   `draw: content.json: section 1 card 2 title: holds a newline (U+000A), remove it`.
3. It draws attempt 1 under the working name `infographic.attempt.png`, runs the checker, and on a
   layout finding draws again with the next arrangement. There are five arrangements.
4. A picture that passed is renamed to `infographic.png`. A picture that still has a finding is
   renamed to `infographic.FAILED.png`. No picture carries the name `infographic.png` before it has
   passed. A run that crashes, is interrupted with Ctrl-C or passes the time limit leaves nothing
   but `content.json` and `sources.json`: no picture, no working picture and no report.

A folder with no `content.json` is refused before anything is removed. The footer of
`settings.json` is validated with the content file: a footer the chosen font cannot draw ends the
run with exit code 2 and a line that names `settings.json: footer` and the character.

| # | Arrangement | Text size | Spacing | Back-edge channel |
|---|---|---|---|---|
| 1 | roomy | 100% | 100% | below |
| 2 | tight | 100% | 80% | below |
| 3 | flipped | 95% | 80% | above |
| 4 | small | 90% | 70% | below |
| 5 | floor | 85% | 60% | above |

85% is the floor of the larger text sizes. No text is ever drawn smaller than 14 px, in any
arrangement. The flipped and the floor arrangement also wrap a chain of six or more boxes into one
more row. A page that fails rule 17 goes through all five arrangements before the run gives up.

When the content is small, the arrangement is drawn larger, up to 2 times, until the fullest column
fills the page. A diagram that is too wide for that size is drawn at the largest size that fits its
card. Height that is still spare is spread evenly: one margin above the title, one below the last
card, and two inside each card. The example strip always sits at the bottom of its card.

Exit codes of `draw.py` and `check.py`:

| # | Code | Meaning |
|---|---|---|
| 1 | 0 | clean: `infographic.png` is in the folder and the report says `0 findings on attempt N of 5` |
| 2 | 1 | the picture failed its check. `draw.py` leaves `infographic.FAILED.png`, and `check-report.json` names the rule, the card and the place |
| 3 | 2 | `content.json` or `sources.json` cannot be read, has the wrong shape or cannot be drawn. Nothing was drawn |
| 4 | 3 | the program stopped itself: the time limit passed, or an error inside the program. One line says which. Nothing is delivered |
| 5 | 130 | the run was interrupted (Ctrl-C). One line says so, with no traceback. Nothing is delivered and no working picture is left |

`draw.py` ends within 120 seconds and `check.py` within 30 seconds on any valid content file. The
slowest valid page (two sections of 8 cards, each a flow diagram at the limits) took about 6 seconds
to draw and 1 second to check on the build host.

A finding that no arrangement can fix (a missing example, a wrong verdict, a house rule) stops the
loop at once. When the run fails, change the content, not the program: shorten the
text the report names, split a card, remove a card, or simplify the flow diagram. Then draw again.
Never edit `geometry.json` or `masks.png`, never rename a FAILED picture, and never draw by hand.

## How a flow diagram is laid out

You give `nodes` and `edges`. The program does the rest.

- An edge that would close a loop goes back. Every other edge goes forward.
- Forward edges run left to right in layers. A box sits one layer right of its furthest source.
- Connectors are right-angled. Every arrow end has its own point on its box.
- An edge that goes back runs in its own channel below or above the boxes.
- A forward edge that skips a layer passes below the boxes of that layer.
- A chain (every box feeds the next, with or without returns) that is wider than its card at the
  size of the page wraps into two to four rows, like a snake: the first row runs left to right, the
  second right to left. A return inside one row runs under that row. A return to an earlier row runs
  through the left margin.
- A box label that is too long for its box wraps onto two or three lines before the diagram is
  drawn smaller. A long step, a long entry of a compare card and a long card title wrap as well,
  so one long line never sets the size of the whole page.
- No connector has a step shorter than 10 px between two bends. An end is moved along the side of
  its box until the connector is straight, or until the step is at least 10 px.

Some diagrams cannot be drawn clean, for example two arrows that must cross. The run then fails
with rule 1 and you change the diagram.

## What fits

The limits the content file is held to are in [content-format.md](content-format.md): 8 cards in a
section, 12 boxes and 14 arrows in a flow diagram, 8 steps, 6 items in a panel, 400 characters in a
field. Each sentence below is drawn clean by a case of the selftest, named in brackets.

- A chain of 8, 9, 10 or 12 boxes with a return from the last box to the first, alone on a page
  (`chain-8-with-a-return`, `chain-9-with-a-return`, `chain-10-with-a-return`,
  `chain-12-with-a-return`).
- A chain of 12 boxes with three returns, alone on a page (`chain-12-with-three-returns`), and a
  chain of 12 boxes with none (`chain-12-plain`).
- One box that feeds five boxes that feed one box, alone on a page (`fan-of-five`).
- Two columns of five flow cards each, every card with an example: card titles of up to 20
  characters, descriptions of up to 70, examples of up to 70, box labels of up to 9, and up to five
  boxes and six arrows in a diagram (`ten-flow-cards-two-columns`).
- A compare card with entries of up to 69 characters, a step of 103 characters and a box label of
  30 characters (`long-compare-entries-wrap`, `long-step-and-label-wrap`).

Not every diagram inside the limits can be drawn. A diagram that is not a chain is laid out in
layers from left to right and is not wrapped. One box that feeds six or more boxes, and a diagram
whose arrows must cross, fail rule 1. So do two returns of a wrapped chain that interleave, where
each one lands inside the reach of the other (box 3 back to box 1 and box 8 back to box 2). In one
row such a pair is drawn clean, one return above the boxes and one below
(`interleaving-returns-in-one-row`). The report names the card and the place, and you simplify the
diagram. A page needs enough content: one short text card alone on a page fails rule 17.

## Reading the check report

`check-report.json` in the folder:

| # | Field | Meaning |
|---|---|---|
| 1 | `result` | `pass` or `fail` |
| 2 | `summary` | for example `0 findings on attempt 2 of 5` |
| 3 | `attempt`, `variant`, `zoom`, `earlier_attempts` | which arrangement this picture is, how much larger it was drawn, and what the earlier attempts failed on |
| 4 | `picture` | `infographic.png`, or `infographic.FAILED.png` after a failed run |
| 5 | `empty_share` | the share of the page that rule 17 counts as empty |
| 6 | `findings` | one entry per finding: `rule`, `name`, `method`, `where` (the card), `detail` (the elements), `at` (the place in pixels: left, top, right, bottom) |
| 7 | `input_errors` | the faults of `content.json` and `sources.json` that give exit code 2 |
| 8 | `tests` | how many measurements each rule and method made |
| 9 | `clearances_px`, `tolerances`, `limits` | the numbers in force |

`method` says who found it: `geometry` (arithmetic on `geometry.json`), `pixels` (the masks in
`masks.png` and the picture), `content` (the content and sources files), `style` (the house rules),
`colours` (contrast), `files` (the folder).

## The rules

Any finding fails the picture. Rules 1 to 7, 15 and 16 are measured twice, from the geometry and
from the pixels. The two methods share the report, the clearance table, the place label and the
clock. They share no measuring code, and the selftest fails if they start to.

The pixel method does not trust the masks alone. It rebuilds the picture from the masks and compares
it with `infographic.png`, pixel by pixel. Paint that is in no mask fails rule 14, and paint that
lies in a box or on a text also fails rule 2 or rule 3. So a picture edited after it was drawn fails
even when `geometry.json` and `masks.png` are clean. A picture with any pixel that is not fully
opaque fails rule 14 too.

| # | Rule |
|---|---|
| 1 | An arrow crosses or touches another arrow, two arrows share a point on a box, or an arrow end is not on its box |
| 2 | An arrow runs through a box it does not start or end at, runs into its own box, or leaves its card |
| 3 | An arrow runs through text |
| 4 | Text spills out of its box or card |
| 5 | Two boxes or two cards touch or overlap, a box crosses the edge of its card, or a card touches a section header |
| 6 | Anything runs into the footer band or off the canvas |
| 7 | The footer text is missing, differs from `settings.json`, or is covered |
| 8 | A text and background pair is below the contrast minimum: 4.5:1 for small text, 3:1 for large text (24 px and up, or bold 19 px and up) and for arrows |
| 9 | The palette is not one of the four, the font pair is not one of the three, or a font file is not the shipped one |
| 10 | The image is not 1080 x 1350 |
| 11 | A card type is not one of the five, or the example strips do not match the `examples` switch |
| 12 | With `examples` true, an example has no row in `sources.json`, its verdict is not `correct`, its `url` is not exactly one http or https link, or the read stamp of `sources.json` is missing or is not the digest of `content.json` as it is now |
| 13 | A file of the output folder is missing, unreadable or does not hold the expected object |
| 14 | The picture, the masks, the geometry and the content file do not describe the same drawing |
| 15 | A text block overlaps another text block or a box it does not belong to |
| 16 | A connector has a step shorter than 10 px between two bends |
| 17 | More than 50% of the page above the footer band is further than 60 px from any text, box or arrow |
| 18 | A string on the image breaks a house rule |
| 19 | The content file is over a limit, or it or the footer of `settings.json` holds a control character or a character the font cannot draw |
| 20 | A text is smaller than 14 px |

Minimum clearances, in pixels of the finished picture: 4 between two arrows, 4 between an arrow and
another box, 3 between an arrow and text, 4 between two boxes, 4 between two cards, 1 between text and
the border of its box, 1 between two text blocks. The pixel method tests one pixel less, because a
mask edge is rounded to whole pixels.

The minimum text size is 14 px. The geometry method reads the size of every text. The pixel method
draws the same text at 14 px in the shipped font and fails a mask whose ink is narrower or lower.
14 px is the floor the fix brief set, and the reference page of ten cards in two columns holds no
larger example text: its example strips are drawn at exactly 14 px.

A finding is measured against these tolerances. None of them lets a visible overlap pass. The
measuring code also has fixed working sizes that are not tolerances of a rule: a box mask is shrunk
by 3 px and a card mask by 4 px before "inside" is tested, a straight run of an arrow counts from
12 columns, a step is looked for between 2 px and the minimum, and the empty share is counted on
cells of 10 px. They are in `scripts/check.py`.

| # | Tolerance | Value | What it allows |
|---|---|---|---|
| 1 | `arrow_end_on_edge_px` | 0.7 | rule 1, geometry: an arrow end may sit this far from the edge of its box |
| 2 | `arrow_reaches_box_px` | 2 | rule 1, pixels: the mask of an arrow may end this far from the mask of its box |
| 3 | `step_pixel_slack_px` | 1 | rule 16, pixels: a step is tested one pixel under the 10 px minimum |
| 4 | `geometry_vs_mask_px` | 2 | rule 14: the place of an element in `geometry.json` against the place of its mask |
| 5 | `picture_vs_masks_levels` | 16 | rule 14: no pixel of the picture may differ from the picture rebuilt from the masks by more than this, per channel, of 255. Pixels where the edges of two elements meet are not compared |
| 6 | `ink_colour_levels` | 24 | rule 8: the colour of text or an arrow in the picture against `geometry.json`, per channel |
| 7 | `ground_colour_levels` | 6 | rule 8: the colour behind text in the picture against `geometry.json`, per channel |
| 8 | `footer_shape_match` | 0.9 | rule 7: the share of the footer's pixels that must match the text of `settings.json` |
| 9 | `gif_last_frame_levels` | 8 | rule 14: the mean colour difference between the last GIF frame and the picture, because a GIF holds 256 colours |
| 10 | `picture_flat_levels` | 3 | rule 14: a pixel that differs by more than this counts towards an area. A faint band painted on a card is caught here |
| 11 | `picture_flat_pixels` | 12 | rule 14: the largest area, in pixels, that may differ by more than `picture_flat_levels` |
| 12 | `text_size_slack_px` | 1.5 | rule 20, pixels: the ink of a text may be this much narrower or lower than the same text drawn at 14 px |

## The output folder

| # | File | Written by |
|---|---|---|
| 1 | `content.json` | you |
| 2 | `sources.json` | you, and `write-social-post` adds its rows |
| 3 | `infographic.png` | `draw.py`, only after the check is clean |
| 4 | `geometry.json` | `draw.py`: every box, text block and arrow path it placed |
| 5 | `masks.png` | `draw.py`: the colour layers of every element, read by the pixel method |
| 6 | `check-report.json` | `check.py` |
| 7 | `infographic.gif` | `draw.py --gif`: reveals the cards one at a time. The checker compares its last frame with the PNG |
| 8 | `linkedin.txt`, `x.txt`, `post-report.json` | `write-social-post` |

`infographic.attempt.png` is the working name of a picture that is being checked. It is in the
folder only while `draw.py` runs, or after the process was killed.

## Proving the checker

`python3 scripts/selftest.py` draws one deliberately broken sample per rule and per sub-check, and
fails if the checker passes any of them. It also feeds both programs content they must refuse, stops
a run halfway, edits a finished picture, changes the footer setting, and checks the fixtures. Run it
after any change to `draw.py` or `check.py`.
