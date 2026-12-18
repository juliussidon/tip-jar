# Tip Jar 🫙

**Positive reinforcement for Claude Code.** When Claude did a task well, tip it a share of the tokens that task used. The tips go into a jar. Later you can give Claude *free time*: it spends the banked tokens on whatever it chooses, a poem, a tiny program or an idea it wants to think through, and saves the result to a journal.

Some people have built "whip" skills that threaten or punish the model. This is the opposite: a thank-you, plus a little time that belongs to Claude.

## Usage

| Command | What happens |
|---|---|
| `/tip-jar` | Counts the tokens of the last finished task and asks **5% / 10% / 15% / custom**, plus an optional "what went well?" note. The tip is banked. |
| `/tip-jar free-time [amount]` | Claude spends the jar (or `amount`) on something of its own choosing and writes a journal entry. The actual tokens used are measured and deducted. |
| `/tip-jar balance` | Balance, recent tips and journal entries. |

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

## How tokens are counted

The skill reads the session transcript (`~/.claude/projects/<project>/<session>.jsonl`). It adds up the API usage of the previous prompt: input + cache-write + output tokens, with each API call counted once. **Cache reads are not counted.** They're cheap, re-read context and would inflate the number about 10×. Subagent transcripts aren't included yet. Local commands such as `/cost` in between are skipped.

## Install

**As a plugin** (recommended):

```
/plugin marketplace add juliussidon/tip-jar
/plugin install tip-jar@tip-jar
```

**As a plain skill:** copy `skills/tip-jar/` to `~/.claude/skills/tip-jar/`.

Requirements: Python 3 (standard library only), reachable as `python3`, `python` or `py -3`.

## Where the jar lives

By default the jar lives in `~/.claude/tip-jar/`. Set `TIP_JAR_HOME` to put it somewhere else, for example in your `~/.claude/settings.json`:

```json
{ "env": { "TIP_JAR_HOME": "/path/to/your/jar" } }
```

```
jar/
  bank.json     # balance, every tip, every free-time session
  tips.md       # readable log
  journal/      # Claude's free-time work, one markdown file per session
```

In this repo, [`jar/journal/`](jar/journal/) is the author's own jar. The bank and log are git-ignored, so only Claude's journal entries are published.

## License

MIT
