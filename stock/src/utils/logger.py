import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
import sys
import re
from typing import Dict, Any, Optional
from pathlib import Path

from src.config import Config

"""
统一日志配置
与配置管理系统集成，支持结构化日志
"""

class SensitiveInfoFilter(logging.Filter):
    """
    敏感信息过滤器，用于过滤日志中的敏感信息
    """
    def __init__(self, sensitive_keys=None):
        super().__init__()
        # 敏感关键词列表
        self.sensitive_keys = sensitive_keys or {
            'TUSHARE_TOKEN', 'API_KEY', 'PASSWORD', 'SECRET', 'KEY', 'TOKEN',
            'PASSWORD', 'PASS', 'ACCESS_KEY', 'SECRET_KEY', 'AK', 'SK',
            'ENCRYPTION_KEY', 'AUTH_TOKEN', 'BEARER_TOKEN', 'JWT_TOKEN'
        }
        # 编译正则表达式，用于匹配敏感信息
        self.patterns = {
            # Tushare Token 格式: 40位以上的十六进制字符串
            'tushare_token': re.compile(r'[a-f0-9]{40,100}'),
            # 一般API密钥格式: 包含字母和数字的长字符串
            'api_key': re.compile(r'[a-zA-Z0-9]{32,128}'),
            # 加密的敏感数据格式: enc:开头的字符串
            'encrypted_data': re.compile(r'enc:[a-zA-Z0-9+/=]{40,}'),
            # 环境变量中的敏感值格式: KEY=value
            'env_sensitive': re.compile(r'(' + '|'.join(self.sensitive_keys) + r')\s*=\s*[^\s]+')
        }
    
    def filter(self, record):
        """
        过滤日志记录中的敏感信息
        """
        if hasattr(record, 'msg') and isinstance(record.msg, str):
            # 替换消息中的敏感关键词
            record.msg = self._redact_sensitive_info(record.msg)
        
        # 处理args中的敏感信息
        if hasattr(record, 'args') and isinstance(record.args, tuple):
            record.args = tuple(
                self._redact_sensitive_info(arg) if isinstance(arg, str) else arg
                for arg in record.args
            )
        
        return True
    
    def _redact_sensitive_info(self, text):
        """
        替换文本中的敏感信息
        """
        if not isinstance(text, str):
            return text
        
        # 替换敏感关键词
        for key in self.sensitive_keys:
            if key in text:
                text = text.replace(key, f'***{key}***')
        
        # 替换敏感值
        for name, pattern in self.patterns.items():
            text = pattern.sub('***REDACTED***', text)
        
        return text

class StructuredFormatter(logging.Formatter):
    """
    结构化日志格式化器，支持输出JSON格式日志
    """
    def __init__(self, fmt=None, datefmt=None, style='%', validate=True, json_indent=None):
        super().__init__(fmt, datefmt, style, validate)
        self.json_indent = json_indent
    
    def format(self, record):
        """
        格式化日志记录为结构化格式
        """
        # 调用父类format获取基本信息
        message = super().format(record)
        
        # 构建结构化日志
        structured_log = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'file': record.filename,
            'line': record.lineno,
            'function': record.funcName,
            'message': message
        }
        
        # 添加自定义字段
        for key in dir(record):
            if key not in {'args', 'asctime', 'created', 'exc_info', 'exc_text', 'filename',
                          'funcName', 'levelname', 'levelno', 'lineno', 'module',
                          'msecs', 'message', 'msg', 'name', 'pathname', 'process',
                          'processName', 'relativeCreated', 'stack_info', 'thread',
                          'threadName', 'taskName'} and not key.startswith('_'):
                structured_log[key] = getattr(record, key)
        
        # 如果有异常信息，添加异常详情
        if record.exc_info:
            structured_log['exception'] = self.formatException(record.exc_info)
        
        if record.stack_info:
            structured_log['stack_info'] = self.formatStack(record.stack_info)
        
        # 返回结构化字符串（这里简化处理，实际应用中可以使用json.dumps）
        return str(structured_log)

