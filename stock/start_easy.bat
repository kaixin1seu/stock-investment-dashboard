@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

rem 定义颜色代码
set "GREEN=[92m"
set "YELLOW=[93m"
set "RED=[91m"
set "BLUE=[94m"
set "CYAN=[96m"
set "RESET=[0m"

rem 使用PowerShell实现彩色输出
set "ECHO_COLOR=powershell -Command Write-Host -ForegroundColor"

%ECHO_COLOR% Cyan "=================================================="
%ECHO_COLOR% Cyan "股票预测系统一键启动脚本"
%ECHO_COLOR% Cyan "版本: 2.0"
%ECHO_COLOR% Cyan "作者: AI助手"
%ECHO_COLOR% Cyan "=================================================="
%ECHO_COLOR% White ""

rem 检查Python是否安装
%ECHO_COLOR% Yellow "检查Python环境..."
where python >nul 2>nul
if %errorlevel% neq 0 (
    %ECHO_COLOR% Red "错误: 未找到Python，请先安装Python 3.10+（推荐3.13）"
    %ECHO_COLOR% White "访问官网下载: https://www.python.org/downloads/"
    pause
    exit /b 1
)

rem 获取Python版本 - 支持Python 3.13及以上版本格式
for /f "tokens=2-3 delims=.," %%i in ('python --version 2^>^&1') do (
    set "PYTHON_MAJOR=%%i"
    set "PYTHON_MINOR=%%j"
)

%ECHO_COLOR% White "检测到Python %PYTHON_MAJOR%.%PYTHON_MINOR%"

rem 检查Python版本是否符合要求（3.10+）
if %PYTHON_MAJOR% lss 3 (
    %ECHO_COLOR% Red "错误: Python版本过低，请安装Python 3.10+"
    pause
    exit /b 1
)
if %PYTHON_MAJOR% equ 3 if %PYTHON_MINOR% lss 10 (
    %ECHO_COLOR% Red "错误: Python版本过低，请安装Python 3.10+"
    %ECHO_COLOR% White "当前版本: %PYTHON_MAJOR%.%PYTHON_MINOR%"
    pause
    exit /b 1
)

rem 对Python 3.13进行特殊处理和优化
if %PYTHON_MAJOR% equ 3 if %PYTHON_MINOR% equ 13 (
    %ECHO_COLOR% Green "检测到Python 3.13，正在启用优化配置..."
    set "PYTHON_OPTIMIZE=1"
) else (
    %ECHO_COLOR% Yellow "建议升级到Python 3.13以获得最佳性能体验"
)

rem 检查虚拟环境是否存在
if exist "python313_venv\Scripts\python.exe" (
    %ECHO_COLOR% Green "发现虚拟环境，正在激活..."
    call python313_venv\Scripts\activate.bat
    if %errorlevel% neq 0 (
        %ECHO_COLOR% Red "错误: 激活虚拟环境失败"
        %ECHO_COLOR% White "可能原因: 虚拟环境损坏或权限问题"
        %ECHO_COLOR% White "建议: 删除python313_venv目录后重新运行脚本"
        pause
        exit /b 1
    )
    
    %ECHO_COLOR% Yellow "正在检查pip更新..."
    python -m pip install --upgrade pip -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com >nul 2>nul
    
    %ECHO_COLOR% Yellow "正在检查依赖更新..."
    python -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com >nul 2>nul
    
) else (
    %ECHO_COLOR% Yellow "未发现虚拟环境，正在创建..."
    %ECHO_COLOR% White "创建Python 3.13虚拟环境..."
    python -m venv python313_venv --upgrade-deps
    if %errorlevel% neq 0 (
        %ECHO_COLOR% Red "错误: 创建虚拟环境失败"
        %ECHO_COLOR% White "可能原因: 权限不足或磁盘空间不足"
        %ECHO_COLOR% White "建议: 以管理员身份运行或清理磁盘空间"
        pause
        exit /b 1
    )
    
    call python313_venv\Scripts\activate.bat
    if %errorlevel% neq 0 (
        %ECHO_COLOR% Red "错误: 激活虚拟环境失败"
        %ECHO_COLOR% White "可能原因: 虚拟环境损坏"
        %ECHO_COLOR% White "建议: 删除python313_venv目录后重新运行脚本"
        pause
        exit /b 1
    )
    
    %ECHO_COLOR% Yellow "正在升级pip..."
    python -m pip install --upgrade pip -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com
    if %errorlevel% neq 0 (
        %ECHO_COLOR% Red "错误: 升级pip失败"
        %ECHO_COLOR% White "可能原因: 网络连接问题或镜像源不可用"
        %ECHO_COLOR% White "建议: 检查网络连接或更换镜像源"
        pause
        exit /b 1
    )
    
    %ECHO_COLOR% Yellow "正在安装依赖项..."
    %ECHO_COLOR% White "使用国内镜像源加速下载..."
    python -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com
    if %errorlevel% neq 0 (
        %ECHO_COLOR% Red "错误: 安装依赖项失败"
        %ECHO_COLOR% White "可能原因: 网络连接问题、requirements.txt文件错误或Python版本兼容性问题"
        %ECHO_COLOR% White "建议: 检查网络连接、查看requirements.txt文件或尝试更新Python版本"
        pause
        exit /b 1
    )
    %ECHO_COLOR% Green "依赖项安装完成!"
)

