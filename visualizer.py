# -*- coding: utf-8 -*-
"""
可视化模块 - 策略性能可视化
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
from datetime import datetime

warnings.filterwarnings('ignore')

# 设置中文字体和样式
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
sns.set_style("whitegrid")


class Visualizer:
    """策略可视化器"""
    
    def __init__(self, output_dir='./figures'):
        """
        初始化可视化器
        
        Parameters:
        -----------
        output_dir : str
            图表输出目录
        """
        self.output_dir = output_dir
        print(f"可视化器初始化完成，输出目录: {output_dir}")
    
    def plot_cumulative_returns(self, returns_df, benchmark_df=None, 
                               title='策略累计收益曲线', 
                               figsize=(12, 6)):
        """
        绘制累计收益曲线
        
        Parameters:
        -----------
        returns_df : pd.DataFrame
            策略收益数据（需包含'日期'和'累计收益率'列）
        benchmark_df : pd.DataFrame, optional
            基准收益数据
        title : str
            图表标题
        figsize : tuple
            图表大小
        """
        plt.figure(figsize=figsize)
        
        # 策略收益曲线
        plt.plot(returns_df['日期'], returns_df['累计收益率'] * 100, 
                label='策略', linewidth=2, color='#2E86AB')
        
        # 基准收益曲线
        if benchmark_df is not None and '累计收益率' in benchmark_df.columns:
            plt.plot(benchmark_df['日期'], benchmark_df['累计收益率'] * 100,
                    label='基准', linewidth=2, color='#A23B72', linestyle='--')
        
        plt.title(title, fontsize=14, fontweight='bold')
        plt.xlabel('日期', fontsize=12)
        plt.ylabel('累计收益率 (%)', fontsize=12)
        plt.legend(fontsize=11)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        # 保存图表
        filename = f"{self.output_dir}/cumulative_returns.png"
        plt.savefig(filename, dpi=100, bbox_inches='tight')
        plt.close()
        
        print(f"已保存: {filename}")
    
    def plot_drawdown(self, returns_df, title='策略回撤曲线', figsize=(12, 6)):
        """
        绘制回撤曲线
        
        Parameters:
        -----------
        returns_df : pd.DataFrame
            策略收益数据
        title : str
            图表标题
        figsize : tuple
            图表大小
        """
        # 计算回撤
        cumulative = (1 + returns_df['收益率']).cumprod()
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max * 100
        
        plt.figure(figsize=figsize)
        plt.fill_between(returns_df['日期'], drawdown, 0, 
                        alpha=0.3, color='#E63946', label='回撤区域')
        plt.plot(returns_df['日期'], drawdown, 
                color='#E63946', linewidth=2, label='回撤曲线')
        
        # 标注最大回撤点
        max_dd_idx = drawdown.idxmin()
        max_dd_date = returns_df.loc[max_dd_idx, '日期']
        max_dd_value = drawdown.iloc[max_dd_idx]
        
        plt.scatter([max_dd_date], [max_dd_value], 
                   color='red', s=100, zorder=5, label=f'最大回撤: {max_dd_value:.2f}%')
        
        plt.title(title, fontsize=14, fontweight='bold')
        plt.xlabel('日期', fontsize=12)
        plt.ylabel('回撤 (%)', fontsize=12)
        plt.legend(fontsize=11)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        # 保存图表
        filename = f"{self.output_dir}/drawdown.png"
        plt.savefig(filename, dpi=100, bbox_inches='tight')
        plt.close()
        
        print(f"已保存: {filename}")
    
    def plot_monthly_returns(self, returns_df, title='月度收益热力图', figsize=(14, 8)):
        """
        绘制月度收益热力图
        
        Parameters:
        -----------
        returns_df : pd.DataFrame
            策略收益数据
        title : str
            图表标题
        figsize : tuple
            图表大小
        """
        # 确保日期是datetime类型
        df = returns_df.copy()
        df['日期'] = pd.to_datetime(df['日期'])
        df['年份'] = df['日期'].dt.year
        df['月份'] = df['日期'].dt.month
        
        # 按月汇总收益
        monthly_returns = df.groupby(['年份', '月份'])['收益率'].sum().reset_index()
        
        # 透视表
        pivot_table = monthly_returns.pivot(index='年份', columns='月份', values='收益率')
        pivot_table = pivot_table * 100  # 转换为百分比
        
        # 绘制热力图
        plt.figure(figsize=figsize)
        sns.heatmap(pivot_table, annot=True, fmt='.2f', cmap='RdYlGn', 
                   center=0, cbar_kws={'label': '收益率 (%)'}, 
                   linewidths=0.5, linecolor='gray')
        
        plt.title(title, fontsize=14, fontweight='bold', pad=20)
        plt.xlabel('月份', fontsize=12)
        plt.ylabel('年份', fontsize=12)
        plt.tight_layout()
        
        # 保存图表
        filename = f"{self.output_dir}/monthly_returns_heatmap.png"
        plt.savefig(filename, dpi=100, bbox_inches='tight')
        plt.close()
        
        print(f"已保存: {filename}")
    
    def plot_returns_distribution(self, returns_df, title='收益率分布', figsize=(12, 6)):
        """
        绘制收益率分布图
        
        Parameters:
        -----------
        returns_df : pd.DataFrame
            策略收益数据
        title : str
            图表标题
        figsize : tuple
            图表大小
        """
        returns = returns_df['收益率'] * 100  # 转换为百分比
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
        
        # 直方图
        ax1.hist(returns, bins=30, edgecolor='black', alpha=0.7, color='#457B9D')
        ax1.axvline(returns.mean(), color='red', linestyle='--', 
                   linewidth=2, label=f'均值: {returns.mean():.2f}%')
        ax1.axvline(returns.median(), color='green', linestyle='--', 
                   linewidth=2, label=f'中位数: {returns.median():.2f}%')
        ax1.set_xlabel('收益率 (%)', fontsize=11)
        ax1.set_ylabel('频数', fontsize=11)
        ax1.set_title('收益率直方图', fontsize=12)
        ax1.legend(fontsize=10)
        ax1.grid(True, alpha=0.3)
        
        # 箱线图
        ax2.boxplot(returns, vert=True)
        ax2.set_ylabel('收益率 (%)', fontsize=11)
        ax2.set_title('收益率箱线图', fontsize=12)
        ax2.grid(True, alpha=0.3, axis='y')
        
        plt.suptitle(title, fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        
        # 保存图表
        filename = f"{self.output_dir}/returns_distribution.png"
        plt.savefig(filename, dpi=100, bbox_inches='tight')
        plt.close()
        
        print(f"已保存: {filename}")
    
    def plot_rolling_metrics(self, returns_df, window=12, 
                            title='滚动绩效指标', figsize=(12, 10)):
        """
        绘制滚动绩效指标
        
        Parameters:
        -----------
        returns_df : pd.DataFrame
            策略收益数据
        window : int
            滚动窗口大小
        title : str
            图表标题
        figsize : tuple
            图表大小
        """
        df = returns_df.copy()
        returns = df['收益率']
        
        # 计算滚动指标
        rolling_return = returns.rolling(window=window).mean() * 100
        rolling_vol = returns.rolling(window=window).std() * 100
        rolling_sharpe = rolling_return / (rolling_vol + 1e-10)
        
        fig, axes = plt.subplots(3, 1, figsize=figsize)
        
        # 滚动收益率
        axes[0].plot(df['日期'], rolling_return, color='#2E86AB', linewidth=2)
        axes[0].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        axes[0].set_ylabel('滚动收益率 (%)', fontsize=11)
        axes[0].set_title(f'{window}期滚动收益率', fontsize=12)
        axes[0].grid(True, alpha=0.3)
        
        # 滚动波动率
        axes[1].plot(df['日期'], rolling_vol, color='#E63946', linewidth=2)
        axes[1].set_ylabel('滚动波动率 (%)', fontsize=11)
        axes[1].set_title(f'{window}期滚动波动率', fontsize=12)
        axes[1].grid(True, alpha=0.3)
        
        # 滚动夏普比率
        axes[2].plot(df['日期'], rolling_sharpe, color='#06A77D', linewidth=2)
        axes[2].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        axes[2].set_ylabel('滚动夏普比率', fontsize=11)
        axes[2].set_xlabel('日期', fontsize=11)
        axes[2].set_title(f'{window}期滚动夏普比率', fontsize=12)
        axes[2].grid(True, alpha=0.3)
        
        plt.suptitle(title, fontsize=14, fontweight='bold', y=0.995)
        plt.tight_layout()
        
        # 保存图表
        filename = f"{self.output_dir}/rolling_metrics.png"
        plt.savefig(filename, dpi=100, bbox_inches='tight')
        plt.close()
        
        print(f"已保存: {filename}")
    
    def plot_factor_weights(self, weights_dict, title='因子权重分布', figsize=(10, 6)):
        """
        绘制因子权重分布图
        
        Parameters:
        -----------
        weights_dict : dict
            因子权重字典 {'factor_name': weight}
        title : str
            图表标题
        figsize : tuple
            图表大小
        """
        # 过滤权重小于1%的因子
        filtered_weights = {k: v for k, v in weights_dict.items() if v > 0.01}
        
        if len(filtered_weights) == 0:
            print("没有权重大于1%的因子")
            return
        
        # 排序
        sorted_items = sorted(filtered_weights.items(), key=lambda x: x[1], reverse=True)
        factors = [item[0] for item in sorted_items]
        weights = [item[1] * 100 for item in sorted_items]
        
        # 绘制条形图
        plt.figure(figsize=figsize)
        colors = plt.cm.viridis(np.linspace(0, 1, len(factors)))
        bars = plt.barh(factors, weights, color=colors, edgecolor='black', linewidth=0.5)
        
        # 添加数值标签
        for bar in bars:
            width = bar.get_width()
            plt.text(width, bar.get_y() + bar.get_height()/2, 
                    f'{width:.2f}%', ha='left', va='center', fontsize=10)
        
        plt.xlabel('权重 (%)', fontsize=12)
        plt.title(title, fontsize=14, fontweight='bold')
        plt.grid(True, alpha=0.3, axis='x')
        plt.tight_layout()
        
        # 保存图表
        filename = f"{self.output_dir}/factor_weights.png"
        plt.savefig(filename, dpi=100, bbox_inches='tight')
        plt.close()
        
        print(f"已保存: {filename}")
    
    def plot_performance_comparison(self, results_dict, 
                                   metrics=['年化收益率', '年化波动率', '夏普比率', '最大回撤'],
                                   title='策略绩效对比', figsize=(12, 8)):
        """
        绘制多个策略的绩效对比图
        
        Parameters:
        -----------
        results_dict : dict
            策略结果字典 {'strategy_name': metrics_dict}
        metrics : list
            要比较的指标列表
        title : str
            图表标题
        figsize : tuple
            图表大小
        """
        # 准备数据
        strategies = list(results_dict.keys())
        n_metrics = len(metrics)
        
        # 创建子图
        fig, axes = plt.subplots(2, 2, figsize=figsize)
        axes = axes.flatten()
        
        for i, metric in enumerate(metrics):
            if i >= len(axes):
                break
            
            values = [results_dict[s].get(metric, 0) for s in strategies]
            
            # 对于百分比指标，转换为百分比显示
            if metric in ['年化收益率', '年化波动率', '最大回撤', '胜率']:
                values = [v * 100 for v in values]
                ylabel = f'{metric} (%)'
            else:
                ylabel = metric
            
            # 绘制条形图
            colors = ['#2E86AB', '#A23B72', '#F18F01', '#06A77D', '#C73E1D'][:len(strategies)]
            axes[i].bar(strategies, values, color=colors, edgecolor='black', linewidth=1)
            axes[i].set_ylabel(ylabel, fontsize=11)
            axes[i].set_title(metric, fontsize=12, fontweight='bold')
            axes[i].grid(True, alpha=0.3, axis='y')
            
            # 旋转x轴标签
            axes[i].tick_params(axis='x', rotation=45)
            
            # 添加数值标签
            for j, v in enumerate(values):
                axes[i].text(j, v, f'{v:.2f}', ha='center', va='bottom', fontsize=9)
        
        plt.suptitle(title, fontsize=14, fontweight='bold', y=0.98)
        plt.tight_layout()
        
        # 保存图表
        filename = f"{self.output_dir}/performance_comparison.png"
        plt.savefig(filename, dpi=100, bbox_inches='tight')
        plt.close()
        
        print(f"已保存: {filename}")
    
    def create_performance_report(self, returns_df, metrics_dict, 
                                 benchmark_df=None, weights_dict=None):
        """
        创建完整的绩效报告（所有图表）
        
        Parameters:
        -----------
        returns_df : pd.DataFrame
            策略收益数据
        metrics_dict : dict
            绩效指标字典
        benchmark_df : pd.DataFrame, optional
            基准收益数据
        weights_dict : dict, optional
            因子权重字典
        """
        print("\n" + "="*50)
        print("生成绩效报告...")
        print("="*50 + "\n")
        
        # 1. 累计收益曲线
        self.plot_cumulative_returns(returns_df, benchmark_df)
        
        # 2. 回撤曲线
        self.plot_drawdown(returns_df)
        
        # 3. 月度收益热力图
        try:
            self.plot_monthly_returns(returns_df)
        except Exception as e:
            print(f"月度收益热力图绘制失败: {e}")
        
        # 4. 收益率分布
        self.plot_returns_distribution(returns_df)
        
        # 5. 滚动绩效指标
        if len(returns_df) >= 12:
            self.plot_rolling_metrics(returns_df, window=12)
        
        # 6. 因子权重分布
        if weights_dict is not None:
            self.plot_factor_weights(weights_dict)
        
        print("\n" + "="*50)
        print("绩效报告生成完成！")
        print("="*50 + "\n")


if __name__ == '__main__':
    # 测试可视化器
    np.random.seed(42)
    
    # 模拟收益数据
    dates = pd.date_range('2018-01-01', '2023-12-31', freq='M')
    returns = np.random.randn(len(dates)) * 0.05 + 0.01
    
    returns_df = pd.DataFrame({
        '日期': dates,
        '收益率': returns,
        '累计收益率': (1 + pd.Series(returns)).cumprod() - 1,
        '净值': (1 + pd.Series(returns)).cumprod()
    })
    
    # 模拟绩效指标
    metrics = {
        '总收益率': 0.85,
        '年化收益率': 0.15,
        '年化波动率': 0.12,
        '夏普比率': 1.25,
        '最大回撤': -0.15,
        '胜率': 0.62
    }
    
    # 模拟因子权重
    weights = {
        'momentum_60': 0.25,
        'volatility_60': 0.20,
        'ma20_ratio': 0.18,
        'reversal_20': 0.15,
        'ep_factor': 0.12,
        'turnover_factor': 0.10
    }
    
    visualizer = Visualizer()
    visualizer.create_performance_report(returns_df, metrics, weights_dict=weights)
