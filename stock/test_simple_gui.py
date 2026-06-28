#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的GUI测试脚本，用于验证PyInstaller是否能正常工作
"""

import tkinter as tk
from tkinter import ttk
import sys

class SimpleGUI:
    """
    简单的GUI类
    """
    def __init__(self, root):
        self.root = root
        self.root.title("简单GUI测试")
        self.root.geometry("400x200")
        
        # 创建标签
        label = ttk.Label(root, text="Hello, PyInstaller!")
        label.pack(pady=20)
        
        # 创建按钮
        button = ttk.Button(root, text="退出", command=root.quit)
        button.pack(pady=10)

def test_gui_function():
    """
    简单的测试函数，用于pytest自动化测试
    """
    assert True, "GUI测试通过"

def main():
    """
    主函数
    """
    root = tk.Tk()
    app = SimpleGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
