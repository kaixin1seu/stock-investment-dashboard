#!/usr/bin/env python3
"""
生成原因：修复启动脚本的问题，解决Windows系统兼容性问题
关键信息：修复subprocess.Popen参数、Windows ANSI颜色、Python路径问题
"""

import os
import sys
import time
import subprocess
from pathlib import Path
from datetime import datetime
import signal

# Windows下禁用ANSI颜色代码
class Colors:
    def __init__(self):
        if os.name == 'nt':  # Windows
            self.GREEN = ''
            self.YELLOW = ''
            self.RED = ''
            self.BLUE = ''
            self.CYAN = ''
            self.RESET = ''
            self.BOLD = ''
        else:  # Linux/Mac
            self.GREEN = '\033[92m'
            self.YELLOW = '\033[93m'
            self.RED = '\033[91m'
            self.BLUE = '\033[94m'
            self.CYAN = '\033[96m'
            self.RESET = '\033[0m'
            self.BOLD = '\033[1m'

colors = Colors()

# 服务配置
SERVICES = {
    'frontend': {
        'name': '前端服务',
        'path': 'frontend',
        'command': 'npm run dev',  # 修复：使用字符串命令
        'use_shell': True,        # Windows需要shell=True
        'port': 5173,
        'color': colors.CYAN,
        'startup_delay': 5
    },
    'data_service': {
        'name': '数据服务',
        'path': 'stock/services/data_service',
        'command': 'python main.py',  # 修复：使用字符串命令
        'use_shell': True,            # Windows需要shell=True
        'port': 8001,
        'color': colors.BLUE,
        'startup_delay': 3
    },
    'strategy_service': {
        'name': '策略服务',
        'path': 'stock/services/strategy_service',
        'command': 'python main.py',  # 修复：使用字符串命令
        'use_shell': True,            # Windows需要shell=True
        'port': 8002,
        'color': colors.YELLOW,
        'startup_delay': 3
    }
}

