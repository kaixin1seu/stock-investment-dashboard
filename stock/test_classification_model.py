#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
分类模型测试脚本
用于测试股票量化系统的分类模型训练功能
"""

import os
import sys
import logging

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from src.model.stock_model import StockModel


def test_classification_model():
    """
    测试分类模型训练功能
    """
    logger.info("开始测试分类模型训练功能...")
    
    # 创建StockModel实例
    stock_model = StockModel()
    
    # 选择一个股票代码进行测试
    symbol = '600000'  # 浦发银行
    
    # 测试二分类模型训练
    logger.info(f"测试股票 {symbol} 的二分类模型训练...")
    result = stock_model.train_classification_model(
        symbol=symbol,
        model_type='random_forest',
        look_back=5,
        classification_type='binary',
        threshold=0.01,
        tune_params=False,
        feature_selection=False
    )
    
    if result:
        logger.info(f"二分类模型训练成功！")
        logger.info(f"模型评估指标: {result[-1]}")
    else:
        logger.error(f"二分类模型训练失败！")
    
    # 测试多分类模型训练
    logger.info(f"测试股票 {symbol} 的多分类模型训练...")
    result = stock_model.train_classification_model(
        symbol=symbol,
        model_type='random_forest',
        look_back=5,
        classification_type='multi',
        threshold=0.01,
        tune_params=False,
        feature_selection=False
    )
    
    if result:
        logger.info(f"多分类模型训练成功！")
        logger.info(f"模型评估指标: {result[-1]}")
    else:
        logger.error(f"多分类模型训练失败！")
    
    logger.info("分类模型训练功能测试完成！")


if __name__ == "__main__":
    test_classification_model()
