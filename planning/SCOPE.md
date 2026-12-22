# Scope: tests, CI and six bug fixes

Status: draft, waiting for Julius's approval. Written 2026-12-22 against commit b2b155b.

## Why

Tip Jar is the only public repo on the profile. It handles a "bank", starts unattended Claude sessions
and promises safety rules, but nothing checks automatically that any of it works. This project adds that
check and fixes what the first look already found.

## What is wrong today

All six were reproduced on 2026-12-22 in a throwaway folder, not guessed from reading.

| # | What happens | Why it matters |
|---|---|---|
| 1 | If `bank.json` is damaged, the next tip silently starts a new bank. 50,000 tokens became 100. | Data loss with no message |
| 2 | With the jar inside a personal folder such as Documents, the Workshop level no longer blocks edits to that whole folder. | README says personal folders are blocked |
| 3 | A free-time session that times out is recorded as costing 0 tokens. | README says actual usage is deducted |
| 4 | `--budget 0` means "spend everything", `--budget -5` is accepted. | Opposite of what was asked |
| 5 | `config.json` with the old level name `restricted` crashes `config`. | Setup cannot be opened |
| 6 | `--max-usd abc` crashes with a Python error instead of a JSON message. | The skill reads JSON, so it cannot explain the problem |

## Goals

- Tests for counting, bank, config, permission rules and the free-time flow.
- Tests run on every push, on Windows, macOS and Linux.
- The six bugs fixed, each with a test that failed first.
- A tests badge in the README and a release with notes.

## Not in scope

- New features, a rewrite, or splitting `tipjar.py` into several files.
- Starting real Claude sessions in tests. That would cost tokens and give different results each time.
- The Lite edition, which contains no code.

## Constraints

- The plugin stays standard-library only. `pytest` is for development.
- Tests never touch the real `~/.claude`. Every test uses a temporary folder.
- `docs/` is the public website of this repo, so planning files live in `planning/`.
- Nothing about bug 2 is published before the fix is released.

## Approaches considered

1. **pytest around the existing script (chosen).** Small change, readable tests, and the standard tool to know.
2. **Built-in `unittest`.** No extra install, but wordier, and less common in the jobs this supports.
3. **Split the script into modules first, then test.** Cleaner in the end, but changing untested code is the
   risky order. Tests first makes a later split safe.

## Decisions for Julius

1. **Bug 2.** Claude Code's block rules win over allow rules, so we cannot block Documents and still allow a jar
   inside it. Proposal: refuse Workshop in that case and say to move the jar. Alternative: allow it with a clear warning.
2. **Bug 3.** Proposal: count the tokens from the session's own transcript. If that is not possible, say
   "usage unknown" instead of 0.

## Done when

- Tests pass on all three systems and the badge is green.
- Breaking a safety rule on purpose makes a test fail.
- Julius can explain what each test group protects.
