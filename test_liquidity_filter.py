#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
流动性筛选模块测试脚本
演示如何使用流动性筛选功能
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


def demo_full_workflow():
    """
    完整工作流程演示
    """
    print("\n" + "="*80)
    print("流动性筛选完整工作流程演示")
    print("="*80 + "\n")
    
    # 步骤1: 创建数据表
    print("步骤1: 创建数据表...")
    create_tables()
    
    # 步骤2: 获取成分股列表
    print("\n步骤2: 获取成分股列表...")
    stock_codes = get_stock_list()
    print(f"   获取到 {len(stock_codes)} 只成分股")
    
    # 限制测试范围（测试时只用部分股票，实际使用可以去掉这行）
    # stock_codes = stock_codes[:50]  # 测试时只取前50只
    
    # 步骤3: 获取历史日线数据
    print("\n步骤3: 获取历史日线数据...")
    print("   ⚠️  这一步可能需要较长时间，请耐心等待...")
    
    # 设置日期范围（获取最近3个月的数据用于测试）
    end_date = datetime.now()
    start_date = end_date - timedelta(days=120)  # 获取4个月数据确保有足够的交易日
    
    start_date_str = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')
    
    print(f"   日期范围: {start_date_str} 至 {end_date_str}")
    
    # 注释掉这行以跳过数据获取（如果已经获取过）
    # fetch_stock_daily_data(stock_codes, start_date_str, end_date_str)
    
    # 步骤4: 计算流动性排名
    print("\n步骤4: 计算流动性排名...")
    
    # 计算最近几个交易日的流动性排名
    test_dates = []
    current_date = end_date
    
    # 生成最近20个交易日（假设）
    for i in range(30):
        check_date = current_date - timedelta(days=i)
        # 跳过周末
        if check_date.weekday() < 5:  # 0-4 是周一到周五
            test_dates.append(check_date.strftime('%Y%m%d'))
            if len(test_dates) >= 20:
                break
    
    print(f"   计算日期: {test_dates[0]} (最新) 到 {test_dates[-1]}")
    
    # 注释掉这行以跳过排名计算（如果已经计算过）
    # for date in test_dates:
    #     calculate_liquidity_ranking(date, lookback_days=60)
    
    # 步骤5: 初始化股票池
    print("\n步骤5: 初始化并更新股票池...")
    
    # 使用最新的交易日
    latest_date = test_dates[0]
    print(f"   使用日期: {latest_date}")
    
    # 更新股票池（参数说明）
    # N=20: 检查过去20个交易日
    # K=10: 剔除规则 - 有10天不在前1500则剔除
    # M=5:  纳入规则 - 连续15天(N-M)在前1500可纳入
    
    # 注释掉这行以跳过股票池更新（如果已经更新过）
    # update_stock_pool(
    #     current_date=latest_date,
    #     target_size=1500,
    #     N=20,
    #     K=10,
    #     M=5
    # )
    
    # 步骤6: 查看统计信息
    print("\n步骤6: 查看股票池统计信息...")
    get_stock_pool_statistics(latest_date)
    
    print("\n" + "="*80)
    print("✅ 演示完成！")
    print("="*80 + "\n")


def demo_quick_test():
    """
    快速测试（适合首次运行）
    """
    print("\n" + "="*80)
    print("流动性筛选快速测试")
    print("="*80 + "\n")
    
    # 只获取少量股票的数据进行测试
    print("步骤1: 获取测试用的股票列表...")
    all_stocks = get_stock_list()
    test_stocks = all_stocks[:20]  # 只取20只股票测试
    print(f"   测试股票: {len(test_stocks)} 只")
    
    print("\n步骤2: 获取日线数据...")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=120)
    
    start_date_str = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')
    
    fetch_stock_daily_data(test_stocks, start_date_str, end_date_str)
    
    print("\n步骤3: 计算流动性排名...")
    latest_date = end_date.strftime('%Y%m%d')
    calculate_liquidity_ranking(latest_date, lookback_days=60)
    
    print("\n步骤4: 查看结果...")
    get_stock_pool_statistics()
    
    print("\n✅ 快速测试完成！")


