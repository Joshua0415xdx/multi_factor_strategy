# -*- coding: utf-8 -*-
"""
沪深300多因子选股策略 - 配置文件
"""

import os

# ==================== 数据配置 ====================
# 数据时间范围
START_DATE = '2018-01-01'
END_DATE = '2023-12-31'

# 训练集和测试集划分
TRAIN_START = '2018-01-01'
TRAIN_END = '2021-12-31'
TEST_START = '2022-01-01'
TEST_END = '2023-12-31'

# 数据源选择 ('tushare', 'akshare', 'yfinance')
DATA_SOURCE = 'akshare'

# 数据存储路径
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
RESULTS_DIR = os.path.join(os.path.dirname(__file__), 'results')
FIGURES_DIR = os.path.join(os.path.dirname(__file__), 'figures')

# 创建目录
for dir_path in [DATA_DIR, RESULTS_DIR, FIGURES_DIR]:
    os.makedirs(dir_path, exist_ok=True)

# ==================== 因子配置 ====================
# 动量因子参数
MOMENTUM_PERIODS = [20, 60, 120, 250]  # 1个月、3个月、6个月、12个月

# 反转因子参数
REVERSAL_PERIOD = 20  # 1个月

# 波动率因子参数
VOLATILITY_PERIOD = 60  # 60个交易日

# ==================== 因子处理配置 ====================
# 去极值参数（MAD方法）
MAD_THRESHOLD = 3.0

# 标准化方法 ('zscore', 'minmax')
STANDARDIZATION_METHOD = 'zscore'

# 是否进行行业中性化
INDUSTRY_NEUTRAL = True

# 是否进行市值中性化
MARKET_CAP_NEUTRAL = True

# ==================== 因子分析配置 ====================
# IC计算方法 ('pearson', 'spearman')
IC_METHOD = 'spearman'

# 分层数量
N_QUANTILES = 5

# IC显著性阈值
IC_SIGNIFICANCE_THRESHOLD = 0.02

# ICIR阈值
ICIR_THRESHOLD = 0.5

# 因子相关性阈值
CORRELATION_THRESHOLD = 0.7

# ==================== 回测配置 ====================
# 调仓频率 ('M': 月度, 'W': 周度)
REBALANCE_FREQ = 'M'

# 多头组合选股比例
LONG_RATIO = 0.1  # 前10%

# 空头组合选股比例
SHORT_RATIO = 0.1  # 后10%

# 交易成本
COMMISSION_RATE = 0.0003  # 万分之三
SLIPPAGE_RATE = 0.0005    # 滑点万分之五

# 初始资金
INITIAL_CAPITAL = 10000000  # 1000万

# ==================== 组合优化配置 ====================
# 优化方法 ('equal_weight', 'ic_weight', 'mean_variance', 'risk_parity', 'black_litterman')
OPTIMIZATION_METHOD = 'ic_weight'

# 均值-方差优化参数
MVO_TARGET_RETURN = 0.12  # 目标年化收益率
MVO_WEIGHT_BOUNDS = (0.0, 0.3)  # 单因子权重范围

# 风险平价参数
RISK_PARITY_MAX_ITER = 1000
RISK_PARITY_TOLERANCE = 1e-8

# Black-Litterman参数
BL_TAU = 0.05  # 市场先验不确定性参数
BL_RISK_AVERSION = 2.5  # 风险厌恶系数

# ==================== 其他配置 ====================
# 随机种子
RANDOM_STATE = 42

# 并行处理核心数
N_JOBS = -1  # -1表示使用所有核心

# 是否显示进度条
SHOW_PROGRESS = True

# 图表风格
PLOT_STYLE = 'seaborn-v0_8-darkgrid'
FIGURE_SIZE = (12, 6)
DPI = 100
