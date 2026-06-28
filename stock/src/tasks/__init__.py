# 任务模块初始化文件，用于Celery自动发现任务

# 导入所有任务模块，确保Celery能够发现它们
from . import data_tasks
