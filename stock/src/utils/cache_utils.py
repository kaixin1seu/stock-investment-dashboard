import os
import sys
import gzip
from pathlib import Path
import json
import hashlib
import pickle
from datetime import datetime, timedelta
from functools import wraps
import logging
import threading
import time
from typing import Any, Dict, Optional, Union

# 导入配置
sys.path.append(str(Path(__file__).parent.parent.absolute()))
from config import Config
from utils.logger import default_logger as logger

# 条件导入redis，添加优雅降级机制
try:
    import redis
    REDIS_AVAILABLE = True
    logger.info("Redis模块加载成功")
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis模块加载失败，将使用本地缓存")

class CacheManager:
    """
    缓存管理器，用于管理系统中的缓存数据
    支持三级缓存：内存缓存 -> Redis缓存 -> 磁盘缓存
    """
    def __init__(self, cache_dir=None, ttl=None, compression_level=3):
        # 获取配置
        self.config = Config.get_instance()
        
        self.cache_dir = Path(cache_dir) if cache_dir else self.config.BASE_DIR / '.cache'
        self.ttl = ttl if ttl else self.config.CACHE_TTL
        self.compression_level = compression_level
        
        # 确保缓存目录存在
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Redis配置和连接
        self.redis_client = None
        if REDIS_AVAILABLE:
            try:
                self.redis_client = redis.Redis(
                    host=self.config.REDIS_HOST,
                    port=self.config.REDIS_PORT,
                    password=self.config.REDIS_PASSWORD,
                    db=self.config.REDIS_DB,
                    decode_responses=False,  # 保留二进制数据
                    socket_connect_timeout=5,
                    socket_timeout=5
                )
                # 测试连接
                self.redis_client.ping()
                logger.info(f"Redis连接成功: {self.config.REDIS_HOST}:{self.config.REDIS_PORT}")
            except Exception as e:
                logger.error(f"Redis连接失败: {str(e)}")
                self.redis_client = None
        
        # 缓存统计信息
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'clears': 0,
            'last_cleanup': datetime.now(),
            'total_size': self.get_cache_size(),
            'memory_hits': 0,
            'redis_hits': 0,
            'disk_hits': 0
        }
        
        # 内存缓存，用于频繁访问的小数据
        self.memory_cache = {}
        self.memory_cache_lock = threading.Lock()
        
        # 启动自动清理线程
        self.cleanup_thread = threading.Thread(target=self._auto_cleanup, daemon=True)
        self.cleanup_thread.start()
    
    def _get_cache_key(self, func_name, args, kwargs):
        """
        生成缓存键
        
        Args:
            func_name: 函数名
            args: 位置参数
            kwargs: 关键字参数
            
        Returns:
            缓存键
        """
        # 创建参数的哈希值
        param_dict = {
            'args': args,
            'kwargs': kwargs
        }
        param_str = json.dumps(param_dict, sort_keys=True, default=str)
        param_hash = hashlib.md5(param_str.encode()).hexdigest()
        
        return f"{func_name}_{param_hash}"
    
    def _get_cache_file_path(self, cache_key):
        """
        获取缓存文件路径
        
        Args:
            cache_key: 缓存键
            
        Returns:
            缓存文件路径
        """
        return self.cache_dir / f"{cache_key}.pkl.gz"
    
    def _is_cache_valid(self, cache_file, ttl=None):
        """
        检查缓存是否有效
        
        Args:
            cache_file: 缓存文件路径
            ttl: 可选，自定义过期时间
            
        Returns:
            缓存是否有效
        """
        cache_file_path = Path(cache_file)
        if not cache_file_path.exists():
            return False
        
        # 检查缓存是否过期
        file_mtime = cache_file_path.stat().st_mtime
        cache_age = datetime.now() - datetime.fromtimestamp(file_mtime)
        current_ttl = ttl if ttl is not None else self.ttl
        
        return cache_age < timedelta(seconds=current_ttl)
    
    def get(self, func_name, args, kwargs, ttl=None):
        """
        获取缓存数据，支持三级缓存：内存缓存 -> Redis缓存 -> 磁盘缓存
        
        Args:
            func_name: 函数名
            args: 位置参数
            kwargs: 关键字参数
            ttl: 可选，自定义过期时间
            
        Returns:
            缓存数据，如果缓存无效则返回None
        """
        cache_key = self._get_cache_key(func_name, args, kwargs)
        current_ttl = ttl if ttl is not None else self.ttl
        
        # 1. 先检查内存缓存
        with self.memory_cache_lock:
            if cache_key in self.memory_cache:
                mem_cache_data = self.memory_cache[cache_key]
                if self._is_cache_valid(mem_cache_data['file_path'], ttl):
                    self.stats['hits'] += 1
                    self.stats['memory_hits'] += 1
                    logger.debug(f"Memory cache hit for {func_name}")
                    return mem_cache_data['data']
                else:
                    # 内存缓存过期，移除
                    del self.memory_cache[cache_key]
        
        # 2. 检查Redis缓存
        if self.redis_client:
            try:
                redis_key = f"stock_quant:{cache_key}"
                redis_data = self.redis_client.get(redis_key)
                if redis_data:
                    data = pickle.loads(redis_data)
                    self.stats['hits'] += 1
                    self.stats['redis_hits'] += 1
                    logger.debug(f"Redis cache hit for {func_name}")
                    
                    # 将小数据存入内存缓存
                    data_size = sys.getsizeof(data)
                    if data_size < 1024 * 1024:  # 小于1MB的数据存入内存
                        with self.memory_cache_lock:
                            self.memory_cache[cache_key] = {
                                'data': data,
                                'file_path': self._get_cache_file_path(cache_key),
                                'timestamp': datetime.now()
                            }
                    
                    return data
            except Exception as e:
                logger.error(f"Error loading Redis cache for {func_name}: {str(e)}")
        
        # 3. 检查磁盘缓存
        cache_file = self._get_cache_file_path(cache_key)
        
        if self._is_cache_valid(cache_file, ttl):
            try:
                with gzip.open(cache_file, 'rb') as f:
                    data = pickle.load(f)
                    self.stats['hits'] += 1
                    self.stats['disk_hits'] += 1
                    logger.debug(f"Disk cache hit for {func_name}")
                    
                    # 将小数据存入内存缓存和Redis缓存
                    data_size = sys.getsizeof(data)
                    if data_size < 1024 * 1024:  # 小于1MB的数据存入内存
                        with self.memory_cache_lock:
                            self.memory_cache[cache_key] = {
                                'data': data,
                                'file_path': cache_file,
                                'timestamp': datetime.now()
                            }
                    
                    # 将数据存入Redis缓存
                    if self.redis_client:
                        try:
                            redis_key = f"stock_quant:{cache_key}"
                            self.redis_client.setex(redis_key, current_ttl, pickle.dumps(data))
                            logger.debug(f"Set Redis cache for {func_name}")
                        except Exception as e:
                            logger.error(f"Error setting Redis cache for {func_name}: {str(e)}")
                    
                    return data
            except Exception as e:
                logger.error(f"Error loading disk cache for {func_name}: {str(e)}")
                # 删除损坏的缓存文件
                try:
                    cache_file.unlink()
                except:
                    pass
                return None
        
        self.stats['misses'] += 1
        logger.debug(f"Cache miss for {func_name}")
        return None
    
    def set(self, func_name, args, kwargs, data, ttl=None):
        """
        设置缓存数据，支持三级缓存：内存缓存 -> Redis缓存 -> 磁盘缓存
        
        Args:
            func_name: 函数名
            args: 位置参数
            kwargs: 关键字参数
            data: 要缓存的数据
            ttl: 可选，自定义过期时间
        """
        try:
            cache_key = self._get_cache_key(func_name, args, kwargs)
            cache_file = self._get_cache_file_path(cache_key)
            current_ttl = ttl if ttl is not None else self.ttl
            
            # 1. 设置磁盘缓存
            with gzip.open(cache_file, 'wb', compresslevel=self.compression_level) as f:
                pickle.dump(data, f)
            
            # 2. 设置Redis缓存
            if self.redis_client:
                try:
                    redis_key = f"stock_quant:{cache_key}"
                    redis_data = pickle.dumps(data)
                    self.redis_client.setex(redis_key, current_ttl, redis_data)
                    logger.debug(f"Redis cache set for {func_name}")
                except Exception as e:
                    logger.error(f"Error setting Redis cache for {func_name}: {str(e)}")
            
            # 3. 设置内存缓存
            data_size = sys.getsizeof(data)
            if data_size < 1024 * 1024:  # 小于1MB的数据存入内存
                with self.memory_cache_lock:
                    self.memory_cache[cache_key] = {
                        'data': data,
                        'file_path': cache_file,
                        'timestamp': datetime.now()
                    }
                    # 限制内存缓存大小，最多保存1000个条目
                    if len(self.memory_cache) > 1000:
                        # 移除最旧的条目
                        oldest_key = next(iter(self.memory_cache))
                        del self.memory_cache[oldest_key]
            
            self.stats['sets'] += 1
            logger.debug(f"Cache set for {func_name}")
            
            # 更新缓存大小统计
            self.stats['total_size'] = self.get_cache_size()
        except Exception as e:
            logger.error(f"Error setting cache for {func_name}: {str(e)}")
    
    def clear(self, func_name=None):
        """
        清除缓存，包括内存缓存、Redis缓存和磁盘缓存
        
        Args:
            func_name: 可选，只清除特定函数的缓存
        """
        try:
            cleared_count = 0
            redis_cleared_count = 0
            
            # 清除Redis缓存
            if self.redis_client:
                try:
                    if func_name is None:
                        # 清除所有Redis缓存
                        redis_keys = self.redis_client.keys("stock_quant:*")
                        if redis_keys:
                            redis_cleared_count = self.redis_client.delete(*redis_keys)
                            logger.debug(f"Cleared {redis_cleared_count} Redis cache keys")
                    else:
                        # 清除特定函数的Redis缓存
                        redis_keys = self.redis_client.keys(f"stock_quant:{func_name}_*")
                        if redis_keys:
                            redis_cleared_count = self.redis_client.delete(*redis_keys)
                            logger.debug(f"Cleared {redis_cleared_count} Redis cache keys for {func_name}")
                except Exception as e:
                    logger.error(f"Error clearing Redis cache: {str(e)}")
            
            # 清除磁盘缓存
            for file_path in self.cache_dir.iterdir():
                if file_path.suffix == '.pkl.gz':
                    if func_name is None or file_path.name.startswith(f"{func_name}_"):
                        file_path.unlink()
                        cleared_count += 1
                        logger.debug(f"Cleared cache file: {file_path.name}")
            
            # 清除内存缓存
            with self.memory_cache_lock:
                if func_name is None:
                    memory_cleared_count = len(self.memory_cache)
                    self.memory_cache.clear()
                    logger.debug(f"Cleared {memory_cleared_count} memory cache entries")
                else:
                    keys_to_remove = [key for key in self.memory_cache if key.startswith(f"{func_name}_")]
                    for key in keys_to_remove:
                        del self.memory_cache[key]
                    logger.debug(f"Cleared {len(keys_to_remove)} memory cache entries for {func_name}")
            
            self.stats['clears'] += 1
            self.stats['total_size'] = self.get_cache_size()
            logger.info(f"Cleared {cleared_count} cache files, {redis_cleared_count} Redis cache keys")
        except Exception as e:
            logger.error(f"Error clearing cache: {str(e)}")
    
    def get_cache_size(self):
        """
        获取缓存大小
        
        Returns:
            缓存大小（字节）
        """
        total_size = 0
        try:
            for file_path in self.cache_dir.iterdir():
                if file_path.suffix == '.pkl.gz':
                    total_size += file_path.stat().st_size
        except Exception as e:
            logger.error(f"Error getting cache size: {str(e)}")
        return total_size
    
    def _auto_cleanup(self):
        """
        自动清理过期缓存
        """
        while True:
            try:
                time.sleep(3600)  # 每小时清理一次
                logger.info("Running auto cleanup...")
                
                expired_count = 0
                for file_path in self.cache_dir.iterdir():
                    if file_path.suffix == '.pkl.gz':
                        if not self._is_cache_valid(file_path):
                            file_path.unlink()
                            expired_count += 1
                
                if expired_count > 0:
                    logger.info(f"Auto cleaned {expired_count} expired cache files")
                    self.stats['total_size'] = self.get_cache_size()
                
                # 清理内存缓存中的过期条目
                with self.memory_cache_lock:
                    keys_to_remove = []
                    for key, data in self.memory_cache.items():
                        if not self._is_cache_valid(data['file_path']):
                            keys_to_remove.append(key)
                    
                    for key in keys_to_remove:
                        del self.memory_cache[key]
                        logger.debug(f"Removed expired memory cache entry: {key}")
            except Exception as e:
                logger.error(f"Error in auto cleanup: {str(e)}")
    
    def get_stats(self):
        """
        获取缓存统计信息
        
        Returns:
            缓存统计信息字典
        """
        return {
            **self.stats,
            'memory_cache_size': len(self.memory_cache),
            'cache_size_mb': round(self.get_cache_size() / (1024 * 1024), 2),
            'cache_dir': str(self.cache_dir),
            'ttl_seconds': self.ttl
        }
    
    def get_hit_ratio(self):
        """
        获取缓存命中率
        
        Returns:
            缓存命中率 (0-1)
        """
        total = self.stats['hits'] + self.stats['misses']
        return self.stats['hits'] / total if total > 0 else 0
    
    def clear_memory_cache(self):
        """
        清除内存缓存
        """
        with self.memory_cache_lock:
            self.memory_cache.clear()
        logger.info("Memory cache cleared")

