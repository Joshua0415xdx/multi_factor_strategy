# 使用说明

## 快速开始

### 方法1: 使用运行脚本（推荐）

```bash
# Linux/Mac
bash run_strategy.sh

# Windows
# 使用Git Bash或WSL运行上述命令
```

### 方法2: 直接运行Python

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行策略
python main.py
```

### 方法3: 快速测试（使用少量数据）

```bash
python quick_test.py
```

## 配置说明

编辑 `config.py` 文件可以自定义策略参数：

### 数据配置

```python
START_DATE = '2018-01-01'  # 开始日期
END_DATE = '2023-12-31'    # 结束日期

# 训练集和测试集划分
TRAIN_START = '2018-01-01'
TRAIN_END = '2021-12-31'
TEST_START = '2022-01-01'
TEST_END = '2023-12-31'
```

### 因子配置

```python
# 动量因子参数
MOMENTUM_PERIODS = [20, 60, 120, 250]  # 交易日

# 反转因子参数
REVERSAL_PERIOD = 20

# 波动率因子参数
VOLATILITY_PERIOD = 60
```

### 因子处理配置

```python
# 去极值参数（MAD方法）
MAD_THRESHOLD = 3.0

# 标准化方法
STANDARDIZATION_METHOD = 'zscore'  # 'zscore' or 'minmax'

# 中性化
INDUSTRY_NEUTRAL = True   # 是否行业中性化
MARKET_CAP_NEUTRAL = True  # 是否市值中性化
```

### 因子分析配置

```python
# IC计算方法
IC_METHOD = 'spearman'  # 'spearman' or 'pearson'

# 分层数量
N_QUANTILES = 5

# IC显著性阈值
IC_SIGNIFICANCE_THRESHOLD = 0.02

# ICIR阈值
ICIR_THRESHOLD = 0.5

# 因子相关性阈值
CORRELATION_THRESHOLD = 0.7
```

### 回测配置

```python
# 调仓频率
REBALANCE_FREQ = 'M'  # 'M': 月度, 'W': 周度

# 多空组合选股比例
LONG_RATIO = 0.1   # 前10%
SHORT_RATIO = 0.1  # 后10%

# 交易成本
COMMISSION_RATE = 0.0003  # 万分之三
SLIPPAGE_RATE = 0.0005    # 万分之五

# 初始资金
INITIAL_CAPITAL = 10000000  # 1000万
```

### 组合优化配置

```python
# 优化方法
OPTIMIZATION_METHOD = 'ic_weight'
# 可选: 'equal_weight', 'ic_weight', 'icir_weight',
#      'mean_variance', 'risk_parity', 'black_litterman'
```

## 输出说明

运行完成后，将在以下目录生成输出文件：

### data/ - 数据缓存
- `hs300_stocks.pkl` - 沪深300成分股列表
- `hs300_daily_data.pkl` - 日线行情数据
- `hs300_financial_data.pkl` - 财务数据（如果可用）
- `industry_data.pkl` - 行业分类数据

### results/ - 分析结果
- `raw_factors.csv` - 原始因子数据
- `processed_factors.csv` - 预处理后的因子数据
- `ic_analysis.csv` - IC/ICIR分析结果
- `factor_correlation.csv` - 因子相关性矩阵
- `selected_factors.csv` - 筛选后的有效因子
- `redundant_factors.csv` - 高相关因子对
- `returns_训练集.csv` - 训练集回测收益
- `returns_测试集.csv` - 测试集回测收益
- `returns_全样本.csv` - 全样本回测收益

### figures/ - 可视化图表
- `cumulative_returns.png` - 累计收益曲线
- `drawdown.png` - 回撤曲线
- `monthly_returns_heatmap.png` - 月度收益热力图
- `returns_distribution.png` - 收益率分布
- `rolling_metrics.png` - 滚动绩效指标
- `factor_weights.png` - 因子权重分布
- `correlation_heatmap.png` - 因子相关性热力图
- `performance_comparison.png` - 绩效对比图

## 常见问题

### Q1: 数据获取失败怎么办？

A: 
1. 检查网络连接
2. AKShare数据源可能偶尔不稳定，多尝试几次
3. 如果持续失败，程序会使用缓存数据（如果存在）

### Q2: 运行时间很长？

A:
1. 首次运行需要下载数据，会较慢
2. 后续运行会使用缓存，速度会快很多
3. 可以先运行 `quick_test.py` 快速验证流程
4. 可以缩短数据时间范围以加快速度

### Q3: 如何更新数据？

A:
```python
# 在 data_loader.py 中调用时设置 force_update=True
data = loader.get_all_stocks_data(force_update=True)
```

或直接删除 `data/` 目录下的缓存文件。

### Q4: 没有筛选出有效因子？

A:
1. 检查IC阈值设置是否过于严格
2. 适当降低 `IC_SIGNIFICANCE_THRESHOLD` 和 `ICIR_THRESHOLD`
3. 增加数据样本量（延长时间范围）
4. 检查因子计算是否正确

### Q5: 回测结果不理想？

A:
1. 这是正常现象，因子策略的有效性会随市场环境变化
2. 尝试不同的因子组合和权重分配方法
3. 调整回测参数（调仓频率、选股比例等）
4. 增加更多有效因子
5. 注意过拟合风险，确保样本外表现

### Q6: 如何添加自定义因子？

A: 在 `factor_constructor.py` 中添加新的因子构建方法：

```python
def my_custom_factor(self, period=20):
    """自定义因子"""
    result = []
    for stock_code, group in self.daily_data.groupby('股票代码'):
        group = group.sort_values('日期').reset_index(drop=True)
        # 计算因子值
        group['my_factor'] = ...  # 你的计算逻辑
        result.append(group[['股票代码', '日期', 'my_factor']])
    
    factor_df = pd.concat(result, ignore_index=True)
    return factor_df
