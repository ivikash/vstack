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
| 3 | `scripts/check.py` | the checker |
| 4 | `scripts/selftest.py` | proves the checker with one broken sample per rule |
| 5 | `palettes.json` | the four palettes: `signal`, `paper`, `midnight`, `ember` |
| 6 | `fonts/` | the three font pairs (`poppins`, `inter`, `plus-jakarta-sans`), their licence files and `fonts.json` |
| 7 | `content-format.md` | the content file reference, with one example per card type |
| 8 | `fixtures/` | three finished folders that cover the other card types, palettes and font pairs |

Pillow is the only dependency.

## Steps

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
6. Write `content.json` in the folder. The format is in [content-format.md](content-format.md).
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
| 1 | `signal` (default) | cool white, navy text, blue accent | software, data, engineering, product explainers, anything with no stronger fit |
| 2 | `paper` | cream page, black text, green accent | writing, teaching, people and process topics, a printed-page feel |
| 3 | `midnight` | dark navy, light text, amber accent | security, operations, infrastructure, a picture that sits beside dark screenshots |
| 4 | `ember` | warm white, brown text, red-orange accent | warnings, mistakes to avoid, launches, deadlines |

No other colour is allowed. The checker fails a palette that is not one of the four.

## Picking a font pair

`poppins` is the default. The request can name `inter` or `plus-jakarta-sans`. Each pair has a heavy
weight for headings and a medium weight for body text. The font files ship in `fonts/` so every
machine draws the same picture. The checker compares their hashes.

## Examples and sources

An example is correct only when two things hold.

