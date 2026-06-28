#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票量化投资系统桌面快捷方式生成工具
用于自动创建指向系统启动器的桌面快捷方式
支持自动检测系统环境和最佳Python解释器
"""

import os
import sys
import platform
import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import filedialog

class ShortcutCreator:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("股票量化投资系统 - 快捷方式生成工具")
        self.root.geometry("600x450")
        self.root.resizable(False, False)
        
        # 设置图标（如果存在）
        icon_path = Path(__file__).parent / "favicon.ico"
        if icon_path.exists():
            self.root.iconbitmap(str(icon_path))
        
        # 获取当前脚本目录
        self.script_dir = Path(__file__).parent
        
        # 自动检测系统环境
        self._detect_system_environment()
        
        # 初始化变量
        self.shortcut_name = tk.StringVar(value="股票量化投资系统")
        self.target_path = tk.StringVar()
        self.python_path = tk.StringVar()
        self.launcher_path = tk.StringVar()
        self.description = tk.StringVar(value="一键启动股票量化投资系统")
        self.arguments = tk.StringVar(value="")  # 启动参数
        self.start_in = tk.StringVar(value=str(self.script_dir))  # 起始目录
        
        # 设置默认图标为新生成的封面图片
        default_icon = self.script_dir / "images" / "shortcut" / "cover_image.png"
        self.icon_path = tk.StringVar(value=str(default_icon) if default_icon.exists() else "")
        
        # 检测并设置最佳启动配置
        self._detect_best_launch_config()
        
        self.create_widgets()
    
    def _detect_system_environment(self):
        """
        自动检测系统环境
        """
        self.system_info = {
            "os": platform.system(),
            "os_version": platform.version(),
            "python_version": platform.python_version(),
            "available_python": [],
            "available_launchers": []
        }
        
        # 检测可用的Python解释器
        self._detect_python_interpreters()
        
        # 检测可用的启动器
        self._detect_available_launchers()
    
    def _detect_python_interpreters(self):
        """
        检测系统中可用的Python解释器
        """
        # 检查虚拟环境
        python313_venv = self.script_dir / "python313_venv" / "Scripts" / "python.exe"
        if python313_venv.exists():
            try:
                result = subprocess.check_output([str(python313_venv), "--version"], 
                                               text=True, stderr=subprocess.STDOUT)
                self.system_info["available_python"].append((str(python313_venv), result.strip()))
            except Exception as e:
                print(f"虚拟环境Python检测失败: {e}")
        
        # 检查系统Python
        for python_cmd in ["python", "python3", "python3.13"]:
            try:
                result = subprocess.check_output([python_cmd, "--version"], 
                                               text=True, stderr=subprocess.STDOUT)
                self.system_info["available_python"].append((python_cmd, result.strip()))
            except Exception:
                pass
    
    def _detect_available_launchers(self):
        """
        检测系统中可用的启动器
        """
        # 检查各种启动器
        launcher_paths = {
            "gui": self.script_dir / "stock_launcher_gui.py",
            "app_launcher": self.script_dir / "app_launcher.py",
            "streamlit": self.script_dir / "streamlit_app.py",
            "batch": self.script_dir / "start_easy.bat"
        }
        
        for launcher_type, launcher_path in launcher_paths.items():
            if launcher_path.exists():
                self.system_info["available_launchers"].append((launcher_type, str(launcher_path)))
    
    def _detect_best_launch_config(self):
        """
        检测最佳启动配置
        """
        # 默认选择GUI启动器
        best_launcher = None
        for launcher_type, launcher_path in self.system_info["available_launchers"]:
            if launcher_type == "gui":
                best_launcher = (launcher_type, launcher_path)
                break
        
        if not best_launcher and self.system_info["available_launchers"]:
            best_launcher = self.system_info["available_launchers"][0]
        
        # 默认选择虚拟环境Python
        best_python = None
        for python_path, python_version in self.system_info["available_python"]:
            if "python313_venv" in python_path:
                best_python = (python_path, python_version)
                break
        
        if not best_python and self.system_info["available_python"]:
            best_python = self.system_info["available_python"][0]
        
        if best_launcher and best_python:
            launcher_type, launcher_path = best_launcher
            python_path, _ = best_python
            
            self.python_path.set(python_path)
            self.launcher_path.set(launcher_path)
            
            # 如果是Python脚本，目标是Python解释器，参数是脚本路径
            if launcher_path.endswith(".py"):
                self.target_path.set(python_path)
                self.arguments.set(launcher_path)
            else:  # 批处理文件，直接作为目标
                self.target_path.set(launcher_path)
                self.arguments.set("")
    
    def _get_launcher_display_name(self, launcher_type):
        """
        获取启动器的显示名称
        """
        display_names = {
            "gui": "图形化启动器 (推荐)",
            "app_launcher": "应用启动器",
            "streamlit": "Streamlit直接启动",
            "batch": "批处理启动器"
        }
        return display_names.get(launcher_type, launcher_type)
    
    def create_widgets(self):
        """创建GUI组件"""
        # 添加样式
        style = ttk.Style()
        style.configure("Accent.TButton", foreground="white", background="#0078d7")
        style.configure("SystemInfo.TLabel", font=("Consolas", 9), foreground="#555555")
        
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="创建桌面快捷方式", font=("微软雅黑", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 系统信息（可选显示）
        sys_info_frame = ttk.LabelFrame(main_frame, text="系统环境信息")
        sys_info_frame.pack(fill=tk.X, pady=(0, 15))
        
        sys_info_text = f"操作系统: {self.system_info['os']} {self.system_info['os_version']}\n"
        sys_info_text += f"当前Python: {self.system_info['python_version']}\n"
        sys_info_text += f"可用Python解释器: {len(self.system_info['available_python'])}\n"
        sys_info_text += f"可用启动器: {len(self.system_info['available_launchers'])}"
        
        sys_info_label = ttk.Label(sys_info_frame, text=sys_info_text, style="SystemInfo.TLabel", justify=tk.LEFT)
        sys_info_label.pack(padx=10, pady=10, anchor=tk.W)
        
        # 快捷方式名称
        name_frame = ttk.Frame(main_frame)
        name_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(name_frame, text="快捷方式名称:").pack(side=tk.LEFT, padx=(0, 10))
        name_entry = ttk.Entry(name_frame, textvariable=self.shortcut_name, width=40)
        name_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Python解释器选择
        if self.system_info["available_python"]:
            python_frame = ttk.Frame(main_frame)
            python_frame.pack(fill=tk.X, pady=(0, 10))
            
            ttk.Label(python_frame, text="Python解释器:").pack(side=tk.LEFT, padx=(0, 10))
            
            python_options = [f"{ver} ({path})" for path, ver in self.system_info["available_python"]]
            python_var = tk.StringVar()
            
            if python_options:
                python_var.set(python_options[0])
            
            def on_python_change(event):
                """Python解释器改变时更新配置"""
                selected_index = python_options.index(python_var.get())
                selected_python, _ = self.system_info["available_python"][selected_index]
                self.python_path.set(selected_python)
                self._update_target_path()
            
            python_combo = ttk.Combobox(python_frame, textvariable=python_var, values=python_options, state="readonly")
            python_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
            python_combo.bind("<<ComboboxSelected>>", on_python_change)
        
        # 启动器选择
        if self.system_info["available_launchers"]:
            launcher_frame = ttk.Frame(main_frame)
            launcher_frame.pack(fill=tk.X, pady=(0, 10))
            
            ttk.Label(launcher_frame, text="启动器:").pack(side=tk.LEFT, padx=(0, 10))
            
            launcher_options = [f"{self._get_launcher_display_name(lt)} ({lp})" for lt, lp in self.system_info["available_launchers"]]
            launcher_var = tk.StringVar()
            
            if launcher_options:
                launcher_var.set(launcher_options[0])
            
            def on_launcher_change(event):
                """启动器改变时更新配置"""
                selected_index = launcher_options.index(launcher_var.get())
                _, selected_launcher = self.system_info["available_launchers"][selected_index]
                self.launcher_path.set(selected_launcher)
                self._update_target_path()
            
            launcher_combo = ttk.Combobox(launcher_frame, textvariable=launcher_var, values=launcher_options, state="readonly")
            launcher_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
            launcher_combo.bind("<<ComboboxSelected>>", on_launcher_change)
        
        # 目标文件路径
        target_frame = ttk.Frame(main_frame)
        target_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(target_frame, text="目标文件:").pack(side=tk.LEFT, padx=(0, 10))
        target_entry = ttk.Entry(target_frame, textvariable=self.target_path, state="readonly")
        target_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        # 启动参数
        args_frame = ttk.Frame(main_frame)
        args_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(args_frame, text="启动参数:").pack(side=tk.LEFT, padx=(0, 10))
        args_entry = ttk.Entry(args_frame, textvariable=self.arguments, width=40)
        args_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(args_frame, text="(自动生成，可修改)", foreground="gray").pack(side=tk.LEFT, padx=(5, 0))
        
        # 图标选择
        icon_frame = ttk.Frame(main_frame)
        icon_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(icon_frame, text="图标文件:").pack(side=tk.LEFT, padx=(0, 10))
        icon_entry = ttk.Entry(icon_frame, textvariable=self.icon_path)
        icon_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(icon_frame, text="浏览", command=self.browse_icon)
        browse_btn.pack(side=tk.LEFT)
        
        # 描述
        desc_frame = ttk.Frame(main_frame)
        desc_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(desc_frame, text="描述:").pack(side=tk.LEFT, padx=(0, 10))
        desc_entry = ttk.Entry(desc_frame, textvariable=self.description, width=40)
        desc_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 起始目录
        start_in_frame = ttk.Frame(main_frame)
        start_in_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(start_in_frame, text="起始目录:").pack(side=tk.LEFT, padx=(0, 10))
        start_in_entry = ttk.Entry(start_in_frame, textvariable=self.start_in, width=35)
        start_in_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        browse_start_in_btn = ttk.Button(start_in_frame, text="浏览", command=self.browse_start_in, width=10)
        browse_start_in_btn.pack(side=tk.LEFT)
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        # 创建按钮
        create_btn = ttk.Button(button_frame, text="创建快捷方式", command=self.create_shortcut, style="Accent.TButton")
        create_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # 取消按钮
        cancel_btn = ttk.Button(button_frame, text="取消", command=self.root.destroy)
        cancel_btn.pack(side=tk.LEFT)
        
        # 状态标签
        self.status_var = tk.StringVar(value="准备就绪")
        status_label = ttk.Label(main_frame, textvariable=self.status_var, foreground="green")
        status_label.pack(pady=(10, 0))
    
    def _update_target_path(self):
        """
        根据选择的Python解释器和启动器更新目标路径和参数
        """
        python_path = self.python_path.get()
        launcher_path = self.launcher_path.get()
        
        if launcher_path.endswith(".py"):
            self.target_path.set(python_path)
            self.arguments.set(launcher_path)
        else:  # 批处理文件，直接作为目标
            self.target_path.set(launcher_path)
            self.arguments.set("")
    
    def browse_icon(self):
        """浏览图标文件"""
        file_types = [
            ("图标文件", "*.ico"),
            ("可执行文件", "*.exe"),
            ("所有文件", "*.*")
        ]
        file_path = filedialog.askopenfilename(
            title="选择图标文件",
            filetypes=file_types,
            initialdir=str(self.script_dir)
        )
        if file_path:
            self.icon_path.set(file_path)
    
    def browse_start_in(self):
        """浏览起始目录"""
        dir_path = filedialog.askdirectory(
            title="选择起始目录",
            initialdir=str(self.script_dir)
        )
        if dir_path:
            self.start_in.set(dir_path)
    
    def create_shortcut(self):
        """创建桌面快捷方式"""
        try:
            # 检查操作系统
            if platform.system() != "Windows":
                messagebox.showerror("错误", "此工具仅支持Windows系统")
                return
            
            # 获取桌面路径
            desktop_path = Path.home() / "Desktop"
            
            # 构建快捷方式路径
            shortcut_path = desktop_path / f"{self.shortcut_name.get()}.lnk"
            
            # 检查快捷方式是否已存在
            if shortcut_path.exists():
                if not messagebox.askyesno("确认", "快捷方式已存在，是否覆盖？"):
                    return
            
            # 使用win32com创建快捷方式
                try:
                    import win32com.client
                    shell = win32com.client.Dispatch("WScript.Shell")
                    shortcut = shell.CreateShortCut(str(shortcut_path))
                    
                    # 设置快捷方式属性
                    shortcut.TargetPath = str(self.target_path.get())
                    shortcut.Arguments = self.arguments.get()  # 启动参数
                    shortcut.WorkingDirectory = self.start_in.get()  # 起始目录
                    shortcut.Description = self.description.get()
                    
                    # 设置图标（如果提供）
                    if self.icon_path.get():
                        shortcut.IconLocation = str(self.icon_path.get())
                    
                    # 保存快捷方式
                    shortcut.Save()
                    
                    self.status_var.set("快捷方式创建成功！")
                    messagebox.showinfo("成功", f"快捷方式已创建到桌面：\n{shortcut_path}")
                    
                except ImportError:
                    # 如果没有安装pywin32，尝试使用其他方法
                    self.create_shortcut_alt(shortcut_path)
                
        except Exception as e:
            self.status_var.set(f"创建失败：{str(e)}")
            messagebox.showerror("错误", f"创建快捷方式失败：\n{str(e)}")
    
    def create_shortcut_alt(self, shortcut_path):
        """备用方法创建快捷方式"""
        try:
            # 使用PowerShell命令创建快捷方式
            icon_param = f"-IconLocation '{self.icon_path.get()}'" if self.icon_path.get() else ""
            arguments = self.arguments.get()
            args_param = f"-Arguments '{arguments}'" if arguments else ""
            
            powershell_cmd = f'''
            $WshShell = New-Object -ComObject WScript.Shell
            $Shortcut = $WshShell.CreateShortcut('{shortcut_path}')
            $Shortcut.TargetPath = '{self.target_path.get()}'
            $Shortcut.Arguments = '{arguments}'
            $Shortcut.WorkingDirectory = '{self.start_in.get()}'
            $Shortcut.Description = '{self.description.get()}'
            {icon_param}
            $Shortcut.Save()
            '''
            
            import subprocess
            subprocess.run(["powershell", "-Command", powershell_cmd], check=True)
            
            self.status_var.set("快捷方式创建成功！")
            messagebox.showinfo("成功", f"快捷方式已创建到桌面：\n{shortcut_path}")
            
        except Exception as e:
            raise Exception(f"创建快捷方式失败，请确保已安装pywin32库：\n{str(e)}")
    
    def run(self):
        """运行GUI应用"""
        self.root.mainloop()

def main():
    """主函数"""
    # 检查Python版本
    if sys.version_info < (3, 6):
        print("错误：需要Python 3.6或更高版本")
        sys.exit(1)
    
    # 检查操作系统
    if platform.system() != "Windows":
        print("错误：此工具仅支持Windows系统")
        sys.exit(1)
    
    # 启动GUI
    app = ShortcutCreator()
    app.run()

if __name__ == "__main__":
    main()