class ServiceManager:
    def __init__(self):
        # 修复：使用绝对路径
        self.root_dir = Path(__file__).parent.absolute()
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
        print(f"{colors.BOLD}{colors.GREEN}{'='*80}{colors.RESET}")
        print(f"{colors.BOLD}{colors.GREEN}股票量化投资系统 - 本地开发环境启动器 V2{colors.RESET}")
        print(f"{colors.BOLD}{colors.GREEN}{'='*80}{colors.RESET}")
        print()
        print(f"{colors.YELLOW}启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{colors.RESET}")
        print(f"{colors.YELLOW}项目根目录: {self.root_dir}{colors.RESET}")
        print(f"{colors.YELLOW}日志目录: {self.logs_dir}{colors.RESET}")
        print()
        
    def check_port(self, port):
        """检查端口是否被占用"""
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('127.0.0.1', port))  # 修复：使用127.0.0.1
                return True
            except socket.error:
                return False
                
    def wait_for_service(self, service_name, port, timeout=30):
        """等待服务启动"""
        import requests
        start_time = time.time()
        url = f"http://127.0.0.1:{port}/health" if service_name != 'frontend' else f"http://127.0.0.1:{port}"
        
        print(f"{colors.YELLOW}等待 {service_name} 启动...{colors.RESET}", end='', flush=True)
        
        while time.time() - start_time < timeout:
            try:
                if service_name == 'frontend':
                    # 前端服务简单检查
                    time.sleep(2)  # 额外等待前端编译
                    print(f"{colors.GREEN} ✓{colors.RESET}")
                    return True
                else:
                    response = requests.get(url, timeout=1)
                    if response.status_code == 200:
                        print(f"{colors.GREEN} ✓{colors.RESET}")
                        return True
            except:
                time.sleep(0.5)
                print(".", end='', flush=True)
        
        print(f"{colors.RED} ✗ (超时){colors.RESET}")
        return False
        
    def start_service(self, service_key, config):
        """启动单个服务"""
        print(f"\n{config['color']}{colors.BOLD}启动 {config['name']}...{colors.RESET}")
        print(f"{colors.YELLOW}  端口: {config['port']}{colors.RESET}")
        print(f"{colors.YELLOW}  目录: {config['path']}{colors.RESET}")
        print(f"{colors.YELLOW}  命令: {config['command']}{colors.RESET}")
        
        # 检查端口
        if not self.check_port(config['port']):
            print(f"{colors.RED}  ✗ 端口 {config['port']} 已被占用{colors.RESET}")
            return False
            
        try:
            # 修复：使用cwd参数而不是os.chdir
            service_dir = self.root_dir / config['path']
            
            # 创建日志文件
            log_file = self.logs_dir / f"{service_key}_{datetime.now().strftime('%Y%m%d')}.log"
            
            # 修复：正确配置subprocess.Popen
            process = subprocess.Popen(
                config['command'],
                stdout=open(log_file, 'w', encoding='utf-8'),
                stderr=subprocess.STDOUT,
                cwd=service_dir,      # 关键修复：使用cwd而不是chdir
                shell=config.get('use_shell', True),  # 关键修复：Windows需要shell=True
                env=os.environ.copy()
            )
            
            self.processes[service_key] = {
                'process': process,
                'config': config,
                'log_file': log_file
            }
            
            print(f"{colors.GREEN}  ✓ 进程已启动 (PID: {process.pid}){colors.RESET}")
            print(f"{colors.YELLOW}  日志: {log_file}{colors.RESET}")
            
            return True
            
        except Exception as e:
            print(f"{colors.RED}  ✗ 启动失败: {str(e)}{colors.RESET}")
            print(f"{colors.YELLOW}  错误类型: {type(e).__name__}{colors.RESET}")
            return False
            
    def print_service_urls(self):
        """打印服务访问地址"""
        print(f"\n{colors.BOLD}{colors.GREEN}{'='*80}{colors.RESET}")
        print(f"{colors.BOLD}{colors.GREEN}服务访问地址{colors.RESET}")
        print(f"{colors.BOLD}{colors.GREEN}{'='*80}{colors.RESET}")
        print()
        
        for service_key, service_data in self.processes.items():
            config = service_data['config']
            port = config['port']
            
            if service_key == 'frontend':
                print(f"{config['color']}{colors.BOLD}{config['name']}{colors.RESET}")
                print(f"  访问地址: {colors.YELLOW}http://127.0.0.1:{port}{colors.RESET}")
                print(f"  后台地址: {colors.YELLOW}http://127.0.0.1:{port}{colors.RESET}")
            else:
                print(f"{config['color']}{colors.BOLD}{config['name']}{colors.RESET}")
                print(f"  API文档: {colors.YELLOW}http://127.0.0.1:{port}/docs{colors.RESET}")
                print(f"  健康检查: {colors.YELLOW}http://127.0.0.1:{port}/health{colors.RESET}")
            print()
            
    def stop_all_services(self, signum=None, frame=None):
        """停止所有服务"""
        print(f"\n{colors.RED}{colors.BOLD}\n正在停止所有服务...{colors.RESET}")
        
        for service_key, service_data in self.processes.items():
            process = service_data['process']
            config = service_data['config']
            
            print(f"  停止 {config['name']} (PID: {process.pid})...", end='', flush=True)
            
            try:
                process.terminate()
                process.wait(timeout=5)
                print(f"{colors.GREEN} ✓{colors.RESET}")
            except:
                try:
                    process.kill()
                    print(f"{colors.YELLOW} ✓ (强制终止){colors.RESET}")
                except:
                    print(f"{colors.RED} ✗ (失败){colors.RESET}")
        
        print(f"\n{colors.GREEN}所有服务已停止{colors.RESET}")
        sys.exit(0)
        
    def run(self):
        """主运行逻辑"""
        self.print_header()
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, self.stop_all_services)
        signal.signal(signal.SIGTERM, self.stop_all_services)
        
        # 启动所有服务
        print(f"{colors.BOLD}{colors.CYAN}正在启动服务...{colors.RESET}\n")
        
        for service_key, config in SERVICES.items():
            if not self.start_service(service_key, config):
                print(f"\n{colors.RED}启动失败，正在清理...{colors.RESET}")
                self.stop_all_services()
                return
                
            # 等待服务启动
            time.sleep(config['startup_delay'])
            
            # 等待服务就绪
            if not self.wait_for_service(config['name'], config['port']):
                print(f"\n{colors.RED}{config['name']} 启动超时{colors.RESET}")
                self.stop_all_services()
                return
        
        # 打印服务信息
        self.print_service_urls()
        
        print(f"{colors.GREEN}{colors.BOLD}\n✓ 所有服务启动成功！{colors.RESET}")
        print(f"{colors.YELLOW}按 Ctrl+C 停止所有服务{colors.RESET}\n")
        
        # 等待中断信号
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop_all_services()

if __name__ == "__main__":
    # 检查Python版本
    if sys.version_info < (3, 7):
        print(f"{colors.RED}错误: 需要Python 3.7或更高版本{colors.RESET}")
        sys.exit(1)
    
    # 检查requests库
    try:
        import requests
    except ImportError:
        print(f"{colors.YELLOW}正在安装requests库...{colors.RESET}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"], shell=True)
        import requests
    
    # 检查依赖
    print(f"{colors.CYAN}正在检查依赖...{colors.RESET}")
    
    # 检查npm
    try:
        result = subprocess.run(['npm', '--version'], 
                          capture_output=True, 
                          shell=True, 
                          timeout=5)
        if result.returncode == 0:
            print(f"{colors.GREEN}✓ npm已安装: {result.stdout.decode().strip()}{colors.RESET}")
        else:
            print(f"{colors.RED}✗ npm未安装或不在PATH中{colors.RESET}")
            print(f"{colors.YELLOW}请安装Node.js: https://nodejs.org/{colors.RESET}")
            sys.exit(1)
    except Exception as e:
        print(f"{colors.RED}✗ 检查npm失败: {e}{colors.RESET}")
        sys.exit(1)
    
    # 检查Python
    print(f"{colors.GREEN}✓ Python版本: {sys.version.split()[0]}{colors.RESET}")
    
    # 检查frontend/package.json
    package_json = Path(__file__).parent / 'frontend' / 'package.json'
    if package_json.exists():
        print(f"{colors.GREEN}✓ 前端配置文件存在{colors.RESET}")
    else:
        print(f"{colors.RED}✗ 前端配置文件不存在: {package_json}{colors.RESET}")
        sys.exit(1)
    
    print()
    
    manager = ServiceManager()
    manager.run()
