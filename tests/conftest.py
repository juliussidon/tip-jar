"""Shared helpers. Every test gets its own temporary home folder and jar,
so no test can touch the real ~/.claude."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "tip-jar" / "scripts" / "tipjar.py"


@pytest.fixture
def tipjar(tmp_path, monkeypatch):
    """A freshly loaded copy of the script whose home folder is temporary."""
    spec = importlib.util.spec_from_file_location("tipjar_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(module, "HOME", str(home))
    # "~" must point to the temporary home too (Windows and Unix names).
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(module.subprocess, "run", refuse_to_start)
    return module


def refuse_to_start(*args, **kwargs):
    raise AssertionError("a test tried to start a real program: %r" % (args,))


@pytest.fixture
def jar(tmp_path):
    folder = tmp_path / "jar"
    folder.mkdir()
    return folder


@pytest.fixture
def run(tipjar, jar, monkeypatch, capsys):
    """Call the script like the command line does. Returns (exit code, parsed JSON)."""
    def call(*args, jar_path=None):
        monkeypatch.setattr(sys, "argv", ["tipjar.py", "--jar", str(jar_path or jar), *map(str, args)])
        # Each real call is a new process, so nothing may be left over from the last one.
        monkeypatch.setattr(tipjar, "JAR_OVERRIDE", None)
        monkeypatch.setattr(tipjar, "NOTICE", None)
        code = 0
        try:
            tipjar.main()
        except SystemExit as stop:
            code = stop.code or 0
        return code, json.loads(capsys.readouterr().out)
    return call


def write_transcript(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    return path


def user(prompt_id, text):
    return {"type": "user", "promptId": prompt_id, "message": {"content": text},
            "timestamp": "2026-12-01T10:00:00Z"}


def assistant(message_id, **usage):
    return {"type": "assistant", "message": {"id": message_id, "usage": usage}}
