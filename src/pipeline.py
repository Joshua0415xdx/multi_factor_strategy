from __future__ import annotations
from typing import Dict, List, Tuple
from pathlib import Path
import pandas as pd
import numpy as np
from tqdm import tqdm

from utils.logging import get_logger
from utils.dates import month_end_dates
from data.ak import (
    get_trade_calendar,
    get_csi300_universe_by_month,
    fetch_daily_price,
    fetch_indicator_daily,
    fetch_financial_quarterly,
    get_industry_map,
)
from data.cache import PROCESSED_DIR, save_df
from factors.price_factors import (
    momentum_return, reversal_1m, volatility_60d, turnover_20d, adv_20d
)

logger = get_logger("pipeline")


def build_universe(start: str, end: str, refresh: bool) -> Tuple[List[pd.Timestamp], Dict[pd.Timestamp, List[str]]]:
    month_ends = month_end_dates(start, end)
    universe_by_month = get_csi300_universe_by_month(month_ends, refresh=refresh)
    return month_ends, universe_by_month


def collect_market_data(universe_by_month: Dict[pd.Timestamp, List[str]], start: str, end: str, refresh: bool) -> Dict[str, pd.DataFrame]:
    codes = sorted(set(c for codes in universe_by_month.values() for c in codes))
    price_map: Dict[str, pd.DataFrame] = {}
    for code in tqdm(codes, desc="下载日行情"):
        try:
            df = fetch_daily_price(code, start=start, end=end, refresh=refresh)
            price_map[code] = df
        except Exception as e:
            logger.warning("下载失败 %s: %s", code, e)
    return price_map


def collect_indicator_data(codes: List[str], refresh: bool) -> Dict[str, pd.DataFrame]:
    ind_map: Dict[str, pd.DataFrame] = {}
    for code in tqdm(codes, desc="下载日频估值指标"):
        try:
            df = fetch_indicator_daily(code, refresh=refresh)
            if df is not None and not df.empty:
                ind_map[code] = df
        except Exception as e:
            logger.warning("指标失败 %s: %s", code, e)
    return ind_map


def collect_financials(codes: List[str], refresh: bool) -> Dict[str, pd.DataFrame]:
    fin_map: Dict[str, pd.DataFrame] = {}
    for code in tqdm(codes, desc="下载财务季频"):
        try:
            df = fetch_financial_quarterly(code, refresh=refresh)
            if df is not None and not df.empty:
                fin_map[code] = df
        except Exception as e:
            logger.warning("财务失败 %s: %s", code, e)
    return fin_map


def compute_monthly_price_factors(price_map: Dict[str, pd.DataFrame], start: str, end: str) -> Dict[str, pd.DataFrame]:
    factors_map: Dict[str, pd.DataFrame] = {}
    for code, df in tqdm(price_map.items(), desc="计算价格类因子"):
        f = pd.DataFrame(index=pd.date_range(start=start, end=end, freq="M"))
        f["mom_6m"] = momentum_return(df, lookback_days=126)
        f["mom_12m"] = momentum_return(df, lookback_days=252)
        f["rev_1m"] = reversal_1m(df)
        f["vol_60d"] = volatility_60d(df)
        f["turnover_20d"] = turnover_20d(df)
        f["adv_20d"] = adv_20d(df)
        f["code"] = code
        factors_map[code] = f
    return factors_map


def assemble_factor_panel(factor_maps: List[Dict[str, pd.DataFrame]]) -> pd.DataFrame:
    # 合并多个因子来源
    frames = []
    for fmap in factor_maps:
        for code, df in fmap.items():
            g = df.copy()
            g["code"] = code
            frames.append(g)
    panel = pd.concat(frames, axis=0)
    panel = panel.reset_index().rename(columns={"index": "date"})
    panel["date"] = pd.to_datetime(panel["date"]).dt.normalize()
    panel = panel.set_index(["date", "code"]).sort_index()
    return panel


def compute_monthly_returns(price_map: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    frames = []
    for code, df in price_map.items():
        ret_d = df["close"].pct_change()
        ret_m = (1 + ret_d).resample("M").apply(lambda x: np.prod(1 + x) - 1)
        g = pd.DataFrame({"ret_1m_fwd": ret_m.shift(-1)})
        g["code"] = code
        frames.append(g)
    rets = pd.concat(frames).reset_index().rename(columns={"index": "date"})
    rets["date"] = pd.to_datetime(rets["date"]).dt.normalize()
    rets = rets.set_index(["date", "code"]).sort_index()
    return rets


def export_panel(panel: pd.DataFrame, name: str) -> None:
    save_df(panel, PROCESSED_DIR / f"{name}.parquet")
