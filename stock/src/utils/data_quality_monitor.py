#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票量化投资系统 - 数据质量监控模块
实现数据质量检查和异常检测功能
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union

# 添加项目根目录到Python路径
sys.path.append(str(Path(__file__).parent.parent.parent))

# 导入统一日志配置和配置管理
from src.utils.logger import get_logger
from src.config import config

logger = get_logger("data_quality_monitor")

class DataQualityMonitor:
    """
    数据质量监控器，用于检查和检测数据质量问题
    """
    
    def __init__(self, data_dir: str = None):
        """
        初始化数据质量监控器
        
        Args:
            data_dir: 数据目录路径，默认使用配置文件中的DATA_DIR
        """
        self.data_dir = data_dir or config.DATA_DIR
        self.data_dir = Path(self.data_dir)
        
        # 数据质量规则配置
        self.quality_rules = {
            "missing_values_threshold": 0.05,  # 缺失值阈值，超过此比例则标记为异常
            "duplicate_threshold": 0.01,      # 重复数据阈值，超过此比例则标记为异常
            "outlier_threshold": 3.0,         # 异常值检测阈值（标准差倍数）
            "date_continuity_check": True,    # 是否检查日期连续性
            "valid_columns_check": True,      # 是否检查必要列
            "data_range_check": True,         # 是否检查数据范围
            "data_types_check": True         # 是否检查数据类型
        }
        
        # 必要列配置
        self.required_columns = {
            "daily": ["date", "open", "high", "low", "close", "volume", "amount", "change_percent"],
            "weekly": ["date", "open", "high", "low", "close", "volume", "amount", "change_percent"],
            "monthly": ["date", "open", "high", "low", "close", "volume", "amount", "change_percent"],
            "fq_daily": ["date", "open", "high", "low", "close", "volume"],
            "fundamental": ["ts_code", "name", "industry", "list_date"]
        }
        
        # 数据范围配置
        self.data_ranges = {
            "open": (0, float("inf")),
            "high": (0, float("inf")),
            "low": (0, float("inf")),
            "close": (0, float("inf")),
            "volume": (0, float("inf")),
            "amount": (0, float("inf")),
            "change_percent": (-10.0, 10.0)  # 涨跌幅范围，A股涨跌停限制
        }
    
    def check_data_quality(self, df: pd.DataFrame, data_type: str = "daily") -> Dict[str, Union[bool, float, List[str]]]:
        """
        检查数据质量
        
        Args:
            df: 要检查的数据
            data_type: 数据类型，用于确定检查规则
            
        Returns:
            dict: 包含各项数据质量指标的字典
        """
        if df is None or df.empty:
            logger.warning("输入数据为空，无法进行质量检查")
            return {"valid": False, "message": "输入数据为空"}
        
        result = {
            "valid": True,
            "message": "数据质量检查通过",
            "check_results": {},
            "issues": []
        }
        
        # 1. 检查数据类型
        if self.quality_rules["data_types_check"]:
            type_check = self._check_data_types(df, data_type)
            result["check_results"]["data_types"] = type_check["valid"]
            if not type_check["valid"]:
                result["valid"] = False
                result["issues"].extend(type_check["issues"])
        
        # 2. 检查必要列
        if self.quality_rules["valid_columns_check"]:
            columns_check = self._check_required_columns(df, data_type)
            result["check_results"]["required_columns"] = columns_check["valid"]
            if not columns_check["valid"]:
                result["valid"] = False
                result["issues"].extend(columns_check["issues"])
        
        # 3. 检查缺失值
        missing_check = self._check_missing_values(df)
        result["check_results"]["missing_values"] = missing_check["valid"]
        result["check_results"]["missing_ratio"] = missing_check["missing_ratio"]
        if not missing_check["valid"]:
            result["valid"] = False
            result["issues"].extend(missing_check["issues"])
        
        # 4. 检查重复数据
        duplicate_check = self._check_duplicates(df)
        result["check_results"]["duplicates"] = duplicate_check["valid"]
        result["check_results"]["duplicate_ratio"] = duplicate_check["duplicate_ratio"]
        if not duplicate_check["valid"]:
            result["valid"] = False
            result["issues"].extend(duplicate_check["issues"])
        
        # 5. 检查数据范围
        if self.quality_rules["data_range_check"]:
            range_check = self._check_data_ranges(df)
            result["check_results"]["data_range"] = range_check["valid"]
            if not range_check["valid"]:
                result["valid"] = False
                result["issues"].extend(range_check["issues"])
        
        # 6. 检查日期连续性
        if self.quality_rules["date_continuity_check"] and "date" in df.columns:
            continuity_check = self._check_date_continuity(df)
            result["check_results"]["date_continuity"] = continuity_check["valid"]
            result["check_results"]["missing_dates"] = continuity_check["missing_dates"]
            result["check_results"]["missing_dates_count"] = len(continuity_check["missing_dates"])
            if not continuity_check["valid"]:
                result["valid"] = False
                result["issues"].extend(continuity_check["issues"])
        
        # 7. 检测异常值
        outlier_check = self._detect_outliers(df)
        result["check_results"]["outliers"] = outlier_check["valid"]
        result["check_results"]["outlier_count"] = outlier_check["outlier_count"]
        result["check_results"]["outlier_details"] = outlier_check["outlier_details"]
        if not outlier_check["valid"]:
            result["valid"] = False
            result["issues"].extend(outlier_check["issues"])
        
        # 更新结果消息
        if not result["valid"]:
            result["message"] = f"数据质量检查失败，共发现 {len(result['issues'])} 个问题"
        
        logger.info(f"数据质量检查完成，结果: {'通过' if result['valid'] else '失败'}, 问题数: {len(result['issues'])}")
        return result
    
    def _check_data_types(self, df: pd.DataFrame, data_type: str) -> Dict[str, Union[bool, List[str]]]:
        """
        检查数据类型
        
        Args:
            df: 要检查的数据
            data_type: 数据类型
            
        Returns:
            dict: 包含检查结果和问题列表
        """
        result = {
            "valid": True,
            "issues": []
        }
        
        # 检查日期列
        if "date" in df.columns:
            if not pd.api.types.is_datetime64_any_dtype(df["date"]):
                result["valid"] = False
                result["issues"].append(f"日期列 'date' 不是日期类型，当前类型: {df['date'].dtype}")
        
        # 检查数值列
        numeric_columns = [col for col in df.columns if col not in ["date", "ts_code", "name", "industry"]]
        for col in numeric_columns:
            if not pd.api.types.is_numeric_dtype(df[col]):
                result["valid"] = False
                result["issues"].append(f"列 '{col}' 不是数值类型，当前类型: {df[col].dtype}")
        
        return result
    
    def _check_required_columns(self, df: pd.DataFrame, data_type: str) -> Dict[str, Union[bool, List[str]]]:
        """
        检查必要列是否存在
        
        Args:
            df: 要检查的数据
            data_type: 数据类型
            
        Returns:
            dict: 包含检查结果和问题列表
        """
        result = {
            "valid": True,
            "issues": []
        }
        
        # 获取该数据类型的必要列
        required_cols = self.required_columns.get(data_type, [])
        
        # 检查必要列是否存在
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            result["valid"] = False
            result["issues"].append(f"缺少必要列: {missing_cols}")
        
        return result
    
    def _check_missing_values(self, df: pd.DataFrame) -> Dict[str, Union[bool, float, List[str]]]:
        """
        检查缺失值
        
        Args:
            df: 要检查的数据
            
        Returns:
            dict: 包含检查结果、缺失值比例和问题列表
        """
        result = {
            "valid": True,
            "missing_ratio": 0.0,
            "issues": []
        }
        
        # 计算每列的缺失值比例
        missing_ratios = df.isnull().mean()
        result["missing_ratio"] = missing_ratios.max()
        
        # 检查是否超过阈值
        if result["missing_ratio"] > self.quality_rules["missing_values_threshold"]:
            result["valid"] = False
            result["issues"].append(f"缺失值比例过高，最大比例: {result['missing_ratio']:.2%}")
        
        # 检查具体列
        high_missing_cols = missing_ratios[missing_ratios > self.quality_rules["missing_values_threshold"]]
        if not high_missing_cols.empty:
            result["valid"] = False
            result["issues"].extend([f"列 '{col}' 缺失值比例过高: {ratio:.2%}" 
                                    for col, ratio in high_missing_cols.items()])
        
        return result
    
    def _check_duplicates(self, df: pd.DataFrame) -> Dict[str, Union[bool, float, List[str]]]:
        """
        检查重复数据
        
        Args:
            df: 要检查的数据
            
        Returns:
            dict: 包含检查结果、重复数据比例和问题列表
        """
        result = {
            "valid": True,
            "duplicate_ratio": 0.0,
            "issues": []
        }
        
        # 计算重复行数量
        duplicate_count = df.duplicated().sum()
        duplicate_ratio = duplicate_count / len(df) if len(df) > 0 else 0.0
        result["duplicate_ratio"] = duplicate_ratio
        
        # 检查是否超过阈值
        if duplicate_ratio > self.quality_rules["duplicate_threshold"]:
            result["valid"] = False
            result["issues"].append(f"重复数据比例过高: {duplicate_ratio:.2%}")
        
        return result
    
    def _check_data_ranges(self, df: pd.DataFrame) -> Dict[str, Union[bool, List[str]]]:
        """
        检查数据范围
        
        Args:
            df: 要检查的数据
            
        Returns:
            dict: 包含检查结果和问题列表
        """
        result = {
            "valid": True,
            "issues": []
        }
        
        # 检查每个数值列是否在合理范围内
        for col in df.columns:
            if col in self.data_ranges:
                min_val, max_val = self.data_ranges[col]
                col_min = df[col].min()
                col_max = df[col].max()
                
                if col_min < min_val or col_max > max_val:
                    result["valid"] = False
                    result["issues"].append(f"列 '{col}' 数据范围异常，当前范围: [{col_min}, {col_max}], 预期范围: [{min_val}, {max_val}]")
        
        return result
    
    def _check_date_continuity(self, df: pd.DataFrame) -> Dict[str, Union[bool, List[str]]]:
        """
        检查日期连续性
        
        Args:
            df: 要检查的数据
            
        Returns:
            dict: 包含检查结果和问题列表
        """
        result = {
            "valid": True,
            "missing_dates": [],
            "issues": []
        }
        
        # 获取日期列
        date_col = df["date"]
        
        # 按日期排序
        date_col = date_col.sort_values()
        
        # 检查日期连续性
        min_date = date_col.min()
        max_date = date_col.max()
        expected_dates = pd.date_range(start=min_date, end=max_date, freq="B")  # B表示工作日
        
        # 找出缺失的日期
        missing_dates = expected_dates.difference(date_col)
        result["missing_dates"] = [date.strftime("%Y-%m-%d") for date in missing_dates]
        
        # 检查是否有缺失日期
        if len(missing_dates) > 0:
            # 计算缺失比例
            missing_ratio = len(missing_dates) / len(expected_dates)
            if missing_ratio > self.quality_rules["missing_values_threshold"]:
                result["valid"] = False
                result["issues"].append(f"日期连续性检查失败，缺失 {len(missing_dates)} 个工作日，缺失比例: {missing_ratio:.2%}")
        
        return result
    
    def _detect_outliers(self, df: pd.DataFrame) -> Dict[str, Union[bool, int, Dict[str, List]]]:
        """
        检测异常值
        
        Args:
            df: 要检查的数据
            
        Returns:
            dict: 包含检查结果、异常值数量和问题列表
        """
        result = {
            "valid": True,
            "outlier_count": 0,
            "outlier_details": {},
            "issues": []
        }
        
        # 获取数值列
        numeric_columns = [col for col in df.columns if col not in ["date", "ts_code", "name", "industry"]]
        
        for col in numeric_columns:
            if col not in df.columns:
                continue
            
            # 使用Z-score方法检测异常值
            z_scores = np.abs((df[col] - df[col].mean()) / df[col].std())
            outliers = df[z_scores > self.quality_rules["outlier_threshold"]]
            
            if not outliers.empty:
                result["outlier_count"] += len(outliers)
                result["outlier_details"][col] = outliers.index.tolist()
        
        # 检查异常值数量
        if result["outlier_count"] > 0:
            outlier_ratio = result["outlier_count"] / len(df) if len(df) > 0 else 0.0
            if outlier_ratio > self.quality_rules["outlier_threshold"] / 100:  # 异常值比例阈值设为3%
                result["valid"] = False
                result["issues"].append(f"异常值数量过多，共 {result['outlier_count']} 个异常值")
        
        return result
    
    def generate_quality_report(self, df: pd.DataFrame, data_type: str = "daily", symbol: str = None) -> Dict:
        """
        生成数据质量报告
        
        Args:
            df: 要检查的数据
            data_type: 数据类型
            symbol: 股票代码
            
        Returns:
            dict: 包含完整数据质量报告
        """
        # 检查数据质量
        quality_result = self.check_data_quality(df, data_type)
        
        # 生成报告
        report = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "symbol": symbol,
            "data_type": data_type,
            "data_shape": {
                "rows": len(df),
                "columns": len(df.columns)
            },
            "quality_result": quality_result,
            "statistics": {
                "date_range": {
                    "start": df["date"].min().strftime("%Y-%m-%d") if "date" in df.columns else "N/A",
                    "end": df["date"].max().strftime("%Y-%m-%d") if "date" in df.columns else "N/A"
                },
                "basic_stats": df.describe().to_dict()
            }
        }
        
        logger.info(f"生成数据质量报告，股票: {symbol}, 数据类型: {data_type}, 结果: {'通过' if quality_result['valid'] else '失败'}")
        return report
    
    def monitor_directory(self, data_dir: str = None, data_type: str = "daily") -> Dict[str, Dict]:
        """
        监控目录中的所有数据文件
        
        Args:
            data_dir: 数据目录，默认使用初始化时的目录
            data_type: 数据类型
            
        Returns:
            dict: 包含每个文件的质量报告
        """
        monitor_dir = data_dir or self.data_dir
        monitor_dir = Path(monitor_dir)
        
        reports = {}
        
        # 获取目录中的所有CSV文件
        csv_files = list(monitor_dir.glob("*.csv"))
        
        for file_path in csv_files:
            try:
                # 读取文件
                df = pd.read_csv(file_path)
                
                # 检查日期列
                if "date" in df.columns:
                    df["date"] = pd.to_datetime(df["date"], errors="coerce")
                
                # 获取股票代码
                file_name = file_path.stem
                symbol = file_name.split("_")[1] if "_" in file_name else file_name
                
                # 生成质量报告
                report = self.generate_quality_report(df, data_type, symbol)
                reports[file_path.name] = report
                
                logger.info(f"监控文件: {file_path.name}, 结果: {'通过' if report['quality_result']['valid'] else '失败'}")
            except Exception as e:
                logger.error(f"监控文件 {file_path.name} 失败: {str(e)}")
                reports[file_path.name] = {
                    "error": str(e),
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        
        return reports
    
    def fix_data_quality(self, df: pd.DataFrame, quality_report: Dict) -> pd.DataFrame:
        """
        根据质量报告修复数据质量问题
        
        Args:
            df: 要修复的数据
            quality_report: 数据质量报告
            
        Returns:
            pd.DataFrame: 修复后的数据
        """
        fixed_df = df.copy()
        
        # 获取质量检查结果
        quality_result = quality_report["quality_result"]
        
        # 1. 处理缺失值
        if not quality_result["check_results"]["missing_values"]:
            logger.info("处理缺失值...")
            # 使用前向填充和后向填充处理缺失值
            numeric_cols = fixed_df.select_dtypes(include=[np.number]).columns
            fixed_df[numeric_cols] = fixed_df[numeric_cols].ffill().bfill()
        
        # 2. 处理重复数据
        if not quality_result["check_results"]["duplicates"]:
            logger.info("处理重复数据...")
            # 删除重复行
            fixed_df = fixed_df.drop_duplicates()
        
        # 3. 处理异常值
        if not quality_result["check_results"]["outliers"]:
            logger.info("处理异常值...")
            # 使用IQR方法处理异常值
            outlier_details = quality_result["check_results"]["outlier_details"]
            for col, outlier_indices in outlier_details.items():
                if col in fixed_df.columns:
                    # 计算IQR
                    Q1 = fixed_df[col].quantile(0.25)
                    Q3 = fixed_df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    
                    # 计算上下界
                    lower_bound = Q1 - 1.5 * IQR
                    upper_bound = Q3 + 1.5 * IQR
                    
                    # 替换异常值
                    fixed_df[col] = fixed_df[col].clip(lower=lower_bound, upper=upper_bound)
        
        logger.info("数据质量修复完成")
        return fixed_df

# 单例模式
_quality_monitor_instance = None

def get_data_quality_monitor() -> DataQualityMonitor:
    """
    获取数据质量监控器实例
    
    Returns:
        DataQualityMonitor: 数据质量监控器实例
    """
    global _quality_monitor_instance
    if _quality_monitor_instance is None:
        _quality_monitor_instance = DataQualityMonitor()
    return _quality_monitor_instance

if __name__ == "__main__":
    # 测试数据质量监控器
    monitor = DataQualityMonitor()
    
    # 创建测试数据
    dates = pd.date_range(start="2023-01-01", end="2023-12-31", freq="B")
    data = {
        "date": dates,
        "open": np.random.rand(len(dates)) * 100 + 10,
        "high": np.random.rand(len(dates)) * 100 + 10,
        "low": np.random.rand(len(dates)) * 100 + 10,
        "close": np.random.rand(len(dates)) * 100 + 10,
        "volume": np.random.randint(1000000, 10000000, len(dates)),
        "amount": np.random.rand(len(dates)) * 100000000,
        "change_percent": np.random.randn(len(dates)) * 2
    }
    
    test_df = pd.DataFrame(data)
    
    # 添加一些异常值
    test_df.loc[10:20, "change_percent"] = 20  # 添加异常涨跌幅
    test_df.loc[30:40, "volume"] = -1000  # 添加异常成交量
    test_df.loc[50:60, "open"] = None  # 添加缺失值
    
    # 检查数据质量
    result = monitor.check_data_quality(test_df)
    print(f"数据质量检查结果: {'通过' if result['valid'] else '失败'}")
    print(f"问题列表: {result['issues']}")
    
    # 生成质量报告
    report = monitor.generate_quality_report(test_df, symbol="600000")
    print(f"\n质量报告: {report['message']}")
    print(f"数据形状: {report['data_shape']}")
    print(f"质量结果: {report['quality_result']['valid']}")
    
    # 修复数据质量
    fixed_df = monitor.fix_data_quality(test_df, report)
    fixed_result = monitor.check_data_quality(fixed_df)
    print(f"\n修复后的数据质量: {'通过' if fixed_result['valid'] else '失败'}")
    print(f"修复后问题数: {len(fixed_result['issues'])}")