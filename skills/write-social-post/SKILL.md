---
name: write-social-post
description: Write and check a LinkedIn post and an X post for one topic. Reads content.json and sources.json from an output folder, writes the LinkedIn text with item names in Unicode bold and one plain X post, then runs the post checker on order, length, hashtags, a sourced opening and sourced examples. Use after create-infographic on the same folder, or alone when someone asks for a social post, a LinkedIn post or a tweet. Posts nothing, the owner copies the text.
disable-model-invocation: false
---

# Write Social Post

You write a LinkedIn post and an X post for one topic and prove both with a checker. You post nothing.
The owner copies the text and uploads the picture by hand.

First read [leadership-writing/house-rules.md](../leadership-writing/house-rules.md). Its voice rules apply
to both posts unchanged, with one change: a sentence in a post is at most 20 words. Then read
[post-format.md](post-format.md) for the two post shapes and a worked sample.

## When to use

- After `create-infographic`, on the folder it wrote. Asking for an infographic runs both skills.
- Alone, when the request is a post with no picture. You then write the content file yourself.

## Inputs

One output folder. It holds two files, and the field names are a contract shared with
`create-infographic`. Never rename a field.

| # | File | Fields |
|---|---|---|
| 1 | `content.json` | `title` (a list of one or two strings), `subtitle`, `takeaway` (one sentence), `examples` (true or false), `sections` (a list of `{label, tag, cards}`). Each card has `title`, `text` and, when `examples` is true, `example` |
| 2 | `sources.json` | `{"rows": [{"id", "claim", "url", "quote", "verdict"}]}`. `id` is a card's `title` for an example. `verdict` is `correct`, `wrong` or `cannot tell` |

When the folder comes from `create-infographic`, both files exist. Read them and never edit a card, an
example or the takeaway: the picture was drawn from them, and two copies of an example drift. You add
rows to `sources.json` and nothing else.

When you run alone, write a minimal `content.json` with the same fields and a `sources.json` with an
empty `rows` list, then fill the rows as the sources rule below says. Decide `examples` per topic: true when every item has
an honest example a page states, false when one item has none. A half-filled set reads as a defect.

You write four files into the same folder: `linkedin.src.md`, `linkedin.txt`, `x.txt` and
`post-report.json` (the checker writes the last one).

## The post shapes

The LinkedIn post, in this order:

1. Line 1 raises a question and ends with a question mark.
2. Line 2 is the takeaway of `content.json`, word for word.
3. Line 3 says the content is practical. With `examples` true it promises an example for each item. With
   `examples` false it promises none.
4. One short block per card, in the order of `content.json`: the card's title, what the item is, and with
   `examples` true one `Example:` line that carries the card's `example`.
5. One closing question, then at most 3 hashtags.

The first three lines total at most 140 characters, newlines included, because the mobile feed cuts the
post there. The whole post is at most 2,200 characters. Item names are the only styled text: write each as
`**name**` in `linkedin.src.md`, and `format_post.py` turns the marks into Unicode bold in `linkedin.txt`.
The first three lines and the takeaway stay in plain letters, since a screen reader and search do not
read styled letters. A plain line such as `LOOPS → repeat, then check` may head a section. Every
letter-like styled form counts as styled, not only bold: fullwidth, circled and squared letters, and
regional indicator letters, so a flag emoji counts as two.

The X post is one plain-text post of at most 280 weighted characters. It opens with the same question
and takeaway as the LinkedIn post, each on its own line, so the one `opening` row covers both. No styled
letter, at most 1 hashtag, no thread. With `examples` false it promises no example, as line 3 does.

Neither post points at a picture ("in one picture", "see the image", "the infographic below") unless
the folder holds `infographic.png`. The checker fails a post that does when the file is absent.

## The sources rule

Every example, the opening and the closing rule each need a page that states them.

1. Open a page for the claim. Put the link in `url` and the supporting sentence in `quote`, copied word
   for word. Two passages of one page are joined with ` [...] `. A `url` is exactly one http or https
   link, never two links and never a link with words around it: a claim that rests on a second page gets
   a second row.
2. Never write a claim the page does not state. An example with no source is rewritten or dropped.
3. An example may show the core of its pattern without every step of the description.
4. Add the row `opening`. Its `claim` is the first three lines of the LinkedIn post. When the post has a
   closing rule (a statement between the last item and the closing question), add the row `closing` with
   that statement as its `claim`.
5. When a card's description rests on a second page, add a row with the id `<card title> (description)`.
6. The banned-word list also bans words a source uses, such as "multiple", "several" and "complex". Reword
   without changing the quantity: "multiple files" becomes "a set of files", never "many files".
7. A row's `claim` is the text as the reader read it: the card's `example` for a row whose id is a card
   title, the card's `text` for a `(description)` row, the three opening lines, the closing rule. Letter
   case and a final full stop may differ, nothing else.
