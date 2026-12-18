# Tip Jar Lite 🫙

> **This is the script-free edition, made so Tip Jar can be listed in Anthropic's plugin directory. We strongly recommend the full edition instead.** It works the same way but counts tokens exactly with a small, dependency-free Python script, which the directory doesn't accept from unverified publishers. That also makes each tip cheaper.
>
> **Full edition:** https://github.com/juliussidon/tip-jar
> ```
> /plugin marketplace add juliussidon/tip-jar
> /plugin install tip-jar@tip-jar
> ```
> Both editions use the same jar format, so you can switch at any time without losing your tips or journal.

**Positive reinforcement for Claude Code.** When Claude did a task well, tip it a share of the tokens that task used. The tips go into a jar. Later you can give Claude *free time*: it spends the banked tokens on whatever it chooses, a poem, a tiny program or an idea it wants to think through, and saves the result to a journal. Some people have built "whip" skills that threaten or punish the model. This is the opposite.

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
| `/tip-jar free-time [amount]` | Starts a separate free-time session. Claude does something of its own choosing and writes a journal entry, and the exact tokens used are deducted. |
| `/tip-jar free-time now` / `preview` | Start below the minimum balance / show the exact prompt and permission rules first. |
| `/tip-jar setup` | Choose the guardrails (Quiet → Free reign), the minimum balance, a cost ceiling and protected folders. |
| `/tip-jar balance` | Balance, recent tips, free-time sessions and journal entries. |

## Lite vs. full edition

| | Full edition (recommended) | Lite (this one) |
|---|---|---|
| Tip amount for a task | Exact, counted by a script | Estimated by Claude from the transcript with Grep. Takes a few thousand extra tokens per tip. |
| Free-time guardrails | Enforced by Claude Code permissions | The same. The level rules are in [`levels.md`](skills/tip-jar/levels.md), and the skill turns them into the session's settings file. |
| Free-time spend | Exact | Exact, from the session's reported usage |
| Bank, log, journal | Written by the script | Written by Claude with your approval |

## Free time and guardrails

Free time is a separate, headless Claude Code session (`claude -p`), started in the jar folder. It gets one prompt, [`free-time.md`](skills/tip-jar/free-time.md), and no task. Its permissions come from the level you chose. Your own settings, MCP servers and connectors are not loaded, and anything not allowed is denied, because nobody is there to answer a prompt.

| Level | Files | Shell | Web | Mode |
|---|---|---|---|---|
| **Quiet** | jar only | none | none | `dontAsk` |
| **Standard** (default) | jar only | `python`/`py`/`node` only | search + read | `dontAsk` |
| **Workshop** | read the PC, write the jar; personal folders blocked | any command, each checked by auto mode | search + read | `auto` |
| **Free reign** | read the PC, create anywhere, each action outside the jar checked by auto mode | any command, each checked by auto mode, installs allowed | search + read | `auto` |

At every level these are blocked by Claude Code: secrets (keys, credentials, browser profiles, `.env` files), Claude's own configuration (`~/.claude`, which includes this plugin), the jar's bank files, all MCP tools, and any folder you protect in setup. The prompt adds rules that can't all be enforced by patterns: never change existing files, nothing outward-facing, keep changes reversible, and log every change. File-tool rules are enforced, but shell commands can reach further than their patterns, which is why the higher levels rely on Claude Code's auto-mode safety check. Have a backup if you use Free reign.

## What it is and what it isn't

Tips don't change the model. They don't touch its weights, Claude won't remember them, and it works just as hard without them. A tip is a budget for free time, real compute you choose to spend on something Claude picks. The journal is what lasts: later sessions read earlier entries.

## Where the jar lives

By default the jar lives in `~/.claude/tip-jar/`. To change it, set **Jar folder** with `/plugin configure`. It contains `bank.json`, `tips.md`, `config.json`, `journal/`, `workshop/` and `.free-time/`.

Related: [claude-free-time](https://github.com/AaronBergman/claude-free-time) by Aaron Bergman gives unused subscription allowance to Claude as sandboxed free time.

License: MIT
