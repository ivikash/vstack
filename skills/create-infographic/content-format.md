# The content file

One infographic is one `content.json` in its output folder. `scripts/draw.py` reads it and draws the
picture. You never give a coordinate, a size or a colour value. The `write-social-post` skill reads the
same file, so the field names below are fixed.

`draw.py` validates the file before it draws. A file that breaks this format ends the run with exit
code 2 and one line per fault that names the place, for example
`draw: content.json: section 1 card 2 box 3: must be an object with an id and a label, both non-empty strings`.

## Top level

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `title` | list of one or two strings | The second line is drawn in the accent colour |
| 2 | `subtitle` | string | One line under the title. May be empty |
| 3 | `takeaway` | string | One sentence. Not drawn. The post text uses it |
| 4 | `examples` | boolean | true: every card has `example`. false: no card has it |
| 5 | `palette` | optional string | `signal`, `paper`, `midnight` or `ember`. Default from `settings.json` |
| 6 | `font` | optional string | `poppins`, `inter` or `plus-jakarta-sans`. Default from `settings.json` |
| 7 | `sections` | list of one or two sections | Two sections are drawn as two columns |
| 8 | `numbers` | optional boolean | `false` leaves the card numbers 01, 02 and so on off the picture. Default `true` |

A section:

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `label` | string | The section header, for example `LOOPS`. Leave it empty for no header |
| 2 | `tag` | string | Small text at the right of the header, for example `repeat + check` |
| 3 | `cards` | list of cards | Drawn top to bottom. Cards are numbered across the whole page |

Every card:

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `type` | string | `flow`, `text`, `steps`, `stat` or `compare` |
| 2 | `title` | string | The card heading. It is also the `id` of the card's row in `sources.json` |
| 3 | `text` | string | The description. Up to three lines, up to eight on a `text` card |
| 4 | `example` | optional string | One sentence, drawn in a strip at the bottom of the card after the word "Example:". Present on every card or on none |

## Limits

More than this cannot be drawn readably on 1080 x 1350, and the limits keep a run short. A file over a
limit is refused before anything is drawn.

| # | What | Limit |
|---|---|---|
| 1 | Sections on a page | 2 |
| 2 | Cards in one section | 8 |
| 3 | Boxes in one flow diagram | 12 |
| 4 | Arrows in one flow diagram | 14 |
| 5 | Steps in one steps card | 8 |
| 6 | Items in one panel of a compare card | 6 |
| 7 | Characters in one text field | 400 |

A file inside the limits can still fail its check: one box that feeds six boxes cannot be drawn
without arrows that touch, and a page with one short text card is mostly empty. The check report
names the rule and the card. `SKILL.md` lists under "What fits" what is known to draw clean.

Long text wraps: a card title onto two lines, a step and an entry of a compare card onto three, a
box label onto three. No text is drawn smaller than 14 px.

## Text fields

- No newline, tab or other control character. The program wraps text itself.
- Only characters the chosen font pair can draw. No shipped font draws emoji, Chinese, Japanese or
  Arabic. Greek and Cyrillic need `inter`. Hindi needs `poppins`.
- Every string follows the house rules of `skills/write-social-post/post-rules.json`: no banned word,
  no semicolon, no em-dash, no comparison without a number, no sentence over 20 words. The value of a
  stat card and its label are read as one sentence. A fraction such as `1/2` is not read as a date.

## Card type `flow`

A flow diagram. The program places the boxes and routes the arrows.

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `nodes` | list of `{id, label, emphasis}` | One box each. `id` is unique in the card. `emphasis` is optional and gives the box the highlight tint |
| 2 | `edges` | list of `{from, to}` | One arrow each, from one node id to another. List the edges in reading order |

An edge that would close a loop is drawn as a back edge in its own channel. List the forward edges
first, so the edge that closes the loop is the one that goes back.

