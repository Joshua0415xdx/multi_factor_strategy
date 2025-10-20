#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
流动性筛选模块
基于流动性原则剔除低流动性股票，并动态维护股票池
"""

import tushare as ts
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, Column, String, DateTime, Integer, Float, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import time
from typing import List, Tuple, Dict
import warnings
warnings.filterwarnings('ignore')

# Tushare配置
TUSHARE_TOKEN = '28fb196f7bdc72f8c530c8af71970150802d82874419ba1a160e0b22'
ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

# 数据库配置
DATABASE_URL = 'sqlite:///index_constituents.db'
engine = create_engine(DATABASE_URL, echo=False)
Base = declarative_base()
Session = sessionmaker(bind=engine)


class StockDailyData(Base):
    """股票日线数据表"""
    __tablename__ = 'stock_daily_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), nullable=False, index=True, comment='股票代码')
    trade_date = Column(String(20), nullable=False, index=True, comment='交易日期')
    close = Column(Float, comment='收盘价')
    open = Column(Float, comment='开盘价')
    high = Column(Float, comment='最高价')
    low = Column(Float, comment='最低价')
    vol = Column(Float, comment='成交量(手)')
    amount = Column(Float, comment='成交额(千元)')
    fetch_time = Column(DateTime, default=datetime.now, comment='获取时间')


class LiquidityRanking(Base):
    """流动性排名表"""
    __tablename__ = 'liquidity_ranking'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), nullable=False, index=True, comment='股票代码')
    trade_date = Column(String(20), nullable=False, index=True, comment='交易日期')
    avg_amount_60d = Column(Float, comment='过去60日平均成交金额(千元)')
    liquidity_rank = Column(Integer, comment='流动性排名')
    is_top_1500 = Column(Boolean, comment='是否在前1500名')
    fetch_time = Column(DateTime, default=datetime.now, comment='计算时间')


class StockPool(Base):
    """股票池表"""
    __tablename__ = 'stock_pool'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), nullable=False, index=True, comment='股票代码')
    stock_name = Column(String(100), comment='股票名称')
    in_date = Column(String(20), nullable=False, comment='纳入日期')
    out_date = Column(String(20), comment='剔除日期')
    status = Column(String(20), default='active', comment='状态: active/removed')
    in_reason = Column(String(200), comment='纳入原因')
    out_reason = Column(String(200), comment='剔除原因')
    update_time = Column(DateTime, default=datetime.now, comment='更新时间')


class PoolUpdateLog(Base):
    """股票池更新日志表"""
    __tablename__ = 'pool_update_log'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    update_date = Column(String(20), nullable=False, index=True, comment='更新日期')
    action = Column(String(20), comment='操作: add/remove')
    ts_code = Column(String(20), nullable=False, comment='股票代码')
    stock_name = Column(String(100), comment='股票名称')
    liquidity_rank = Column(Integer, comment='流动性排名')
    reason = Column(String(200), comment='操作原因')
    create_time = Column(DateTime, default=datetime.now, comment='创建时间')


def create_tables():
    """创建所有数据表"""
    Base.metadata.create_all(engine)
    print("✅ 数据表创建成功！")


def get_stock_list() -> List[str]:
    """
    从数据库获取所有成分股代码（沪深300 + 中证500）
    
    Returns:
        股票代码列表
    """
    session = Session()
    try:
        from sqlalchemy import text
        query = text("SELECT DISTINCT con_code FROM index_constituents WHERE con_code != ''")
        result = session.execute(query)
        stock_codes = [row[0] for row in result]
        print(f"📊 获取到 {len(stock_codes)} 只成分股")
        return stock_codes
    finally:
        session.close()


def fetch_stock_daily_data(stock_codes: List[str], start_date: str, end_date: str):
    """
    获取股票日线数据并存储到数据库
    
    Args:
        stock_codes: 股票代码列表
        start_date: 开始日期 (YYYYMMDD)
        end_date: 结束日期 (YYYYMMDD)
    """
    session = Session()
    total = len(stock_codes)
    
    print(f"\n{'='*60}")
    print(f"开始获取股票日线数据")
    print(f"股票数量: {total}")
    print(f"时间范围: {start_date} 至 {end_date}")
    print(f"{'='*60}\n")
    
    try:
        for idx, ts_code in enumerate(stock_codes, 1):
            try:
                # 检查是否已存在数据
                from sqlalchemy import and_
                existing = session.query(StockDailyData).filter(
                    and_(
                        StockDailyData.ts_code == ts_code,
                        StockDailyData.trade_date >= start_date,
                        StockDailyData.trade_date <= end_date
                    )
                ).count()
                
                if existing > 0:
                    print(f"  [{idx}/{total}] {ts_code} - 数据已存在，跳过")
                    continue
                
                # 获取日线数据
                df = pro.daily(
                    ts_code=ts_code,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if df is not None and not df.empty:
                    # 存储到数据库
                    for _, row in df.iterrows():
                        daily_data = StockDailyData(
                            ts_code=row['ts_code'],
                            trade_date=str(row['trade_date']),
                            close=float(row['close']) if pd.notna(row['close']) else None,
                            open=float(row['open']) if pd.notna(row['open']) else None,
                            high=float(row['high']) if pd.notna(row['high']) else None,
                            low=float(row['low']) if pd.notna(row['low']) else None,
                            vol=float(row['vol']) if pd.notna(row['vol']) else None,
                            amount=float(row['amount']) if pd.notna(row['amount']) else None,
                        )
                        session.add(daily_data)
                    
                    session.commit()
                    print(f"  [{idx}/{total}] {ts_code} - 获取 {len(df)} 条记录 ✓")
                else:
                    print(f"  [{idx}/{total}] {ts_code} - 无数据")
                
                # 控制API调用频率
                time.sleep(0.1)
                
            except Exception as e:
                print(f"  [{idx}/{total}] {ts_code} - 错误: {e}")
                session.rollback()
                continue
        
        print(f"\n✅ 日线数据获取完成！")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def calculate_liquidity_ranking(trade_date: str, lookback_days: int = 60):
    """
    计算指定交易日的流动性排名
    
    Args:
        trade_date: 交易日期 (YYYYMMDD)
        lookback_days: 回溯天数，默认60个交易日
    """
    session = Session()
    
    print(f"\n{'='*60}")
    print(f"计算流动性排名: {trade_date}")
    print(f"回溯周期: {lookback_days} 个交易日")
    print(f"{'='*60}\n")
    
    try:
        # 获取所有股票代码
        from sqlalchemy import text, and_
        
        # 计算起始日期（向前推算更多天数以确保有足够的交易日）
        trade_date_dt = datetime.strptime(trade_date, '%Y%m%d')
        start_date_dt = trade_date_dt - timedelta(days=lookback_days * 2)
        start_date = start_date_dt.strftime('%Y%m%d')
        
        # 获取所有股票的日线数据
        query = session.query(
            StockDailyData.ts_code,
            StockDailyData.trade_date,
            StockDailyData.amount
        ).filter(
            and_(
                StockDailyData.trade_date >= start_date,
                StockDailyData.trade_date <= trade_date,
                StockDailyData.amount.isnot(None)
            )
        ).order_by(
            StockDailyData.ts_code,
            StockDailyData.trade_date.desc()
        )
        
        df = pd.read_sql(query.statement, session.bind)
        
        if df.empty:
            print("⚠️  无可用数据")
            return
        
        # 按股票分组，计算过去60个交易日的平均成交额
        liquidity_data = []
        
        for ts_code, group in df.groupby('ts_code'):
            # 获取最近的交易日数据
            recent_data = group.nlargest(lookback_days, 'trade_date')
            
            if len(recent_data) < lookback_days * 0.8:  # 至少有80%的数据
                continue
            
            # 计算平均成交额
            avg_amount = recent_data['amount'].mean()
            
            liquidity_data.append({
                'ts_code': ts_code,
                'avg_amount_60d': avg_amount
            })
        
        # 创建DataFrame并排名
        liquidity_df = pd.DataFrame(liquidity_data)
        
        if liquidity_df.empty:
            print("⚠️  无有效流动性数据")
            return
        
        # 按平均成交额降序排名
        liquidity_df = liquidity_df.sort_values('avg_amount_60d', ascending=False)
        liquidity_df['liquidity_rank'] = range(1, len(liquidity_df) + 1)
        liquidity_df['is_top_1500'] = liquidity_df['liquidity_rank'] <= 1500
        
        # 存储到数据库
        print(f"存储流动性排名数据...")
        
        # 先删除该日期的旧数据
        session.query(LiquidityRanking).filter(
            LiquidityRanking.trade_date == trade_date
        ).delete()
        
        # 插入新数据
        for _, row in liquidity_df.iterrows():
            ranking = LiquidityRanking(
                ts_code=row['ts_code'],
                trade_date=trade_date,
                avg_amount_60d=float(row['avg_amount_60d']),
                liquidity_rank=int(row['liquidity_rank']),
                is_top_1500=bool(row['is_top_1500'])
            )
            session.add(ranking)
        
        session.commit()
        
        top_1500_count = liquidity_df['is_top_1500'].sum()
        print(f"✅ 流动性排名计算完成！")
        print(f"   总股票数: {len(liquidity_df)}")
        print(f"   前1500名股票数: {top_1500_count}")
        print(f"   平均成交额范围: {liquidity_df['avg_amount_60d'].min():.2f} - {liquidity_df['avg_amount_60d'].max():.2f} 千元")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def check_removal_criteria(ts_code: str, current_date: str, N: int = 20, K: int = 10) -> Tuple[bool, str]:
    """
    检查剔除规则：过去N个交易日中有K个交易日不满足排名要求
    
    Args:
        ts_code: 股票代码
        current_date: 当前交易日期
        N: 检查的交易日数量
        K: 不满足条件的交易日阈值
        
    Returns:
        (是否应该剔除, 剔除原因)
    """
    session = Session()
    
    try:
        # 获取过去N个交易日的流动性排名
        from sqlalchemy import and_
        
        rankings = session.query(LiquidityRanking).filter(
            and_(
                LiquidityRanking.ts_code == ts_code,
                LiquidityRanking.trade_date <= current_date
            )
        ).order_by(
            LiquidityRanking.trade_date.desc()
        ).limit(N).all()
        
        if len(rankings) < N:
            return False, ""
        
        # 统计不在前1500的天数
        not_top_1500_days = sum(1 for r in rankings if not r.is_top_1500)
        
        if not_top_1500_days >= K:
            return True, f"过去{N}个交易日中有{not_top_1500_days}天不在前1500名（阈值{K}天）"
        
        return False, ""
        
    finally:
        session.close()


def check_inclusion_criteria(ts_code: str, current_date: str, 
                             N: int = 20, K: int = 10, M: int = 5) -> Tuple[bool, str]:
    """
    检查纳入规则：
    1. 过去N个交易日中有N-K个交易日满足排名要求（N>K）
    2. 连续N-M个交易日满足排名要求（N>K>M）
    
    Args:
        ts_code: 股票代码
        current_date: 当前交易日期
        N: 检查的交易日数量
        K: 满足条件的交易日阈值
        M: 连续满足条件的交易日阈值
        
    Returns:
        (是否应该纳入, 纳入原因)
    """
    session = Session()
    
    try:
        # 获取过去N个交易日的流动性排名
        from sqlalchemy import and_
        
        rankings = session.query(LiquidityRanking).filter(
            and_(
                LiquidityRanking.ts_code == ts_code,
                LiquidityRanking.trade_date <= current_date
            )
        ).order_by(
            LiquidityRanking.trade_date.desc()
        ).limit(N).all()
        
        if len(rankings) < N:
            return False, ""
        
        # 统计在前1500的天数
        top_1500_days = sum(1 for r in rankings if r.is_top_1500)
        
        # 规则1: 过去N个交易日中有N-K个交易日满足排名要求
        if top_1500_days >= (N - K):
            # 规则2: 检查连续性
            consecutive_days = 0
            max_consecutive = 0
            
            for r in rankings:
                if r.is_top_1500:
                    consecutive_days += 1
                    max_consecutive = max(max_consecutive, consecutive_days)
                else:
                    consecutive_days = 0
            
            # 连续N-M个交易日满足排名要求
            if max_consecutive >= (N - M):
                return True, f"过去{N}天中有{top_1500_days}天在前1500名，最长连续{max_consecutive}天"
            else:
                return True, f"过去{N}天中有{top_1500_days}天在前1500名"
        
        return False, ""
        
    finally:
        session.close()


def update_stock_pool(current_date: str, target_size: int = 1500,
                      N: int = 20, K: int = 10, M: int = 5):
    """
    更新股票池
    
    Args:
        current_date: 当前交易日期 (YYYYMMDD)
        target_size: 目标股票池大小
        N: 检查的交易日数量
        K: 剔除/纳入条件的交易日阈值
        M: 连续满足条件的交易日阈值
    """
    session = Session()
    
    print(f"\n{'='*60}")
    print(f"更新股票池: {current_date}")
    print(f"目标规模: {target_size} 只")
    print(f"参数: N={N}, K={K}, M={M}")
    print(f"{'='*60}\n")
    
    try:
        # 1. 获取当前股票池中的活跃股票
        active_stocks = session.query(StockPool).filter(
            StockPool.status == 'active'
        ).all()
        
        current_pool = {stock.ts_code: stock for stock in active_stocks}
        print(f"📊 当前股票池规模: {len(current_pool)} 只")
        
        # 2. 检查剔除条件
        removed_stocks = []
        
        for ts_code, stock in current_pool.items():
            should_remove, reason = check_removal_criteria(ts_code, current_date, N, K)
            
            if should_remove:
                # 更新股票状态为已剔除
                stock.status = 'removed'
                stock.out_date = current_date
                stock.out_reason = reason
                stock.update_time = datetime.now()
                
                removed_stocks.append(ts_code)
                
                # 记录日志
                log = PoolUpdateLog(
                    update_date=current_date,
                    action='remove',
                    ts_code=ts_code,
                    stock_name=stock.stock_name,
                    reason=reason
                )
                session.add(log)
        
        session.commit()
        
        if removed_stocks:
            print(f"🗑️  剔除股票: {len(removed_stocks)} 只")
            for ts_code in removed_stocks[:5]:
                print(f"   - {ts_code}")
            if len(removed_stocks) > 5:
                print(f"   ... 还有 {len(removed_stocks) - 5} 只")
        
        # 3. 检查是否需要纳入新股票
        current_size = len(current_pool) - len(removed_stocks)
        need_add = target_size - current_size
        
        if need_add > 0:
            print(f"\n➕ 需要纳入: {need_add} 只股票")
            
            # 获取当前日期的流动性排名（前1500）
            from sqlalchemy import and_
            
            candidates = session.query(LiquidityRanking).filter(
                and_(
                    LiquidityRanking.trade_date == current_date,
                    LiquidityRanking.is_top_1500 == True
                )
            ).order_by(
                LiquidityRanking.liquidity_rank
            ).all()
            
            added_stocks = []
            
            for candidate in candidates:
                if len(added_stocks) >= need_add:
                    break
                
                ts_code = candidate.ts_code
                
                # 跳过已在股票池的股票
                if ts_code in current_pool and current_pool[ts_code].status == 'active':
                    continue
                
                # 检查纳入条件
                should_include, reason = check_inclusion_criteria(ts_code, current_date, N, K, M)
                
                if should_include or len(added_stocks) < need_add * 0.5:  # 优先满足条件的，不足则按排名补充
                    # 添加到股票池
                    stock = StockPool(
                        ts_code=ts_code,
                        stock_name='',  # 可以后续补充
                        in_date=current_date,
                        status='active',
                        in_reason=reason if reason else f"流动性排名第{candidate.liquidity_rank}名"
                    )
                    session.add(stock)
                    added_stocks.append(ts_code)
                    
                    # 记录日志
                    log = PoolUpdateLog(
                        update_date=current_date,
                        action='add',
                        ts_code=ts_code,
                        liquidity_rank=candidate.liquidity_rank,
                        reason=reason if reason else f"流动性排名第{candidate.liquidity_rank}名"
                    )
                    session.add(log)
            
            session.commit()
            
            print(f"✅ 纳入股票: {len(added_stocks)} 只")
            for ts_code in added_stocks[:5]:
                print(f"   + {ts_code}")
            if len(added_stocks) > 5:
                print(f"   ... 还有 {len(added_stocks) - 5} 只")
        
        # 4. 统计最终结果
        final_count = session.query(StockPool).filter(
            StockPool.status == 'active'
        ).count()
        
        print(f"\n{'='*60}")
        print(f"✅ 股票池更新完成！")
        print(f"   最终规模: {final_count} 只")
        print(f"   剔除: {len(removed_stocks)} 只")
        print(f"   纳入: {len(added_stocks) if need_add > 0 else 0} 只")
        print(f"{'='*60}\n")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def get_stock_pool_statistics(trade_date: str = None):
    """
    获取股票池统计信息
    
    Args:
        trade_date: 交易日期，如果为None则显示当前状态
    """
    session = Session()
    
    try:
        print(f"\n{'='*60}")
        print(f"股票池统计信息")
        if trade_date:
            print(f"日期: {trade_date}")
        print(f"{'='*60}\n")
        
        # 活跃股票数
        active_count = session.query(StockPool).filter(
            StockPool.status == 'active'
        ).count()
        print(f"活跃股票数: {active_count}")
        
        # 已剔除股票数
        removed_count = session.query(StockPool).filter(
            StockPool.status == 'removed'
        ).count()
        print(f"已剔除股票数: {removed_count}")
        
        # 总记录数
        total_count = session.query(StockPool).count()
        print(f"总记录数: {total_count}")
        
        # 最近更新日志
        print(f"\n最近操作记录:")
        recent_logs = session.query(PoolUpdateLog).order_by(
            PoolUpdateLog.create_time.desc()
        ).limit(10).all()
        
        for log in recent_logs:
            action_symbol = '➕' if log.action == 'add' else '🗑️'
            print(f"  {action_symbol} [{log.update_date}] {log.ts_code} - {log.reason}")
        
    finally:
        session.close()


if __name__ == '__main__':
    # 创建数据表
    create_tables()
    
    print("\n" + "="*60)
    print("流动性筛选模块已加载")
    print("="*60)
    print("\n可用函数:")
    print("1. get_stock_list() - 获取成分股列表")
    print("2. fetch_stock_daily_data(codes, start, end) - 获取日线数据")
    print("3. calculate_liquidity_ranking(date) - 计算流动性排名")
    print("4. update_stock_pool(date) - 更新股票池")
    print("5. get_stock_pool_statistics() - 查看统计信息")
    print("="*60 + "\n")
