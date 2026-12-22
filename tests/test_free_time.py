"""Free time: what is started, and what is paid for. Claude is always a stand-in here."""
import json
import os
import subprocess

import pytest

from conftest import assistant, user, write_transcript


@pytest.fixture
def fake_claude(tipjar, monkeypatch):
    """Replace the claude program. Returns a function that sets what it does."""
    monkeypatch.setattr(tipjar.shutil, "which", lambda name: "claude")
    calls = []

    def behave(action):
        def fake_run(cmd, **kwargs):
            calls.append(cmd)
            return action(cmd, **kwargs)
        monkeypatch.setattr(tipjar.subprocess, "run", fake_run)
        return calls
    return behave


def answers(**result):
    def action(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(result), stderr="")
    return action


def bank(jar):
    return json.loads((jar / "bank.json").read_text(encoding="utf-8"))


def test_usage_is_deducted(run, jar, fake_claude):
    run("deposit", 50000)
    fake_claude(answers(usage={"input_tokens": 1000, "output_tokens": 500, "cache_read_input_tokens": 9999}))
    code, result = run("free-time")
    assert (result["status"], result["spent"], result["balance"]) == ("done", 1500, 48500)
    assert bank(jar)["total_spent"] == 1500


def test_balance_never_negative(run, jar, fake_claude):
    run("deposit", 50000)

    def spend_elsewhere(cmd, **kwargs):  # a second session empties the jar meanwhile
        (jar / "bank.json").write_text('{"balance": 200}', encoding="utf-8")
        return answers(usage={"output_tokens": 1500})(cmd)
    fake_claude(spend_elsewhere)
    code, result = run("free-time")
    assert (result["spent"], result["balance"]) == (200, 0)


def session_id(cmd):
    return cmd[cmd.index("--session-id") + 1]


def test_timeout_counts_from_transcript(run, tipjar, fake_claude):
    run("deposit", 50000)

    def work_then_hang(cmd, **kwargs):
        write_transcript(tipjar_projects(tipjar) / (session_id(cmd) + ".jsonl"), [
            user("p1", "It is your free time"),
            assistant("m1", output_tokens=300), assistant("m2", output_tokens=400)])
        raise subprocess.TimeoutExpired(cmd, 1800)
    fake_claude(work_then_hang)
    code, result = run("free-time")
    assert (result["status"], result["spent"], result["balance"]) == ("problem", 700, 49300)


def tipjar_projects(tipjar):
    from pathlib import Path
    return Path(tipjar.HOME) / ".claude" / "projects" / "some-folder"


def test_timeout_without_transcript(run, tipjar, fake_claude):
    # Another session's log exists. Its tokens must not be charged to this one.
    write_transcript(tipjar_projects(tipjar) / "other-session.jsonl",
                     [user("p1", "Other work"), assistant("m1", output_tokens=9000)])
    run("deposit", 50000)

    def hang(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, 1800)
    fake_claude(hang)
    code, result = run("free-time")
    assert (result["status"], result["measured_tokens"], result["spent"]) == ("problem", None, 0)
    assert "unknown" in result["usage_note"]


def test_free_reign_needs_confirmation(run, jar, fake_claude):
    run("deposit", 50000)
    run("config", "--level", "free", "--i-understand")
    calls = fake_claude(answers(usage={"output_tokens": 1}))
    code, result = run("free-time")
    assert result["status"] == "needs_confirmation"
    assert calls == []
    run("free-time", "--confirm-free-reign")
    assert len(calls) == 1


def test_free_time_waits_for_the_minimum(run, fake_claude):
    run("deposit", 100)
    calls = fake_claude(answers(usage={"output_tokens": 1}))
    code, result = run("free-time")
    assert (result["status"], result["missing"], calls) == ("saving", 19900, [])


def test_session_uses_the_saved_rules(run, jar, fake_claude):
    run("deposit", 50000)
    calls = fake_claude(answers(usage={"output_tokens": 1}))
    run("free-time")
    cmd = calls[0]
    settings = cmd[cmd.index("--settings") + 1]
    assert os.path.normpath(settings) == os.path.normpath(jar / ".free-time" / "settings.json")
    assert cmd[cmd.index("--permission-mode") + 1] == "dontAsk"
    with open(settings, encoding="utf-8") as fh:
        assert "Read(~/.ssh/**)" in json.load(fh)["permissions"]["deny"]


@pytest.mark.parametrize("output", ["null", "[1, 2]", "not json", '{"usage": 5}'])
def test_strange_output_is_a_problem_not_a_crash(run, fake_claude, output):
    run("deposit", 50000)
    fake_claude(lambda cmd, **kwargs: subprocess.CompletedProcess(cmd, 0, stdout=output, stderr=""))
    code, result = run("free-time")
    assert (code, result["measured_tokens"], result["balance"]) == (0, None, 50000)


def test_bank_damaged_during_the_session_reports_the_cost(run, jar, fake_claude):
    run("deposit", 50000)

    def damage(cmd, **kwargs):
        (jar / "bank.json").write_text("{", encoding="utf-8")
        return answers(usage={"output_tokens": 1500})(cmd)
    fake_claude(damage)
    code, result = run("free-time")
    assert code == 1
    assert result["not_deducted_tokens"] == 1500


def test_nothing_from_the_users_own_setup_is_loaded(run, fake_claude):
    run("deposit", 50000)
    run("config", "--max-usd", "1.5")
    calls = fake_claude(answers(usage={"output_tokens": 1}))
    run("free-time")
    cmd = calls[0]
    assert "--strict-mcp-config" in cmd
    assert cmd[cmd.index("--setting-sources") + 1] == ""
    assert cmd[cmd.index("--permission-prompts") + 1] == "none"
    assert cmd[cmd.index("--max-budget-usd") + 1] == "1.5"


def test_free_reign_without_acknowledgement_never_starts(run, jar, fake_claude):
    run("deposit", 50000)
    (jar / "config.json").write_text('{"level": "free"}', encoding="utf-8")
    calls = fake_claude(answers(usage={"output_tokens": 1}))
    code, result = run("free-time", "--confirm-free-reign")
    assert (code, calls) == (1, [])