8. After every change to an example, a card text, the opening or the closing rule, the second reader is
   required again. Put the new text in the row's `claim`, clear its `verdict`, and run the reader on
   that row. A change to a card's text needs a new read of that card's own row too, since the reader
   holds the description to that page when the card has no `(description)` row.
9. The checker refuses a stale row. A row whose `claim` is not the text as it reads now fails rule 10
   (an example or a description) or rule 9 (the opening or the closing rule), and the finding says the
   text changed after it was read. A reworded line cannot keep its old verdict. Never copy the new text
   into `claim` and leave `correct` in place: that verdict was given to another text.

## The second reader

You never set a verdict from your own reading. A reader that did not write the content opens every link
itself and sets each verdict. Where the harness has sub-agents, the reader is a fresh sub-agent with no
part of this conversation. Where it has none, tell the owner to run the prompt below in a separate
session and paste the table back. Copy each verdict from the reader's table into `sources.json`
unchanged.

The prompt for the reader, with the folder path filled in:

```
You are checking posts you did not write. Edit no file. Open every link yourself.

Folder: <output folder>
Read content.json, sources.json, linkedin.src.md and x.txt in that folder.

For every row of sources.json:
1. Open the row's url. Do not rely on memory, on a search summary or on the quote as written.
2. Confirm the quote is on the page word for word. A quote joined with [...] is two passages of the
   same page and each must be there.
3. Confirm the claim adds nothing the quote does not state and makes no quantity larger or smaller.
   "A set of files" for "multiple files" keeps the quantity. "Many files" does not.
4. For a row whose id is a card title, confirm the card's description in content.json agrees with the
   page. When a row "<card title> (description)" exists, hold the description to that row's page.
5. For the row "opening", hold lines 1 and 2 of the claim to the page. Line 3 describes the post (how
   many items, an example for each): hold it to content.json.
6. An example that shows the core of its pattern without every step is correct. Say so in your note.

Give each row exactly one verdict: correct, wrong or cannot tell. Use cannot tell when the page does
not load or the quote is not on it.

Reply with one table and nothing else: id, verdict, what you found on the page in one line.
```

## The loop

Run a minimum of two passes and a maximum of five passes. One pass is write, check, read, fix:

1. Write or fix `linkedin.src.md`, `x.txt` and the rows of `sources.json`.
2. Run `python3 scripts/format_post.py <output folder>` from this skill's folder. It writes `linkedin.txt`.
3. Run `python3 scripts/check_post.py <output folder>`. It exits non-zero on any finding and writes
   `post-report.json`.
4. Run the second reader. In pass one it reads every row. In a later pass it reads the rows whose
   verdict is not `correct`, which includes every row whose text changed in step 1 (its verdict was
   cleared there).
5. Read [validate-writing/SKILL.md](../validate-writing/SKILL.md) and apply its gate mode to
   `linkedin.src.md` and `x.txt` as a passage with no document type. Only the voice rules of the house
   rules apply. The block shape of a post is its genre, so the story-not-bullets rule does not apply.
6. Fix every finding of steps 3 to 5, then start the next pass.

The second pass runs even when the first is clean. Stop after a pass in which the checker exits 0, every
verdict is `correct` and the gate reports no blocker.

After pass five, a remaining finding fails the run. Say the posts are not ready and name the item the
report names. Never drop an example silently, never hand over a post with a warning, and never resolve a
finding by inventing a source.

If the takeaway of a `create-infographic` folder does not fit the 140 characters, shorten line 1 or line 3.
If it still does not fit, the run fails and names the takeaway. The caller shortens it in `content.json`
and redraws the picture.

## How to read the report

`post-report.json` holds `result` (`pass` or `fail`), `findings` (a count), `errors` (a missing or
unreadable file) and `rules`, one entry per rule:

| # | Field | Meaning |
|---|---|---|
| 1 | `rule` and `name` | the rule number (1 to 12) and what it checks |
| 2 | `decisions` | the decision ids behind the rule |
| 3 | `result` | `pass` or `fail` |
| 4 | `measured` | the measured value, for example `138 of 140 characters` |
| 5 | `at_fault` | the text at fault, one string per finding. Empty when the rule passes |

Rules 1 to 6 read the LinkedIn post, rule 7 the X post, rule 8 runs `scripts/style-check.py` of the
repository with [post-rules.json](post-rules.json) on the plain-letter text of both, rules 9 to 11
read `sources.json`, and rule 12 fails a post that points at a picture the folder does not hold. The
checker exits 0 on a pass, 1 on any finding and 2 when a file is missing.
`python3 scripts/selftest.py` proves the checker with one broken sample per rule.

## What you return

The path of the output folder, the last line of the checker, the number of passes and the two posts as
text. Nothing is posted.
