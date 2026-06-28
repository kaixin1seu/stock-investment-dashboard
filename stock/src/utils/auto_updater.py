import os
import sys
import requests
import json
import subprocess
import shutil
from datetime import datetime, timedelta
from pathlib import Path
import logging
import tempfile
import zipfile
import hashlib

# 导入配置
sys.path.append(str(Path(__file__).parent.parent.absolute()))
try:
    from config import config
except ImportError:
    # 配置文件不存在时的处理
    class Config:
        BASE_DIR = Path(__file__).parent.parent.parent.absolute()
    config = Config()

# 设置日志
logger = logging.getLogger(__name__)

class AutoUpdater:
    """
    自动更新机制，用于检查和安装系统更新，增强版包含回滚机制
    """
    def __init__(self):
        # 配置更新检查间隔（秒）
        self.check_interval = 86400  # 默认每天检查一次
        # 更新源配置
        self.update_source = "https://api.example.com/stock-prediction-updates"  # 示例更新源
        # 本地版本信息
        self.version_file = Path(config.BASE_DIR) / "version.json"
        self.current_version = self._get_current_version()
        # 临时目录用于下载更新
        self.temp_dir = Path(config.BASE_DIR) / ".update_temp"
        # 确保临时目录存在
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        # 依赖管理
        self.requirements_file = Path(config.BASE_DIR) / "requirements.txt"
        # 备份目录
        self.backup_dir = Path(config.BASE_DIR) / ".backup"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        # 更新回滚相关
        self.update_history_file = Path(config.BASE_DIR) / ".update_history.json"
        self.max_backups = 5  # 保留最多5个备份
        # 初始化更新历史
        self.update_history = self._load_update_history()
        
    def _get_current_version(self):
        """
        获取当前系统版本
        """
        try:
            if self.version_file.exists():
                with open(self.version_file, "r", encoding="utf-8") as f:
                    version_data = json.load(f)
                return version_data.get("version", "1.0.0")
            else:
                # 默认版本
                default_version = {"version": "1.0.0", "last_update": datetime.now().isoformat()}
                with open(self.version_file, "w", encoding="utf-8") as f:
                    json.dump(default_version, f, indent=2, ensure_ascii=False)
                return "1.0.0"
        except Exception as e:
            logger.error(f"获取当前版本失败: {str(e)}")
            return "1.0.0"
    
    def _load_update_history(self):
        """
        加载更新历史记录
        """
        try:
            if self.update_history_file.exists():
                with open(self.update_history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                # 初始化更新历史
                initial_history = {
                    "history": [],
                    "current_version": self.current_version
                }
                with open(self.update_history_file, "w", encoding="utf-8") as f:
                    json.dump(initial_history, f, indent=2, ensure_ascii=False)
                return initial_history
        except Exception as e:
            logger.error(f"加载更新历史失败: {str(e)}")
            return {
                "history": [],
                "current_version": self.current_version
            }
    
    def _save_update_history(self):
        """
        保存更新历史记录
        """
        try:
            with open(self.update_history_file, "w", encoding="utf-8") as f:
                json.dump(self.update_history, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            logger.error(f"保存更新历史失败: {str(e)}")
            return False
    
    def create_backup(self, backup_name=None):
        """
        创建系统备份，用于更新回滚
        """
        try:
            logger.info("开始创建系统备份...")
            
            # 生成备份名称
            if backup_name is None:
                backup_name = f"backup_{self.current_version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # 创建备份目录
            backup_dir = self.backup_dir / backup_name
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # 备份关键文件和目录
            backup_items = [
                "src",
                "requirements.txt",
                "version.json",
                "app_launcher.py",
                "stock_launcher_gui.py"
            ]
            
            for item in backup_items:
                item_path = Path(config.BASE_DIR) / item
                if item_path.exists():
                    dest_path = backup_dir / item
                    if item_path.is_dir():
                        shutil.copytree(item_path, dest_path, dirs_exist_ok=True)
                    else:
                        shutil.copy2(item_path, dest_path)
                    logger.info(f"已备份: {item}")
            
            # 记录备份信息
            backup_info = {
                "name": backup_name,
                "version": self.current_version,
                "created_at": datetime.now().isoformat(),
                "path": str(backup_dir)
            }
            
            # 添加到更新历史
            self.update_history["history"].append(backup_info)
            
            # 限制备份数量
            if len(self.update_history["history"]) > self.max_backups:
                # 删除最旧的备份
                oldest_backup = self.update_history["history"].pop(0)
                oldest_backup_path = Path(oldest_backup["path"])
                if oldest_backup_path.exists():
                    shutil.rmtree(oldest_backup_path)
                    logger.info(f"已删除旧备份: {oldest_backup['name']}")
            
            # 保存更新历史
            self._save_update_history()
            
            logger.info(f"系统备份创建完成: {backup_name}")
            return backup_info
        except Exception as e:
            logger.error(f"创建系统备份失败: {str(e)}")
            return None
    
    def restore_backup(self, backup_name):
        """
        恢复系统备份
        """
        try:
            logger.info(f"开始恢复备份: {backup_name}")
            
            # 查找备份
            backup_info = None
            for backup in self.update_history["history"]:
                if backup["name"] == backup_name:
                    backup_info = backup
                    break
            
            if not backup_info:
                logger.error(f"未找到备份: {backup_name}")
                return False
            
            backup_dir = Path(backup_info["path"])
            if not backup_dir.exists():
                logger.error(f"备份目录不存在: {backup_dir}")
                return False
            
            # 停止运行中的服务（如果有）
            logger.info("停止运行中的服务...")
            # 这里可以添加停止服务的逻辑
            
            # 恢复关键文件和目录
            restore_items = [
                "src",
                "requirements.txt",
                "version.json",
                "app_launcher.py",
                "stock_launcher_gui.py"
            ]
            
            for item in restore_items:
                backup_item_path = backup_dir / item
                dest_path = Path(config.BASE_DIR) / item
                
                if backup_item_path.exists():
                    # 删除目标文件或目录
                    if dest_path.exists():
                        if dest_path.is_dir():
                            shutil.rmtree(dest_path)
                        else:
                            dest_path.unlink()
                    
                    # 恢复文件或目录
                    if backup_item_path.is_dir():
                        shutil.copytree(backup_item_path, dest_path)
                    else:
                        shutil.copy2(backup_item_path, dest_path)
                    
                    logger.info(f"已恢复: {item}")
            
            # 更新当前版本
            self.current_version = backup_info["version"]
            
            # 保存更新历史
            self.update_history["current_version"] = self.current_version
            self._save_update_history()
            
            logger.info(f"备份恢复完成: {backup_name}")
            logger.info(f"系统已恢复到版本: {self.current_version}")
            
            return True
        except Exception as e:
            logger.error(f"恢复备份失败: {str(e)}")
            return False
    
    def rollback_update(self):
        """
        回滚到上一个版本
        """
        try:
            logger.info("开始回滚更新...")
            
            # 检查是否有可回滚的备份
            if not self.update_history["history"]:
                logger.error("没有可用的更新历史，无法回滚")
                return False
            
            # 获取最近的备份
            latest_backup = self.update_history["history"][-1]
            
            # 创建当前状态的备份（以防回滚失败）
            emergency_backup = self.create_backup(f"emergency_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            
            # 恢复到最近的备份
            if self.restore_backup(latest_backup["name"]):
                logger.info("更新回滚成功")
                return True
            else:
                logger.error("回滚失败，尝试恢复紧急备份...")
                # 回滚失败，恢复紧急备份
                if emergency_backup:
                    self.restore_backup(emergency_backup["name"])
                return False
        except Exception as e:
            logger.error(f"回滚更新失败: {str(e)}")
            return False
    
    def check_for_updates(self):
        """
        检查是否有可用更新
        """
        try:
            logger.info(f"当前版本: {self.current_version}")
            logger.info("正在检查更新...")
            
            # 发送请求检查更新
            response = requests.get(self.update_source, timeout=10)
            response.raise_for_status()
            update_data = response.json()
            
            latest_version = update_data.get("version", "1.0.0")
            download_url = update_data.get("download_url")
            release_notes = update_data.get("release_notes", "")
            
            logger.info(f"最新版本: {latest_version}")
            
            # 比较版本号
            if self._is_newer_version(latest_version, self.current_version):
                logger.info(f"发现新版本: {latest_version}")
                logger.info(f"更新说明: {release_notes}")
                return {
                    "update_available": True,
                    "latest_version": latest_version,
                    "current_version": self.current_version,
                    "download_url": download_url,
                    "release_notes": release_notes
                }
            else:
                logger.info("当前已是最新版本")
                return {
                    "update_available": False,
                    "current_version": self.current_version,
                    "latest_version": latest_version
                }
        except Exception as e:
            logger.error(f"检查更新失败: {str(e)}")
            return {
                "update_available": False,
                "error": str(e)
            }
    
    def _is_newer_version(self, latest, current):
        """
        比较版本号，检查是否有新版本
        """
        try:
            latest_parts = list(map(int, latest.split(".")))
            current_parts = list(map(int, current.split(".")))
            
            # 确保版本号格式一致
            max_length = max(len(latest_parts), len(current_parts))
            latest_parts += [0] * (max_length - len(latest_parts))
            current_parts += [0] * (max_length - len(current_parts))
            
            for l, c in zip(latest_parts, current_parts):
                if l > c:
                    return True
                elif l < c:
                    return False
            return False
        except Exception as e:
            logger.error(f"版本号比较失败: {str(e)}")
            return False
    
    def download_update(self, download_url):
        """
        下载更新包
        """
        try:
            logger.info(f"开始下载更新: {download_url}")
            
            # 获取文件名
            filename = download_url.split("/")[-1]
            download_path = self.temp_dir / filename
            
            # 下载文件
            with requests.get(download_url, stream=True, timeout=30) as r:
                r.raise_for_status()
                total_size = int(r.headers.get('content-length', 0))
                downloaded_size = 0
                
                with open(download_path, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded_size += len(chunk)
                            # 记录下载进度
                            if total_size > 0:
                                progress = (downloaded_size / total_size) * 100
                                if int(progress) % 10 == 0:
                                    logger.info(f"下载进度: {int(progress)}%")
            
            logger.info(f"更新包下载完成: {download_path}")
            return download_path
        except Exception as e:
            logger.error(f"下载更新失败: {str(e)}")
            return None
    
    def install_update(self, update_file):
        """
        安装更新包
        """
        try:
            logger.info(f"开始安装更新: {update_file}")
            
            # 根据文件类型执行不同的安装逻辑
            if update_file.suffix == ".zip":
                # 解压并安装
                import zipfile
                with zipfile.ZipFile(update_file, "r") as zip_ref:
                    # 解压到临时目录
                    extract_dir = self.temp_dir / "extracted"
                    extract_dir.mkdir(parents=True, exist_ok=True)
                    zip_ref.extractall(extract_dir)
                    
                    # 执行安装脚本
                    install_script = extract_dir / "install.py"
                    if install_script.exists():
                        logger.info("执行安装脚本...")
                        subprocess.run([sys.executable, str(install_script)], check=True, cwd=str(config.BASE_DIR))
                    else:
                        logger.error("未找到安装脚本")
                        return False
            elif update_file.suffix == ".py":
                # 直接执行Python更新脚本
                logger.info("执行更新脚本...")
                subprocess.run([sys.executable, str(update_file)], check=True, cwd=str(config.BASE_DIR))
            else:
                logger.error(f"不支持的更新包格式: {update_file.suffix}")
                return False
            
            logger.info("更新安装完成")
            return True
        except Exception as e:
            logger.error(f"安装更新失败: {str(e)}")
            return False
    
    def update_version_info(self, new_version):
        """
        更新版本信息
        """
        try:
            version_data = {
                "version": new_version,
                "last_update": datetime.now().isoformat()
            }
            with open(self.version_file, "w", encoding="utf-8") as f:
                json.dump(version_data, f, indent=2, ensure_ascii=False)
            logger.info(f"版本信息已更新为: {new_version}")
            self.current_version = new_version
            return True
        except Exception as e:
            logger.error(f"更新版本信息失败: {str(e)}")
            return False
    
    def clean_temp_files(self):
        """
        清理临时文件
        """
        try:
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                logger.info("临时文件已清理")
            return True
        except Exception as e:
            logger.error(f"清理临时文件失败: {str(e)}")
            return False
    
    def update_dependencies(self):
        """
        更新系统依赖
        """
        try:
            logger.info("开始更新系统依赖")
            
            # 确保备份目录存在
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            
            # 备份当前的requirements.txt
            backup_path = self.backup_dir / f"requirements_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            if self.requirements_file.exists():
                shutil.copy2(self.requirements_file, backup_path)
                logger.info(f"已备份当前依赖文件到: {backup_path}")
            
            # 升级pip
            logger.info("正在升级pip...")
            subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], check=True)
            
            # 更新所有依赖
            logger.info("正在更新所有依赖...")
            result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(self.requirements_file), "--upgrade"], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info("依赖更新成功")
                logger.info(f"更新输出: {result.stdout}")
                return True
            else:
                logger.error(f"依赖更新失败: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"更新依赖失败: {str(e)}")
            return False
    
    def check_dependency_updates(self):
        """
        检查依赖是否有可用更新
        """
        try:
            logger.info("正在检查依赖更新...")
            
            # 检查pip是否需要更新
            result = subprocess.run([sys.executable, "-m", "pip", "list", "--outdated"], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                outdated_packages = result.stdout.strip().split('\n')[2:]  # 跳过表头
                outdated_packages = [pkg.split()[0] for pkg in outdated_packages if pkg.strip()]
                
                logger.info(f"发现 {len(outdated_packages)} 个过期依赖")
                for pkg in outdated_packages:
                    logger.info(f"  - {pkg}")
                
                return outdated_packages
            else:
                logger.error(f"检查依赖更新失败: {result.stderr}")
                return []
        except Exception as e:
            logger.error(f"检查依赖更新失败: {str(e)}")
            return []
    
    def run_update_process(self, update_dependencies=False):
        """
        运行完整的更新流程
        
        Args:
            update_dependencies: 是否同时更新依赖
        """
        try:
            logger.info("开始自动更新流程")
            
            result = True
            
            # 1. 检查系统更新
            update_info = self.check_for_updates()
            
            if update_info.get("update_available", False):
                # 2. 下载更新
                download_url = update_info.get("download_url")
                if download_url:
                    update_file = self.download_update(download_url)
                    if update_file:
                        # 3. 安装更新
                        if self.install_update(update_file):
                            # 4. 更新版本信息
                            latest_version = update_info.get("latest_version")
                            if latest_version:
                                self.update_version_info(latest_version)
                        else:
                            result = False
                    else:
                        result = False
                else:
                    result = False
            
            # 5. 更新依赖（如果需要）
            if update_dependencies:
                dep_result = self.update_dependencies()
                if not dep_result:
                    result = False
            
            # 6. 清理临时文件
            self.clean_temp_files()
            
            logger.info("自动更新流程完成")
            return result
        except Exception as e:
            logger.error(f"自动更新流程失败: {str(e)}")
            self.clean_temp_files()
            return False

# 测试代码
if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    updater = AutoUpdater()
    updater.run_update_process()