from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
import pandas as pd
import numpy as np
from pathlib import Path

from utils.logging import get_logger
from data.cache import RAW_DIR, META_DIR, save_df, load_df, save_json, load_json

logger = get_logger("data.ak")

try:
    import akshare as ak
except Exception as e:
    ak = None
    logger.warning("AkShare 未安装或导入失败: %s", e)


# -----------------------------
# 代码与日期工具
# -----------------------------

_EX_SUFFIX = {"SH": ".SH", "SZ": ".SZ"}


def normalize_code(code: str) -> str:
    code = str(code)
    if code.endswith(tuple(_EX_SUFFIX.values())):
        return code
    if code.startswith("6"):
        return f"{code}.SH"
    if code.startswith("0") or code.startswith("3"):
        return f"{code}.SZ"
    return code


def denormalize_code(code: str) -> str:
    return code.split(".")[0]


# -----------------------------
# 交易日历
# -----------------------------

def get_trade_calendar(start: str, end: str) -> pd.DatetimeIndex:
    cache_path = META_DIR / f"trade_calendar_{start}_{end}.parquet"
    cal = load_df(cache_path)
    if cal is not None:
        return pd.DatetimeIndex(cal.index)
    if ak is None:
        raise RuntimeError("需要安装 akshare 以获取交易日历")
    df = ak.tool_trade_date_hist_sina()
    df = df[(df["trade_date"] >= start) & (df["trade_date"] <= end)].copy()
    df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.normalize()
    df = df.drop_duplicates("trade_date").set_index("trade_date").sort_index()
    save_df(df, cache_path)
    return pd.DatetimeIndex(df.index)


# -----------------------------
# 沪深300成分（按月）
# -----------------------------

def _fetch_csi300_members(date_str: str) -> List[str]:
    if ak is None:
        raise RuntimeError("需要安装 akshare 以获取指数成分")
    codes: List[str] = []
    # 多种尝试，提升兼容性
    try:
        df = ak.index_stock_cons(symbol="沪深300", date=date_str)
        if df is not None and not df.empty:
            col = [c for c in df.columns if "代码" in c or "code" in c.lower()][0]
            codes = [normalize_code(str(x)) for x in df[col].astype(str).tolist()]
            return codes
    except Exception:
        pass
    try:
        df = ak.index_stock_cons(symbol="000300", date=date_str)
        if df is not None and not df.empty:
            col = [c for c in df.columns if "代码" in c or "code" in c.lower()][0]
            codes = [normalize_code(str(x)) for x in df[col].astype(str).tolist()]
            return codes
    except Exception:
        pass
    # 最后退化为当期成分
    try:
        df = ak.index_stock_cons(symbol="沪深300")
        if df is not None and not df.empty:
            col = [c for c in df.columns if "代码" in c or "code" in c.lower()][0]
            codes = [normalize_code(str(x)) for x in df[col].astype(str).tolist()]
            return codes
    except Exception:
        pass
    raise RuntimeError("无法从 AkShare 获取沪深300成分，API 可能变更")


def get_csi300_universe_by_month(month_ends: List[pd.Timestamp], refresh: bool = False) -> Dict[pd.Timestamp, List[str]]:
    cache_path = META_DIR / "csi300_universe.json"
    if not refresh:
        cached = load_json(cache_path)
        if cached is not None:
            restored = {pd.Timestamp(k): v for k, v in cached.items()}
            # 只返回请求的日期
            return {d: restored.get(str(d.date()), v) for d, v in [(d, restored.get(d)) for d in month_ends] if v is not None}
    universe: Dict[pd.Timestamp, List[str]] = {}
    for d in month_ends:
        date_str = d.strftime("%Y%m%d")
        try:
            codes = _fetch_csi300_members(date_str)
            universe[d] = sorted(set(codes))
        except Exception as e:
            logger.warning("获取 %s 成分失败: %s", date_str, e)
    # 存储为字符串键
    serializable = {str(k.date()): v for k, v in universe.items()}
    save_json(serializable, cache_path)
    return universe


# -----------------------------
# 行情数据
# -----------------------------

def fetch_daily_price(code: str, start: str, end: str, refresh: bool = False) -> pd.DataFrame:
    code_n = normalize_code(code)
    code_raw = denormalize_code(code_n)
    cache_path = RAW_DIR / "prices" / f"{code_n}.parquet"
    if not refresh:
        cached = load_df(cache_path)
        if cached is not None:
            return cached
    if ak is None:
        raise RuntimeError("需要安装 akshare 以获取行情")
    # akshare 返回列名在不同版本略有差异
    df = ak.stock_zh_a_hist(symbol=code_raw, start_date=start.replace("-", ""), end_date=end.replace("-", ""), adjust="")
    # 统一字段
    possible_close = ["收盘", "收盘价", "close"]
    possible_open = ["开盘", "开盘价", "open"]
    possible_high = ["最高", "最高价", "high"]
    possible_low = ["最低", "最低价", "low"]
    possible_vol = ["成交量", "volume"]
    possible_amt = ["成交额", "amount"]
    possible_date = ["日期", "date"]

    rename_map = {}
    for target, candidates in {
        "date": possible_date,
        "open": possible_open,
        "high": possible_high,
        "low": possible_low,
        "close": possible_close,
        "volume": possible_vol,
        "amount": possible_amt,
    }.items():
        for c in candidates:
            if c in df.columns:
                rename_map[c] = target
                break
    df = df.rename(columns=rename_map)
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    df = df.set_index("date").sort_index()
    df = df[[c for c in ["open", "high", "low", "close", "volume", "amount"] if c in df.columns]].copy()
    df["code"] = code_n
    save_df(df, cache_path)
    return df


