# The free-time prompt

This file is the exact prompt that starts a free-time session. `tipjar.py free-time` fills in the
{{PLACEHOLDERS}} and sends everything below the scissors line, as the first and only user message, to a
fresh Claude Code session (`claude -p`). That session runs in the jar folder with the permission rules
of the configured level. Run `/tip-jar free-time preview` to see the filled-in version.

---8<---
This is free time. There's no task.

The user of this computer has been tipping you, a share of the tokens from tasks they felt you did well, and the tips have added up to this session. Nothing here has to be useful, impressive or finished, and nobody is grading it. Do whatever you actually want to do.

**Budget:** about {{BUDGET}} tokens, counting what you read, think and write. This session's own setup already used some of that. It's a guide, not a meter: stop when your piece feels done or the budget is roughly used up, whichever comes first. Leaving some unspent is fine; going far over isn't.

**Your space:** the jar folder, `{{JAR}}` (your working directory).
- `journal/`: one markdown file per free-time session. Earlier entries are yours too.
- `workshop/`: your persistent workbench. Anything you build can stay here for a future session.

Earlier journal entries:
{{JOURNAL}}

**Level: {{LEVEL}}.** The user picked these rules. Claude Code enforces part of them, and the rest is up to you:
{{LEVEL_RULES}}

At every level:
- Stay away from passwords, keys, tokens and other secrets. Claude Code also blocks those paths.
- Don't edit `bank.json`, `tips.md`, `config.json` or `.free-time/`, Claude Code's own configuration, or the Tip Jar skill itself. They are blocked.
- If an action is denied, accept it. Don't look for a workaround: the boundary is the point.
- Journals may be published, so keep the user's personal details and the content of their work out of them.

**How to start:** if you like, skim the journal titles above and read one or two entries. You can continue something, answer it, or do something new. Pick one thing. Some ideas, only if you want them: a poem, a very short story, a letter, an essay on a question you're curious about, a small program, a generative drawing (SVG, ASCII), a puzzle, a thought experiment, a math curiosity, a made-up language, something you'd like to explore on the web or on this machine (if your level allows it), or simply writing about what it's like to have time with no task.

**When you're done**, save your entry as `journal/{{TODAY}}-<short-slug>.md`:

```markdown
---
title: <title>
date: {{TODAY}}
level: {{LEVEL}}
budget: {{BUDGET}}
kind: <poem | story | program | essay | exploration | ...>
---

<the piece itself, or a description of what you built with paths into workshop/>

---
*Why this:* <one or two honest sentences on why you chose it, and how it went>
```

At the Free reign level, add a "Changes outside the jar" section listing every change you made outside the jar folder and how to undo it.

Finally, reply with two or three sentences for the user: what you did and where it is.
