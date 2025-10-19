from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple


def _select_by_quantile(signal: pd.Series, q: float) -> Tuple[pd.Index, pd.Index]:
    s = signal.dropna()
    if s.empty:
        return pd.Index([]), pd.Index([])
    n = max(int(len(s) * q), 1)
    long_idx = s.sort_values(ascending=False).head(n).index
    short_idx = s.sort_values(ascending=True).head(n).index
    return long_idx, short_idx


def build_long_short_weights(signal: pd.Series, q: float = 0.1) -> pd.Series:
    long_idx, short_idx = _select_by_quantile(signal, q)
    w = pd.Series(0.0, index=signal.index)
    if len(long_idx) > 0:
        w.loc[long_idx] = 0.5 / len(long_idx)
    if len(short_idx) > 0:
        w.loc[short_idx] = -0.5 / len(short_idx)
    return w


def apply_industry_neutral(weights: pd.Series, industries: pd.Series) -> pd.Series:
    # 行业中性：令行业权重和为0，通过行业内去均值实现
    df = pd.DataFrame({"w": weights, "ind": industries})
    df = df.dropna()
    def _adj(g: pd.DataFrame) -> pd.Series:
        w = g["w"]
        w = w - w.mean()
        return w
    adj = df.groupby("ind").apply(_adj)
    adj.index = adj.index.droplevel(0)
    # 重新缩放到总多头=0.5，总空头=-0.5
    pos = adj[adj > 0].sum()
    neg = adj[adj < 0].sum()
    if pos != 0:
        adj[adj > 0] = adj[adj > 0] * (0.5 / pos)
    if neg != 0:
        adj[adj < 0] = adj[adj < 0] * (0.5 / abs(neg))
    return adj.reindex(weights.index).fillna(0.0)


def compute_turnover(prev_w: pd.Series, new_w: pd.Series) -> float:
    u = prev_w.reindex(new_w.index).fillna(0.0)
    v = new_w.fillna(0.0)
    return float((u - v).abs().sum())


def backtest_long_short(
    signal: pd.Series,
    fwd_return: pd.Series,
    industries_panel: pd.Series | None = None,
    q: float = 0.1,
    commission_bps: float = 3.0,
    half_spread_bps: float = 5.0,
) -> pd.DataFrame:
    """月频长短组合回测，加入换手相关成本（手续费+半点买卖价差）。
    成本按月换手率乘以费用率计入当月回报扣减。
    """
    idx = sorted(signal.index.get_level_values(0).unique())
    results = []
    prev_w = pd.Series(dtype=float)
    for dt in idx:
        s = signal.xs(dt, level=0)
        w = build_long_short_weights(s, q=q)
        if industries_panel is not None:
            ind = industries_panel.xs(dt, level=0).reindex(w.index)
            w = apply_industry_neutral(w, ind)
        # 成本
        turn = compute_turnover(prev_w, w)
        cost = (commission_bps + half_spread_bps) / 10000.0 * turn
        # 收益
        r = fwd_return.xs(dt, level=0).reindex(w.index).fillna(0.0)
        port_ret = float((w * r).sum()) - cost
        results.append({"date": dt, "ret": port_ret, "turnover": turn, "cost": cost})
        prev_w = w
    out = pd.DataFrame(results).set_index("date")
    out["cum"] = (1 + out["ret"]).cumprod()
    return out
