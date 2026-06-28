import time
import psutil
import threading
from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    Summary,
    start_http_server
)
from typing import Dict, Any

# 定义指标

# 请求计数器
REQUESTS_TOTAL = Counter(
    'stock_quant_requests_total', 
    'Total number of requests',
    ['method', 'endpoint', 'status_code']
)

# 请求持续时间直方图
REQUEST_DURATION = Histogram(
    'stock_quant_request_duration_seconds', 
    'Request duration in seconds',
    ['method', 'endpoint', 'status_code'],
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0)
)

# 缓存命中率
CACHE_HITS = Counter(
    'stock_quant_cache_hits_total',
    'Total number of cache hits',
    ['cache_type']  # memory, redis, disk
)

# 缓存未命中数
CACHE_MISSES = Counter(
    'stock_quant_cache_misses_total',
    'Total number of cache misses'
)

# 缓存大小
CACHE_SIZE = Gauge(
    'stock_quant_cache_size_bytes',
    'Current cache size in bytes'
)

# 系统指标
SYSTEM_CPU_UTILIZATION = Gauge(
    'stock_quant_system_cpu_utilization',
    'Current CPU utilization percentage'
)

SYSTEM_MEMORY_USAGE = Gauge(
    'stock_quant_system_memory_usage_bytes',
    'Current memory usage in bytes'
)

SYSTEM_DISK_USAGE = Gauge(
    'stock_quant_system_disk_usage_bytes',
    'Current disk usage in bytes'
)

SYSTEM_UPTIME = Gauge(
    'stock_quant_system_uptime_seconds',
    'System uptime in seconds'
)

# 应用指标
APP_TASKS_COMPLETED = Counter(
    'stock_quant_app_tasks_completed_total',
    'Total number of completed tasks',
    ['task_type']
)

APP_TASKS_FAILED = Counter(
    'stock_quant_app_tasks_failed_total',
    'Total number of failed tasks',
    ['task_type']
)

APP_TASKS_DURATION = Histogram(
    'stock_quant_app_task_duration_seconds',
    'Task duration in seconds',
    ['task_type'],
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0)
)

APP_UPTIME = Gauge(
    'stock_quant_app_uptime_seconds',
    'Application uptime in seconds'
)

# 数据质量指标
DATA_QUALITY_ISSUES = Counter(
    'stock_quant_data_quality_issues_total',
    'Total number of data quality issues',
    ['issue_type']
)

# 初始化应用启动时间
APP_START_TIME = time.time()

class MetricsCollector:
    """
    指标收集器，用于定期收集系统和应用指标
    """
    def __init__(self, port: int = 8000, interval: int = 5):
        """
        初始化指标收集器
        
        Args:
            port: Prometheus HTTP服务器端口
            interval: 指标收集间隔（秒）
        """
        self.port = port
        self.interval = interval
        self.running = False
        self.thread = None
        
    def start(self):
        """
        启动指标收集器
        """
        if not self.running:
            # 启动Prometheus HTTP服务器
            start_http_server(self.port)
            print(f"INFO: Prometheus metrics server started on port {self.port}")
            
            # 启动指标收集线程
            self.running = True
            self.thread = threading.Thread(target=self._collect_metrics, daemon=True)
            self.thread.start()
            print(f"INFO: Metrics collector started with interval {self.interval} seconds")
    
    def stop(self):
        """
        停止指标收集器
        """
        if self.running:
            self.running = False
            if self.thread:
                self.thread.join()
            print("INFO: Metrics collector stopped")
    
    def _collect_metrics(self):
        """
        定期收集指标
        """
        while self.running:
            self._collect_system_metrics()
            self._collect_app_metrics()
            time.sleep(self.interval)
    
    def _collect_system_metrics(self):
        """
        收集系统指标
        """
        # CPU利用率
        SYSTEM_CPU_UTILIZATION.set(psutil.cpu_percent())
        
        # 内存使用情况
        mem = psutil.virtual_memory()
        SYSTEM_MEMORY_USAGE.set(mem.used)
        
        # 磁盘使用情况
        disk = psutil.disk_usage('/')
        SYSTEM_DISK_USAGE.set(disk.used)
        
        # 系统 uptime
        SYSTEM_UPTIME.set(time.time() - psutil.boot_time())
    
    def _collect_app_metrics(self):
        """
        收集应用指标
        """
        # 应用 uptime
        APP_UPTIME.set(time.time() - APP_START_TIME)

# 创建全局指标收集器实例
_metrics_collector = MetricsCollector()

def get_metrics_collector() -> MetricsCollector:
    """
    获取指标收集器实例
    
    Returns:
        指标收集器实例
    """
    return _metrics_collector

def start_metrics_server(port: int = 8000, interval: int = 5):
    """
    启动指标服务器
    
    Args:
        port: Prometheus HTTP服务器端口
        interval: 指标收集间隔（秒）
    """
    collector = get_metrics_collector()
    collector.start()

def stop_metrics_server():
    """
    停止指标服务器
    """
    collector = get_metrics_collector()
    collector.stop()

# 装饰器，用于记录请求指标
def track_request(method: str, endpoint: str):
    """
    装饰器，用于记录请求指标
    
    Args:
        method: 请求方法
        endpoint: 请求端点
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            status_code = 200
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception:
                status_code = 500
                raise
            finally:
                duration = time.time() - start_time
                REQUESTS_TOTAL.labels(method=method, endpoint=endpoint, status_code=status_code).inc()
                REQUEST_DURATION.labels(method=method, endpoint=endpoint, status_code=status_code).observe(duration)
        return wrapper
    return decorator

# 装饰器，用于记录任务执行时间
def track_task(task_type: str):
    """
    装饰器，用于记录任务执行时间和结果
    
    Args:
        task_type: 任务类型
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                APP_TASKS_COMPLETED.labels(task_type=task_type).inc()
                return result
            except Exception:
                APP_TASKS_FAILED.labels(task_type=task_type).inc()
                raise
            finally:
                duration = time.time() - start_time
                APP_TASKS_DURATION.labels(task_type=task_type).observe(duration)
        return wrapper
    return decorator
