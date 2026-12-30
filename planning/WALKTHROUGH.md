# Walkthrough: what we built and how it works

## The idea

A test is a small program that uses the real one and checks the answer. The 71 tests here run in about two seconds.
They run on every push, so a mistake shows up before anyone installs it.

## The test helpers: `tests/conftest.py`

A *fixture* is something a test asks for by name and gets ready-made. We have three:

- `tipjar` loads the script and gives it a **temporary home folder**. Without this, a test could change your real jar.
  It also replaces the command that starts programs with one that raises an alarm.
- `jar` is an empty folder.
- `run` calls the script like the command line does and returns the exit code (0 = fine, 1 = refused) and the JSON.

## Counting: `test_count.py`

Claude Code writes several log lines for one answer, each repeating the usage. Adding them up would count twice.
**Proof that the test works:** we changed the script to include cache reads, and exactly one test failed. Then we undid it.

## A damaged bank: `test_bank.py`

The old code said "if reading fails, use an empty bank". That is right when the file does *not exist*, and
destructive when it exists but is *broken*, because the next tip saves the empty bank over it.
Now only a missing file means "start fresh". The test also checks that the broken file is unchanged, byte for byte.

## Bad settings: `test_config.py`

Input is checked where it enters. `nan` ("not a number") is a nice trap: Python accepts it as a number, and every
comparison with it is false. That is why the check asks "is it inside the good range?" and not "is it outside?".

## Safety rules: `test_guardrails.py`

The script hands Claude Code two lists: allowed and blocked. **Blocked always wins.** So "block Documents, but allow
the jar in Documents" cannot be expressed. The old code silently dropped the block. Now Workshop refuses.
The list of secrets is written out again in the test on purpose. If it were imported, deleting a line from the
script would delete it from the test too, and nobody would notice.

## Where the jar lives: `test_jar_location.py`

This bug came from *thinking about* the rules, and no test with a stand-in could have found it, because the block is
inside Claude Code itself. Two tiny real sessions proved it. Lesson: stand-ins keep tests fast and free, but
at least one check has to use the real thing.

**Moving old jars** was harder than the bug itself. Our first version passed all its tests, and a reviewer still
found five ways it went wrong. For example, a jar you deleted came back from the old copy. What we do now:

1. Copy everything into a temporary folder.
2. Rename that folder at the very end. A rename happens completely or not at all, so there is never half a jar.
3. Leave a note in the old folder. That note is how the script remembers that the move is done.

## Paying for free time: `test_free_time.py`

Claude is replaced by a stand-in that answers, hangs or changes the bank meanwhile. After a timeout there is no final
report, so the script now chooses the session ID itself and can find that session's log afterwards.

## CI: `.github/workflows/tests.yml`

GitHub starts four fresh computers (Windows and Linux, each with Python 3.11 and 3.14) and runs the same command. Once a week it does the same on macOS.

## Check yourself

1. Why does the `tipjar` fixture replace the home folder?
2. Why is an automatic fallback dangerous for the bank but fine for a missing file?
3. Why is the list of secrets written twice?
4. What can a test with a stand-in for Claude never tell you?
