# -*- coding: utf-8 -*-
"""
因子构建模块 - 构建经典因子和自定义因子
"""

import pandas as pd
import numpy as np
from scipy import stats
import warnings

warnings.filterwarnings('ignore')


class FactorConstructor:
    """因子构造器 - 构建各类alpha因子"""
    
    def __init__(self, daily_data, financial_data, industry_data):
        """
        初始化因子构造器
        
        Parameters:
        -----------
        daily_data : pd.DataFrame
            日线行情数据
        financial_data : pd.DataFrame
            财务数据
        industry_data : pd.DataFrame
            行业分类数据
        """
        self.daily_data = daily_data.copy()
        self.financial_data = financial_data.copy() if len(financial_data) > 0 else pd.DataFrame()
        self.industry_data = industry_data.copy() if len(industry_data) > 0 else pd.DataFrame()
        
        # 确保日期格式正确
        self.daily_data['日期'] = pd.to_datetime(self.daily_data['日期'])
        if len(self.financial_data) > 0:
            self.financial_data['日期'] = pd.to_datetime(self.financial_data['日期'])
        
        print("因子构造器初始化完成")
    
    def calculate_return(self, df, period=1):
        """
        计算收益率
        
        Parameters:
        -----------
        df : pd.DataFrame
            包含价格数据的DataFrame
        period : int
            计算周期
        
        Returns:
        --------
        pd.Series
            收益率序列
        """
        return df['close'].pct_change(period)
    
    # ==================== 动量因子 ====================
    
    def momentum_factor(self, period=20):
        """
        动量因子：过去N个交易日的累计收益率
        
        Parameters:
        -----------
        period : int
            回溯周期（交易日）
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print(f"计算 {period} 日动量因子...")
        
        result = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            
            # 计算period天的累计收益率
            group[f'momentum_{period}'] = (
                group['close'] / group['close'].shift(period) - 1
            )
            
            result.append(group[['股票代码', '日期', f'momentum_{period}']])
        
        factor_df = pd.concat(result, ignore_index=True)
        return factor_df
    
    def reversal_factor(self, period=20):
        """
        反转因子：短期价格反转
        
        Parameters:
        -----------
        period : int
            回溯周期
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print(f"计算 {period} 日反转因子...")
        
        result = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            
            # 反转因子取负号（收益率的相反数）
            group[f'reversal_{period}'] = -(
                group['close'] / group['close'].shift(period) - 1
            )
            
            result.append(group[['股票代码', '日期', f'reversal_{period}']])
        
        factor_df = pd.concat(result, ignore_index=True)
        return factor_df
    
    # ==================== 波动率因子 ====================
    
    def volatility_factor(self, period=60):
        """
        波动率因子：滚动标准差
        
        Parameters:
        -----------
        period : int
            滚动窗口大小
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print(f"计算 {period} 日波动率因子...")
        
        result = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            
            # 计算日收益率
            returns = group['close'].pct_change()
            
            # 计算滚动标准差
            group[f'volatility_{period}'] = returns.rolling(window=period).std()
            
            result.append(group[['股票代码', '日期', f'volatility_{period}']])
        
        factor_df = pd.concat(result, ignore_index=True)
        return factor_df
    
    # ==================== 估值因子 ====================
    
    def value_factors(self):
        """
        估值因子：PE、PB的倒数等
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print("计算估值因子...")
        
        result = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            
            # 简化处理：使用总市值/成交额作为估值代理
            # 实际应用中应该使用真实的PE、PB数据
            group['market_cap'] = group['amount'] * 100  # 估算市值
            group['ep_factor'] = 1 / (group['market_cap'] / group['amount'] + 1)  # 盈利收益率代理
            group['bp_factor'] = group['amount'] / (group['market_cap'] + 1)  # 账面市值比代理
            
            result.append(group[['股票代码', '日期', 'ep_factor', 'bp_factor']])
        
        factor_df = pd.concat(result, ignore_index=True)
        return factor_df
    
    # ==================== 流动性因子 ====================
    
    def liquidity_factors(self):
        """
        流动性因子：换手率、成交额等
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print("计算流动性因子...")
        
        result = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            
            # 换手率因子（如果数据中有）
            if 'turnover' in group.columns:
                group['turnover_factor'] = group['turnover']
                # 平均换手率（20日）
                group['avg_turnover_20'] = group['turnover'].rolling(window=20).mean()
            else:
                group['turnover_factor'] = 0
                group['avg_turnover_20'] = 0
            
            # 成交额因子（对数化）
            group['amount_factor'] = np.log(group['amount'] + 1)
            
            # 平均成交额（20日）
            group['avg_amount_20'] = group['amount'].rolling(window=20).mean()
            group['avg_amount_factor'] = np.log(group['avg_amount_20'] + 1)
            
            result.append(group[['股票代码', '日期', 'turnover_factor', 
                                'avg_turnover_20', 'amount_factor', 'avg_amount_factor']])
        
        factor_df = pd.concat(result, ignore_index=True)
        return factor_df
    
    # ==================== 技术指标因子 ====================
    
    def ma_factors(self):
        """
        移动平均因子：价格相对于均线的位置
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print("计算移动平均因子...")
        
        result = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            
            # 计算不同周期的移动平均
            group['ma5'] = group['close'].rolling(window=5).mean()
            group['ma10'] = group['close'].rolling(window=10).mean()
            group['ma20'] = group['close'].rolling(window=20).mean()
            group['ma60'] = group['close'].rolling(window=60).mean()
            
            # 价格相对于均线的位置
            group['ma5_ratio'] = group['close'] / group['ma5'] - 1
            group['ma20_ratio'] = group['close'] / group['ma20'] - 1
            group['ma60_ratio'] = group['close'] / group['ma60'] - 1
            
            # 均线趋势（短期均线相对长期均线）
            group['ma_trend'] = group['ma5'] / group['ma20'] - 1
            
            result.append(group[['股票代码', '日期', 'ma5_ratio', 
                                'ma20_ratio', 'ma60_ratio', 'ma_trend']])
        
        factor_df = pd.concat(result, ignore_index=True)
        return factor_df
    
    def rsi_factor(self, period=14):
        """
        RSI相对强弱指标
        
        Parameters:
        -----------
        period : int
            计算周期
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print(f"计算 RSI_{period} 因子...")
        
        result = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            
            # 计算价格变化
            delta = group['close'].diff()
            
            # 分离上涨和下跌
            gain = delta.where(delta > 0, 0)
            loss = -delta.where(delta < 0, 0)
            
            # 计算平均涨跌幅
            avg_gain = gain.rolling(window=period).mean()
            avg_loss = loss.rolling(window=period).mean()
            
            # 计算RS和RSI
            rs = avg_gain / (avg_loss + 1e-10)
            group[f'rsi_{period}'] = 100 - (100 / (1 + rs))
            
            result.append(group[['股票代码', '日期', f'rsi_{period}']])
        
        factor_df = pd.concat(result, ignore_index=True)
        return factor_df
    
    # ==================== 自定义因子 ====================
    
    def rolling_volatility_factor(self, period=60):
        """
        滚动波动率因子：近N日收益率标准差
        （与波动率因子相同，但作为独立的自定义因子）
        """
        return self.volatility_factor(period)
    
    def industry_relative_factor(self):
        """
        行业相对因子：个股表现相对行业平均的偏离
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print("计算行业相对因子...")
        
        if len(self.industry_data) == 0:
            print("警告：缺少行业数据，无法计算行业相对因子")
            return pd.DataFrame(columns=['股票代码', '日期', 'industry_relative_return'])
        
        # 合并行业信息
        data = self.daily_data.merge(self.industry_data, on='股票代码', how='left')
        
        result = []
        for date, date_group in data.groupby('日期'):
            # 计算20日收益率
            temp_list = []
            for stock_code, stock_group in date_group.groupby('股票代码'):
                stock_data = data[data['股票代码'] == stock_code].sort_values('日期')
                stock_data = stock_data[stock_data['日期'] <= date]
                if len(stock_data) >= 20:
                    ret_20 = stock_data['close'].iloc[-1] / stock_data['close'].iloc[-20] - 1
                    temp_list.append({
                        '股票代码': stock_code,
                        '日期': date,
                        '行业': stock_data['行业'].iloc[-1],
                        'return_20': ret_20
                    })
            
            if temp_list:
                temp_df = pd.DataFrame(temp_list)
                
                # 计算行业平均收益
                industry_avg = temp_df.groupby('行业')['return_20'].transform('mean')
                temp_df['industry_relative_return'] = temp_df['return_20'] - industry_avg
                
                result.append(temp_df[['股票代码', '日期', 'industry_relative_return']])
        
        if result:
            factor_df = pd.concat(result, ignore_index=True)
            return factor_df
        else:
            return pd.DataFrame(columns=['股票代码', '日期', 'industry_relative_return'])
    
    def liquidity_tier_factor(self, period=20):
        """
        流动性分层因子：根据成交额对股票流动性分层打分
        
        Parameters:
        -----------
        period : int
            平均成交额计算周期
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print(f"计算流动性分层因子（{period}日）...")
        
        result = []
        
        # 计算每只股票的平均成交额
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            group['avg_amount'] = group['amount'].rolling(window=period).mean()
            result.append(group[['股票代码', '日期', 'avg_amount']])
        
        temp_df = pd.concat(result, ignore_index=True)
        
        # 按日期分层
        final_result = []
        for date, date_group in temp_df.groupby('日期'):
            # 将股票按流动性分为5层
            date_group['liquidity_tier'] = pd.qcut(
                date_group['avg_amount'], 
                q=5, 
                labels=False, 
                duplicates='drop'
            )
            final_result.append(date_group)
        
        factor_df = pd.concat(final_result, ignore_index=True)
        factor_df = factor_df[['股票代码', '日期', 'liquidity_tier']]
        
        return factor_df
    
    def price_volume_correlation(self, period=20):
        """
        量价相关性因子：价格和成交量的滚动相关系数
        
        Parameters:
        -----------
        period : int
            滚动窗口大小
        
        Returns:
        --------
        pd.DataFrame
            因子值
        """
        print(f"计算量价相关性因子（{period}日）...")
        
        result = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            
            # 计算滚动相关系数
            corr_list = []
            for i in range(len(group)):
                if i < period - 1:
                    corr_list.append(np.nan)
                else:
                    window_data = group.iloc[i-period+1:i+1]
                    corr = window_data['close'].corr(window_data['volume'])
                    corr_list.append(corr)
            
            group['price_volume_corr'] = corr_list
            result.append(group[['股票代码', '日期', 'price_volume_corr']])
        
        factor_df = pd.concat(result, ignore_index=True)
        return factor_df
    
    # ==================== 主函数：构建所有因子 ====================
    
    def build_all_factors(self):
        """
        构建所有因子
        
        Returns:
        --------
        pd.DataFrame
            包含所有因子的DataFrame
        """
        print("\n" + "="*50)
        print("开始构建所有因子...")
        print("="*50 + "\n")
        
        # 基础数据
        base_df = self.daily_data[['股票代码', '日期']].copy()
        
        # 构建各类因子
        factor_dfs = []
        
        # 1. 动量因子
        for period in [20, 60, 120, 250]:
            factor_dfs.append(self.momentum_factor(period))
        
        # 2. 反转因子
        factor_dfs.append(self.reversal_factor(20))
        
        # 3. 波动率因子
        factor_dfs.append(self.volatility_factor(60))
        
        # 4. 估值因子
        factor_dfs.append(self.value_factors())
        
        # 5. 流动性因子
        factor_dfs.append(self.liquidity_factors())
        
        # 6. 移动平均因子
        factor_dfs.append(self.ma_factors())
        
        # 7. RSI因子
        factor_dfs.append(self.rsi_factor(14))
        
        # 8. 自定义因子
        # factor_dfs.append(self.industry_relative_factor())  # 需要行业数据
        factor_dfs.append(self.liquidity_tier_factor(20))
        factor_dfs.append(self.price_volume_correlation(20))
        
        # 合并所有因子
        print("\n合并所有因子...")
        all_factors = base_df
        for factor_df in factor_dfs:
            all_factors = all_factors.merge(
                factor_df, 
                on=['股票代码', '日期'], 
                how='left'
            )
        
        # 添加收益率（用于后续因子分析）
        print("计算未来收益率...")
        returns = []
        for stock_code, group in self.daily_data.groupby('股票代码'):
            group = group.sort_values('日期').reset_index(drop=True)
            # 计算下期收益率（1日、5日、20日）
            group['return_1d'] = group['close'].pct_change(1).shift(-1)  # 未来1日收益
            group['return_5d'] = (group['close'].shift(-5) / group['close'] - 1)  # 未来5日收益
            group['return_20d'] = (group['close'].shift(-20) / group['close'] - 1)  # 未来20日收益
            returns.append(group[['股票代码', '日期', 'return_1d', 'return_5d', 'return_20d']])
        
        returns_df = pd.concat(returns, ignore_index=True)
        all_factors = all_factors.merge(returns_df, on=['股票代码', '日期'], how='left')
        
        print("\n" + "="*50)
        print(f"因子构建完成！共 {len(all_factors.columns) - 5} 个因子")
        print(f"数据维度: {all_factors.shape}")
        print("="*50 + "\n")
        
        return all_factors


if __name__ == '__main__':
    # 测试因子构造器
    from data_loader import DataLoader
    
    loader = DataLoader('2018-01-01', '2023-12-31')
    data = loader.prepare_data()
    
    constructor = FactorConstructor(
        daily_data=data['daily'],
        financial_data=data['financial'],
        industry_data=data['industry']
    )
    
    factors = constructor.build_all_factors()
    print("\n因子数据样例：")
    print(factors.head())
    print("\n因子列表：")
    print(factors.columns.tolist())