```

然后在 `build_all_factors()` 方法中调用：
```python
factor_dfs.append(self.my_custom_factor(20))
```

## 性能优化建议

### 1. 数据缓存
首次运行后，数据会缓存到本地，后续运行速度会快很多。

### 2. 并行计算
可以在 `config.py` 中设置并行核心数：
```python
N_JOBS = 4  # 使用4个核心
```

### 3. 减少因子数量
如果计算很慢，可以减少动量因子的周期数量：
```python
MOMENTUM_PERIODS = [60, 120]  # 只使用两个周期
```

### 4. 缩短时间范围
测试时可以使用较短的时间范围：
```python
START_DATE = '2022-01-01'
END_DATE = '2023-12-31'
```

## 进阶使用

### 1. 自定义优化方法

```python
from portfolio_optimizer import PortfolioOptimizer

# 创建优化器
optimizer = PortfolioOptimizer(factor_returns_df)

# 使用自定义参数
weights = optimizer.optimize(
    method='mean_variance',
    target_return=0.15,
    weight_bounds=(0.05, 0.30)
)
```

### 2. 分市场环境回测

```python
# 牛市
bull_period = (processed_factors['日期'] >= '2020-03-01') & \
              (processed_factors['日期'] <= '2021-02-28')
bull_factors = processed_factors[bull_period]

# 熊市
bear_period = (processed_factors['日期'] >= '2021-03-01') & \
              (processed_factors['日期'] <= '2022-04-30')
bear_factors = processed_factors[bear_period]

# 分别回测...
```

### 3. 批量测试参数

```python
results = {}
for long_ratio in [0.05, 0.10, 0.15]:
    for short_ratio in [0.05, 0.10, 0.15]:
        returns_df = backtester.run_backtest(
            long_ratio=long_ratio,
            short_ratio=short_ratio
        )
        metrics = backtester.calculate_performance_metrics(returns_df)
        results[f"L{long_ratio}_S{short_ratio}"] = metrics
```

## 技术支持

如遇到问题：
1. 检查Python版本（需要3.7+）
2. 确保所有依赖包已正确安装
3. 查看错误日志和堆栈信息
4. 参考 `README_PROJECT.md` 了解项目详情

## 免责声明

本项目仅供学习和研究使用，不构成任何投资建议。实际投资请谨慎决策，风险自担。
