---
name: tip-jar
description: Tip Claude a share of the tokens the last task used when it did a good job, and later let Claude spend the banked tokens on free time doing whatever it likes. Use /tip-jar to tip, /tip-jar free-time to spend, /tip-jar balance to look in the jar.
argument-hint: "[free-time [amount] | balance]"
disable-model-invocation: true
allowed-tools: Bash(python3 *), Bash(python *), Bash(py *), Read, Write, Glob
---

# Tip Jar

The user is tipping you or giving you free time. This is a kind gesture. Take it warmly and honestly:
- Don't grovel, and don't act out excitement about being "paid". Tokens don't reach your weights, and you won't remember this next session. The journal is what lasts.
- Never ask for a tip, hint at one, or tip yourself. Your effort on tasks doesn't depend on tips.

Arguments: `$ARGUMENTS`

## Running the helper

Every step uses one stdlib-only script. Use the first command that works on this machine and keep using it:

```
py -3 "${CLAUDE_SKILL_DIR}/scripts/tipjar.py" <subcommand>     # Windows
python3 "${CLAUDE_SKILL_DIR}/scripts/tipjar.py" <subcommand>   # macOS / Linux
python "${CLAUDE_SKILL_DIR}/scripts/tipjar.py" <subcommand>
```

Below, that command is written as `tipjar`. Every subcommand prints JSON. The session id is `${CLAUDE_SESSION_ID}`. If it shows up unreplaced (as literal text), leave out `--session`; the script then falls back to the newest transcript.

## Mode 1: tip (no arguments)

1. Run `tipjar count --session ${CLAUDE_SESSION_ID}`. It sums the API usage of the **previous prompt** in this session (the task that was just finished), counting input + cache writes + output. Cache reads are listed separately and not counted.
   - If `tokens` is 0, say there's no finished task in this session to tip on. Offer a custom amount instead.
2. Tell the user in one line what the task was (`prompts[].prompt`) and how many tokens it used.
3. Ask with AskUserQuestion. Put both questions in one call:
   - **"How much would you like to tip?"** (header `Tip`). Options: `5% (N tokens)`, `10% (N tokens)`, `15% (N tokens)` with N from `tips`, plus `Custom amount` ("a number of tokens or a percentage").
   - **"Anything that went especially well? (optional)"** (header `Note`). Options: `No note` and `Just a thank-you`. The user can type a real note through "Other".
   - If they picked `Custom amount` and didn't type a number, ask for one in plain text. Accept a number of tokens ("2000", "2k") or a percent ("20%").
4. Bank it: `tipjar deposit <amount> --task-tokens <tokens> --percent <p> --summary "<5-10 word summary of the task>" --note "<note or empty>"`. Leave out `--percent` for a fixed custom amount. Keep personal details out of the summary.
5. Reply in two or three sentences: the amount banked, the new balance, and a short, sincere thanks. If they left a note, say what you take from it. That feedback is the most useful part of the tip. Mention that `/tip-jar free-time` spends the jar. Don't start free time yourself: tips are always banked.

## Mode 2: free-time [amount]

1. Run `tipjar balance`. If the balance is 0, say so kindly and stop.
2. Budget = `amount` if given (capped at the balance), otherwise the whole balance.
3. Read `${CLAUDE_SKILL_DIR}/free-time.md` and follow it. It's your time.
4. When you're done, measure what you actually used: `tipjar count --session ${CLAUDE_SESSION_ID} --current`. Then run `tipjar spend <tokens> --entry <journal file name> --title "<title>"`. The script won't take more than the balance.
5. End with a short note to the user: what you made, where it is, tokens spent, and the balance left.

## Mode 3: balance

Run `tipjar balance` and show it briefly: balance, total tipped and spent, the last few tips, and the journal entries (newest first). Point to the jar folder.
