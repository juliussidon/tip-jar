---
name: tip-jar
description: Tip Claude a share of the tokens a task used when it did a good job, and later let Claude spend the banked tokens on free time doing whatever it likes, within guardrails the user chooses. /tip-jar to tip, /tip-jar pick to tip earlier tasks, /tip-jar free-time to spend, /tip-jar setup for guardrails, /tip-jar balance to look in the jar.
argument-hint: "[pick | free-time [amount|now|preview] | setup | balance]"
disable-model-invocation: true
allowed-tools: Read, Grep, Glob
---

# Tip Jar

The user is tipping you, setting up your free time, or giving it to you. It's a kind gesture. Take it warmly and honestly:
- Don't grovel, and don't act out excitement about being "paid". Tokens don't reach your weights, and you won't remember this next session. The journal is what lasts.
- Never ask for a tip, hint at one, or tip yourself. Your effort on tasks doesn't depend on tips.

Arguments: `$ARGUMENTS`

## Running the helper

Every step uses one stdlib-only script. Use the first command that works on this machine and keep using it:

```
py -3 "${CLAUDE_SKILL_DIR}/scripts/tipjar.py" --jar "${user_config.jar_dir}" <subcommand>     # Windows
python3 "${CLAUDE_SKILL_DIR}/scripts/tipjar.py" --jar "${user_config.jar_dir}" <subcommand>   # macOS / Linux
python "${CLAUDE_SKILL_DIR}/scripts/tipjar.py" --jar "${user_config.jar_dir}" <subcommand>
```

Below, that command (including `--jar`) is written as `tipjar`. Always pass `--jar` exactly as shown: it is the jar folder the user configured for the plugin, and the script falls back to `~/.tip-jar` when it is empty or appears unreplaced. Every subcommand prints JSON. If the output has a `notice`, pass it on to the user once. If it has an `error`, tell the user what it says and stop; never repair, rename or delete jar files yourself. The session id is `${CLAUDE_SESSION_ID}`. If it shows up unreplaced (as literal text), leave out `--session`; the script then falls back to the newest transcript.

Pick the mode from the first word of the arguments: nothing → **Tip**, `pick` → **Pick**, `free-time` → **Free time**, `setup` → **Setup**, `balance` → **Balance**.

## Tip (no arguments)

1. Run `tipjar count --session ${CLAUDE_SESSION_ID}`. It sums the API usage of the **previous prompt** in this session (the task that was just finished), counting input + cache writes + output. Cache reads are listed separately and not counted.
   - If `tokens` is 0, say there's no finished task in this session to tip on. Offer a custom amount instead.
2. Tell the user in one line what the task was (`prompts[].prompt`) and how many tokens it used. If `earlier_tasks_available` > 0, mention once that `/tip-jar pick` can tip earlier tasks.
3. Ask with AskUserQuestion. Put both questions in one call:
   - **"How much would you like to tip?"** (header `Tip`). Options: `5% (N tokens)`, `10% (N tokens)`, `15% (N tokens)` with N from `tips`, plus `Custom amount` ("a number of tokens or a percentage").
   - **"Anything that went especially well? (optional)"** (header `Note`). Options: `No note` and `Just a thank-you`. The user can type a real note through "Other".
   - If they picked `Custom amount` and didn't type a number, ask for one in plain text. Accept a number of tokens ("2000", "2k") or a percent ("20%").
4. Bank it: `tipjar deposit <amount> --task-tokens <tokens> --percent <p> --summary "<5-10 word summary of the task>" --note "<note or empty>"`. Leave out `--percent` for a fixed custom amount. Keep personal details out of the summary.
5. Reply in two or three sentences: the amount banked, the new balance, and a short, sincere thanks. If they left a note, say what you take from it. That feedback is the most useful part of the tip.
   - If `free_time_ready` is true, mention that `/tip-jar free-time` spends the jar.
   - Otherwise, say how much is still needed to reach `free_time_minimum`, once and lightly, not as a request.
   - Don't start free time yourself: tips are always banked.

## Pick (`pick`): tip one or more earlier tasks

1. Run `tipjar count --session ${CLAUDE_SESSION_ID} --list 4`. Index 1 is the most recent task.
2. Ask with AskUserQuestion, `multiSelect: true`: **"Which tasks would you like to tip?"** (header `Tasks`). Give one option per task: label `#<index>: <tokens> tokens`, description = the prompt preview.
3. Run `tipjar count --session ${CLAUDE_SESSION_ID} --pick <indexes, comma-separated>`, then continue with step 3 of **Tip** using its `tokens` and `tips`.

