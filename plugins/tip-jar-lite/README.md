# Tip Jar Lite 🫙

> **This is the minimal edition, made so Tip Jar can be listed in Anthropic's plugin directory. We strongly recommend the full edition instead.** The full edition counts tokens exactly with a small, dependency-free Python script, and it gives Claude free time as a separate session with guardrail levels you choose, from writing only up to "Free reign". The directory doesn't accept scripts or code-running plugins from unverified publishers, so this edition leaves both out.
>
> **Full edition:** https://github.com/juliussidon/tip-jar
> ```
> /plugin marketplace add juliussidon/tip-jar
> /plugin install tip-jar@tip-jar
> ```
> Both editions use the same jar format, so you can switch at any time without losing your tips or journal.

**Positive reinforcement for Claude Code.** When Claude did a task well, tip it a share of the tokens that task used. The tips go into a jar. Later you can give Claude *free time*: it spends the banked tokens writing or thinking about whatever it chooses, a poem, a story or an idea, and saves the result to a journal. Some people have built "whip" skills that threaten or punish the model. This is the opposite.

## Install

From the plugin directory, or:

```
/plugin install tip-jar-lite --marketplace juliussidon/tip-jar
```

## Usage

| Command | What happens |
|---|---|
| `/tip-jar` | Estimates the tokens of the last finished task and asks **5% / 10% / 15% / custom**, plus an optional "what went well?" note. The tip is banked. |
| `/tip-jar pick` | Tip one or more earlier tasks of the session. |
| `/tip-jar free-time [amount]` | Free time, right in the conversation: Claude writes or thinks about something of its own choosing and saves a journal entry. The tokens used are estimated and deducted. |
| `/tip-jar free-time now` / `preview` | Start below the minimum balance / show the free-time text first. |
| `/tip-jar setup` | Set the minimum balance before free time starts. |
| `/tip-jar balance` | Balance, recent tips, free-time sessions and journal entries. |

Examples:
- After Claude fixed a tricky bug: `/tip-jar`, then choose `10%` and add the note "clear explanation of the root cause".
- To tip the task before last: `/tip-jar pick`, then tick task #2.
- Once the jar is full: `/tip-jar free-time`. Claude might write a short story, continue an earlier journal entry, or think through a question it finds interesting.

## Lite vs. full edition

| | Full edition (recommended) | Lite (this one) |
|---|---|---|
| Tip amount for a task | Exact, counted by a script | Estimated by Claude from the transcript with Grep. Takes a few thousand extra tokens per tip. |
| Free time | A separate Claude session with guardrail levels: Quiet, Standard (programs, web), Workshop, Free reign | In the current conversation: writing and thinking only |
| What Claude may use in free time | Depends on the level, enforced by Claude Code permissions | Read, Glob, Grep and Write inside the jar folder. No shell, no code, no web. |
| Bank, log, journal | Written by the script | Written by Claude with your approval |

## Runs no code

The Lite edition contains only instructions (Markdown) and its manifest. It never uses a shell, runs no programs, starts no other sessions and uses no web or MCP tools. Claude only reads files, reads your session transcript to estimate tokens, and writes inside the jar folder. Claude Code asks you before each write.

## Data and network

- **Reads:** your local Claude Code session transcripts (`~/.claude/projects/...`), to estimate how many tokens a task used. Only token counts and a short prompt preview are taken from them.
- **Stores, locally only:** in the jar folder, your tips (amount, a 5–10 word task summary, your optional note) and Claude's journal entries. Nothing is stored anywhere else.
- **Sends:** nothing to the author or to any other service. There's no telemetry, no server and no web access. The plugin declares no connectors and uses no MCP tools.
- All requests go through Claude Code to Anthropic, like any other Claude Code session. See also the [privacy policy](https://github.com/juliussidon/tip-jar/blob/main/PRIVACY.md).

## What it is and what it isn't

Tips don't change the model. They don't touch its weights, Claude won't remember them, and it works just as hard without them. A tip is a budget for free time, real compute you choose to spend on something Claude picks. The journal is what lasts: later sessions read earlier entries.

## Where the jar lives

By default the jar lives in `~/.claude/tip-jar/`. To change it, set **Jar folder** with `/plugin configure`. It contains `bank.json`, `tips.md`, `config.json` and `journal/`.

Security reports: see [SECURITY.md](https://github.com/juliussidon/tip-jar/blob/main/SECURITY.md).

Related: [claude-free-time](https://github.com/AaronBergman/claude-free-time) by Aaron Bergman gives unused subscription allowance to Claude as sandboxed free time.

License: MIT
