#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票量化投资系统 - 图形化安装向导
提供可视化的安装流程，支持自动配置虚拟环境和安装依赖
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import sys
import subprocess
import threading
from pathlib import Path
import time

# 获取项目根目录
BASE_DIR = Path(__file__).parent.absolute()

class InstallWizard:
    """
    图形化安装向导类
    """
    def __init__(self, root):
        self.root = root
        self.root.title("股票量化投资系统 - 安装向导")
        self.root.geometry("800x600")
        self.root.resizable(False, False)
        
        # 配置样式
        self.style = ttk.Style()
        self.style.configure("TButton", font=('SimHei', 11), padding=8)
        self.style.configure("TLabel", font=('SimHei', 10))
        self.style.configure("Title.TLabel", font=('SimHei', 16, 'bold'))
        self.style.configure("Subtitle.TLabel", font=('SimHei', 12))
        
        # 安装配置
        self.install_config = {
            "install_path": str(BASE_DIR),
            "create_venv": True,
            "install_deps": True,
            "create_shortcut": True,
            "start_after_install": True
        }
        
        # 页面容器
        self.container = tk.Frame(self.root)
        self.container.pack(fill=tk.BOTH, expand=True)
        
        # 页面列表
        self.pages = {}
        self.current_page = 0
        self.total_pages = 6
        
        # 创建所有页面
        self._create_pages()
        
        # 显示当前页面
        self._show_page(self.current_page)
        
    def _create_pages(self):
        """
        创建所有安装页面
        """
        # 1. 欢迎页面
        self.pages[0] = self._create_welcome_page()
        
        # 2. 许可证协议页面
        self.pages[1] = self._create_license_page()
        
        # 3. 安装路径选择页面
        self.pages[2] = self._create_install_path_page()
        
        # 4. 组件选择页面
        self.pages[3] = self._create_component_page()
        
        # 5. 安装进度页面
        self.pages[4] = self._create_progress_page()
        
        # 6. 安装完成页面
        self.pages[5] = self._create_completion_page()
        
    def _create_welcome_page(self):
        """
        创建欢迎页面
        """
        frame = ttk.Frame(self.container)
        
        # 标题
        title_label = ttk.Label(frame, text="欢迎使用股票量化投资系统", style="Title.TLabel")
        title_label.pack(pady=30)
        
        # 副标题
        subtitle_label = ttk.Label(frame, text="基于机器学习的智能股票分析与预测平台", style="Subtitle.TLabel")
        subtitle_label.pack(pady=10)
        
        # 说明文本
        desc_text = """
        本安装向导将帮助您完成股票量化投资系统的安装和配置。
        安装过程包括：
        • 配置Python虚拟环境
        • 安装项目依赖
        • 创建桌面快捷方式（可选）
        
        建议在安装前关闭所有杀毒软件，以避免安装过程中出现问题。
        """
        desc_label = ttk.Label(frame, text=desc_text, justify=tk.CENTER, wraplength=600)
        desc_label.pack(pady=20)
        
        # 下一步按钮
        next_button = ttk.Button(frame, text="下一步 >", command=lambda: self._next_page())
        next_button.pack(pady=30)
        
        return frame
    
    def _create_license_page(self):
        """
        创建许可证协议页面
        """
        frame = ttk.Frame(self.container)
        
        # 标题
        title_label = ttk.Label(frame, text="许可证协议", style="Title.TLabel")
        title_label.pack(pady=20)
        
        # 许可证文本框
        license_frame = ttk.Frame(frame)
        license_frame.pack(fill=tk.BOTH, expand=True, padx=50, pady=10)
        
        scrollbar = ttk.Scrollbar(license_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        license_text = tk.Text(license_frame, height=15, width=80, font=('SimHei', 9),
                              yscrollcommand=scrollbar.set, wrap=tk.WORD)
        license_text.pack(fill=tk.BOTH, expand=True)
        
        scrollbar.config(command=license_text.yview)
        
        # 许可证内容
        license_content = """
        股票量化投资系统许可证协议
        
        版权所有 © 2026 股票量化投资系统
        
        1. 许可范围
        本系统仅供个人学习和研究使用，不得用于商业用途。
        
        2. 安装和使用
        用户可以自由安装、使用、复制和分发本系统，但必须保留所有版权信息。
        
        3. 免责声明
        本系统提供的所有信息和数据仅供参考，不构成任何投资建议。
        用户使用本系统进行投资决策所产生的风险和损失，由用户自行承担。
        
        4. 知识产权
        本系统的所有知识产权归开发者所有。
        
        5. 终止
        如用户违反本协议，开发者有权终止用户对本系统的使用许可。
        
        6. 修订
        开发者保留随时修订本协议的权利，修订后的协议将在系统更新时自动生效。
        """
        license_text.insert(tk.END, license_content)
        license_text.config(state=tk.DISABLED)
        
        # 同意复选框
        self.accept_var = tk.BooleanVar(value=False)
        accept_check = ttk.Checkbutton(frame, text="我已阅读并同意上述许可证协议",
                                     variable=self.accept_var)
        accept_check.pack(pady=10)
        
        # 导航按钮
        nav_frame = ttk.Frame(frame)
        nav_frame.pack(fill=tk.X, pady=20)
        
        back_button = ttk.Button(nav_frame, text="< 上一步", command=lambda: self._prev_page())
        back_button.pack(side=tk.LEFT, padx=10, expand=True)
        
        next_button = ttk.Button(nav_frame, text="下一步 >", command=lambda: self._next_page())
        next_button.pack(side=tk.RIGHT, padx=10, expand=True)
        
        return frame
    
    def _create_install_path_page(self):
        """
        创建安装路径选择页面
        """
        frame = ttk.Frame(self.container)
        
        # 标题
        title_label = ttk.Label(frame, text="选择安装路径", style="Title.TLabel")
        title_label.pack(pady=20)
        
        # 安装路径选择
        path_frame = ttk.Frame(frame)
        path_frame.pack(fill=tk.X, padx=50, pady=20)
        
        ttk.Label(path_frame, text="安装路径：").pack(side=tk.LEFT, padx=5, pady=5)
        
        self.install_path_var = tk.StringVar(value=self.install_config["install_path"])
        path_entry = ttk.Entry(path_frame, textvariable=self.install_path_var, width=50)
        path_entry.pack(side=tk.LEFT, padx=5, pady=5, expand=True, fill=tk.X)
        
        browse_button = ttk.Button(path_frame, text="浏览...", command=self._browse_install_path)
        browse_button.pack(side=tk.LEFT, padx=5, pady=5)
        
        # 路径信息
        info_label = ttk.Label(frame, text="建议安装在非系统盘，以获得更好的性能和稳定性")
        info_label.pack(pady=10)
        
        # 导航按钮
        nav_frame = ttk.Frame(frame)
        nav_frame.pack(fill=tk.X, pady=20)
        
        back_button = ttk.Button(nav_frame, text="< 上一步", command=lambda: self._prev_page())
        back_button.pack(side=tk.LEFT, padx=10, expand=True)
        
        next_button = ttk.Button(nav_frame, text="下一步 >", command=lambda: self._next_page())
        next_button.pack(side=tk.RIGHT, padx=10, expand=True)
        
        return frame
    
    def _create_component_page(self):
        """
        创建组件选择页面
        """
        frame = ttk.Frame(self.container)
        
        # 标题
        title_label = ttk.Label(frame, text="选择安装组件", style="Title.TLabel")
        title_label.pack(pady=20)
        
        # 组件选择列表
        component_frame = ttk.Frame(frame)
        component_frame.pack(fill=tk.BOTH, expand=True, padx=50, pady=20)
        
        # 创建虚拟环境
        self.create_venv_var = tk.BooleanVar(value=self.install_config["create_venv"])
        create_venv_check = ttk.Checkbutton(component_frame, 
                                          text="创建Python虚拟环境（推荐）",
                                          variable=self.create_venv_var)
        create_venv_check.pack(anchor=tk.W, pady=5)
        
        # 安装依赖
        self.install_deps_var = tk.BooleanVar(value=self.install_config["install_deps"])
        install_deps_check = ttk.Checkbutton(component_frame, 
                                           text="安装项目依赖（必须）",
                                           variable=self.install_deps_var)
        install_deps_check.pack(anchor=tk.W, pady=5)
        
        # 创建桌面快捷方式
        self.create_shortcut_var = tk.BooleanVar(value=self.install_config["create_shortcut"])
        create_shortcut_check = ttk.Checkbutton(component_frame, 
                                              text="创建桌面快捷方式",
                                              variable=self.create_shortcut_var)
        create_shortcut_check.pack(anchor=tk.W, pady=5)
        
        # 安装后启动
        self.start_after_install_var = tk.BooleanVar(value=self.install_config["start_after_install"])
        start_after_check = ttk.Checkbutton(component_frame, 
                                          text="安装完成后启动系统",
                                          variable=self.start_after_install_var)
        start_after_check.pack(anchor=tk.W, pady=5)
        
        # 导航按钮
        nav_frame = ttk.Frame(frame)
        nav_frame.pack(fill=tk.X, pady=20)
        
        back_button = ttk.Button(nav_frame, text="< 上一步", command=lambda: self._prev_page())
        back_button.pack(side=tk.LEFT, padx=10, expand=True)
        
        install_button = ttk.Button(nav_frame, text="开始安装", command=self._start_install)
        install_button.pack(side=tk.RIGHT, padx=10, expand=True)
        
        return frame
    
    def _create_progress_page(self):
        """
        创建安装进度页面
        """
        frame = ttk.Frame(self.container)
        
        # 标题
        title_label = ttk.Label(frame, text="正在安装...", style="Title.TLabel")
        title_label.pack(pady=20)
        
        # 进度条
        self.progress_var = tk.DoubleVar(value=0)
        progress_bar = ttk.Progressbar(frame, variable=self.progress_var, length=500, mode='determinate')
        progress_bar.pack(pady=20)
        
        # 进度信息
        self.progress_info_var = tk.StringVar(value="准备安装...")
        progress_info_label = ttk.Label(frame, textvariable=self.progress_info_var)
        progress_info_label.pack(pady=10)
        
        # 日志文本框
        log_frame = ttk.LabelFrame(frame, text="安装日志")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=50, pady=20)
        
        self.log_text = tk.Text(log_frame, height=15, font=('Courier New', 9), wrap=tk.WORD)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        # 取消按钮
        cancel_button = ttk.Button(frame, text="取消安装", command=self._cancel_install)
        cancel_button.pack(pady=10)
        
        return frame
    
    def _create_completion_page(self):
        """
        创建安装完成页面
        """
        frame = ttk.Frame(self.container)
        
        # 标题
        title_label = ttk.Label(frame, text="安装完成！", style="Title.TLabel")
        title_label.pack(pady=30)
        
        # 完成信息
        completion_text = """
        股票量化投资系统已成功安装到您的计算机上。
        
        您可以通过以下方式启动系统：
        • 桌面快捷方式
        • 开始菜单中的程序组
        • 安装目录下的stock_launcher_gui.exe
        
        感谢您选择股票量化投资系统！
        """
        completion_label = ttk.Label(frame, text=completion_text, justify=tk.CENTER, wraplength=600)
        completion_label.pack(pady=20)
        
        # 启动按钮
        self.launch_button = ttk.Button(frame, text="启动系统", command=self._launch_application)
        self.launch_button.pack(pady=20)
        
        # 关闭按钮
        close_button = ttk.Button(frame, text="关闭向导", command=self.root.quit)
        close_button.pack(pady=10)
        
        return frame
    
    def _browse_install_path(self):
        """
        浏览安装路径
        """
        path = filedialog.askdirectory(initialdir=self.install_config["install_path"])
        if path:
            self.install_path_var.set(path)
            self.install_config["install_path"] = path
    
    def _show_page(self, page_num):
        """
        显示指定页面
        """
        # 隐藏所有页面
        for page in self.pages.values():
            page.pack_forget()
        
        # 显示当前页面
        self.pages[page_num].pack(fill=tk.BOTH, expand=True)
        self.current_page = page_num
    
    def _next_page(self):
        """
        跳转到下一页
        """
        if self.current_page < self.total_pages - 1:
            # 验证当前页面
            if self._validate_page(self.current_page):
                self.current_page += 1
                self._show_page(self.current_page)
    
    def _prev_page(self):
        """
        跳转到上一页
        """
        if self.current_page > 0:
            self.current_page -= 1
            self._show_page(self.current_page)
    
    def _validate_page(self, page_num):
        """
        验证当前页面的输入
        """
        if page_num == 1:  # 许可证页面
            if not self.accept_var.get():
                messagebox.showwarning("警告", "请先阅读并同意许可证协议")
                return False
        
        return True
    
    def _start_install(self):
        """
        开始安装
        """
        # 更新安装配置
        self.install_config["install_path"] = self.install_path_var.get()
        self.install_config["create_venv"] = self.create_venv_var.get()
        self.install_config["install_deps"] = self.install_deps_var.get()
        self.install_config["create_shortcut"] = self.create_shortcut_var.get()
        self.install_config["start_after_install"] = self.start_after_install_var.get()
        
        # 跳转到进度页面
        self.current_page = 4
        self._show_page(self.current_page)
        
        # 启动安装线程
        threading.Thread(target=self._install_thread, daemon=True).start()
    
    def _install_thread(self):
        """
        安装线程
        """
        try:
            # 更新安装路径
            global BASE_DIR
            BASE_DIR = Path(self.install_config["install_path"])
            
            # 安装步骤
            steps = [
                ("初始化安装环境", self._init_install),
                ("创建虚拟环境", self._create_venv),
                ("安装依赖包", self._install_dependencies),
                ("创建桌面快捷方式", self._create_desktop_shortcut),
                ("完成安装", self._finish_install)
            ]
            
            # 执行安装步骤
            for i, (step_name, step_func) in enumerate(steps):
                self._update_progress(f"正在{step_name}...", (i + 1) / len(steps) * 100)
                step_func()
                time.sleep(0.5)
            
            # 安装完成
            self._update_progress("安装完成！", 100)
            time.sleep(1)
            
            # 跳转到完成页面
            self.root.after(0, lambda: self._show_page(5))
            
            # 安装后启动
            if self.install_config["start_after_install"]:
                self.root.after(1000, self._launch_application)
                
        except Exception as e:
            self._update_log(f"安装失败: {str(e)}", "error")
            messagebox.showerror("安装失败", f"安装过程中发生错误：{str(e)}")
    
    def _init_install(self):
        """
        初始化安装环境
        """
        self._update_log("初始化安装环境...")
        # 确保安装目录存在
        os.makedirs(self.install_config["install_path"], exist_ok=True)
        self._update_log(f"安装目录: {self.install_config['install_path']}")
    
    def _create_venv(self):
        """
        创建虚拟环境
        """
        if not self.install_config["create_venv"]:
            self._update_log("跳过创建虚拟环境")
            return
        
        self._update_log("正在创建虚拟环境...")
        venv_dir = Path(self.install_config["install_path"]) / "python313_venv"
        
        if venv_dir.exists():
            self._update_log("虚拟环境已存在，跳过创建")
            return
        
        cmd = [sys.executable, '-m', 'venv', str(venv_dir)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            self._update_log(f"虚拟环境创建成功: {venv_dir}")
            # 升级pip
            pip_cmd = [str(venv_dir / "Scripts" / "python.exe"), '-m', 'pip', 'install', '--upgrade', 'pip']
            subprocess.run(pip_cmd, capture_output=True, text=True)
        else:
            self._update_log(f"虚拟环境创建失败: {result.stderr}", "error")
    
    def _install_dependencies(self):
        """
        安装依赖包
        """
        if not self.install_config["install_deps"]:
            self._update_log("跳过安装依赖包")
            return
        
        self._update_log("正在安装依赖包...")
        
        # 获取Python解释器路径
        python_path = sys.executable
        venv_dir = Path(self.install_config["install_path"]) / "python313_venv"
        if venv_dir.exists():
            python_path = str(venv_dir / "Scripts" / "python.exe")
        
        # 检查requirements.txt是否存在
        requirements_file = Path(self.install_config["install_path"]) / "requirements.txt"
        if not requirements_file.exists():
            self._update_log(f"错误: 找不到requirements.txt文件", "error")
            return
        
        # 安装依赖
        cmd = [python_path, '-m', 'pip', 'install', '-r', str(requirements_file), '--no-cache-dir']
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, 
                                 cwd=self.install_config["install_path"])
        
        while True:
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                self._update_log(output.strip())
        
        stderr = process.stderr.read()
        if stderr:
            self._update_log(f"警告: {stderr.strip()}", "warning")
        
        if process.returncode == 0:
            self._update_log("依赖包安装成功")
        else:
            self._update_log(f"依赖包安装失败", "error")
    
    def _create_desktop_shortcut(self):
        """
        创建桌面快捷方式
        """
        if not self.install_config["create_shortcut"]:
            self._update_log("跳过创建桌面快捷方式")
            return
        
        self._update_log("正在创建桌面快捷方式...")
        
        try:
            # 调用create_shortcut.py
            shortcut_script = Path(self.install_config["install_path"]) / "create_shortcut.py"
            if shortcut_script.exists():
                cmd = [sys.executable, str(shortcut_script)]
                result = subprocess.run(cmd, capture_output=True, text=True, 
                                     cwd=self.install_config["install_path"])
                
                if result.returncode == 0:
                    self._update_log("桌面快捷方式创建成功")
                else:
                    self._update_log(f"桌面快捷方式创建失败: {result.stderr}", "warning")
            else:
                self._update_log("找不到create_shortcut.py脚本，跳过创建快捷方式", "warning")
        except Exception as e:
            self._update_log(f"创建快捷方式失败: {str(e)}", "warning")
    
    def _finish_install(self):
        """
        完成安装
        """
        self._update_log("安装完成！")
    
    def _update_progress(self, info, value):
        """
        更新安装进度
        """
        self.progress_info_var.set(info)
        self.progress_var.set(value)
        self.root.update_idletasks()
    
    def _update_log(self, message, level="info"):
        """
        更新安装日志
        """
        timestamp = time.strftime("[%Y-%m-%d %H:%M:%S]")
        log_line = f"{timestamp} {message}\n"
        
        self.log_text.insert(tk.END, log_line)
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def _cancel_install(self):
        """
        取消安装
        """
        if messagebox.askyesno("确认取消", "确定要取消安装吗？"):
            self.root.quit()
    
    def _launch_application(self):
        """
        启动应用程序
        """
        try:
            launcher_path = Path(self.install_config["install_path"]) / "stock_launcher_gui.py"
            if launcher_path.exists():
                # 获取Python解释器路径
                python_path = sys.executable
                venv_dir = Path(self.install_config["install_path"]) / "python313_venv"
                if venv_dir.exists():
                    python_path = str(venv_dir / "Scripts" / "python.exe")
                
                cmd = [python_path, str(launcher_path)]
                subprocess.Popen(cmd, cwd=str(self.install_config["install_path"]))
                self.root.quit()
            else:
                messagebox.showerror("启动失败", "找不到应用程序启动文件")
        except Exception as e:
            messagebox.showerror("启动失败", f"启动应用程序时发生错误：{str(e)}")

def main():
    """
    主函数
    """
    root = tk.Tk()
    app = InstallWizard(root)
    root.mainloop()

if __name__ == "__main__":
    main()