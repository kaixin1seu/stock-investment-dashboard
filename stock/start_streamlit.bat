@echo off
chcp 65001 >nul
REM ============================================================
REM 股票量化投资系统 - 官方推荐启动入口
REM ------------------------------------------------------------
REM 版本: 2.1 (2026-06-15 修复后)
REM 说明: 启动 Streamlit 单体应用（数据/模型/可视化/推荐 全功能）
REM 访问: http://localhost:8501
REM ============================================================

title 股票量化投资系统 - Streamlit

REM 切换到脚本所在目录（避免双击时工作目录不对）
cd /d "%~dp0"

echo ==================================================
echo    股票量化投资系统 - Streamlit 启动器
echo    访问地址: http://localhost:8501
echo ==================================================
echo.

REM 固定路径配置（绝对路径，避免相对路径问题）
set "APP_DIR=%~dp0"
set "VENV_PYTHON=%APP_DIR%python313_venv\Scripts\python.exe"
set "PORT=8501"

REM 检查虚拟环境是否存在
if not exist "%VENV_PYTHON%" (
    echo [错误] 未找到虚拟环境: %VENV_PYTHON%
    echo 请先运行 start_with_python313.py 创建虚拟环境。
    pause
    exit /b 1
)

echo [信息] 使用 Python: %VENV_PYTHON%
echo [信息] 启动 Streamlit 应用...
echo [信息] 访问地址: http://localhost:%PORT%
echo [信息] 按 Ctrl+C 停止应用
echo.

REM 启动 Streamlit（绑定 0.0.0.0 以兼容 IPv4/IPv6 的 localhost 访问；自动打开浏览器）
"%VENV_PYTHON%" -m streamlit run streamlit_app.py --server.port %PORT% --server.address 0.0.0.0

REM 处理退出
if %ERRORLEVEL% neq 0 (
    echo.
    echo [错误] Streamlit 应用启动失败！
    echo 可能原因:
    echo   1. 端口 %PORT% 已被占用
    echo   2. Streamlit 未正确安装
    echo   3. streamlit_app.py 存在错误
    echo.
    echo 排查命令:
    echo   %VENV_PYTHON% -c "from src.spider.stock_spider import StockSpider; print('OK')"
    pause
)

echo.
echo [信息] 应用已停止
pause
