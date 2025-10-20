# 流动性筛选模块使用文档

## 📋 概述

本模块实现了基于流动性原则的股票筛选功能，用于从沪深300和中证500成分股中筛选出高流动性股票，并动态维护股票池。

## 🎯 核心功能

1. **流动性计算**: 计算股票过去60个交易日的平均成交金额
2. **排名筛选**: 对所有股票按流动性排名，筛选前1500只
3. **动态维护**: 基于规则自动剔除低流动性股票，纳入高流动性股票
4. **历史追踪**: 记录股票池的所有变更历史

## 📊 数据库表结构

### 1. stock_daily_data (股票日线数据)
- `ts_code`: 股票代码
- `trade_date`: 交易日期
- `close/open/high/low`: 价格数据
- `vol`: 成交量(手)
- `amount`: 成交额(千元)

### 2. liquidity_ranking (流动性排名)
- `ts_code`: 股票代码
- `trade_date`: 交易日期
- `avg_amount_60d`: 过去60日平均成交金额
- `liquidity_rank`: 流动性排名
- `is_top_1500`: 是否在前1500名

### 3. stock_pool (股票池)
- `ts_code`: 股票代码
- `in_date`: 纳入日期
- `out_date`: 剔除日期
- `status`: 状态 (active/removed)
- `in_reason/out_reason`: 纳入/剔除原因

### 4. pool_update_log (更新日志)
- `update_date`: 更新日期
- `action`: 操作类型 (add/remove)
- `ts_code`: 股票代码
- `reason`: 操作原因

## 🔧 核心参数说明

### 流动性计算参数
- **lookback_days**: 60 (默认)
  - 计算平均成交额的回溯交易日数量

### 股票池维护参数
- **target_size**: 1500 (默认)
  - 股票池的目标规模

- **N**: 20 (默认)
  - 检查的交易日数量
  
- **K**: 10 (默认)
  - 剔除阈值：过去N天中有K天不满足条件
  
- **M**: 5 (默认)
  - 纳入条件：连续N-M天满足条件 (即连续15天)

## 📖 规则说明

### 剔除规则
股票在**过去N个交易日中，有K个交易日**不在流动性前1500名时被剔除。

**示例**: 
- N=20, K=10
- 过去20个交易日中，有10天流动性排名不在前1500，则剔除该股票

### 纳入规则（满足以下任一条件）

1. **股票池数量不足**
   - 当前股票池数量 < target_size
   - 按流动性排名补充

2. **累计满足条件**
   - 过去N个交易日中有**(N-K)个交易日**在前1500名
   - 示例: N=20, K=10，则需要10天在前1500

3. **连续满足条件**
   - 连续**(N-M)个交易日**在前1500名
   - 示例: N=20, M=5，则需要连续15天在前1500

## 🚀 使用示例

### 1. 基础使用流程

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

# 3. 获取日线数据（首次运行）
fetch_stock_daily_data(
    stock_codes=stock_codes,
    start_date='20230101',
    end_date='20231231'
)

# 4. 计算流动性排名
calculate_liquidity_ranking(
    trade_date='20231229',
    lookback_days=60
)

# 5. 更新股票池
update_stock_pool(
    current_date='20231229',
    target_size=1500,
    N=20,
    K=10,
    M=5
)

# 6. 查看统计信息
get_stock_pool_statistics('20231229')
```

### 2. 日常更新流程

```python
from datetime import datetime

# 每日更新（假设在交易日结束后运行）
current_date = datetime.now().strftime('%Y%m%d')

# 只需获取最新一天的数据
stock_codes = get_stock_list()
fetch_stock_daily_data(stock_codes, current_date, current_date)

# 计算流动性排名
calculate_liquidity_ranking(current_date)

# 更新股票池
update_stock_pool(current_date)

# 查看更新结果
get_stock_pool_statistics()
```

### 3. 滚动回溯更新

```python
from datetime import datetime, timedelta

# 回溯最近30天，滚动更新股票池
end_date = datetime.now()

