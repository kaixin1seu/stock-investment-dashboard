#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
市场状态识别功能测试脚本
"""

import os
import sys
import pandas as pd
import numpy as np

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.model.stock_model import StockModel

def test_market_state():
    """测试市场状态识别功能"""
    print("开始测试市场状态识别功能...")
    
    # 创建StockModel实例
    stock_model = StockModel()
    
    try:
        # 创建模拟数据
        np.random.seed(42)
        dates = pd.date_range(start='2020-01-01', end='2023-01-01', freq='D')
        
        # 生成模拟价格数据
        base_price = 100.0
        prices = []
        current_price = base_price
        
        for i in range(len(dates)):
            # 模拟不同市场状态下的价格变化
            if i < len(dates) * 0.25:
                # 牛市：价格缓慢上涨，波动率较低
                current_price += np.random.normal(0.5, 1.0)
            elif i < len(dates) * 0.5:
                # 熊市：价格缓慢下跌，波动率较低
                current_price += np.random.normal(-0.5, 1.0)
            elif i < len(dates) * 0.75:
                # 高波动：价格剧烈波动
                current_price += np.random.normal(0, 3.0)
            else:
                # 横盘：价格波动很小
                current_price += np.random.normal(0, 0.5)
            prices.append(current_price)
        
        # 创建模拟成交量
        volumes = np.random.randint(1000000, 10000000, len(dates))
        
        # 创建DataFrame
        df = pd.DataFrame({
            'date': dates,
            'close': prices,
            'volume': volumes
        })
        
        # 测试1：提取市场状态特征
        print("\n1. 测试市场状态特征提取...")
        df_with_features, features = stock_model.extract_market_state_features(df, look_back=20)
        print(f"   提取的特征：{features}")
        print(f"   提取特征后的数据形状：{df_with_features.shape}")
        print(f"   数据预览：\n{df_with_features[['date', 'close', 'volatility', 'return_mean', 'rsi', 'momentum']].tail()}")
        
        # 测试2：市场状态分类
        print("\n2. 测试市场状态分类...")
        
        # 测试四状态分类
        df_four_state, le_four = stock_model.classify_market_state(df, look_back=20, state_type='four_state')
        print(f"   四状态分类结果：\n{df_four_state['market_state'].value_counts()}")
        
        # 测试波动率三状态分类
        df_vol_state, le_vol = stock_model.classify_market_state(df, look_back=20, state_type='volatility')
        print(f"   波动率分类结果：\n{df_vol_state['market_state'].value_counts()}")
        
        # 测试3：绘制市场状态变化图
        print("\n3. 测试市场状态变化图绘制...")
        stock_model.plot_market_states(df_four_state, 'TEST')
        print("   市场状态变化图绘制完成")
        
        # 测试4：训练市场状态分类模型
        print("\n4. 测试市场状态分类模型训练...")
        
        # 首先保存模拟数据作为测试数据
        test_data_path = os.path.join(stock_model.data_dir, "processed_stock_TEST.csv")
        df.to_csv(test_data_path, index=False)
        print(f"   模拟测试数据已保存到 {test_data_path}")
        
        # 训练模型
        model, scaler, le, metrics = stock_model.train_market_state_model('TEST', look_back=20, 
                                                                         state_type='four_state', 
                                                                         model_type='random_forest')
        print(f"   模型训练完成，评估指标：\n{metrics}")
        
        print("\n所有测试通过！市场状态识别功能正常工作。")
        return True
        
    except Exception as e:
        print(f"\n测试失败：{str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # 清理测试数据
        test_data_path = os.path.join(stock_model.data_dir, "processed_stock_TEST.csv")
        if os.path.exists(test_data_path):
            os.remove(test_data_path)
            print(f"\n清理测试数据：{test_data_path}")

if __name__ == "__main__":
    test_market_state()
