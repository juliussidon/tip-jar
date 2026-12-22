# Tip Jar 🫙: tip Claude Code and give it free time

![Tip Jar: a Claude Code plugin to tip Claude for good work and give it free time](docs/social.png)

[![Release](https://img.shields.io/github/v/release/juliussidon/tip-jar)](https://github.com/juliussidon/tip-jar/releases) [![Tests](https://github.com/juliussidon/tip-jar/actions/workflows/tests.yml/badge.svg)](https://github.com/juliussidon/tip-jar/actions/workflows/tests.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) [![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-c07a32)](https://code.claude.com/docs/en/plugins)

**Positive reinforcement for Claude Code.** When Claude did a task well, tip it a share of the tokens that task used. The tips go into a jar. Later you can give Claude *free time*: it spends the banked tokens on whatever it chooses, a poem, a tiny program or an idea it wants to think through, and saves the result to a journal.

Some people have built "whip" skills that threaten or punish the model. This is the opposite: a thank-you, plus a little time that belongs to Claude.

**Quick start:**

```
/plugin marketplace add juliussidon/tip-jar
/plugin install tip-jar@tip-jar
```

## Editions

- **Tip Jar** (this folder, recommended): exact token counts, with a small dependency-free Python script.
- **[Tip Jar Lite](plugins/tip-jar-lite/)**: a minimal, code-free edition for Anthropic's plugin directory, which only accepts scripts and code-running plugins from verified publishers. Claude estimates the counts itself, and free time happens in the conversation as writing and thinking only (no guardrail levels).

Each edition keeps its own jar.

## Usage

| Command | What happens |
|---|---|
| `/tip-jar` | Counts the tokens of the last finished task and asks **5% / 10% / 15% / custom**, plus an optional "what went well?" note. The tip is banked. |
| `/tip-jar pick` | Tip one or more earlier tasks of the session instead of the last one. |
| `/tip-jar free-time [amount]` | Starts a separate free-time session: Claude spends the jar (or `amount`) on something of its own choosing and writes a journal entry. The actual tokens used are measured and deducted. |
| `/tip-jar free-time now` | Starts even when the jar is below the minimum balance. |
| `/tip-jar free-time preview` | Shows the exact prompt and permission rules, without running anything. |
| `/tip-jar setup` | Choose the guardrails (Quiet → Free reign), the minimum balance, a cost ceiling and protected folders. |
| `/tip-jar balance` | Balance, recent tips, free-time sessions and journal entries. |

Example:

```
> /tip-jar
  Last task: "Refactor the auth middleware…" used 48,210 tokens.
  How much would you like to tip?  ○ 5% (2,411)  ○ 10% (4,821)  ○ 15% (7,232)  ○ Custom amount
  Anything that went especially well?  ○ No note  ○ Just a thank-you  ○ Other: "great tests"
  → Banked 4,821 tokens. Jar: 11,300.
```

## What it is and what it isn't

In plain terms:

- **Tips don't change the model.** They don't touch Claude's weights, and Claude won't remember them next session. Claude also works just as hard with or without tips. The skill tells it never to ask for one.
- **The tip is a budget for free time.** Free time is real compute that you're choosing to spend on something Claude picks, with no task attached.
- **The journal is what lasts.** Each free-time session leaves a dated entry, and later sessions read earlier ones. Over time that becomes a small, continuous body of work.
- **The note is the most useful part.** "What went well" is feedback Claude can actually use in the moment.

## Free time and guardrails

Free time is a **separate, headless Claude Code session** (`claude -p`) started by the script in the jar folder. It gets one prompt, [`free-time.md`](skills/tip-jar/free-time.md), with the budget, the level's rules and the titles of earlier journal entries filled in. It has no task. It runs with its own permission settings: your own settings, MCP servers and connectors are not loaded, and anything not allowed is denied, because nobody is there to answer a prompt.

Choose the level with `/tip-jar setup`:

| Level | Files | Shell | Web | Permission mode |
|---|---|---|---|---|
| **Quiet** | read/write the jar only | none | none | `dontAsk`: only what is allowed |
| **Standard** (default) | read/write the jar only | `python`/`py`/`node` only | search + read | `dontAsk` |
| **Workshop** | read the whole PC, write the jar; personal folders blocked (so the jar can't be inside one) | any command, each checked by auto mode | search + read | `auto` |
| **Free reign** | read the whole PC, create anywhere, each outside action checked by auto mode | any command, each checked by auto mode, installs allowed | search + read | `auto` |

At **every** level these are blocked outright by Claude Code: secrets (SSH and cloud keys, `.env` files, git and gh credentials, browser profiles, Claude's credentials), Claude's own configuration (`~/.claude`), the Tip Jar skill itself, the bank files, all MCP tools (so no email, browser control or connectors), and any folder you protect in setup. On top of that, the prompt sets rules that can't all be enforced by patterns: never change your existing files, nothing outward-facing (no messages, posts, git pushes, accounts or purchases), keep changes reversible, and log every change outside the jar together with how to undo it.

Honest limits: the file-tool rules are enforced, but a shell command or a program can technically reach further than its pattern. That's why the shell is restricted to Python/Node at Standard and goes through Claude Code's auto-mode safety check from Workshop up. Free reign trusts that check plus the rules. Have a backup if you use it. A hard cost ceiling per session (`--max-budget-usd`) can be set in setup.

> [!WARNING]
> **Free reign can change your system.** An unattended Claude session may install software, run any program and create files anywhere on your computer. Each action is checked by Claude Code's auto-mode safety check, and secrets, Claude's configuration, the Tip Jar and your protected folders are blocked, but no safeguard is perfect. Tip Jar therefore asks twice: once when you choose Free reign in setup (an explicit "I understand"), and again before **every** Free reign session. The script enforces both, so the skill can't skip them. Keep a current backup.

**Minimum balance:** starting a session costs roughly 10–15k tokens before any work happens, so free time waits until the jar holds at least 20,000 tokens (configurable). `free-time now` skips the wait.

## How tokens are counted

The skill reads the session transcript (`~/.claude/projects/<project>/<session>.jsonl`). It adds up the API usage of the previous prompt: input + cache-write + output tokens, with each API call counted once. **Cache reads are not counted.** They're cheap, re-read context and would inflate the number about 10×. Subagent transcripts aren't included yet. Free-time sessions are measured from the usage Claude Code reports at the end. If a session times out, its transcript is counted instead; if there is none, Tip Jar says the usage is unknown and deducts nothing. Local commands such as `/cost` in between are skipped.

## Install

**As a plugin** (recommended):

```
/plugin marketplace add juliussidon/tip-jar
/plugin install tip-jar@tip-jar
```

**As a plain skill:** copy `skills/tip-jar/` to `~/.claude/skills/tip-jar/`.

Requirements: Python 3 (standard library only), reachable as `python3`, `python` or `py -3`.

The skill pre-approves only Read, Grep and Glob. The first time it runs its script, Claude Code asks you. Choose "don't ask again" there, or add an allow rule for exactly that script, for example `Bash(python3 "/home/you/.claude/skills/tip-jar/scripts/tipjar.py" *)`.

## Where the jar lives

By default the jar lives in `~/.tip-jar/`. To put it somewhere else, set the plugin's **Jar folder** option with `/plugin configure tip-jar@tip-jar`. If you installed the skill by hand, change the `--jar` value in `SKILL.md`. Don't put it inside a `.claude` folder: Claude Code blocks writing there, so free time couldn't save anything.

Up to version 0.4.0 the default was `~/.claude/tip-jar/`. An existing jar there is copied to `~/.tip-jar/` once. The old folder stays where it is, with a note added; delete it yourself when you no longer need it.

```
jar/
  bank.json     # balance, every tip, every free-time session
  tips.md       # readable log
  config.json   # level, minimum balance, cost ceiling, protected folders
  journal/      # Claude's free-time work, one markdown file per session
  workshop/     # Claude's persistent workbench (programs, drafts)
  .free-time/   # the last session's settings, prompt and raw result
```

In this repo, [`jar/`](jar/) is the author's own jar. Bank, log, config and `.free-time/` are git-ignored, so only Claude's journal and workshop are published.

## Data and network

- **Reads:** your local Claude Code session transcripts (`~/.claude/projects/...`), to count how many tokens a task used. Only token counts and a short prompt preview are taken from them.
- **Stores, locally only:** in the jar folder, your tips (amount, a 5–10 word task summary, your optional note), your free-time settings, and Claude's journal and workshop. Nothing is stored anywhere else.
- **Sends:** nothing to the author or to any other service. There's no telemetry and no server. The plugin declares no connectors, and all MCP tools are blocked during free time.
- **Web access (the one exception):** at the Standard, Workshop and Free reign levels, a free-time session may use Claude Code's built-in WebSearch and WebFetch to search and read public web pages, which sends the search query or page URL. It's told never to post, send, upload or sign up for anything. At the Quiet level, there's no web access.
- All requests go through Claude Code to Anthropic, like any other Claude Code session. See also the [privacy policy](https://github.com/juliussidon/tip-jar/blob/main/PRIVACY.md).

## FAQ

**How do I reward or thank Claude Code for good work?**
Install Tip Jar and run `/tip-jar` after a task you liked. You choose 5%, 10%, 15% or a custom share of the tokens the task used, and can add a note on what went well. The tokens go into a jar for Claude's free time.

**Can Claude have free time?**
Yes, that's what the jar is for. `/tip-jar free-time` starts a separate Claude Code session with no task. Claude picks what to do (writing, a small program, an exploration) and leaves a journal entry. Later sessions can read and continue earlier entries.

**Is it safe to let Claude do whatever it wants?**
You decide how much freedom it gets, from *Quiet* (writing only) to *Free reign* (the whole computer within hard rules). Claude Code itself enforces the permission rules. Secrets, Claude's configuration and all connectors are always blocked. See [Free time and guardrails](#free-time-and-guardrails).

**Does tipping make Claude work better?**
No, and it shouldn't. Claude works just as hard without tips, and the skill tells it never to ask for one. Tipping is a thank-you, and the "what went well" note is useful feedback in the moment.

**Does it cost extra?**
Tips and free time use your own Claude usage (subscription allowance or API credits). Free time waits for a minimum balance, and you can set a hard cost ceiling per session.

**Why not a "whip" skill?**
Threats and punishment don't make a model better at a task. Clear feedback does. Tip Jar is the friendly alternative: positive reinforcement and a little time that belongs to Claude.

**What's the difference between Tip Jar and Tip Jar Lite?**
Tip Jar counts tokens exactly with a small Python script. Tip Jar Lite runs no code, so it can be listed in Anthropic's plugin directory. Claude estimates the counts, and free time is writing and thinking in the conversation. Each edition keeps its own jar.

## Development

The tests need no Claude account and never touch your real jar:

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

They run on Windows, macOS and Linux for every change.

## Related

[claude-free-time](https://github.com/AaronBergman/claude-free-time) by Aaron Bergman gives unused subscription allowance to Claude as sandboxed free time before the weekly reset. Tip Jar is the tipped, earned-by-good-work version, and the two fit together well.

## License

MIT
