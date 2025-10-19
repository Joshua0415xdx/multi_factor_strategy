# -*- coding: utf-8 -*-
"""
数据获取模块 - 从公开数据源获取沪深300成分股数据
"""

import pandas as pd
import numpy as np
import akshare as ak
import warnings
from datetime import datetime, timedelta
from tqdm import tqdm
import os
import pickle

warnings.filterwarnings('ignore')


class DataLoader:
    """数据加载器 - 获取沪深300成分股的行情和财务数据"""
    
    def __init__(self, start_date, end_date, data_dir='./data'):
        """
        初始化数据加载器
        
        Parameters:
        -----------
        start_date : str
            开始日期，格式：'YYYY-MM-DD'
        end_date : str
            结束日期，格式：'YYYY-MM-DD'
        data_dir : str
            数据存储目录
        """
        self.start_date = start_date
        self.end_date = end_date
        self.data_dir = data_dir
        
        # 确保数据目录存在
        os.makedirs(data_dir, exist_ok=True)
        
        print(f"数据加载器初始化完成：{start_date} 至 {end_date}")
    
    def get_hs300_stocks(self):
        """获取沪深300成分股列表"""
        cache_file = os.path.join(self.data_dir, 'hs300_stocks.pkl')
        
        try:
            # 尝试从缓存加载
            if os.path.exists(cache_file):
                with open(cache_file, 'rb') as f:
                    stocks_df = pickle.load(f)
                print(f"从缓存加载沪深300成分股，共 {len(stocks_df)} 只")
                return stocks_df
            
            # 从akshare获取沪深300成分股
            print("正在获取沪深300成分股列表...")
            stocks_df = ak.index_stock_cons(symbol="000300")
            
            # 保存到缓存
            with open(cache_file, 'wb') as f:
                pickle.dump(stocks_df, f)
            
            print(f"成功获取沪深300成分股，共 {len(stocks_df)} 只")
            return stocks_df
            
        except Exception as e:
            print(f"获取沪深300成分股失败: {e}")
            # 如果失败，返回一个示例列表
            print("使用备用方案：返回部分示例股票")
            return pd.DataFrame({
                '品种代码': ['600000', '600036', '600519', '601318', '000001'],
                '品种名称': ['浦发银行', '招商银行', '贵州茅台', '中国平安', '平安银行']
            })
    
    def get_stock_daily_data(self, stock_code, adjust='qfq'):
        """
        获取单只股票的日线行情数据
        
        Parameters:
        -----------
        stock_code : str
            股票代码（不含市场后缀）
        adjust : str
            复权类型：'qfq'前复权, 'hfq'后复权, ''不复权
        
        Returns:
        --------
        pd.DataFrame
            股票日线数据
        """
        try:
            # 判断股票所属市场
            if stock_code.startswith('6'):
                symbol = f"sh{stock_code}"
            else:
                symbol = f"sz{stock_code}"
            
            # 获取日线数据
            df = ak.stock_zh_a_hist(
                symbol=stock_code,
                period="daily",
                start_date=self.start_date.replace('-', ''),
                end_date=self.end_date.replace('-', ''),
                adjust=adjust
            )
            
            if df is not None and len(df) > 0:
                df['股票代码'] = stock_code
                df['日期'] = pd.to_datetime(df['日期'])
                df = df.rename(columns={
                    '开盘': 'open',
                    '收盘': 'close',
                    '最高': 'high',
                    '最低': 'low',
                    '成交量': 'volume',
                    '成交额': 'amount',
                    '换手率': 'turnover'
                })
                return df
            else:
                return None
                
        except Exception as e:
            # print(f"获取股票 {stock_code} 数据失败: {e}")
            return None
    
    def get_all_stocks_data(self, force_update=False):
        """
        获取所有沪深300成分股的行情数据
        
        Parameters:
        -----------
        force_update : bool
            是否强制更新数据（即使缓存存在）
        
        Returns:
        --------
        pd.DataFrame
            所有股票的日线数据
        """
        cache_file = os.path.join(self.data_dir, 'hs300_daily_data.pkl')
        
        # 如果缓存存在且不强制更新，直接加载
        if os.path.exists(cache_file) and not force_update:
            print("从缓存加载行情数据...")
            with open(cache_file, 'rb') as f:
                data = pickle.load(f)
            print(f"成功加载 {len(data)} 条行情数据")
            return data
        
        # 获取股票列表
        stocks_df = self.get_hs300_stocks()
        stock_codes = stocks_df['品种代码'].tolist()
        
        # 获取每只股票的数据
        all_data = []
        print(f"正在获取 {len(stock_codes)} 只股票的行情数据...")
        
        for stock_code in tqdm(stock_codes, desc="获取行情数据"):
            df = self.get_stock_daily_data(stock_code)
            if df is not None:
                all_data.append(df)
        
        # 合并所有数据
        if all_data:
            data = pd.concat(all_data, ignore_index=True)
            data = data.sort_values(['股票代码', '日期']).reset_index(drop=True)
            
            # 保存到缓存
            with open(cache_file, 'wb') as f:
                pickle.dump(data, f)
            
            print(f"成功获取 {len(data)} 条行情数据，已保存到缓存")
            return data
        else:
            print("未能获取任何行情数据")
            return pd.DataFrame()
    
    def get_financial_data(self, stock_code):
        """
        获取单只股票的财务数据
        
        Parameters:
        -----------
        stock_code : str
            股票代码
        
        Returns:
        --------
        pd.DataFrame
            财务数据
        """
        try:
            # 获取财务指标数据
            df = ak.stock_financial_analysis_indicator(symbol=stock_code)
            
            if df is not None and len(df) > 0:
                df['股票代码'] = stock_code
                df['日期'] = pd.to_datetime(df['日期'])
                return df
            else:
                return None
                
        except Exception as e:
            # print(f"获取股票 {stock_code} 财务数据失败: {e}")
            return None
    
    def get_all_financial_data(self, force_update=False):
        """
        获取所有沪深300成分股的财务数据
        
        Parameters:
        -----------
        force_update : bool
            是否强制更新数据
        
        Returns:
        --------
        pd.DataFrame
            所有股票的财务数据
        """
        cache_file = os.path.join(self.data_dir, 'hs300_financial_data.pkl')
        
        # 如果缓存存在且不强制更新，直接加载
        if os.path.exists(cache_file) and not force_update:
            print("从缓存加载财务数据...")
            with open(cache_file, 'rb') as f:
                data = pickle.load(f)
            print(f"成功加载 {len(data)} 条财务数据")
            return data
        
        # 获取股票列表
        stocks_df = self.get_hs300_stocks()
        stock_codes = stocks_df['品种代码'].tolist()
        
        # 获取每只股票的财务数据
        all_data = []
        print(f"正在获取 {len(stock_codes)} 只股票的财务数据...")
        
        for stock_code in tqdm(stock_codes, desc="获取财务数据"):
            df = self.get_financial_data(stock_code)
            if df is not None:
                all_data.append(df)
        
        # 合并所有数据
        if all_data:
            data = pd.concat(all_data, ignore_index=True)
            data = data.sort_values(['股票代码', '日期']).reset_index(drop=True)
            
            # 保存到缓存
            with open(cache_file, 'wb') as f:
                pickle.dump(data, f)
            
            print(f"成功获取 {len(data)} 条财务数据，已保存到缓存")
            return data
        else:
            print("未能获取任何财务数据")
            return pd.DataFrame()
    
    def get_industry_data(self):
        """获取股票行业分类数据"""
        cache_file = os.path.join(self.data_dir, 'industry_data.pkl')
        
        try:
            # 尝试从缓存加载
            if os.path.exists(cache_file):
                with open(cache_file, 'rb') as f:
                    industry_df = pickle.load(f)
                print(f"从缓存加载行业数据")
                return industry_df
            
            # 获取股票列表
            stocks_df = self.get_hs300_stocks()
            stock_codes = stocks_df['品种代码'].tolist()
            
            # 获取行业分类
            print("正在获取行业分类数据...")
            industry_list = []
            
            for stock_code in tqdm(stock_codes[:50], desc="获取行业分类"):  # 限制数量以加快速度
                try:
                    # 获取股票基本信息（包含行业）
                    df = ak.stock_individual_info_em(symbol=stock_code)
                    if df is not None and len(df) > 0:
                        industry_info = df[df['item'] == '行业']
                        if len(industry_info) > 0:
                            industry_list.append({
                                '股票代码': stock_code,
                                '行业': industry_info['value'].values[0]
                            })
                except:
                    pass
            
            industry_df = pd.DataFrame(industry_list)
            
            # 保存到缓存
            with open(cache_file, 'wb') as f:
                pickle.dump(industry_df, f)
            
            print(f"成功获取 {len(industry_df)} 只股票的行业分类")
            return industry_df
            
        except Exception as e:
            print(f"获取行业数据失败: {e}")
            # 返回空DataFrame
            return pd.DataFrame(columns=['股票代码', '行业'])
    
    def prepare_data(self):
        """
        准备完整的数据集
        
        Returns:
        --------
        dict
            包含所有数据的字典
        """
        print("\n" + "="*50)
        print("开始准备数据...")
        print("="*50 + "\n")
        
        # 获取各类数据
        daily_data = self.get_all_stocks_data()
        financial_data = self.get_all_financial_data()
        industry_data = self.get_industry_data()
        
        data_dict = {
            'daily': daily_data,
            'financial': financial_data,
            'industry': industry_data
        }
        
        print("\n" + "="*50)
        print("数据准备完成！")
        print(f"行情数据: {len(daily_data)} 条")
        print(f"财务数据: {len(financial_data)} 条")
        print(f"行业数据: {len(industry_data)} 条")
        print("="*50 + "\n")
        
        return data_dict


if __name__ == '__main__':
    # 测试数据加载器
    loader = DataLoader(
        start_date='2018-01-01',
        end_date='2023-12-31'
    )
    
    data = loader.prepare_data()
    print("\n数据样例：")
    print(data['daily'].head())
