# multi_factor_strategy

## 项目简介

基于多因子的量化投资策略系统，包含指数成分股数据获取和流动性筛选模块。

## 主要功能

### 1. 指数成分股数据获取 (`fetch_index_constituents.py`)

- 从Tushare获取沪深300和中证500成分股数据
- 时间范围：2021-2023年
- 数据存储在SQLite数据库中

**使用方法:**
```bash
python3 fetch_index_constituents.py
```

### 2. 流动性筛选模块 (`liquidity_filter.py`)

基于流动性原则的股票筛选和动态股票池维护系统。

**核心功能:**
- 计算股票过去60个交易日的平均成交金额
- 按流动性排名，筛选前1500只股票
- 基于规则动态剔除低流动性股票
- 基于规则动态纳入高流动性股票
- 完整的历史追踪和日志记录

**筛选规则:**

1. **剔除规则**: 过去N个交易日中有K个交易日不在前1500名
   - 默认: N=20, K=10（过去20天中有10天不满足则剔除）

2. **纳入规则**（满足以下任一条件）:
   - 股票池数量不足1500只
   - 过去N个交易日中有(N-K)个交易日在前1500名
   - 连续(N-M)个交易日在前1500名
   - 默认: N=20, K=10, M=5（连续15天满足可纳入）

**使用方法:**
```python
from liquidity_filter import (
    create_tables,
    get_stock_list,
    fetch_stock_daily_data,
    calculate_liquidity_ranking,
    update_stock_pool,
    get_stock_pool_statistics
)

# 1. 创建数据表
create_tables()

# 2. 获取股票列表
stock_codes = get_stock_list()

# 3. 获取日线数据
fetch_stock_daily_data(stock_codes, '20230101', '20231231')

# 4. 计算流动性排名
calculate_liquidity_ranking('20231229', lookback_days=60)

# 5. 更新股票池
update_stock_pool('20231229', target_size=1500, N=20, K=10, M=5)

# 6. 查看统计信息
get_stock_pool_statistics()
```

## 文件说明

| 文件 | 说明 |
|------|------|
| `fetch_index_constituents.py` | 获取指数成分股数据的脚本 |
| `liquidity_filter.py` | 流动性筛选核心模块 |
| `test_liquidity_filter.py` | 流动性筛选测试脚本 |
| `example_usage.py` | 使用示例集合 |
| `LIQUIDITY_FILTER_README.md` | 流动性筛选详细文档 |
| `requirements.txt` | Python依赖包列表 |
| `index_constituents.db` | SQLite数据库文件 |

## 数据库表结构

### index_constituents (指数成分股)
- 存储沪深300和中证500的成分股数据
- 包含股票代码、名称、纳入/剔除日期等

### stock_daily_data (股票日线数据)
- 存储股票的日线行情数据
- 包含开高低收、成交量、成交额等

### liquidity_ranking (流动性排名)
- 存储每日的流动性排名结果
- 包含60日平均成交额、排名、是否在前1500等

### stock_pool (股票池)
- 存储当前和历史的股票池
- 记录纳入/剔除日期和原因

### pool_update_log (更新日志)
- 记录股票池的所有变更操作
- 用于审计和分析

## 快速开始

### 安装依赖
```bash
pip install -r requirements.txt
```

### 获取成分股数据
```bash
python3 fetch_index_constituents.py
```

### 运行流动性筛选测试
```bash
# 查看帮助
python3 test_liquidity_filter.py help

# 快速测试（20只股票）
python3 test_liquidity_filter.py quick

# 完整流程
python3 test_liquidity_filter.py full
```

### 查看使用示例
```bash
python3 example_usage.py
```

## 参数说明

### 流动性计算参数
- `lookback_days`: 回溯天数（默认60个交易日）

### 股票池维护参数
- `target_size`: 目标股票池规模（默认1500只）
- `N`: 检查的交易日数量（默认20天）
- `K`: 剔除/纳入阈值（默认10天）
- `M`: 连续满足条件阈值（默认5天）

## 注意事项

1. **Tushare Token**: 需要在代码中配置有效的Tushare token
2. **API限制**: Tushare API有调用频率限制，首次获取大量数据需要时间
3. **数据完整性**: 建议获取足够的历史数据（至少120天）以确保流动性计算准确
4. **交易日历**: 实际使用时应考虑交易日历，过滤非交易日

## 技术栈

- Python 3.x
- Tushare (数据源)
- SQLAlchemy (ORM)
- Pandas (数据处理)
- SQLite (数据库)

## 版本信息

- 版本: 1.0
- 最后更新: 2025-10-20

## 许可证

MIT License