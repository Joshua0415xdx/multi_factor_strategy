#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
获取沪深300和中证500成分股数据并存储到数据库
"""

import tushare as ts
import pandas as pd
from sqlalchemy import create_engine, Column, String, DateTime, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import time

# Tushare token
TUSHARE_TOKEN = '28fb196f7bdc72f8c530c8af71970150802d82874419ba1a160e0b22'

# 设置token
ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

# 数据库配置
DATABASE_URL = 'sqlite:///index_constituents.db'
engine = create_engine(DATABASE_URL, echo=True)
Base = declarative_base()
Session = sessionmaker(bind=engine)

# 定义数据表模型
class IndexConstituent(Base):
    """指数成分股表"""
    __tablename__ = 'index_constituents'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    index_code = Column(String(20), nullable=False, comment='指数代码')
    index_name = Column(String(50), nullable=False, comment='指数名称')
    con_code = Column(String(20), nullable=False, comment='成分股代码')
    con_name = Column(String(100), comment='成分股名称')
    in_date = Column(String(20), comment='纳入日期')
    out_date = Column(String(20), comment='剔除日期')
    is_new = Column(String(1), comment='是否最新')
    fetch_time = Column(DateTime, default=datetime.now, comment='数据获取时间')

def create_tables():
    """创建数据表"""
    Base.metadata.create_all(engine)
    print("数据表创建成功！")

def fetch_and_store_constituents(index_code, index_name, start_date, end_date):
    """
    获取并存储指数成分股数据
    
    Args:
        index_code: 指数代码
        index_name: 指数名称
        start_date: 开始日期 (YYYYMMDD)
        end_date: 结束日期 (YYYYMMDD)
    """
    print(f"\n{'='*60}")
    print(f"开始获取 {index_name} ({index_code}) 成分股数据")
    print(f"时间范围: {start_date} 至 {end_date}")
    print(f"{'='*60}\n")
    
    session = Session()
    
    try:
        # 获取指定时间范围内的成分股数据
        # 按年份分批获取，避免一次性获取过多数据
        years = ['2021', '2022', '2023']
        all_data = []
        
        for year in years:
            year_start = f"{year}0101"
            year_end = f"{year}1231"
            
            print(f"正在获取 {year} 年数据...")
            
            # 调用tushare接口获取成分股数据
            df = pro.index_weight(
                index_code=index_code,
                start_date=year_start,
                end_date=year_end
            )
            
            if df is not None and not df.empty:
                all_data.append(df)
                print(f"  - 获取到 {len(df)} 条记录")
            else:
                print(f"  - {year} 年无数据")
            
            # 避免频繁调用API
            time.sleep(0.5)
        
        if not all_data:
            print(f"未获取到 {index_name} 的数据")
            return
        
        # 合并所有数据
        df_all = pd.concat(all_data, ignore_index=True)
        print(f"\n总共获取到 {len(df_all)} 条记录")
        
        # 去重
        df_all = df_all.drop_duplicates()
        print(f"去重后剩余 {len(df_all)} 条记录")
        
        # 存储到数据库
        print(f"\n开始存储数据到数据库...")
        count = 0
        
        for _, row in df_all.iterrows():
            constituent = IndexConstituent(
                index_code=index_code,
                index_name=index_name,
                con_code=row.get('con_code', ''),
                con_name=row.get('con_name', ''),
                in_date=str(row.get('in_date', '')) if pd.notna(row.get('in_date')) else None,
                out_date=str(row.get('out_date', '')) if pd.notna(row.get('out_date')) else None,
                is_new=row.get('is_new', ''),
                fetch_time=datetime.now()
            )
            session.add(constituent)
            count += 1
            
            # 每100条提交一次
            if count % 100 == 0:
                session.commit()
                print(f"  已存储 {count} 条记录...")
        
        # 提交剩余数据
        session.commit()
        print(f"\n{index_name} 数据存储完成！共存储 {count} 条记录")
        
    except Exception as e:
        print(f"错误: {e}")
        session.rollback()
        raise
    finally:
        session.close()

def query_statistics():
    """查询并显示数据统计信息"""
    session = Session()
    
    try:
        print(f"\n{'='*60}")
        print("数据统计信息")
        print(f"{'='*60}\n")
        
        # 查询沪深300数据量
        hs300_count = session.query(IndexConstituent).filter(
            IndexConstituent.index_code == '399300.SZ'
        ).count()
        print(f"沪深300成分股记录数: {hs300_count}")
        
        # 查询中证500数据量
        zz500_count = session.query(IndexConstituent).filter(
            IndexConstituent.index_code == '000905.SH'
        ).count()
        print(f"中证500成分股记录数: {zz500_count}")
        
        # 总记录数
        total_count = session.query(IndexConstituent).count()
        print(f"总记录数: {total_count}")
        
        # 显示部分数据样例
        print(f"\n{'='*60}")
        print("数据样例 (前5条)")
        print(f"{'='*60}\n")
        
        sample_data = session.query(IndexConstituent).limit(5).all()
        for item in sample_data:
            print(f"指数: {item.index_name} ({item.index_code})")
            print(f"成分股: {item.con_name} ({item.con_code})")
            print(f"纳入日期: {item.in_date}, 剔除日期: {item.out_date}")
            print(f"获取时间: {item.fetch_time}")
            print("-" * 60)
        
    finally:
        session.close()

def main():
    """主函数"""
    print("\n" + "="*60)
    print("沪深300和中证500成分股数据获取程序")
    print("="*60)
    
    # 创建数据表
    create_tables()
    
    # 获取沪深300成分股 (代码: 399300.SZ)
    fetch_and_store_constituents(
        index_code='399300.SZ',
        index_name='沪深300',
        start_date='20210101',
        end_date='20231231'
    )
    
    # 获取中证500成分股 (代码: 000905.SH)
    fetch_and_store_constituents(
        index_code='000905.SH',
        index_name='中证500',
        start_date='20210101',
        end_date='20231231'
    )
    
    # 显示统计信息
    query_statistics()
    
    print("\n" + "="*60)
    print("所有数据获取和存储完成！")
    print(f"数据库文件: {DATABASE_URL}")
    print("="*60 + "\n")

if __name__ == '__main__':
    main()
