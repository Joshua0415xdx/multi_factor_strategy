# -*- coding: utf-8 -*-
"""
因子预处理模块 - 去极值、标准化、中性化
"""

import pandas as pd
import numpy as np
from scipy import stats
from sklearn.linear_model import LinearRegression
import warnings

warnings.filterwarnings('ignore')


class FactorProcessor:
    """因子预处理器 - 对因子进行去极值、标准化和中性化处理"""
    
    def __init__(self, factors_df, industry_data=None):
        """
        初始化因子预处理器
        
        Parameters:
        -----------
        factors_df : pd.DataFrame
            因子数据
        industry_data : pd.DataFrame, optional
            行业分类数据
        """
        self.factors_df = factors_df.copy()
        self.industry_data = industry_data
        
        # 识别因子列（排除股票代码、日期和收益率列）
        self.factor_cols = [col for col in self.factors_df.columns 
                           if col not in ['股票代码', '日期', 'return_1d', 'return_5d', 'return_20d']]
        
        print(f"因子预处理器初始化完成，共 {len(self.factor_cols)} 个因子")
    
    def winsorize_mad(self, series, n_mad=3):
        """
        使用MAD方法去极值
        
        Parameters:
        -----------
        series : pd.Series
            待处理的序列
        n_mad : float
            MAD倍数阈值
        
        Returns:
        --------
        pd.Series
            去极值后的序列
        """
        # 计算中位数
        median = series.median()
        
        # 计算MAD (Median Absolute Deviation)
        mad = np.abs(series - median).median()
        
        # 如果MAD为0，使用标准差方法
        if mad == 0:
            std = series.std()
            lower = median - n_mad * std
            upper = median + n_mad * std
        else:
            # 计算上下界
            lower = median - n_mad * mad
            upper = median + n_mad * mad
        
        # 缩尾处理
        return series.clip(lower, upper)
    
    def winsorize_percentile(self, series, lower_pct=0.025, upper_pct=0.975):
        """
        使用百分位数方法去极值
        
        Parameters:
        -----------
        series : pd.Series
            待处理的序列
        lower_pct : float
            下分位数
        upper_pct : float
            上分位数
        
        Returns:
        --------
        pd.Series
            去极值后的序列
        """
        lower = series.quantile(lower_pct)
        upper = series.quantile(upper_pct)
        return series.clip(lower, upper)
    
    def standardize_zscore(self, series):
        """
        Z-Score标准化
        
        Parameters:
        -----------
        series : pd.Series
            待处理的序列
        
        Returns:
        --------
        pd.Series
            标准化后的序列
        """
        mean = series.mean()
        std = series.std()
        
        if std == 0:
            return pd.Series(0, index=series.index)
        
        return (series - mean) / std
    
    def standardize_minmax(self, series):
        """
        Min-Max标准化
        
        Parameters:
        -----------
        series : pd.Series
            待处理的序列
        
        Returns:
        --------
        pd.Series
            标准化后的序列
        """
        min_val = series.min()
        max_val = series.max()
        
        if max_val == min_val:
            return pd.Series(0.5, index=series.index)
        
        return (series - min_val) / (max_val - min_val)
    
    def neutralize_industry(self, factor_values, industry_labels):
        """
        行业中性化
        
        Parameters:
        -----------
        factor_values : pd.Series
            因子值
        industry_labels : pd.Series
            行业标签
        
        Returns:
        --------
        pd.Series
            中性化后的因子值
        """
        # 创建DataFrame便于处理
        df = pd.DataFrame({
            'factor': factor_values,
            'industry': industry_labels
        })
        
        # 去除缺失值
        df = df.dropna()
        
        if len(df) == 0:
            return factor_values
        
        # 创建行业哑变量
        industry_dummies = pd.get_dummies(df['industry'], prefix='industry')
        
        # 如果只有一个行业或没有行业信息，直接返回
        if industry_dummies.shape[1] <= 1:
            return factor_values
        
        # 线性回归：因子值对行业哑变量回归
        X = industry_dummies.values
        y = df['factor'].values
        
        try:
            model = LinearRegression()
            model.fit(X, y)
            
            # 残差即为行业中性化后的因子值
            residuals = y - model.predict(X)
            
            # 创建结果Series
            result = pd.Series(np.nan, index=factor_values.index)
            result.loc[df.index] = residuals
            
            return result
        except:
            # 如果回归失败，返回原值
            return factor_values
    
    def neutralize_market_cap(self, factor_values, market_cap):
        """
        市值中性化
        
        Parameters:
        -----------
        factor_values : pd.Series
            因子值
        market_cap : pd.Series
            市值
        
        Returns:
        --------
        pd.Series
            中性化后的因子值
        """
        # 创建DataFrame
        df = pd.DataFrame({
            'factor': factor_values,
            'market_cap': market_cap
        })
        
        # 去除缺失值
        df = df.dropna()
        
        if len(df) < 2:
            return factor_values
        
        # 对市值取对数
        df['log_cap'] = np.log(df['market_cap'] + 1)
        
        # 线性回归：因子值对对数市值回归
        X = df[['log_cap']].values
        y = df['factor'].values
        
        try:
            model = LinearRegression()
            model.fit(X, y)
            
            # 残差即为市值中性化后的因子值
            residuals = y - model.predict(X)
            
            # 创建结果Series
            result = pd.Series(np.nan, index=factor_values.index)
            result.loc[df.index] = residuals
            
            return result
        except:
            return factor_values
    
    def process_factors(self, 
                       winsorize_method='mad',
                       standardize_method='zscore',
                       industry_neutral=False,
                       market_cap_neutral=False):
        """
        处理所有因子
        
        Parameters:
        -----------
        winsorize_method : str
            去极值方法：'mad' or 'percentile'
        standardize_method : str
            标准化方法：'zscore' or 'minmax'
        industry_neutral : bool
            是否进行行业中性化
        market_cap_neutral : bool
            是否进行市值中性化
        
        Returns:
        --------
        pd.DataFrame
            处理后的因子数据
        """
        print("\n" + "="*50)
        print("开始因子预处理...")
        print("="*50 + "\n")
        
        processed_df = self.factors_df.copy()
        
        # 按日期分组处理
        result_list = []
        
        for date, date_group in processed_df.groupby('日期'):
            date_group = date_group.copy()
            
            # 1. 去极值
            if winsorize_method == 'mad':
                for col in self.factor_cols:
                    if col in date_group.columns:
                        date_group[col] = self.winsorize_mad(date_group[col])
            elif winsorize_method == 'percentile':
                for col in self.factor_cols:
                    if col in date_group.columns:
                        date_group[col] = self.winsorize_percentile(date_group[col])
            
            # 2. 标准化
            if standardize_method == 'zscore':
                for col in self.factor_cols:
                    if col in date_group.columns:
                        date_group[col] = self.standardize_zscore(date_group[col])
            elif standardize_method == 'minmax':
                for col in self.factor_cols:
                    if col in date_group.columns:
                        date_group[col] = self.standardize_minmax(date_group[col])
            
            # 3. 行业中性化
            if industry_neutral and self.industry_data is not None:
                # 合并行业信息
                date_group = date_group.merge(
                    self.industry_data, 
                    on='股票代码', 
                    how='left'
                )
                
                for col in self.factor_cols:
                    if col in date_group.columns and '行业' in date_group.columns:
                        date_group[col] = self.neutralize_industry(
                            date_group[col], 
                            date_group['行业']
                        )
                
                # 删除行业列
                if '行业' in date_group.columns:
                    date_group = date_group.drop(columns=['行业'])
            
            # 4. 市值中性化（使用成交额作为市值代理）
            if market_cap_neutral:
                # 这里需要从原始数据获取市值信息
                # 简化处理：使用因子值本身（实际应用中应使用真实市值）
                pass
            
            result_list.append(date_group)
        
        processed_df = pd.concat(result_list, ignore_index=True)
        
        print(f"去极值方法: {winsorize_method}")
        print(f"标准化方法: {standardize_method}")
        print(f"行业中性化: {industry_neutral}")
        print(f"市值中性化: {market_cap_neutral}")
        print("\n" + "="*50)
        print("因子预处理完成！")
        print("="*50 + "\n")
        
        return processed_df
    
    def fill_missing_values(self, method='forward'):
        """
        填充因子缺失值
        
        Parameters:
        -----------
        method : str
            填充方法：'forward', 'backward', 'mean', 'median', 'zero'
        
        Returns:
        --------
        pd.DataFrame
            填充后的因子数据
        """
        print(f"使用 {method} 方法填充缺失值...")
        
        df = self.factors_df.copy()
        
        if method == 'forward':
            # 按股票分组，向前填充
            df = df.groupby('股票代码').fillna(method='ffill')
        elif method == 'backward':
            # 按股票分组，向后填充
            df = df.groupby('股票代码').fillna(method='bfill')
        elif method == 'mean':
            # 使用均值填充
            for col in self.factor_cols:
                if col in df.columns:
                    df[col] = df[col].fillna(df[col].mean())
        elif method == 'median':
            # 使用中位数填充
            for col in self.factor_cols:
                if col in df.columns:
                    df[col] = df[col].fillna(df[col].median())
        elif method == 'zero':
            # 使用0填充
            for col in self.factor_cols:
                if col in df.columns:
                    df[col] = df[col].fillna(0)
        
        self.factors_df = df
        return df
    
    def remove_outlier_factors(self, max_missing_rate=0.5):
        """
        移除缺失率过高的因子
        
        Parameters:
        -----------
        max_missing_rate : float
            最大缺失率阈值
        
        Returns:
        --------
        list
            保留的因子列表
        """
        print(f"移除缺失率高于 {max_missing_rate*100}% 的因子...")
        
        valid_factors = []
        
        for col in self.factor_cols:
            if col in self.factors_df.columns:
                missing_rate = self.factors_df[col].isna().sum() / len(self.factors_df)
                if missing_rate <= max_missing_rate:
                    valid_factors.append(col)
                else:
                    print(f"  移除因子 {col}，缺失率: {missing_rate*100:.2f}%")
        
        print(f"保留 {len(valid_factors)} 个因子")
        self.factor_cols = valid_factors
        
        return valid_factors


if __name__ == '__main__':
    # 测试因子预处理器
    from data_loader import DataLoader
    from factor_constructor import FactorConstructor
    
    loader = DataLoader('2018-01-01', '2019-12-31')
    data = loader.prepare_data()
    
    constructor = FactorConstructor(
        daily_data=data['daily'],
        financial_data=data['financial'],
        industry_data=data['industry']
    )
    
    factors = constructor.build_all_factors()
    
    processor = FactorProcessor(factors, data['industry'])
    
    # 填充缺失值
    factors = processor.fill_missing_values(method='zero')
    
    # 处理因子
    processed_factors = processor.process_factors(
        winsorize_method='mad',
        standardize_method='zscore',
        industry_neutral=True,
        market_cap_neutral=False
    )
    
    print("\n处理后的因子数据样例：")
    print(processed_factors.head())
