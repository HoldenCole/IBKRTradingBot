"""The bitcoin rule log is a forward record: no backfilling, and equity carries on from the last row."""
import csv

import pandas as pd

from src.portfolio import btc_rule_logger as L


def _daily():
    idx = pd.date_range("2024-01-31", "2026-11-30", freq="ME")
    return pd.Series([100.0 + i for i in range(len(idx) - 1)] + [50.0], index=idx)


def test_first_run_starts_at_the_latest_month_and_reruns_add_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "PATH", tmp_path / "btc.csv")
    monkeypatch.setattr(L, "coinbase_daily", lambda *a: _daily())
    assert [r["month"] for r in L.log()] == ["2026-11"]
    assert L.log() == []


def test_only_later_months_are_added_and_equity_continues(tmp_path, monkeypatch):
    path = tmp_path / "btc.csv"
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=L.FIELDS); w.writeheader()
        w.writerow({"month": "2026-10", "close": 133, "avg10": 128, "signal_next": "ON", "held": "ON",
                    "btc_return": 0, "rule_return": 0, "rule_equity": 0.9, "logged_utc": ""})
    monkeypatch.setattr(L, "PATH", path)
    monkeypatch.setattr(L, "coinbase_daily", lambda *a: _daily())
    new = L.log()
    assert [r["month"] for r in new] == ["2026-11"]
    assert abs(new[0]["rule_equity"] - 0.9 * (1 + new[0]["rule_return"])) < 1e-4
    assert new[0]["rule_return"] < -0.5
