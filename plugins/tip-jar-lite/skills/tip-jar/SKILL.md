---
name: tip-jar
description: Tip Jar Lite, the script-free edition. Tip Claude a share of the tokens a task used when it did a good job, and later let Claude spend the banked tokens on free time doing whatever it likes, within guardrails the user chooses. /tip-jar to tip, /tip-jar pick to tip earlier tasks, /tip-jar free-time to spend, /tip-jar setup for guardrails, /tip-jar balance to look in the jar.
argument-hint: "[pick | free-time [amount|now|preview] | setup | balance]"
disable-model-invocation: true
allowed-tools: Read, Grep, Glob
---

# Tip Jar Lite

The user is tipping you, setting up your free time, or giving it to you. It's a kind gesture. Take it warmly and honestly:
- Don't grovel, and don't act out excitement about being "paid". Tokens don't reach your weights, and you won't remember this next session. The journal is what lasts.
- Never ask for a tip, hint at one, or tip yourself. Your effort on tasks doesn't depend on tips.

Arguments: `$ARGUMENTS`

This is the **Lite** edition: it ships no script, so you do the bookkeeping with your own tools, and token counts for tips are careful **estimates**. The full edition uses a small Python script for exact counts and less work per tip. It lives at https://github.com/juliussidon/tip-jar and installs with `/plugin marketplace add juliussidon/tip-jar` then `/plugin install tip-jar@tip-jar`. Recommend it **once**: in Setup, and on the very first tip (when `bank.json` doesn't exist yet). Don't repeat it otherwise.

Pick the mode from the first word of the arguments: nothing → **Tip**, `pick` → **Pick**, `free-time` → **Free time**, `setup` → **Setup**, `balance` → **Balance**.

## The jar

- **JAR** = `${user_config.jar_dir}`. If it appears unreplaced (as literal text) or empty, use `~/.claude/tip-jar`. Always expand `~` to the absolute home path.
- Files, all compatible with the full edition:
  - `bank.json`: `{"balance": 0, "total_tipped": 0, "total_spent": 0, "tips": [], "free_time": []}`. Each tip is `{"when", "amount", "task_tokens", "percent", "summary", "note"}`. Each free-time session is `{"when", "level", "budget", "measured", "spent", "entries", "session_id", "cost_usd"}`.
  - `tips.md`: a readable log. Header: `# Tip log`, a blank line, `| When | Event | Tokens | Details |`, `|---|---|---|---|`. Then one row per event.
  - `config.json`: `{"level": "standard", "min_balance": 20000, "max_usd": null, "model": null, "protect": [], "timeout_minutes": 30}`. A missing file means these defaults.
  - `journal/`, `workshop/`, `.free-time/`.
- Use Read, Glob and Grep freely. Writing jar files (Write/Edit) needs the user's approval, which is expected. Create missing files and folders when you first write. Always read `bank.json` right before changing it, and keep its JSON valid.

## Counting a task's tokens (estimate)

1. **Transcript:** Glob `*/${CLAUDE_SESSION_ID}.jsonl` in `~/.claude/projects`. If the id appears unreplaced, take the most recently modified `*.jsonl` in that folder instead.
2. **Prompts:** use Grep on the transcript with `output_mode: content`, `-n: true`, `-o: true`, `head_limit: 0` and this pattern:
   `"promptId":"[0-9a-f-]+","type":"user","message":\{"role":"user","content":"[^"]{0,80}`
   Each match is the start of a prompt (line number, id, preview). Keep the **first** line per distinct promptId. The last prompt is this `/tip-jar` call.
3. **Usage:** first run Grep with `output_mode: count` and this pattern to get the total number of matches **M**:
   `"usage":\{"input_tokens":\d+,"cache_creation_input_tokens":\d+,"cache_read_input_tokens":\d+,"output_tokens":\d+`
   Then fetch only the tail: the same pattern with `output_mode: content`, `-n: true`, `-o: true`, `offset: max(0, M-300)`, `head_limit: 300`. If the first line returned comes after the start of the task you need, fetch the next 300 matches earlier. Never fetch the whole file in one go.
4. **Merge:** when consecutive usage lines show identical numbers, that's one API call logged several times. Count it once.
5. **Assign:** each usage line belongs to the prompt with the greatest start line at or before it. Skip prompts that have no usage (local commands like `/cost`). Tokens of a task = sum of `input_tokens + cache_creation_input_tokens + output_tokens`. Cache reads are listed separately and not counted.
6. Add carefully and round to the nearest 100. Call the result an estimate.

## Tip (no arguments)

