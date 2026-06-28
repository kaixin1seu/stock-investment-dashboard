import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import sys
import threading
import re
import tushare as ts
import requests
from bs4 import BeautifulSoup
import time
import baostock as bs
from pathlib import Path

# 条件导入akshare，添加优雅降级机制
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False

# 导入统一日志配置和配置管理
sys.path.append(str(Path(__file__).parent.parent.absolute()))
from utils.logger import spider_logger as logger
from utils.state_manager import get_state_manager
from config import config
from utils.errors import (
    ErrorCode,
    StockQuantException,
    DataAcquisitionException
)
from utils.cache_utils import cache
from utils.data_quality_monitor import get_data_quality_monitor

class StockSpider:
    def __init__(self, data_dir=None, ts_token=None):
        # 使用配置管理中的数据目录
        if data_dir is None:
            self.data_dir = config.DATA_DIR
        else:
            self.data_dir = data_dir
        # 转换为绝对路径
        self.data_dir = str(Path(self.data_dir).absolute())
        # 确保数据目录存在
        os.makedirs(self.data_dir, exist_ok=True)
        
        # 数据来源配置
        self.data_sources = {
            'tushare': {
                'enabled': True,
                'priority': 1,
                'health': True,
                'last_check': datetime.now()
            },
            'tiingo': {
                'enabled': True,
                'priority': 2,
                'health': True,
                'last_check': datetime.now()
            },
            'baostock': {
                'enabled': True,
                'priority': 3,
                'health': True,
                'last_check': datetime.now()
            },
            'akshare': {
                'enabled': True,
                'priority': 4,
                'health': True,
                'last_check': datetime.now()
            },
            'eastmoney': {
                'enabled': True,
                'priority': 5,
                'health': True,
                'last_check': datetime.now()
            },
            'sina': {
                'enabled': True,
                'priority': 6,
                'health': True,
                'last_check': datetime.now()
            },
            'yahoo': {
                'enabled': True,
                'priority': 7,
                'health': True,
                'last_check': datetime.now()
            },
            'simulated': {
                'enabled': True,
                'priority': 8,
                'health': True,
                'last_check': datetime.now()
            }
        }
        
        # 初始化tushare API
        self.ts_token = ts_token or config.TUSHARE_TOKEN
        try:
            self.ts_api = ts.pro_api(self.ts_token)
            logger.info("Tushare API 初始化成功")
        except Exception as e:
            logger.warning(f"Tushare API 初始化失败: {e}，将使用备用数据源")
            self.ts_api = None
            self.data_sources['tushare']['health'] = False
        # 初始化baostock API
        try:
            bs.login()
            self.bs_api = bs
            logger.info("Baostock API 初始化成功")
        except Exception as e:
            logger.warning(f"Baostock API 初始化失败: {e}，将使用备用数据源")
            self.bs_api = None
            self.data_sources['baostock']['health'] = False
        
        # 初始化akshare（不需要token）
        try:
            # akshare不需要显式初始化，直接导入即可使用
            if AKSHARE_AVAILABLE:
                self.ak_api = ak
                logger.info("Akshare 初始化成功")
            else:
                self.ak_api = None
                logger.warning("Akshare 未安装，将使用备用数据源")
                self.data_sources['akshare']['health'] = False
        except Exception as e:
            logger.warning(f"Akshare 初始化失败: {e}，将使用备用数据源")
            self.ak_api = None
            self.data_sources['akshare']['health'] = False
        
        # 初始化其他数据源状态
        self.sina_api = requests.Session()  # 新浪财经API会话
        self.yahoo_api = requests.Session()  # Yahoo Finance API会话
        self.tiingo_api = requests.Session()  # Tiingo API会话
        
        # 数据缓存配置
        self.cache_ttl = config.CACHE_TTL  # 缓存有效期，单位秒
        self.min_update_interval = config.MIN_UPDATE_INTERVAL  # 最小更新间隔，单位秒
        # API请求配置 - 根据Tushare实际限制优化
        self.request_interval = max(1.2, config.REQUEST_INTERVAL)  # 请求间隔，确保每分钟不超过50次
        self.max_retries = config.MAX_RETRIES  # 最大重试次数
        self.retry_delay = config.RETRY_DELAY  # 重试延迟，单位秒
        # 初始化状态管理器
        self.state_manager = get_state_manager()
        # 内存缓存
        self.memory_cache = {}  # 内存缓存数据
        self.memory_cache_expiry = {}  # 内存缓存过期时间
        self.cache_version = config.CACHE_VERSION  # 缓存版本，用于管理缓存结构变更
        # 缓存统计
        self.cache_stats = {
            'hits': 0,  # 缓存命中次数
            'misses': 0,  # 缓存未命中次数
            'requests': 0,  # 总请求次数
            'memory_usage': 0,  # 内存缓存使用量（字节）
            'last_reset': datetime.now()  # 统计重置时间
        }
        # API请求频率控制 - 优化为更精确的控制
        self.last_request_time = datetime.now()
        self.request_count_minute = 0  # 每分钟请求计数
        self.request_count_day = 0  # 每日请求计数
        self.last_minute_reset = datetime.now()  # 最后重置分钟计数的时间
        self.last_day_reset = datetime.now()  # 最后重置日计数的时间
        # 积分管理 - Tushare采用积分级别门槛验证（积分不会被消耗）
        # 用户当前积分（从配置或环境变量获取，默认为120）
        try:
            self.api_credit_level = int(os.environ.get('TUSHARE_CREDIT_LEVEL', '120'))
        except ValueError:
            self.api_credit_level = 120  # 默认120积分
        
        # API积分门槛映射 - 根据Tushare实际积分制度
        # 不同API需要不同的积分等级才能访问
        self.api_credit_thresholds = {
            'daily': 10,         # 日线数据需要10积分
            'weekly': 30,        # 周线数据需要30积分
            'monthly': 50,       # 月线数据需要50积分
            'fq_daily': 60,      # 复权日线数据需要60积分
            'basic': 1,          # 基础API需要1积分
            'advanced': 100,     # 高级API需要100积分
            'fundamental': 70,   # 基本面数据需要70积分
            'industry': 80,      # 行业数据需要80积分
            'macro': 100         # 宏观经济数据需要100积分
        }
        
        # API请求统计（仅用于监控，不影响积分）
        self.api_request_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'last_reset': datetime.now(),
            'requests_by_type': {
                'daily': 0,
                'weekly': 0,
                'monthly': 0,
                'other': 0
            },
            'requests_by_source': {
                'tushare': 0,
                'baostock': 0,
                'akshare': 0,
                'eastmoney': 0,
                'sina': 0,
                'yahoo': 0,
                'simulated': 0
            }
        }
        # API请求限制
        self.api_limits = {
            'per_minute': 50,  # 每分钟最多50次请求
            'per_day': 8000    # 每天最多8000次请求
        }
        # 预加载配置
        self.preload_enabled = True  # 是否启用预加载
        self.preload_symbols = ['600000', '000001', '000002']  # 预加载的股票代码
        # 缓存清理线程
        self.cache_cleanup_interval = 3600  # 缓存清理间隔，单位秒
        self.cache_cleanup_thread = None
        self.cache_cleanup_running = False
        # 启动缓存清理线程
        self._start_cache_cleanup()
        # 预加载缓存
        self._preload_cache()
        # 数据源健康检查线程
        self.health_check_interval = 3600  # 健康检查间隔，单位秒
        self.health_check_thread = None
        self.health_check_running = False
        # 启动数据源健康检查线程
        self._start_health_check()
        
        # 数据质量监控器
        self.data_quality_monitor = get_data_quality_monitor(self.data_dir)
    
    def _start_health_check(self):
        """
        启动数据源健康检查线程
        """
        if self.health_check_running:
            return
        
        self.health_check_running = True
        self.health_check_thread = threading.Thread(target=self._health_check, daemon=True)
        self.health_check_thread.start()
        logger.info("数据源健康检查线程已启动")
    
    def _health_check(self):
        """
        数据源健康检查逻辑
        """
        while self.health_check_running:
            try:
                logger.info("开始数据源健康检查...")
                
                # 检查Tushare API
                if self.ts_api:
                    try:
                        # 发送一个简单的请求来检查Tushare API是否可用
                        self.ts_api.daily(ts_code='600000.SH', start_date='20230101', end_date='20230102')
                        self.data_sources['tushare']['health'] = True
                        logger.info("Tushare API 健康检查通过")
                    except Exception as e:
                        self.data_sources['tushare']['health'] = False
                        logger.warning(f"Tushare API 健康检查失败: {str(e)}")
                
                # 检查Tiingo API
                if config.TIINGO_API_KEY:
                    try:
                        # 发送一个简单的请求来检查Tiingo API是否可用
                        response = requests.get(
                            f"{config.TIINGO_BASE_URL}daily/aapl/prices?token={config.TIINGO_API_KEY}",
                            timeout=10
                        )
                        self.data_sources['tiingo']['health'] = response.status_code == 200
                        logger.info(f"Tiingo API 健康检查{'通过' if self.data_sources['tiingo']['health'] else '失败'}")
                    except Exception as e:
                        self.data_sources['tiingo']['health'] = False
                        logger.warning(f"Tiingo API 健康检查失败: {str(e)}")
                else:
                    logger.warning("Tiingo API密钥未配置，跳过健康检查")
                    self.data_sources['tiingo']['health'] = False
                
                # 检查Baostock API
                if self.bs_api:
                    try:
                        # 发送一个简单的请求来检查Baostock API是否可用
                        rs = self.bs_api.query_history_k_data_plus('sh.600000', "date,code", start_date='2023-01-01', end_date='2023-01-02')
                        self.data_sources['baostock']['health'] = rs.error_code == '0'
                        logger.info(f"Baostock API 健康检查{'通过' if self.data_sources['baostock']['health'] else '失败'}")
                    except Exception as e:
                        self.data_sources['baostock']['health'] = False
                        logger.warning(f"Baostock API 健康检查失败: {str(e)}")
                
                # 检查Eastmoney API
                try:
                    # 发送一个简单的请求来检查Eastmoney API是否可用
                    response = requests.get('https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.600000&klt=101&fqt=0&end=20230102&lmt=2', timeout=10)
                    self.data_sources['eastmoney']['health'] = response.status_code == 200 and 'data' in response.json()
                    logger.info(f"Eastmoney API 健康检查{'通过' if self.data_sources['eastmoney']['health'] else '失败'}")
                except Exception as e:
                    self.data_sources['eastmoney']['health'] = False
                    logger.warning(f"Eastmoney API 健康检查失败: {str(e)}")
                
                # 检查Sina API
                try:
                    # 发送一个简单的请求来检查Sina API是否可用
                    response = requests.get('https://finance.sina.com.cn/realstock/company/sh600000/nc.shtml', timeout=10)
                    self.data_sources['sina']['health'] = response.status_code == 200
                    logger.info(f"Sina API 健康检查{'通过' if self.data_sources['sina']['health'] else '失败'}")
                except Exception as e:
                    self.data_sources['sina']['health'] = False
                    logger.warning(f"Sina API 健康检查失败: {str(e)}")
                
                # 检查Yahoo API
                try:
                    # 发送一个简单的请求来检查Yahoo API是否可用
                    response = requests.get('https://query1.finance.yahoo.com/v8/finance/chart/600000.SS', timeout=10)
                    self.data_sources['yahoo']['health'] = response.status_code == 200
                    logger.info(f"Yahoo API 健康检查{'通过' if self.data_sources['yahoo']['health'] else '失败'}")
                except Exception as e:
                    self.data_sources['yahoo']['health'] = False
                    logger.warning(f"Yahoo API 健康检查失败: {str(e)}")
                
                # 更新检查时间
                for source in self.data_sources:
                    self.data_sources[source]['last_check'] = datetime.now()
                
                logger.info("数据源健康检查完成")
                
                # 休眠指定时间
                time.sleep(self.health_check_interval)
            except Exception as e:
                logger.error(f"数据源健康检查线程出错: {str(e)}")
                time.sleep(60)  # 出错后休眠一分钟再重试
    
    def _get_sorted_data_sources(self):
        """
        获取按优先级排序的数据源列表
        
        Returns:
            list: 按优先级排序的数据源名称列表
        """
        # 按优先级排序数据源
        sorted_sources = sorted(
            [source for source in self.data_sources if self.data_sources[source]['enabled'] and self.data_sources[source]['health']],
            key=lambda x: self.data_sources[x]['priority']
        )
        return sorted_sources
    
    def _reset_request_counters(self):
        """
        重置请求计数器
        """
        current_time = datetime.now()
        
        # 检查是否需要重置分钟计数器
        if (current_time - self.last_minute_reset).total_seconds() >= 60:
            self.request_count_minute = 0
            self.last_minute_reset = current_time
        
        # 检查是否需要重置日计数器
        if current_time.day != self.last_day_reset.day:
            self.request_count_day = 0
            self.last_day_reset = current_time
    
    def _is_memory_cache_valid(self, cache_key):
        """
        检查内存缓存是否有效
        """
        if cache_key not in self.memory_cache:
            return False
        
        expiry_time = self.memory_cache_expiry.get(cache_key)
        if not expiry_time:
            return False
        
        return datetime.now() < expiry_time
    
    def _start_cache_cleanup(self):
        """
        启动缓存清理线程
        """
        if self.cache_cleanup_running:
            return
        
        self.cache_cleanup_running = True
        self.cache_cleanup_thread = threading.Thread(target=self._cache_cleanup, daemon=True)
        self.cache_cleanup_thread.start()
        logger.info("缓存清理线程已启动")
    
    def _cache_cleanup(self):
        """
        缓存清理逻辑
        """
        while self.cache_cleanup_running:
            try:
                # 清理过期的内存缓存
                current_time = datetime.now()
                expired_keys = []
                
                for cache_key, expiry_time in self.memory_cache_expiry.items():
                    if current_time > expiry_time:
                        expired_keys.append(cache_key)
                
                for cache_key in expired_keys:
                    if cache_key in self.memory_cache:
                        del self.memory_cache[cache_key]
                    if cache_key in self.memory_cache_expiry:
                        del self.memory_cache_expiry[cache_key]
                
                if expired_keys:
                    logger.info(f"已清理 {len(expired_keys)} 个过期缓存")
                    # 更新内存使用统计
                    self._update_memory_usage()
                
                # 休眠指定时间
                time.sleep(self.cache_cleanup_interval)
            except Exception as e:
                logger.error(f"缓存清理线程出错: {str(e)}")
                time.sleep(60)  # 出错后休眠一分钟再重试
    
    def _update_memory_usage(self):
        """
        更新内存缓存使用量统计
        """
        try:
            # 计算内存缓存使用量
            import sys
            memory_usage = sum(sys.getsizeof(obj) for obj in self.memory_cache.values()) + \
                          sum(sys.getsizeof(obj) for obj in self.memory_cache_expiry.values())
            
            self.cache_stats['memory_usage'] = memory_usage
        except Exception as e:
            logger.error(f"更新内存使用统计失败: {str(e)}")
    
    def _calculate_cache_size(self, data):
        """
        计算数据在内存中的大小
        
        Args:
            data: 要计算大小的数据
            
        Returns:
            int: 数据大小（字节）
        """
        try:
            import sys
            return sys.getsizeof(data)
        except Exception as e:
            logger.error(f"计算缓存大小失败: {str(e)}")
            return 0
    
    def _preload_cache(self):
        """
        预加载缓存
        """
        if not self.preload_enabled:
            return
        
        logger.info("开始预加载缓存...")
        
        for symbol in self.preload_symbols:
            try:
                logger.info(f"预加载股票 {symbol} 的数据...")
                self.get_stock_data(symbol, force_update=False)
            except Exception as e:
                logger.error(f"预加载股票 {symbol} 的数据失败: {str(e)}")
        
        logger.info("缓存预加载完成")
    
    def get_cache_stats(self):
        """
        获取缓存统计信息
        
        Returns:
            dict: 缓存统计信息
        """
        return self.cache_stats.copy()
    
    def reset_cache_stats(self):
        """
        重置缓存统计信息
        """
        self.cache_stats = {
            'hits': 0,
            'misses': 0,
            'requests': 0,
            'memory_usage': 0,
            'last_reset': datetime.now()
        }
        logger.info("缓存统计信息已重置")
    
    def get_api_request_stats(self):
        """
        获取API请求统计信息
        
        Returns:
            dict: API请求统计信息
        """
        stats = self.api_request_stats.copy()
        # 计算成功率
        if stats['total_requests'] > 0:
            stats['success_rate'] = (stats['successful_requests'] / stats['total_requests']) * 100
        else:
            stats['success_rate'] = 0.0
        
        stats['credit_level'] = self.api_credit_level
        return stats
    
    def reset_api_request_stats(self):
        """
        重置API请求统计信息
        """
        self.api_request_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'last_reset': datetime.now(),
            'requests_by_type': {
                'daily': 0,
                'weekly': 0,
                'monthly': 0,
                'other': 0
            }
        }
        logger.info("API请求统计信息已重置")
    
    def _check_credit_level(self, request_type='daily'):
        """
        检查用户积分等级是否满足API访问门槛
        
        Args:
            request_type: 请求类型，影响积分门槛
            
        Returns:
            bool: 是否满足积分门槛
        """
        # 获取该请求类型需要的积分门槛
        threshold = self.api_credit_thresholds.get(request_type, 1)
        
        # 检查用户积分等级是否达到门槛
        if self.api_credit_level < threshold:
            logger.warning(f"API积分等级不足，当前: {self.api_credit_level}, 需要: {threshold} (请求类型: {request_type})")
            return False
        
        logger.debug(f"API积分等级检查通过，当前: {self.api_credit_level}, 需要: {threshold} (请求类型: {request_type})")
        return True
    
    def _update_request_stats(self, request_type='daily', success=True):
        """
        更新API请求统计信息（仅用于监控）
        
        Args:
            request_type: 请求类型
            success: 请求是否成功
        """
        # 更新请求统计
        self.api_request_stats['total_requests'] += 1
        
        if success:
            self.api_request_stats['successful_requests'] += 1
        else:
            self.api_request_stats['failed_requests'] += 1
        
        # 更新按类型统计
        if request_type in self.api_request_stats['requests_by_type']:
            self.api_request_stats['requests_by_type'][request_type] += 1
        else:
            self.api_request_stats['requests_by_type']['other'] += 1
        
        logger.debug(f"API请求统计更新: 类型={request_type}, 成功={success}, 总请求={self.api_request_stats['total_requests']}")
    
    def _control_request_rate(self):
        """
        控制API请求频率，确保不超过限制
        """
        # 重置请求计数器
        self._reset_request_counters()
        
        # 检查是否超过每分钟请求限制
        if self.request_count_minute >= self.api_limits['per_minute']:
            wait_time = 60 - (datetime.now() - self.last_minute_reset).total_seconds()
            if wait_time > 0:
                logger.info(f"每分钟请求次数已达上限，等待 {wait_time:.2f} 秒")
                time.sleep(wait_time)
                # 重置计数器
                self._reset_request_counters()
        
        # 检查是否超过每日请求限制
        if self.request_count_day >= self.api_limits['per_day']:
            next_day = datetime.now() + timedelta(days=1)
            next_day_start = datetime(next_day.year, next_day.month, next_day.day)
            wait_time = (next_day_start - datetime.now()).total_seconds()
            logger.info(f"每日请求次数已达上限，等待 {wait_time:.2f} 秒")
            time.sleep(wait_time)
            # 重置计数器
            self._reset_request_counters()
        
        # 计算距离上次请求的时间间隔
        elapsed = (datetime.now() - self.last_request_time).total_seconds()
        
        # 如果间隔小于配置的请求间隔，等待相应时间
        if elapsed < self.request_interval:
            wait_time = self.request_interval - elapsed
            logger.debug(f"请求频率控制: 等待 {wait_time:.2f} 秒")
            time.sleep(wait_time)
        
        # 更新请求计数和时间
        self.request_count_minute += 1
        self.request_count_day += 1
        self.last_request_time = datetime.now()
    
    def _get_memory_cache(self, cache_key):
        """
        从内存缓存获取数据
        """
        self.cache_stats['requests'] += 1
        
        if self._is_memory_cache_valid(cache_key):
            self.cache_stats['hits'] += 1
            logger.info(f"使用内存缓存数据，命中次数: {self.cache_stats['hits']}")
            return self.memory_cache[cache_key]
        
        self.cache_stats['misses'] += 1
        return None
    
    def _set_memory_cache(self, cache_key, data):
        """
        设置内存缓存
        """
        self.memory_cache[cache_key] = data
        self.memory_cache_expiry[cache_key] = datetime.now() + timedelta(seconds=self.cache_ttl)
        
        # 更新内存使用统计
        self._update_memory_usage()
        
        logger.info(f"内存缓存已更新，有效期至: {self.memory_cache_expiry[cache_key]}")
        logger.info(f"当前缓存统计: 命中 {self.cache_stats['hits']}/{self.cache_stats['requests']} (内存使用: {self.cache_stats['memory_usage']} 字节)")
    
    def _invalidate_cache(self, symbol):
        """
        使缓存失效
        """
        # 无效化文件缓存（通过修改文件时间实现）
        file_path = Path(self.data_dir) / f"stock_{symbol}.csv"
        if file_path.exists():
            file_path.touch()
        
        # 无效化内存缓存
        for cache_key in list(self.memory_cache.keys()):
            if symbol in cache_key:
                del self.memory_cache[cache_key]
                del self.memory_cache_expiry[cache_key]
        logger.info(f"缓存已失效: {symbol}")
    
    def __del__(self):
        """
        析构函数，清理资源
        """
        # 停止缓存清理线程
        self.cache_cleanup_running = False
        if self.cache_cleanup_thread:
            self.cache_cleanup_thread.join(timeout=5.0)
        # 清空内存缓存
        self.memory_cache.clear()
        self.memory_cache_expiry.clear()
        # 更新内存使用统计
        self._update_memory_usage()
        logger.info("资源已清理")
    
    def _get_last_update_time(self, symbol):
        """
        获取股票数据的最后更新时间
        """
        file_path = Path(self.data_dir) / f"stock_{symbol}.csv"
        if file_path.exists():
            return datetime.fromtimestamp(file_path.stat().st_mtime)
        return None
    
    def _is_cache_valid(self, symbol):
        """
        检查缓存是否有效
        """
        last_update = self._get_last_update_time(symbol)
        if last_update:
            elapsed = (datetime.now() - last_update).total_seconds()
            return elapsed < self.cache_ttl
        return False
    
    def get_stock_data(self, symbol, start_date=None, end_date=None, force_update=False, task_id=None, data_type='daily'):
        """
        获取股票历史数据，支持tushare API和模拟数据，支持断点续传
        
        Args:
            symbol: 股票代码，如'600000'（浦发银行）
            start_date: 开始日期，格式'YYYY-MM-DD'
            end_date: 结束日期，格式'YYYY-MM-DD'
            force_update: 是否强制更新数据
            task_id: 任务ID，用于断点续传
            data_type: 数据类型，可选值：'daily'(日线), 'weekly'(周线), 'monthly'(月线), 'fq_daily'(复权日线)
            
        Returns:
            pandas.DataFrame: 获取到的数据，若获取失败返回None
        """
        try:
            # 输入验证：确保symbol是合法的股票代码格式
            if not isinstance(symbol, str) or len(symbol) != 6:
                logger.error(f"无效的股票代码格式：{symbol}，必须是6位数字字符串")
                return None
            
            # 输入验证：确保symbol只包含数字
            if not symbol.isdigit():
                logger.error(f"无效的股票代码：{symbol}，必须只包含数字")
                return None
            
            # 输入验证：确保symbol是合法的交易所代码
            valid_exchange_prefixes = ['60', '00', '30']
            if not any(symbol.startswith(prefix) for prefix in valid_exchange_prefixes):
                logger.warning(f"股票代码 {symbol} 可能不是A股代码（A股代码以60、00或30开头）")
                
            # 输入验证：确保start_date和end_date是字符串格式
            if start_date is not None and not isinstance(start_date, str):
                logger.error(f"无效的开始日期格式：{start_date}，必须是字符串格式'YYYY-MM-DD'")
                return None
            
            if end_date is not None and not isinstance(end_date, str):
                logger.error(f"无效的结束日期格式：{end_date}，必须是字符串格式'YYYY-MM-DD'")
                return None
            
            # 输入验证：确保start_date和end_date格式正确
            def is_valid_date(date_str):
                """检查日期字符串是否符合YYYY-MM-DD格式"""
                try:
                    datetime.strptime(date_str, '%Y-%m-%d')
                    return True
                except ValueError:
                    return False
            
            if start_date is not None and not is_valid_date(start_date):
                logger.error(f"无效的开始日期格式：{start_date}，必须是'YYYY-MM-DD'格式")
                return None
            
            if end_date is not None and not is_valid_date(end_date):
                logger.error(f"无效的结束日期格式：{end_date}，必须是'YYYY-MM-DD'格式")
                return None
            
            # 输入验证：确保start_date和end_date格式正确
            if start_date is not None:
                try:
                    datetime.strptime(start_date, '%Y-%m-%d')
                except ValueError:
                    logger.error(f"无效的开始日期格式：{start_date}，必须是YYYY-MM-DD格式")
                    return None
            
            if end_date is not None:
                try:
                    datetime.strptime(end_date, '%Y-%m-%d')
                except ValueError:
                    logger.error(f"无效的结束日期格式：{end_date}，必须是YYYY-MM-DD格式")
                    return None
            
            # 解析日期
            if start_date is None:
                # 默认获取最近一年的数据
                end_date = datetime.now()
                start_date = end_date - timedelta(days=365)
            elif end_date is None:
                end_date = datetime.now()
                start_date = datetime.strptime(start_date, '%Y-%m-%d')
            else:
                start_date = datetime.strptime(start_date, '%Y-%m-%d')
                end_date = datetime.strptime(end_date, '%Y-%m-%d')
            
            # 输入验证：确保开始日期不晚于结束日期
            if start_date > end_date:
                logger.error(f"开始日期 {start_date.strftime('%Y-%m-%d')} 不能晚于结束日期 {end_date.strftime('%Y-%m-%d')}")
                return None
            
            # 文件路径，根据数据类型保存到不同的文件
            file_path = Path(self.data_dir) / f"stock_{symbol}_{data_type}.csv"
            
            # 生成缓存键，包含缓存版本、数据类型和日期范围
            cache_key = f"{self.cache_version}:{symbol}:{data_type}:{start_date.strftime('%Y%m%d')}:{end_date.strftime('%Y%m%d')}"
            
            # 恢复任务状态（如果提供了task_id）
            if task_id:
                state_data = self.state_manager.load_state(task_id)
                if state_data:
                    logger.info(f"恢复任务：{task_id}")
                    context = self.state_manager.restore_context(state_data)
                    # 从上下文恢复进度
                    progress = state_data.get('progress', 0.0)
                    current_step = state_data.get('current_step', 'start')
                    logger.info(f"恢复到进度：{progress:.2%}，当前步骤：{current_step}")
                else:
                    # 任务ID不存在，创建新任务
                    task_id = self.state_manager.generate_task_id()
                    self.state_manager.save_state(
                        task_id=task_id,
                        task_type="data_acquisition",
                        status="running",
                        progress=0.0,
                        current_step="start",
                        context={"symbol": symbol, "start_date": start_date.strftime('%Y-%m-%d'), "end_date": end_date.strftime('%Y-%m-%d')}
                    )
            else:
                # 没有提供task_id，创建新任务
                task_id = self.state_manager.generate_task_id()
                self.state_manager.save_state(
                    task_id=task_id,
                    task_type="data_acquisition",
                    status="running",
                    progress=0.0,
                    current_step="start",
                    context={"symbol": symbol, "start_date": start_date.strftime('%Y-%m-%d'), "end_date": end_date.strftime('%Y-%m-%d')}
                )
            
            # 检查内存缓存是否有效
            if not force_update:
                memory_cache_data = self._get_memory_cache(cache_key)
                if memory_cache_data is not None:
                    logger.info(f"使用内存缓存数据，缓存键：{cache_key}")
                    # 标记任务完成
                    self.state_manager.complete_task(task_id, results={"status": "success", "file_path": file_path, "cache_source": "memory"})
                    return memory_cache_data
            
            # 检查文件缓存是否有效
            if file_path.exists() and self._is_cache_valid(symbol) and not force_update:
                # 更新任务状态
                self.state_manager.update_state(task_id, progress=0.3, current_step="checking_cache")
                
                # 加载缓存数据
                df = pd.read_csv(file_path, encoding='utf-8')
                df['date'] = pd.to_datetime(df['date'])
                
                # 检查缓存数据是否覆盖了请求的日期范围
                if df['date'].min() <= start_date and df['date'].max() >= end_date:
                    logger.info(f"使用文件缓存数据，最后更新时间：{self._get_last_update_time(symbol)}")
                    # 筛选请求的日期范围
                    df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
                    # 更新内存缓存
                    self._set_memory_cache(cache_key, df)
                    # 标记任务完成
                    self.state_manager.complete_task(task_id, results={"status": "success", "file_path": file_path, "cache_source": "file"})
                    return df
                else:
                    # 缓存数据不完整，需要增量更新
                    logger.info(f"缓存数据不完整，需要增量更新")
                    self.state_manager.update_state(task_id, progress=0.4, current_step="incremental_update")
                    last_date = df['date'].max()
                    if last_date < end_date:
                        # 获取增量数据
                        incremental_df = self._get_incremental_data(symbol, last_date, end_date)
                        if incremental_df is not None and not incremental_df.empty:
                            # 合并数据
                            df = pd.concat([df, incremental_df], ignore_index=True)
                            # 去重
                            df = df.drop_duplicates(subset=['date'], keep='last')
                            # 按日期排序
                            df = df.sort_values('date')
                            # 保存更新后的数据
                            df.to_csv(file_path, index=False, encoding='utf-8')
                            logger.info(f"增量更新成功，已保存到 {file_path}")
                            # 筛选请求的日期范围
                            df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
                            # 更新内存缓存
                            self._set_memory_cache(cache_key, df)
                            # 标记任务完成
                            self.state_manager.complete_task(task_id, results={"status": "success", "file_path": file_path, "cache_source": "file_incremental"})
                            return df
            
            # 更新任务状态
            self.state_manager.update_state(task_id, progress=0.5, current_step="fetching_data")
            
            # 获取按优先级排序的数据源列表
            sorted_sources = self._get_sorted_data_sources()
            logger.info(f"使用数据源优先级列表: {sorted_sources}")
            
            # 转换为tushare所需的日期格式
            ts_start_date = start_date.strftime('%Y%m%d')
            ts_end_date = end_date.strftime('%Y%m%d')
            
            df = None
            
            # 按优先级尝试每个数据源
            for source in sorted_sources:
                try:
                    if df is not None and not df.empty:
                        break  # 已获取到有效数据，退出循环
                    
                    logger.info(f"正在尝试从 {source} 获取股票 {symbol} 从 {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')} 的数据...")
                    
                    if source == 'tushare':
                        self.state_manager.update_state(task_id, progress=0.6, current_step="fetching_from_tushare")
                        df = self._get_tushare_data(symbol, ts_start_date, ts_end_date, data_type)
                    elif source == 'tiingo':
                        self.state_manager.update_state(task_id, progress=0.65, current_step="fetching_from_tiingo")
                        df = self._get_tiingo_data(symbol, start_date, end_date)
                    elif source == 'baostock':
                        self.state_manager.update_state(task_id, progress=0.7, current_step="fetching_from_baostock")
                        df = self._get_baostock_data(symbol, start_date, end_date)
                    elif source == 'akshare':
                        self.state_manager.update_state(task_id, progress=0.75, current_step="fetching_from_akshare")
                        df = self._get_akshare_data(symbol, start_date, end_date)
                    elif source == 'eastmoney':
                        self.state_manager.update_state(task_id, progress=0.8, current_step="fetching_from_eastmoney")
                        df = self._get_web_data(symbol, start_date, end_date)  # 使用东方财富作为网页爬虫数据源
                    elif source == 'sina':
                        self.state_manager.update_state(task_id, progress=0.85, current_step="fetching_from_sina")
                        df = self._get_sina_data(symbol, start_date, end_date)
                    elif source == 'yahoo':
                        self.state_manager.update_state(task_id, progress=0.9, current_step="fetching_from_yahoo")
                        df = self._get_yahoo_data(symbol, start_date, end_date)
                    elif source == 'simulated':
                        self.state_manager.update_state(task_id, progress=0.95, current_step="generating_simulated_data")
                        df = self._generate_simulated_data(symbol, start_date, end_date)
                    
                    # 更新数据源请求统计
                    if df is not None and not df.empty:
                        self.api_request_stats['requests_by_source'][source] += 1
                        logger.info(f"从 {source} 获取数据成功")
                    else:
                        logger.warning(f"从 {source} 获取数据失败")
                        self.data_sources[source]['health'] = False  # 标记数据源为不健康
                except Exception as e:
                    logger.error(f"从 {source} 获取数据异常: {str(e)}")
                    self.data_sources[source]['health'] = False  # 标记数据源为不健康
                    continue
            
            # 如果所有数据源都失败，确保返回模拟数据
            if df is None or df.empty:
                logger.warning("所有数据源均失败，强制生成模拟数据...")
                self.state_manager.update_state(task_id, progress=0.95, current_step="generating_simulated_data")
                df = self._generate_simulated_data(symbol, start_date, end_date)
                self.api_request_stats['requests_by_source']['simulated'] += 1
            
            # 更新任务状态
            self.state_manager.update_state(task_id, progress=0.9, current_step="saving_data")
            
            # 数据质量检查和修复
            quality_result = self.data_quality_monitor.check_data_quality(df)
            if not quality_result['is_valid']:
                logger.warning(f"数据质量检查不通过，开始自动修复...")
                df = self.data_quality_monitor.fix_data_quality(df)
                # 重新检查修复后的数据质量
                fixed_quality_result = self.data_quality_monitor.check_data_quality(df)
                if not fixed_quality_result['is_valid']:
                    logger.error(f"数据修复后质量仍不达标: {fixed_quality_result['issues']}")
                else:
                    logger.info(f"数据修复成功，质量检查通过")
            else:
                logger.info(f"数据质量检查通过")
            
            # 保存到CSV文件
            df.to_csv(file_path, index=False, encoding='utf-8')
            
            logger.info(f"数据获取成功，已保存到 {file_path}")
            
            # 更新内存缓存
            self._set_memory_cache(cache_key, df)
            
            # 标记任务完成
            self.state_manager.complete_task(task_id, results={"status": "success", "file_path": file_path, "cache_source": "new"})
            return df
            
        except Exception as e:
            logger.error(f"获取股票 {symbol} 数据失败: {str(e)}")
            # 更新任务状态为失败
            self.state_manager.fail_task(task_id, error_message=str(e))
            
            # 生成模拟数据作为最后备选
            logger.info("生成模拟数据作为备选...")
            try:
                df = self._generate_simulated_data(symbol, start_date, end_date)
                if df is not None:
                    df.to_csv(file_path, index=False, encoding='utf-8')
                    logger.info(f"模拟数据已保存到 {file_path}")
                    # 更新内存缓存
                    cache_key = f"{self.cache_version}:{symbol}:{start_date.strftime('%Y%m%d')}:{end_date.strftime('%Y%m%d')}"
                    self._set_memory_cache(cache_key, df)
                    # 更新任务状态为成功，因为我们生成了备选数据
                    self.state_manager.complete_task(task_id, results={"status": "success_with_fallback", "file_path": file_path})
            except Exception as fallback_e:
                logger.error(f"生成模拟数据失败: {str(fallback_e)}")
                df = None
            
            return df
    
    def _get_incremental_data(self, symbol, last_date, end_date):
        """
        获取增量数据
        """
        try:
            logger.info(f"获取股票 {symbol} 从 {last_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')} 的增量数据...")
            
            # 转换为tushare所需的日期格式
            ts_start_date = (last_date + timedelta(days=1)).strftime('%Y%m%d')
            ts_end_date = end_date.strftime('%Y%m%d')
            
            # 1. 尝试使用tushare获取增量数据
            df = self._get_tushare_data(symbol, ts_start_date, ts_end_date)
            
            # 2. 如果tushare失败，尝试使用akshare
            if df is None or df.empty:
                logger.info(f"tushare增量获取失败，尝试使用akshare...")
                df = self._get_akshare_data(symbol, last_date + timedelta(days=1), end_date)
            
            # 3. 如果akshare失败，尝试网页爬虫
            if df is None or df.empty:
                logger.info(f"akshare增量获取失败，尝试使用网页爬虫...")
                df = self._get_web_data(symbol, last_date + timedelta(days=1), end_date)
            
            return df
        
        except Exception as e:
            logger.error(f"获取增量数据失败: {str(e)}")
            return None
    
    def get_stock_basic_data(self, symbol=None):
        """
        获取股票基本面数据
        
        Args:
            symbol: 股票代码，若为None则获取所有股票的基本面数据
            
        Returns:
            pandas.DataFrame: 获取到的基本面数据，若获取失败返回None
        """
        if self.ts_api is None:
            logger.warning("Tushare API未初始化，无法获取数据")
            return None
        
        try:
            # 检查API积分等级是否满足门槛
            if not self._check_credit_level('fundamental'):
                logger.warning("API积分等级不足，无法获取股票基本面数据")
                return None
            
            # 控制请求频率
            self._control_request_rate()
            
            if symbol:
                # 转换股票代码格式，添加市场后缀
                if symbol.startswith('60'):
                    ts_code = f"{symbol}.SH"  # 沪市A股
                elif symbol.startswith('00') or symbol.startswith('30'):
                    ts_code = f"{symbol}.SZ"  # 深市A股
                else:
                    ts_code = symbol  # 已包含市场后缀
                
                # 获取单只股票的基本面数据
                df = self.ts_api.stock_basic(ts_code=ts_code)
            else:
                # 获取所有股票的基本面数据
                df = self.ts_api.stock_basic()
            
            # 更新请求统计
            self._update_request_stats('fundamental', success=True)
            
            if df.empty:
                logger.warning(f"tushare未获取到股票基本面数据")
                return None
            
            # 数据清洗和验证
            required_columns = ['ts_code', 'name', 'industry', 'list_date']
            if not all(col in df.columns for col in required_columns):
                logger.error(f"tushare返回的数据缺少必要列，实际列: {list(df.columns)}")
                return None
            
            logger.info(f"tushare获取基本面数据成功，共 {len(df)} 条记录")
            
            return df
        except Exception as e:
            logger.error(f"获取股票基本面数据失败: {str(e)}")
            self._update_request_stats('fundamental', success=False)
            return None
    
    def get_industry_data(self):
        """
        获取行业数据
        
        Returns:
            pandas.DataFrame: 获取到的行业数据，若获取失败返回None
        """
        if self.ts_api is None:
            logger.warning("Tushare API未初始化，无法获取数据")
            return None
        
        try:
            # 检查API积分等级是否满足门槛
            if not self._check_credit_level('industry'):
                logger.warning("API积分等级不足，无法获取行业数据")
                return None
            
            # 控制请求频率
            self._control_request_rate()
            
            # 获取行业分类数据
            df = self.ts_api.industry_classified()
            
            # 更新请求统计
            self._update_request_stats('industry', success=True)
            
            if df.empty:
                logger.warning(f"tushare未获取到行业数据")
                return None
            
            # 数据清洗和验证
            required_columns = ['ts_code', 'name', 'c_name']
            if not all(col in df.columns for col in required_columns):
                logger.error(f"tushare返回的数据缺少必要列，实际列: {list(df.columns)}")
                return None
            
            logger.info(f"tushare获取行业数据成功，共 {len(df)} 条记录")
            
            return df
        except Exception as e:
            logger.error(f"获取行业数据失败: {str(e)}")
            self._update_request_stats('industry', success=False)
            return None
    
    def get_macro_data(self, macro_code, start_date, end_date):
        """
        获取宏观经济数据
        
        Args:
            macro_code: 宏观经济指标代码
            start_date: 开始日期，格式'YYYYMMDD'
            end_date: 结束日期，格式'YYYYMMDD'
            
        Returns:
            pandas.DataFrame: 获取到的宏观经济数据，若获取失败返回None
        """
        if self.ts_api is None:
            logger.warning("Tushare API未初始化，无法获取数据")
            return None
        
        try:
            # 检查API积分等级是否满足门槛
            if not self._check_credit_level('macro'):
                logger.warning("API积分等级不足，无法获取宏观经济数据")
                return None
            
            # 控制请求频率
            self._control_request_rate()
            
            # 获取宏观经济数据
            df = self.ts_api.macro(cn_code=macro_code, start_date=start_date, end_date=end_date)
            
            # 更新请求统计
            self._update_request_stats('macro', success=True)
            
            if df.empty:
                logger.warning(f"tushare未获取到宏观经济数据")
                return None
            
            # 数据清洗和验证
            required_columns = ['date', 'value']
            if not all(col in df.columns for col in required_columns):
                logger.error(f"tushare返回的数据缺少必要列，实际列: {list(df.columns)}")
                return None
            
            # 数据格式转换
            df['date'] = pd.to_datetime(df['date'], format='%Y%m%d', errors='coerce')
            df['value'] = pd.to_numeric(df['value'], errors='coerce')
            
            # 移除无效行
            df = df.dropna(subset=['date', 'value'])
            
            if df.empty:
                logger.warning(f"tushare返回的宏观经济数据包含无效值")
                return None
            
            # 按日期排序
            df = df.sort_values('date')
            
            logger.info(f"tushare获取宏观经济数据成功，共 {len(df)} 条记录")
            
            return df
        except Exception as e:
            logger.error(f"获取宏观经济数据失败: {str(e)}")
            self._update_request_stats('macro', success=False)
            return None
    
    def sync_all_stocks(self, symbols, force_update=False, data_types=['daily']):
        """
        同步多个股票的数据
        
        Args:
            symbols: 股票代码列表
            force_update: 是否强制更新
            data_types: 数据类型列表，可选值：'daily'(日线), 'weekly'(周线), 'monthly'(月线), 'fq_daily'(复权日线)
            
        Returns:
            dict: 同步结果，键为股票代码，值为成功与否的布尔值
        """
        results = {}
        for symbol in symbols:
            logger.info(f"\n开始同步股票 {symbol} 的数据...")
            success = True
            for data_type in data_types:
                df = self.get_stock_data(symbol, force_update=force_update, data_type=data_type)
                if df is None:
                    success = False
            results[symbol] = success
            # 避免请求过于频繁，已在_get_tushare_data中实现频率控制
        
        logger.info(f"\n同步完成，成功 {sum(results.values())} 个，失败 {len(results) - sum(results.values())} 个")
        return results
    
    @cache()
    def _get_tushare_data(self, symbol, start_date, end_date, data_type='daily'):
        """
        使用tushare获取股票数据
        
        Args:
            symbol: 股票代码
            start_date: 开始日期，格式'YYYYMMDD'
            end_date: 结束日期，格式'YYYYMMDD'
            data_type: 数据类型，可选值：'daily'(日线), 'weekly'(周线), 'monthly'(月线), 'fq_daily'(复权日线)
            
        Returns:
            pandas.DataFrame: 获取到的数据，若获取失败返回None
        """
        if self.ts_api is None:
            logger.warning("Tushare API未初始化，无法获取数据")
            return None
        
        retry_count = 0
        while retry_count <= self.max_retries:
            try:
                # 转换股票代码格式，添加市场后缀
                if symbol.startswith('60'):
                    ts_code = f"{symbol}.SH"  # 沪市A股
                elif symbol.startswith('00') or symbol.startswith('30'):
                    ts_code = f"{symbol}.SZ"  # 深市A股
                else:
                    ts_code = symbol  # 已包含市场后缀
                
                logger.info(f"使用tushare获取股票 {ts_code} 的{data_type}数据")
                
                # 检查API积分等级是否满足门槛
                if not self._check_credit_level(data_type):
                    logger.warning(f"API积分等级不足，无法获取股票 {ts_code} 的{data_type}数据")
                    return None
                
                # 控制请求频率
                self._control_request_rate()
                
                # 根据数据类型调用不同的API
                if data_type == 'daily':
                    # 获取日线数据
                    df = self.ts_api.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
                elif data_type == 'weekly':
                    # 获取周线数据
                    df = self.ts_api.weekly(ts_code=ts_code, start_date=start_date, end_date=end_date)
                elif data_type == 'monthly':
                    # 获取月线数据
                    df = self.ts_api.monthly(ts_code=ts_code, start_date=start_date, end_date=end_date)
                elif data_type == 'fq_daily':
                    # 获取复权日线数据
                    df = self.ts_api.pro_bar(ts_code=ts_code, adj='qfq', start_date=start_date, end_date=end_date)
                else:
                    logger.error(f"不支持的数据类型: {data_type}")
                    return None
                
                # 更新请求统计
                self._update_request_stats(data_type, success=True)
                
                if df.empty:
                    logger.warning(f"tushare未获取到股票 {ts_code} 的{data_type}数据")
                    return None
                
                # 数据清洗和验证
                # 1. 检查必要列是否存在
                required_columns = ['trade_date', 'open', 'high', 'low', 'close', 'vol']
                if data_type != 'fq_daily':
                    required_columns.append('amount')
                
                if not all(col in df.columns for col in required_columns):
                    logger.error(f"tushare返回的数据缺少必要列，实际列: {list(df.columns)}")
                    return None
                
                # 2. 数据格式转换和清洗
                df['trade_date'] = pd.to_datetime(df['trade_date'], format='%Y%m%d', errors='coerce')
                
                # 3. 移除无效行
                df = df.dropna(subset=['trade_date'])
                if df.empty:
                    logger.warning(f"tushare返回的数据日期格式无效")
                    return None
                
                # 4. 数值列转换和验证
                numeric_columns = ['open', 'high', 'low', 'close', 'vol']
                if 'amount' in df.columns:
                    numeric_columns.append('amount')
                
                for col in numeric_columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                
                # 5. 移除数值无效的行
                df = df.dropna(subset=numeric_columns)
                if df.empty:
                    logger.warning(f"tushare返回的数据数值无效")
                    return None
                
                # 6. 移除异常值（例如价格为0或负数）
                df = df[(df['open'] > 0) & (df['high'] > 0) & (df['low'] > 0) & (df['close'] > 0)]
                df = df[df['vol'] >= 0]
                if 'amount' in df.columns:
                    df = df[df['amount'] >= 0]
                
                if df.empty:
                    logger.warning(f"tushare返回的数据包含异常值")
                    return None
                
                # 数据格式转换
                rename_map = {
                    'trade_date': 'date',
                    'vol': 'volume'
                }
                if 'amount' in df.columns:
                    rename_map['amount'] = 'amount'
                
                df = df.rename(columns=rename_map)
                
                # 计算涨跌幅
                df['change_percent'] = (df['close'] - df['open']) / df['open'] * 100
                
                # 按日期排序
                df = df.sort_values('date')
                
                # 重置索引
                df = df.reset_index(drop=True)
                
                # 保留需要的列
                columns = ['date', 'open', 'high', 'low', 'close', 'volume']
                if 'amount' in df.columns:
                    columns.append('amount')
                columns.append('change_percent')
                
                df = df[columns]
                
                logger.info(f"tushare获取{data_type}数据成功，共 {len(df)} 条记录")
                
                return df
            
            except Exception as e:
                retry_count += 1
                logger.error(f"tushare获取失败 (第 {retry_count} 次尝试): {str(e)}")
                # 更新请求统计（失败）
                self._update_request_stats('daily', success=False)
                
                if retry_count <= self.max_retries:
                    # 指数退避策略，等待时间逐渐增加
                    wait_time = self.retry_delay * (2 ** (retry_count - 1))
                    logger.info(f"将在 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"tushare获取失败，已达到最大重试次数 ({self.max_retries})")
                    return None
    
    @cache()
    def _get_akshare_data(self, symbol, start_date, end_date):
        """
        使用Akshare获取股票数据
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            DataFrame: 股票数据，包含日期、开盘、最高、最低、收盘、成交量等
        """
        if self.ak_api is None:
            logger.warning("Akshare API未初始化，无法获取数据")
            return None
        
        retry_count = 0
        while retry_count <= self.max_retries:
            try:
                logger.info(f"使用Akshare获取股票 {symbol} 从 {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')} 的数据")
                
                # 转换日期格式
                akshare_start_date = start_date.strftime('%Y%m%d')
                akshare_end_date = end_date.strftime('%Y%m%d')
                
                # 根据股票代码确定市场（上海或深圳）
                if symbol.startswith('60') or symbol.startswith('68'):
                    # 上海证券交易所
                    stock_code = f"sh{symbol}"
                elif symbol.startswith('00') or symbol.startswith('30'):
                    # 深圳证券交易所
                    stock_code = f"sz{symbol}"
                else:
                    # 默认使用上海
                    stock_code = f"sh{symbol}"
                
                # 使用akshare获取股票历史数据
                # 注意：akshare的stock_zh_a_hist函数需要调整日期格式
                df = self.ak_api.stock_zh_a_hist(
                    symbol=stock_code,
                    period="daily",  # 日线数据
                    start_date=akshare_start_date,
                    end_date=akshare_end_date,
                    adjust="qfq"  # 前复权
                )
                
                if df.empty:
                    logger.warning(f"Akshare未获取到股票 {symbol} 的数据")
                    return None
                
                # 数据清洗和验证
                # 检查必要列是否存在
                required_columns = ['日期', '开盘', '最高', '最低', '收盘', '成交量', '成交额']
                if not all(col in df.columns for col in required_columns):
                    logger.error(f"Akshare返回的数据缺少必要列，实际列: {list(df.columns)}")
                    return None
                
                # 数据格式转换
                df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
                
                # 移除无效行
                df = df.dropna(subset=['日期'])
                if df.empty:
                    logger.warning(f"Akshare返回的数据日期格式无效")
                    return None
                
                # 数值列转换和验证
                numeric_columns = ['开盘', '最高', '最低', '收盘', '成交量', '成交额']
                for col in numeric_columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                
                # 移除数值无效的行
                df = df.dropna(subset=numeric_columns)
                if df.empty:
                    logger.warning(f"Akshare返回的数据数值无效")
                    return None
                
                # 移除异常值（例如价格为0或负数）
                df = df[(df['开盘'] > 0) & (df['最高'] > 0) & (df['最低'] > 0) & (df['收盘'] > 0)]
                df = df[df['成交量'] >= 0]
                df = df[df['成交额'] >= 0]
                if df.empty:
                    logger.warning(f"Akshare返回的数据包含异常值")
                    return None
                
                # 重命名列以匹配系统标准
                df = df.rename(columns={
                    '日期': 'date',
                    '开盘': 'open',
                    '最高': 'high',
                    '最低': 'low',
                    '收盘': 'close',
                    '成交量': 'volume',
                    '成交额': 'amount'
                })
                
                # 计算涨跌幅
                df['change_percent'] = (df['close'] - df['open']) / df['open'] * 100
                
                # 按日期排序
                df = df.sort_values('date')
                
                # 重置索引
                df = df.reset_index(drop=True)
                
                # 保留需要的列
                df = df[['date', 'open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent']]
                
                logger.info(f"Akshare获取成功，共 {len(df)} 条记录")
                
                return df
                
            except Exception as e:
                retry_count += 1
                logger.error(f"Akshare获取失败 (第 {retry_count} 次尝试): {str(e)}")
                
                if retry_count <= self.max_retries:
                    # 指数退避策略，等待时间逐渐增加
                    wait_time = self.retry_delay * (2 ** (retry_count - 1))
                    logger.info(f"将在 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Akshare获取失败，已达到最大重试次数 ({self.max_retries})")
                    return None

    @cache()
    @cache()
    def _get_web_data(self, symbol, start_date, end_date):
        """
        使用东方财富API获取股票数据 - 增强版
        """
        try:
            logger.info(f"使用东方财富API获取股票 {symbol} 从 {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')} 的数据")
            
            # 东方财富API需要的市场前缀
            if symbol.startswith('60'):
                market = '1'
            elif symbol.startswith('00') or symbol.startswith('30'):
                market = '0'
            elif symbol.startswith('68'):
                market = '1'
            else:
                market = '0'
            
            # 构建东方财富API URL - 安全检查：使用HTTPS
            url = f"https://push2his.eastmoney.com/api/qt/stock/kline/get"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept-Language': 'zh-CN,zh;q=0.9',
                'Connection': 'keep-alive',
                'Referer': f'https://quote.eastmoney.com/{symbol}.html',
            }
            
            # 计算日期范围的天数 - 安全检查：限制最大请求天数
            days = (end_date - start_date).days + 1
            max_days = 730  # 最多请求2年的数据
            if days > max_days:
                logger.warning(f"请求天数超过限制，将分批次请求数据")
                
                # 分批次获取数据
                all_dfs = []
                current_start = start_date
                while current_start <= end_date:
                    current_end = current_start + timedelta(days=365)
                    if current_end > end_date:
                        current_end = end_date
                    
                    batch_df = self._get_web_data_batch(symbol, current_start, current_end, market, headers, url)
                    if batch_df is not None and not batch_df.empty:
                        all_dfs.append(batch_df)
                    
                    current_start = current_end + timedelta(days=1)
                
                if all_dfs:
                    # 合并所有批次的数据
                    df = pd.concat(all_dfs, ignore_index=True)
                    # 去重
                    df = df.drop_duplicates(subset=['date'], keep='last')
                    # 按日期排序
                    df = df.sort_values('date')
                    # 筛选日期范围
                    df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
                    # 重置索引
                    df = df.reset_index(drop=True)
                    
                    logger.info(f"东方财富API批量获取成功，共 {len(df)} 条记录")
                    return df
                else:
                    logger.warning(f"东方财富API分批次获取失败")
                    return None
            else:
                # 单次请求获取数据
                return self._get_web_data_batch(symbol, start_date, end_date, market, headers, url)
        
        except requests.exceptions.RequestException as e:
            logger.error(f"东方财富API网络请求失败: {str(e)}")
            return None
        except ValueError as e:
            logger.error(f"东方财富API数据解析失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"东方财富API获取失败: {str(e)}")
            return None
    
    def _get_web_data_batch(self, symbol, current_start, current_end, market, headers, url):
        """
        批量获取东方财富API数据
        """
        try:
            # 计算日期范围的天数
            days = (current_end - current_start).days + 1
            
            # 构建请求参数
            params = {
                'secid': f'{market}.{symbol}',
                'fields1': 'f1,f2,f3,f4,f5,f6',
                'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61',
                'klt': '101',  # 日线
                'fqt': '0',  # 不复权
                'end': '20500101',  # 结束日期，使用未来日期获取所有数据
                'lmt': days  # 数据条数
            }
            
            # 安全检查：设置超时和验证SSL证书，增加重试机制
            max_retries = 3
            for retry in range(max_retries):
                try:
                    response = requests.get(url, headers=headers, params=params, timeout=15, verify=True)
                    response.raise_for_status()
                    break
                except requests.exceptions.RequestException as e:
                    if retry == max_retries - 1:
                        logger.error(f"东方财富API请求失败，已达到最大重试次数: {str(e)}")
                        raise
                    logger.warning(f"东方财富API请求失败，将在 {2 ** retry} 秒后重试: {str(e)}")
                    time.sleep(2 ** retry)
            
            # 解析JSON数据 - 安全检查：验证JSON格式
            data = response.json()
            
            if data['data'] is None:
                logger.warning(f"东方财富API未获取到股票 {symbol} 的数据")
                return None
            
            # 解析K线数据
            klines = data['data']['klines']
            if not klines:
                logger.warning(f"东方财富API返回的K线数据为空")
                return None
            
            data_list = []
            
            for kline in klines:
                parts = kline.split(',')
                if len(parts) < 7:
                    continue
                
                try:
                    date_str = parts[0]
                    open_p = float(parts[1])
                    close_p = float(parts[2])
                    high_p = float(parts[3])
                    low_p = float(parts[4])
                    volume = int(float(parts[5]) * 100)  # 东方财富返回的是手，转换为股
                    amount = float(parts[6])  # 成交额，单位元
                    
                    # 数据验证：检查数值有效性
                    if open_p <= 0 or high_p <= 0 or low_p <= 0 or close_p <= 0:
                        continue
                    if volume < 0 or amount < 0:
                        continue
                    if high_p < max(open_p, close_p) or low_p > min(open_p, close_p):
                        continue
                    
                    # 计算涨跌幅
                    change_percent = (close_p - open_p) / open_p * 100 if open_p != 0 else 0
                    
                    data_list.append({
                        'date': pd.to_datetime(date_str, errors='coerce'),
                        'open': open_p,
                        'high': high_p,
                        'low': low_p,
                        'close': close_p,
                        'volume': volume,
                        'amount': amount,
                        'change_percent': change_percent
                    })
                except (ValueError, TypeError) as e:
                    logger.warning(f"解析K线数据失败: {str(e)}, 跳过该行数据")
                    continue
            
            if not data_list:
                logger.warning(f"东方财富API返回的数据无法解析")
                return None
            
            df = pd.DataFrame(data_list)
            
            # 数据清洗：移除无效日期
            df = df.dropna(subset=['date'])
            
            # 筛选日期范围
            df = df[(df['date'] >= current_start) & (df['date'] <= current_end)]
            
            if df.empty:
                logger.warning(f"东方财富API未获取到股票 {symbol} 在指定日期范围内的数据")
                return None
            
            # 按日期排序
            df = df.sort_values('date')
            
            # 去重：移除重复日期的数据
            df = df.drop_duplicates(subset=['date'], keep='last')
            
            # 重置索引
            df = df.reset_index(drop=True)
            
            logger.info(f"东方财富API获取成功，共 {len(df)} 条记录")
            return df
        
        except Exception as e:
            logger.error(f"东方财富API批量获取失败: {str(e)}")
            raise
    
    @cache()
    def _get_baostock_data(self, symbol, start_date, end_date):
        """
        使用baostock获取股票数据
        """
        if self.bs_api is None:
            logger.warning("Baostock API未初始化，无法获取数据")
            return None
        
        retry_count = 0
        while retry_count <= self.max_retries:
            try:
                # 转换股票代码格式，添加市场后缀
                if symbol.startswith('60'):
                    bs_code = f"sh.{symbol}"  # 沪市A股
                elif symbol.startswith('00') or symbol.startswith('30'):
                    bs_code = f"sz.{symbol}"  # 深市A股
                else:
                    bs_code = symbol  # 已包含市场后缀
                
                logger.info(f"使用baostock获取股票 {bs_code} 的数据")
                
                # 转换日期格式
                bs_start_date = start_date.strftime('%Y-%m-%d')
                bs_end_date = end_date.strftime('%Y-%m-%d')
                
                # 获取日线数据
                rs = self.bs_api.query_history_k_data_plus(bs_code,
                                                          "date,code,open,high,low,close,volume,amount,turn,tradestatus,pctChg,isST",
                                                          start_date=bs_start_date,
                                                          end_date=bs_end_date,
                                                          frequency="d",
                                                          adjustflag="3")
                
                if rs.error_code != '0':
                    logger.warning(f"baostock未获取到股票 {bs_code} 的数据: {rs.error_msg}")
                    return None
                
                # 数据清洗和验证
                data_list = []
                while (rs.error_code == '0') & rs.next():
                    data_list.append(rs.get_row_data())
                
                if not data_list:
                    logger.warning(f"baostock未获取到股票 {bs_code} 的数据")
                    return None
                
                df = pd.DataFrame(data_list, columns=rs.fields)
                
                # 数据类型转换
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
                df['open'] = pd.to_numeric(df['open'], errors='coerce')
                df['high'] = pd.to_numeric(df['high'], errors='coerce')
                df['low'] = pd.to_numeric(df['low'], errors='coerce')
                df['close'] = pd.to_numeric(df['close'], errors='coerce')
                df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
                df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
                df['pctChg'] = pd.to_numeric(df['pctChg'], errors='coerce')
                
                # 移除无效行
                df = df.dropna(subset=['date', 'open', 'high', 'low', 'close', 'volume'])
                
                if df.empty:
                    logger.warning(f"baostock返回的数据无效")
                    return None
                
                # 计算涨跌幅（使用pctChg字段，已由baostock计算）
                df['change_percent'] = df['pctChg']
                
                # 按日期排序
                df = df.sort_values('date')
                
                # 重置索引
                df = df.reset_index(drop=True)
                
                # 保留需要的列
                df = df[['date', 'open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent']]
                
                logger.info(f"baostock获取成功，共 {len(df)} 条记录")
                
                return df
            
            except Exception as e:
                retry_count += 1
                logger.error(f"baostock获取失败 (第 {retry_count} 次尝试): {str(e)}")
                
                if retry_count <= self.max_retries:
                    # 指数退避策略，等待时间逐渐增加
                    wait_time = self.retry_delay * (2 ** (retry_count - 1))
                    logger.info(f"将在 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"baostock获取失败，已达到最大重试次数 ({self.max_retries})")
                    return None
    
    @cache()
    def _get_sina_data(self, symbol, start_date, end_date):
        """
        使用新浪财经获取股票数据
        """
        try:
            logger.info(f"使用新浪财经获取股票 {symbol} 的数据")
            
            # 新浪财经股票代码格式转换
            if symbol.startswith('60'):
                sina_code = f"sh{symbol}"  # 沪市A股
            elif symbol.startswith('00') or symbol.startswith('30'):
                sina_code = f"sz{symbol}"  # 深市A股
            else:
                sina_code = symbol
            
            # 构建新浪财经API URL
            url = f"https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketData.getKLineData?symbol={sina_code}&scale=240&datalen=1000"
            
            # 设置请求头
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'zh-CN,zh;q=0.9',
            }
            
            # 发送请求
            response = self.sina_api.get(url, headers=headers, timeout=15, verify=True)
            response.raise_for_status()
            
            # 解析JSON数据
            data = response.json()
            
            if not data:
                logger.warning(f"新浪财经未获取到股票 {symbol} 的数据")
                return None
            
            # 转换为DataFrame
            df = pd.DataFrame(data)
            
            # 数据类型转换
            df['day'] = pd.to_datetime(df['day'], errors='coerce')
            numeric_columns = ['open', 'high', 'low', 'close', 'volume']
            for col in numeric_columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # 移除无效行
            df = df.dropna(subset=['day', 'open', 'high', 'low', 'close', 'volume'])
            
            if df.empty:
                logger.warning(f"新浪财经返回的数据无效")
                return None
            
            # 计算成交额（新浪财经没有直接提供，使用收盘价*成交量估算）
            df['amount'] = df['close'] * df['volume']
            
            # 计算涨跌幅
            df['change_percent'] = (df['close'] - df['open']) / df['open'] * 100
            
            # 按日期排序
            df = df.sort_values('day')
            
            # 筛选日期范围
            df = df[(df['day'] >= start_date) & (df['day'] <= end_date)]
            
            if df.empty:
                logger.warning(f"新浪财经未获取到股票 {symbol} 在指定日期范围内的数据")
                return None
            
            # 重命名列
            df = df.rename(columns={'day': 'date'})
            
            # 保留需要的列
            df = df[['date', 'open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent']]
            
            # 重置索引
            df = df.reset_index(drop=True)
            
            logger.info(f"新浪财经获取成功，共 {len(df)} 条记录")
            
            return df
        
        except Exception as e:
            logger.error(f"新浪财经获取失败: {str(e)}")
            return None
    
    @cache()
    def _get_yahoo_data(self, symbol, start_date, end_date):
        """
        使用Yahoo Finance获取股票数据
        """
        try:
            logger.info(f"使用Yahoo Finance获取股票 {symbol} 的数据")
            
            # Yahoo Finance股票代码格式转换
            if symbol.startswith('60'):
                yahoo_code = f"{symbol}.SS"  # 沪市A股
            elif symbol.startswith('00') or symbol.startswith('30'):
                yahoo_code = f"{symbol}.SZ"  # 深市A股
            else:
                yahoo_code = symbol
            
            # 转换日期为时间戳（秒）
            start_timestamp = int(start_date.timestamp())
            end_timestamp = int(end_date.timestamp())
            
            # 构建Yahoo Finance API URL
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_code}?period1={start_timestamp}&period2={end_timestamp}&interval=1d"
            
            # 设置请求头
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'en-US,en;q=0.9',
            }
            
            # 发送请求
            response = self.yahoo_api.get(url, headers=headers, timeout=15, verify=True)
            response.raise_for_status()
            
            # 解析JSON数据
            data = response.json()
            
            if 'chart' not in data or 'result' not in data['chart'] or not data['chart']['result']:
                logger.warning(f"Yahoo Finance未获取到股票 {symbol} 的数据")
                return None
            
            chart_data = data['chart']['result'][0]
            
            # 提取数据
            timestamps = chart_data['timestamp']
            quotes = chart_data['indicators']['quote'][0]
            
            # 转换为DataFrame
            df = pd.DataFrame({
                'date': pd.to_datetime(timestamps, unit='s'),
                'open': quotes['open'],
                'high': quotes['high'],
                'low': quotes['low'],
                'close': quotes['close'],
                'volume': quotes['volume']
            })
            
            # 移除无效行
            df = df.dropna()
            
            if df.empty:
                logger.warning(f"Yahoo Finance返回的数据无效")
                return None
            
            # 计算成交额（收盘价 * 成交量）
            df['amount'] = df['close'] * df['volume']
            
            # 计算涨跌幅
            df['change_percent'] = (df['close'] - df['open']) / df['open'] * 100
            
            # 按日期排序
            df = df.sort_values('date')
            
            # 筛选日期范围
            df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
            
            if df.empty:
                logger.warning(f"Yahoo Finance未获取到股票 {symbol} 在指定日期范围内的数据")
                return None
            
            # 保留需要的列
            df = df[['date', 'open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent']]
            
            # 重置索引
            df = df.reset_index(drop=True)
            
            logger.info(f"Yahoo Finance获取成功，共 {len(df)} 条记录")
            
            return df
        
        except Exception as e:
            logger.error(f"Yahoo Finance获取失败: {str(e)}")
            return None
    
    def _generate_simulated_data(self, symbol, start_date, end_date):
        """
        生成模拟股票数据
        """
        try:
            logger.info(f"正在生成股票 {symbol} 从 {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')} 的模拟数据...")
            
            # 生成日期序列
            date_range = pd.date_range(start=start_date, end=end_date, freq='B')  # B表示工作日
            
            # 生成模拟数据
            np.random.seed(int(symbol))  # 使用股票代码作为随机种子，保证同一股票数据一致
            
            # 生成开盘价（假设初始价格为10元，每天有小幅波动）
            base_price = 10.0
            open_prices = []
            current_price = base_price
            for _ in range(len(date_range)):
                # 每天价格波动范围为-2%到+2%
                change = np.random.normal(0, 0.02)  # 正态分布，均值0，标准差0.02
                current_price *= (1 + change)
                open_prices.append(current_price)
            
            # 生成收盘价（在开盘价基础上有小幅波动）
            close_prices = []
            for open_p in open_prices:
                # 收盘价在开盘价的-1%到+1%之间波动
                change = np.random.normal(0, 0.01)  # 正态分布，均值0，标准差0.01
                close_p = open_p * (1 + change)
                close_prices.append(close_p)
            
            # 生成最高价和最低价（最高价高于开盘和收盘，最低价低于开盘和收盘）
            high_prices = []
            low_prices = []
            for open_p, close_p in zip(open_prices, close_prices):
                high = max(open_p, close_p) * (1 + np.random.uniform(0, 0.02))  # 最高价比最高的还高0-2%
                low = min(open_p, close_p) * (1 - np.random.uniform(0, 0.02))  # 最低价比最低的还低0-2%
                high_prices.append(high)
                low_prices.append(low)
            
            # 生成成交量（假设平均每天1000万股，有波动）
            volumes = np.random.normal(10000000, 2000000, len(date_range)).astype(int)  # 均值1000万，标准差200万
            volumes = np.maximum(volumes, 1000000)  # 成交量至少100万股
            
            # 生成成交金额（收盘价 * 成交量）
            amounts = [close_p * volume for close_p, volume in zip(close_prices, volumes)]
            
            # 计算涨跌幅
            change_percents = [(close_p - open_p) / open_p * 100 for open_p, close_p in zip(open_prices, close_prices)]
            
            # 创建DataFrame
            df = pd.DataFrame({
                'date': date_range,
                'open': open_prices,
                'high': high_prices,
                'low': low_prices,
                'close': close_prices,
                'volume': volumes,
                'amount': amounts,
                'change_percent': change_percents
            })
            
            # 格式化日期
            df['date'] = pd.to_datetime(df['date'])
            
            # 重置索引
            df = df.reset_index(drop=True)
            
            logger.info(f"模拟数据生成成功，共 {len(df)} 条记录")
            return df
            
        except Exception as e:
            logger.error(f"生成模拟数据失败: {str(e)}")
            return None


    def _get_tiingo_data(self, symbol, start_date, end_date):
        """
        使用Tiingo API获取股票数据
        
        Args:
            symbol: 股票代码（Tiingo使用ticker格式，如'aapl'代表苹果公司）
            start_date: 开始日期（datetime对象）
            end_date: 结束日期（datetime对象）
        
        Returns:
            pandas.DataFrame: 获取到的数据，失败返回None
        """
        try:
            if not config.TIINGO_API_KEY:
                logger.warning("Tiingo API密钥未配置")
                return None
            
            logger.info(f"正在从Tiingo获取股票 {symbol} 从 {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')} 的数据...")
            
            # 转换日期格式为Tiingo要求的格式（YYYY-MM-DD）
            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
            
            # 构建请求URL和参数
            url = f"{config.TIINGO_BASE_URL}daily/{symbol}/prices"
            params = {
                'token': config.TIINGO_API_KEY,
                'startDate': start_date_str,
                'endDate': end_date_str,
                'format': 'json'
            }
            
            # 发送请求
            response = self.tiingo_api.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # 解析响应
            data = response.json()
            
            if not data or not isinstance(data, list):
                logger.warning(f"Tiingo API返回的数据格式异常: {type(data)}")
                return None
            
            # 转换为DataFrame
            df = pd.DataFrame(data)
            
            # 重命名字段以匹配系统统一格式
            field_mapping = {
                'date': 'date',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume',
                'adjOpen': 'adj_open',
                'adjHigh': 'adj_high',
                'adjLow': 'adj_low',
                'adjClose': 'adj_close',
                'adjVolume': 'adj_volume'
            }
            
            for old_name, new_name in field_mapping.items():
                if old_name in df.columns:
                    df = df.rename(columns={old_name: new_name})
            
            # 确保日期字段是datetime类型
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
            
            # 添加涨跌幅计算
            if 'adj_close' in df.columns and 'change_percent' not in df.columns:
                df['change_percent'] = df['adj_close'].pct_change() * 100
            else:
                df['change_percent'] = df['close'].pct_change() * 100
            
            # 添加成交额字段（Tiingo不直接提供，可以计算）
            if 'close' in df.columns and 'volume' in df.columns and 'amount' not in df.columns:
                df['amount'] = df['close'] * df['volume']
            
            # 筛选必填字段
            required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
            for col in required_columns:
                if col not in df.columns:
                    df[col] = None
            
            # 按日期排序
            df = df.sort_values('date')
            
            # 重置索引
            df = df.reset_index(drop=True)
            
            logger.info(f"Tiingo获取成功，共 {len(df)} 条记录")
            
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"网络请求错误（Tiingo API）: {str(e)}")
            return None
        except ValueError as e:
            logger.error(f"数据解析错误（Tiingo API）: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"未知错误（Tiingo API）: {str(e)}")
            return None

if __name__ == "__main__":
    # 测试代码
    spider = StockSpider()
    # 获取浦发银行（600000）最近30天的数据
    df = spider.get_stock_data('600000')
    if df is not None:
        logger.info("\n数据预览：")
        logger.info(df.tail())