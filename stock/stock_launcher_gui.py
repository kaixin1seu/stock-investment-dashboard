#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票量化投资系统 - 启动器GUI
使用Tkinter创建的用户友好型启动界面，无需命令行交互
"""

import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import os
import sys
import threading
import logging
import time
from pathlib import Path

# 导入项目的日志系统
from src.utils.logger import setup_logger, get_logger

# 获取项目根目录
BASE_DIR = Path(__file__).parent.absolute()
IMAGES_DIR = BASE_DIR / "images"
LOG_DIR = BASE_DIR / "logs"

# 确保日志目录存在
LOG_DIR.mkdir(exist_ok=True)

# 设置日志记录器
logger = setup_logger(
    name='stock_launcher_gui',
    log_file=str(LOG_DIR / "stock_launcher_gui.log"),
    level=logging.INFO,
    log_rotation='midnight',
    log_backup_count=7
)

class StockLauncher:
    """
    股票量化投资系统启动器
    """
    def __init__(self, root):
        self.root = root
        self.root.title("股票量化投资系统")
        self.root.geometry("850x600")
        self.root.resizable(False, False)
        self.root.iconbitmap(self._get_icon_path())
        
        # 设置窗口背景渐变
        self.root.configure(bg="#f5f7fa")
        
        # 配置样式
        self.style = ttk.Style()
        
        # 现代化样式配置
        self.style.theme_use("clam")
        
        # 按钮样式 - 渐变效果
        self.style.configure("TButton", 
                            font=('Microsoft YaHei', 11, 'bold'), 
                            padding=12,
                            background="#667eea",
                            foreground="white")
        self.style.map("TButton",
                     background=[("active", "#764ba2"), ("pressed", "#5a67d8")],
                     foreground=[("active", "white"), ("pressed", "white")])
        
        # 标签样式
        self.style.configure("TLabel", font=('Microsoft YaHei', 10), background="#f5f7fa")
        
        # 带边框的标签框架样式
        self.style.configure("TLabelframe", 
                            background="#f5f7fa",
                            font=('Microsoft YaHei', 12, 'bold'))
        
        # 标题样式
        self.style.configure("Title.TLabel", 
                           font=('Microsoft YaHei', 24, 'bold'), 
                           foreground="#2c3e50",
                           background="#f5f7fa")
        
        # 副标题样式
        self.style.configure("Subtitle.TLabel", 
                          font=('Microsoft YaHei', 12), 
                          foreground="#3498db",
                          background="#f5f7fa")
        
        # 状态样式
        self.style.configure("Status.TLabel", 
                           font=('Microsoft YaHei', 11, 'bold'),
                           background="#f5f7fa")
        
        # 状态变量
        self.is_running = False
        self.streamlit_process = None
        
        # 记录初始化日志
        logger.info("股票量化投资系统GUI初始化开始")
        
        # 初始化界面
        self._create_widgets()
        
        # 记录启动完成日志
        logger.info("股票量化投资系统GUI已成功启动")
        self._add_log("系统初始化完成，GUI界面已加载")
        
    def _get_icon_path(self):
        """
        获取图标路径
        """
        try:
            icon_path = IMAGES_DIR / "shortcut" / "cover_image.png"
            if icon_path.exists():
                return str(icon_path)
        except Exception as e:
            self._add_log(f"获取图标路径失败: {e}")
            logger.error(f"获取图标路径失败: {e}")
        return None
    
    def _create_widgets(self):
        """
        创建界面组件
        """
        # 主容器，添加背景渐变效果
        main_frame = ttk.Frame(self.root, padding="20", style="Main.TFrame")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 封面图片
        self._add_cover_image(main_frame)
        
        # 标题区域
        title_frame = ttk.Frame(main_frame, padding="10", style="Main.TFrame")
        title_frame.pack(fill=tk.X, pady=10)
        
        # 标题
        title_label = ttk.Label(
            title_frame, 
            text="股票量化投资系统", 
            style="Title.TLabel"
        )
        title_label.pack(pady=10)
        
        # 描述
        desc_label = ttk.Label(
            title_frame, 
            text="基于机器学习的智能股票分析与预测平台 | 支持多数据源、实时监控和自动预警",
            style="Subtitle.TLabel",
            wraplength=750,
            justify=tk.CENTER
        )
        desc_label.pack(pady=5)
        
        # 状态和进度区域 - 增强版
        status_frame = ttk.Frame(main_frame, padding="10", style="Main.TFrame")
        status_frame.pack(fill=tk.X, pady=10)
        
        # 状态信息 - 增强版，添加状态图标和颜色
        self.status_var = tk.StringVar(value="就绪")
        self.status_color_var = tk.StringVar(value="#27ae60")
        
        # 使用Frame包装状态标签，实现图标+文本+颜色的组合
        status_content_frame = ttk.Frame(status_frame, style="Main.TFrame")
        status_content_frame.pack(fill=tk.X, pady=5)
        
        # 状态图标
        self.status_icon = tk.Label(
            status_content_frame,
            text="🟢",
            font=('Arial', 14),
            bg="#f5f7fa"
        )
        self.status_icon.pack(side=tk.LEFT, padx=5)
        
        # 状态文本
        self.status_label = ttk.Label(
            status_content_frame,
            textvariable=self.status_var,
            style="Status.TLabel",
            foreground=self.status_color_var.get()
        )
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        # 状态描述
        self.status_desc_var = tk.StringVar(value="点击'启动应用'开始使用系统")
        status_desc_label = ttk.Label(
            status_content_frame,
            textvariable=self.status_desc_var,
            style="TLabel",
            foreground="#7f8c8d"
        )
        status_desc_label.pack(side=tk.LEFT, padx=5)
        
        # 进度条 - 增强版，支持确定和不确定两种模式
        self.progress = ttk.Progressbar(
            status_frame, 
            orient=tk.HORIZONTAL,
            length=600,
            mode='indeterminate',
            style="Accent.Horizontal.TProgressbar"
        )
        self.progress.pack(pady=10)
        
        # 进度百分比显示
        self.progress_var = tk.StringVar(value="0%")
        progress_label = ttk.Label(
            status_frame,
            textvariable=self.progress_var,
            style="TLabel",
            foreground="#3498db"
        )
        progress_label.pack(pady=5)
        
        # 日志面板 - 使用卡片式设计
        self._add_log_panel(main_frame)
        
        # 按钮区域 - 使用网格布局，更现代化
        button_frame = ttk.Frame(main_frame, padding="10", style="Main.TFrame")
        button_frame.pack(fill=tk.X, pady=20)
        
        # 启动按钮
        self.start_button = ttk.Button(
            button_frame, 
            text="启动应用",
            command=self.start_application,
            style="TButton"
        )
        self.start_button.grid(row=0, column=0, padx=10, pady=5, sticky="ew")
        
        # 停止按钮
        self.stop_button = ttk.Button(
            button_frame, 
            text="停止应用",
            command=self.stop_application,
            state=tk.DISABLED,
            style="TButton"
        )
        self.stop_button.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
        
        # 设置按钮
        self.settings_button = ttk.Button(
            button_frame, 
            text="设置",
            command=self.show_settings,
            style="TButton"
        )
        self.settings_button.grid(row=0, column=2, padx=10, pady=5, sticky="ew")
        
        # 关于按钮
        self.about_button = ttk.Button(
            button_frame, 
            text="关于",
            command=self.show_about,
            style="TButton"
        )
        self.about_button.grid(row=0, column=3, padx=10, pady=5, sticky="ew")
        
        # 退出按钮
        self.exit_button = ttk.Button(
            button_frame, 
            text="退出",
            command=self.exit_application,
            style="TButton"
        )
        self.exit_button.grid(row=0, column=4, padx=10, pady=5, sticky="ew")
        
        # 设置按钮框架列权重，使按钮均匀分布
        for i in range(5):
            button_frame.columnconfigure(i, weight=1)
        
        # 底部信息
        footer_frame = ttk.Frame(main_frame, padding="10", style="Main.TFrame")
        footer_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        
        footer_label = ttk.Label(
            footer_frame, 
            text="v2.0 | 支持Python 3.13",
            font=('Microsoft YaHei', 9),
            foreground="#95a5a6",
            background="#f5f7fa"
        )
        footer_label.pack(side=tk.RIGHT, pady=5)
    
    def _add_cover_image(self, parent):
        """
        添加封面图片 - 优雅降级处理，确保PIL/ImageTk不可用时程序仍能运行
        """
        cover_path = IMAGES_DIR / "splash_cover_image.png"
        if cover_path.exists():
            try:
                # 动态导入PIL/ImageTk，仅在需要时导入
                from PIL import Image, ImageTk
                image = Image.open(cover_path)
                image = image.resize((600, 200), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                
                image_label = ttk.Label(parent, image=photo)
                image_label.image = photo  # 保持引用
                image_label.pack(pady=10)
            except Exception as e:
                self._add_log(f"加载封面图片失败: {e}")
                # 优雅降级，不显示图片但不影响程序运行
                pass
    
    def _add_log_panel(self, parent):
        """
        添加日志面板 - 现代化卡片式设计
        """
        # 日志面板容器 - 卡片式设计
        log_frame = ttk.LabelFrame(
            parent, 
            text="系统日志", 
            padding="15",
            relief="groove"
        )
        log_frame.pack(fill=tk.BOTH, expand=True, pady=15)
        
        # 创建滚动条
        scrollbar = ttk.Scrollbar(log_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5), pady=5)
        
        # 配置滚动条样式
        self.style.configure("Vertical.TScrollbar",
                           troughcolor="#e0e0e0",
                           bordercolor="#bdc3c7",
                           background="#667eea")
        
        # 创建文本框用于显示日志 - 现代化样式
        self.log_text = tk.Text(
            log_frame, 
            height=12, 
            width=85, 
            font=('Consolas', 9),
            yscrollcommand=scrollbar.set, 
            wrap=tk.WORD, 
            state=tk.DISABLED,
            bg="#ffffff",
            fg="#2c3e50",
            bd=0,
            highlightthickness=0,
            padx=10,
            pady=10
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 添加日志文本框边框效果
        self.log_text.configure(borderwidth=1, relief="solid", bg="#fafafa")
        
        # 配置滚动条
        scrollbar.config(command=self.log_text.yview, style="Vertical.TScrollbar")
        
        # 初始日志 - 更友好的欢迎信息
        self._add_log("欢迎使用股票量化投资系统！")
        self._add_log("系统已就绪，等待启动命令...")
        self._add_log("提示：点击'启动应用'按钮开始使用系统")
    
    def _update_status(self, status, description, color="#27ae60", icon="🟢"):
        """
        更新状态信息，统一管理状态文本、描述、颜色和图标
        """
        def update_ui():
            self.status_var.set(status)
            self.status_desc_var.set(description)
            self.status_color_var.set(color)
            self.status_label.configure(foreground=color)
            self.status_icon.configure(text=icon)
        
        self.root.after(0, update_ui)
    
    def _add_log(self, message):
        """
        添加日志信息
        """
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        
        # 在GUI线程中更新日志
        def update_log():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, log_message)
            self.log_text.see(tk.END)  # 滚动到底部
            self.log_text.config(state=tk.DISABLED)
        
        self.root.after(0, update_log)
        
        # 同时输出到控制台
        print(log_message.strip())
        
        # 使用结构化日志系统记录
        logger.info(message)
    
    def start_application(self):
        """
        启动应用程序
        """
        if self.is_running:
            messagebox.showinfo("提示", "应用程序已经在运行中")
            self._add_log("用户尝试启动已运行的应用")
            return
        
        self._add_log("开始启动应用程序")
        logger.info("应用程序启动请求")
        
        self.is_running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.settings_button.config(state=tk.DISABLED)
        
        # 使用新的状态更新方法
        self._update_status(
            status="启动中",
            description="正在启动应用程序，请稍候...",
            color="#f39c12",
            icon="🔄"
        )
        
        self.progress.start()
        
        # 在后台线程中启动应用
        self._add_log("创建后台线程启动Streamlit")
        threading.Thread(target=self._run_streamlit, daemon=True).start()
    
    def _get_python_path(self):
        """
        获取合适的Python解释器路径
        优先使用python313_venv虚拟环境，其次是其他虚拟环境，最后是系统Python
        """
        # 优先使用python313_venv虚拟环境
        python313_venv = BASE_DIR / "python313_venv"
        if python313_venv.exists():
            self._add_log(f"使用python313_venv虚拟环境")
            if sys.platform.startswith('win32'):
                return python313_venv / "Scripts" / "python.exe"
            else:
                return python313_venv / "bin" / "python"
        
        # 检查是否存在其他虚拟环境
        venv_dirs = [d for d in BASE_DIR.iterdir() if d.name.endswith('_venv')]
        if venv_dirs:
            venv_dir = venv_dirs[0]
            self._add_log(f"使用虚拟环境: {venv_dir.name}")
            if sys.platform.startswith('win32'):
                return venv_dir / "Scripts" / "python.exe"
            else:
                return venv_dir / "bin" / "python"
        
        # 检查系统中是否安装了Python 3.13
        try:
            result = subprocess.check_output(["python", "--version"], 
                                           text=True, stderr=subprocess.STDOUT)
            if "3.13" in result:
                self._add_log(f"使用系统Python 3.13")
                return "python"
        except Exception:
            pass
        
        # 使用默认Python解释器
        self._add_log(f"使用默认Python解释器: {sys.executable}")
        return sys.executable
    
    def _get_streamlit_script_path(self):
        """
        获取Streamlit脚本路径
        尝试寻找streamlit_app.py或run_streamlit.py
        """
        for script_name in ["streamlit_app.py", "run_streamlit.py"]:
            script_path = BASE_DIR / script_name
            if script_path.exists():
                self._add_log(f"Streamlit脚本路径: {script_path}")
                return script_path
        
        raise FileNotFoundError(f"找不到Streamlit脚本")
    
    def _run_streamlit(self):
        """
        运行Streamlit应用 - 优化版，代码结构更清晰，增强错误处理
        """
        try:
            # 获取Python解释器路径
            self._update_status(
                status="准备中",
                description="正在获取Python解释器路径...",
                color="#3498db",
                icon="🔍"
            )
            python_path = self._get_python_path()
            self._add_log(f"使用Python解释器: {python_path}")
            
            # 获取Streamlit脚本路径
            self._update_status(
                status="准备中",
                description="正在获取Streamlit脚本路径...",
                color="#3498db",
                icon="🔍"
            )
            streamlit_script = self._get_streamlit_script_path()
            self._add_log(f"使用Streamlit脚本: {streamlit_script}")
            
            # 构建启动命令
            self._update_status(
                status="准备中",
                description="正在构建Streamlit启动命令...",
                color="#3498db",
                icon="⚙️"
            )
            cmd = self._build_streamlit_command(python_path, streamlit_script)
            self._add_log(f"Streamlit启动命令: {' '.join(cmd)}")
            
            # 启动进程
            self._start_streamlit_process(cmd)
            self._add_log("Streamlit进程已启动")
            
            # 实时监控进程输出
            self._update_status(
                status="初始化",
                description="正在初始化Streamlit应用...",
                color="#f39c12",
                icon="🔄"
            )
            self._monitor_streamlit_output()
            
            # 确保浏览器已打开
            self._update_status(
                status="完成",
                description="正在打开浏览器...",
                color="#27ae60",
                icon="🌐"
            )
            self._ensure_browser_opened()
            
            # 所有步骤完成，更新状态
            self._update_status(
                status="成功",
                description="应用程序已成功启动！浏览器已打开",
                color="#27ae60",
                icon="🟢"
            )
            self.progress.stop()
            
        except FileNotFoundError as e:
            self._handle_streamlit_error(e, "找不到关键文件")
        except subprocess.SubprocessError as e:
            self._handle_streamlit_error(e, "进程启动失败")
        except PermissionError as e:
            self._handle_streamlit_error(e, "权限不足")
        except Exception as e:
            self._handle_streamlit_error(e, "未知错误")
    
    def _build_streamlit_command(self, python_path, streamlit_script):
        """
        构建Streamlit启动命令
        """
        cmd = [
            str(python_path),
            "-m", "streamlit", "run",
            str(streamlit_script),
            "--server.port", "8501",
            "--browser.gatherUsageStats", "false",
            "--server.headless", "false",
            "--global.developmentMode", "false",
            "--server.runOnSave", "false",
            "--server.maxUploadSize", "10",
            "--client.showErrorDetails", "true"
        ]
        self._add_log(f"启动命令: {' '.join(cmd)}")
        return cmd
    
    def _start_streamlit_process(self, cmd):
        """
        启动Streamlit进程
        """
        self._update_status(
            status="启动中",
            description="正在初始化系统依赖...",
            color="#f39c12",
            icon="⚙️"
        )
        try:
            # 检查Python解释器是否存在
            if not os.path.exists(cmd[0]):
                raise FileNotFoundError(f"Python解释器不存在: {cmd[0]}")
            
            # 检查Streamlit脚本是否存在
            if not os.path.exists(cmd[3]):
                raise FileNotFoundError(f"Streamlit脚本不存在: {cmd[3]}")
            
            self._update_status(
                status="启动中",
                description="正在启动Streamlit进程...",
                color="#f39c12",
                icon="🚀"
            )
            
            self.streamlit_process = subprocess.Popen(
                cmd,
                cwd=str(BASE_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                shell=False
            )
            
            # 检查进程是否成功启动
            time.sleep(0.5)
            if self.streamlit_process.poll() is not None:
                # 进程立即退出，读取错误信息
                stderr = self.streamlit_process.stderr.read()
                raise RuntimeError(f"Streamlit进程启动失败: {stderr}")
                
        except Exception as e:
            logger.error(f"启动Streamlit进程失败: {e}")
            raise
    
    def _monitor_streamlit_output(self):
        """
        实时监控Streamlit进程输出，增强版
        """
        import select
        import time
        
        browser_opened = False
        start_time = time.time()
        timeout = 60  # 60秒超时
        
        # 使用select同时监听stdout和stderr，防止阻塞
        while self.streamlit_process and self.is_running:
            # 检查进程是否还在运行
            if self.streamlit_process.poll() is not None:
                exit_code = self.streamlit_process.poll()
                self._add_log(f"Streamlit进程意外退出，退出码: {exit_code}")
                logger.error(f"Streamlit进程意外退出，退出码: {exit_code}")
                raise RuntimeError(f"Streamlit进程意外退出，退出码: {exit_code}")
            
            # 检查超时
            if time.time() - start_time > timeout:
                self._add_log("Streamlit启动超时")
                logger.error("Streamlit启动超时")
                raise TimeoutError("Streamlit启动超时")
            
            try:
                # 使用select监听文件描述符，超时1秒
                ready, _, _ = select.select([self.streamlit_process.stdout, self.streamlit_process.stderr], [], [], 1)
                
                for fd in ready:
                    line = fd.readline().strip()
                    if not line:
                        continue
                    
                    if fd == self.streamlit_process.stdout:
                        self._add_log(line)  # 日志输出到GUI
                        logger.info(f"Streamlit输出: {line}")
                        
                        # 识别启动成功的不同情况
                        success_patterns = [
                            "You can now view your Streamlit app in your browser",
                            "Streamlit is running",
                            "Local URL:",
                            "Network URL:",
                            "http://localhost:8501"
                        ]
                        
                        for pattern in success_patterns:
                            if pattern in line:
                                self.status_var.set("系统已启动，正在打开浏览器...")
                                # 打开浏览器
                                import webbrowser
                                webbrowser.open("http://localhost:8501")
                                self._add_log("浏览器已打开，访问地址: http://localhost:8501")
                                browser_opened = True
                                return  # 启动成功，退出监控
                    
                    elif fd == self.streamlit_process.stderr:
                        self._add_log(f"错误: {line}")  # 错误日志输出到GUI
                        logger.error(f"Streamlit错误: {line}")
                        
                        # 识别致命错误
                        fatal_errors = [
                            "ModuleNotFoundError",
                            "ImportError",
                            "FileNotFoundError",
                            "PermissionError",
                            "SyntaxError",
                            "NameError",
                            "AttributeError",
                            "ValueError",
                            "OSError",
                            "KeyError"
                        ]
                        
                        for error in fatal_errors:
                            if error in line:
                                self._add_log(f"检测到致命错误: {error}")
                                logger.error(f"Streamlit致命错误: {line}")
                                raise RuntimeError(f"Streamlit启动失败: {line}")
            
            except Exception as e:
                self._add_log(f"监控Streamlit输出时发生错误: {str(e)}")
                logger.error(f"监控Streamlit输出时发生错误: {str(e)}", exc_info=True)
                raise
        
        self.browser_opened = browser_opened
    
    def _ensure_browser_opened(self):
        """
        确保浏览器已打开
        """
        if not getattr(self, 'browser_opened', False):
            import webbrowser
            webbrowser.open("http://localhost:8501")
            self._add_log("浏览器已打开，访问地址: http://localhost:8501")
    
    def _handle_streamlit_error(self, e, error_type="未知错误"):
        """
        处理Streamlit启动错误，增强版
        """
        error_msg = f"{error_type}: {str(e)}"
        self._add_log(f"启动失败: {error_msg}")
        logger.error(f"Streamlit启动失败 - {error_type}: {str(e)}", exc_info=True)
        
        # 恢复UI状态
        self.is_running = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.settings_button.config(state=tk.NORMAL)
        self.progress.stop()
        
        # 使用新的状态更新方法显示错误状态
        self._update_status(
            status="失败",
            description=f"应用程序启动失败 - {error_type}",
            color="#e74c3c",
            icon="🔴"
        )
        
        # 提供更详细的错误提示和解决方案
        solution = ""
        if isinstance(e, FileNotFoundError):
            solution = "\n\n解决方案: 请确保Python解释器和Streamlit脚本存在，检查文件路径是否正确。"
        elif isinstance(e, subprocess.SubprocessError):
            solution = "\n\n解决方案: 请检查Python环境配置和依赖安装情况，尝试重新安装依赖。"
        elif isinstance(e, PermissionError):
            solution = "\n\n解决方案: 请以管理员身份运行应用程序，或检查文件权限设置。"
        elif isinstance(e, ImportError):
            solution = "\n\n解决方案: 请检查依赖安装情况，尝试重新安装缺失的模块。"
        elif isinstance(e, TimeoutError):
            solution = "\n\n解决方案: 启动超时，请检查网络连接和系统资源，或稍后重试。"
        else:
            solution = "\n\n解决方案: 请查看日志面板获取详细错误信息，或尝试重启应用程序。"
        
        messagebox.showerror("启动失败", f"抱歉，应用程序启动遇到问题:\n{error_msg}\n\n请检查您的Python环境和依赖项，或查看日志面板获取更多信息。{solution}")
    
    def stop_application(self):
        """
        停止应用程序
        """
        if not self.is_running:
            self._add_log("用户尝试停止未运行的应用")
            return
        
        if messagebox.askyesno("确认停止", "确定要停止应用程序吗？\n\n停止后您可以随时重新启动。"):
            self._add_log("开始停止应用程序...")
            logger.info("应用程序停止请求")
            self.status_var.set("正在停止应用程序...")
            self.progress.start()
            
            if self.streamlit_process:
                try:
                    self._add_log("终止Streamlit进程...")
                    self.streamlit_process.terminate()
                    self.streamlit_process.wait(timeout=5)
                    self._add_log("Streamlit进程已正常终止")
                    logger.info("Streamlit进程已正常终止")
                except subprocess.TimeoutExpired:
                    self._add_log("Streamlit进程超时，强制终止")
                    logger.warning("Streamlit进程超时，强制终止")
                    self.streamlit_process.kill()
                except Exception as e:
                    self._add_log(f"终止Streamlit进程时发生错误: {str(e)}")
                    logger.error(f"终止Streamlit进程时发生错误: {str(e)}", exc_info=True)
                self.streamlit_process = None
            
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.settings_button.config(state=tk.NORMAL)
            self._add_log("应用程序已成功停止")
            logger.info("应用程序已成功停止")
            self.status_var.set("应用程序已停止 - 点击'启动应用'重新开始")
            self.progress.stop()
    
    def show_settings(self):
        """
        显示设置界面
        """
        messagebox.showinfo("设置中心", "设置功能开发中...\n\n即将支持：\n• API密钥管理\n• 数据源配置\n• 模型参数调整\n• 系统更新检查\n• 日志级别设置\n\n敬请期待！")
    
    def show_about(self):
        """
        显示关于对话框
        """
        about_info = "股票量化投资系统\n"
        about_info += "版本：v2.0\n"
        about_info += "作者：量化投资研究团队\n"
        about_info += "邮箱：support@stockquant.com\n"
        about_info += "描述：基于机器学习的智能股票分析与预测平台\n"
        about_info += "特点：\n"
        about_info += "• 多数据源支持（Tushare等）\n"
        about_info += "• 实时行情监控\n"
        about_info += "• 智能预测模型\n"
        about_info += "• 可视化分析工具\n"
        about_info += "• 自动化交易策略\n"
        about_info += "\n© 2026 股票量化投资系统 版权所有"
        messagebox.showinfo("关于系统", about_info)
    
    def exit_application(self):
        """
        退出应用程序
        """
        self._add_log("开始退出应用程序")
        logger.info("应用程序退出请求")
        
        if self.is_running:
            self._add_log("退出前停止运行中的应用")
            self.stop_application()
        
        self._add_log("正在关闭主窗口")
        logger.info("主窗口关闭")
        self.root.quit()
    
    def on_closing(self):
        """
        关闭窗口时的处理
        """
        self._add_log("用户关闭窗口事件")
        self.exit_application()

def main():
    """
    主函数 - 启动图形化启动器
    """
    # 确保在Windows上正确显示中文和Unicode字符
    if sys.platform.startswith('win32'):
        os.environ['PYTHONUTF8'] = '1'
        os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    # 创建主窗口
    root = tk.Tk()
    
    # 应用现代化样式
    root.configure(bg="#f5f7fa")
    
    # 启动应用
    app = StockLauncher(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # 启动主循环
    root.mainloop()

if __name__ == "__main__":
    main()