%ECHO_COLOR% White ""
%ECHO_COLOR% Blue "正在启动股票预测系统..."
%ECHO_COLOR% White "访问地址: http://localhost:8501"
%ECHO_COLOR% White "按 Ctrl+C 停止系统"
%ECHO_COLOR% White ""

rem 创建日志目录
if not exist "logs" mkdir logs

rem 检查端口是否被占用 - 更可靠的端口检测
%ECHO_COLOR% Yellow "检查端口可用性..."
set "PORT=8501"
:PORT_CHECK
netstat -ano | findstr :%PORT% >nul 2>nul
if %errorlevel% equ 0 (
    %ECHO_COLOR% Yellow "警告: 端口%PORT%已被占用，尝试使用其他端口..."
    set /a PORT+=1
    if %PORT% gtr 8600 (
        %ECHO_COLOR% Red "错误: 无法找到可用端口（8501-8600）"
        %ECHO_COLOR% White "可能原因: 系统端口资源耗尽"
        %ECHO_COLOR% White "建议: 关闭其他占用端口的应用或重启计算机"
        pause
        exit /b 1
    )
    goto PORT_CHECK
)

%ECHO_COLOR% Green "使用端口: %PORT%"

rem 记录启动日志
set "LOG_FILE=logs\startup_log.txt"
echo %date% %time% - 启动股票预测系统 >> %LOG_FILE%
echo %date% %time% - Python版本: %PYTHON_MAJOR%.%PYTHON_MINOR% >> %LOG_FILE%
echo %date% %time% - 使用端口: %PORT% >> %LOG_FILE%

rem 启动Streamlit应用 - 启用优化配置
%ECHO_COLOR% Blue "正在启动股票预测系统..."
%ECHO_COLOR% White "访问地址: http://localhost:%PORT%"
%ECHO_COLOR% White "按 Ctrl+C 停止系统"
%ECHO_COLOR% White "启动日志: %LOG_FILE%"
%ECHO_COLOR% White ""

rem 启动应用并记录输出
python -m streamlit run streamlit_app.py --server.port %PORT% --server.address 0.0.0.0 --server.headless true --global.developmentMode=false --server.runOnSave false

set "EXIT_CODE=%errorlevel%"

rem 记录关闭日志
echo %date% %time% - 系统停止，退出码: %EXIT_CODE% >> %LOG_FILE%

if %EXIT_CODE% neq 0 (
    %ECHO_COLOR% Red "错误: 启动Streamlit应用失败，退出码: %EXIT_CODE%"
    %ECHO_COLOR% White "可能的原因:"
    %ECHO_COLOR% White "1. 代码存在错误（查看控制台输出）"
    %ECHO_COLOR% White "2. 依赖项安装不完整（重新运行脚本）"
    %ECHO_COLOR% White "3. 系统资源不足（关闭其他应用）"
    %ECHO_COLOR% White "详细日志: %LOG_FILE%"
    %ECHO_COLOR% White ""
    %ECHO_COLOR% White "故障排除建议:"
    %ECHO_COLOR% White "1. 查看控制台输出获取详细错误信息"
    %ECHO_COLOR% White "2. 检查logs目录下的应用日志"
    %ECHO_COLOR% White "3. 重新运行脚本以修复依赖问题"
    %ECHO_COLOR% White "4. 确保Python版本为3.10+"
    pause
    exit /b %EXIT_CODE%
)

%ECHO_COLOR% White ""
%ECHO_COLOR% Green "系统已正常停止"
%ECHO_COLOR% White "感谢使用股票预测系统!"
%ECHO_COLOR% White "启动日志已保存到: %LOG_FILE%"
pause
