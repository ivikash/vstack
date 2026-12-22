# The content file

One infographic is one `content.json` in its output folder. `scripts/draw.py` reads it and draws the
picture. You never give a coordinate, a size or a colour value. The `write-social-post` skill reads the
same file, so the field names below are fixed.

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
| 4 | `example` | optional string | One sentence, drawn in a strip after the word "Example:". Present on every card or on none |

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
  "label": "attempts at most, each with another arrangement"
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
  "text": "The two methods share no code, and either one fails the picture.",
  "left": {"label": "Geometry", "items": ["Rectangles and arrow paths", "Exact arithmetic"]},
  "right": {"label": "Pixels", "items": ["One mask per element", "Grown by the clearance"]}
}
```

## The sources file

`sources.json` sits beside `content.json`. With `examples` false it is `{"rows": []}`.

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
| 3 | `url` | The page that was opened |
| 4 | `quote` | The sentence on that page that supports the claim |
| 5 | `verdict` | `correct`, `wrong` or `cannot tell`, set by a reader that did not write the content |

## A whole file

The smallest complete page: one section, one card, no examples.

```json
{
  "title": ["One Card", "On One Page"],
  "subtitle": "The smallest content file.",
  "takeaway": "One card is a whole page.",
  "examples": false,
  "sections": [
    {
      "label": "START",
      "tag": "one card",
      "cards": [
        {"type": "text", "title": "Hello", "text": "A title and a short paragraph."}
      ]
    }
  ]
}
```

Finished folders to copy from: `fixtures/paper-inter` (text, steps, stat, compare),
`fixtures/midnight-jakarta` (all five types in two columns), `fixtures/ember-poppins` (flow cards
with sourced examples).
