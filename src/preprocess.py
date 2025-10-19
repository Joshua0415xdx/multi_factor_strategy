from __future__ import annotations
import pandas as pd
import numpy as np
import statsmodels.api as sm
from typing import List, Optional


def winsorize_mad(x: pd.Series, k: float = 5.0) -> pd.Series:
    med = x.median()
    mad = (x - med).abs().median()
    if mad == 0 or np.isnan(mad):
        return x.clip(lower=x.quantile(0.01), upper=x.quantile(0.99))
    lower = med - k * 1.4826 * mad
    upper = med + k * 1.4826 * mad
    return x.clip(lower=lower, upper=upper)


def standardize(x: pd.Series) -> pd.Series:
    mu = x.mean()
    sd = x.std(ddof=0)
    if sd == 0 or np.isnan(sd):
        return x * 0.0
    return (x - mu) / sd


def neutralize_cross_section(
    df: pd.DataFrame,
    factor_cols: List[str],
    industry: Optional[pd.Series] = None,
    size_proxy: Optional[pd.Series] = None,
) -> pd.DataFrame:
    """逐截面中性化：因子 ~ 行业虚拟变量 + 尺寸暴露。
    返回残差作为中性化因子。
    """
    out = df.copy()
    if industry is not None:
        ind_dummies = pd.get_dummies(industry, prefix="ind", dummy_na=False)
    else:
        ind_dummies = None
    if size_proxy is not None:
        size_col = size_proxy.rename("ln_size").astype(float)
    else:
        size_col = None

    for col in factor_cols:
        y = df[col].astype(float)
        X_list = []
        if ind_dummies is not None and not ind_dummies.empty:
            X_list.append(ind_dummies)
        if size_col is not None:
            X_list.append(size_col)
        if not X_list:
            out[col] = y
            continue
        X = pd.concat(X_list, axis=1)
        X = sm.add_constant(X, has_constant='add')
        try:
            model = sm.OLS(y, X, missing='drop').fit()
            resid = y - model.predict(X)
            out[col] = resid
        except Exception:
            out[col] = y
    return out


def apply_xsection_ops(panel: pd.DataFrame, factor_cols: List[str]) -> pd.DataFrame:
    """对每个截面进行 winsorize -> standardize。"""
    def _proc(g: pd.DataFrame) -> pd.DataFrame:
        h = g.copy()
        for c in factor_cols:
            s = h[c].astype(float)
            s = winsorize_mad(s)
            s = standardize(s)
            h[c] = s
        return h
    out = panel.groupby(level=0, group_keys=False).apply(_proc)
    return out
