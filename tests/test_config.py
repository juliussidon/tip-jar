"""Settings: bad input gets a clear JSON answer and changes nothing."""
import json

import pytest


def save_config(jar, **values):
    (jar / "config.json").write_text(json.dumps(values), encoding="utf-8")


def test_old_level_name_still_works(run, jar):
    save_config(jar, level="restricted")
    code, result = run("config")
    assert code == 0
    assert result["config"]["level"] == "quiet"


def test_unknown_level_is_explained_and_repairable(run, jar):
    save_config(jar, level="banana")
    code, result = run("config")
    assert code == 1
    assert "banana" in result["error"]
    code, result = run("config", "--level", "quiet")
    assert (code, result["config"]["level"]) == (0, "quiet")


@pytest.mark.parametrize("value", ["abc", "nan", "inf", "-1"])
def test_bad_max_usd(run, jar, value):
    save_config(jar, level="quiet", max_usd=2.0)
    before = (jar / "config.json").read_text(encoding="utf-8")
    code, result = run("config", "--max-usd=" + value)
    assert code == 1
    assert "max-usd" in result["error"]
    assert (jar / "config.json").read_text(encoding="utf-8") == before


@pytest.mark.parametrize("value, stored", [("none", None), ("0", None), ("0.0", None), ("1.5", 1.5)])
def test_good_max_usd(run, value, stored):
    code, result = run("config", "--max-usd", value)
    assert (code, result["config"]["max_usd"]) == (0, stored)


@pytest.mark.parametrize("budget", [0, -5])
def test_budget_must_be_positive(run, budget):
    run("deposit", 50000)
    code, result = run("free-time", "--preview", "--budget=%d" % budget)
    assert code == 1
    assert "budget" in result["error"]


def test_budget_is_capped_at_the_balance(run):
    run("deposit", 50000)
    code, result = run("free-time", "--preview", "--budget", 90000)
    assert (code, result["budget"]) == (0, 50000)


def test_free_reign_needs_acknowledgement(run, jar):
    code, result = run("config", "--level", "free")
    assert result["status"] == "needs_acknowledgement"
    assert not (jar / "config.json").exists()