def demo_pool_update_simulation():
    """
    模拟股票池的滚动更新过程
    """
    print("\n" + "="*80)
    print("股票池滚动更新模拟")
    print("="*80 + "\n")
    
    # 假设已经有了历史数据和排名
    # 模拟连续多天的股票池更新
    
    end_date = datetime.now()
    
    # 模拟最近10个交易日的更新
    for i in range(10, 0, -1):
        update_date = end_date - timedelta(days=i)
        
        # 跳过周末
        if update_date.weekday() >= 5:
            continue
        
        date_str = update_date.strftime('%Y%m%d')
        
        print(f"\n{'='*60}")
        print(f"更新日期: {date_str}")
        print(f"{'='*60}")
        
        # 先计算当日的流动性排名
        calculate_liquidity_ranking(date_str, lookback_days=60)
        
        # 更新股票池
        update_stock_pool(
            current_date=date_str,
            target_size=1500,
            N=20,   # 检查过去20个交易日
            K=10,   # 有10天不满足则剔除
            M=5     # 连续15天满足可纳入
        )
    
    print("\n✅ 滚动更新模拟完成！")


def show_usage():
    """
    显示使用说明
    """
    print("\n" + "="*80)
    print("流动性筛选模块使用说明")
    print("="*80 + "\n")
    
    print("📖 主要功能:")
    print("   1. 获取股票日线数据（包含成交金额）")
    print("   2. 计算60日平均成交金额并排名")
    print("   3. 基于流动性排名筛选前1500只股票")
    print("   4. 动态维护股票池（剔除低流动性，纳入高流动性）")
    print()
    
    print("🔧 核心参数:")
    print("   - lookback_days: 计算流动性的回溯天数（默认60个交易日）")
    print("   - target_size: 股票池目标规模（默认1500只）")
    print("   - N: 检查的交易日数量（默认20天）")
    print("   - K: 剔除阈值 - 过去N天中有K天不满足则剔除（默认10天）")
    print("   - M: 纳入条件 - 连续N-M天满足可纳入（默认5，即连续15天）")
    print()
    
    print("📊 剔除规则:")
    print("   股票在过去N个交易日中，有K个交易日不在流动性前1500名")
    print("   示例: N=20, K=10 表示过去20天中有10天不在前1500名则剔除")
    print()
    
    print("➕ 纳入规则（满足以下任一条件）:")
    print("   1. 股票池数量不足target_size")
    print("   2. 过去N个交易日中有(N-K)个交易日在前1500名")
    print("   3. 连续(N-M)个交易日在前1500名")
    print("   按照最新交易日的流动性排名纳入")
    print()
    
    print("🚀 使用示例:")
    print()
    print("   # 1. 获取股票列表")
    print("   stock_codes = get_stock_list()")
    print()
    print("   # 2. 获取日线数据")
    print("   fetch_stock_daily_data(stock_codes, '20230101', '20231231')")
    print()
    print("   # 3. 计算流动性排名")
    print("   calculate_liquidity_ranking('20231229', lookback_days=60)")
    print()
    print("   # 4. 更新股票池")
    print("   update_stock_pool(current_date='20231229', target_size=1500, N=20, K=10, M=5)")
    print()
    print("   # 5. 查看统计")
    print("   get_stock_pool_statistics('20231229')")
    print()
    
    print("⚠️  注意事项:")
    print("   1. 首次运行需要获取历史数据，可能需要较长时间")
    print("   2. Tushare API有调用频率限制，请适当设置sleep时间")
    print("   3. 建议先用少量股票测试，确认无误后再全量运行")
    print("   4. 定期更新时，只需要获取新增日期的数据即可")
    print()
    
    print("="*80 + "\n")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        
        if mode == 'quick':
            # 快速测试模式
            demo_quick_test()
        elif mode == 'full':
            # 完整流程模式
            demo_full_workflow()
        elif mode == 'simulate':
            # 模拟滚动更新
            demo_pool_update_simulation()
        elif mode == 'help':
            # 显示帮助
            show_usage()
        else:
            print(f"未知模式: {mode}")
            print("可用模式: quick, full, simulate, help")
    else:
        # 默认显示使用说明
        show_usage()
        
        print("\n💡 运行示例:")
        print("   python test_liquidity_filter.py help      # 显示详细说明")
        print("   python test_liquidity_filter.py quick     # 快速测试（20只股票）")
        print("   python test_liquidity_filter.py full      # 完整流程演示")
        print("   python test_liquidity_filter.py simulate  # 模拟滚动更新")
        print()
