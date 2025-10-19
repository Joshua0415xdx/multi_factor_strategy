from __future__ import annotations
import pandas as pd
import numpy as np
from scipy import stats
from typing import Dict, List, Tuple


def spearman_ic(factor: pd.Series, fwd_return: pd.Series) -> pd.Series:
    df = pd.concat([factor.rename("x"), fwd_return.rename("y")], axis=1).dropna()
    if df.empty:
        return pd.Series(dtype=float)
    def _ic(g: pd.DataFrame) -> float:
        if g["x"].nunique() < 3 or g["y"].nunique() < 3:
            return np.nan
        return stats.spearmanr(g["x"], g["y"]).correlation
    ic = df.groupby(level=0).apply(_ic)
    return ic


def ic_ir(ic: pd.Series) -> float:
    ic = ic.dropna()
    if ic.empty:
        return np.nan
    return ic.mean() / ic.std(ddof=0)


def quantile_returns(factor: pd.Series, fwd_return: pd.Series, q: int = 5) -> pd.DataFrame:
    df = pd.concat([factor.rename("x"), fwd_return.rename("ret")], axis=1).dropna()
    def _layer(g: pd.DataFrame) -> pd.DataFrame:
        k = min(q, g["x"].nunique())
        if k < 2:
            return pd.DataFrame()
        labels = list(range(1, k + 1))
        bucket = pd.qcut(g["x"], q=k, labels=labels, duplicates='drop')
        res = g.groupby(bucket)["ret"].mean().rename("avg_ret")
        res.index = res.index.astype(int)
        return res.to_frame()
    layered = df.groupby(level=0).apply(_layer)
    layered.index = layered.index.set_names(["date", "bucket"])
    return layered


def long_short_stats(layered: pd.DataFrame) -> Dict[str, float]:
    if layered.empty:
        return {"ls_mean": np.nan, "win_rate": np.nan, "ir": np.nan, "t": np.nan}
    pivot = layered["avg_ret"].unstack("bucket")
    if pivot.shape[1] < 2:
        return {"ls_mean": np.nan, "win_rate": np.nan, "ir": np.nan, "t": np.nan}
    ls = pivot[pivot.columns[-1]] - pivot[pivot.columns[0]]
    ls = ls.dropna()
    if ls.empty:
        return {"ls_mean": np.nan, "win_rate": np.nan, "ir": np.nan, "t": np.nan}
    mean = ls.mean()
    vol = ls.std(ddof=0)
    ir = mean / vol if vol > 0 else np.nan
    win = (ls > 0).mean()
    t = mean / (ls.std(ddof=1) / np.sqrt(len(ls))) if len(ls) > 2 and ls.std(ddof=1) > 0 else np.nan
    return {"ls_mean": float(mean), "win_rate": float(win), "ir": float(ir), "t": float(t)}


def corr_matrix(panel: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    # 先截面标准化，避免尺度影响
    z = panel[cols].groupby(level=0).apply(lambda g: (g - g.mean()) / (g.std(ddof=0) + 1e-12))
    return z.groupby(level=0).corr().groupby(level=1).mean()
