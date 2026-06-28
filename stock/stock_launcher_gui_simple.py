#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化版的股票量化投资系统启动器
"""

import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import os
import sys
from pathlib import Path

# 获取项目根目录
BASE_DIR = Path(__file__).parent.absolute()

class StockLauncher:
    """
    简化版的股票量化投资系统启动器
    """
    def __init__(self, root):
        self.root = root
        self.root.title("股票量化投资系统")
        self.root.geometry("600x400")
        self.root.resizable(False, False)
        
        # 配置样式
        self.style = ttk.Style()
        self.style.configure("TButton", font=('SimHei', 12), padding=10)
        self.style.configure("TLabel", font=('SimHei', 10))
        
        # 状态变量
        self.is_running = False
        self.streamlit_process = None
        
        # 初始化界面
        self._create_widgets()
    
    def _create_widgets(self):
        """
        创建界面组件
        """
        # 主容器
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(
            main_frame, 
            text="股票量化投资系统", 
            font=('SimHei', 20, 'bold'),
            foreground="#2c3e50"
        )
        title_label.pack(pady=20)
        
        # 状态信息
        self.status_var = tk.StringVar(value="🟢 就绪 - 点击'启动应用'开始使用系统")
        status_label = ttk.Label(
            main_frame, 
            textvariable=self.status_var,
            font=('SimHei', 11, 'bold'),
            foreground="#27ae60"
        )
        status_label.pack(pady=10)
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=20)
        
        # 启动按钮
        self.start_button = ttk.Button(
            button_frame, 
            text="启动应用",
            command=self.start_application,
            style="TButton"
        )
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        # 停止按钮
        self.stop_button = ttk.Button(
            button_frame, 
            text="停止应用",
            command=self.stop_application,
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=10)
        
        # 退出按钮
        self.exit_button = ttk.Button(
            button_frame, 
            text="退出",
            command=self.exit_application
        )
        self.exit_button.pack(side=tk.LEFT, padx=10)
    
    def start_application(self):
        """
        启动应用程序
        """
        if self.is_running:
            messagebox.showinfo("提示", "应用程序已经在运行中")
            return
        
        self.is_running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.status_var.set("🔄 正在启动应用程序... 请稍候")
        
        # 在后台线程中启动应用
        import threading
        threading.Thread(target=self._run_streamlit, daemon=True).start()
    
    def _run_streamlit(self):
        """
        运行Streamlit应用
        """
        try:
            # 启动Streamlit应用
            cmd = [
                sys.executable,
                "-m", "streamlit", "run",
                str(BASE_DIR / "streamlit_app.py"),
                "--server.port", "8501",
                "--browser.gatherUsageStats", "false"
            ]
            
            # 启动进程
            self.streamlit_process = subprocess.Popen(
                cmd,
                cwd=str(BASE_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # 打开浏览器
            import webbrowser
            webbrowser.open("http://localhost:8501")
            
            self.status_var.set("✅ 应用程序已成功启动！浏览器已打开")
            
        except Exception as e:
            messagebox.showerror("启动失败", f"应用程序启动失败: {str(e)}")
            self.status_var.set("❌ 应用程序启动失败")
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
    
    def stop_application(self):
        """
        停止应用程序
        """
        if not self.is_running:
            return
        
        if messagebox.askyesno("确认停止", "确定要停止应用程序吗？"):
            if self.streamlit_process:
                try:
                    self.streamlit_process.terminate()
                    self.streamlit_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.streamlit_process.kill()
                self.streamlit_process = None
            
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.status_var.set("🟢 应用程序已停止 - 点击'启动应用'重新开始")
    
    def exit_application(self):
        """
        退出应用程序
        """
        if self.is_running:
            self.stop_application()
        
        self.root.quit()
    
    def on_closing(self):
        """
        关闭窗口时的处理
        """
        self.exit_application()

def main():
    """
    主函数
    """
    # 确保在Windows上正确显示中文
    if sys.platform.startswith('win32'):
        os.environ['PYTHONUTF8'] = '1'
    
    root = tk.Tk()
    app = StockLauncher(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()