# 创建全局缓存管理器实例
cache_manager = CacheManager()

def cache(ttl=None):
    """
    缓存装饰器，用于缓存函数结果
    
    Args:
        ttl: 缓存过期时间（秒），默认使用配置中的值
        
    Returns:
        装饰后的函数
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            func_name = f"{func.__module__}.{func.__name__}"
            
            # 获取缓存数据
            cached_data = cache_manager.get(func_name, args, kwargs, ttl)
            if cached_data is not None:
                return cached_data
            
            # 执行函数
            result = func(*args, **kwargs)
            
            # 设置缓存
            cache_manager.set(func_name, args, kwargs, result, ttl)
            
            return result
        
        return wrapper
    
    return decorator

# 用于缓存数据的装饰器，支持自定义键生成
def cache_with_key(key_func=None, ttl=None):
    """
    带自定义键生成函数的缓存装饰器
    
    Args:
        key_func: 自定义键生成函数，接收args和kwargs，返回字符串键
        ttl: 缓存过期时间（秒）
        
    Returns:
        装饰后的函数
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            func_name = f"{func.__module__}.{func.__name__}"
            
            # 使用自定义键生成函数
            custom_key = key_func(args, kwargs) if key_func else None
            
            if custom_key:
                cache_key = f"{func_name}_{custom_key}"
            else:
                # 使用默认键生成
                cache_key = cache_manager._get_cache_key(func_name, args, kwargs)
            
            # 获取缓存数据
            cached_data = cache_manager.get(cache_key, args, kwargs, ttl)
            if cached_data is not None:
                return cached_data
            
            # 执行函数
            result = func(*args, **kwargs)
            
            # 设置缓存
            cache_manager.set(cache_key, args, kwargs, result, ttl)
            
            return result
        
        return wrapper
    
    return decorator

