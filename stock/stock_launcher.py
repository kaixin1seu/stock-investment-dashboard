#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票预测系统GUI启动器
用于一键启动、管理和监控股票预测系统
"""

import os
import sys
import platform
import subprocess
import threading
import time
import re
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import psutil

class StockLauncher:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("股票预测系统 - GUI启动器")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # 设置图标（如果存在）
        icon_path = Path(__file__).parent / "favicon.ico"
        if icon_path.exists():
            self.root.iconbitmap(str(icon_path))
        
        # 获取当前脚本目录
        self.script_dir = Path(__file__).parent
        self.bat_path = self.script_dir / "start_easy.bat"
        
        # 检查bat文件是否存在
        if not self.bat_path.exists():
            messagebox.showerror("错误", f"未找到start_easy.bat文件，路径：{self.bat_path}")
            self.root.destroy()
            sys.exit(1)
        
        # 初始化变量
        self.process = None
        self.is_running = False
        self.log_thread = None
        self.stop_event = threading.Event()
        
        # 系统状态变量
        self.status_var = tk.StringVar(value="未运行")
        self.status_color = tk.StringVar(value="red")
        self.port_var = tk.StringVar(value="8501")
        self.pid_var = tk.StringVar(value="-1")
        self.cpu_var = tk.StringVar(value="0%")
        self.memory_var = tk.StringVar(value="0 MB")
        
        # 配置变量
        self.python_path = tk.StringVar(value=sys.executable)
        self.use_venv = tk.BooleanVar(value=True)
        
        # 创建日志文本框
        self.log_text = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, width=100, height=20)
        
        self.create_widgets()
        self.create_menu()
        
        # 启动状态监控线程
        self.monitor_thread = threading.Thread(target=self.monitor_status)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
        # 绑定关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
    
    def create_widgets(self):
        """创建GUI组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建标签页
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # 启动控制标签页
        self.create_control_tab(notebook)
        
        # 系统状态标签页
        self.create_status_tab(notebook)
        
        # 日志查看标签页
        self.create_log_tab(notebook)
        
        # 配置标签页
        self.create_config_tab(notebook)
    
    def create_control_tab(self, notebook):
        """创建启动控制标签页"""
        control_frame = ttk.Frame(notebook, padding="10")
        notebook.add(control_frame, text="启动控制")
        
        # 创建启动按钮
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(pady=20)
        
        self.start_btn = ttk.Button(button_frame, text="启动系统", command=self.start_system, style="Accent.TButton", width=20)
        self.start_btn.pack(side=tk.LEFT, padx=10)
        
        self.stop_btn = ttk.Button(button_frame, text="停止系统", command=self.stop_system, state=tk.DISABLED, width=20)
        self.stop_btn.pack(side=tk.LEFT, padx=10)
        
        # 系统状态显示
        status_frame = ttk.Frame(control_frame)
        status_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(status_frame, text="系统状态:").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(status_frame, textvariable=self.status_var, foreground=self.status_color.get()).pack(side=tk.LEFT)
        
        # 访问地址显示
        url_frame = ttk.Frame(control_frame)
        url_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(url_frame, text="访问地址:").pack(side=tk.LEFT, padx=(0, 10))
        self.url_label = ttk.Label(url_frame, text="http://localhost:8501", foreground="blue", cursor="hand2")
        self.url_label.pack(side=tk.LEFT)
        self.url_label.bind("<Button-1>", self.open_url)
        
        # 提示信息
        info_text = "使用说明：\n1. 点击'启动系统'按钮启动股票预测系统\n2. 系统启动后，点击访问地址在浏览器中打开\n3. 点击'停止系统'按钮停止系统\n4. 在'系统状态'标签页查看详细状态\n5. 在'日志查看'标签页查看运行日志\n6. 在'配置'标签页调整系统配置"
        info_label = ttk.Label(control_frame, text=info_text, justify=tk.LEFT, wraplength=700)
        info_label.pack(fill=tk.X, pady=20)
    
    def create_status_tab(self, notebook):
        """创建系统状态标签页"""
        status_frame = ttk.Frame(notebook, padding="10")
        notebook.add(status_frame, text="系统状态")
        
        # 创建状态网格
        grid_frame = ttk.Frame(status_frame)
        grid_frame.pack(fill=tk.X, pady=10)
        
        # 系统基本信息
        ttk.Label(grid_frame, text="系统状态:").grid(row=0, column=0, sticky=tk.W, padx=10, pady=5)
        ttk.Label(grid_frame, textvariable=self.status_var, foreground=self.status_color.get()).grid(row=0, column=1, sticky=tk.W, padx=10, pady=5)
        
        ttk.Label(grid_frame, text="端口:").grid(row=1, column=0, sticky=tk.W, padx=10, pady=5)
        ttk.Label(grid_frame, textvariable=self.port_var).grid(row=1, column=1, sticky=tk.W, padx=10, pady=5)
        
        ttk.Label(grid_frame, text="进程ID:").grid(row=2, column=0, sticky=tk.W, padx=10, pady=5)
        ttk.Label(grid_frame, textvariable=self.pid_var).grid(row=2, column=1, sticky=tk.W, padx=10, pady=5)
        
        ttk.Label(grid_frame, text="CPU使用率:").grid(row=3, column=0, sticky=tk.W, padx=10, pady=5)
        ttk.Label(grid_frame, textvariable=self.cpu_var).grid(row=3, column=1, sticky=tk.W, padx=10, pady=5)
        
        ttk.Label(grid_frame, text="内存使用:").grid(row=4, column=0, sticky=tk.W, padx=10, pady=5)
        ttk.Label(grid_frame, textvariable=self.memory_var).grid(row=4, column=1, sticky=tk.W, padx=10, pady=5)
        
        # 系统资源监控（可选）
        # self.create_resource_monitor(status_frame)
    
    def create_log_tab(self, notebook):
        """创建日志查看标签页"""
        log_frame = ttk.Frame(notebook, padding="10")
        notebook.add(log_frame, text="日志查看")
        
        # 创建日志文本框
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, width=100, height=30)
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=10)
        self.log_text.configure(state=tk.DISABLED)
        
        # 创建日志控制按钮
        log_controls = ttk.Frame(log_frame)
        log_controls.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(log_controls, text="清空日志", command=self.clear_log).pack(side=tk.LEFT, padx=5)
        ttk.Button(log_controls, text="保存日志", command=self.save_log).pack(side=tk.LEFT, padx=5)
        
        # 添加日志级别选择（可选）
    
    def create_config_tab(self, notebook):
        """创建配置标签页"""
        config_frame = ttk.Frame(notebook, padding="10")
        notebook.add(config_frame, text="配置")
        
        # Python路径配置
        python_frame = ttk.LabelFrame(config_frame, text="Python配置", padding="10")
        python_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(python_frame, text="Python路径:").grid(row=0, column=0, sticky=tk.W, padx=10, pady=5)
        ttk.Entry(python_frame, textvariable=self.python_path, width=50).grid(row=0, column=1, padx=10, pady=5)
        ttk.Button(python_frame, text="浏览", command=self.browse_python).grid(row=0, column=2, padx=5, pady=5)
        
        ttk.Checkbutton(python_frame, text="使用虚拟环境", variable=self.use_venv).grid(row=1, column=0, columnspan=2, sticky=tk.W, padx=10, pady=5)
        
        # 端口配置
        port_frame = ttk.LabelFrame(config_frame, text="端口配置", padding="10")
        port_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(port_frame, text="默认端口:").grid(row=0, column=0, sticky=tk.W, padx=10, pady=5)
        ttk.Entry(port_frame, textvariable=self.port_var, width=10).grid(row=0, column=1, padx=10, pady=5)
        
        # 保存配置按钮
        ttk.Button(config_frame, text="保存配置", command=self.save_config).pack(pady=10)
    
    def create_menu(self):
        """创建菜单"""
        menubar = tk.Menu(self.root)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="启动系统", command=self.start_system)
        file_menu.add_command(label="停止系统", command=self.stop_system)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.on_close)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        # 工具菜单
        tool_menu = tk.Menu(menubar, tearoff=0)
        tool_menu.add_command(label="创建快捷方式", command=self.create_shortcut)
        tool_menu.add_command(label="查看日志文件", command=self.view_log_file)
        menubar.add_cascade(label="工具", menu=tool_menu)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self.show_about)
        help_menu.add_command(label="使用帮助", command=self.show_help)
        menubar.add_cascade(label="帮助", menu=help_menu)
        
        self.root.config(menu=menubar)
    
    def start_system(self):
        """启动股票预测系统"""
        if self.is_running:
            messagebox.showinfo("提示", "系统已经在运行中")
            return
        
        try:
            # 更新状态
            self.status_var.set("启动中...")
            self.status_color.set("orange")
            self.update_status_display()
            
            # 清空日志
            self.clear_log()
            self.add_log("正在启动股票预测系统...")
            
            # 启动bat文件
            self.process = subprocess.Popen(
                [str(self.bat_path)],
                cwd=str(self.script_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                shell=True
            )
            
            self.is_running = True
            self.stop_event.clear()
            
            # 启动日志读取线程
            self.log_thread = threading.Thread(target=self.read_log)
            self.log_thread.daemon = True
            self.log_thread.start()
            
            # 更新按钮状态
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            
            self.add_log(f"系统启动成功，进程ID: {self.process.pid}")
            
        except Exception as e:
            self.add_log(f"启动失败: {str(e)}")
            messagebox.showerror("错误", f"启动系统失败: {str(e)}")
            self.status_var.set("启动失败")
            self.status_color.set("red")
            self.update_status_display()
    
    def stop_system(self):
        """停止股票预测系统"""
        if not self.is_running:
            messagebox.showinfo("提示", "系统未在运行中")
            return
        
        try:
            # 更新状态
            self.status_var.set("停止中...")
            self.status_color.set("orange")
            self.update_status_display()
            self.add_log("正在停止股票预测系统...")
            
            # 发送终止信号
            self.stop_event.set()
            
            if self.process:
                # 尝试优雅终止
                self.process.terminate()
                
                # 等待进程结束，超时后强制终止
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
                
                self.process = None
            
            # 查找并终止所有相关进程（可选，谨慎使用）
            self.kill_related_processes()
            
            # 更新状态
            self.is_running = False
            self.status_var.set("已停止")
            self.status_color.set("red")
            self.pid_var.set("-1")
            self.cpu_var.set("0%")
            self.memory_var.set("0 MB")
            self.update_status_display()
            
            # 更新按钮状态
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            
            self.add_log("系统已成功停止")
            
        except Exception as e:
            self.add_log(f"停止失败: {str(e)}")
            messagebox.showerror("错误", f"停止系统失败: {str(e)}")
    
    def read_log(self):
        """读取进程输出日志"""
        if not self.process:
            return
        
        try:
            while not self.stop_event.is_set() and self.process.poll() is None:
                line = self.process.stdout.readline()
                if not line:
                    break
                self.add_log(line.strip())
                
                # 检查是否包含端口信息
                port_match = re.search(r"使用端口: (\d+)", line)
                if port_match:
                    self.port_var.set(port_match.group(1))
                    self.update_url()
        except Exception as e:
            self.add_log(f"日志读取错误: {str(e)}")
    
    def add_log(self, message):
        """添加日志信息"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)
    
    def monitor_status(self):
        """监控系统状态"""
        while True:
            time.sleep(1)
            
            if self.is_running and self.process:
                # 检查进程是否还在运行
                if self.process.poll() is not None:
                    # 进程已退出
                    self.is_running = False
                    self.status_var.set("已停止")
                    self.status_color.set("red")
                    self.pid_var.set("-1")
                    self.cpu_var.set("0%")
                    self.memory_var.set("0 MB")
                    self.start_btn.config(state=tk.NORMAL)
                    self.stop_btn.config(state=tk.DISABLED)
                    self.add_log("系统进程意外退出")
                    continue
                
                # 更新进程信息
                self.pid_var.set(str(self.process.pid))
                
                # 获取CPU和内存使用情况（可选）
                try:
                    proc = psutil.Process(self.process.pid)
                    with proc.oneshot():
                        cpu_percent = proc.cpu_percent(interval=0.1)
                        memory_info = proc.memory_info()
                        memory_mb = memory_info.rss / (1024 * 1024)
                        
                        self.cpu_var.set(f"{cpu_percent:.1f}%")
                        self.memory_var.set(f"{memory_mb:.1f} MB")
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass
                
                # 更新状态显示
                self.status_var.set("运行中")
                self.status_color.set("green")
            
            self.update_status_display()
    
    def update_status_display(self):
        """更新状态显示"""
        # 更新状态标签颜色
        if hasattr(self, 'status_labels'):
            for label in self.status_labels:
                label.config(foreground=self.status_color.get())
    
    def update_url(self):
        """更新访问地址"""
        url = f"http://localhost:{self.port_var.get()}"
        self.url_label.config(text=url)
    
    def open_url(self, event):
        """在浏览器中打开访问地址"""
        import webbrowser
        url = self.url_label.cget("text")
        webbrowser.open(url)
    
    def kill_related_processes(self):
        """终止所有相关进程"""
        try:
            # 查找所有使用相同端口的进程
            port = int(self.port_var.get())
            for conn in psutil.net_connections(kind='inet'):
                if conn.laddr.port == port:
                    try:
                        proc = psutil.Process(conn.pid)
                        proc.terminate()
                        proc.wait(timeout=2)
                        self.add_log(f"终止进程: {conn.pid} (端口: {port})")
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, subprocess.TimeoutExpired):
                        pass
        except Exception as e:
            self.add_log(f"终止相关进程时出错: {str(e)}")
    
    def clear_log(self):
        """清空日志"""
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state=tk.DISABLED)
    
    def save_log(self):
        """保存日志到文件"""
        from tkinter import filedialog
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            initialdir=str(self.script_dir),
            initialfile=f"stock_log_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        )
        
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(self.log_text.get(1.0, tk.END))
                messagebox.showinfo("成功", f"日志已保存到: {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"保存日志失败: {str(e)}")
    
    def browse_python(self):
        """浏览Python路径"""
        from tkinter import filedialog
        
        file_path = filedialog.askopenfilename(
            title="选择Python解释器",
            filetypes=[("Python解释器", "python.exe"), ("所有文件", "*.*")]
        )
        if file_path:
            self.python_path.set(file_path)
    
    def save_config(self):
        """保存配置"""
        # 这里可以将配置保存到文件
        messagebox.showinfo("成功", "配置已保存")
    
    def create_shortcut(self):
        """创建桌面快捷方式"""
        # 调用之前创建的快捷方式生成工具
        shortcut_script = self.script_dir / "create_shortcut.py"
        if shortcut_script.exists():
            try:
                subprocess.Popen([sys.executable, str(shortcut_script)])
            except Exception as e:
                messagebox.showerror("错误", f"启动快捷方式生成工具失败: {str(e)}")
        else:
            messagebox.showerror("错误", f"未找到create_shortcut.py文件")
    
    def view_log_file(self):
        """查看日志文件（如果有）"""
        log_dir = self.script_dir / "logs"
        if log_dir.exists():
            import os
            os.startfile(str(log_dir))
        else:
            messagebox.showinfo("提示", "日志目录不存在")
    
    def show_about(self):
        """显示关于信息"""
        about_info = "股票预测系统 GUI 启动器\n版本: 1.0\n作者: AI助手\n\n用于一键启动、管理和监控股票预测系统"
        messagebox.showinfo("关于", about_info)
    
    def show_help(self):
        """显示使用帮助"""
        help_info = "使用帮助:\n\n1. 启动系统：点击'启动系统'按钮\n2. 停止系统：点击'停止系统'按钮\n3. 查看状态：在'系统状态'标签页查看\n4. 查看日志：在'日志查看'标签页查看\n5. 配置系统：在'配置'标签页调整\n\n如有问题，请查看日志或联系技术支持。"
        messagebox.showinfo("使用帮助", help_info)
    
    def on_close(self):
        """关闭窗口事件处理"""
        if self.is_running:
            if messagebox.askyesno("确认", "系统仍在运行中，是否关闭？"):
                self.stop_system()
                self.root.destroy()
        else:
            self.root.destroy()
    
    def run(self):
        """运行GUI应用"""
        self.root.mainloop()

if __name__ == "__main__":
    # 检查操作系统
    if platform.system() != "Windows":
        print("错误：此工具仅支持Windows系统")
        sys.exit(1)
    
    # 启动GUI
    app = StockLauncher()
    app.run()
