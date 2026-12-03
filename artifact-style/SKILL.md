---
name: artifact-style
description: "Build a standard-format, easy-to-follow artifact page: dark hero, numbered steps, visuals, and every factual statement labeled VERIFIED, ASSUMED, UNKNOWN or DECISION with its source. Use whenever the user wants an Artifact that explains a process, a plan, an investigation, a how-to or a status, especially technical or work-in-progress pages where the reader must see what has been checked. Triggers include \"make an artifact\", \"put this on a page\", \"how-to page\", \"status page\", \"show where we stand\", \"explain the architecture\", \"/artifact-style\"."
---

# Artifact style

A standard format for pages that explain something. Easy to follow, clear and to the point, with visuals and numbered steps, and with each fact labeled so the reader knows what was checked.

Load the `artifact-design` skill too: its page contract (title, theme tokens, allowed hosts, phone width) still applies. This skill decides the structure, the labels and the content rules.

## Two kinds of page. Never mix them.

| | Guide | Status |
|---|---|---|
| Answers | "How does this work?" | "Where do we stand?" |
| Contains | What stays true: steps, rules, limits, links, a worked example | One-time events, incidents, decisions and their dates, open items, next steps |
| Reader | Anyone who follows it later | The people on this piece of work, now |
| Dates | "checked on" per statement | "as of" on the page |

If a statement would be wrong in a month because an event passed (an outage, a rename in progress, a restore), it belongs on the status page. A guide that carries incident detail is noise for the next reader. When one piece of work needs both, build two pages and link them.

## Workflow

1. Pick the page type (guide or status) and the audience. Write the audience in one line before anything else.
2. Write the data file, not HTML. See `references/example-guide.json`. Each statement has a tag, text, source, checked date, and (for assumed or unknown) how to settle it.
3. Build: `python scripts/build_page.py data.json out.html`. It fails if a statement lacks what its tag requires, and it computes the counts and the open-items table.
4. Publish `out.html` with the Artifact tool (`icon`, one-sentence `description`, stable title). Republish the same file path to keep the link.
5. Run the checklist below.

## Labels

- **VERIFIED**: you read or ran it yourself. Name the source and the date (`source`, `checked_on`). A summary returned by a fetch tool is a summary: open the primary text, or say "docs summary". Reasoning from code or from documentation alone is not verified.
- **ASSUMED**: believed, not checked. Name the check that would settle it (`settle`). If the check is a query, a file read or a search you can run, run it instead of leaving it assumed.
- **UNKNOWN**: could not be found out. Name what or who can answer (`settle`). An unknown you could have researched is a failure; research first.
- **DECISION**: a person chose it. Name the owner and the date. It is not a fact to verify.
- Facts that change (grants, ownership, access, row counts, branch settings) carry a date and are re-checked before each republish.
- Never write "does not exist" from one query. Check the raw source and a known-positive case first, then say which.
- Counts are generated, never typed.

## Format

Page order: hero (eyebrow, big title, one-sentence subtitle, scope pill, and a card that shows real numbers), sticky section chips, one panel per section (eyebrow, a heading that states the answer, one short paragraph, then a visual), a closing block.

- Plain words, short sentences, one idea per block. No walls of text.
- Number every process step. Use the dotted numbered path for any sequence.
- Prefer a visual over a paragraph: path, tiles, before/after meter, colored table rows, mock screen, worked example.
- Detail goes under a "Source" disclosure, not in the body.
- End a technical page with one table of everything still open.
- Name the page like a product, two to four words, stable across versions. The explanation goes in the publish `description`.
- The worked example uses a real case (one team's skill, one real query), clearly marked as an example, so a reader can swap in their own.

## Checklist before publishing

- [ ] Page type chosen; no incident or one-time detail in a guide.
- [ ] Every statement has a tag and what the tag needs; the build passed.
- [ ] Facts that can change carry a date and were re-checked today.
- [ ] No VERIFIED statement rests on reasoning or on a tool summary alone.
- [ ] Open items are real unknowns, not research you skipped.
- [ ] Page reads at phone width and in dark mode (the build uses theme tokens).

## Files

- `scripts/build_page.py`: data file to page; validates tags, computes counts and the open table.
- `assets/template.html`: the style tokens and components; copy it to start a page by hand.
- `references/example-guide.json`: a complete guide (publishing a skill to Snowflake, with Finance as the example) to copy and edit.
