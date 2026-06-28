# 修复记录：Streamlit 网页加载失败

**修复日期**: 2026-06-15
**状态**: ✅ 已修复，网页可正常加载

---

## 一、问题现象

访问 `http://localhost:8501` 时，网页一直停留在加载状态，最终加载失败。

## 二、根本原因

### 致命 Bug：`src/utils/cache_utils.py` 第 18 行导入错误

```python
# ❌ 错误写法（修复前）
from utils.logger import logger
```

`logger.py` 模块的 `__all__`（第 278-295 行）导出的是 `default_logger`、`spider_logger`、`model_logger` 等具名 logger，**根本不存在裸的 `logger` 对象**。因此这行 import 会抛出 `ImportError`。

其他模块都用了正确的别名写法，唯独 `cache_utils.py` 漏写了别名：

| 文件 | 写法 | 状态 |
|------|------|------|
| `src/spider/stock_spider.py:24` | `from utils.logger import spider_logger as logger` | ✅ |
| `src/model/stock_model.py:27` | `from utils.logger import model_logger as logger` | ✅ |
| `src/processing/data_processor.py:10` | `from utils.logger import processor_logger as logger` | ✅ |
| `src/visualization/stock_visualizer.py:13` | `from utils.logger import visualization_logger as logger` | ✅ |
| **`src/utils/cache_utils.py:18`** | `from utils.logger import logger` | ❌ 缺少别名 |

### 导入失败链（为何会导致整个网页崩溃）

```
streamlit_app.py:26  from src.spider.stock_spider import StockSpider
  └─ stock_spider.py:32  from utils.cache_utils import cache
      └─ cache_utils.py:18  from utils.logger import logger   ← ❌ ImportError
```

`cache_utils` 被 `stock_spider` 和 `data_processor` 同时导入，而这两者在 `streamlit_app.py` 顶层被导入。Streamlit 在渲染任何页面前就抛出 `ImportError`，浏览器表现为"一直加载失败"。

## 三、修复内容

### 1. `src/utils/cache_utils.py:18`（致命 bug）
```python
# ✅ 修复后
from utils.logger import default_logger as logger
```

### 2. `streamlit_app.py` 的 `Path` 未定义隐患
- 在文件顶部 import 区添加 `from pathlib import Path`
- 删除第 247 行和第 513 行的重复 `from pathlib import Path`
- 原因：第 41 行 `IMAGES_DIR = Path(current_dir) / "images"` 在 `Path` 被导入前执行，虽然 Python 模块执行顺序下侥幸没崩，但是脆弱写法，统一修复。

### 3. 启动入口收敛
- 升级 `start_streamlit.bat` 为官方推荐入口（加中文提示、错误排查指引）
- `D:\dev\stock\start_all_services.bat` 等指向废弃微服务架构的脚本加上废弃警告
- 新建 `D:\dev\stock\START_HERE.md` 作为项目导航

## 四、验证结果

| 验证项 | 结果 |
|--------|------|
| `from src.spider.stock_spider import StockSpider` | ✅ OK |
| `from src.processing.data_processor import DataProcessor` | ✅ OK |
| `from src.model.stock_model import StockModel` | ✅ OK |
| `from src.visualization.stock_visualizer import StockVisualizer` | ✅ OK |
| Streamlit 健康检查 `http://localhost:8501/_stcore/health` | ✅ 200 ok |
| 主页 `http://localhost:8501/` | ✅ 200，有效 HTML |
| WebSocket `/_stcore/stream` | ✅ Open |
| 启动日志 | ✅ 无 traceback |

## 五、已知的非阻塞问题（不影响网页加载）

以下问题**不影响应用启动**，但如需完善可单独处理：

1. **Redis 未安装**：`cache_utils.py` 会优雅降级到本地缓存（控制台有 WARNING，正常）
2. **日志文件占用**：`logs/stock_quant.log` 被占用时轮转报 `PermissionError`，不影响功能
3. **TUSHARE_TOKEN 未配置**：`.env` 里是占位符，会降级使用模拟数据。需要真实数据请到 tushare.pro 注册
4. **路径解析警告**：`config.py` 把部分路径解析到 `D:\` 根目录，已有默认值兜底

## 六、关于 React + FastAPI 微服务架构

项目中存在**另一套未完成的架构**（`frontend/` + `stock/services/`），目前处于半成品状态，本次修复**未触碰**：

| 问题 | 详情 |
|------|------|
| 前端从未安装依赖 | `frontend/` 下无 `node_modules`、无 lock 文件 |
| Tailwind 版本冲突 | `vite.config.ts` 用 v4 插件，`package.json` 是 v3.4.17 |
| TS 类型缺失 | `backendApi.ts` import 了 `Strategy/StockData/IndicatorData/Position`，但 `friendly.ts` 没导出 |
| 缺 axios 依赖 | `package.json` 无 axios，但 `backendApi.ts` 在用 |
| shadcn/ui 组件不存在 | 引用了 `@/components/ui/card` 等但从未生成 |
| strategy_service 零业务路由 | `main.py` 只有 `/health`，无任何 `include_router` |
| data_service 路由不匹配 | 后端是 `/api/v1/stock/*`，前端期望 `/stock/*` 和 `/market/*` |
| data_service 全是 mock | 所有端点返回硬编码假数据，标注 `# TODO` |

**结论**：微服务架构的前后端契约完全断裂，完善它的工作量约等于重写后端。建议先用 Streamlit 跑通业务，确认需求后再决定是否投入资源做架构迁移。

## 七、后续建议

1. **短期**：用 `start_streamlit.bat` 启动，验证各功能模块是否符合预期
2. **中期**：如需配置真实数据，编辑 `.env` 填入 `TUSHARE_TOKEN`
3. **长期（可选）**：如确认要上 React 架构，建议从零开始重新设计前后端 API 契约，而不是修补现有半成品

## 八、本次修改的文件清单

| 文件 | 操作 |
|------|------|
| `src/utils/cache_utils.py` | 修复第 18 行 import（核心修复） |
| `streamlit_app.py` | 统一 `Path` 导入位置 |
| `start_streamlit.bat` | 升级为官方推荐入口 |
| `D:\dev\stock\start_all_services.bat` | 标记废弃 |
| `D:\dev\stock\START_HERE.md` | 新建，项目导航 |
| `FIX_LOG.md` | 新建，本文件 |
