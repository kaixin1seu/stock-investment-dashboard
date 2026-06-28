#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统监控模块
用于监控系统资源使用情况和健康状态
创建时间：2026-01-10
作者：AI助手
"""

import psutil
import logging
from datetime import datetime
from typing import Dict, Any

# 设置日志记录器
logger = logging.getLogger('system_monitor')

class SystemMonitor:
    """
    系统监控类，用于监控系统资源使用情况和健康状态
    """
    
    def __init__(self):
        """
        初始化系统监控器
        """
        self.logger = logging.getLogger('system_monitor')
        self.logger.info("系统监控器已初始化")
    
    def get_system_stats(self) -> Dict[str, Any]:
        """
        获取系统资源使用统计信息
        """
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # 内存使用情况
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_used = memory.used / (1024 ** 3)  # GB
            memory_total = memory.total / (1024 ** 3)  # GB
            
            # 磁盘使用情况
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            disk_used = disk.used / (1024 ** 3)  # GB
            disk_total = disk.total / (1024 ** 3)  # GB
            
            # 系统启动时间
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            uptime = datetime.now() - boot_time
            
            # 网络连接数
            network_connections = len(psutil.net_connections())
            
            # 进程数
            process_count = len(psutil.pids())
            
            stats = {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': cpu_percent,
                'memory': {
                    'percent': memory_percent,
                    'used_gb': round(memory_used, 2),
                    'total_gb': round(memory_total, 2)
                },
                'disk': {
                    'percent': disk_percent,
                    'used_gb': round(disk_used, 2),
                    'total_gb': round(disk_total, 2)
                },
                'uptime_seconds': int(uptime.total_seconds()),
                'network_connections': network_connections,
                'process_count': process_count
            }
            
            self.logger.debug(f"系统资源统计: {stats}")
            return stats
            
        except Exception as e:
            self.logger.error(f"获取系统资源统计失败: {e}")
            raise
    
    def check_system_health(self) -> Dict[str, Any]:
        """
        检查系统健康状态
        """
        try:
            stats = self.get_system_stats()
            
            # 健康状态评估
            health_status = {
                'status': 'healthy',
                'issues': [],
                'suggestions': []
            }
            
            # CPU健康检查
            if stats['cpu_percent'] > 90:
                health_status['status'] = 'warning'
                health_status['issues'].append('CPU使用率过高')
                health_status['suggestions'].append('关闭不必要的进程或应用程序')
            
            # 内存健康检查
            if stats['memory']['percent'] > 90:
                health_status['status'] = 'warning'
                health_status['issues'].append('内存使用率过高')
                health_status['suggestions'].append('关闭不必要的进程或应用程序')
            
            # 磁盘健康检查
            if stats['disk']['percent'] > 90:
                health_status['status'] = 'warning'
                health_status['issues'].append('磁盘空间不足')
                health_status['suggestions'].append('清理磁盘空间或扩展磁盘容量')
            elif stats['disk']['percent'] > 80:
                health_status['status'] = 'info'
                health_status['issues'].append('磁盘空间即将不足')
                health_status['suggestions'].append('考虑清理磁盘空间')
            
            health_status['stats'] = stats
            
            self.logger.info(f"系统健康状态: {health_status['status']}")
            return health_status
            
        except Exception as e:
            self.logger.error(f"检查系统健康状态失败: {e}")
            raise
    
    def check_process_health(self, process_name: str) -> Dict[str, Any]:
        """
        检查指定进程的健康状态
        """
        try:
            process_health = {
                'process_name': process_name,
                'found': False,
                'status': 'not_running',
                'pid': None,
                'cpu_percent': 0,
                'memory_percent': 0,
                'create_time': None
            }
            
            # 查找指定名称的进程
            for proc in psutil.process_iter(['pid', 'name', 'create_time']):
                if process_name.lower() in proc.info['name'].lower():
                    process_health['found'] = True
                    process_health['pid'] = proc.info['pid']
                    process_health['status'] = 'running'
                    process_health['create_time'] = datetime.fromtimestamp(proc.info['create_time']).isoformat()
                    
                    # 获取进程资源使用情况
                    try:
                        process = psutil.Process(proc.info['pid'])
                        process_health['cpu_percent'] = process.cpu_percent(interval=0.1)
                        process_health['memory_percent'] = process.memory_percent()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                    
                    break
            
            self.logger.debug(f"进程健康状态: {process_health}")
            return process_health
            
        except Exception as e:
            self.logger.error(f"检查进程健康状态失败: {e}")
            raise
    
    def log_system_health(self):
        """
        记录系统健康状态到日志
        """
        try:
            health_status = self.check_system_health()
            
            if health_status['status'] == 'healthy':
                self.logger.info(f"系统健康状态良好: CPU={health_status['stats']['cpu_percent']}%, "
                               f"内存={health_status['stats']['memory']['percent']}%, "
                               f"磁盘={health_status['stats']['disk']['percent']}%")
            elif health_status['status'] == 'warning':
                self.logger.warning(f"系统健康状态警告: {', '.join(health_status['issues'])}")
                for suggestion in health_status['suggestions']:
                    self.logger.warning(f"建议: {suggestion}")
            
        except Exception as e:
            self.logger.error(f"记录系统健康状态失败: {e}")

# 单例模式
_system_monitor_instance = None

def get_system_monitor() -> SystemMonitor:
    """
    获取系统监控器实例（单例模式）
    """
    global _system_monitor_instance
    if _system_monitor_instance is None:
        _system_monitor_instance = SystemMonitor()
    return _system_monitor_instance

if __name__ == "__main__":
    # 测试系统监控器
    monitor = SystemMonitor()
    stats = monitor.get_system_stats()
    print("系统资源统计:")
    print(f"CPU使用率: {stats['cpu_percent']}%")
    print(f"内存使用率: {stats['memory']['percent']}% ({stats['memory']['used_gb']}GB / {stats['memory']['total_gb']}GB)")
    print(f"磁盘使用率: {stats['disk']['percent']}% ({stats['disk']['used_gb']}GB / {stats['disk']['total_gb']}GB)")
    print(f"系统运行时间: {stats['uptime_seconds']}秒")
    print(f"网络连接数: {stats['network_connections']}")
    print(f"进程数: {stats['process_count']}")
    
    # 检查系统健康状态
    health = monitor.check_system_health()
    print(f"\n系统健康状态: {health['status']}")
    if health['issues']:
        print(f"问题: {', '.join(health['issues'])}")
    if health['suggestions']:
        print(f"建议: {', '.join(health['suggestions'])}")
    
    # 检查Streamlit进程
    streamlit_health = monitor.check_process_health('streamlit')
    print(f"\nStreamlit进程状态: {streamlit_health['status']}")
    if streamlit_health['found']:
        print(f"PID: {streamlit_health['pid']}")
        print(f"CPU使用率: {streamlit_health['cpu_percent']}%")
        print(f"内存使用率: {streamlit_health['memory_percent']}%")
        print(f"创建时间: {streamlit_health['create_time']}")
