from __future__ import annotations
import pandas as pd
from pathlib import Path

from utils.logging import get_logger
from pipeline import (
    build_universe, collect_market_data, collect_indicator_data, collect_financials,
    compute_monthly_price_factors, assemble_factor_panel, compute_monthly_returns, export_panel
)
from preprocess import apply_xsection_ops, neutralize_cross_section
from evaluate import spearman_ic, ic_ir, quantile_returns, long_short_stats, corr_matrix
from compose import weight_by_ic, combine_factors
from backtest import backtest_long_short
from data.ak import get_industry_map
from data.cache import PROCESSED_DIR


logger = get_logger("runner")


def run(start: str, end: str, train_end: str, refresh: bool, no_plot: bool):
    month_ends, universe_by_month = build_universe(start, end, refresh)
    price_map = collect_market_data(universe_by_month, start, end, refresh)

    # 指标与财务（可选，可能部分股票缺失，不阻断流程）
    codes = sorted(price_map.keys())
    ind_map = collect_indicator_data(codes, refresh)
    fin_map = collect_financials(codes, refresh)

    # 计算价格类因子
    pf_map = compute_monthly_price_factors(price_map, start, end)
    panel = assemble_factor_panel([pf_map])

    # 计算月度前瞻收益
    rets = compute_monthly_returns(price_map)
    panel = panel.join(rets, how="left")

    # 行业映射（快照，用于中性化与回测约束）
    ind_df = get_industry_map(refresh=False)
    ind_panel = panel.reset_index("code").join(ind_df, on="code").set_index("code", append=True)["industry"]

    # 尺寸代理（使用 ADV 作为规模近似，避免历史市值缺口的泄露）
    size_proxy = panel[["adv_20d"]].groupby(level=0).apply(lambda g: (g / (g.mean() + 1e-12)).applymap(lambda x: max(x, 1e-12))).apply(np.log)
    size_proxy = size_proxy["adv_20d"]

    # 选取候选因子列
    factor_cols = [c for c in panel.columns if c in {"mom_6m", "mom_12m", "rev_1m", "vol_60d", "turnover_20d", "adv_20d"}]

    # 逐截面 winsorize / zscore
    panel[factor_cols] = apply_xsection_ops(panel[factor_cols], factor_cols)

    # 行业 + 尺寸中性化
    def _neutralize_date(g: pd.DataFrame) -> pd.DataFrame:
        inds = ind_panel.xs(g.name, level=0)
        size = size_proxy.xs(g.name, level=0)
        h = neutralize_cross_section(g, factor_cols, industry=inds, size_proxy=size)
        return h
    panel[factor_cols] = panel[factor_cols].groupby(level=0).apply(_neutralize_date)

    # 训练期评估与权重
    train_mask = (panel.index.get_level_values(0) <= pd.Timestamp(train_end))
    ic_map = {c: spearman_ic(panel.loc[train_mask, c], panel.loc[train_mask, "ret_1m_fwd"]) for c in factor_cols}
    w_icir = weight_by_ic(ic_map, use_ir=True)

    # 合成信号
    combo = combine_factors(panel, factor_cols, weights=w_icir, name="combo")
    panel = panel.join(combo)

    # 回测（行业中性，长短 10%）
    bt = backtest_long_short(panel["combo"], panel["ret_1m_fwd"], industries_panel=ind_panel, q=0.1, commission_bps=3.0, half_spread_bps=5.0)

    # 导出基本结果
    out_dir = PROCESSED_DIR
    panel_out = panel[[*factor_cols, "combo", "ret_1m_fwd"]]
    panel_out.to_parquet(out_dir / "factor_panel.parquet")
    bt.to_parquet(out_dir / "backtest_combo.parquet")

    logger.info("完成：面板与回测结果已导出到 %s", out_dir)
