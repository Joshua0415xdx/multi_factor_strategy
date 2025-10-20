# 流动性筛选模块 - 快速开始指南

## 🚀 一分钟快速开始

### 1. 安装依赖
```bash
pip install tushare pandas sqlalchemy
```

### 2. 查看已有数据
```bash
python3 -c "from liquidity_filter import get_stock_list; stocks = get_stock_list(); print(f'已有 {len(stocks)} 只成分股')"
```

### 3. 运行快速测试（20只股票）
```bash
python3 test_liquidity_filter.py quick
```

## 📖 完整工作流程

### 步骤1: 初始化（首次使用）

```python
from liquidity_filter import create_tables, get_stock_list, fetch_stock_daily_data

# 创建数据表
create_tables()

# 获取股票列表
stocks = get_stock_list()

# 获取历史数据（建议至少120天）
fetch_stock_daily_data(stocks, '20230901', '20231231')
```

### 步骤2: 计算流动性排名

```python
from liquidity_filter import calculate_liquidity_ranking

# 计算指定日期的流动性排名（回溯60个交易日）
calculate_liquidity_ranking('20231229', lookback_days=60)
```

### 步骤3: 更新股票池

```python
from liquidity_filter import update_stock_pool

# 更新股票池（使用默认参数）
update_stock_pool(
    current_date='20231229',
    target_size=1500,  # 目标1500只股票
    N=20,              # 检查过去20个交易日
    K=10,              # 有10天不满足则剔除
    M=5                # 连续15天满足可纳入
)
```

### 步骤4: 查看结果

```python
from liquidity_filter import get_stock_pool_statistics

# 查看统计信息
get_stock_pool_statistics()
```

## 🔄 日常更新（每日运行）

```python
from datetime import datetime
from liquidity_filter import *

# 获取当前日期
today = datetime.now().strftime('%Y%m%d')

# 1. 获取当日数据
stocks = get_stock_list()
fetch_stock_daily_data(stocks, today, today)

# 2. 计算流动性排名
calculate_liquidity_ranking(today)

# 3. 更新股票池
update_stock_pool(today)

# 4. 查看结果
get_stock_pool_statistics()
```

## 📊 核心参数速查

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `lookback_days` | 60 | 计算流动性的回溯交易日数 |
| `target_size` | 1500 | 股票池目标规模 |
| `N` | 20 | 检查的交易日数量 |
| `K` | 10 | 剔除阈值（过去N天中有K天不满足） |
| `M` | 5 | 纳入条件（连续N-M天满足） |

## 🎯 规则速记

### 剔除规则
```
过去 N=20 天中，有 K=10 天不在前1500名 → 剔除
```

### 纳入规则（任一满足）
```
1. 股票池数量 < 1500
2. 过去 N=20 天中，有 N-K=10 天在前1500名
3. 连续 N-M=15 天在前1500名
```

## 💡 常用命令

### 查看帮助
```bash
python3 test_liquidity_filter.py help
```

### 快速测试（少量股票）
```bash
python3 test_liquidity_filter.py quick
```

### 完整演示
```bash
python3 test_liquidity_filter.py full
```

### 查看数据库表
```bash
python3 -c "import sqlite3; conn=sqlite3.connect('index_constituents.db'); c=conn.cursor(); c.execute('SELECT name FROM sqlite_master WHERE type=\"table\"'); [print(t[0]) for t in c.fetchall()]"
```

### 查看股票池规模
```bash
python3 -c "from liquidity_filter import get_stock_pool_statistics; get_stock_pool_statistics()"
```

## 🔍 常见问题

**Q: 首次运行需要多长时间？**  
A: 取决于股票数量和时间范围。约800只股票，120天数据，约需15-30分钟。

**Q: 如何调整参数使筛选更严格？**  
A: 减小K值（更容易剔除），增大M值（更难纳入）。例如：N=20, K=7, M=8

**Q: 如何调整参数使筛选更宽松？**  
A: 增大K值（更难剔除），减小M值（更容易纳入）。例如：N=20, K=15, M=3

**Q: 数据存储在哪里？**  
A: SQLite数据库文件 `index_constituents.db`

**Q: 如何重新初始化？**  
A: 删除数据库文件后重新运行即可：`rm index_constituents.db && python3 liquidity_filter.py`

## 📞 更多信息

- 详细文档: `LIQUIDITY_FILTER_README.md`
- 使用示例: `example_usage.py`
- 测试脚本: `test_liquidity_filter.py`
- 项目说明: `README.md`

---

**快速链接:**
- [详细文档](LIQUIDITY_FILTER_README.md)
- [项目README](README.md)
