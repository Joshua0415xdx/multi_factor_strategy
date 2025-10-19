# -*- coding: utf-8 -*-
"""
组合优化模块 - 均值方差优化、风险平价、Black-Litterman模型
"""

import pandas as pd
import numpy as np
from scipy.optimize import minimize
import warnings

warnings.filterwarnings('ignore')


class PortfolioOptimizer:
    """组合优化器"""
    
    def __init__(self, factor_returns, factor_names=None):
        """
        初始化组合优化器
        
        Parameters:
        -----------
        factor_returns : pd.DataFrame or np.ndarray
            因子收益率矩阵（每列是一个因子的历史收益）
        factor_names : list, optional
            因子名称列表
        """
        if isinstance(factor_returns, pd.DataFrame):
            self.factor_returns = factor_returns.values
            self.factor_names = factor_returns.columns.tolist()
        else:
            self.factor_returns = factor_returns
            self.factor_names = factor_names or [f'Factor_{i}' for i in range(factor_returns.shape[1])]
        
        self.n_factors = self.factor_returns.shape[1]
        
        # 计算均值和协方差矩阵
        self.mean_returns = np.mean(self.factor_returns, axis=0)
        self.cov_matrix = np.cov(self.factor_returns, rowvar=False)
        
        print(f"组合优化器初始化完成")
        print(f"因子数量: {self.n_factors}")
        print(f"样本数量: {self.factor_returns.shape[0]}")
    
    def equal_weight(self):
        """
        等权重配置
        
        Returns:
        --------
        np.ndarray
            权重向量
        """
        weights = np.ones(self.n_factors) / self.n_factors
        return weights
    
    def ic_weight(self, ic_values):
        """
        IC加权
        
        Parameters:
        -----------
        ic_values : np.ndarray or list
            各因子的IC值
        
        Returns:
        --------
        np.ndarray
            权重向量
        """
        ic_values = np.array(ic_values)
        
        # 使用IC绝对值加权
        ic_abs = np.abs(ic_values)
        
        if ic_abs.sum() == 0:
            return self.equal_weight()
        
        weights = ic_abs / ic_abs.sum()
        return weights
    
    def icir_weight(self, ic_values, ic_std):
        """
        ICIR加权
        
        Parameters:
        -----------
        ic_values : np.ndarray or list
            各因子的IC均值
        ic_std : np.ndarray or list
            各因子的IC标准差
        
        Returns:
        --------
        np.ndarray
            权重向量
        """
        ic_values = np.array(ic_values)
        ic_std = np.array(ic_std)
        
        # 计算ICIR
        icir = np.abs(ic_values) / (ic_std + 1e-10)
        
        if icir.sum() == 0:
            return self.equal_weight()
        
        weights = icir / icir.sum()
        return weights
    
    def mean_variance_optimization(self, 
                                   target_return=None,
                                   weight_bounds=(0.0, 1.0),
                                   risk_free_rate=0.03):
        """
        均值-方差优化
        
        Parameters:
        -----------
        target_return : float, optional
            目标收益率，如果为None则最大化夏普比率
        weight_bounds : tuple
            权重边界
        risk_free_rate : float
            无风险利率
        
        Returns:
        --------
        np.ndarray
            最优权重向量
        """
        print("\n使用均值-方差优化...")
        
        # 目标函数：最小化组合方差（或负夏普比率）
        def portfolio_variance(weights):
            return weights.T @ self.cov_matrix @ weights
        
        def negative_sharpe(weights):
            portfolio_return = weights.T @ self.mean_returns
            portfolio_vol = np.sqrt(weights.T @ self.cov_matrix @ weights)
            return -(portfolio_return - risk_free_rate) / (portfolio_vol + 1e-10)
        
        # 约束条件
        constraints = [
            {'type': 'eq', 'fun': lambda w: np.sum(w) - 1}  # 权重和为1
        ]
        
        if target_return is not None:
            # 如果指定了目标收益率，添加收益约束
            constraints.append({
                'type': 'eq',
                'fun': lambda w: w.T @ self.mean_returns - target_return
            })
            objective = portfolio_variance
        else:
            # 否则最大化夏普比率
            objective = negative_sharpe
        
        # 权重边界
        bounds = [weight_bounds] * self.n_factors
        
        # 初始权重
        x0 = np.ones(self.n_factors) / self.n_factors
        
        # 优化
        result = minimize(
            objective,
            x0,
            method='SLSQP',
            bounds=bounds,
            constraints=constraints,
            options={'maxiter': 1000}
        )
        
        if result.success:
            print("均值-方差优化成功")
            return result.x
        else:
            print(f"均值-方差优化失败: {result.message}")
            print("返回等权重")
            return self.equal_weight()
    
    def risk_parity(self, max_iter=1000, tol=1e-8):
        """
        风险平价优化
        目标：使每个因子对组合风险的贡献相等
        
        Parameters:
        -----------
        max_iter : int
            最大迭代次数
        tol : float
            收敛容差
        
        Returns:
        --------
        np.ndarray
            最优权重向量
        """
        print("\n使用风险平价优化...")
        
        # 目标函数：最小化风险贡献的差异
        def risk_parity_objective(weights):
            # 组合波动率
            portfolio_vol = np.sqrt(weights.T @ self.cov_matrix @ weights)
            
            # 各因子的边际风险贡献
            marginal_contrib = self.cov_matrix @ weights
            
            # 各因子的风险贡献
            risk_contrib = weights * marginal_contrib / (portfolio_vol + 1e-10)
            
            # 目标风险贡献（相等）
            target_risk = portfolio_vol / self.n_factors
            
            # 最小化风险贡献与目标的平方差
            return np.sum((risk_contrib - target_risk) ** 2)
        
        # 约束条件
        constraints = [
            {'type': 'eq', 'fun': lambda w: np.sum(w) - 1}  # 权重和为1
        ]
        
        # 权重边界（必须为正）
        bounds = [(0.0, 1.0)] * self.n_factors
        
        # 初始权重
        x0 = np.ones(self.n_factors) / self.n_factors
        
        # 优化
        result = minimize(
            risk_parity_objective,
            x0,
            method='SLSQP',
            bounds=bounds,
            constraints=constraints,
            options={'maxiter': max_iter, 'ftol': tol}
        )
        
        if result.success:
            print("风险平价优化成功")
            return result.x
        else:
            print(f"风险平价优化失败: {result.message}")
            print("返回等权重")
            return self.equal_weight()
    
    def black_litterman(self, 
                       market_weights=None,
                       views_matrix=None,
                       views_returns=None,
                       tau=0.05,
                       risk_aversion=2.5):
        """
        Black-Litterman模型
        
        Parameters:
        -----------
        market_weights : np.ndarray, optional
            市场均衡权重，默认为等权
        views_matrix : np.ndarray, optional
            观点矩阵 (K x N)，K是观点数量，N是因子数量
        views_returns : np.ndarray, optional
            观点收益率 (K x 1)
        tau : float
            市场先验不确定性参数
        risk_aversion : float
            风险厌恶系数
        
        Returns:
        --------
        np.ndarray
            最优权重向量
        """
        print("\n使用Black-Litterman模型...")
        
        # 市场均衡权重（如果未提供，使用等权）
        if market_weights is None:
            market_weights = np.ones(self.n_factors) / self.n_factors
        
        # 市场隐含收益率
        pi = risk_aversion * self.cov_matrix @ market_weights
        
        # 如果没有提供观点，直接使用市场隐含收益
        if views_matrix is None or views_returns is None:
            print("未提供观点，使用市场隐含收益")
            expected_returns = pi
        else:
            # 观点的不确定性（简化：使用对角矩阵）
            omega = np.diag(np.diag(views_matrix @ (tau * self.cov_matrix) @ views_matrix.T))
            
            # BL后验收益率
            # E[R] = [(τΣ)^-1 + P'Ω^-1P]^-1 [(τΣ)^-1π + P'Ω^-1Q]
            tau_sigma_inv = np.linalg.inv(tau * self.cov_matrix)
            omega_inv = np.linalg.inv(omega)
            
            # 后验精度
            posterior_precision = tau_sigma_inv + views_matrix.T @ omega_inv @ views_matrix
            
            # 后验均值
            posterior_mean = np.linalg.inv(posterior_precision) @ (
                tau_sigma_inv @ pi + views_matrix.T @ omega_inv @ views_returns
            )
            
            expected_returns = posterior_mean
        
        # 使用后验收益进行均值-方差优化
        def objective(weights):
            portfolio_return = weights.T @ expected_returns
            portfolio_variance = weights.T @ self.cov_matrix @ weights
            # 最大化效用函数：收益 - 风险厌恶系数 * 方差/2
            return -(portfolio_return - 0.5 * risk_aversion * portfolio_variance)
        
        # 约束条件
        constraints = [
            {'type': 'eq', 'fun': lambda w: np.sum(w) - 1}
        ]
        
        # 权重边界
        bounds = [(0.0, 1.0)] * self.n_factors
        
        # 初始权重
        x0 = market_weights
        
        # 优化
        result = minimize(
            objective,
            x0,
            method='SLSQP',
            bounds=bounds,
            constraints=constraints,
            options={'maxiter': 1000}
        )
        
        if result.success:
            print("Black-Litterman优化成功")
            return result.x
        else:
            print(f"Black-Litterman优化失败: {result.message}")
            print("返回等权重")
            return self.equal_weight()
    
    def optimize(self, method='equal_weight', **kwargs):
        """
        通用优化接口
        
        Parameters:
        -----------
        method : str
            优化方法：'equal_weight', 'ic_weight', 'icir_weight',
                     'mean_variance', 'risk_parity', 'black_litterman'
        **kwargs : dict
            各优化方法的参数
        
        Returns:
        --------
        dict
            包含权重和相关信息的字典
        """
        print("\n" + "="*50)
        print(f"组合优化 - {method}")
        print("="*50)
        
        if method == 'equal_weight':
            weights = self.equal_weight()
            
        elif method == 'ic_weight':
            ic_values = kwargs.get('ic_values', np.ones(self.n_factors))
            weights = self.ic_weight(ic_values)
            
        elif method == 'icir_weight':
            ic_values = kwargs.get('ic_values', np.ones(self.n_factors))
            ic_std = kwargs.get('ic_std', np.ones(self.n_factors))
            weights = self.icir_weight(ic_values, ic_std)
            
        elif method == 'mean_variance':
            target_return = kwargs.get('target_return', None)
            weight_bounds = kwargs.get('weight_bounds', (0.0, 1.0))
            risk_free_rate = kwargs.get('risk_free_rate', 0.03)
            weights = self.mean_variance_optimization(
                target_return, weight_bounds, risk_free_rate
            )
            
        elif method == 'risk_parity':
            max_iter = kwargs.get('max_iter', 1000)
            tol = kwargs.get('tol', 1e-8)
            weights = self.risk_parity(max_iter, tol)
            
        elif method == 'black_litterman':
            market_weights = kwargs.get('market_weights', None)
            views_matrix = kwargs.get('views_matrix', None)
            views_returns = kwargs.get('views_returns', None)
            tau = kwargs.get('tau', 0.05)
            risk_aversion = kwargs.get('risk_aversion', 2.5)
            weights = self.black_litterman(
                market_weights, views_matrix, views_returns, tau, risk_aversion
            )
            
        else:
            print(f"未知的优化方法: {method}，使用等权重")
            weights = self.equal_weight()
        
        # 计算组合统计量
        portfolio_return = weights.T @ self.mean_returns
        portfolio_vol = np.sqrt(weights.T @ self.cov_matrix @ weights)
        sharpe_ratio = (portfolio_return - 0.03) / portfolio_vol if portfolio_vol > 0 else 0
        
        result = {
            'weights': weights,
            'factor_names': self.factor_names,
            'expected_return': portfolio_return,
            'volatility': portfolio_vol,
            'sharpe_ratio': sharpe_ratio
        }
        
        # 打印权重信息
        print("\n因子权重分配：")
        for name, weight in zip(self.factor_names, weights):
            if weight > 0.01:  # 只显示权重大于1%的因子
                print(f"  {name:30s}: {weight*100:6.2f}%")
        
        print(f"\n组合期望收益: {portfolio_return*100:.2f}%")
        print(f"组合波动率:   {portfolio_vol*100:.2f}%")
        print(f"夏普比率:     {sharpe_ratio:.2f}")
        print("="*50 + "\n")
        
        return result


