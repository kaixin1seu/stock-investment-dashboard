#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API密钥管理器
用于安全存储和管理各种数据源的API密钥
"""

import os
import re
import sys
from pathlib import Path
from typing import Dict, Optional, Tuple, Set
import logging
from datetime import datetime, timedelta

# 导入配置和日志
from src.config import config
from src.utils.logger import setup_logger

# 设置日志记录器
logger = setup_logger(name='api_key_manager', level=logging.INFO)

class APIKeyManager:
    """
    API密钥管理器，用于安全存储和管理各种数据源的API密钥
    """
    
    # 支持的数据源列表
    SUPPORTED_DATA_SOURCES: Set[str] = {
        'tushare', 'akshare', 'baostock', 'eastmoney', 'sina', 'yahoo'
    }
    
    # API密钥格式正则表达式
    KEY_PATTERNS: Dict[str, str] = {
        'tushare': r'^[a-f0-9]{40,100}$',
        'akshare': r'^[a-zA-Z0-9]{32,128}$',
        'baostock': r'^[a-zA-Z0-9]{20,60}$',
        'eastmoney': r'^[a-zA-Z0-9]{20,60}$',
        'sina': r'^[a-zA-Z0-9]{20,60}$',
        'yahoo': r'^[a-zA-Z0-9]{20,60}$'
    }
    
    def __init__(self):
        """
        初始化API密钥管理器
        """
        # 密钥存储路径
        self.key_storage_path = Path(config.BASE_DIR) / '.keys' / 'api_keys.env'
        self.key_storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 密钥缓存
        self.keys_cache: Dict[str, Dict[str, any]] = {}
        
        # 加载密钥
        self._load_keys()
        
        # 密钥验证结果
        self.validation_results: Dict[str, bool] = {}
        
    def _load_keys(self):
        """
        从存储中加载API密钥
        """
        try:
            if self.key_storage_path.exists():
                with open(self.key_storage_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            if '=' in line:
                                key, value = line.split('=', 1)
                                key = key.strip()
                                value = value.strip()
                                
                                # 解析密钥信息
                                if '_TOKEN' in key or '_KEY' in key or '_SECRET' in key:
                                    # 提取数据源名称
                                    source = key.split('_')[0].lower()
                                    if source in self.SUPPORTED_DATA_SOURCES:
                                        # 检查是否加密
                                        is_encrypted = value.startswith('enc:')
                                        
                                        if is_encrypted:
                                            # 解密密钥
                                            decrypted_value = config.decrypt_sensitive_data(value[4:])
                                            self.keys_cache[source] = {
                                                'key': decrypted_value,
                                                'encrypted_key': value,
                                                'last_checked': datetime.now(),
                                                'is_encrypted': True,
                                                'source': source,
                                                'key_type': key
                                            }
                                        else:
                                            # 加密并存储
                                            encrypted_value = config.encrypt_sensitive_data(value)
                                            self.keys_cache[source] = {
                                                'key': value,
                                                'encrypted_key': encrypted_value,
                                                'last_checked': datetime.now(),
                                                'is_encrypted': False,
                                                'source': source,
                                                'key_type': key
                                            }
                                            # 保存加密后的密钥
                                            self._save_keys()
            else:
                # 初始化空的密钥存储文件
                with open(self.key_storage_path, 'w', encoding='utf-8') as f:
                    f.write("# API Keys Configuration\n")
                    f.write("# Format: SOURCE_TOKEN=enc:encrypted_key\n")
                    f.write("# Example: TUSHARE_TOKEN=enc:your_encrypted_key\n")
                    f.write("\n")
        except Exception as e:
            logger.error(f"加载API密钥失败: {e}")
    
    def _save_keys(self):
        """
        保存API密钥到存储
        """
        try:
            with open(self.key_storage_path, 'w', encoding='utf-8') as f:
                f.write("# API Keys Configuration\n")
                f.write("# Format: SOURCE_TOKEN=enc:encrypted_key\n")
                f.write("# Example: TUSHARE_TOKEN=enc:your_encrypted_key\n")
                f.write("\n")
                
                for source, key_info in self.keys_cache.items():
                    f.write(f"{key_info['key_type']}={key_info['encrypted_key']}\n")
        except Exception as e:
            logger.error(f"保存API密钥失败: {e}")
    
    def set_key(self, source: str, key: str, key_type: str = None) -> bool:
        """
        设置API密钥
        
        Args:
            source: 数据源名称
            key: API密钥
            key_type: 密钥类型，默认为SOURCE_TOKEN
            
        Returns:
            是否成功设置密钥
        """
        try:
            if source not in self.SUPPORTED_DATA_SOURCES:
                logger.error(f"不支持的数据源: {source}")
                return False
            
            # 验证密钥格式
            if not self._validate_key_format(source, key):
                logger.error(f"密钥格式无效: {source}")
                return False
            
            # 确定密钥类型
            if key_type is None:
                key_type = f"{source.upper()}_TOKEN"
            
            # 加密密钥
            encrypted_key = config.encrypt_sensitive_data(key)
            
            # 更新密钥缓存
            self.keys_cache[source] = {
                'key': key,
                'encrypted_key': encrypted_key,
                'last_checked': datetime.now(),
                'is_encrypted': True,
                'source': source,
                'key_type': key_type
            }
            
            # 保存密钥
            self._save_keys()
            
            # 验证密钥有效性
            self.validate_key(source)
            
            logger.info(f"成功设置{source}的API密钥")
            return True
        except Exception as e:
            logger.error(f"设置API密钥失败: {e}")
            return False
    
    def get_key(self, source: str) -> Optional[str]:
        """
        获取API密钥
        
        Args:
            source: 数据源名称
            
        Returns:
            API密钥，如果不存在则返回None
        """
        try:
            if source in self.keys_cache:
                # 验证密钥是否有效
                if self.validate_key(source):
                    return self.keys_cache[source]['key']
                else:
                    logger.warning(f"{source}的API密钥无效")
                    return None
            
            # 尝试从环境变量获取
            env_key = f"{source.upper()}_TOKEN"
            if env_key in os.environ:
                env_value = os.environ[env_key]
                # 验证密钥格式
                if self._validate_key_format(source, env_value):
                    # 保存到缓存
                    self.set_key(source, env_value)
                    return env_value
            
            # 尝试从配置获取
            if hasattr(config, env_key):
                config_value = getattr(config, env_key)
                if config_value:
                    # 验证密钥格式
                    if self._validate_key_format(source, config_value):
                        # 保存到缓存
                        self.set_key(source, config_value)
                        return config_value
            
            logger.warning(f"未找到{source}的API密钥")
            return None
        except Exception as e:
            logger.error(f"获取API密钥失败: {e}")
            return None
    
    def _validate_key_format(self, source: str, key: str) -> bool:
        """
        验证密钥格式
        
        Args:
            source: 数据源名称
            key: API密钥
            
        Returns:
            密钥格式是否有效
        """
        if source not in self.KEY_PATTERNS:
            logger.warning(f"未定义{source}的密钥格式规则")
            return True
        
        pattern = self.KEY_PATTERNS[source]
        if re.match(pattern, key):
            return True
        else:
            logger.warning(f"{source}的密钥格式无效: {key}")
            return False
    
    def validate_key(self, source: str) -> bool:
        """
        验证API密钥的有效性
        
        Args:
            source: 数据源名称
            
        Returns:
            密钥是否有效
        """
        try:
            if source not in self.keys_cache:
                return False
            
            # 检查密钥是否过期（超过30天未验证）
            last_checked = self.keys_cache[source]['last_checked']
            if (datetime.now() - last_checked).days > 30:
                # 验证密钥有效性
                is_valid = self._test_key_validity(source)
                self.keys_cache[source]['last_checked'] = datetime.now()
                self.validation_results[source] = is_valid
                return is_valid
            
            # 返回上次验证结果
            return self.validation_results.get(source, True)
        except Exception as e:
            logger.error(f"验证API密钥失败: {e}")
            return False
    
    def _test_key_validity(self, source: str) -> bool:
        """
        测试API密钥的有效性
        
        Args:
            source: 数据源名称
            
        Returns:
            密钥是否有效
        """
        try:
            if source == 'tushare':
                # 测试Tushare API密钥有效性
                import tushare as ts
                
                key = self.keys_cache[source]['key']
                api = ts.pro_api(key)
                
                # 发送一个简单的请求来测试密钥
                api.stock_basic(limit=1)
                return True
            
            # 其他数据源的测试方法可以在这里添加
            elif source == 'akshare':
                # Akshare不需要API密钥
                return True
            
            elif source == 'baostock':
                # Baostock不需要API密钥
                return True
            
            elif source in ['eastmoney', 'sina', 'yahoo']:
                # 这些数据源不需要API密钥
                return True
            
            return True
        except Exception as e:
            logger.error(f"测试{source}的API密钥失败: {e}")
            return False
    
    def remove_key(self, source: str) -> bool:
        """
        删除API密钥
        
        Args:
            source: 数据源名称
            
        Returns:
            是否成功删除密钥
        """
        try:
            if source in self.keys_cache:
                del self.keys_cache[source]
                if source in self.validation_results:
                    del self.validation_results[source]
                
                # 保存更改
                self._save_keys()
                logger.info(f"成功删除{source}的API密钥")
                return True
            
            logger.warning(f"未找到{source}的API密钥")
            return False
        except Exception as e:
            logger.error(f"删除API密钥失败: {e}")
            return False
    
    def list_keys(self) -> Dict[str, Dict[str, any]]:
        """
        列出所有API密钥
        
        Returns:
            密钥信息字典
        """
        result = {}
        for source, info in self.keys_cache.items():
            result[source] = {
                'source': source,
                'is_encrypted': info['is_encrypted'],
                'last_checked': info['last_checked'],
                'is_valid': self.validation_results.get(source, True),
                'key_type': info['key_type']
            }
        return result
    
    def rotate_key(self, source: str, new_key: str) -> bool:
        """
        轮换API密钥
        
        Args:
            source: 数据源名称
            new_key: 新的API密钥
            
        Returns:
            是否成功轮换密钥
        """
        try:
            # 验证新密钥
            if not self._validate_key_format(source, new_key):
                return False
            
            # 保存旧密钥（用于回滚）
            old_key = None
            if source in self.keys_cache:
                old_key = self.keys_cache[source]['key']
            
            # 设置新密钥
            if self.set_key(source, new_key):
                # 验证新密钥
                if self.validate_key(source):
                    logger.info(f"成功轮换{source}的API密钥")
                    return True
                else:
                    # 新密钥无效，回滚到旧密钥
                    if old_key:
                        self.set_key(source, old_key)
                    logger.error(f"新的{source}API密钥无效，已回滚到旧密钥")
                    return False
            
            return False
        except Exception as e:
            logger.error(f"轮换API密钥失败: {e}")
            return False
    
    def get_key_status(self, source: str) -> Dict[str, any]:
        """
        获取API密钥状态
        
        Args:
            source: 数据源名称
            
        Returns:
            密钥状态字典
        """
        status = {
            'source': source,
            'exists': source in self.keys_cache,
            'is_valid': False,
            'last_checked': None,
            'is_encrypted': False,
            'key_type': None
        }
        
        if source in self.keys_cache:
            status['is_valid'] = self.validate_key(source)
            status['last_checked'] = self.keys_cache[source]['last_checked']
            status['is_encrypted'] = self.keys_cache[source]['is_encrypted']
            status['key_type'] = self.keys_cache[source]['key_type']
        
        return status

# 创建全局API密钥管理器实例
api_key_manager = APIKeyManager()

if __name__ == "__main__":
    # 测试API密钥管理器
    manager = APIKeyManager()
    
    # 测试设置密钥
    # manager.set_key('tushare', 'your_tushare_token_here')
    
    # 测试获取密钥
    tushare_key = manager.get_key('tushare')
    print(f"Tushare Key: {tushare_key}")
    
    # 测试列出密钥
    keys = manager.list_keys()
    print("API Keys:")
    for source, info in keys.items():
        print(f"  {source}: {info}")
    
    # 测试密钥状态
    status = manager.get_key_status('tushare')
    print(f"Tushare Key Status: {status}")
