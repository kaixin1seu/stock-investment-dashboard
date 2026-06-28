#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试交易信号生成功能
"""

import sys
import os
import logging
import pandas as pd

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入配置实例
from src.config import config

from src.model.stock_model import StockModel
from src.processing.data_processor import DataProcessor
from src.spider.stock_spider import StockSpider
from src.utils.logger import setup_logger

# 设置日志
logger = setup_logger('test_trading_signals')

def test_trading_signal_generation():
    """
    测试交易信号生成功能
    """
    try:
        logger.info("开始测试交易信号生成功能...")
        
        # 初始化组件
        spider = StockSpider()
        processor = DataProcessor()
        model = StockModel()
        
        # 选择测试股票（沪深300成分股）
        symbol = "000001"  # 平安银行
        
        # 1. 获取数据（如果需要）
        logger.info(f"检查股票 {symbol} 的数据...")
        data_file = os.path.join(config.DATA_DIR, f"stock_{symbol}.csv")
        if not os.path.exists(data_file):
            logger.info(f"获取股票 {symbol} 的数据...")
            spider.get_stock_data(symbol, start_date="2020-01-01", end_date="2024-01-01")
        
        # 2. 处理数据（如果需要）
        processed_file = os.path.join(config.DATA_DIR, f"processed_stock_{symbol}.csv")
        if not os.path.exists(processed_file):
            logger.info(f"处理股票 {symbol} 的数据...")
            processor.process_data(symbol)
        
        # 3. 生成二分类交易信号
        logger.info("测试二分类交易信号生成...")
        binary_signals = model.generate_trading_signals(
            symbol=symbol,
            model_type='random_forest',
            look_back=5,
            classification_type='binary',
            threshold=0.01,  # 1% 涨跌阈值
            signal_threshold=0.6  # 60% 概率阈值
        )
        
        if binary_signals is not None:
            logger.info(f"二分类交易信号生成成功，共 {len(binary_signals)} 条记录")
            logger.info(f"信号分布：")
            logger.info(f"  买入信号：{len(binary_signals[binary_signals['signal'] == 'buy'])} 条")
            logger.info(f"  卖出信号：{len(binary_signals[binary_signals['signal'] == 'sell'])} 条")
            logger.info(f"  持有信号：{len(binary_signals[binary_signals['signal'] == 'hold'])} 条")
            
            # 保存信号样本
            sample_path = os.path.join(config.MODEL_SAVE_DIR, f"binary_signals_sample_{symbol}.csv")
            binary_signals[['date', 'close', 'up_probability', 'down_probability', 'signal']].head(20).to_csv(sample_path, index=False)
            logger.info(f"二分类信号样本已保存到 {sample_path}")
        
        # 4. 生成多分类交易信号
        logger.info("测试多分类交易信号生成...")
        multi_signals = model.generate_trading_signals(
            symbol=symbol,
            model_type='random_forest',
            look_back=5,
            classification_type='multi',
            threshold=0.01,  # 1% 涨跌阈值
            signal_threshold=0.6  # 60% 概率阈值
        )
        
        if multi_signals is not None:
            logger.info(f"多分类交易信号生成成功，共 {len(multi_signals)} 条记录")
            logger.info(f"信号分布：")
            logger.info(f"  买入信号：{len(multi_signals[multi_signals['signal'] == 'buy'])} 条")
            logger.info(f"  卖出信号：{len(multi_signals[multi_signals['signal'] == 'sell'])} 条")
            logger.info(f"  持有信号：{len(multi_signals[multi_signals['signal'] == 'hold'])} 条")
            
            # 保存信号样本
            sample_path = os.path.join(config.MODEL_SAVE_DIR, f"multi_signals_sample_{symbol}.csv")
            multi_signals[['date', 'close', 'predicted_class', 'signal']].head(20).to_csv(sample_path, index=False)
            logger.info(f"多分类信号样本已保存到 {sample_path}")
        
        # 5. 验证信号质量
        logger.info("验证交易信号质量...")
        if binary_signals is not None:
            # 计算信号正确率（基于实际涨跌）
            binary_signals['actual_return'] = binary_signals['close'].pct_change().shift(-1)
            binary_signals['actual_direction'] = binary_signals['actual_return'].apply(lambda x: 1 if x > 0.01 else 0)
            
            # 计算信号正确次数
            correct_signals = 0
            total_signals = 0
            
            for idx, row in binary_signals.iterrows():
                if row['signal'] == 'buy' and row['actual_direction'] == 1:
                    correct_signals += 1
                    total_signals += 1
                elif row['signal'] == 'sell' and row['actual_direction'] == 0:
                    correct_signals += 1
                    total_signals += 1
            
            if total_signals > 0:
                signal_accuracy = correct_signals / total_signals
                logger.info(f"二分类交易信号正确率：{signal_accuracy:.4f} ({correct_signals}/{total_signals})")
            
        logger.info("交易信号生成功能测试完成！")
        return True
        
    except Exception as e:
        logger.error(f"测试交易信号生成功能失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    logger.info("开始测试交易信号生成功能...")
    
    test_trading_signal_generation()
    
    logger.info("交易信号生成功能测试完成！")
