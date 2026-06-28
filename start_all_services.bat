@echo off
REM ============================================================
REM [已废弃 - DEPRECATED] 2026-06-15
REM ------------------------------------------------------------
REM 此脚本启动的是未完成的 React 前端 + FastAPI 微服务架构
REM （frontend/ + services/），该架构目前处于半成品状态：
REM   - 前端从未 npm install，TS 类型缺失，无法编译
REM   - strategy_service 没有任何业务路由
REM   - data_service 路由与前端契约不匹配，且全是 mock 数据
REM   - 本脚本第28/34行还有 cd 路径拼接 bug
REM
REM 当前可用的是 Streamlit 单体应用，请改用：
REM   D:\dev\stock\stock\start_streamlit.bat
REM 访问: http://localhost:8501
REM ============================================================

echo ================================================================
echo [警告] 此启动器已废弃，指向未完成的微服务架构
echo ================================================================
echo.
echo 当前可用的应用入口是 Streamlit:
echo   请运行: D:\dev\stock\stock\start_streamlit.bat
echo   访问:   http://localhost:8501
echo.
echo 如确实要尝试微服务架构（需要大量修复工作），请先阅读
echo   D:\dev\stock\stock\FIX_LOG.md
echo.
choice /c YN /m "仍要强行启动废弃的微服务架构吗"
if errorlevel 2 exit /b 0
echo.
echo ------------------------------------------------------------
echo 原始脚本内容继续执行（不建议）：
echo ------------------------------------------------------------

REM 生成原因：Windows批处理脚本，一键启动三个服务
REM 关键信息：支持前端(5173)、数据服务(8001)、策略服务(8002)的并行启动

echo ================================================================
echo 股票量化投资系统 - 本地开发环境启动器
echo ================================================================
echo.

REM 设置环境变量
set DATA_SERVICE_HOST=localhost
set DATA_SERVICE_PORT=8001
set STRATEGY_SERVICE_HOST=localhost
set STRATEGY_SERVICE_PORT=8002
set LOG_LEVEL=info
set DEBUG=true

REM 创建日志目录
if not exist logs mkdir logs

echo [INFO] 正在启动服务...
echo.

REM 启动数据服务
echo [1/3] 启动数据服务 (端口8001)...
cd stock\services\data_service
start "数据服务" cmd /k "python main.py > ..\..\..\logs\data_service_%date:~0,4%%date:~5,2%%date:~8,2%.log 2>&1"
cd ..\..\..\ntimeout /t 5 /nobreak >nul

REM 启动策略服务
echo [2/3] 启动策略服务 (端口8002)...
cd stock\services\strategy_service
start "策略服务" cmd /k "python main.py > ..\..\..\logs\strategy_service_%date:~0,4%%date:~5,2%%date:~8,2%.log 2>&1"
cd ..\..\..\ntimeout /t 5 /nobreak >nul

REM 启动前端服务
echo [3/3] 启动前端服务 (端口5173)...
cd frontend
start "前端服务" cmd /k "npm run dev > ..\logs\frontend_%date:~0,4%%date:~5,2%%date:~8,2%.log 2>&1"
cd ..
timeout /t 10 /nobreak >nul

echo.
echo ================================================================
echo 服务启动完成！
echo ================================================================
echo.
echo 访问地址:
echo   前端服务:     http://localhost:5173
echo   数据服务API:  http://localhost:8001/docs
echo   策略服务API:  http://localhost:8002/docs
echo.
echo 日志文件位置: logs\
echo.
echo 按任意键打开服务监控页面...
pause >nul

REM 打开浏览器访问前端
start http://localhost:5173

echo.
echo 服务已在后台运行，关闭此窗口不会停止服务。
echo 要停止服务，请关闭相应的命令行窗口或按Ctrl+C。
echo.
pause
