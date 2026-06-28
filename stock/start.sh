#!/bin/bash

# 股票预测系统一键启动脚本 (Linux/macOS)
# 作者: Stock Quant Team
# 日期: 2026-01-10

echo "============================================"
echo "股票预测系统一键启动脚本"
echo "============================================"
echo

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误: 未检测到Python 3。请先安装Python 3.7或更高版本。"
    echo "推荐安装Python 3.9或3.10，以获得最佳兼容性。"
    exit 1
fi

echo "已检测到Python 3环境"

# 使用python3而不是python
PYTHON="python3"
PIP="pip3"

# 检查虚拟环境是否存在
if [ ! -d ".venv" ]; then
    echo "未检测到虚拟环境，正在创建..."
    $PYTHON -m venv .venv
    if [ $? -ne 0 ]; then
        echo "错误: 创建虚拟环境失败。"
        exit 1
    fi
    echo "虚拟环境创建成功"
fi

echo "正在激活虚拟环境..."
source .venv/bin/activate
if [ $? -ne 0 ]; then
    echo "错误: 激活虚拟环境失败。"
    exit 1
fi

echo "虚拟环境激活成功"

# 升级pip
echo "正在升级pip..."
$PIP install --upgrade pip > /dev/null 2>&1

# 安装依赖
echo "正在安装项目依赖..."
$PIP install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "警告: 依赖安装过程中出现错误，但将继续尝试启动应用。"
fi

echo "依赖安装完成"

# 创建必要的目录结构
echo "正在创建必要的目录结构..."
mkdir -p data logs models models/saved_models

# 检查是否存在.env文件，如果不存在则创建示例文件
if [ ! -f ".env" ]; then
    echo "正在创建.env配置文件..."
    cp .env.example .env
    echo "已创建.env配置文件，请根据需要修改其中的配置项，特别是TUSHARE_TOKEN。"
    echo
    echo "如需获取TUSHARE_TOKEN，请访问: https://tushare.pro/register"
fi

# 启动Streamlit应用
echo "============================================"
echo "正在启动股票预测系统..."
echo "应用将在浏览器中自动打开"
echo "如果浏览器未自动打开，请手动访问: http://localhost:8501"
echo "============================================"
echo

echo "按 Ctrl+C 可以停止应用"

# 尝试打开浏览器
if command -v open &> /dev/null; then
    # macOS
    open http://localhost:8501
elif command -v xdg-open &> /dev/null; then
    # Linux
    xdg-open http://localhost:8501 &
elif command -v start &> /dev/null; then
    # Windows (WSL)
    start http://localhost:8501
fi

# 启动Streamlit应用
streamlit run streamlit_app.py

# 脚本结束
if [ $? -ne 0 ]; then
    echo "错误: 应用启动失败。"
    exit 1
fi