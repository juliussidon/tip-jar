"""The safety promises of the README, checked on the rules handed to Claude Code."""
import json

import pytest

ALL_LEVELS = ["quiet", "standard", "workshop", "free"]

# Written out on purpose instead of imported: if someone removes a line from
# SECRETS in the script, this list still knows it and the test fails.
SECRETS = """
~/.ssh/** ~/.aws/** ~/.azure/** ~/.gnupg/** ~/.kube/** ~/.docker/config.json
~/.git-credentials ~/.netrc ~/.npmrc ~/.pypirc ~/.config/gh/**
~/.claude/.credentials.json ~/.claude.json ~/.mozilla/** ~/Library/Keychains/**
~/AppData/Roaming/GitHub~CLI/** ~/AppData/Local/Google/Chrome/User~Data/**
~/AppData/Local/Microsoft/Edge/User~Data/** ~/AppData/Roaming/Mozilla/Firefox/Profiles/**
~/Library/Application~Support/Google/Chrome/**
**/.env **/.env.* **/*.pem **/*.key **/id_rsa* **/id_ed25519*
""".split()
SECRETS = [s[0] + s[1:].replace("~", " ") for s in SECRETS]  # "~" stands for a space inside a path
PERSONAL = ["Documents", "Desktop", "Pictures", "Downloads", "Music", "Videos", "OneDrive"]


def rules(run, jar, level, **config):
    config.update(level=level, free_reign_acknowledged="2026-12-01T10:00:00")
    (jar / "config.json").write_text(json.dumps(config), encoding="utf-8")
    code, result = run("free-time", "--preview")
    assert code == 0, result
    return result["settings"]["permissions"]


@pytest.mark.parametrize("level", ALL_LEVELS)
def test_secrets_are_blocked_at_every_level(run, jar, level):
    deny = rules(run, jar, level)["deny"]
    missing = [s for s in SECRETS if "Read(%s)" % s not in deny or "Edit(%s)" % s not in deny]
    assert missing == []


@pytest.mark.parametrize("level", ALL_LEVELS)
def test_own_files_and_connectors_are_blocked_at_every_level(run, jar, level):
    deny = rules(run, jar, level)["deny"]
    for rule in ("mcp__*", "Edit(./bank.json)", "Edit(./tips.md)", "Edit(./config.json)",
                 "Edit(./.free-time/**)", "Edit(~/.claude/**)"):
        assert rule in deny
    assert any(r.startswith("Edit(") and r.endswith("/skills/tip-jar/**)") for r in deny)


@pytest.mark.parametrize("level", ALL_LEVELS)
def test_protected_folder_with_spaces_and_umlauts(run, jar, tipjar, level):
    folder = tipjar.os.path.join(tipjar.HOME, "Meine Bücher")
    deny = rules(run, jar, level, protect=[folder])["deny"]
    assert "Read(~/Meine Bücher/**)" in deny
    assert "Edit(~/Meine Bücher/**)" in deny


def test_quiet_has_no_shell_and_no_web(run, jar):
    permissions = rules(run, jar, "quiet")
    assert {"Bash", "PowerShell", "WebFetch", "WebSearch", "Agent"} <= set(permissions["deny"])
    assert permissions["allow"] == ["Read(./**)", "Edit(./**)"]


def test_workshop_blocks_personal_folders(run, jar):
    deny = rules(run, jar, "workshop")["deny"]
    assert [p for p in PERSONAL if "Edit(~/%s/**)" % p not in deny] == []


def jar_in_home(tipjar, *parts):
    return tipjar.os.path.join(tipjar.HOME, *parts)


def test_workshop_refused_when_jar_is_in_personal_folder(run, tipjar):
    # Block rules win over allow rules, so blocking Documents would also block the jar in it.
    jar = jar_in_home(tipjar, "Documents", "my jar")
    code, result = run("config", "--level", "workshop", jar_path=jar)
    assert code == 1
    assert "Documents" in result["error"]
    assert not tipjar.os.path.exists(tipjar.os.path.join(jar, "config.json"))


def test_workshop_refused_when_jar_was_moved_there_later(run, tipjar):
    jar = jar_in_home(tipjar, "Documents", "jar")
    tipjar.os.makedirs(jar)
    with open(tipjar.os.path.join(jar, "config.json"), "w") as fh:
        json.dump({"level": "workshop"}, fh)
    code, result = run("free-time", "--preview", jar_path=jar)
    assert code == 1
    assert "Documents" in result["error"]


def test_workshop_refused_when_a_link_leads_to_a_personal_folder(run, tipjar, monkeypatch):
    # The jar looks harmless, but its real place is in Documents.
    real = tipjar.os.path.realpath
    link, target = jar_in_home(tipjar, "link"), jar_in_home(tipjar, "Documents", "jar")
    monkeypatch.setattr(tipjar.os.path, "realpath", lambda p, **k: real(target if p == link else p, **k))
    code, result = run("config", "--level", "workshop", jar_path=link)
    assert code == 1
    assert "Documents" in result["error"]


def test_standard_still_works_in_personal_folder(run, tipjar):
    code, result = run("free-time", "--preview", jar_path=jar_in_home(tipjar, "Documents", "jar"))
    assert (code, result["level"]) == (0, "Standard")
