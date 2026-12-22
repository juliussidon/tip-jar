"""The bank: a damaged file must never be replaced by an empty one."""
import json

import pytest


@pytest.mark.parametrize("damaged", ['{"balance": 50000, "tips": [', "[]"])
def test_damaged_bank_is_refused(run, jar, damaged):
    bank = jar / "bank.json"
    bank.write_text(damaged, encoding="utf-8")
    code, result = run("deposit", 100)
    assert code == 1
    assert "bank.json" in result["error"]
    assert bank.read_text(encoding="utf-8") == damaged


def test_missing_bank_starts_at_zero(run):
    code, result = run("balance")
    assert code == 0
    assert result["balance"] == 0


def test_deposits_add_up(run, jar):
    run("deposit", 100)
    code, result = run("deposit", 250, "--note", "great | tests")
    assert (code, result["balance"]) == (0, 350)
    assert json.loads((jar / "bank.json").read_text(encoding="utf-8"))["total_tipped"] == 350
    assert "great / tests" in (jar / "tips.md").read_text(encoding="utf-8")


def test_tip_is_not_banked_when_the_config_is_damaged(run, jar):
    # Otherwise the tip counts but looks failed, and trying again counts it twice.
    run("deposit", 50000)
    (jar / "config.json").write_text("{", encoding="utf-8")
    code, result = run("deposit", 100)
    assert code == 1
    assert json.loads((jar / "bank.json").read_text(encoding="utf-8"))["balance"] == 50000
