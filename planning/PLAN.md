# Tip Jar Quality Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Automated tests on three operating systems, and six reproduced bugs fixed.

**Architecture:** `tipjar.py` stays one file. Tests import it as a module and point it at a temporary folder. Claude itself is always replaced by a stand-in.

**Tech Stack:** Python, pytest, GitHub Actions.

**Spec:** `planning/SCOPE.md`

## Global Constraints

- `skills/tip-jar/scripts/tipjar.py` uses the Python standard library only.
- No test reads or writes the real home folder, and no test starts a real `claude`.
- Every error the script reports on purpose is JSON with an `error` key and exit code 1.
- CI runs Python 3.11 and 3.14 on ubuntu-latest and windows-latest for every push, and on macos-latest weekly and on demand.
- Do not push before Task 4 is done (it closes the safety gap).

## Review Focus

1. A transcript with a half-written last line: counting still works (Task 1).
2. `bank.json` valid JSON but not an object, for example `[]`: refused like a damaged file (Task 2).
3. Two sessions ending close together: the balance never goes below 0 (Task 5).
4. A jar path with spaces and umlauts: rules and files still work (Task 4).
5. `--max-usd nan`: refused, not stored (Task 3).

## How we work through it

For every task: Claude explains the idea, we look at the failing test together, fix it, then Julius explains it
back in one or two sentences. That sentence goes into `planning/NOTES.md`.

---

### Task 1: Test setup, counting tests, CI

**You will learn:** what a fixture is, and why a test should fail before it passes.

**Files:** Create `tests/conftest.py`, `tests/test_count.py`, `requirements-dev.txt`, `.github/workflows/tests.yml`

**Interfaces:**
- Produces: fixture `tipjar` (freshly imported module with `HOME` and `JAR_OVERRIDE` in `tmp_path`); fixture `run(*args) -> tuple[int, dict]` (exit code, parsed JSON) which calls `main()`; helper `write_transcript(path, entries: list[dict])`.

- [x] Write the fixtures and these tests:
  - `test_same_message_id_counted_once`: two assistant lines with id `m1` and output 10 then 25 count as 25.
  - `test_cache_reads_not_in_total`: input 100, cache write 50, cache read 9000, output 20 gives `tokens == 170`.
  - `test_newest_prompt_is_ignored`: with a task and then the `/tip-jar` call, only the task is counted.
  - `test_tips_are_5_10_15_percent`: 1000 tokens gives `{"5": 50, "10": 100, "15": 150}`.
  - `test_half_written_last_line`: a cut-off JSON line at the end does not change the result.
- [x] Run `python -m pytest -v`. Expected: 5 passed. These describe behaviour that already works.
- [x] Change `usage_tokens` and `summarize` to include cache reads for a moment, run again, expect `test_cache_reads_not_in_total` to FAIL, then undo it. This proves the test can catch something.
- [x] Add the workflow for the versions in Global Constraints. Commit `test: cover token counting, run tests in CI`.

### Task 2: A damaged bank is never overwritten (bug 1)

**You will learn:** why "fall back to a default" can be the dangerous choice.

**Files:** Modify `tipjar.py` (`load_json`, `load_bank`, `load_config`). Test `tests/test_bank.py`

- [x] Failing tests: `test_damaged_bank_is_refused` (cut-off JSON, then `deposit 100`: exit code 1, `error` names `bank.json`, file bytes unchanged) and `test_bank_that_is_a_list_is_refused` (`[]`, same expectations).
- [x] Passing test to keep: `test_missing_bank_starts_at_zero`.
- [x] `load_json(path, default)` returns the default only when the file does not exist. Unreadable or wrong type calls `fail(...)`.
- [x] Run, expect PASS. Commit `fix: never replace a damaged bank file`.

### Task 3: Bad settings get a clear answer (bugs 4, 5, 6)

**You will learn:** checking input at the edge of a program.

