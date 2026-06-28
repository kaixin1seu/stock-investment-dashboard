#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单测试脚本，用于测试PyInstaller打包
"""

import tkinter as tk
from tkinter import ttk

class TestApp:
    def __init__(self, root):
        self.root = root
        self.root.title("测试应用")
        self.root.geometry("300x200")
        
        # 创建标签
        self.label = ttk.Label(root, text="PyInstaller打包测试成功！")
        self.label.pack(pady=50)
        
        # 创建退出按钮
        self.exit_button = ttk.Button(root, text="退出", command=root.quit)
        self.exit_button.pack()

def test_simple_function():
    """
    简单的测试函数，用于pytest自动化测试
    """
    assert True, "简单测试通过"

def main():
    root = tk.Tk()
    app = TestApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()

