#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据导入/导出管理器
用于处理不同格式的数据导入、导出和验证
"""

import os
import sys
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set, Any, Union
import logging
import pandas as pd
import json
from datetime import datetime

# 导入配置和日志
from src.config import config
from src.utils.logger import setup_logger

# 设置日志记录器
logger = setup_logger(name='data_import_export', level=logging.INFO)

class DataImportExportManager:
    """
    数据导入/导出管理器，用于处理不同格式的数据导入、导出和验证
    """
    
    # 支持的数据格式
    SUPPORTED_FORMATS: Set[str] = {
        'csv', 'json', 'excel', 'xlsx', 'xls'
    }
    
    # 支持的数据类型
    SUPPORTED_DATA_TYPES: Set[str] = {
        'stock_daily', 'stock_basic', 'index_daily', 'index_basic', 'macro_data'
    }
    
    def __init__(self):
        """
        初始化数据导入/导出管理器
        """
        # 数据验证规则
        self.validation_rules: Dict[str, Dict[str, Any]] = {
            'stock_daily': {
                'required_columns': ['date', 'open', 'high', 'low', 'close', 'volume'],
                'numeric_columns': ['open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent'],
                'date_columns': ['date'],
                'positive_columns': ['open', 'high', 'low', 'close', 'volume', 'amount'],
                'unique_columns': ['date'],
                'date_format': '%Y-%m-%d'
            },
            'stock_basic': {
                'required_columns': ['ts_code', 'name', 'industry', 'list_date'],
                'date_columns': ['list_date'],
                'unique_columns': ['ts_code'],
                'date_format': '%Y%m%d'
            },
            'index_daily': {
                'required_columns': ['date', 'open', 'high', 'low', 'close', 'volume'],
                'numeric_columns': ['open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent'],
                'date_columns': ['date'],
                'positive_columns': ['open', 'high', 'low', 'close', 'volume', 'amount'],
                'unique_columns': ['date'],
                'date_format': '%Y-%m-%d'
            },
            'index_basic': {
                'required_columns': ['ts_code', 'name', 'list_date'],
                'date_columns': ['list_date'],
                'unique_columns': ['ts_code'],
                'date_format': '%Y%m%d'
            },
            'macro_data': {
                'required_columns': ['date', 'value'],
                'numeric_columns': ['value'],
                'date_columns': ['date'],
                'unique_columns': ['date'],
                'date_format': '%Y-%m-%d'
            }
        }
        
        # 数据转换映射
        self.conversion_maps: Dict[str, Dict[str, str]] = {
            'stock_daily': {
                'trade_date': 'date',
                'vol': 'volume',
                'amount': 'amount',
                'pct_chg': 'change_percent'
            },
            'stock_basic': {
                'symbol': 'ts_code',
                'stock_code': 'ts_code',
                'stock_name': 'name',
                'industry_name': 'industry',
                'listing_date': 'list_date'
            }
        }
    
    def import_data(self, file_path: Union[str, Path], data_type: str = 'stock_daily', 
                   format: str = None, encoding: str = 'utf-8') -> Tuple[bool, pd.DataFrame, List[str]]:
        """
        导入数据
        
        Args:
            file_path: 文件路径
            data_type: 数据类型
            format: 数据格式，自动从文件扩展名推断
            encoding: 文件编码
            
        Returns:
            Tuple[bool, pd.DataFrame, List[str]]: (是否成功, 数据帧, 错误信息列表)
        """
        try:
            file_path = Path(file_path)
            
            # 验证文件是否存在
            if not file_path.exists():
                return False, pd.DataFrame(), [f"文件不存在: {file_path}"]
            
            # 验证文件大小
            max_size = config.MAX_FILE_SIZE
            if file_path.stat().st_size > max_size:
                return False, pd.DataFrame(), [f"文件过大，最大支持 {max_size / (1024 * 1024)}MB"]
            
            # 推断数据格式
            if format is None:
                format = file_path.suffix.lower()[1:]
                if format not in self.SUPPORTED_FORMATS:
                    return False, pd.DataFrame(), [f"不支持的文件格式: {format}"]
            
            # 验证数据类型
            if data_type not in self.SUPPORTED_DATA_TYPES:
                return False, pd.DataFrame(), [f"不支持的数据类型: {data_type}"]
            
            # 读取文件
            df = self._read_file(file_path, format, encoding)
            if df.empty:
                return False, pd.DataFrame(), ["文件内容为空"]
            
            # 数据转换
            df = self._convert_data(df, data_type)
            
            # 数据验证
            is_valid, errors = self._validate_data(df, data_type)
            if not is_valid:
                return False, df, errors
            
            logger.info(f"成功导入数据: {file_path}, 数据类型: {data_type}, 格式: {format}, 行数: {len(df)}")
            return True, df, []
        
        except Exception as e:
            error_msg = f"导入数据失败: {e}"
            logger.error(error_msg)
            return False, pd.DataFrame(), [error_msg]
    
    def _read_file(self, file_path: Path, format: str, encoding: str = 'utf-8') -> pd.DataFrame:
        """
        读取文件
        
        Args:
            file_path: 文件路径
            format: 数据格式
            encoding: 文件编码
            
        Returns:
            pd.DataFrame: 读取的数据帧
        """
        try:
            if format == 'csv':
                return pd.read_csv(file_path, encoding=encoding)
            
            elif format in ['json']:
                return pd.read_json(file_path, encoding=encoding)
            
            elif format in ['excel', 'xlsx', 'xls']:
                return pd.read_excel(file_path)
            
            else:
                raise ValueError(f"不支持的文件格式: {format}")
        
        except Exception as e:
            logger.error(f"读取文件失败: {e}")
            raise
    
    def _convert_data(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """
        转换数据格式
        
        Args:
            df: 数据帧
            data_type: 数据类型
            
        Returns:
            pd.DataFrame: 转换后的数据帧
        """
        try:
            # 列名映射转换
            if data_type in self.conversion_maps:
                df = df.rename(columns=self.conversion_maps[data_type])
            
            # 日期格式转换
            if data_type in self.validation_rules:
                date_columns = self.validation_rules[data_type].get('date_columns', [])
                date_format = self.validation_rules[data_type].get('date_format', '%Y-%m-%d')
                
                for col in date_columns:
                    if col in df.columns:
                        df[col] = pd.to_datetime(df[col], format=date_format, errors='coerce')
            
            # 数值类型转换
            if data_type in self.validation_rules:
                numeric_columns = self.validation_rules[data_type].get('numeric_columns', [])
                for col in numeric_columns:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # 排序
            if data_type in ['stock_daily', 'index_daily', 'macro_data']:
                if 'date' in df.columns:
                    df = df.sort_values('date')
            
            # 重置索引
            df = df.reset_index(drop=True)
            
            return df
        
        except Exception as e:
            logger.error(f"转换数据失败: {e}")
            raise
    
    def _validate_data(self, df: pd.DataFrame, data_type: str) -> Tuple[bool, List[str]]:
        """
        验证数据
        
        Args:
            df: 数据帧
            data_type: 数据类型
            
        Returns:
            Tuple[bool, List[str]]: (是否有效, 错误信息列表)
        """
        errors: List[str] = []
        
        # 获取验证规则
        if data_type not in self.validation_rules:
            return True, errors
        
        rules = self.validation_rules[data_type]
        
        # 1. 检查必需列
        required_columns = rules.get('required_columns', [])
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            errors.append(f"缺少必需列: {missing_columns}")
        
        # 2. 检查日期列
        date_columns = rules.get('date_columns', [])
        for col in date_columns:
            if col in df.columns:
                # 检查日期格式
                if df[col].isnull().any():
                    errors.append(f"日期列 {col} 包含无效日期格式")
        
        # 3. 检查数值列
        numeric_columns = rules.get('numeric_columns', [])
        for col in numeric_columns:
            if col in df.columns:
                if df[col].isnull().any():
                    errors.append(f"数值列 {col} 包含空值")
        
        # 4. 检查正数列
        positive_columns = rules.get('positive_columns', [])
        for col in positive_columns:
            if col in df.columns:
                if (df[col] < 0).any():
                    errors.append(f"正数列 {col} 包含负数")
        
        # 5. 检查唯一列
        unique_columns = rules.get('unique_columns', [])
        for col in unique_columns:
            if col in df.columns:
                if not df[col].is_unique:
                    errors.append(f"唯一列 {col} 包含重复值")
        
        # 6. 检查数据完整性
        if len(df) == 0:
            errors.append("数据为空")
        
        return len(errors) == 0, errors
    
    def export_data(self, df: pd.DataFrame, file_path: Union[str, Path], 
                   format: str = None, encoding: str = 'utf-8', 
                   data_type: str = 'stock_daily') -> Tuple[bool, List[str]]:
        """
        导出数据
        
        Args:
            df: 数据帧
            file_path: 文件路径
            format: 数据格式，自动从文件扩展名推断
            encoding: 文件编码
            data_type: 数据类型
            
        Returns:
            Tuple[bool, List[str]]: (是否成功, 错误信息列表)
        """
        try:
            file_path = Path(file_path)
            
            # 确保输出目录存在
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 推断数据格式
            if format is None:
                format = file_path.suffix.lower()[1:]
                if format not in self.SUPPORTED_FORMATS:
                    return False, [f"不支持的文件格式: {format}"]
            
            # 数据验证
            is_valid, errors = self._validate_data(df, data_type)
            if not is_valid:
                return False, [f"数据验证失败: {errors}"]
            
            # 导出数据
            self._write_file(df, file_path, format, encoding)
            
            logger.info(f"成功导出数据: {file_path}, 格式: {format}, 行数: {len(df)}")
            return True, []
        
        except Exception as e:
            error_msg = f"导出数据失败: {e}"
            logger.error(error_msg)
            return False, [error_msg]
    
    def _write_file(self, df: pd.DataFrame, file_path: Path, format: str, encoding: str = 'utf-8') -> None:
        """
        写入文件
        
        Args:
            df: 数据帧
            file_path: 文件路径
            format: 数据格式
            encoding: 文件编码
            
        Returns:
            None
        """
        try:
            if format == 'csv':
                df.to_csv(file_path, index=False, encoding=encoding)
            
            elif format in ['json']:
                df.to_json(file_path, orient='records', force_ascii=False, encoding=encoding)
            
            elif format in ['excel', 'xlsx']:
                df.to_excel(file_path, index=False)
            
            elif format == 'xls':
                df.to_excel(file_path, index=False, engine='openpyxl')
            
            else:
                raise ValueError(f"不支持的文件格式: {format}")
        
        except Exception as e:
            logger.error(f"写入文件失败: {e}")
            raise
    
    def convert_data_format(self, df: pd.DataFrame, from_format: str, to_format: str) -> pd.DataFrame:
        """
        转换数据格式
        
        Args:
            df: 数据帧
            from_format: 原始格式
            to_format: 目标格式
            
        Returns:
            pd.DataFrame: 转换后的数据帧
        """
        try:
            # 这里可以添加更复杂的数据格式转换逻辑
            return df.copy()
        
        except Exception as e:
            logger.error(f"转换数据格式失败: {e}")
            raise
    
    def validate_file(self, file_path: Union[str, Path], data_type: str = 'stock_daily', 
                     format: str = None, encoding: str = 'utf-8') -> Tuple[bool, List[str]]:
        """
        验证文件数据
        
        Args:
            file_path: 文件路径
            data_type: 数据类型
            format: 数据格式
            encoding: 文件编码
            
        Returns:
            Tuple[bool, List[str]]: (是否有效, 错误信息列表)
        """
        try:
            is_success, df, errors = self.import_data(file_path, data_type, format, encoding)
            if not is_success:
                return False, errors
            
            # 数据验证
            is_valid, validation_errors = self._validate_data(df, data_type)
            return is_valid, validation_errors
        
        except Exception as e:
            error_msg = f"验证文件失败: {e}"
            logger.error(error_msg)
            return False, [error_msg]
    
    def batch_import(self, directory_path: Union[str, Path], data_type: str = 'stock_daily', 
                    format: str = 'csv', encoding: str = 'utf-8') -> Dict[str, Tuple[bool, List[str]]]:
        """
        批量导入数据
        
        Args:
            directory_path: 目录路径
            data_type: 数据类型
            format: 数据格式
            encoding: 文件编码
            
        Returns:
            Dict[str, Tuple[bool, List[str]]]: 导入结果，键为文件名，值为(是否成功, 错误信息列表)
        """
        results = {}
        directory_path = Path(directory_path)
        
        try:
            # 遍历目录中的文件
            for file_path in directory_path.glob(f"*.{format}"):
                file_name = file_path.name
                is_success, _, errors = self.import_data(file_path, data_type, format, encoding)
                results[file_name] = (is_success, errors)
            
            logger.info(f"批量导入完成，共处理 {len(results)} 个文件")
            return results
        
        except Exception as e:
            error_msg = f"批量导入失败: {e}"
            logger.error(error_msg)
            results['batch_error'] = (False, [error_msg])
            return results
    
    def get_supported_formats(self) -> List[str]:
        """
        获取支持的数据格式
        
        Returns:
            List[str]: 支持的数据格式列表
        """
        return list(self.SUPPORTED_FORMATS)
    
    def get_supported_data_types(self) -> List[str]:
        """
        获取支持的数据类型
        
        Returns:
            List[str]: 支持的数据类型列表
        """
        return list(self.SUPPORTED_DATA_TYPES)
    
    def get_validation_rules(self, data_type: str) -> Optional[Dict[str, Any]]:
        """
        获取数据验证规则
        
        Args:
            data_type: 数据类型
            
        Returns:
            Optional[Dict[str, Any]]: 数据验证规则
        """
        return self.validation_rules.get(data_type)

# 创建全局数据导入/导出管理器实例
data_import_export_manager = DataImportExportManager()

if __name__ == "__main__":
    # 测试数据导入/导出管理器
    manager = DataImportExportManager()
    
    # 测试获取支持的格式和数据类型
    print(f"支持的数据格式: {manager.get_supported_formats()}")
    print(f"支持的数据类型: {manager.get_supported_data_types()}")
    
    # 测试数据验证规则
    print(f"股票日线数据验证规则: {manager.get_validation_rules('stock_daily')}")
    
    # 测试数据验证
    # 创建测试数据
    test_data = pd.DataFrame({
        'date': ['2023-01-01', '2023-01-02', '2023-01-03'],
        'open': [10.0, 10.5, 11.0],
        'high': [10.2, 10.7, 11.2],
        'low': [9.8, 10.3, 10.8],
        'close': [10.1, 10.6, 11.1],
        'volume': [1000000, 1500000, 2000000]
    })
    
    is_valid, errors = manager._validate_data(test_data, 'stock_daily')
    print(f"测试数据验证结果: {is_valid}, 错误: {errors}")
    
    # 测试数据导出
    # result, errors = manager.export_data(test_data, 'test_export.csv', format='csv')
    # print(f"导出结果: {result}, 错误: {errors}")
    
    # 测试数据导入
    # result, df, errors = manager.import_data('test_export.csv', data_type='stock_daily')
    # print(f"导入结果: {result}, 行数: {len(df)}, 错误: {errors}")