def calculate_factor_returns(factors_df, selected_factors, return_col='return_20d'):
    """
    计算因子收益率序列
    
    Parameters:
    -----------
    factors_df : pd.DataFrame
        因子数据
    selected_factors : list
        选定的因子列表
    return_col : str
        收益率列名
    
    Returns:
    --------
    pd.DataFrame
        因子收益率矩阵
    """
    print("\n计算因子收益率序列...")
    
    factor_returns_list = []
    
    for date, date_group in factors_df.groupby('日期'):
        # 去除缺失值
        valid_data = date_group[selected_factors + [return_col]].dropna()
        
        if len(valid_data) < 10:
            continue
        
        # 计算每个因子的IC（作为因子收益的代理）
        date_returns = {}
        for factor in selected_factors:
            ic = valid_data[factor].corr(valid_data[return_col])
            date_returns[factor] = ic
        
        date_returns['日期'] = date
        factor_returns_list.append(date_returns)
    
    factor_returns_df = pd.DataFrame(factor_returns_list)
    factor_returns_df = factor_returns_df.set_index('日期')
    
    print(f"因子收益率序列形状: {factor_returns_df.shape}")
    
    return factor_returns_df


if __name__ == '__main__':
    # 测试组合优化器
    np.random.seed(42)
    
    # 模拟因子收益数据
    n_periods = 100
    n_factors = 5
    factor_returns = np.random.randn(n_periods, n_factors) * 0.02 + 0.001
    
    optimizer = PortfolioOptimizer(
        factor_returns,
        factor_names=[f'Factor_{i+1}' for i in range(n_factors)]
    )
    
    # 测试各种优化方法
    print("\n1. 等权重")
    result1 = optimizer.optimize('equal_weight')
    
    print("\n2. 均值-方差优化")
    result2 = optimizer.optimize('mean_variance')
    
    print("\n3. 风险平价")
    result3 = optimizer.optimize('risk_parity')
    
    print("\n4. Black-Litterman")
    result4 = optimizer.optimize('black_litterman')
