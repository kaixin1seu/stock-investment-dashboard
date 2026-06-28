#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
错误报告模块
用于捕获和处理全局异常，并生成详细的错误报告
创建时间：2026-01-10
作者：AI助手
"""

import traceback
import logging
import sys
import os
from datetime import datetime
from typing import Dict, Any, List
import platform

# 设置日志记录器
logger = logging.getLogger('error_reporter')

class ErrorReporter:
    """
    错误报告类，用于捕获和处理全局异常
    """
    
    def __init__(self):
        """
        初始化错误报告器
        """
        self.logger = logging.getLogger('error_reporter')
        self.logger.info("错误报告器已初始化")
        
        # 注册全局异常处理器
        sys.excepthook = self.global_exception_handler
        
        self.error_history: List[Dict[str, Any]] = []
    
    def global_exception_handler(self, exc_type, exc_value, exc_traceback):
        """
        全局异常处理函数
        """
        # 确保标准日志仍然输出
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        
        try:
            # 生成错误报告
            error_report = self.generate_error_report(exc_type, exc_value, exc_traceback)
            
            # 记录错误报告
            self.log_error_report(error_report)
            
            # 保存错误报告到文件
            self.save_error_report(error_report)
            
            # 添加到错误历史
            self.error_history.append(error_report)
            
            # 限制错误历史记录数量
            if len(self.error_history) > 100:
                self.error_history = self.error_history[-100:]
                
        except Exception as e:
            self.logger.error(f"处理全局异常时发生错误: {e}")
    
    def generate_error_report(self, exc_type, exc_value, exc_traceback) -> Dict[str, Any]:
        """
        生成详细的错误报告
        """
        # 获取异常堆栈信息
        stack_trace = ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        
        # 获取异常类型和消息
        exception_type = exc_type.__name__ if exc_type else 'Unknown'
        exception_message = str(exc_value) if exc_value else 'No message'
        
        # 获取系统信息
        system_info = {
            'platform': platform.platform(),
            'python_version': platform.python_version(),
            'python_build': platform.python_build(),
            'architecture': platform.architecture(),
            'processor': platform.processor(),
            'os_name': os.name,
            'pid': os.getpid(),
            'cwd': os.getcwd()
        }
        
        # 获取环境变量（安全过滤）
        safe_env_vars = ['PYTHONPATH', 'PYTHONIOENCODING', 'PYTHONUTF8', 'PATH']
        env_info = {var: os.environ.get(var, '') for var in safe_env_vars}
        
        # 生成错误报告
        error_report = {
            'timestamp': datetime.now().isoformat(),
            'error_id': f"error_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
            'exception': {
                'type': exception_type,
                'message': exception_message,
                'stack_trace': stack_trace
            },
            'system': system_info,
            'environment': env_info,
            'python_path': sys.path,
            'is_fatal': self._is_fatal_error(exc_type)
        }
        
        return error_report
    
    def _is_fatal_error(self, exc_type) -> bool:
        """
        判断是否为致命错误
        """
        fatal_error_types = [
            SystemExit, KeyboardInterrupt,  # 这些通常是用户主动操作，不算致命错误
            MemoryError, SystemError, RuntimeError, ImportError,
            NameError, AttributeError, TypeError, ValueError,
            FileNotFoundError, PermissionError, OSError
        ]
        
        # 排除非致命错误类型
        if exc_type in [SystemExit, KeyboardInterrupt]:
            return False
        
        return any(issubclass(exc_type, fatal_type) for fatal_type in fatal_error_types)
    
    def log_error_report(self, error_report: Dict[str, Any]):
        """
        记录错误报告到日志
        """
        try:
            error_level = logging.ERROR if error_report['is_fatal'] else logging.WARNING
            
            self.logger.log(error_level, f"错误报告 ID: {error_report['error_id']}")
            self.logger.log(error_level, f"异常类型: {error_report['exception']['type']}")
            self.logger.log(error_level, f"异常消息: {error_report['exception']['message']}")
            self.logger.log(error_level, f"是否致命: {'是' if error_report['is_fatal'] else '否'}")
            self.logger.log(error_level, f"系统平台: {error_report['system']['platform']}")
            self.logger.log(error_level, f"Python版本: {error_report['system']['python_version']}")
            self.logger.log(error_level, f"异常堆栈:\n{error_report['exception']['stack_trace']}")
            
        except Exception as e:
            self.logger.error(f"记录错误报告失败: {e}")
    
    def save_error_report(self, error_report: Dict[str, Any]):
        """
        保存错误报告到文件
        """
        try:
            # 创建错误报告目录
            error_dir = os.path.join(os.getcwd(), 'logs', 'errors')
            os.makedirs(error_dir, exist_ok=True)
            
            # 生成文件名
            error_file = os.path.join(error_dir, f"{error_report['error_id']}.log")
            
            # 写入错误报告
            with open(error_file, 'w', encoding='utf-8') as f:
                f.write("# 错误报告\n\n")
                f.write(f"错误ID: {error_report['error_id']}\n")
                f.write(f"发生时间: {error_report['timestamp']}\n")
                f.write(f"异常类型: {error_report['exception']['type']}\n")
                f.write(f"异常消息: {error_report['exception']['message']}\n")
                f.write(f"是否致命: {'是' if error_report['is_fatal'] else '否'}\n\n")
                
                f.write("# 系统信息\n")
                for key, value in error_report['system'].items():
                    f.write(f"{key}: {value}\n")
                f.write("\n")
                
                f.write("# 环境变量\n")
                for key, value in error_report['environment'].items():
                    f.write(f"{key}: {value}\n")
                f.write("\n")
                
                f.write("# Python路径\n")
                for path in error_report['python_path']:
                    f.write(f"- {path}\n")
                f.write("\n")
                
                f.write("# 异常堆栈\n")
                f.write(error_report['exception']['stack_trace'])
            
            self.logger.info(f"错误报告已保存到: {error_file}")
            
        except Exception as e:
            self.logger.error(f"保存错误报告失败: {e}")
    
    def get_error_summary(self) -> Dict[str, Any]:
        """
        获取错误摘要信息
        """
        try:
            total_errors = len(self.error_history)
            fatal_errors = sum(1 for error in self.error_history if error['is_fatal'])
            non_fatal_errors = total_errors - fatal_errors
            
            # 获取最近的几个错误
            recent_errors = self.error_history[-10:]
            
            error_summary = {
                'total_errors': total_errors,
                'fatal_errors': fatal_errors,
                'non_fatal_errors': non_fatal_errors,
                'recent_errors': recent_errors,
                'last_error_time': recent_errors[-1]['timestamp'] if recent_errors else None
            }
            
            return error_summary
            
        except Exception as e:
            self.logger.error(f"获取错误摘要失败: {e}")
            return {
                'total_errors': 0,
                'fatal_errors': 0,
                'non_fatal_errors': 0,
                'recent_errors': [],
                'last_error_time': None
            }
    
    def clear_error_history(self):
        """
        清除错误历史记录
        """
        self.error_history.clear()
        self.logger.info("错误历史记录已清除")

# 单例模式
_error_reporter_instance = None

def get_error_reporter() -> ErrorReporter:
    """
    获取错误报告器实例（单例模式）
    """
    global _error_reporter_instance
    if _error_reporter_instance is None:
        _error_reporter_instance = ErrorReporter()
    return _error_reporter_instance

# 导出装饰器，用于捕获函数异常
def catch_exceptions(func):
    """
    装饰器，用于捕获函数异常并生成错误报告
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # 获取当前异常信息
            exc_type, exc_value, exc_traceback = sys.exc_info()
            
            # 生成并记录错误报告
            error_reporter = get_error_reporter()
            error_report = error_reporter.generate_error_report(exc_type, exc_value, exc_traceback)
            error_reporter.log_error_report(error_report)
            error_reporter.save_error_report(error_report)
            
            # 重新抛出异常，确保程序流程正常
            raise
    
    return wrapper

if __name__ == "__main__":
    # 测试错误报告器
    error_reporter = ErrorReporter()
    
    # 测试生成错误报告
    try:
        1 / 0
    except Exception as e:
        exc_type, exc_value, exc_traceback = sys.exc_info()
        error_report = error_reporter.generate_error_report(exc_type, exc_value, exc_traceback)
        print(f"错误报告 ID: {error_report['error_id']}")
        print(f"异常类型: {error_report['exception']['type']}")
        print(f"异常消息: {error_report['exception']['message']}")
        print(f"是否致命: {'是' if error_report['is_fatal'] else '否'}")
        print(f"错误报告已生成")
        
    # 测试全局异常处理
    print("\n测试全局异常处理...")
    print("将执行 1 / 0 来触发异常")
    print("请查看日志输出")
    
    # 触发异常，应该被全局异常处理器捕获
    # 注意：这里不会执行到，因为异常会终止程序
    # 1 / 0
