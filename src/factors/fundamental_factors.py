from __future__ import annotations
import pandas as pd
import numpy as np


def align_quarterly_to_months(fin_df: pd.DataFrame, month_ends: list[pd.Timestamp]) -> pd.DataFrame:
    """将季度财务数据按公告日对齐到月末，向前填充到下一次公告前。"""
    if fin_df is None or fin_df.empty:
        return pd.DataFrame(index=month_ends)
    # fin_df index: (code, announce_date)
    fin_df = fin_df.reset_index()
    fin_df = fin_df.set_index("announce_date").sort_index()
    # 向后填充到每个月底
    monthly = fin_df.resample("M").ffill()
    monthly = monthly.reindex(month_ends)
    # 重设索引为月末
    monthly.index.name = None
    return monthly


def industry_relative(series: pd.Series, industry_map: pd.Series) -> pd.Series:
    """行业相对处理：减去行业均值。"""
    df = pd.DataFrame({"x": series, "industry": industry_map})
    grp = df.groupby("industry")
    rel = df["x"] - grp["x"].transform("mean")
    return rel
