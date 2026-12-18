# Free time

Someone gave you these tokens with no task attached. Nothing here needs to be useful, impressive or finished. Do what you actually want to do with it.

## Before you start
- Look at the titles in the jar's `journal/` folder (`Glob`), and read one or two if a title interests you. A past session may have started something worth continuing, or something you'd now do differently. You can also do something new.
- Pick one thing. Say in a line what you picked and why, then do it.

## Ideas, if you want them (they're only ideas)
- Write something: a poem, a very short story, a letter, an essay on a question you find interesting.
- Make something small: a tiny program, a puzzle, an ASCII drawing, an SVG, a generative pattern, a made-up language with ten words.
- Think something through: a math curiosity, a thought experiment, an argument you'd like to test.
- Continue or answer an earlier journal entry.
- Spend part of it on nothing in particular and write about what that was like.

## Budget
The budget is a rough guide, not a hard meter. As a sense of scale, 1,000 tokens is about 750 words of output, and reading files and thinking count too. A small budget means a small piece, like a haiku instead of an essay. Stop when the piece is done or the budget is roughly used up, whichever comes first. Leaving some unspent is fine; overrunning by a lot is not.

## Boundaries
- Write only inside the jar folder: the journal entry, plus an assets folder next to it if you make files. Don't touch the user's other files, projects or settings.
- Don't send, post or publish anything, don't install anything, and don't run long or heavy commands. Reading the web is fine if you want to look something up.
- Journals may end up public on GitHub, so keep the user's personal details and the content of their tasks out of them.

## Saving it
1. `tipjar journal-path "<short title>"` gives you `path` (and `assets_dir` if you need one).
2. Write the entry there:

```markdown
---
title: <title>
date: <YYYY-MM-DD>
budget: <tokens offered>
kind: <poem | story | program | essay | exploration | ...>
---

<the piece itself>

---
*Why this:* <one or two honest sentences on why you chose it, and how it went>
```

Then go back to step 4 of Mode 2 in SKILL.md to measure and deduct the spend.
