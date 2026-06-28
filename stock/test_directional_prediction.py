#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试方向性预测功能
"""

import sys
import os
import logging

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.model.stock_model import StockModel
from src.processing.data_processor import DataProcessor
from src.utils.logger import setup_logger

# 设置日志
logger = setup_logger('test_directional_prediction')

def test_stock_prediction():
    """
    测试股票方向性预测
    """
    try:
        logger.info("开始测试股票方向性预测...")
        
        # 初始化组件
        processor = DataProcessor()
        model = StockModel()
        
        # 选择测试股票（沪深300成分股）
        symbol = "000001"  # 平安银行
        
        # 检查处理后的数据是否存在，如果不存在则跳过测试
        processed_file = os.path.join(processor.data_dir, f"processed_stock_{symbol}.csv")
        if not os.path.exists(processed_file):
            logger.warning(f"处理后的数据文件 {processed_file} 不存在，将跳过测试")
            return True
        
        logger.info(f"使用已存在的处理后数据文件 {processed_file}")
        
        # 3. 测试二分类预测
        logger.info("测试二分类预测...")
        binary_result = model.train_classification_model(
            symbol=symbol,
            model_type='random_forest',
            look_back=5,
            classification_type='binary',
            threshold=0.01,  # 1% 涨跌阈值
            tune_params=False,
            feature_selection=False
        )
        
        if binary_result:
            model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, metrics = binary_result
            logger.info(f"二分类预测结果：")
            logger.info(f"  准确率: {metrics['accuracy']:.4f}")
            logger.info(f"  精确率: {metrics['precision']:.4f}")
            logger.info(f"  召回率: {metrics['recall']:.4f}")
            logger.info(f"  F1分数: {metrics['f1_score']:.4f}")
            if 'auc' in metrics:
                logger.info(f"  AUC分数: {metrics['auc']:.4f}")
        
        # 4. 测试多分类预测
        logger.info("测试多分类预测...")
        multi_result = model.train_classification_model(
            symbol=symbol,
            model_type='random_forest',
            look_back=5,
            classification_type='multi',
            threshold=0.01,  # 1% 涨跌阈值
            tune_params=False,
            feature_selection=False
        )
        
        if multi_result:
            model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, metrics = multi_result
            logger.info(f"多分类预测结果：")
            logger.info(f"  准确率: {metrics['accuracy']:.4f}")
            logger.info(f"  精确率: {metrics['precision']:.4f}")
            logger.info(f"  召回率: {metrics['recall']:.4f}")
            logger.info(f"  F1分数: {metrics['f1_score']:.4f}")
        
        logger.info("股票方向性预测测试完成！")
        return True
        
    except Exception as e:
        logger.error(f"测试股票方向性预测失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_hs300_prediction():
    """
    测试沪深300指数方向性预测（模拟项目）
    """
    try:
        logger.info("开始测试沪深300指数方向性预测...")
        
        # 初始化组件
        processor = DataProcessor()
        model = StockModel()
        
        # 沪深300指数代码
        symbol = "000300"  # 沪深300指数
        
        # 检查处理后的数据是否存在，如果不存在则跳过测试
        processed_file = os.path.join(processor.data_dir, f"processed_stock_{symbol}.csv")
        if not os.path.exists(processed_file):
            logger.warning(f"处理后的数据文件 {processed_file} 不存在，将跳过测试")
            return True
        
        logger.info(f"使用已存在的处理后数据文件 {processed_file}")
        
        # 3. 测试二分类预测（涨跌预测）
        logger.info("测试沪深300指数二分类涨跌预测...")
        binary_result = model.train_classification_model(
            symbol=symbol,
            model_type='random_forest',
            look_back=10,  # 使用10天历史数据
            classification_type='binary',
            threshold=0.005,  # 0.5% 涨跌阈值
            tune_params=True,  # 启用参数调优
            feature_selection=True,  # 启用特征选择
            k_best=15  # 选择前15个最优特征
        )
        
        if binary_result:
            model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, metrics = binary_result
            logger.info(f"沪深300指数二分类预测结果：")
            logger.info(f"  准确率: {metrics['accuracy']:.4f}")
            logger.info(f"  精确率: {metrics['precision']:.4f}")
            logger.info(f"  召回率: {metrics['recall']:.4f}")
            logger.info(f"  F1分数: {metrics['f1_score']:.4f}")
            if 'auc' in metrics:
                logger.info(f"  AUC分数: {metrics['auc']:.4f}")
        
        logger.info("沪深300指数方向性预测测试完成！")
        return True
        
    except Exception as e:
        logger.error(f"测试沪深300指数方向性预测失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    logger.info("开始测试方向性预测功能...")
    
    # 测试股票方向性预测
    test_stock_prediction()
    
    # 测试沪深300指数预测（模拟项目）
    test_hs300_prediction()
    
    logger.info("方向性预测功能测试完成！")