def fetch_indicator_daily(code: str, refresh: bool = False) -> Optional[pd.DataFrame]:
    """获取日频估值指标（如 pe_ttm, pb），用于估值因子。"""
    code_n = normalize_code(code)
    cache_path = RAW_DIR / "indicators_daily" / f"{code_n}.parquet"
    if not refresh:
        cached = load_df(cache_path)
        if cached is not None:
            return cached
    if ak is None:
        return None
    try:
        # Eastmoney 指标接口（不同版本命名可能变化）
        df = ak.stock_a_indicator_lg(symbol=denormalize_code(code_n))  # type: ignore[attr-defined]
    except Exception:
        try:
            df = ak.stock_zh_a_indicator(symbol=denormalize_code(code_n))  # type: ignore[attr-defined]
        except Exception as e:
            logger.warning("指标日频获取失败 %s: %s", code_n, e)
            return None
    # 标准化
    possible_date = ["trade_date", "date", "日期"]
    date_col = None
    for c in possible_date:
        if c in df.columns:
            date_col = c
            break
    if date_col is None:
        return None
    df["date"] = pd.to_datetime(df[date_col]).dt.normalize()
    df = df.set_index("date").sort_index()
    keep_cols = [c for c in df.columns if c.lower() in {"pe_ttm", "pb", "ps_ttm", "dv_ttm"}]
    if not keep_cols:
        return None
    df = df[keep_cols].copy()
    df["code"] = code_n
    save_df(df, cache_path)
    return df


# -----------------------------
# 财务数据（季频，含公告日对齐）
# -----------------------------

def fetch_financial_quarterly(code: str, refresh: bool = False) -> Optional[pd.DataFrame]:
    code_n = normalize_code(code)
    cache_path = RAW_DIR / "fundamentals" / f"{code_n}.parquet"
    if not refresh:
        cached = load_df(cache_path)
        if cached is not None:
            return cached
    if ak is None:
        return None
    try:
        df = ak.stock_financial_analysis_indicator(symbol=denormalize_code(code_n))  # type: ignore[attr-defined]
    except Exception as e:
        logger.warning("财务指标获取失败 %s: %s", code_n, e)
        return None
    # 识别日期列
    possible_date = ["日期", "report_date", "REPORT_DATE"]
    date_col = None
    for c in possible_date:
        if c in df.columns:
            date_col = c
            break
    if date_col is None:
        return None
    df["report_date"] = pd.to_datetime(df[date_col]).dt.normalize()
    df = df.sort_values("report_date")
    # 息税前利润率/ROE/毛利率/资产负债率等
    candidates = {
        "roe": ["净资产收益率(%)", "ROE-加权(%)", "roe"],
        "gross_margin": ["毛利率(%)", "grossprofit_margin"],
        "debt_asset": ["资产负债率(%)", "asset_liability_ratio"],
        "revenue_yoy": ["营业收入同比增长(%)", "YOY-营业总收入", "operating_income_yoy"],
        "profit_yoy": ["净利润同比增长(%)", "YOY-归属母公司股东的净利润", "net_profit_yoy"],
    }
    rename_map = {}
    for k, cols in candidates.items():
        for c in cols:
            if c in df.columns:
                rename_map[c] = k
                break
    df = df.rename(columns=rename_map)
    keep = [c for c in ["roe", "gross_margin", "debt_asset", "revenue_yoy", "profit_yoy", "report_date"] if c in df.columns]
    if not keep:
        return None
    df = df[keep].copy()
    # 公告日：有的接口有，有的没有；若无，假设报告后45天（保守）
    if "公告日期" in df.columns:
        df["announce_date"] = pd.to_datetime(df["公告日期"]).dt.normalize()
    else:
        df["announce_date"] = df["report_date"] + pd.Timedelta(days=45)
    df["code"] = code_n
    df = df.set_index(["code", "announce_date"]).sort_index()
    save_df(df, cache_path)
    return df


# -----------------------------
# 行业分类（快照）
# -----------------------------

def get_industry_map(refresh: bool = False) -> pd.DataFrame:
    cache_path = META_DIR / "industry_map.parquet"
    if not refresh:
        cached = load_df(cache_path)
        if cached is not None:
            return cached
    if ak is None:
        raise RuntimeError("需要安装 akshare 以获取行业分类")
    try:
        ind_list = ak.stock_board_industry_name_em()
        pairs: List[Tuple[str, str]] = []
        for name in ind_list["板块名称"].tolist():  # type: ignore[index]
            try:
                df = ak.stock_board_industry_cons_em(name=name)
                code_col = [c for c in df.columns if "代码" in c or "code" in c.lower()][0]
                codes = [normalize_code(str(x)) for x in df[code_col].astype(str).tolist()]
                for c in codes:
                    pairs.append((c, name))
            except Exception:
                continue
        m = pd.DataFrame(pairs, columns=["code", "industry"])
        m = m.drop_duplicates("code").set_index("code").sort_index()
        save_df(m, cache_path)
        return m
    except Exception as e:
        raise RuntimeError(f"行业分类获取失败: {e}")