# 用于清除特定函数缓存的装饰器
def clear_cache(func_name):
    """
    清除特定函数的缓存
    
    Args:
        func_name: 函数名（包含模块名）
    """
    cache_manager.clear(func_name.split('.')[-1])

# 用于获取缓存统计信息
def get_cache_stats():
    """
    获取缓存统计信息
    
    Returns:
        缓存统计信息字典
    """
    return cache_manager.get_stats()

# 用于获取缓存命中率
def get_cache_hit_ratio():
    """
    获取缓存命中率
    
    Returns:
        缓存命中率 (0-1)
    """
    return cache_manager.get_hit_ratio()

# 用于手动添加缓存数据
def add_to_cache(func_name, args, kwargs, data, ttl=None):
    """
    手动添加缓存数据
    
    Args:
        func_name: 函数名
        args: 位置参数
        kwargs: 关键字参数
        data: 要缓存的数据
        ttl: 缓存过期时间（秒）
    """
    cache_manager.set(func_name, args, kwargs, data, ttl)

# 用于手动获取缓存数据
def get_from_cache(func_name, args, kwargs, ttl=None):
    """
    手动获取缓存数据
    
    Args:
        func_name: 函数名
        args: 位置参数
        kwargs: 关键字参数
        ttl: 缓存过期时间（秒）
        
    Returns:
        缓存数据，如果缓存无效则返回None
    """
    return cache_manager.get(func_name, args, kwargs, ttl)

