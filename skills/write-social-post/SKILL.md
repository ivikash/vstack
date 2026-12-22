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
| 2 | `sources.json` | `{"rows": [{"id", "claim", "url", "quote", "verdict"}], "read": {"content_sha256", "posts_sha256"}}`. `id` is a card's `title` for an example. `verdict` is `correct`, `wrong` or `cannot tell`. `read` is the read stamp: two digests that `scripts/stamp_read.py` writes at the end of the second reader's read. You never write it by hand |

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
   a second row. Two links fail with a space, a comma, a semicolon, a bar or nothing between them. The
   scheme may be in capitals. A second link after a `?` (a query string) or after `/web/` (an archive
   link) is part of the one link.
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
8. After every change to an example, a card text, the opening, the closing rule or any other line of
   `content.json`, `linkedin.src.md` or `x.txt`, the second reader is required again. Put the new text in
   the row's `claim` and clear the row's `verdict`. To clear a verdict, set it to the empty string `""`.
   Never set it to `null` and never remove the key: the picture programs stop on a verdict that is not a
   string.
9. The checker refuses a text that changed after the read, in two ways. A reworded line cannot keep its
   old verdict.
   - A row whose `claim` is not the text as it reads now fails rule 10 (an example or a description) or
     rule 9 (the opening or the closing rule). The finding reads `the example of 'ReAct' changed after it
     was read and needs a new read: the sources row vouches for '...', it now reads '...'`.
   - The read stamp covers every other string, a card text with no `(description)` row included. The
     second reader's last step writes two digests into `read`: one of `content.json` without its
     `palette` and `font`, one of `linkedin.src.md` and `x.txt`. A missing digest, or one that is not the
     digest of the files as they read now, fails with `the text changed after the second reader read it,
     it needs a new read`: under rule 9 for the posts, under rule 10 for `content.json`, and under rule 11
     when `sources.json` holds no `read` object at all.
10. Never copy the new text into `claim` and leave `correct` in place, and never run `stamp_read.py`
    yourself to make a finding go away. A verdict and a stamp each say a reader read this text.

## The second reader

You never set a verdict from your own reading. A reader that did not write the content opens every link
itself and sets each verdict. Where the harness has sub-agents, the reader is a fresh sub-agent with no
part of this conversation. Where it has none, tell the owner to run the prompt below in a separate
session and paste the table back. Copy each verdict from the reader's table into `sources.json`
unchanged, and change no text between the read and the copy.

Every read covers every row, also a row that already holds `correct`, because the read stamp vouches for
the whole text. The reader's last step is one command, run only when the reader gave every row a verdict
in that read, and never otherwise:

```
python3 scripts/stamp_read.py <output folder>
```

The command is run from this skill's folder, or with the full path of the script. It writes the `read`
object into `sources.json` and keeps every row as it is. The reader runs it, never you. Where the
reader's session cannot run a command, the owner runs it once the reader's table is complete and before
any text changes. A stamp written with no read behind it says a reader read a text that no reader read.

The prompt for the reader, with the folder path and the path of the script filled in:

```
You are checking posts you did not write. Edit no file by hand. Open every link yourself.

Folder: <output folder>
Read content.json, sources.json, linkedin.src.md and x.txt in that folder.

Read every row of sources.json, also a row that already holds a verdict. For every row:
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

Last step, only when you gave every row a verdict in this read, whatever the verdicts are:
  python3 <full path of the write-social-post skill>/scripts/stamp_read.py <output folder>
It records which text you read, as two digests in sources.json, and changes no row. Never run it when
you stopped early or skipped a row. If you cannot run a command, say so.

Reply with one table: id, verdict, what you found on the page in one line. Then one line that says
"stamp written" or "stamp not written" and why.
```

## The loop

Run a minimum of two passes and a maximum of five passes. One pass is write, check, read, fix:

1. Write or fix `linkedin.src.md`, `x.txt` and the rows of `sources.json`.
2. Run `python3 scripts/format_post.py <output folder>` from this skill's folder. It writes `linkedin.txt`.
3. Run `python3 scripts/check_post.py <output folder>`. It exits non-zero on any finding and writes
   `post-report.json`. Until the reader has read the text as it is now, rules 9 to 11 fail for the
   cleared verdicts and the read stamp. That is expected at this step.
4. Read [validate-writing/SKILL.md](../validate-writing/SKILL.md) and apply its gate mode to
   `linkedin.src.md` and `x.txt` as a passage with no document type. Only the voice rules of the house
   rules apply. The block shape of a post is its genre, so the story-not-bullets rule does not apply.
5. Run the second reader when the only findings left are the ones of step 3 that wait for a read. It
   reads every row, then stamps. Copy its verdicts into `sources.json` and run the checker again. A
   text with another open finding is not read yet, since its fix changes the text and needs a new read.
   A pass in which the checker already exits 0 needs no new read: the stamp shows the text has not
   changed since the stamp was written. The checker cannot tell who wrote the stamp, and the rows of
   `sources.json` are outside it, so only the second reader runs `stamp_read.py`, never the writer.
6. Fix every finding of steps 3 to 5, then start the next pass.

The second pass runs even when the first is clean. Stop after a pass in which the checker exits 0, every
verdict is `correct` and the gate reports no blocker. The checker exits 0 only when the read stamp
matches, so the text is the one that was stamped. That the stamp follows a real read is the reader's word.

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
read `sources.json` and its read stamp, and rule 12 fails a post that points at a picture the folder
does not hold. The checker exits 0 on a pass, 1 on any finding and 2 when a file is missing.
`python3 scripts/selftest.py` proves the checker with one broken sample per rule.

`python3 scripts/stamp_read.py <output folder>` exits 0 when it wrote the stamp and 2 when
`content.json` or `sources.json` is missing or unusable, or when the folder holds one post of two. In a
folder with no posts it writes an empty `posts_sha256`, which is what the picture skill's reader leaves.

## What you return

The path of the output folder, the last line of the checker, the number of passes and the two posts as
text. Nothing is posted.