**Files:** Modify `tipjar.py` (`load_config`, `cmd_config`, `cmd_free_time`). Test `tests/test_config.py`

- [x] Failing tests:
  - `test_old_level_name_still_works`: config `{"level": "restricted"}`, then `config` gives `config.level == "quiet"`.
  - `test_bad_max_usd` with `abc`, `nan`, `-1`: exit code 1 and an `error`; config file unchanged.
  - `test_budget_must_be_positive` with `0` and `-5`: exit code 1 and an `error`.
- [x] Translate old names through `LEVEL_ALIASES` in `load_config()`. `--max-usd none` and `0` keep meaning "no ceiling".
- [x] Run, expect PASS. Commit `fix: validate budget, ceiling and level`.

### Task 4: The safety rules are tested (bug 2)

**You will learn:** testing a security promise, and why block rules beat allow rules.

**Files:** Modify `tipjar.py` (`level_settings`, `cmd_config`, `cmd_free_time`). Test `tests/test_guardrails.py`

- [x] Tests that must hold at every level: each entry of `SECRETS` is denied for Read and Edit; `mcp__*`, `bank.json`, `config.json` and `~/.claude/**` are denied; a protected folder with spaces and umlauts is denied.
- [x] Failing test `test_workshop_refused_when_jar_is_in_personal_folder`: jar in `HOME/Documents/jar`, level `workshop`, then `free-time --preview` gives exit code 1 and an `error` naming the folder. (Follows decision 1 in the spec; change it if Julius picks the warning.)
- [x] Apply the same check in `config --level workshop`, so setup says it early.
- [x] Remove one entry from `SECRETS`, see a test fail, undo. Pin the expected list in the test for this to work.
- [x] Commit `fix: refuse Workshop when the jar sits in a personal folder`.

### Task 5: Free time is paid for correctly (bug 3)

**You will learn:** replacing an expensive outside program with a stand-in.

**Files:** Modify `tipjar.py` (`cmd_free_time`). Test `tests/test_free_time.py`

- [x] First check that `claude --help` lists `--session-id`. If not, use the "usage unknown" path only.
- [x] Tests with `subprocess.run` replaced: `test_usage_is_deducted` (input 1000, output 500: balance falls by 1500), `test_balance_never_negative` (bank reduced to 200 while running, usage 1500: balance 0), `test_free_reign_needs_confirmation` (without the flag nothing is started).
- [x] Failing tests: `test_timeout_counts_from_transcript` (timeout, transcript holds 700 tokens: `spent == 700`) and `test_timeout_without_transcript` (`measured_tokens` is `null`, status `problem`, message says usage is unknown).
- [x] Calculate `spent` from the bank as reloaded after the session, not before it.
- [x] Commit `fix: account for sessions that time out`.

### Task 5b: Default jar outside `.claude` (bug 7, added while building)

- [x] Confirm with real sessions: same rules, jar inside `.claude` is refused, jar elsewhere works. A narrower rule list does not help.
- [x] Failing tests in `tests/test_jar_location.py`: new default, old jar copied once and kept, free time refused in any `.claude` folder.
- [x] Fix, then one real session in a throwaway jar.

### Task 5c: Independent review

- [x] A fresh reviewer tried to break the branch and answered "not ready": 5 important findings, mostly in the jar copy.
- [x] Fixed with failing tests first: copy also without a bank, no copy twice, failed copy explained, tip never half banked,
  strange session output, cost reported when the bank cannot be updated, safety tests made stricter.
- Left for later: a session timeout can take longer when `claude` is a `.cmd` file on Windows; wrong value types inside a
  valid `bank.json` give a Python error (nothing is changed); a session killed from outside is not deducted.

### Task 6: Release

- [x] README: tests badge, a short "Development" section, and wording that matches decisions 1 and 2.
- [x] Raise the version to 0.5.0.
- [ ] Push, wait for all six CI jobs to pass, merge, publish release notes.
