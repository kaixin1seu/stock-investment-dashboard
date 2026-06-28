# 📈 A股量化投资分析平台

> 东南大学大一项目 | Python FastAPI + React + TypeScript

## 功能

- **实时行情** — A股/CSI300实时数据获取与展示
- **策略回测** — 可视化策略编辑器 + 回测引擎
- **数据可视化** — 净值曲线、回撤图、雷达图等多维Dashboard
- **策略管理** — 多策略创建、保存、对比

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | React 18 + TypeScript + Vite + Tailwind CSS |
| 图表 | Recharts / ECharts |
| 后端 | Python FastAPI |
| 数据 | Tushare / Tiingo API |
| 架构 | 微服务（data_service + strategy_service）|

## 项目结构

```
├── frontend/           # React 前端
│   ├── src/pages/      # Dashboard, Backtest, Simulation, StrategyEditor
│   ├── src/components/ # Charts, Dashboard, Layout
│   └── src/features/   # Strategy Builder (Flow Canvas)
├── stock/              # Python 后端
│   ├── services/
│   │   ├── data_service/       # 行情数据 API
│   │   └── strategy_service/   # 策略回测引擎
│   └── main.py
└── start_all_services.py       # 一键启动脚本
```

## 快速开始

```bash
# 后端
cd stock
pip install -r requirements.txt
python main.py

# 前端
cd frontend
npm install
npm run dev
```

## 状态

🚧 开发中 — MVP阶段

---
*Built with AI assistance at Southeast University*
