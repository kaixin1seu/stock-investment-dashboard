#!/usr/bin/env python3
"""
测试脚本来诊断start_all_services.py的问题
"""

import os
import sys
import subprocess
from pathlib import Path

# 测试1：检查npm
print("=== 测试1: 检查npm ===")
try:
    result = subprocess.run(['npm', '--version'], 
                        capture_output=True, 
                        text=True, 
                        shell=True)
    print(f"npm版本: {result.stdout.strip()}")
    print(f"✓ npm可用")
except Exception as e:
    print(f"✗ npm不可用: {e}")

# 测试2：检查Python
print("\n=== 测试2: 检查Python ===")
print(f"当前Python: {sys.executable}")
print(f"Python版本: {sys.version}")

# 测试3：测试subprocess启动npm（不切换目录）
print("\n=== 测试3: 测试subprocess启动npm（不切换目录）===")
root_dir = Path("d:/dev/stock")
frontend_dir = root_dir / "frontend"

try:
    process = subprocess.Popen(
        ['npm', 'run', 'dev'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=frontend_dir,  # 关键：使用cwd参数而不是os.chdir
        shell=True
    )
    print(f"✓ 进程已启动 (PID: {process.pid})")
    
    # 等待1秒看是否启动成功
    import time
    time.sleep(1)
    
    if process.poll() is None:
        print("✓ 进程仍在运行")
    else:
        print(f"✗ 进程已退出，返回码: {process.returncode}")
        stdout, stderr = process.communicate()
        if stderr:
            print(f"错误输出: {stderr.decode('utf-8', errors='ignore')}")
except Exception as e:
    print(f"✗ 启动失败: {e}")
    print(f"错误类型: {type(e).__name__}")

# 测试4：测试subprocess启动npm（切换目录）
print("\n=== 测试4: 测试subprocess启动npm（切换目录）===")
try:
    original_dir = os.getcwd()
    os.chdir(frontend_dir)
    print(f"切换到目录: {os.getcwd()}")
    
    process = subprocess.Popen(
        ['npm', 'run', 'dev'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=True
    )
    print(f"✓ 进程已启动 (PID: {process.pid})")
    
    time.sleep(1)
    
    if process.poll() is None:
        print("✓ 进程仍在运行")
    else:
        print(f"✗ 进程已退出，返回码: {process.returncode}")
        stdout, stderr = process.communicate()
        if stderr:
            print(f"错误输出: {stderr.decode('utf-8', errors='ignore')}")
    
    os.chdir(original_dir)
except Exception as e:
    os.chdir(original_dir)
    print(f"✗ 启动失败: {e}")
    print(f"错误类型: {type(e).__name__}")

# 测试5：测试不使用shell参数
print("\n=== 测试5: 测试subprocess启动npm（不使用shell）===")
try:
    process = subprocess.Popen(
        ['npm', 'run', 'dev'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=frontend_dir,
        shell=False  # 不使用shell
    )
    print(f"✓ 进程已启动 (PID: {process.pid})")
    
    time.sleep(1)
    
    if process.poll() is None:
        print("✓ 进程仍在运行")
    else:
        print(f"✗ 进程已退出，返回码: {process.returncode}")
        stdout, stderr = process.communicate()
        if stderr:
            print(f"错误输出: {stderr.decode('utf-8', errors='ignore')}")
except Exception as e:
    print(f"✗ 启动失败: {e}")
    print(f"错误类型: {type(e).__name__}")

# 测试6：检查package.json
print("\n=== 测试6: 检查package.json ===")
package_json = frontend_dir / "package.json"
if package_json.exists():
    print(f"✓ package.json存在: {package_json}")
    import json
    with open(package_json, 'r', encoding='utf-8') as f:
        content = json.load(f)
        if 'scripts' in content and 'dev' in content['scripts']:
            print(f"✓ dev脚本存在: {content['scripts']['dev']}")
        else:
            print(f"✗ dev脚本不存在")
else:
    print(f"✗ package.json不存在")

print("\n=== 测试完成 ===")
