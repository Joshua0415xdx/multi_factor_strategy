from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, List


def compute_daily_returns(price_df: pd.DataFrame) -> pd.Series:
    return price_df["close"].pct_change().replace([np.inf, -np.inf], np.nan)


def resample_month_end(series: pd.Series) -> pd.Series:
    return series.resample("M").last()


def momentum_return(price_df: pd.DataFrame, lookback_days: int, skip_days: int = 21) -> pd.Series:
    ret = compute_daily_returns(price_df)
    ret = ret.rolling(window=lookback_days, min_periods=int(lookback_days*0.8)).apply(lambda x: np.prod(1 + x) - 1, raw=True)
    # 跳过最近一个月，避免短期反转影响
    ret = ret.shift(skip_days)
    return resample_month_end(ret)


def reversal_1m(price_df: pd.DataFrame) -> pd.Series:
    ret = compute_daily_returns(price_df)
    mret = ret.rolling(window=21, min_periods=15).apply(lambda x: np.prod(1 + x) - 1, raw=True)
    # 短期反转：取负号使高值代表未来反转预期
    rev = -mret
    return resample_month_end(rev)


def volatility_60d(price_df: pd.DataFrame) -> pd.Series:
    ret = compute_daily_returns(price_df)
    vol = ret.rolling(window=60, min_periods=45).std()
    return resample_month_end(vol)


def turnover_20d(price_df: pd.DataFrame) -> pd.Series:
    if "amount" in price_df.columns:
        base = price_df["amount"]
    elif "volume" in price_df.columns:
        base = price_df["volume"]
    else:
        return pd.Series(dtype=float)
    t = base.rolling(window=20, min_periods=15).mean()
    return resample_month_end(t)


def adv_20d(price_df: pd.DataFrame) -> pd.Series:
    if "amount" not in price_df.columns:
        return pd.Series(dtype=float)
    adv = price_df["amount"].rolling(window=20, min_periods=15).mean()
    return resample_month_end(adv)