1. It has a row in `sources.json`: `id` (the card's `title`), `claim` (the example, word for word),
   `url` (a page you opened in this run), `quote` (the sentence on that page that supports it).
   An example with no source is rewritten or dropped, and then every card still needs one.
2. A reader that did not write the content sets `verdict` to `correct`, `wrong` or `cannot tell`.
   Use a fresh context for that reader. Give it the row and the page, nothing else.

Anything other than `correct` blocks the run. Rewrite the example and have it read again, at most
five reads per example. If it is still not `correct`, stop, fail the run and name the card. Never
drop an example silently and never deliver it with a warning.

`sources.json` is shared with `write-social-post`, which adds rows with the ids `opening` and
`closing`. Keep its rows when you rewrite the file.

## The redraw loop

`draw.py` draws, runs the checker and, when a layout rule fails, draws again with the next
arrangement. There are five arrangements and so at most five attempts.

| # | Arrangement | Text size | Spacing | Back-edge channel |
|---|---|---|---|---|
| 1 | roomy | 100% | 100% | below |
| 2 | tight | 100% | 80% | below |
| 3 | flipped | 95% | 80% | above |
| 4 | small | 90% | 70% | below |
| 5 | floor | 85% | 60% | above |

85% is the floor. The card number and the footer never shrink.

- Clean on attempt N: `infographic.png` is in the folder and the report says
  `0 findings on attempt N of 5`.
- Still failing after attempt 5: the picture is saved as `infographic.FAILED.png`, no
  `infographic.png` is left in the folder, the exit code is 1, and `check-report.json` names the rule,
  the card and the place. Do not rename the file and do not deliver it.
- A finding that no arrangement can fix (a missing example, a wrong verdict, an unknown palette)
  stops the loop at once with the same result.

When the run fails, change the content, not the program: shorten the text the report names, split a
card, remove a card, or simplify the flow diagram. Then draw again. Never edit `geometry.json` or
`masks.png`, and never draw by hand.

## How a flow diagram is laid out

You give `nodes` and `edges`. The program does the rest.

- An edge that would close a loop goes back. Every other edge goes forward.
- Forward edges run left to right in layers. A box sits one layer right of its furthest source.
- Connectors are right-angled. Every arrow end has its own point on its box.
- An edge that goes back runs in its own channel below or above the boxes.
- A forward edge that skips a layer passes below the boxes of that layer.

Some diagrams cannot be drawn clean, for example two arrows that must cross. The run then fails
with rule 1 and you change the diagram.

## What fits

The proof run (two columns, five flow cards each, examples on) came out clean on attempt 2 with:

- card titles of up to 20 characters
- descriptions of up to 70 characters, on one or two lines
- examples of up to 70 characters. The strip holds one sentence. It is drawn on one line when it
  fits and wraps to a second line when it does not
- box labels of up to 9 characters, and up to five boxes and six arrows in a diagram

Stay near these lengths on a two-column page. A one-column page has twice the width per card.

## Reading the check report

`check-report.json` in the folder:

| # | Field | Meaning |
|---|---|---|
| 1 | `result` | `pass` or `fail` |
| 2 | `summary` | for example `0 findings on attempt 2 of 5` |
| 3 | `attempt`, `variant`, `earlier_attempts` | which arrangement this picture is, and what the earlier ones failed on |
| 4 | `picture` | `infographic.png`, or `infographic.FAILED.png` after a failed run |
| 5 | `findings` | one entry per finding: `rule`, `name`, `method`, `where` (the card), `detail` (the elements), `at` (the place in pixels: left, top, right, bottom) |
| 6 | `tests` | how many measurements each rule and method made |
| 7 | `clearances_px` | the minimum distances in force |

`method` says who found it: `geometry` (arithmetic on `geometry.json`), `pixels` (the masks in
`masks.png`), `content` (the content and sources files), `colours` (contrast), `files` (the folder).

## The rules

Any finding fails the picture. Rules 1 to 7 and 15 are measured twice, from the geometry and from the
pixels, by code that shares nothing.

| # | Rule |
|---|---|
| 1 | An arrow crosses or touches another arrow, or two arrows share a point on a box |
| 2 | An arrow runs through a box it does not start or end at |
| 3 | An arrow runs through text |
| 4 | Text spills out of its box or card |
| 5 | Two boxes or two cards touch or overlap |
| 6 | Anything runs into the footer band or off the canvas |
| 7 | The footer text is missing, differs from `settings.json`, or is covered |
| 8 | A text and background pair is below the contrast minimum: 4.5:1 for small text, 3:1 for large text (24 px and up, or bold 19 px and up) and for arrows |
| 9 | The palette is not one of the four, the font pair is not one of the three, or a font file is not the shipped one |
| 10 | The image is not 1080 x 1350 |
| 11 | A card type is not one of the five, or the example strips do not match the `examples` switch |
| 12 | With `examples` true, an example has no row in `sources.json` or its verdict is not `correct` |
| 13 | A file of the output folder is missing or unreadable |
| 14 | The picture, the masks, the geometry and the content file do not describe the same drawing |
| 15 | A text block overlaps another text block or a box it does not belong to |

Minimum clearances, in pixels of the finished picture: 4 between two arrows, 4 between an arrow and
another box, 3 between an arrow and text, 4 between two boxes, 4 between two cards, 1 between text and
the border of its box. The pixel method tests one pixel less, because a mask edge is rounded to whole
pixels. There is no other tolerance.

## The output folder

| # | File | Written by |
|---|---|---|
| 1 | `content.json` | you |
| 2 | `sources.json` | you, and `write-social-post` adds its rows |
| 3 | `infographic.png` | `draw.py`, only when the check is clean |
| 4 | `geometry.json` | `draw.py`: every box, text block and arrow path it placed |
| 5 | `masks.png` | `draw.py`: one mask per element, read by the pixel method |
| 6 | `check-report.json` | `check.py` |
| 7 | `infographic.gif` | `draw.py --gif`: reveals the cards one at a time. The checker compares its last frame with the PNG |
| 8 | `linkedin.txt`, `x.txt`, `post-report.json` | `write-social-post` |

## Proving the checker

`python3 scripts/selftest.py` draws one deliberately broken sample per rule and fails if the checker
passes any of them. It also runs a tampered geometry file, a diagram that cannot be drawn clean, and
the fixtures. Run it after any change to `draw.py` or `check.py`.
