import pandas as pd

from src.portfolio.swing_soxl_logger import COST, soxl_return


def test_soxl_return_uses_entry_and_exit_closes_with_costs():
    px = pd.Series([10.0, 11.0, 12.0, 9.0], index=pd.to_datetime(["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17"]))
    a, b, r = soxl_return(px, "2026-12-15", "2026-12-16")
    assert (a, b) == (11.0, 12.0)
    assert abs(r - (12 / 11 - 1 - 2 * COST)) < 1e-12


def test_open_trade_marks_to_latest_close():
    px = pd.Series([10.0, 8.0], index=pd.to_datetime(["2026-12-15", "2026-12-16"]))
    a, b, r = soxl_return(px, "2026-12-15", None)
    assert (a, b) == (10.0, 8.0) and r < -0.2
