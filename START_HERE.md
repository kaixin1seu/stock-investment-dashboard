# 股票量化投资系统 - 启动指引

**更新日期**: 2026-06-15

## ✅ 当前可用入口

### Streamlit 单体应用（推荐）
```bash
# 双击运行，或在命令行执行：
D:\dev\stock\stock\start_streamlit.bat
```
访问：**http://localhost:8501**

包含全部功能：数据获取、数据处理、可视化、模型训练、智能推荐、任务管理。

---

## ⚠️ 请勿使用的入口（已废弃）

| 脚本 | 为什么不能用 |
|------|------------|
| `D:\dev\stock\start_all_services.bat` | 指向未完成的 React 微服务架构（前端从未安装依赖，后端无业务路由） |
| `D:\dev\stock\start_all_services.py` | 同上 |
| `D:\dev\stock\start_all_services_v2.py` | 同上 |
| `D:\dev\stock\stock\stock_launcher*.py` | GUI 包装器，依赖 Pillow 且路径配置混乱 |

这些脚本未删除，仅标记废弃。原因详见 `stock/FIX_LOG.md`。

---

## 目录结构说明

```
D:\dev\stock\
├── START_HERE.md              ← 本文件（启动指引）
├── stock\                     ← 当前可用的 Streamlit 应用（主目录）
│   ├── start_streamlit.bat    ← 官方推荐启动入口
│   ├── streamlit_app.py       ← Streamlit 主程序
│   ├── src\                   ← 业务源码（spider/model/processing/visualization）
│   ├── python313_venv\        ← Python 3.13 虚拟环境
│   └── FIX_LOG.md             ← 修复记录与架构说明
│
├── frontend\                  ← [未完成] React 前端（不可用，见 FIX_LOG.md）
├── start_all_services*.bat/py ← [已废弃] 指向 React 微服务，勿用
└── logs\                      ← 微服务日志（历史遗留）
```

---

## 常见问题

**Q: 启动后页面显示"首次使用引导"是 bug 吗？**
A: 不是。这是应用设计，首次运行会显示功能引导，点击"开始使用"即可进入主界面。

**Q: 数据获取功能报错怎么办？**
A: `.env` 里的 `TUSHARE_TOKEN` 未配置真实值时会降级使用模拟数据。如需真实数据，请到 [Tushare](https://tushare.pro) 注册获取 token 并填入 `stock\.env`。

**Q: 网页打不开/加载失败？**
A: 先确认 8501 端口没被占用，再检查 `start_streamlit.bat` 输出的错误信息。详细排查见 `stock/FIX_LOG.md`。
