# Post format

The two post shapes the checker enforces, with one worked sample. The sample is the green fixture in
[tests/green](tests/green), for the topic "10 Patterns for Building AI Agents and Workflows".

## The LinkedIn post

Write it in `linkedin.src.md` with plain letters. Mark each item name `**like this**`.
`scripts/format_post.py` writes `linkedin.txt`, the copy the owner pastes, with the names in Unicode bold.

| # | Part | Shape | Checked by |
|---|---|---|---|
| 1 | Line 1 | A question. It ends with a question mark | rule 1 |
| 2 | Line 2 | The `takeaway` of `content.json`, word for word. A final full stop may differ | rule 1 |
| 3 | Line 3 | Says the content is practical. See the wordings below | rule 1 |
| 4 | Lines 1 to 3 | At most 140 characters in total, the two newlines included. No styled letter | rules 2 and 6 |
| 5 | Section line | Optional. Plain symbols carry structure, for example `LABEL → tag` from a section of `content.json` | not checked |
| 6 | Item block | One per card, in the order of `content.json`, with a blank line before and after. Line 1 is the card's `title` in bold and nothing else. Then one or more lines that say what the item is. With `examples` true, one line `Example: ` followed by the card's `example` | rules 4 and 10 |
| 7 | Closing rule | Optional. One statement after the last block. It needs the sources row `closing` | rule 9 |
| 8 | Closing question | Exactly one, after the last block. Nothing follows it but hashtags | rule 5 |
| 9 | Hashtags | At most 3 | rule 5 |
| 10 | Whole post | At most 2,200 characters, a styled letter counted as two. Styled letters are at most 10% of the characters and sit on card titles only | rules 3 and 6 |

Wordings of line 3 the checker accepts:

- With `examples` true: the word "example" and one of "each", "every" or "per". `10 patterns, each with an example ↓`
- With `examples` false: no "example", and one of "practical", "hands-on", "how to" or "you can" followed
  by use, apply, try, run or build. `10 patterns you can use today ↓`

Three things the counts imply:

- The style checker joins a block's lines into one paragraph. The title and the first sentence under it
  count as one sentence of at most 20 words.
- A post with short blocks can pass 10% styled letters on its titles alone. Add plain lines, never remove
  the bold from a title.
- The `Example:` line may end with a full stop the card's `example` does not have. Every other character
  equals the card's.

### Worked sample, `linkedin.src.md`

```
What stops an agent that runs in a loop?
A stopping condition, such as a maximum number of iterations.
10 patterns, each with an example ↓

LOOPS → repeat, then check

**ReAct**
Decide, use a tool, read the result, repeat.
Example: answer a question by calling a Wikipedia API.

**Plan-and-Execute**
Write the plan, run the steps, re-plan if the result falls short.
Example: split a maths problem into subtasks, then carry out the plan.

(three items of the first section and five of the second follow, in the order of content.json)

Give every loop a stopping condition, such as a maximum number of iterations.

Which pattern runs in your product today?

#AIAgents #LLM #SoftwareEngineering
```

The first three lines are 138 characters. The full sample is 1,896 of 2,200 characters and 6.9% styled.
Its `opening` row in `sources.json` carries the three lines as the claim, the page that states line 2 and
the sentence on that page.

## The X post

One plain-text post in `x.txt`.

| # | Part | Shape | Checked by |
|---|---|---|---|
| 1 | First two lines of text | Line 1 and line 2 of the LinkedIn post, a blank line between them. The `opening` row covers them | rule 9 |
| 2 | Body | One or two sentences that say what the reader gets | rule 8 |
| 3 | Closing question | Optional | not checked |
| 4 | Whole post | At most 280 weighted characters. A link counts 23 whatever its length. A character outside the light ranges (an emoji, an arrow, a styled letter) counts 2. No styled letter, at most 1 hashtag, no thread marker such as `1/` | rule 7 |

### Worked sample, `x.txt`

```
What stops an agent that runs in a loop?

A stopping condition, such as a maximum number of iterations.

10 patterns for agents and workflows in one picture: 5 loops, 5 graphs, each with an example.

Which one runs in your product today?
```

The sample is 237 of 280 weighted characters.

## Both posts

`scripts/style-check.py` of the repository reads the plain-letter text with [post-rules.json](post-rules.json):
a sentence of at most 20 words, no semicolon, no em-dash, a date written MM/DD/YYYY, a comparative only
beside a number, and the banned words of the house rules. A finding fails rule 8.