for i in range(30, 0, -1):
    update_date = end_date - timedelta(days=i)
    
    # 跳过周末
    if update_date.weekday() >= 5:
        continue
    
    date_str = update_date.strftime('%Y%m%d')
    
    # 计算排名
    calculate_liquidity_ranking(date_str)
    
    # 更新股票池
    update_stock_pool(date_str)
```

## 🧪 测试模式

使用提供的测试脚本快速验证功能：

```bash
# 显示帮助信息
python test_liquidity_filter.py help

# 快速测试（仅20只股票）
python test_liquidity_filter.py quick

# 完整流程演示
python test_liquidity_filter.py full

# 模拟滚动更新
python test_liquidity_filter.py simulate
```

## ⚠️ 注意事项

### 1. API调用限制
- Tushare API有调用频率限制
- 建议在`fetch_stock_daily_data`中设置适当的sleep时间
- 首次获取大量数据可能需要较长时间

### 2. 数据准备
- 首次运行需要获取足够的历史数据（建议至少120天）
- 确保数据覆盖计算流动性所需的60个交易日
- 交易日和自然日不同，需要考虑周末和节假日

### 3. 参数调优
- N、K、M参数可根据实际需求调整
- N越大，判断周期越长，稳定性越好
- K越小，剔除条件越严格
- M越小，纳入条件越宽松

### 4. 性能优化
- 建议先用少量股票测试
- 确认无误后再全量运行
- 可以并行处理多个股票的数据获取

### 5. 数据完整性
- 某些股票可能存在停牌等情况，导致数据缺失
- 计算流动性时会自动过滤数据不足的股票
- 建议定期检查数据完整性

## 📈 输出示例

### 流动性排名输出
```
============================================================
计算流动性排名: 20231229
回溯周期: 60 个交易日
============================================================

存储流动性排名数据...
✅ 流动性排名计算完成！
   总股票数: 800
   前1500名股票数: 800
   平均成交额范围: 1234.56 - 9876543.21 千元
```

### 股票池更新输出
```
============================================================
更新股票池: 20231229
目标规模: 1500 只
参数: N=20, K=10, M=5
============================================================

📊 当前股票池规模: 1495 只

🗑️  剔除股票: 3 只
   - 600001.SH
   - 600002.SH
   - 600003.SH

➕ 需要纳入: 8 只股票
✅ 纳入股票: 8 只
   + 600100.SH
   + 600101.SH
   + 600102.SH
   + 600103.SH
   + 600104.SH
   ... 还有 3 只

============================================================
✅ 股票池更新完成！
   最终规模: 1500 只
   剔除: 3 只
   纳入: 8 只
============================================================
```

## 🔍 查询示例

### 查看活跃股票
```python
from sqlalchemy import create_engine
import pandas as pd

engine = create_engine('sqlite:///index_constituents.db')

# 查询当前活跃的股票池
df = pd.read_sql("""
    SELECT ts_code, stock_name, in_date, in_reason
    FROM stock_pool
    WHERE status = 'active'
    ORDER BY in_date DESC
""", engine)

print(df.head(10))
```

### 查看历史变更
```python
# 查询最近的股票池变更记录
df = pd.read_sql("""
    SELECT update_date, action, ts_code, reason
    FROM pool_update_log
    ORDER BY create_time DESC
    LIMIT 50
""", engine)

print(df)
```

### 分析流动性趋势
```python
# 查询某只股票的流动性历史排名
ts_code = '600519.SH'

df = pd.read_sql(f"""
    SELECT trade_date, liquidity_rank, avg_amount_60d, is_top_1500
    FROM liquidity_ranking
    WHERE ts_code = '{ts_code}'
    ORDER BY trade_date DESC
    LIMIT 30
""", engine)

print(df)
```

## 📞 技术支持

如有问题，请检查：
1. Tushare token是否正确配置
2. 数据库连接是否正常
3. 数据是否已正确获取
4. 参数设置是否合理

---

**版本**: 1.0  
**最后更新**: 2025-10-20
