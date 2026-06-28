#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票预测系统一键部署脚本
用于自动化安装依赖、配置环境和启动服务
"""

import os
import sys
import subprocess
import json
from pathlib import Path
import logging
import shutil

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class Deployer:
    """
    一键部署工具类
    """
    def __init__(self):
        # 获取项目根目录
        self.base_dir = Path(__file__).parent.absolute()
        logger.info(f"项目根目录: {self.base_dir}")
        
        # 配置文件路径
        self.env_file = self.base_dir / ".env"
        self.version_file = self.base_dir / "version.json"
        self.requirements_file = self.base_dir / "requirements.txt"
        
        # 虚拟环境配置
        self.venv_dir = self.base_dir / "python313_venv"
        self.venv_python = self.venv_dir / "Scripts" / "python.exe" if sys.platform == "win32" else self.venv_dir / "bin" / "python"
        self.venv_pip = self.venv_dir / "Scripts" / "pip.exe" if sys.platform == "win32" else self.venv_dir / "bin" / "pip"
        
        # 启动脚本
        self.start_script = self.base_dir / "start_easy.bat"
        
    def check_python_version(self):
        """
        检查Python版本是否符合要求
        """
        logger.info("检查Python版本...")
        try:
            result = subprocess.run([sys.executable, "--version"], capture_output=True, text=True, check=True)
            python_version = result.stdout.strip()
            logger.info(f"当前Python版本: {python_version}")
            
            # 检查是否为Python 3.13+
            if "3.13" in python_version:
                logger.info("Python版本符合要求 (3.13+)")
                return True
            else:
                logger.warning("Python版本建议使用3.13+")
                return True  # 仅警告，不强制要求
        except Exception as e:
            logger.error(f"检查Python版本失败: {str(e)}")
            return False
    
    def create_virtual_environment(self):
        """
        创建虚拟环境
        """
        logger.info("创建虚拟环境...")
        try:
            if self.venv_dir.exists():
                logger.info(f"虚拟环境已存在: {self.venv_dir}")
                return True
            
            # 使用Python 3.13创建虚拟环境
            subprocess.run([sys.executable, "-m", "venv", str(self.venv_dir)], check=True)
            logger.info(f"虚拟环境创建成功: {self.venv_dir}")
            return True
        except Exception as e:
            logger.error(f"创建虚拟环境失败: {str(e)}")
            return False
    
    def install_dependencies(self):
        """
        安装依赖
        """
        logger.info("安装依赖...")
        try:
            if not self.requirements_file.exists():
                logger.error(f"依赖文件不存在: {self.requirements_file}")
                return False
            
            # 升级pip
            subprocess.run([str(self.venv_pip), "install", "--upgrade", "pip"], check=True)
            
            # 安装依赖
            subprocess.run([str(self.venv_pip), "install", "-r", str(self.requirements_file)], check=True)
            logger.info("依赖安装成功")
            return True
        except Exception as e:
            logger.error(f"安装依赖失败: {str(e)}")
            return False
    
    def create_env_file(self):
        """
        创建环境配置文件
        """
        logger.info("配置环境变量...")
        try:
            if self.env_file.exists():
                logger.info(f"环境配置文件已存在: {self.env_file}")
                return True
            
            # 创建默认环境配置
            default_env = {
                "TUSHARE_TOKEN": "",
                "LOG_LEVEL": "INFO",
                "DEFAULT_DATA_SOURCE": "tushare",
                "BACKUP_DATA_SOURCE": "eastmoney",
                "REQUEST_INTERVAL": "1.2",
                "MAX_RETRIES": "3",
                "RETRY_DELAY": "2.0",
                "CACHE_TTL": "3600",
                "MIN_UPDATE_INTERVAL": "600",
                "CACHE_VERSION": "v1",
                "DEFAULT_MODEL": "random_forest",
                "DEFAULT_TASK_PRIORITY": "medium",
                "MAX_CONCURRENT_TASKS": "5"
            }
            
            # 写入.env文件
            with open(self.env_file, "w", encoding="utf-8") as f:
                for key, value in default_env.items():
                    f.write(f"{key}={value}\n")
            
            logger.info(f"环境配置文件创建成功: {self.env_file}")
            logger.info("请根据实际情况修改.env文件中的配置，特别是TUSHARE_TOKEN")
            return True
        except Exception as e:
            logger.error(f"创建环境配置文件失败: {str(e)}")
            return False
    
    def create_version_file(self):
        """
        创建版本信息文件
        """
        logger.info("创建版本信息文件...")
        try:
            if self.version_file.exists():
                logger.info(f"版本信息文件已存在: {self.version_file}")
                return True
            
            # 创建默认版本信息
            version_data = {
                "version": "1.0.0",
                "last_update": "2026-01-10",
                "deploy_date": subprocess.check_output(["git", "log", "-1", "--format=%cd"], shell=True, text=True).strip() if self._is_git_repo() else "2026-01-10"
            }
            
            with open(self.version_file, "w", encoding="utf-8") as f:
                json.dump(version_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"版本信息文件创建成功: {self.version_file}")
            return True
        except Exception as e:
            logger.error(f"创建版本信息文件失败: {str(e)}")
            # 忽略版本文件创建失败，不影响部署
            return True
    
    def _is_git_repo(self):
        """
        检查是否为Git仓库
        """
        try:
            subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], capture_output=True, check=True)
            return True
        except:
            return False
    
    def create_shortcut(self):
        """
        创建桌面快捷方式
        """
        logger.info("创建桌面快捷方式...")
        try:
            # 使用已创建的create_shortcut.py脚本
            shortcut_script = self.base_dir / "create_shortcut.py"
            if shortcut_script.exists():
                logger.info(f"使用快捷方式创建工具: {shortcut_script}")
                subprocess.run([str(self.venv_python), str(shortcut_script)], check=True)
                logger.info("快捷方式创建工具已启动")
                return True
            else:
                logger.warning("快捷方式创建工具不存在，跳过创建快捷方式")
                return True
        except Exception as e:
            logger.error(f"创建快捷方式失败: {str(e)}")
            return True  # 忽略失败，不影响部署
    
    def test_deployment(self):
        """
        测试部署是否成功
        """
        logger.info("测试部署...")
        try:
            # 检查虚拟环境是否可用
            result = subprocess.run([str(self.venv_python), "-c", "print('Virtual environment is working')"], capture_output=True, text=True, check=True)
            logger.info(f"虚拟环境测试成功: {result.stdout.strip()}")
            
            # 检查关键模块是否能导入
            test_modules = [
                "pandas",
                "numpy",
                "streamlit",
                "plotly",
                "matplotlib",
                "requests"
            ]
            
            for module in test_modules:
                result = subprocess.run([str(self.venv_python), "-c", f"import {module}; print(f'{module} is available')"], capture_output=True, text=True, check=True)
                logger.info(result.stdout.strip())
            
            logger.info("部署测试成功")
            return True
        except Exception as e:
            logger.error(f"部署测试失败: {str(e)}")
            return False
    
    def run_deployment(self):
        """
        执行完整部署流程
        """
        logger.info("=" * 50)
        logger.info("开始一键部署")
        logger.info("=" * 50)
        
        # 1. 检查Python版本
        if not self.check_python_version():
            logger.error("Python版本检查失败")
            return False
        
        # 2. 创建虚拟环境
        if not self.create_virtual_environment():
            logger.error("创建虚拟环境失败")
            return False
        
        # 3. 安装依赖
        if not self.install_dependencies():
            logger.error("安装依赖失败")
            return False
        
        # 4. 创建环境配置文件
        if not self.create_env_file():
            logger.error("创建环境配置文件失败")
            return False
        
        # 5. 创建版本信息文件
        self.create_version_file()
        
        # 6. 测试部署
        if not self.test_deployment():
            logger.error("部署测试失败")
            return False
        
        # 7. 创建快捷方式
        self.create_shortcut()
        
        logger.info("=" * 50)
        logger.info("一键部署完成!")
        logger.info("=" * 50)
        logger.info("\n使用说明:")
        logger.info(f"1. 配置环境变量: {self.env_file}")
        logger.info(f"2. 启动系统: {self.start_script}")
        logger.info(f"3. 或使用GUI启动器: {self.base_dir / 'stock_launcher.py'}")
        logger.info("\n祝您使用愉快!")
        
        return True

def main():
    """
    主函数
    """
    deployer = Deployer()
    success = deployer.run_deployment()
    
    if success:
        logger.info("部署成功!")
        sys.exit(0)
    else:
        logger.error("部署失败!")
        sys.exit(1)

if __name__ == "__main__":
    main()