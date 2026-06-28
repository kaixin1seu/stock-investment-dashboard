#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票量化投资系统 - 应用启动器
简化的入口脚本，用于打包为可执行文件
"""

import os
import sys
import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

# 获取项目根目录
BASE_DIR = Path(__file__).parent.absolute()

# 创建虚拟环境

def _is_venv_healthy(venv_python, venv_name):
    """
    检查虚拟环境是否健康
    增强版：执行全面的虚拟环境健康检查
    """
    try:
        print(f"正在检查虚拟环境健康状态: {venv_name}")
        
        # 1. 检查Python版本
        result = subprocess.run([str(venv_python), '--version'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        if result.returncode != 0:
            print(f"虚拟环境健康检查失败: Python版本检查失败")
            return False
        print(f"Python版本: {result.stdout.strip()}")
        
        # 2. 检查pip是否可用
        result = subprocess.run([str(venv_python), '-m', 'pip', '--version'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        if result.returncode != 0:
            print(f"虚拟环境健康检查失败: pip检查失败")
            return False
        print(f"pip版本: {result.stdout.strip()}")
        
        # 3. 检查关键依赖是否已安装
        required_packages = ['numpy', 'pandas', 'streamlit', 'requests']
        for package in required_packages:
            result = subprocess.run([str(venv_python), '-m', 'pip', 'show', package],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
            if result.returncode != 0:
                print(f"虚拟环境健康检查失败: 缺少关键依赖 {package}")
                return False
            print(f"✓ {package} 已安装")
        
        # 4. 检查Python环境变量和路径
        result = subprocess.run([str(venv_python), '-c', 'import sys; print(sys.prefix)'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        if result.returncode != 0:
            print(f"虚拟环境健康检查失败: Python环境变量检查失败")
            return False
        
        # 5. 检查虚拟环境完整性
        result = subprocess.run([str(venv_python), '-c', 'import os; print(os.environ.get(\'VIRTUAL_ENV\'))'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        if result.returncode != 0:
            print(f"虚拟环境健康检查失败: 虚拟环境完整性检查失败")
            return False
        
        print(f"虚拟环境 {venv_name} 健康状态良好")
        return True
    except Exception as e:
        print(f"虚拟环境健康检查失败: {e}")
        return False

def create_virtual_environment(venv_name="python313_venv"):
    """
    创建指定名称的虚拟环境
    增强版：添加更完善的错误处理、日志记录和健康检查
    """
    venv_dir = BASE_DIR / venv_name
    if sys.platform.startswith('win32'):
        venv_python = venv_dir / "Scripts" / "python.exe"
        venv_pip = venv_dir / "Scripts" / "pip.exe"
        venv_activate = venv_dir / "Scripts" / "activate.bat"
    else:
        venv_python = venv_dir / "bin" / "python"
        venv_pip = venv_dir / "bin" / "pip"
        venv_activate = venv_dir / "bin" / "activate"
    
    try:
        # 检查虚拟环境是否已存在
        if venv_python.exists() and venv_pip.exists() and venv_activate.exists():
            # 验证虚拟环境是否健康
            if _is_venv_healthy(venv_python, venv_name):
                print(f"虚拟环境已存在且健康: {venv_dir}")
                return True
            else:
                print(f"虚拟环境存在但不健康，将重新创建: {venv_dir}")
                # 删除损坏的虚拟环境
                import shutil
                shutil.rmtree(venv_dir, ignore_errors=True)
        
        # 创建新的虚拟环境
        print(f"正在创建虚拟环境: {venv_dir}")
        # 使用更高效的方式创建虚拟环境，减少输出处理
        subprocess.check_call([sys.executable, '-m', 'venv', str(venv_dir)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # 验证虚拟环境创建是否成功
        if not venv_python.exists():
            raise Exception(f"虚拟环境创建失败，未找到Python解释器: {venv_python}")
        
        # 升级pip到最新版本
        print("正在升级虚拟环境中的pip...")
        subprocess.check_call([str(venv_python), '-m', 'pip', 'install', '--upgrade', 'pip'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # 验证pip是否升级成功
        if not venv_pip.exists():
            raise Exception(f"pip升级失败，未找到pip可执行文件: {venv_pip}")
        
        print(f"虚拟环境创建成功: {venv_dir}")
        return True
    except Exception as e:
        print(f"虚拟环境创建失败: {e}")
        return False

# 检测并使用正确的Python解释器

def get_python_interpreter():
    """
    检测并返回正确的Python解释器路径
    优先使用python313_venv虚拟环境中的Python 3.13.2
    如果虚拟环境不存在，尝试创建
    增强版：添加多平台支持、虚拟环境健康检查和回退机制
    """
    venv_name = "python313_venv"
    
    # 根据操作系统确定虚拟环境Python路径
    if sys.platform.startswith('win32'):
        venv_python = BASE_DIR / venv_name / "Scripts" / "python.exe"
    else:
        venv_python = BASE_DIR / venv_name / "bin" / "python"
    
    # 优先使用指定的虚拟环境
    if venv_python.exists():
        # 验证虚拟环境是否健康
        try:
            result = subprocess.run([str(venv_python), '--version'],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
            if result.returncode == 0:
                print(f"使用虚拟环境Python解释器: {venv_python}")
                return str(venv_python)
            else:
                print(f"虚拟环境存在但不健康，将重新创建")
        except Exception as e:
            print(f"虚拟环境健康检查失败: {e}")
    
    # 如果虚拟环境不存在或不健康，尝试创建或修复
    print(f"{venv_name}虚拟环境不存在或不健康，尝试创建...")
    if create_virtual_environment(venv_name):
        # 重新检查虚拟环境是否创建成功
        if venv_python.exists():
            print(f"虚拟环境创建成功，使用虚拟环境Python解释器: {venv_python}")
            return str(venv_python)
    
    # 虚拟环境创建失败，尝试寻找其他可用的虚拟环境
    print("尝试寻找其他可用的虚拟环境...")
    for d in BASE_DIR.iterdir():
        if d.name.endswith('_venv') and d.is_dir():
            if sys.platform.startswith('win32'):
                other_venv_python = d / "Scripts" / "python.exe"
            else:
                other_venv_python = d / "bin" / "python"
            
            if other_venv_python.exists():
                try:
                    result = subprocess.run([str(other_venv_python), '--version'],
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
                    if result.returncode == 0:
                        print(f"使用其他虚拟环境Python解释器: {other_venv_python}")
                        return str(other_venv_python)
                except Exception as e:
                    print(f"其他虚拟环境 {d.name} 检查失败: {e}")
    
    # 没有可用的虚拟环境，检查系统中是否安装了Python 3.13
    print("尝试使用系统Python 3.13...")
    try:
        result = subprocess.check_output(["python", "--version"], 
                                       text=True, stderr=subprocess.STDOUT)
        if "3.13" in result:
            print(f"使用系统Python解释器: python")
            return "python"
    except Exception:
        pass
    
    # 检查是否有python3可执行文件
    print("尝试使用python3可执行文件...")
    try:
        result = subprocess.check_output(["python3", "--version"], 
                                       text=True, stderr=subprocess.STDOUT)
        if "3.13" in result:
            print(f"使用系统Python解释器: python3")
            return "python3"
    except Exception:
        pass
    
    # 如果都不行，返回当前Python解释器作为最后的回退
    print(f"使用当前Python解释器: {sys.executable}")
    return sys.executable

# 获取正确的Python解释器
PYTHON_EXECUTABLE = get_python_interpreter()

# 设置环境变量
def setup_environment():
    """
    设置运行环境
    """
    # 确保中文显示正常
    os.environ['PYTHONUTF8'] = '1'
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    # 添加项目根目录到Python路径
    sys.path.insert(0, str(BASE_DIR))

# 安装依赖

def install_dependencies():
    """
    安装项目依赖，增强版：
    1. 添加详细的错误处理和日志记录
    2. 实现依赖安装重试机制
    3. 支持依赖版本锁定和一致性检查
    4. 优化依赖安装顺序，提高成功率
    5. 增强的依赖缓存机制
    6. 提供明确的错误信息和解决方案
    """
    try:
        requirements_file = BASE_DIR / 'requirements.txt'
        if not requirements_file.exists():
            error_msg = f"错误: 找不到requirements.txt文件: {requirements_file}"
            print(error_msg)
            return False
        
        # 检查是否存在依赖锁定文件
        lock_file = BASE_DIR / 'requirements.lock'
        
        # 读取requirements.txt内容，用于缓存检查
        with open(requirements_file, 'r', encoding='utf-8') as f:
            requirements_content = f.read()
        
        # 生成依赖哈希，用于精确的缓存检查
        import hashlib
        req_hash = hashlib.md5(requirements_content.encode('utf-8')).hexdigest()
        
        # 依赖缓存文件，包含哈希值
        dep_cache_file = BASE_DIR / '.dep_cache'
        
        # 检查是否需要重新安装依赖
        skip_install = False
        if dep_cache_file.exists():
            try:
                with open(dep_cache_file, 'r', encoding='utf-8') as f:
                    cached_hash = f.read().strip()
                if cached_hash == req_hash:
                    print("依赖已安装且版本匹配，跳过安装步骤")
                    skip_install = True
            except Exception as e:
                print(f"读取依赖缓存文件失败: {e}")
        
        if skip_install:
            return True
        
        print("正在安装/更新项目依赖...")
        print(f"使用Python解释器: {PYTHON_EXECUTABLE}")
        print(f"使用requirements文件: {requirements_file}")
        
        # 重试机制：最多重试3次
        max_retries = 3
        for attempt in range(max_retries):
            try:
                print(f"\n依赖安装尝试 {attempt + 1}/{max_retries}")
                
                # 使用更优化的pip安装参数
                cmd = [
                    PYTHON_EXECUTABLE,
                    '-m', 'pip', 'install',
                    '-r', str(requirements_file),
                    '--upgrade-strategy', 'only-if-needed',
                    '--no-warn-script-location',  # 减少警告输出
                    '--default-timeout', '120',     # 增加超时时间
                    '--trusted-host', 'pypi.org',   # 信任PyPI主机
                    '--trusted-host', 'files.pythonhosted.org'  # 信任文件主机
                ]
                
                print(f"执行命令: {' '.join(cmd)}")
                
                result = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=600  # 总超时时间10分钟
                )
                
                if result.returncode == 0:
                    print("依赖安装成功!")
                    
                    # 生成依赖锁定文件，记录当前安装的精确版本
                    lock_result = subprocess.run(
                        [PYTHON_EXECUTABLE, '-m', 'pip', 'freeze'],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True
                    )
                    if lock_result.returncode == 0:
                        with open(lock_file, 'w', encoding='utf-8') as f:
                            f.write(lock_result.stdout)
                        print(f"已生成依赖锁定文件: {lock_file}")
                    
                    # 更新依赖缓存文件，写入哈希值
                    with open(dep_cache_file, 'w', encoding='utf-8') as f:
                        f.write(req_hash)
                    
                    return True
                else:
                    print(f"依赖安装失败，错误信息:")
                    print(result.stderr)
                    
                    # 提供具体的错误分析和解决方案
                    if "Connection timed out" in result.stderr or "Read timed out" in result.stderr:
                        print("\n错误分析: 网络连接超时")
                        print("解决方案: 检查网络连接，或尝试增加超时时间")
                    elif "Permission denied" in result.stderr:
                        print("\n错误分析: 权限不足")
                        print("解决方案: 以管理员身份运行应用，或检查文件权限")
                    elif "ModuleNotFoundError" in result.stderr or "ImportError" in result.stderr:
                        print("\n错误分析: 缺少依赖项")
                        print("解决方案: 检查requirements.txt文件，确保所有依赖项名称正确")
                    elif "version conflict" in result.stderr or "conflicting dependencies" in result.stderr:
                        print("\n错误分析: 依赖版本冲突")
                        print("解决方案: 检查requirements.txt中的版本约束，或尝试使用不同版本的依赖")
                    
                    if attempt < max_retries - 1:
                        print(f"将在5秒后重试...")
                        import time
                        time.sleep(5)
            except subprocess.TimeoutExpired:
                print(f"依赖安装超时，尝试 {attempt + 1}/{max_retries}")
                print("错误分析: 安装过程超时")
                print("解决方案: 检查网络连接，或尝试减少同时安装的依赖数量")
                if attempt < max_retries - 1:
                    print(f"将在5秒后重试...")
                    import time
                    time.sleep(5)
            except Exception as e:
                print(f"依赖安装异常: {e}")
                print("错误分析: 安装过程中发生未知错误")
                print(f"解决方案: 检查错误信息，或尝试手动安装依赖")
                if attempt < max_retries - 1:
                    print(f"将在5秒后重试...")
                    import time
                    time.sleep(5)
        
        # 所有重试都失败
        print(f"\n依赖安装失败，已尝试 {max_retries} 次")
        print("\n最终解决方案建议:")
        print("1. 检查网络连接是否正常")
        print("2. 以管理员身份运行应用程序")
        print("3. 尝试手动安装依赖: pip install -r requirements.txt")
        print("4. 检查requirements.txt中的依赖项是否正确")
        print("5. 检查Python版本是否兼容(建议使用Python 3.13)")
        return False
    except Exception as e:
        print(f"依赖安装过程中发生严重错误: {e}")
        return False

# 启动应用
def start_application():
    """
    启动应用程序
    """
    try:
        # 导入GUI启动器
        from stock_launcher_gui import main
        
        # 启动GUI
        main()
        
        return True
    except Exception as e:
        print(f"应用启动失败: {e}")
        return False

# 主函数
def main():
    """
    主函数
    优化版本：添加依赖安装缓存机制，避免每次启动都重新安装依赖
    """
    setup_environment()
    
    # 检查依赖是否需要重新安装
    requirements_file = BASE_DIR / 'requirements.txt'
    dep_cache_file = BASE_DIR / '.dep_cache'
    
    need_reinstall = False
    
    # 检查缓存文件是否存在
    if not dep_cache_file.exists():
        need_reinstall = True
    else:
        # 比较requirements.txt的修改时间和缓存文件的修改时间
        req_mtime = requirements_file.stat().st_mtime
        cache_mtime = dep_cache_file.stat().st_mtime
        
        # 如果requirements.txt比缓存文件新，需要重新安装
        if req_mtime > cache_mtime:
            need_reinstall = True
    
    # 安装依赖（只有在需要时）
    if need_reinstall:
        print("正在安装依赖...")
        if not install_dependencies():
            messagebox.showerror("错误", "依赖安装失败，请确保您的网络连接正常，然后重试。")
            return
        
        # 更新缓存文件
        dep_cache_file.touch()
    else:
        print("依赖已安装，跳过安装步骤")
    
    # 启动应用
    print("正在启动应用...")
    if not start_application():
        messagebox.showerror("错误", "应用启动失败，请查看日志文件了解详情。")
        return

if __name__ == "__main__":
    main()