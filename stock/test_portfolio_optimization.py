#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
投资组合优化功能测试脚本
"""

import os
import sys
import pandas as pd
import numpy as np

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.model.stock_model import StockModel

def test_portfolio_optimization():
    """测试投资组合优化功能"""
    print("开始测试投资组合优化功能...")
    
    # 创建StockModel实例
    stock_model = StockModel()
    
    try:
        # 测试1：使用模拟数据测试预期收益率和协方差矩阵计算
        print("\n1. 测试预期收益率和协方差矩阵计算...")
        
        # 创建模拟数据
        np.random.seed(42)
        dates = pd.date_range(start='2020-01-01', end='2023-01-01', freq='D')
        symbols = ['600000', '600001', '000001']
        
        # 生成模拟收益率数据
        returns_data = {
            '600000': np.random.normal(0.0005, 0.02, len(dates)),
            '600001': np.random.normal(0.0006, 0.025, len(dates)),
            '000001': np.random.normal(0.0004, 0.015, len(dates))
        }
        
        returns_df = pd.DataFrame(returns_data, index=dates)
        
        # 测试预期收益率计算
        expected_returns = stock_model.calculate_expected_returns(returns_df, method='historical')
        print(f"   历史平均预期收益率：\n{expected_returns}")
        
        expected_returns_exp = stock_model.calculate_expected_returns(returns_df, method='exponential')
        print(f"   指数加权预期收益率：\n{expected_returns_exp}")
        
        # 测试协方差矩阵计算
        cov_matrix = stock_model.calculate_covariance_matrix(returns_df, method='historical')
        print(f"   历史协方差矩阵：\n{cov_matrix}")
        
        # 测试投资组合波动率计算
        weights = np.array([0.4, 0.3, 0.3])
        volatility = stock_model.portfolio_volatility(weights, cov_matrix)
        print(f"   投资组合波动率：{volatility:.6f}")
        
        # 测试投资组合收益率计算
        port_return = stock_model.portfolio_return(weights, expected_returns)
        print(f"   投资组合收益率：{port_return:.6f}")
        
        # 测试夏普比率计算
        sharpe = stock_model.sharpe_ratio(weights, expected_returns, cov_matrix, risk_free_rate=0.03)
        print(f"   夏普比率：{sharpe:.4f}")
        
        # 测试2：测试投资组合优化
        print("\n2. 测试投资组合优化...")
        
        # 测试最大夏普比率优化
        max_sharpe_portfolio = stock_model.optimize_portfolio(
            expected_returns, cov_matrix, optimization_type='max_sharpe', risk_free_rate=0.03
        )
        # 手动创建weights_dict
        max_sharpe_portfolio['weights_dict'] = dict(zip(symbols, max_sharpe_portfolio['weights']))
        print(f"   最大夏普比率组合：")
        print(f"   预期收益率：{max_sharpe_portfolio['expected_return']:.6f}")
        print(f"   波动率：{max_sharpe_portfolio['volatility']:.6f}")
        print(f"   夏普比率：{max_sharpe_portfolio['sharpe_ratio']:.4f}")
        print(f"   权重：{max_sharpe_portfolio['weights_dict']}")
        
        # 测试最小波动率优化
        min_vol_portfolio = stock_model.optimize_portfolio(
            expected_returns, cov_matrix, optimization_type='min_volatility'
        )
        # 手动创建weights_dict
        min_vol_portfolio['weights_dict'] = dict(zip(symbols, min_vol_portfolio['weights']))
        print(f"\n   最小波动率组合：")
        print(f"   预期收益率：{min_vol_portfolio['expected_return']:.6f}")
        print(f"   波动率：{min_vol_portfolio['volatility']:.6f}")
        print(f"   夏普比率：{min_vol_portfolio['sharpe_ratio']:.4f}")
        print(f"   权重：{min_vol_portfolio['weights_dict']}")
        
        # 测试3：生成有效前沿
        print("\n3. 测试有效前沿生成...")
        ef_df = stock_model.generate_efficient_frontier(expected_returns, cov_matrix, num_points=50)
        print(f"   有效前沿生成完成，共 {len(ef_df)} 个点")
        print(f"   有效前沿数据预览：\n{ef_df.head()}")
        
        # 测试4：绘制有效前沿
        print("\n4. 测试有效前沿绘制...")
        stock_model.plot_efficient_frontier(ef_df, optimal_portfolio=max_sharpe_portfolio)
        print("   有效前沿图绘制完成")
        
        print("\n所有测试通过！投资组合优化功能正常工作。")
        return True
        
    except Exception as e:
        print(f"\n测试失败：{str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_portfolio_optimization()
