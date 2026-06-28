#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票量化投资系统 - 安装包配置文件
使用cx_Freeze创建Windows安装包
"""

from cx_Freeze import setup, Executable
import sys
from pathlib import Path

# 获取项目根目录
BASE_DIR = Path(__file__).parent.absolute()

# 设置Python版本
PYTHON_VERSION = f"{sys.version_info.major}.{sys.version_info.minor}"

# 应用程序信息
APP_NAME = "股票量化投资系统"
VERSION = "2.1.0"
AUTHOR = "Stock Quant Team"
DESCRIPTION = "基于机器学习的智能股票分析与预测平台"

# 依赖列表
DEPENDENCIES = [
    "pandas",
    "numpy",
    "matplotlib",
    "seaborn",
    "scikit-learn",
    "tushare",
    "streamlit",
    "PIL",
    "tkinter",
    "requests",
    "bs4",
    "lxml",
    "baostock",
    "python-dotenv",
    "psutil"
]

# 包含的文件和目录
INCLUDE_FILES = [
    ("images", "images"),
    (".env.example", "."),
    ("requirements.txt", "."),
    ("streamlit_app.py", "."),
    ("src", "src"),
    ("stock_launcher_gui.py", "."),
    ("stock_launcher.py", "."),
    ("create_cover.py", "."),
    ("create_shortcut.py", "."),
    ("README.md", ".")
]

# 打包选项
OPTIONS = {
    "build_exe": {
        "packages": DEPENDENCIES,
        "include_files": INCLUDE_FILES,
        "include_msvcr": True,
        "optimize": 2,
        "build_exe": str(BASE_DIR / "build" / f"{APP_NAME}-{VERSION}"),
        "excludes": ["tkinter.test", "unittest", "pydoc"]
    },
    "bdist_msi": {
        "upgrade_code": "{66620D1E-86F2-4D1E-A81F-2D72314E96B1}",
        "add_to_path": False,
        "all_users": True,
        "initial_target_dir": r"[ProgramFilesFolder]\\{}".format(APP_NAME),
        "target_name": f"{APP_NAME}-{VERSION}-setup.msi"
    }
}

# 可执行文件配置
EXECUTABLE = [
    Executable(
        script="stock_launcher_gui.py",
        base="Win32GUI" if sys.platform == "win32" else None,
        target_name=f"{APP_NAME}.exe",
        icon="images\\shortcut\\cover_image.png",
        shortcut_name=APP_NAME,
        shortcut_dir="DesktopFolder"
    )
]

# 运行setup
if __name__ == "__main__":
    setup(
        name=APP_NAME,
        version=VERSION,
        author=AUTHOR,
        description=DESCRIPTION,
        options=OPTIONS,
        executables=EXECUTABLE
    )