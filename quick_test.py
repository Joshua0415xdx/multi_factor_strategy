# -*- coding: utf-8 -*-
"""
快速测试脚本 - 使用少量数据快速验证策略流程
"""

import pandas as pd
import numpy as np
import warnings
from datetime import datetime

from data_loader import DataLoader
from factor_constructor import FactorConstructor
from factor_processor import FactorProcessor
from factor_analyzer import FactorAnalyzer
from backtest import Backtest
from visualizer import Visualizer

warnings.filterwarnings('ignore')


def quick_test():
    """快速测试策略流程"""
    
    print("\n" + "="*60)
    print("  沪深300多因子选股策略 - 快速测试")
    print("="*60 + "\n")
    
    # 使用较短的时间范围
    START_DATE = '2022-01-01'
    END_DATE = '2023-06-30'
    
    print(f"测试数据区间: {START_DATE} 至 {END_DATE}")
    print("注意：这是快速测试，使用较少数据以加快速度\n")
    
    try:
        # 1. 数据获取
        print("步骤1/6: 获取数据...")
        loader = DataLoader(START_DATE, END_DATE)
        data = loader.prepare_data()
        
        if len(data['daily']) == 0:
            print("错误：未能获取数据")
            return
        
        print(f"  ✓ 获取 {len(data['daily'])} 条行情数据\n")
        
        # 2. 因子构建
        print("步骤2/6: 构建因子...")
        constructor = FactorConstructor(
            daily_data=data['daily'],
            financial_data=data['financial'],
            industry_data=data['industry']
        )
        factors = constructor.build_all_factors()
        print(f"  ✓ 构建 {len([c for c in factors.columns if c not in ['股票代码', '日期', 'return_1d', 'return_5d', 'return_20d']])} 个因子\n")
        
        # 3. 因子预处理
        print("步骤3/6: 预处理因子...")
        processor = FactorProcessor(factors, data['industry'])
        factors = processor.fill_missing_values(method='zero')
        processed_factors = processor.process_factors(
            winsorize_method='mad',
            standardize_method='zscore',
            industry_neutral=False
        )
        print(f"  ✓ 预处理完成\n")
        
        # 4. 因子分析
        print("步骤4/6: 分析因子...")
        analyzer = FactorAnalyzer(processed_factors)
        ic_results = analyzer.analyze_all_factors_ic()
        
        # 简化因子筛选
        valid_factors = ic_results.nlargest(5, 'icir')['factor'].tolist()
        print(f"  ✓ 筛选出 {len(valid_factors)} 个有效因子\n")
        
        # 5. 回测
        print("步骤5/6: 运行回测...")
        backtester = Backtest(
            factors_df=processed_factors,
            daily_data=data['daily'],
            selected_factors=valid_factors
        )
        
        returns_df = backtester.run_backtest(
            rebalance_freq='M',
            long_ratio=0.1,
            short_ratio=0.1
        )
        
        if len(returns_df) > 0:
            metrics = backtester.calculate_performance_metrics(returns_df)
            print(f"  ✓ 回测完成\n")
            
            # 打印结果
            print("策略绩效:")
            print(f"  年化收益率: {metrics['年化收益率']*100:.2f}%")
            print(f"  夏普比率:   {metrics['夏普比率']:.2f}")
            print(f"  最大回撤:   {metrics['最大回撤']*100:.2f}%")
            print(f"  胜率:       {metrics['胜率']*100:.2f}%\n")
            
            # 6. 生成图表
            print("步骤6/6: 生成图表...")
            visualizer = Visualizer()
            visualizer.plot_cumulative_returns(returns_df)
            visualizer.plot_drawdown(returns_df)
            print(f"  ✓ 图表已保存到 ./figures/\n")
        else:
            print("  警告：回测未产生收益数据\n")
        
        print("="*60)
        print("  快速测试完成！")
        print("="*60)
        print("\n若要运行完整策略，请执行: python main.py\n")
        
    except Exception as e:
        print(f"\n测试过程出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    quick_test()
