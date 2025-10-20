#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
流动性筛选模块实际使用示例
演示完整的工作流程
"""

from liquidity_filter import (
    create_tables,
    get_stock_list,
    fetch_stock_daily_data,
    calculate_liquidity_ranking,
    update_stock_pool,
    get_stock_pool_statistics
)
from datetime import datetime, timedelta


def example_1_initial_setup():
    """
    示例1: 初始化设置
    首次使用时，需要创建表并获取历史数据
    """
    print("\n" + "="*80)
    print("示例1: 初始化设置")
    print("="*80 + "\n")
    
    # 步骤1: 创建数据表
    print("步骤1: 创建数据库表...")
    create_tables()
    
    # 步骤2: 获取所有成分股代码
    print("\n步骤2: 获取成分股列表...")
    stock_codes = get_stock_list()
    print(f"   共 {len(stock_codes)} 只成分股")
    
    # 步骤3: 获取历史数据（这里以最近3个月为例）
    print("\n步骤3: 获取历史日线数据...")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=120)  # 往前120天以确保有足够的交易日
    
    start_date_str = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')
    
    print(f"   时间范围: {start_date_str} ~ {end_date_str}")
    print(f"   股票数量: {len(stock_codes)}")
    print(f"   ⚠️  这一步会花费较长时间，请耐心等待...")
    
    # 注意：实际运行时取消下面这行的注释
    # fetch_stock_daily_data(stock_codes, start_date_str, end_date_str)
    
    print("\n✅ 初始化完成！")


def example_2_daily_update():
    """
    示例2: 日常更新流程
    每个交易日结束后运行，更新当天数据并刷新股票池
    """
    print("\n" + "="*80)
    print("示例2: 日常更新流程")
    print("="*80 + "\n")
    
    # 获取当前日期（实际使用时应该是交易日）
    current_date = datetime.now().strftime('%Y%m%d')
    print(f"更新日期: {current_date}")
    
    # 步骤1: 获取当天的日线数据
    print("\n步骤1: 获取当日日线数据...")
    stock_codes = get_stock_list()
    
    # 注意：实际运行时取消下面这行的注释
    # fetch_stock_daily_data(stock_codes, current_date, current_date)
    
    # 步骤2: 计算流动性排名
    print("\n步骤2: 计算流动性排名...")
    
    # 注意：实际运行时取消下面这行的注释
    # calculate_liquidity_ranking(current_date, lookback_days=60)
    
    # 步骤3: 更新股票池
    print("\n步骤3: 更新股票池...")
    
    # 注意：实际运行时取消下面这行的注释
    # update_stock_pool(
    #     current_date=current_date,
    #     target_size=1500,
    #     N=20,   # 检查过去20个交易日
    #     K=10,   # 有10天不满足则剔除
    #     M=5     # 连续15天(N-M)满足可纳入
    # )
    
    # 步骤4: 查看更新结果
    print("\n步骤4: 查看股票池统计...")
    get_stock_pool_statistics()
    
    print("\n✅ 日常更新完成！")


def example_3_custom_parameters():
    """
    示例3: 自定义参数
    展示如何调整参数以适应不同的筛选策略
    """
    print("\n" + "="*80)
    print("示例3: 自定义参数设置")
    print("="*80 + "\n")
    
    current_date = '20231229'  # 示例日期
    
    print("策略A: 严格筛选（快速剔除低流动性股票）")
    print("-" * 60)
    print("参数设置:")
    print("  N=15  - 检查过去15个交易日")
    print("  K=7   - 有7天不满足就剔除（剔除条件较严格）")
    print("  M=3   - 连续12天满足可纳入（纳入条件较宽松）")
    print()
    
    # update_stock_pool(current_date, target_size=1500, N=15, K=7, M=3)
    
    print("\n策略B: 宽松筛选（保持股票池稳定）")
    print("-" * 60)
    print("参数设置:")
    print("  N=30  - 检查过去30个交易日")
    print("  K=20  - 有20天不满足才剔除（剔除条件较宽松）")
    print("  M=10  - 连续20天满足可纳入（纳入条件较严格）")
    print()
    
    # update_stock_pool(current_date, target_size=1500, N=30, K=20, M=10)
    
    print("\n策略C: 平衡策略（推荐）")
    print("-" * 60)
    print("参数设置:")
    print("  N=20  - 检查过去20个交易日")
    print("  K=10  - 有10天不满足就剔除（平衡）")
    print("  M=5   - 连续15天满足可纳入（平衡）")
    print()
    
    # update_stock_pool(current_date, target_size=1500, N=20, K=10, M=5)
    
    print("✅ 参数示例展示完成！")


def example_4_backtest_update():
    """
    示例4: 回测式滚动更新
    回溯历史数据，模拟股票池的演变过程
    """
    print("\n" + "="*80)
    print("示例4: 回测式滚动更新")
    print("="*80 + "\n")
    
    # 设置回测期间
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)  # 回测最近30天
    
    print(f"回测期间: {start_date.strftime('%Y%m%d')} ~ {end_date.strftime('%Y%m%d')}")
    print()
    
    # 生成交易日列表（简化版，实际应该用交易日历）
    trade_dates = []
    current = start_date
    
    while current <= end_date:
        # 跳过周末
        if current.weekday() < 5:
            trade_dates.append(current.strftime('%Y%m%d'))
        current += timedelta(days=1)
    
    print(f"回测交易日数量: {len(trade_dates)}")
    print()
    
    # 逐日更新
    for i, trade_date in enumerate(trade_dates, 1):
        print(f"[{i}/{len(trade_dates)}] 更新日期: {trade_date}")
        
        # 计算流动性排名
        # calculate_liquidity_ranking(trade_date, lookback_days=60)
        
        # 更新股票池
        # update_stock_pool(trade_date, target_size=1500, N=20, K=10, M=5)
        
        print()
    
    print("✅ 回测更新完成！")
    
    # 查看最终统计
    get_stock_pool_statistics()


def example_5_query_results():
    """
    示例5: 查询分析结果
    展示如何查询和分析股票池数据
    """
    print("\n" + "="*80)
    print("示例5: 查询分析结果")
    print("="*80 + "\n")
    
    import sqlite3
    import pandas as pd
    
    conn = sqlite3.connect('index_constituents.db')
    
    # 查询1: 当前活跃的股票池
    print("查询1: 当前活跃股票池（前10只）")
    print("-" * 60)
    df1 = pd.read_sql("""
        SELECT ts_code, in_date, in_reason
        FROM stock_pool
        WHERE status = 'active'
        ORDER BY in_date DESC
        LIMIT 10
    """, conn)
    
    if not df1.empty:
        print(df1.to_string(index=False))
    else:
        print("暂无数据")
    
    # 查询2: 最近被剔除的股票
    print("\n\n查询2: 最近被剔除的股票（前10只）")
    print("-" * 60)
    df2 = pd.read_sql("""
        SELECT ts_code, out_date, out_reason
        FROM stock_pool
        WHERE status = 'removed'
        ORDER BY out_date DESC
        LIMIT 10
    """, conn)
    
    if not df2.empty:
        print(df2.to_string(index=False))
    else:
        print("暂无数据")
    
    # 查询3: 股票池变更历史
    print("\n\n查询3: 股票池变更历史（最近20条）")
    print("-" * 60)
    df3 = pd.read_sql("""
        SELECT update_date, action, ts_code, reason
        FROM pool_update_log
        ORDER BY create_time DESC
        LIMIT 20
    """, conn)
    
    if not df3.empty:
        print(df3.to_string(index=False))
    else:
        print("暂无数据")
    
    # 查询4: 某只股票的流动性历史
    print("\n\n查询4: 示例股票的流动性排名历史")
    print("-" * 60)
    df4 = pd.read_sql("""
        SELECT trade_date, liquidity_rank, avg_amount_60d, is_top_1500
        FROM liquidity_ranking
        WHERE ts_code = '600519.SH'
        ORDER BY trade_date DESC
        LIMIT 10
    """, conn)
    
    if not df4.empty:
        print("股票代码: 600519.SH (贵州茅台)")
        print(df4.to_string(index=False))
    else:
        print("暂无数据")
    
    conn.close()
    
    print("\n✅ 查询示例完成！")


def main():
    """主函数"""
    print("\n" + "="*80)
    print("流动性筛选模块 - 使用示例集合")
    print("="*80)
    
    print("\n请选择要运行的示例:")
    print("  1 - 初始化设置（首次使用）")
    print("  2 - 日常更新流程")
    print("  3 - 自定义参数设置")
    print("  4 - 回测式滚动更新")
    print("  5 - 查询分析结果")
    print("  0 - 全部运行（仅展示流程）")
    print()
    
    choice = input("请输入选项 (0-5): ").strip()
    
    if choice == '1':
        example_1_initial_setup()
    elif choice == '2':
        example_2_daily_update()
    elif choice == '3':
        example_3_custom_parameters()
    elif choice == '4':
        example_4_backtest_update()
    elif choice == '5':
        example_5_query_results()
    elif choice == '0':
        print("\n运行所有示例（仅展示流程，不实际执行）...\n")
        example_1_initial_setup()
        example_2_daily_update()
        example_3_custom_parameters()
        example_4_backtest_update()
        example_5_query_results()
    else:
        print("无效选项！")
    
    print("\n" + "="*80)
    print("示例运行结束")
    print("="*80 + "\n")


if __name__ == '__main__':
    # 如果直接运行，显示第5个示例（查询结果）
    example_5_query_results()
