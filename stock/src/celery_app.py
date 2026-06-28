import os
import sys
from pathlib import Path
from datetime import timedelta

# 设置项目根目录
sys.path.append(str(Path(__file__).parent.parent.absolute()))

from celery import Celery
from config import Config

# 获取配置
config = Config.get_instance()

# 创建Celery应用
app = Celery('stock_quant')

# 配置Celery
app.conf.update(
    # 基本配置
    broker_url=f'redis://{config.REDIS_HOST}:{config.REDIS_PORT}/{config.REDIS_DB}',
    result_backend=f'redis://{config.REDIS_HOST}:{config.REDIS_PORT}/{config.REDIS_DB}',
    
    # 任务配置
    task_serializer='pickle',
    result_serializer='pickle',
    accept_content=['pickle', 'json'],
    
    # 时区配置
    timezone='Asia/Shanghai',
    enable_utc=True,
    
    # 任务超时配置
    task_time_limit=3600,  # 任务超时时间（秒）
    task_soft_time_limit=3000,  # 任务软超时时间（秒）
    
    # 任务重试配置
    task_retry_backoff=2,  # 重试退避因子
    task_retry_backoff_max=60,  # 最大重试退避时间（秒）
    task_max_retries=3,  # 最大重试次数
    
    # 周期性任务配置
    beat_schedule={
        # 示例：每天凌晨2点执行数据更新任务
        'update-stock-data-daily': {
            'task': 'src.tasks.data_tasks.update_daily_stock_data',
            'schedule': timedelta(days=1),
            'args': (),
        },
        # 示例：每小时执行数据检查任务
        'check-data-quality-hourly': {
            'task': 'src.tasks.data_tasks.check_data_quality',
            'schedule': timedelta(hours=1),
            'args': (),
        },
    },
    
    # 并发配置
    worker_concurrency=4,  # 并发工作进程数
    worker_prefetch_multiplier=1,  # 每个工作进程预取任务数
    
    # 日志配置
    worker_log_color=True,
    worker_log_format='[%(asctime)s: %(levelname)s/%(processName)s] %(name)s %(message)s',
    worker_task_log_format='[%(asctime)s: %(levelname)s/%(processName)s] %(name)s %(message)s',
)

# 自动发现任务
app.autodiscover_tasks(['src.tasks'])

if __name__ == '__main__':
    app.start()