def setup_logger(name, log_file=None, level=None, log_rotation=None, log_backup_count=None):
    """
    设置日志记录器
    
    参数：
    name: 日志记录器名称
    log_file: 日志文件路径，如果为None则使用配置中的默认值
    level: 日志级别，默认为配置中的值
    log_rotation: 日志轮转类型，可选'size'或时间单位（如'midnight'），默认为配置中的值
    log_backup_count: 日志备份数量，默认为配置中的值
    
    返回：
    配置好的日志记录器
    """
    # 获取配置
    config = Config.get_instance()
    
    # 使用配置中的默认值
    if level is None:
        level = getattr(logging, config.LOG_LEVEL.upper())
    
    if log_file is None:
        log_file = str(config.LOG_FILE)
    
    if log_rotation is None:
        log_rotation = config.LOG_ROTATION
    
    if log_backup_count is None:
        log_backup_count = config.LOG_BACKUP_COUNT
    
    # 创建日志记录器
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 避免重复添加处理器
    if not logger.handlers:
        # 创建敏感信息过滤器
        sensitive_filter = SensitiveInfoFilter()
        
        # 创建格式化器，支持更详细的日志格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s() - %(message)s'
        )
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.addFilter(sensitive_filter)  # 添加敏感信息过滤器
        logger.addHandler(console_handler)
        
        # 确保日志目录存在
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 确定日志轮转类型
        # 注意：在 Windows 多线程环境下，按时间轮转的 TimedRotatingFileHandler
        # 会因为 os.rename 文件被占用而抛 PermissionError，并触发 logging 错误处理
        # 死循环（错误信息再次写日志→再次轮转→再次失败），严重时会拖垮应用。
        # 因此统一改用按大小轮转的 RotatingFileHandler，它在 Windows 上更稳定。
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=50*1024*1024,  # 50MB
            backupCount=log_backup_count,
            encoding='utf-8',
            delay=True  # 延迟打开文件，避免初始化时的文件锁竞争
        )

        file_handler.setFormatter(formatter)
        file_handler.addFilter(sensitive_filter)  # 添加敏感信息过滤器
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name, log_file=None, level=None):
    """
    获取或创建日志记录器
    
    参数：
    name: 日志记录器名称
    log_file: 日志文件路径，如果为None则使用配置中的默认值
    level: 日志级别，默认为配置中的值
    
    返回：
    配置好的日志记录器
    """
    return setup_logger(name, log_file, level)

def cleanup_loggers():
    """
    清理所有日志记录器的资源
    """
    for logger_name in list(logging.Logger.manager.loggerDict.keys()):
        logger = logging.getLogger(logger_name)
        # 移除并关闭所有处理器
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()
    logging.shutdown()
    
    # 使用日志记录器记录日志清理信息
    temp_logger = logging.getLogger('cleanup_logger')
    temp_logger.setLevel(logging.INFO)
    temp_handler = logging.StreamHandler()
    temp_handler.setFormatter(logging.Formatter('%(message)s'))
    temp_logger.addHandler(temp_handler)
    temp_logger.info("日志资源已清理")
    
    # 清理临时日志记录器
    for handler in temp_logger.handlers[:]:
        temp_logger.removeHandler(handler)
        handler.close()

def get_formatter(format_type='default'):
    """
    获取日志格式化器
    
    参数：
    format_type: 格式化器类型，可选'default'或'structured'
    
    返回：
    日志格式化器
    """
    if format_type == 'structured':
        return StructuredFormatter()
    else:
        return logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s() - %(message)s'
        )

# 创建默认日志记录器
default_logger = get_logger('stock_quant')

# 创建特定模块的日志记录器
data_logger = get_logger('stock_quant.data')
model_logger = get_logger('stock_quant.model')
visualization_logger = get_logger('stock_quant.visualization')
spider_logger = get_logger('stock_quant.spider')
processor_logger = get_logger('stock_quant.processor')
state_logger = get_logger('stock_quant.state')
config_logger = get_logger('stock_quant.config')
error_logger = get_logger('stock_quant.error')

# 导出日志常量
LOG_LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL
}

__all__ = [
    'setup_logger',
    'get_logger',
    'cleanup_loggers',
    'get_formatter',
    'default_logger',
    'data_logger',
    'model_logger',
    'visualization_logger',
    'spider_logger',
    'processor_logger',
    'state_logger',
    'config_logger',
    'error_logger',
    'LOG_LEVELS',
    'StructuredFormatter',
    'SensitiveInfoFilter'
]
