#!/usr/bin/env python3
"""
生成原因：创建统一的三服务启动脚本，解决localhost连接问题
关键信息：一键启动前端、数据服务、策略服务，自动检测端口占用和依赖关系
"""

import os
import sys
import time
import subprocess
from pathlib import Path
from datetime import datetime
import signal

# ANSI颜色代码
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

# 服务配置
SERVICES = {
    'frontend': {
        'name': '前端服务',
        'path': 'frontend',
        'command': ['npm', 'run', 'dev'],
        'port': 5173,
        'color': Colors.CYAN,
        'startup_delay': 5
    },
    'data_service': {
        'name': '数据服务',
        'path': 'stock/services/data_service',
        'command': [sys.executable, 'main.py'],
        'port': 8001,
        'color': Colors.BLUE,
        'startup_delay': 3
    },
    'strategy_service': {
        'name': '策略服务',
        'path': 'stock/services/strategy_service',
        'command': [sys.executable, 'main.py'],
        'port': 8002,
        'color': Colors.YELLOW,
        'startup_delay': 3
    }
}

class ServiceManager:
    def __init__(self):
        self.root_dir = Path(__file__).parent
        self.processes = {}
        self.logs_dir = self.root_dir / 'logs'
        self.logs_dir.mkdir(exist_ok=True)
        
        # 设置环境变量
        os.environ['DATA_SERVICE_HOST'] = 'localhost'
        os.environ['DATA_SERVICE_PORT'] = '8001'
        os.environ['STRATEGY_SERVICE_HOST'] = 'localhost'
        os.environ['STRATEGY_SERVICE_PORT'] = '8002'
        os.environ['LOG_LEVEL'] = 'info'
        os.environ['DEBUG'] = 'true'
        
    def print_header(self):
        """打印启动头信息"""
        print(f"{Colors.BOLD}{Colors.GREEN}{'='*80}{Colors.RESET}")
        print(f"{Colors.BOLD}{Colors.GREEN}股票量化投资系统 - 本地开发环境启动器{Colors.RESET}")
        print(f"{Colors.BOLD}{Colors.GREEN}{'='*80}{Colors.RESET}")
        print()
        print(f"{Colors.YELLOW}启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.RESET}")
        print(f"{Colors.YELLOW}项目根目录: {self.root_dir}{Colors.RESET}")
        print(f"{Colors.YELLOW}日志目录: {self.logs_dir}{Colors.RESET}")
        print()
        
    def check_port(self, port):
        """检查端口是否被占用"""
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('localhost', port))
                return True
            except socket.error:
                return False
                
    def wait_for_service(self, service_name, port, timeout=30):
        """等待服务启动"""
        import requests
        start_time = time.time()
        url = f"http://localhost:{port}/health" if service_name != 'frontend' else f"http://localhost:{port}"
        
        print(f"{Colors.YELLOW}等待 {service_name} 启动...{Colors.RESET}", end='', flush=True)
        
        while time.time() - start_time < timeout:
            try:
                if service_name == 'frontend':
                    # 前端服务不需要健康检查，只要端口能连接即可
                    if self.check_port(port):
                        time.sleep(2)  # 额外等待前端编译
                        print(f"{Colors.GREEN} ✓{Colors.RESET}")
                        return True
                else:
                    response = requests.get(url, timeout=1)
                    if response.status_code == 200:
                        print(f"{Colors.GREEN} ✓{Colors.RESET}")
                        return True
            except:
                time.sleep(0.5)
                print(".", end='', flush=True)
        
        print(f"{Colors.RED} ✗ (超时){Colors.RESET}")
        return False
        
    def start_service(self, service_key, config):
        """启动单个服务"""
        print(f"\n{config['color']}{Colors.BOLD}启动 {config['name']}...{Colors.RESET}")
        print(f"{Colors.YELLOW}  端口: {config['port']}{Colors.RESET}")
        print(f"{Colors.YELLOW}  目录: {config['path']}{Colors.RESET}")
        print(f"{Colors.YELLOW}  命令: {' '.join(config['command'])}{Colors.RESET}")
        
        # 检查端口
        if not self.check_port(config['port']):
            print(f"{Colors.RED}  ✗ 端口 {config['port']} 已被占用{Colors.RESET}")
            return False
            
        try:
            # 切换到服务目录
            service_dir = self.root_dir / config['path']
            os.chdir(service_dir)
            
            # 创建日志文件
            log_file = self.logs_dir / f"{service_key}_{datetime.now().strftime('%Y%m%d')}.log"
            
            # 启动进程
            process = subprocess.Popen(
                config['command'],
                stdout=open(log_file, 'w', encoding='utf-8'),
                stderr=subprocess.STDOUT,
                env=os.environ.copy()
            )
            
            self.processes[service_key] = {
                'process': process,
                'config': config,
                'log_file': log_file
            }
            
            print(f"{Colors.GREEN}  ✓ 进程已启动 (PID: {process.pid}){Colors.RESET}")
            print(f"{Colors.YELLOW}  日志: {log_file}{Colors.RESET}")
            
            return True
            
        except Exception as e:
            print(f"{Colors.RED}  ✗ 启动失败: {str(e)}{Colors.RESET}")
            return False
            
    def print_service_urls(self):
        """打印服务访问地址"""
        print(f"\n{Colors.BOLD}{Colors.GREEN}{'='*80}{Colors.RESET}")
        print(f"{Colors.BOLD}{Colors.GREEN}服务访问地址{Colors.RESET}")
        print(f"{Colors.BOLD}{Colors.GREEN}{'='*80}{Colors.RESET}")
        print()
        
        for service_key, service_data in self.processes.items():
            config = service_data['config']
            port = config['port']
            
            if service_key == 'frontend':
                print(f"{config['color']}{Colors.BOLD}{config['name']}{Colors.RESET}")
                print(f"  访问地址: {Colors.YELLOW}http://localhost:{port}{Colors.RESET}")
                print(f"  后台地址: {Colors.YELLOW}http://localhost:{port}{Colors.RESET}")
            else:
                print(f"{config['color']}{Colors.BOLD}{config['name']}{Colors.RESET}")
                print(f"  API文档: {Colors.YELLOW}http://localhost:{port}/docs{Colors.RESET}")
                print(f"  健康检查: {Colors.YELLOW}http://localhost:{port}/health{Colors.RESET}")
            print()
            
    def stop_all_services(self, signum=None, frame=None):
        """停止所有服务"""
        print(f"\n{Colors.RED}{Colors.BOLD}\n正在停止所有服务...{Colors.RESET}")
        
        for service_key, service_data in self.processes.items():
            process = service_data['process']
            config = service_data['config']
            
            print(f"  停止 {config['name']} (PID: {process.pid})...", end='', flush=True)
            
            try:
                process.terminate()
                process.wait(timeout=5)
                print(f"{Colors.GREEN} ✓{Colors.RESET}")
            except:
                try:
                    process.kill()
                    print(f"{Colors.YELLOW} ✓ (强制终止){Colors.RESET}")
                except:
                    print(f"{Colors.RED} ✗ (失败){Colors.RESET}")
        
        print(f"\n{Colors.GREEN}所有服务已停止{Colors.RESET}")
        sys.exit(0)
        
    def run(self):
        """主运行逻辑"""
        self.print_header()
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, self.stop_all_services)
        signal.signal(signal.SIGTERM, self.stop_all_services)
        
        # 启动所有服务
        print(f"{Colors.BOLD}{Colors.CYAN}正在启动服务...{Colors.RESET}\n")
        
        for service_key, config in SERVICES.items():
            if not self.start_service(service_key, config):
                print(f"\n{Colors.RED}启动失败，正在清理...{Colors.RESET}")
                self.stop_all_services()
                return
                
            # 等待服务启动
            time.sleep(config['startup_delay'])
            
            # 等待服务就绪
            if not self.wait_for_service(config['name'], config['port']):
                print(f"\n{Colors.RED}{config['name']} 启动超时{Colors.RESET}")
                self.stop_all_services()
                return
        
        # 打印服务信息
        self.print_service_urls()
        
        print(f"{Colors.GREEN}{Colors.BOLD}\n✓ 所有服务启动成功！{Colors.RESET}")
        print(f"{Colors.YELLOW}按 Ctrl+C 停止所有服务{Colors.RESET}\n")
        
        # 等待中断信号
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop_all_services()

if __name__ == "__main__":
    # 检查Python版本
    if sys.version_info < (3, 7):
        print(f"{Colors.RED}错误: 需要Python 3.7或更高版本{Colors.RESET}")
        sys.exit(1)
    
    # 检查requests库
    try:
        import requests
    except ImportError:
        print(f"{Colors.YELLOW}正在安装requests库...{Colors.RESET}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
        import requests
    
    manager = ServiceManager()
    manager.run()