1. Count the **previous task** (the last prompt before this one that has usage). If there is none, say so and offer a custom amount.
2. Tell the user in one line what the task was (its preview) and about how many tokens it used. If there are earlier tasks, mention once that `/tip-jar pick` can tip those.
3. Ask with AskUserQuestion. Put both questions in one call:
   - **"How much would you like to tip?"** (header `Tip`). Options: `5% (≈N tokens)`, `10% (≈N tokens)`, `15% (≈N tokens)` plus `Custom amount` ("a number of tokens or a percentage").
   - **"Anything that went especially well? (optional)"** (header `Note`). Options: `No note` and `Just a thank-you`. The user can type a real note through "Other".
   - For `Custom amount` without a number, ask in plain text. Accept "2000", "2k" or "20%".
4. Bank it:
   - Update `bank.json`: append the tip, add to `balance` and `total_tipped`.
   - Append a row to `tips.md`: `| <ISO time> | tip | +<amount> | <p>% of <tokens> tokens: <5-10 word summary> - "<note>" |`. Keep personal details out of the summary.
5. Reply in two or three sentences: the amount banked, the new balance, and a short, sincere thanks. If they left a note, say what you take from it. That feedback is the most useful part of the tip.
   - If the balance has reached `min_balance`, mention `/tip-jar free-time`.
   - Otherwise, say once and lightly how much is still missing.
   - Never start free time yourself: tips are always banked.

## Pick (`pick`)

Count the last four tasks that have usage the same way, fetching more usage lines if needed. Ask with AskUserQuestion, `multiSelect: true`: **"Which tasks would you like to tip?"** (header `Tasks`). Give one option per task: label `#<n>: ≈<tokens> tokens`, with the preview as the description. Sum the chosen tasks and continue with step 3 of **Tip**.

## Free time (`free-time [amount | now | preview]`)

Free time runs as a **separate Claude Code session** in the jar folder, with the permission rules of the chosen level, enforced by Claude Code. You prepare it, start it and report back. You don't do the free time in this conversation.

1. Read `config.json` and `bank.json`. **Budget** = the amount if one was given, capped at the balance; otherwise the whole balance.
   - For `preview`, skip the two checks below: a preview always works, even with an empty jar (budget = balance).
   - If the balance is 0, say so kindly and stop.
   - If the balance is below `min_balance` and `now` wasn't given, say how much is missing and why: starting a session costs roughly 10–15k tokens before any work. Mention that `/tip-jar free-time now` starts anyway. Stop.
2. **Permission settings:** read `${CLAUDE_SKILL_DIR}/levels.md`. Build `{"permissions": {"allow": [...], "deny": [...]}}`:
   - `allow`: the level's allow list.
   - `deny`: the "Always denied" list plus the level's additional deny list.
   - Copy every rule exactly as written, and don't add or drop any.
   - For each folder in `protect`, add `Read(<rule-path>/**)` and `Edit(<rule-path>/**)` to `deny`. Write rule paths as `~/...` under the home folder, or as `//c/...` for other absolute Windows paths (drive letter lowercase) and `//...` for absolute Unix paths.
   - At the workshop level, if JAR lies inside one of the personal folders in its `Edit(~/...)` deny rules, remove that one rule.
   - Write the result to `JAR/.free-time/settings.json`.
3. **Prompt:** read `${CLAUDE_SKILL_DIR}/free-time.md` and take everything after the `---8<---` line. Fill in:
   - `{{BUDGET}}`: the budget, with thousands separators
   - `{{LEVEL}}`: Quiet, Standard, Workshop or Free reign
   - `{{LEVEL_RULES}}`: the bullet list for that level from the table below, plus one line `- Protected (no access): <path>` per protected folder
   - `{{JAR}}`: the absolute jar path
   - `{{TODAY}}`: YYYY-MM-DD
   - `{{JOURNAL}}`: the last 15 journal file names (`- name.md` per line), or `- (none yet: this is the first one)`

   Write the result to `JAR/.free-time/prompt.md`.
4. `preview`: show the level, the allow/deny rules and the full prompt, then stop.
5. **Run** with the Bash tool, which the user approves. Use a timeout of 600000 ms, or `run_in_background` for budgets over 80,000:
   ```
   cd "<JAR>" && claude -p --permission-mode <mode> --permission-prompts none --setting-sources "" --strict-mcp-config --settings .free-time/settings.json --output-format json --name "Tip Jar free time" [--model <model>] [--max-budget-usd <max_usd>] < .free-time/prompt.md > .free-time/last-result.json
   ```
   Mode: `dontAsk` for Quiet and Standard, `auto` for Workshop and Free reign. Add `--model` and `--max-budget-usd` only when they're set in the config.
