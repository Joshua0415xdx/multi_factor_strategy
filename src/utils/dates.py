from __future__ import annotations
import pandas as pd
from typing import List


def month_end_dates(start: str, end: str) -> List[pd.Timestamp]:
    rng = pd.date_range(start=start, end=end, freq="M")
    return [pd.Timestamp(d.date()) for d in rng]


def prev_month_end(dt: pd.Timestamp) -> pd.Timestamp:
    return (dt - pd.offsets.MonthEnd(1)).normalize()


def next_month_end(dt: pd.Timestamp) -> pd.Timestamp:
    return (dt + pd.offsets.MonthEnd(1)).normalize()


def month_start(dt: pd.Timestamp) -> pd.Timestamp:
    return (dt - pd.offsets.MonthBegin(1)).normalize() + pd.offsets.MonthBegin(1)
