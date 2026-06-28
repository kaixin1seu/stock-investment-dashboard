"""
生成原因：数据服务层，提供统一的缓存管理
关键信息：三级缓存（内存、Redis、磁盘）、TTL管理、缓存统计
"""

from typing import Any, Optional, Dict
from datetime import datetime, timedelta
import hashlib
import json
import logging

logger = logging.getLogger(__name__)

class CacheService:
    """
    统一缓存服务
    三级缓存策略：
    1. L1: 内存缓存（最快，用于频繁访问的小数据）
    2. L2: Redis缓存（快，支持分布式）
    3. L3: 磁盘缓存（慢，用于持久化）
    """
    
    # 缓存键前缀
    PREFIXES = {
        'realtime': 'stock:realtime:',
        'history': 'stock:history:',
        'indicators': 'stock:indicators:',
        'indices': 'market:indices:',
        'sectors': 'market:sectors:',
    }
    
    # TTL配置（秒）
    TTL_CONFIG = {
        'realtime': 5,        # 实时数据：5秒
        'history': 3600,       # 历史数据：1小时
        'indicators': 600,     # 技术指标：10分钟
        'indices': 5,          # 指数数据：5秒
        'sectors': 60,         # 板块数据：1分钟
    }
    
    def __init__(self):
        """初始化缓存服务"""
        self.memory_cache: Dict[str, tuple] = {}  # {key: (data, expire_time)}
        self.cache_stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'memory_hits': 0,
            'redis_hits': 0,
            'disk_hits': 0
        }
        
        # TODO: 初始化Redis客户端
        self.redis_client = None
        
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """
        生成缓存键
        
        Args:
            prefix: 键前缀
            *args: 位置参数
            **kwargs: 关键字参数
        
        Returns:
            缓存键
        """
        # 创建参数字典
        param_str = json.dumps({
            'args': args,
            'kwargs': kwargs
        }, sort_keys=True, default=str)
        
        # 生成哈希值
        hash_value = hashlib.md5(param_str.encode()).hexdigest()[:16]
        
        return f"{prefix}{hash_value}"
    
    def _is_expired(self, expire_time: Optional[datetime]) -> bool:
        """检查缓存是否过期"""
        if expire_time is None:
            return False
        return datetime.now() > expire_time
    
    def get(self, cache_type: str, *args, **kwargs) -> Optional[Any]:
        """
        获取缓存数据（三级缓存）
        
        Args:
            cache_type: 缓存类型（realtime/history/indicators等）
            *args: 缓存键参数
            **kwargs: 缓存键参数
        
        Returns:
            缓存数据（如果存在且未过期）
        """
        prefix = self.PREFIXES.get(cache_type, 'default:')
        key = self._generate_key(prefix, *args, **kwargs)
        
        # L1: 尝试从内存缓存获取
        if key in self.memory_cache:
            data, expire_time = self.memory_cache[key]
            if not self._is_expired(expire_time):
                self.cache_stats['hits'] += 1
                self.cache_stats['memory_hits'] += 1
                logger.debug(f"内存缓存命中: {key}")
                return data
            else:
                # 过期，删除
                del self.memory_cache[key]
        
        # L2: 尝试从Redis获取
        # TODO: 实现Redis缓存
        
        # L3: 尝试从磁盘获取
        # TODO: 实现磁盘缓存
        
        # 未命中
        self.cache_stats['misses'] += 1
        logger.debug(f"缓存未命中: {key}")
        return None
    
    def set(self, cache_type: str, data: Any, *args, **kwargs, ttl: Optional[int] = None):
        """
        设置缓存数据（三级缓存）
        
        Args:
            cache_type: 缓存类型
            data: 要缓存的数据
            *args: 缓存键参数
            **kwargs: 缓存键参数
            ttl: 过期时间（秒），默认使用配置值
        """
        prefix = self.PREFIXES.get(cache_type, 'default:')
        key = self._generate_key(prefix, *args, **kwargs)
        
        # 使用配置的TTL
        if ttl is None:
            ttl = self.TTL_CONFIG.get(cache_type, 300)  # 默认5分钟
        
        # 计算过期时间
        expire_time = datetime.now() + timedelta(seconds=ttl)
        
        # L1: 存入内存缓存
        self.memory_cache[key] = (data, expire_time)
        
        # L2: 存入Redis
        # TODO: 实现Redis缓存
        
        # L3: 存入磁盘
        # TODO: 实现磁盘缓存
        
        self.cache_stats['sets'] += 1
        logger.debug(f"缓存已设置: {key}, TTL={ttl}秒")
    
    def delete(self, cache_type: str, *args, **kwargs):
        """
        删除缓存数据
        
        Args:
            cache_type: 缓存类型
            *args: 缓存键参数
            **kwargs: 缓存键参数
        """
        prefix = self.PREFIXES.get(cache_type, 'default:')
        key = self._generate_key(prefix, *args, **kwargs)
        
        # 从内存缓存删除
        if key in self.memory_cache:
            del self.memory_cache[key]
        
        # 从Redis删除
        # TODO: 实现Redis删除
        
        # 从磁盘删除
        # TODO: 实现磁盘删除
        
        self.cache_stats['deletes'] += 1
        logger.debug(f"缓存已删除: {key}")
    
    def clear(self, cache_type: Optional[str] = None):
        """
        清除缓存
        
        Args:
            cache_type: 缓存类型（None表示清除所有）
        """
        if cache_type is None:
            # 清除所有缓存
            self.memory_cache.clear()
            logger.info("已清除所有缓存")
        else:
            # 清除指定类型的缓存
            prefix = self.PREFIXES.get(cache_type, 'default:')
            keys_to_delete = [k for k in self.memory_cache.keys() if k.startswith(prefix)]
            for key in keys_to_delete:
                del self.memory_cache[key]
            logger.info(f"已清除缓存类型: {cache_type}, 删除数量: {len(keys_to_delete)}")
    
    def get_stats(self) -> Dict:
        """获取缓存统计信息"""
        total_requests = self.cache_stats['hits'] + self.cache_stats['misses']
        hit_rate = self.cache_stats['hits'] / total_requests * 100 if total_requests > 0 else 0
        
        return {
            **self.cache_stats,
            'hit_rate': round(hit_rate, 2),
            'memory_cache_size': len(self.memory_cache),
            'timestamp': datetime.now().isoformat()
        }
    
    def cleanup_expired(self):
        """清理过期的内存缓存"""
        now = datetime.now()
        expired_keys = [
            key for key, (_, expire_time) in self.memory_cache.items()
            if expire_time and now > expire_time
        ]
        
        for key in expired_keys:
            del self.memory_cache[key]
        
        if expired_keys:
            logger.info(f"清理过期缓存: {len(expired_keys)}个")

# 创建全局缓存服务实例
cache_service = CacheService()
