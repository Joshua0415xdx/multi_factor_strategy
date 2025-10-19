# -*- coding: utf-8 -*-
"""
回测模块 - 多因子策略回测
"""

import pandas as pd
import numpy as np
import warnings
from datetime import datetime

warnings.filterwarnings('ignore')


class Backtest:
    """多因子策略回测器"""
    
    def __init__(self, factors_df, daily_data, selected_factors,
                 initial_capital=10000000, 
                 commission_rate=0.0003,
                 slippage_rate=0.0005):
        """
        初始化回测器
        
        Parameters:
        -----------
        factors_df : pd.DataFrame
            因子数据
        daily_data : pd.DataFrame
            日线行情数据
        selected_factors : list
            选定的因子列表
        initial_capital : float
            初始资金
        commission_rate : float
            佣金费率
        slippage_rate : float
            滑点费率
        """
        self.factors_df = factors_df.copy()
        self.daily_data = daily_data.copy()
        self.selected_factors = selected_factors
        self.initial_capital = initial_capital
        self.commission_rate = commission_rate
        self.slippage_rate = slippage_rate
        
        # 确保日期格式正确
        self.factors_df['日期'] = pd.to_datetime(self.factors_df['日期'])
        self.daily_data['日期'] = pd.to_datetime(self.daily_data['日期'])
        
        print(f"回测器初始化完成")
        print(f"初始资金: {initial_capital:,.0f}")
        print(f"佣金费率: {commission_rate*10000:.1f}bp")
        print(f"滑点费率: {slippage_rate*10000:.1f}bp")
        print(f"使用因子数量: {len(selected_factors)}")
    
    def calculate_composite_score(self, method='equal_weight', factor_weights=None):
        """
        计算综合因子得分
        
        Parameters:
        -----------
        method : str
            合成方法：'equal_weight', 'ic_weight'
        factor_weights : dict, optional
            因子权重字典
        
        Returns:
        --------
        pd.DataFrame
            包含综合得分的DataFrame
        """
        print(f"\n使用 {method} 方法计算综合因子得分...")
        
        df = self.factors_df.copy()
        
        # 只保留选定的因子
        available_factors = [f for f in self.selected_factors if f in df.columns]
        
        if len(available_factors) == 0:
            print("警告：没有可用的因子")
            df['composite_score'] = 0
            return df
        
        if method == 'equal_weight':
            # 等权重
            df['composite_score'] = df[available_factors].mean(axis=1)
            
        elif method == 'ic_weight':
            # IC加权
            if factor_weights is not None:
                weights = np.array([factor_weights.get(f, 1.0) for f in available_factors])
                weights = weights / weights.sum()  # 归一化
                df['composite_score'] = (df[available_factors] * weights).sum(axis=1)
            else:
                # 如果没有提供权重，使用等权
                df['composite_score'] = df[available_factors].mean(axis=1)
        
        return df
    
    def construct_portfolio(self, df, long_ratio=0.1, short_ratio=0.1):
        """
        构建多空组合
        
        Parameters:
        -----------
        df : pd.DataFrame
            包含综合得分的DataFrame
        long_ratio : float
            多头持仓比例（前X%）
        short_ratio : float
            空头持仓比例（后X%）
        
        Returns:
        --------
        pd.DataFrame
            组合持仓
        """
        # 按综合得分排序
        df = df.sort_values('composite_score', ascending=False)
        
        n_stocks = len(df)
        n_long = int(n_stocks * long_ratio)
        n_short = int(n_stocks * short_ratio)
        
        # 多头组合（得分最高的X%）
        long_stocks = df.head(n_long).copy()
        long_stocks['position'] = 'long'
        long_stocks['weight'] = 1.0 / n_long if n_long > 0 else 0
        
        # 空头组合（得分最低的X%）
        short_stocks = df.tail(n_short).copy()
        short_stocks['position'] = 'short'
        short_stocks['weight'] = -1.0 / n_short if n_short > 0 else 0
        
        # 合并
        portfolio = pd.concat([long_stocks, short_stocks], ignore_index=True)
        
        return portfolio
    
    def run_backtest(self, 
                    rebalance_freq='M',
                    long_ratio=0.1,
                    short_ratio=0.1,
                    method='equal_weight',
                    factor_weights=None):
        """
        运行回测
        
        Parameters:
        -----------
        rebalance_freq : str
            调仓频率：'M'月度, 'W'周度
        long_ratio : float
            多头比例
        short_ratio : float
            空头比例
        method : str
            因子合成方法
        factor_weights : dict, optional
            因子权重
        
        Returns:
        --------
        pd.DataFrame
            回测结果
        """
        print("\n" + "="*50)
        print("开始回测...")
        print("="*50 + "\n")
        
        # 计算综合得分
        df = self.calculate_composite_score(method, factor_weights)
        
        # 按调仓频率重采样日期
        if rebalance_freq == 'M':
            # 获取每月最后一个交易日
            rebalance_dates = df.groupby(df['日期'].dt.to_period('M'))['日期'].max().values
        elif rebalance_freq == 'W':
            # 获取每周最后一个交易日
            rebalance_dates = df.groupby(df['日期'].dt.to_period('W'))['日期'].max().values
        else:
            rebalance_dates = df['日期'].unique()
        
        print(f"调仓日期数量: {len(rebalance_dates)}")
        
        # 回测循环
        portfolio_returns = []
        portfolio_positions = []
        
        for i in range(len(rebalance_dates) - 1):
            rebalance_date = rebalance_dates[i]
            next_rebalance_date = rebalance_dates[i + 1]
            
            # 获取调仓日的数据
            date_data = df[df['日期'] == rebalance_date].copy()
            
            if len(date_data) == 0:
                continue
            
            # 构建组合
            portfolio = self.construct_portfolio(date_data, long_ratio, short_ratio)
            
            if len(portfolio) == 0:
                continue
            
            # 计算持有期收益
            period_returns = []
            
            for _, stock in portfolio.iterrows():
                stock_code = stock['股票代码']
                weight = stock['weight']
                
                # 获取该股票在持有期的价格数据
                stock_data = self.daily_data[
                    (self.daily_data['股票代码'] == stock_code) &
                    (self.daily_data['日期'] >= rebalance_date) &
                    (self.daily_data['日期'] <= next_rebalance_date)
                ].sort_values('日期')
                
                if len(stock_data) >= 2:
                    # 计算收益率
                    entry_price = stock_data['close'].iloc[0]
                    exit_price = stock_data['close'].iloc[-1]
                    stock_return = (exit_price / entry_price - 1)
                    
                    # 考虑交易成本
                    transaction_cost = (self.commission_rate + self.slippage_rate) * 2  # 买入和卖出
                    stock_return -= transaction_cost
                    
                    # 加权收益
                    weighted_return = weight * stock_return
                    period_returns.append(weighted_return)
            
            if len(period_returns) > 0:
                portfolio_return = np.sum(period_returns)
                
                portfolio_returns.append({
                    '日期': next_rebalance_date,
                    '收益率': portfolio_return,
                    '多头数量': len(portfolio[portfolio['position'] == 'long']),
                    '空头数量': len(portfolio[portfolio['position'] == 'short'])
                })
                
                portfolio_positions.append(portfolio)
        
        # 转换为DataFrame
        returns_df = pd.DataFrame(portfolio_returns)
        
        if len(returns_df) == 0:
            print("警告：回测未产生任何收益数据")
            return pd.DataFrame()
        
        # 计算累计收益
        returns_df['累计收益率'] = (1 + returns_df['收益率']).cumprod() - 1
        returns_df['净值'] = (1 + returns_df['收益率']).cumprod()
        
        print("\n" + "="*50)
        print("回测完成！")
        print("="*50 + "\n")
        
        # 保存组合持仓记录
        self.portfolio_positions = portfolio_positions
        self.returns_df = returns_df
        
        return returns_df
    
    def calculate_performance_metrics(self, returns_df):
        """
        计算策略绩效指标
        
        Parameters:
        -----------
        returns_df : pd.DataFrame
            回测收益数据
        
        Returns:
        --------
        dict
            绩效指标
        """
        if len(returns_df) == 0:
            return {}
        
        returns = returns_df['收益率'].values
        
        # 总收益率
        total_return = returns_df['累计收益率'].iloc[-1]
        
        # 年化收益率
        n_periods = len(returns)
        if rebalance_freq == 'M':
            periods_per_year = 12
        elif rebalance_freq == 'W':
            periods_per_year = 52
        else:
            periods_per_year = 252
        
        years = n_periods / periods_per_year
        annual_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0
        
        # 年化波动率
        annual_volatility = returns.std() * np.sqrt(periods_per_year)
        
        # 夏普比率（假设无风险利率为3%）
        risk_free_rate = 0.03
        sharpe_ratio = (annual_return - risk_free_rate) / annual_volatility if annual_volatility > 0 else 0
        
        # 最大回撤
        cumulative = (1 + returns).cumprod()
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # 胜率
        win_rate = (returns > 0).sum() / len(returns)
        
        # 信息比率
        information_ratio = returns.mean() / returns.std() * np.sqrt(periods_per_year) if returns.std() > 0 else 0
        
        # 卡玛比率
        calmar_ratio = annual_return / abs(max_drawdown) if max_drawdown != 0 else 0
        
        metrics = {
            '总收益率': total_return,
            '年化收益率': annual_return,
            '年化波动率': annual_volatility,
            '夏普比率': sharpe_ratio,
            '最大回撤': max_drawdown,
            '胜率': win_rate,
            '信息比率': information_ratio,
            '卡玛比率': calmar_ratio,
            '交易次数': n_periods
        }
        
        return metrics
    
    def print_performance_summary(self, metrics):
        """打印绩效摘要"""
        print("\n" + "="*50)
        print("策略绩效摘要")
        print("="*50)
        print(f"总收益率:      {metrics['总收益率']*100:>8.2f}%")
        print(f"年化收益率:    {metrics['年化收益率']*100:>8.2f}%")
        print(f"年化波动率:    {metrics['年化波动率']*100:>8.2f}%")
        print(f"夏普比率:      {metrics['夏普比率']:>8.2f}")
        print(f"信息比率:      {metrics['信息比率']:>8.2f}")
        print(f"最大回撤:      {metrics['最大回撤']*100:>8.2f}%")
        print(f"卡玛比率:      {metrics['卡玛比率']:>8.2f}")
        print(f"胜率:          {metrics['胜率']*100:>8.2f}%")
        print(f"交易次数:      {metrics['交易次数']:>8.0f}")
        print("="*50 + "\n")


# 全局变量用于性能指标计算
rebalance_freq = 'M'


if __name__ == '__main__':
    # 测试回测器
    from data_loader import DataLoader
    from factor_constructor import FactorConstructor
    from factor_processor import FactorProcessor
    from factor_analyzer import FactorAnalyzer
    
    loader = DataLoader('2018-01-01', '2020-12-31')
    data = loader.prepare_data()
    
    constructor = FactorConstructor(
        daily_data=data['daily'],
        financial_data=data['financial'],
        industry_data=data['industry']
    )
    
    factors = constructor.build_all_factors()
    
    processor = FactorProcessor(factors, data['industry'])
    factors = processor.fill_missing_values(method='zero')
    processed_factors = processor.process_factors()
    
    analyzer = FactorAnalyzer(processed_factors)
    selected_factors = analyzer.select_factors()
    
    # 回测
    backtester = Backtest(
        factors_df=processed_factors,
        daily_data=data['daily'],
        selected_factors=selected_factors
    )
    
    returns_df = backtester.run_backtest(
        rebalance_freq='M',
        long_ratio=0.1,
        short_ratio=0.1
    )
    
    metrics = backtester.calculate_performance_metrics(returns_df)
    backtester.print_performance_summary(metrics)
