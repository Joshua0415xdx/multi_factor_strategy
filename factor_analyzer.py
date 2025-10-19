# -*- coding: utf-8 -*-
"""
因子分析模块 - IC/ICIR分析、分层收益分析、相关性分析
"""

import pandas as pd
import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
import seaborn as sns
import warnings

warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


class FactorAnalyzer:
    """因子分析器 - 评估因子有效性"""
    
    def __init__(self, factors_df, output_dir='./results'):
        """
        初始化因子分析器
        
        Parameters:
        -----------
        factors_df : pd.DataFrame
            因子数据（包含收益率）
        output_dir : str
            结果输出目录
        """
        self.factors_df = factors_df.copy()
        self.output_dir = output_dir
        
        # 识别因子列
        self.factor_cols = [col for col in self.factors_df.columns 
                           if col not in ['股票代码', '日期', 'return_1d', 'return_5d', 'return_20d']]
        
        print(f"因子分析器初始化完成，共 {len(self.factor_cols)} 个因子")
    
    def calculate_ic(self, factor_name, return_col='return_20d', method='spearman'):
        """
        计算因子的IC（信息系数）
        
        Parameters:
        -----------
        factor_name : str
            因子名称
        return_col : str
            收益率列名
        method : str
            相关系数方法：'spearman' or 'pearson'
        
        Returns:
        --------
        pd.DataFrame
            IC时间序列
        """
        ic_list = []
        
        for date, date_group in self.factors_df.groupby('日期'):
            # 去除缺失值
            valid_data = date_group[[factor_name, return_col]].dropna()
            
            if len(valid_data) < 10:  # 至少需要10个样本
                continue
            
            # 计算相关系数
            if method == 'spearman':
                corr, pvalue = stats.spearmanr(valid_data[factor_name], valid_data[return_col])
            else:
                corr, pvalue = stats.pearsonr(valid_data[factor_name], valid_data[return_col])
            
            ic_list.append({
                '日期': date,
                'IC': corr,
                'p_value': pvalue
            })
        
        ic_df = pd.DataFrame(ic_list)
        return ic_df
    
    def calculate_ic_ir(self, factor_name, return_col='return_20d', method='spearman'):
        """
        计算因子的IC和ICIR
        
        Parameters:
        -----------
        factor_name : str
            因子名称
        return_col : str
            收益率列名
        method : str
            相关系数方法
        
        Returns:
        --------
        dict
            包含IC均值、ICIR、胜率等指标
        """
        ic_df = self.calculate_ic(factor_name, return_col, method)
        
        if len(ic_df) == 0:
            return {
                'factor': factor_name,
                'ic_mean': np.nan,
                'ic_std': np.nan,
                'icir': np.nan,
                'ic_win_rate': np.nan,
                'ic_abs_mean': np.nan
            }
        
        ic_mean = ic_df['IC'].mean()
        ic_std = ic_df['IC'].std()
        icir = ic_mean / ic_std if ic_std > 0 else 0
        ic_win_rate = (ic_df['IC'] > 0).sum() / len(ic_df)
        ic_abs_mean = ic_df['IC'].abs().mean()
        
        return {
            'factor': factor_name,
            'ic_mean': ic_mean,
            'ic_std': ic_std,
            'icir': icir,
            'ic_win_rate': ic_win_rate,
            'ic_abs_mean': ic_abs_mean
        }
    
    def analyze_all_factors_ic(self, return_col='return_20d', method='spearman'):
        """
        分析所有因子的IC
        
        Parameters:
        -----------
        return_col : str
            收益率列名
        method : str
            相关系数方法
        
        Returns:
        --------
        pd.DataFrame
            所有因子的IC统计结果
        """
        print("\n" + "="*50)
        print("开始IC/ICIR分析...")
        print("="*50 + "\n")
        
        results = []
        
        for factor_name in self.factor_cols:
            print(f"分析因子: {factor_name}")
            result = self.calculate_ic_ir(factor_name, return_col, method)
            results.append(result)
        
        results_df = pd.DataFrame(results)
        results_df = results_df.sort_values('icir', ascending=False)
        
        print("\n" + "="*50)
        print("IC/ICIR分析完成！")
        print("="*50 + "\n")
        print("Top 10 因子（按ICIR排序）：")
        print(results_df.head(10))
        
        # 保存结果
        results_df.to_csv(f"{self.output_dir}/ic_analysis.csv", index=False, encoding='utf-8-sig')
        
        return results_df
    
    def quantile_analysis(self, factor_name, return_col='return_20d', n_quantiles=5):
        """
        因子分层收益分析
        
        Parameters:
        -----------
        factor_name : str
            因子名称
        return_col : str
            收益率列名
        n_quantiles : int
            分层数量
        
        Returns:
        --------
        pd.DataFrame
            分层收益统计
        """
        quantile_returns = {f'Q{i+1}': [] for i in range(n_quantiles)}
        
        for date, date_group in self.factors_df.groupby('日期'):
            # 去除缺失值
            valid_data = date_group[[factor_name, return_col]].dropna()
            
            if len(valid_data) < n_quantiles * 2:  # 至少每组2个样本
                continue
            
            # 分层
            valid_data['quantile'] = pd.qcut(
                valid_data[factor_name], 
                q=n_quantiles, 
                labels=[f'Q{i+1}' for i in range(n_quantiles)],
                duplicates='drop'
            )
            
            # 计算每组平均收益
            for q in quantile_returns.keys():
                q_data = valid_data[valid_data['quantile'] == q]
                if len(q_data) > 0:
                    quantile_returns[q].append(q_data[return_col].mean())
        
        # 统计结果
        results = {}
        for q, returns in quantile_returns.items():
            if len(returns) > 0:
                results[q] = {
                    'mean_return': np.mean(returns),
                    'std_return': np.std(returns),
                    'sharpe': np.mean(returns) / np.std(returns) if np.std(returns) > 0 else 0,
                    'win_rate': np.sum(np.array(returns) > 0) / len(returns)
                }
        
        # 计算多空组合收益
        if 'Q1' in results and f'Q{n_quantiles}' in results:
            q1_returns = quantile_returns['Q1']
            q5_returns = quantile_returns[f'Q{n_quantiles}']
            
            # 确保两个列表长度一致
            min_len = min(len(q1_returns), len(q5_returns))
            long_short = np.array(q5_returns[:min_len]) - np.array(q1_returns[:min_len])
            
            results['Long-Short'] = {
                'mean_return': np.mean(long_short),
                'std_return': np.std(long_short),
                'sharpe': np.mean(long_short) / np.std(long_short) if np.std(long_short) > 0 else 0,
                'win_rate': np.sum(long_short > 0) / len(long_short) if len(long_short) > 0 else 0
            }
        
        return pd.DataFrame(results).T
    
    def analyze_all_factors_quantile(self, return_col='return_20d', n_quantiles=5):
        """
        分析所有因子的分层收益
        
        Parameters:
        -----------
        return_col : str
            收益率列名
        n_quantiles : int
            分层数量
        
        Returns:
        --------
        dict
            所有因子的分层收益结果
        """
        print("\n" + "="*50)
        print("开始因子分层收益分析...")
        print("="*50 + "\n")
        
        results = {}
        
        for factor_name in self.factor_cols[:10]:  # 限制数量以加快速度
            print(f"分析因子: {factor_name}")
            result = self.quantile_analysis(factor_name, return_col, n_quantiles)
            results[factor_name] = result
        
        print("\n" + "="*50)
        print("因子分层收益分析完成！")
        print("="*50 + "\n")
        
        return results
    
    def calculate_correlation_matrix(self):
        """
        计算因子相关性矩阵
        
        Returns:
        --------
        pd.DataFrame
            相关性矩阵
        """
        print("\n" + "="*50)
        print("计算因子相关性矩阵...")
        print("="*50 + "\n")
        
        # 只保留因子列
        factor_data = self.factors_df[self.factor_cols].copy()
        
        # 计算相关性
        corr_matrix = factor_data.corr(method='spearman')
        
        # 保存结果
        corr_matrix.to_csv(f"{self.output_dir}/factor_correlation.csv", encoding='utf-8-sig')
        
        print(f"因子相关性矩阵形状: {corr_matrix.shape}")
        print(f"平均绝对相关系数: {corr_matrix.abs().mean().mean():.4f}")
        
        return corr_matrix
    
    def identify_redundant_factors(self, threshold=0.7):
        """
        识别冗余因子
        
        Parameters:
        -----------
        threshold : float
            相关性阈值
        
        Returns:
        --------
        list
            冗余因子对列表
        """
        print(f"\n识别相关性高于 {threshold} 的因子对...")
        
        corr_matrix = self.calculate_correlation_matrix()
        
        redundant_pairs = []
        
        # 遍历相关性矩阵
        for i in range(len(corr_matrix.columns)):
            for j in range(i+1, len(corr_matrix.columns)):
                if abs(corr_matrix.iloc[i, j]) > threshold:
                    redundant_pairs.append({
                        'factor1': corr_matrix.columns[i],
                        'factor2': corr_matrix.columns[j],
                        'correlation': corr_matrix.iloc[i, j]
                    })
        
        redundant_df = pd.DataFrame(redundant_pairs)
        
        if len(redundant_df) > 0:
            print(f"\n发现 {len(redundant_df)} 对高相关因子：")
            print(redundant_df.head(10))
            redundant_df.to_csv(f"{self.output_dir}/redundant_factors.csv", 
                              index=False, encoding='utf-8-sig')
        else:
            print("\n未发现高相关因子对")
        
        return redundant_df
    
    def select_factors(self, 
                      ic_threshold=0.02, 
                      icir_threshold=0.5,
                      corr_threshold=0.7,
                      return_col='return_20d'):
        """
        综合筛选有效因子
        
        Parameters:
        -----------
        ic_threshold : float
            IC绝对值阈值
        icir_threshold : float
            ICIR阈值
        corr_threshold : float
            相关性阈值
        return_col : str
            收益率列名
        
        Returns:
        --------
        list
            筛选后的因子列表
        """
        print("\n" + "="*50)
        print("开始因子筛选...")
        print("="*50 + "\n")
        
        # 1. IC/ICIR筛选
        ic_results = self.analyze_all_factors_ic(return_col)
        
        # 筛选IC和ICIR满足条件的因子
        valid_factors = ic_results[
            (ic_results['ic_abs_mean'] >= ic_threshold) & 
            (ic_results['icir'].abs() >= icir_threshold)
        ]['factor'].tolist()
        
        print(f"IC/ICIR筛选后保留 {len(valid_factors)} 个因子")
        
        # 2. 相关性去冗余
        if len(valid_factors) > 1:
            # 计算有效因子之间的相关性
            factor_data = self.factors_df[valid_factors].copy()
            corr_matrix = factor_data.corr(method='spearman')
            
            # 贪心算法去冗余：保留ICIR高的因子
            final_factors = []
            ic_dict = dict(zip(ic_results['factor'], ic_results['icir'].abs()))
            
            # 按ICIR降序排序
            sorted_factors = sorted(valid_factors, 
                                  key=lambda x: ic_dict.get(x, 0), 
                                  reverse=True)
            
            for factor in sorted_factors:
                # 检查与已选因子的相关性
                is_redundant = False
                for selected_factor in final_factors:
                    if abs(corr_matrix.loc[factor, selected_factor]) > corr_threshold:
                        is_redundant = True
                        break
                
                if not is_redundant:
                    final_factors.append(factor)
            
            print(f"去冗余后保留 {len(final_factors)} 个因子")
        else:
            final_factors = valid_factors
        
        print("\n" + "="*50)
        print("因子筛选完成！")
        print(f"最终保留 {len(final_factors)} 个因子：")
        print(final_factors)
        print("="*50 + "\n")
        
        # 保存筛选结果
        pd.DataFrame({'factor': final_factors}).to_csv(
            f"{self.output_dir}/selected_factors.csv", 
            index=False, 
            encoding='utf-8-sig'
        )
        
        return final_factors
    
    def plot_ic_time_series(self, factor_name, return_col='return_20d', method='spearman'):
        """
        绘制IC时间序列图
        
        Parameters:
        -----------
        factor_name : str
            因子名称
        return_col : str
            收益率列名
        method : str
            相关系数方法
        """
        ic_df = self.calculate_ic(factor_name, return_col, method)
        
        if len(ic_df) == 0:
            print(f"因子 {factor_name} 没有有效的IC数据")
            return
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
        
        # IC时间序列
        ax1.plot(ic_df['日期'], ic_df['IC'])
        ax1.axhline(y=0, color='r', linestyle='--', alpha=0.5)
        ax1.axhline(y=ic_df['IC'].mean(), color='g', linestyle='--', alpha=0.5, 
                   label=f'Mean IC: {ic_df["IC"].mean():.4f}')
        ax1.set_title(f'{factor_name} - IC时间序列')
        ax1.set_xlabel('日期')
        ax1.set_ylabel('IC')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # IC分布直方图
        ax2.hist(ic_df['IC'], bins=30, edgecolor='black', alpha=0.7)
        ax2.axvline(x=0, color='r', linestyle='--', alpha=0.5)
        ax2.axvline(x=ic_df['IC'].mean(), color='g', linestyle='--', alpha=0.5,
                   label=f'Mean: {ic_df["IC"].mean():.4f}')
        ax2.set_title(f'{factor_name} - IC分布')
        ax2.set_xlabel('IC')
        ax2.set_ylabel('频数')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/{factor_name}_ic_analysis.png", dpi=100, bbox_inches='tight')
        plt.close()
        
        print(f"已保存 {factor_name} 的IC分析图")
    
    def plot_correlation_heatmap(self, factors=None):
        """
        绘制因子相关性热力图
        
        Parameters:
        -----------
        factors : list, optional
            指定要绘制的因子列表，默认为所有因子
        """
        if factors is None:
            factors = self.factor_cols[:20]  # 限制数量以保证可读性
        
        # 计算相关性
        factor_data = self.factors_df[factors].copy()
        corr_matrix = factor_data.corr(method='spearman')
        
        # 绘图
        plt.figure(figsize=(12, 10))
        sns.heatmap(corr_matrix, annot=False, cmap='coolwarm', center=0,
                   square=True, linewidths=0.5, cbar_kws={"shrink": 0.8})
        plt.title('因子相关性热力图', fontsize=14)
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/correlation_heatmap.png", dpi=100, bbox_inches='tight')
        plt.close()
        
        print("已保存因子相关性热力图")


if __name__ == '__main__':
    # 测试因子分析器
    from data_loader import DataLoader
    from factor_constructor import FactorConstructor
    from factor_processor import FactorProcessor
    
    loader = DataLoader('2018-01-01', '2019-12-31')
    data = loader.prepare_data()
    
    constructor = FactorConstructor(
        daily_data=data['daily'],
        financial_data=data['financial'],
        industry_data=data['industry']
    )
    
    factors = constructor.build_all_factors()
    
    processor = FactorProcessor(factors, data['industry'])
    factors = processor.fill_missing_values(method='zero')
    processed_factors = processor.process_factors(
        winsorize_method='mad',
        standardize_method='zscore',
        industry_neutral=False
    )
    
    analyzer = FactorAnalyzer(processed_factors)
    
    # IC分析
    ic_results = analyzer.analyze_all_factors_ic()
    
    # 因子筛选
    selected_factors = analyzer.select_factors()
    
    # 绘制相关性热力图
    analyzer.plot_correlation_heatmap(selected_factors)
