"""Calendar-week boundaries, so a holiday week is measured from the prior week's last close."""
from __future__ import annotations

import pandas as pd


def prior_week_end(asof: pd.Timestamp) -> pd.Timestamp:
    """The Sunday before asof's Monday-to-Friday week. The last close on or before it is the week's base."""
    asof = pd.Timestamp(asof).normalize()
    return asof - pd.Timedelta(days=asof.weekday() + 1)


def week_return(s: pd.Series) -> float:
    """Change from the last close of the prior calendar week to the latest close."""
    s = s.dropna()
    if s.empty:
        return float("nan")
    base = s[s.index <= prior_week_end(s.index[-1])]
    return float(s.iloc[-1] / base.iloc[-1] - 1) if len(base) else float("nan")
