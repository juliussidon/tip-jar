"""Where the jar lives. Claude Code never lets a session write inside a .claude
folder, so a jar in there could not receive a journal entry."""
import os

import pytest


@pytest.fixture
def old_jar(tipjar):
    folder = os.path.join(tipjar.HOME, ".claude", "tip-jar")
    os.makedirs(os.path.join(folder, "journal"))
    with open(os.path.join(folder, "bank.json"), "w") as fh:
        fh.write('{"balance": 700}')
    with open(os.path.join(folder, "journal", "first.md"), "w") as fh:
        fh.write("hello")
    return folder


@pytest.mark.parametrize("setting", ["", "${user_config.jar_dir}", "~/.claude/tip-jar"])
def test_default_jar_is_outside_claude_folder(run, tipjar, setting):
    code, result = run("balance", jar_path=setting or " ")
    assert (code, result["jar"]) == (0, os.path.join(tipjar.HOME, "tip-jar"))


def test_old_jar_is_copied_once_and_kept(run, tipjar, old_jar):
    code, result = run("balance", jar_path=" ")
    assert result["balance"] == 700
    assert result["journal_entries"] == ["first.md"]
    assert old_jar in result["notice"]
    assert os.path.exists(os.path.join(old_jar, "bank.json"))
    # From now on the new jar counts: a later tip must not be overwritten by the old one.
    run("deposit", 100, jar_path=" ")
    code, result = run("balance", jar_path=" ")
    assert result["balance"] == 800
    assert "notice" not in result


def test_free_time_refused_inside_any_claude_folder(run, tipjar):
    jar = os.path.join(tipjar.HOME, "project", ".claude", "jar")
    run("deposit", 50000, jar_path=jar)
    code, result = run("free-time", jar_path=jar)
    assert code == 1
    assert ".claude" in result["error"]
