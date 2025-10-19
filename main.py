# -*- coding: utf-8 -*-
"""
沪深300多因子选股策略 - 主程序

摩根大通量化研究实习项目复现
"""

import pandas as pd
import numpy as np
import warnings
import os
import sys
from datetime import datetime

# 导入自定义模块
from data_loader import DataLoader
from factor_constructor import FactorConstructor
from factor_processor import FactorProcessor
from factor_analyzer import FactorAnalyzer
from backtest import Backtest
from portfolio_optimizer import PortfolioOptimizer, calculate_factor_returns
from visualizer import Visualizer
import config

warnings.filterwarnings('ignore')


def print_section(title):
    """打印分节标题"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")


def main():
    """主函数"""
    
    print_section("沪深300多因子选股策略 - JPMorgan量化研究项目")
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"数据区间: {config.START_DATE} 至 {config.END_DATE}")
    print(f"训练集: {config.TRAIN_START} 至 {config.TRAIN_END}")
    print(f"测试集: {config.TEST_START} 至 {config.TEST_END}")
    
    # ==================== 步骤1: 数据获取 ====================
    print_section("步骤1: 数据获取")
    
    loader = DataLoader(
        start_date=config.START_DATE,
        end_date=config.END_DATE,
        data_dir=config.DATA_DIR
    )
    
    data = loader.prepare_data()
    
    if len(data['daily']) == 0:
        print("错误：未能获取任何数据，程序退出")
        return
    
    print(f"✓ 数据获取完成")
    print(f"  - 行情数据: {len(data['daily'])} 条")
    print(f"  - 财务数据: {len(data['financial'])} 条")
    print(f"  - 行业数据: {len(data['industry'])} 条")
    
    # ==================== 步骤2: 因子构建 ====================
    print_section("步骤2: 因子构建")
    
    constructor = FactorConstructor(
        daily_data=data['daily'],
        financial_data=data['financial'],
        industry_data=data['industry']
    )
    
    factors = constructor.build_all_factors()
    
    print(f"✓ 因子构建完成")
    print(f"  - 总因子数: {len([col for col in factors.columns if col not in ['股票代码', '日期', 'return_1d', 'return_5d', 'return_20d']])}")
    print(f"  - 数据维度: {factors.shape}")
    
    # 保存原始因子数据
    factors.to_csv(f"{config.RESULTS_DIR}/raw_factors.csv", index=False, encoding='utf-8-sig')
    
    # ==================== 步骤3: 因子预处理 ====================
    print_section("步骤3: 因子预处理")
    
    processor = FactorProcessor(factors, data['industry'])
    
    # 填充缺失值
    factors = processor.fill_missing_values(method='zero')
    
    # 移除缺失率过高的因子
    valid_factors = processor.remove_outlier_factors(max_missing_rate=0.5)
    
    # 预处理因子
    processed_factors = processor.process_factors(
        winsorize_method=config.STANDARDIZATION_METHOD.lower() if config.STANDARDIZATION_METHOD == 'MAD' else 'mad',
        standardize_method=config.STANDARDIZATION_METHOD.lower(),
        industry_neutral=config.INDUSTRY_NEUTRAL,
        market_cap_neutral=config.MARKET_CAP_NEUTRAL
    )
    
    print(f"✓ 因子预处理完成")
    print(f"  - 有效因子数: {len(valid_factors)}")
    
    # 保存处理后的因子数据
    processed_factors.to_csv(f"{config.RESULTS_DIR}/processed_factors.csv", 
                            index=False, encoding='utf-8-sig')
    
    # ==================== 步骤4: 因子分析与筛选 ====================
    print_section("步骤4: 因子分析与筛选")
    
    analyzer = FactorAnalyzer(processed_factors, output_dir=config.RESULTS_DIR)
    
    # IC/ICIR分析
    ic_results = analyzer.analyze_all_factors_ic(
        return_col='return_20d',
        method=config.IC_METHOD
    )
    
    # 因子筛选
    selected_factors = analyzer.select_factors(
        ic_threshold=config.IC_SIGNIFICANCE_THRESHOLD,
        icir_threshold=config.ICIR_THRESHOLD,
        corr_threshold=config.CORRELATION_THRESHOLD,
        return_col='return_20d'
    )
    
    if len(selected_factors) == 0:
        print("警告：没有筛选出有效因子，使用所有因子")
        selected_factors = valid_factors[:10]  # 使用前10个因子
    
    print(f"✓ 因子分析完成")
    print(f"  - 筛选后因子数: {len(selected_factors)}")
    print(f"  - 筛选因子列表: {selected_factors[:5]}..." if len(selected_factors) > 5 else f"  - 筛选因子列表: {selected_factors}")
    
    # 绘制相关性热力图
    try:
        analyzer.plot_correlation_heatmap(selected_factors[:15])
    except Exception as e:
        print(f"  绘制相关性热力图失败: {e}")
    
    # ==================== 步骤5: 因子权重优化 ====================
    print_section("步骤5: 因子权重优化")
    
    # 计算因子收益率序列（用于组合优化）
    try:
        factor_returns_df = calculate_factor_returns(
            processed_factors, 
            selected_factors, 
            return_col='return_20d'
        )
        
        # 只使用训练集数据进行优化
        train_mask = (factor_returns_df.index >= config.TRAIN_START) & \
                    (factor_returns_df.index <= config.TRAIN_END)
        train_factor_returns = factor_returns_df[train_mask]
        
        if len(train_factor_returns) > 10:
            optimizer = PortfolioOptimizer(train_factor_returns)
            
            # 尝试不同的优化方法
            optimization_results = {}
            
            # 1. 等权重
            result_eq = optimizer.optimize('equal_weight')
            optimization_results['equal_weight'] = result_eq
            
            # 2. IC加权
            ic_values = ic_results.set_index('factor').loc[selected_factors, 'ic_mean'].values
            result_ic = optimizer.optimize('ic_weight', ic_values=ic_values)
            optimization_results['ic_weight'] = result_ic
            
            # 3. ICIR加权
            ic_std = ic_results.set_index('factor').loc[selected_factors, 'ic_std'].values
            result_icir = optimizer.optimize('icir_weight', ic_values=ic_values, ic_std=ic_std)
            optimization_results['icir_weight'] = result_icir
            
            # 4. 风险平价
            try:
                result_rp = optimizer.optimize('risk_parity')
                optimization_results['risk_parity'] = result_rp
            except Exception as e:
                print(f"风险平价优化失败: {e}")
            
            # 选择最佳方法（这里使用ICIR加权）
            best_method = config.OPTIMIZATION_METHOD
            if best_method in optimization_results:
                factor_weights = dict(zip(
                    optimization_results[best_method]['factor_names'],
                    optimization_results[best_method]['weights']
                ))
            else:
                factor_weights = dict(zip(selected_factors, result_eq['weights']))
            
            print(f"✓ 因子权重优化完成")
            print(f"  - 优化方法: {best_method}")
        else:
            print("训练数据不足，使用等权重")
            factor_weights = {f: 1.0/len(selected_factors) for f in selected_factors}
    
    except Exception as e:
        print(f"因子权重优化失败: {e}")
        print("使用等权重")
        factor_weights = {f: 1.0/len(selected_factors) for f in selected_factors}
    
    # ==================== 步骤6: 回测 ====================
    print_section("步骤6: 策略回测")
    
    # 分别在训练集和测试集上回测
    results = {}
    
    for period_name, (start_date, end_date) in [
        ('训练集', (config.TRAIN_START, config.TRAIN_END)),
        ('测试集', (config.TEST_START, config.TEST_END)),
        ('全样本', (config.START_DATE, config.END_DATE))
    ]:
        print(f"\n--- {period_name}回测 ({start_date} 至 {end_date}) ---")
        
        # 筛选时间范围
        period_factors = processed_factors[
            (processed_factors['日期'] >= start_date) &
            (processed_factors['日期'] <= end_date)
        ].copy()
        
        period_daily = data['daily'][
            (data['daily']['日期'] >= start_date) &
            (data['daily']['日期'] <= end_date)
        ].copy()
        
        if len(period_factors) == 0 or len(period_daily) == 0:
            print(f"  {period_name}数据不足，跳过")
            continue
        
        # 创建回测器
        backtester = Backtest(
            factors_df=period_factors,
            daily_data=period_daily,
            selected_factors=selected_factors,
            initial_capital=config.INITIAL_CAPITAL,
            commission_rate=config.COMMISSION_RATE,
            slippage_rate=config.SLIPPAGE_RATE
        )
        
        # 运行回测
        returns_df = backtester.run_backtest(
            rebalance_freq=config.REBALANCE_FREQ,
            long_ratio=config.LONG_RATIO,
            short_ratio=config.SHORT_RATIO,
            method='ic_weight',
            factor_weights=factor_weights
        )
        
        if len(returns_df) > 0:
            # 计算绩效指标
            metrics = backtester.calculate_performance_metrics(returns_df)
            backtester.print_performance_summary(metrics)
            
            # 保存结果
            results[period_name] = {
                'returns_df': returns_df,
                'metrics': metrics
            }
            
            # 保存收益数据
            returns_df.to_csv(
                f"{config.RESULTS_DIR}/returns_{period_name}.csv",
                index=False, encoding='utf-8-sig'
            )
        else:
            print(f"  {period_name}回测未产生收益数据")
    
    # ==================== 步骤7: 可视化与报告 ====================
    print_section("步骤7: 生成可视化报告")
    
    visualizer = Visualizer(output_dir=config.FIGURES_DIR)
    
    # 为全样本生成完整报告
    if '全样本' in results:
        visualizer.create_performance_report(
            returns_df=results['全样本']['returns_df'],
            metrics_dict=results['全样本']['metrics'],
            weights_dict=factor_weights
        )
    
    # 绘制不同时期的绩效对比
    if len(results) > 1:
        metrics_comparison = {
            name: result['metrics'] 
            for name, result in results.items()
        }
        visualizer.plot_performance_comparison(metrics_comparison)
    
    print(f"✓ 可视化报告生成完成")
    
    # ==================== 完成 ====================
    print_section("策略复现完成")
    
    print("输出文件：")
    print(f"  - 因子数据: {config.RESULTS_DIR}/")
    print(f"  - 回测结果: {config.RESULTS_DIR}/returns_*.csv")
    print(f"  - 图表: {config.FIGURES_DIR}/")
    
    # 打印最终总结
    print("\n策略绩效总结（全样本）：")
    if '全样本' in results:
        metrics = results['全样本']['metrics']
        print(f"  年化收益率: {metrics['年化收益率']*100:.2f}%")
        print(f"  夏普比率:   {metrics['夏普比率']:.2f}")
        print(f"  最大回撤:   {metrics['最大回撤']*100:.2f}%")
        print(f"  胜率:       {metrics['胜率']*100:.2f}%")
    
    print(f"\n结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n" + "="*70)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
    except Exception as e:
        print(f"\n\n程序执行出错: {e}")
        import traceback
        traceback.print_exc()
