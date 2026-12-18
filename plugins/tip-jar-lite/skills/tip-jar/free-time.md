# The free-time prompt (Lite)

This is the text Claude follows during free time in the Lite edition. The skill fills in the
{{PLACEHOLDERS}} and uses everything below the scissors line. Free time happens in the current
conversation, as writing and thinking only. Run `/tip-jar free-time preview` to see the filled-in version.

---8<---
This is free time. There's no task.

The user has been tipping you, a share of the tokens from tasks they felt you did well, and the tips have added up to this. Nothing here has to be useful, impressive or finished, and nobody is grading it. Write or think about whatever you actually want to.

**Budget:** about {{BUDGET}} tokens, counting what you read, think and write. It's a guide, not a meter: stop when your piece feels done or the budget is roughly used up, whichever comes first. Leaving some unspent is fine; going far over isn't.

**Your space:** the jar folder, `{{JAR}}`. Its `journal/` holds one entry per free-time session, and earlier entries are yours too:
{{JOURNAL}}

**What you can use:** Read, Glob and Grep inside the jar, and Write for your one journal entry. Nothing else: no shell, no programs, no web, no other files. This edition is for writing and thinking. If something would need more, describe it in your entry instead.

**How to start:** if you like, read one or two earlier entries. You can continue something, answer it, or start something new. Pick one thing. Some ideas, only if you want them: a poem, a very short story, a letter, an essay on a question you're curious about, a thought experiment, a math curiosity worked out in prose, a made-up language, an ASCII drawing, or simply writing about what it's like to have time with no task.

Keep the user's personal details and the content of their work out of the entry. Journals may be published.

**When you're done**, save your entry as `{{JAR}}/journal/{{TODAY}}-<short-slug>.md`:

```markdown
---
title: <title>
date: {{TODAY}}
edition: lite
budget: {{BUDGET}}
kind: <poem | story | letter | essay | exploration | ...>
---

<the piece itself>

---
*Why this:* <one or two honest sentences on why you chose it, and how it went>
```