# 用于清除内存缓存
def clear_memory_cache():
    """
    清除内存缓存
    """
    cache_manager.clear_memory_cache()

# 用于清除所有缓存
def clear_all_cache():
    """
    清除所有缓存，包括内存缓存和磁盘缓存
    """
    cache_manager.clear()
    cache_manager.clear_memory_cache()
    logger.info("All cache cleared")

if __name__ == "__main__":
    # 测试缓存功能
    @cache()
    def test_func(x, y):
        print(f"Executing test_func with x={x}, y={y}")
        return x + y
    
    # 第一次调用，应该执行函数
    print("First call:")
    result1 = test_func(1, 2)
    print(f"Result: {result1}")
    
    # 第二次调用，应该使用缓存
    print("\nSecond call (should use cache):")
    result2 = test_func(1, 2)
    print(f"Result: {result2}")
    
    # 不同参数的调用，应该执行函数
    print("\nThird call with different parameters:")
    result3 = test_func(3, 4)
    print(f"Result: {result3}")
    
    # 打印缓存统计信息
    print("\nCache stats:")
    stats = get_cache_stats()
    # 将datetime对象转换为字符串
    stats_copy = stats.copy()
    if 'last_cleanup' in stats_copy:
        stats_copy['last_cleanup'] = stats_copy['last_cleanup'].isoformat()
    if 'timestamp' in stats_copy:
        stats_copy['timestamp'] = stats_copy['timestamp'].isoformat()
    # 移除不可序列化的Path对象
    if 'cache_dir' in stats_copy:
        stats_copy['cache_dir'] = str(stats_copy['cache_dir'])
    print(json.dumps(stats_copy, indent=2))
    
    # 打印缓存命中率
    print(f"\nCache hit ratio: {get_cache_hit_ratio():.2%}")
    
    # 清除缓存
    print("\nClearing cache...")
    cache_manager.clear()
    
    # 再次调用，应该执行函数
    print("\nFourth call after clearing cache:")
    result4 = test_func(1, 2)
    print(f"Result: {result4}")
    
    # 再次检查缓存统计
    print("\nCache stats after clearing:")
    stats = get_cache_stats()
    stats_copy = stats.copy()
    if 'last_cleanup' in stats_copy:
        stats_copy['last_cleanup'] = stats_copy['last_cleanup'].isoformat()
    if 'timestamp' in stats_copy:
        stats_copy['timestamp'] = stats_copy['timestamp'].isoformat()
    if 'cache_dir' in stats_copy:
        stats_copy['cache_dir'] = str(stats_copy['cache_dir'])
    print(json.dumps(stats_copy, indent=2))