## Free time (`free-time [amount | now | preview]`)

Free time runs as a **separate Claude Code session** that the script starts in the jar folder. Its permissions are set by the level the user chose in setup, and Claude Code enforces them. You don't do the free time in this conversation. You start it and report back.

1. `preview`: run `tipjar free-time --preview`. Show the level, the permission rules (allow/deny) and the full `prompt` (the exact text the free-time session receives), then stop. If `warning` is set, show it first, as a quote.
2. Otherwise run `tipjar free-time [--budget <amount>] [--force if "now" was given]` with a Bash timeout of 600000 ms. For budgets over 80,000 tokens, use `run_in_background` and wait for the notification.
   - `status: "saving"`: the jar is below the minimum. Say how much is missing and why (startup costs about 10–15k tokens). Mention that `/tip-jar free-time now` starts anyway. Stop.
   - `status: "empty"`: say so kindly and stop.
   - `status: "needs_confirmation"` (Free reign, every session): show the `warning` word for word as a quote (it starts with **⚠ This can change your system**), plus the budget. Then ask with AskUserQuestion: **"Start this Free reign session?"** (header `Confirm`). Options: `Yes, start Free reign` ("I have a backup and accept the risk") and `No, don't start` (description: "Nothing is spent. Choose another level with /tip-jar setup."). Only if the user picks `Yes, start Free reign`, run the same command again with `--confirm-free-reign`. Never add that flag on your own, and never carry a confirmation over from an earlier session or message.
3. When it finishes, read the journal entries it lists. Then tell the user in a few lines: what that session chose and made (in your own words; it's another session of you, so don't claim to remember doing it), where it is, the measured tokens spent and the balance left. If `denied_actions` isn't empty, say what was blocked. Mention `resume_hint` for anyone who wants to see the whole session.
4. If the status is `problem`, show `stderr` and `claude_said` briefly. If `usage_note` is set, pass it on.

## Setup (`setup`)

1. Run `tipjar config` with no flags to see the current settings.
2. Ask with AskUserQuestion, all in one call:
   - **"How much freedom should free time have?"** (header `Level`):
     - `Quiet`: thinking and writing only; files in the jar folder; no shell, no web.
     - `Standard (default)`: also small Python/Node programs inside the jar, and reading the web.
     - `Workshop`: read the whole PC except secrets; any shell command, each checked by Claude Code's auto-mode safety check; your personal folders stay unchanged; installs only inside the jar.
     - `Free reign`: the whole PC within hard rules: installs and new files anywhere, each action outside the jar checked by auto mode; never your existing files, secrets, accounts or anything outward-facing; every change logged with how to undo it.
   - **"Minimum jar balance before free time starts?"** (header `Minimum`): `20,000 (Recommended)`, `50,000`, `100,000`.
   - **"Hard cost ceiling per free-time session?"** (header `Ceiling`): `$1`, `$3`, `No ceiling`. This is the API-equivalent cost, enforced by Claude Code with `--max-budget-usd`.
   - **"Folders free time must never touch?"** (header `Protect`): `None beyond the defaults` and `Add folders` (the user types paths in "Other", separated by `;`). Secrets, Claude's config and the Tip Jar itself are always protected.
3. For **Workshop**, explain in two or three plain sentences what that allows and what stays blocked, then confirm with one more AskUserQuestion before saving.
4. Save: `tipjar config --level <quiet|standard|workshop|free> --min-balance <n> --max-usd <amount|none> [--protect "<path1>" "<path2>"]`.
   - **Free reign** answers `status: "needs_acknowledgement"` with a `warning`. Show it word for word as a quote (it starts with **⚠ This can change your system**). Then ask with AskUserQuestion: **"Enable Free reign?"** (header `Free reign`). Options: `I understand, enable it` ("I have a current backup and accept that this session may change my system") and `No, pick another level`.
   - Only after `I understand, enable it`, run the same command again with `--i-understand`. Never add that flag on your own.
   - Tell the user that every Free reign session will still ask for its own confirmation.
5. Confirm in one or two lines and mention `/tip-jar free-time preview`.

## Balance (`balance`)

Run `tipjar balance` and show it briefly: the balance and how far it is from `free_time_minimum`, the level, the totals, the last few tips, recent free-time sessions and journal entries (newest first). Point to the jar folder.
