from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, List


def weight_by_ic(ic_map: dict[str, pd.Series], use_ir: bool = False) -> dict[str, float]:
    w = {}
    for name, ic in ic_map.items():
        ic = ic.dropna()
        if ic.empty:
            w[name] = 0.0
            continue
        val = ic.mean() if not use_ir else (ic.mean() / (ic.std(ddof=0) + 1e-12))
        w[name] = max(val, 0.0)
    s = sum(w.values())
    if s == 0:
        n = len(w)
        return {k: 1.0 / n for k in w}
    return {k: v / s for k, v in w.items()}


def combine_factors(panel: pd.DataFrame, factor_cols: List[str], weights: dict[str, float] | None = None, name: str = "combo") -> pd.Series:
    if weights is None:
        weights = {c: 1.0 / len(factor_cols) for c in factor_cols}
    # 确保截面标准化后再加权
    z = panel[factor_cols].groupby(level=0).apply(lambda g: (g - g.mean()) / (g.std(ddof=0) + 1e-12))
    combo = sum(z[c] * weights.get(c, 0.0) for c in factor_cols)
    combo.name = name
    return combo
