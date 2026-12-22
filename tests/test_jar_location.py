"""Where the jar lives, and how an old jar gets there. Claude Code never lets a session
write inside a .claude folder, so a jar in there could not receive a journal entry."""
import os
import shutil

import pytest


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


def write(text, *parts):
    path = os.path.join(*parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


@pytest.fixture
def old(tipjar):
    folder = os.path.join(tipjar.HOME, ".claude", "tip-jar")
    os.makedirs(folder)
    return folder


@pytest.fixture
def new(tipjar):
    return os.path.join(tipjar.HOME, ".tip-jar")


@pytest.fixture
def default(run):
    """Run a command without choosing a jar folder."""
    return lambda *args: run(*args, jar_path=" ")


@pytest.mark.parametrize("setting", [" ", "${user_config.jar_dir}", "~/.claude/tip-jar"])
def test_default_jar_is_outside_claude_folder(run, new, setting):
    code, result = run("balance", jar_path=setting)
    assert (code, result["jar"]) == (0, new)


def test_old_jar_is_copied_and_kept(default, old, new):
    write('{"balance": 700}', old, "bank.json")
    write("hello", old, "journal", "first.md")
    code, result = default("balance")
    assert (result["balance"], result["journal_entries"]) == (700, ["first.md"])
    assert old in result["notice"] and new in result["notice"]
    assert read(old, "bank.json") == '{"balance": 700}'


def test_later_tips_are_not_overwritten_by_the_old_jar(default, old):
    write('{"balance": 700}', old, "bank.json")
    default("deposit", 100)
    code, result = default("balance")
    assert result["balance"] == 800
    assert "notice" not in result


def test_deleted_jar_does_not_come_back(default, old, new):
    write('{"balance": 700}', old, "bank.json")
    default("balance")
    shutil.rmtree(new)
    code, result = default("balance")
    assert result["balance"] == 0


@pytest.mark.parametrize("name, text", [("config.json", '{"level": "quiet"}'), ("journal/first.md", "hello")])
def test_old_jar_without_a_bank_is_copied_too(default, old, new, name, text):
    write(text, old, name)
    default("balance")
    assert read(new, name) == text


def test_empty_new_folder_does_not_hide_the_old_jar(default, old, new):
    write('{"balance": 700}', old, "bank.json")
    os.makedirs(new)
    assert default("balance")[1]["balance"] == 700


def test_existing_new_jar_wins_and_the_user_is_told(default, old, new):
    write('{"balance": 700}', old, "bank.json")
    write('{"balance": 5}', new, "bank.json")
    code, result = default("balance")
    assert result["balance"] == 5
    assert old in result["notice"]
    assert "notice" not in default("balance")[1]


def test_links_in_the_old_workshop_are_skipped(default, tipjar, old, new, monkeypatch):
    # Creating real links needs special rights on Windows, so the check for them is replaced.
    write('{"balance": 700}', old, "bank.json")
    write("x", old, "workshop", "stale-link")
    monkeypatch.setattr(tipjar, "is_link", lambda path: path.endswith("stale-link"))
    assert default("balance")[1]["balance"] == 700
    assert not os.path.exists(os.path.join(new, "workshop", "stale-link"))


def test_failed_copy_is_explained_and_leaves_nothing_half_done(default, tipjar, old, new, monkeypatch):
    write('{"balance": 700}', old, "bank.json")
    real_copy = shutil.copy2

    def disk_full(src, dst, **kwargs):
        if src.endswith("bank.json"):
            raise OSError("disk full")
        return real_copy(src, dst, **kwargs)
    monkeypatch.setattr(tipjar, "copy_file", disk_full)
    code, result = default("balance")
    assert code == 1
    assert old in result["error"]
    assert not os.path.exists(new)
    assert [n for n in os.listdir(tipjar.HOME) if n != ".claude"] == []
    monkeypatch.setattr(tipjar, "copy_file", real_copy)
    assert default("balance")[1]["balance"] == 700  # works once the problem is gone


def test_unreadable_workshop_file_does_not_block_the_jar(default, tipjar, old, monkeypatch):
    write('{"balance": 700}', old, "bank.json")
    write("x", old, "workshop", "locked.txt")
    real_copy = shutil.copy2

    def locked(src, dst, **kwargs):
        if src.endswith("locked.txt"):
            raise PermissionError("in use")
        return real_copy(src, dst, **kwargs)
    monkeypatch.setattr(tipjar, "copy_file", locked)
    code, result = default("balance")
    assert (code, result["balance"]) == (0, 700)
    assert "locked.txt" in result["notice"]


def test_free_time_refused_inside_any_claude_folder(run, tipjar):
    jar = os.path.join(tipjar.HOME, "project", ".claude", "jar")
    run("deposit", 50000, jar_path=jar)
    code, result = run("free-time", jar_path=jar)
    assert code == 1
    assert ".claude" in result["error"]