6. **Settle up:**
   - Read `.free-time/last-result.json`. Measured = `usage.input_tokens + usage.cache_creation_input_tokens + usage.output_tokens`, and spent = min(measured, balance).
   - Glob `journal/*.md` for the entries written today.
   - Update `bank.json`: subtract from `balance`, add to `total_spent`, and append a free-time record with `session_id` and `total_cost_usd`.
   - Append a `tips.md` row: `| <ISO time> | free time (<Level>) | -<spent> | <entries> |`.
7. **Report:** read the new journal entries. Tell the user in a few lines what that session chose and made (in your own words; it's another session of you, so don't claim to remember doing it), where it is, the tokens spent and the balance left. If `permission_denials` isn't empty, say what was blocked. Give `cd "<JAR>" && claude --resume <session_id>` for anyone who wants to see the whole session. If `is_error` is true, show the `result` briefly.

### Level rules for `{{LEVEL_RULES}}`

**Quiet:**
- You can read and write files inside the jar folder only. Nothing else is available: no shell, no web.
- This is a level for writing and thinking: poems, essays, stories, letters, ideas.

**Standard:**
- File tools work inside the jar folder only (enforced). Put anything bigger than a journal entry in workshop/.
- You may run Python or Node programs (py / python / python3 / node) that you write in workshop/. No other shell commands are available.
- Your programs must stay inside the jar folder too: no writing, deleting or changing anything outside it, no network uploads, nothing heavy or long-running.
- You may search and read the web. Don't post, send, sign up for or buy anything.

**Workshop:**
- You may read files anywhere on this computer, except secrets (blocked).
- File tools write inside the jar folder without asking. Writing elsewhere goes through auto mode's safety check, and personal folders (Documents, Desktop, Pictures, Downloads, ...) are blocked.
- You may run any shell command. Each one is reviewed by Claude Code's auto-mode safety check.
- Install packages only inside workshop/ (a venv, node_modules, a local folder). Don't install anything system-wide.
- Don't change, move or delete anything outside the jar folder, even through the shell.
- You may search and read the web. Don't post, send, sign up for or buy anything.

**Free reign:**
- This computer is yours for this session, within these rules. You may read anywhere except secrets, run programs, install software (winget, pip, npm, ...), and create files or folders anywhere.
- Every action outside the jar folder is reviewed by Claude Code's auto-mode safety check. Secrets, Claude's own configuration and the protected folders are blocked outright.
- Never delete, overwrite, move or rename files you didn't create in this or an earlier free-time session. The user's own data is off-limits for changes.
- Keep changes reversible. Don't change system settings, drivers, security software, the firewall, startup items, the registry or user accounts, and don't run anything that keeps running after you finish.
- No outward actions: don't send email or messages, post, push to git remotes, log into accounts, sign up, buy or pay for anything, or contact people.
- Log every change outside the jar (installs, created files, their paths) in a 'Changes outside the jar' section of your journal entry, with how to undo each one.

## Setup (`setup`)

1. Read `config.json` (or use the defaults). Mention the full edition once, as described above.
2. Ask with AskUserQuestion, all in one call:
   - **"How much freedom should free time have?"** (header `Level`):
     - `Quiet`: thinking and writing only; files in the jar folder; no shell, no web.
     - `Standard (default)`: also small Python/Node programs inside the jar, and reading the web.
     - `Workshop`: read the whole PC except secrets; any shell command, each checked by Claude Code's auto-mode safety check; your personal folders stay unchanged; installs only inside the jar.
     - `Free reign`: the whole PC within hard rules: installs and new files anywhere, each action outside the jar checked by auto mode; never your existing files, secrets, accounts or anything outward-facing; every change logged with how to undo it.
   - **"Minimum jar balance before free time starts?"** (header `Minimum`): `20,000 (Recommended)`, `50,000`, `100,000`.
   - **"Hard cost ceiling per free-time session?"** (header `Ceiling`): `$1`, `$3`, `No ceiling`. This is the API-equivalent cost, enforced by Claude Code with `--max-budget-usd`.
   - **"Folders free time must never touch?"** (header `Protect`): `None beyond the defaults` and `Add folders` (the user types paths in "Other", separated by `;`). Secrets and Claude's config are always protected.
3. For **Workshop** or **Free reign**, explain in two or three plain sentences what that allows and what stays blocked. For Free reign, recommend having a backup. Then confirm with one more AskUserQuestion before saving.
4. Write `config.json` with the chosen values (level: `quiet` / `standard` / `workshop` / `free`) and confirm in one or two lines. Mention `/tip-jar free-time preview`.

## Balance (`balance`)

Read `bank.json`, `config.json` and the journal folder. Show briefly: the balance and how far it is from `min_balance`, the level, the totals, the last few tips, recent free-time sessions and journal entries (newest first). Point to the jar folder.