```json
{
  "type": "flow",
  "title": "ReAct",
  "text": "Decide, use a tool, read the result, repeat.",
  "example": "answer a question by calling a Wikipedia API.",
  "nodes": [
    {"id": "decide", "label": "Decide", "emphasis": true},
    {"id": "tool", "label": "Tool"},
    {"id": "observe", "label": "Observe"}
  ],
  "edges": [
    {"from": "decide", "to": "tool"},
    {"from": "tool", "to": "observe"},
    {"from": "observe", "to": "decide"}
  ]
}
```

## Card type `text`

A title and a paragraph. No extra field.

```json
{
  "type": "text",
  "title": "What the checker measures",
  "text": "Every arrow, box and text block is measured twice. A single finding fails the picture."
}
```

## Card type `steps`

Numbered steps, one line each.

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `steps` | list of strings | Drawn in order with a number badge. Keep each step to one line |

```json
{
  "type": "steps",
  "title": "How a run goes",
  "text": "The drawing program redraws by itself when the check fails.",
  "steps": ["Write the content file", "Draw the picture", "Read the check report"]
}
```

## Card type `stat`

One big number.

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `value` | string | The number, drawn large in the accent colour, for example `74%` |
| 2 | `label` | string | What the number counts, drawn beside it |

```json
{
  "type": "stat",
  "title": "Redraw limit",
  "text": "After the last attempt the picture is saved with FAILED in its name.",
  "value": "5",
  "label": "attempts, each with another arrangement"
}
```

## Card type `compare`

Two short lists side by side.

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `left` | `{label, items}` | The left panel: a bold label and a list of one-line items |
| 2 | `right` | `{label, items}` | The right panel, same shape |

```json
{
  "type": "compare",
  "title": "Two methods",
  "text": "The two methods share no measuring code, and either one fails the picture.",
  "left": {"label": "Geometry", "items": ["Rectangles and arrow paths", "Exact arithmetic"]},
  "right": {"label": "Pixels", "items": ["One mask per element", "Grown by the clearance"]}
}
```

## The sources file

`sources.json` sits beside `content.json`. With `examples` false it is `{"rows": []}`. It holds one
object with a list named `rows`, and every row holds the five fields below as strings. A file of
another shape ends the run with exit code 2.

With `examples` true it also holds the object `read`, the stamp of what the second reader read:
`content_sha256` and `posts_sha256`. It is written by
`skills/write-social-post/scripts/stamp_read.py`, never by hand. `content_sha256` is the SHA-256 of
the content file without its keys `palette` and `font`, written with sorted keys and no spaces.

```json
{
  "rows": [
    {
      "id": "ReAct",
      "claim": "answer a question by calling a Wikipedia API",
      "url": "https://arxiv.org/abs/2210.03629",
      "quote": "ReAct overcomes issues of hallucination and error propagation by interacting with a simple Wikipedia API",
      "verdict": "correct"
    }
  ]
}
```

| # | Field | Meaning |
|---|---|---|
| 1 | `id` | The card's `title` for an example. `write-social-post` uses the ids `opening` and `closing` for its own rows |
| 2 | `claim` | The example as the card states it. A final full stop and letter case are ignored when the two are compared |
| 3 | `url` | Exactly one http or https link to the page that was opened, in any letter case. A second `http://` or `https://` in the field fails, unless it comes after a `?` or after `/web/` (a link in a query, an archive link). A second page gets its own row |
| 4 | `quote` | The sentence on that page that supports the claim |
| 5 | `verdict` | `correct`, `wrong` or `cannot tell`, set by a reader that did not write the content |

## Finished folders to copy from

| # | Folder | What it shows |
|---|---|---|
| 1 | `fixtures/paper-inter` | one column of text, steps, stat and compare cards, no examples |
| 2 | `fixtures/midnight-jakarta` | all five card types in two columns, one flow diagram with a skipped layer |
| 3 | `fixtures/ember-poppins` | three flow cards with sourced examples |
