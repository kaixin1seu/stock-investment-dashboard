#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本，用于验证PyInstaller是否支持Python 3.13.2
"""

import sys

def test_python_version():
    """
    测试Python版本
    """
    print("Hello, Python 3.13.2!")
    print(f"Python版本: {sys.version}")
    
    # 检查Python版本是否符合要求
    major = sys.version_info.major
    assert major >= 3, "需要Python 3.0或更高版本"
    
    print("Python版本检查通过!")
    return True

if __name__ == "__main__":
    test_python_version()
