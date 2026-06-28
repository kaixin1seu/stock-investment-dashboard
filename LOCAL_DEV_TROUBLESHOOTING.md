# 本地开发环境配置与故障排除指南

> 生成原因：解决localhost拒绝连接问题，提供完整的本地环境配置方案
> 关键信息：包含3个服务的配置、常见问题解决方案、性能优化建议

## 📋 目录

1. [快速开始](#快速开始)
2. [服务架构](#服务架构)
3. [环境要求](#环境要求)
4. [配置详解](#配置详解)
5. [故障排除](#故障排除)
6. [性能优化](#性能优化)
7. [安全建议](#安全建议)

---

## 🚀 快速开始

### 一键启动所有服务

```bash
# 方式1：使用Python脚本（推荐）
python start_all_services.py

# 方式2：使用Windows批处理脚本（备用）
start_all_services.bat

# 方式3：手动逐个启动
# 终端1：数据服务
cd stock/services/data_service
python main.py

# 终端2：策略服务
cd stock/services/strategy_service
python main.py

# 终端3：前端服务
cd frontend
npm run dev
```

### 访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端服务 | http://localhost:5173 | React应用 |
| 数据服务API文档 | http://localhost:8001/docs | FastAPI Swagger |
| 策略服务API文档 | http://localhost:8002/docs | FastAPI Swagger |
| 数据服务健康检查 | http://localhost:8001/health | 健康状态 |
| 策略服务健康检查 | http://localhost:8002/health | 健康状态 |

---

## 🏗️ 服务架构

### 三服务架构

```
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│                 │      │                 │      │                 │
│  前端服务       │─────▶│  数据服务       │─────▶│  策略服务       │
│  (React + Vite) │  API │  (FastAPI)      │  API │  (FastAPI)      │
│  localhost:5173 │      │  localhost:8001 │      │  localhost:8002 │
│                 │◀─────│                 │◀─────│                 │
└─────────────────┘      └─────────────────┘      └─────────────────┘
```

### 技术栈

- **前端服务**：React 18 + Vite 6 + TypeScript + TailwindCSS + shadcn/ui
- **数据服务**：FastAPI + Uvicorn + Python 3.13
- **策略服务**：FastAPI + Uvicorn + Python 3.13

### 端口分配

| 服务 | 端口 | 用途 |
|------|------|------|
| 前端开发服务器 | 5173 | React热重载开发 |
| 数据服务 | 8001 | 股票数据、K线、指标 |
| 策略服务 | 8002 | 策略管理、回测、信号 |

---

## 💻 环境要求

### 系统要求

- **操作系统**：Windows 10/11, macOS 10.15+, Linux (Ubuntu 20.04+)
- **内存**：最低 4GB，推荐 8GB+
- **存储**：至少 2GB 可用空间
- **网络**：本地网络访问（localhost）

### 软件依赖

#### Python环境

```bash
# Python版本要求
python --version  # 需要 3.8+

# 创建虚拟环境（推荐）
cd stock
python -m venv python313_venv

# 激活虚拟环境
# Windows:
python313_venv\Scripts\activate
# Linux/macOS:
source python313_venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### Node.js环境

```bash
# Node.js版本要求
node --version  # 需要 18+
npm --version   # 需要 9+

# 安装前端依赖
cd frontend
npm install
```

### 环境变量配置

创建 `.env.local` 文件：

```bash
# 数据服务配置
DATA_SERVICE_HOST=localhost
DATA_SERVICE_PORT=8001

# 策略服务配置
STRATEGY_SERVICE_HOST=localhost
STRATEGY_SERVICE_PORT=8002

# 日志配置
LOG_LEVEL=info

# 调试模式
DEBUG=true
```

---

## 🔧 配置详解

### 前端配置 (vite.config.ts)

```typescript
export default defineConfig({
  server: {
    host: 'localhost',        // 绑定到本地（原为0.0.0.0）
    port: 5173,              // 前端端口
    strictPort: true,        // 严格端口模式
    cors: {
      origin: ['http://localhost:5173', 'http://127.0.0.1:5173'],
      credentials: true
    },
    proxy: {                 // API代理配置
      '/api/data': {
        target: 'http://localhost:8001',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/data/, '')
      },
      '/api/strategy': {
        target: 'http://localhost:8002',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/strategy/, '')
      }
    }
  }
})
```

**关键配置说明：**

1. **host: 'localhost'** - 仅本地访问，提高安全性
2. **proxy配置** - 解决跨域问题，前端通过 `/api/data` 和 `/api/strategy` 访问后端
3. **strictPort: true** - 确保端口不被占用时立即报错

### 数据服务配置 (main.py)

```python
if __name__ == "__main__":
    import uvicorn
    import os
    
    # 环境变量读取
    host = os.getenv("DATA_SERVICE_HOST", "localhost")
    port = int(os.getenv("DATA_SERVICE_PORT", "8001"))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    log_level = os.getenv("LOG_LEVEL", "info")
    
    uvicorn.run(
        app,
        host=host,              # 从环境变量读取
        port=port,
        log_level=log_level,
        reload=debug,           # 开发模式下启用热重载
        workers=1 if debug else 2
    )
```

### 策略服务配置 (main.py)

```python
if __name__ == "__main__":
    import uvicorn
    import os
    
    # 环境变量读取
    host = os.getenv("STRATEGY_SERVICE_HOST", "localhost")
    port = int(os.getenv("STRATEGY_SERVICE_PORT", "8002"))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    log_level = os.getenv("LOG_LEVEL", "info")
    
    uvicorn.run(
        app,
        host=host,              # 从环境变量读取
        port=port,
        log_level=log_level,
        reload=debug,           # 开发模式下启用热重载
        workers=1 if debug else 2
    )
```

---

## 🐛 故障排除

### 问题1: `localhost 拒绝了连接`

**现象**：
```
无法访问此网站
localhost 拒绝了连接。
ERR_CONNECTION_REFUSED
```

**原因分析**：
1. 服务未启动或已崩溃
2. 端口被防火墙阻止
3. 服务绑定到错误的地址（如0.0.0.0 vs localhost）
4. 端口被其他程序占用

**解决方案**：

**步骤1：检查服务状态**

```bash
# Windows
netstat -ano | findstr :5173  # 检查前端端口
netstat -ano | findstr :8001  # 检查数据服务端口
netstat -ano | findstr :8002  # 检查策略服务端口

# Linux/macOS
lsof -i :5173
lsof -i :8001
lsof -i :8002
```

**步骤2：检查服务日志**

```bash
# 查看日志目录
cd logs
type data_service_20250112.log
type strategy_service_20250112.log
type frontend_20250112.log
```

**步骤3：手动启动测试**

```bash
# 测试数据服务
cd stock/services/data_service
python main.py
# 应该看到: "数据服务启动中...服务地址: http://localhost:8001"

# 在浏览器访问: http://localhost:8001/docs
# 应该看到FastAPI文档
```

**步骤4：检查hosts文件**

```bash
# Windows: C:\Windows\System32\drivers\etc\hosts
# Linux/macOS: /etc/hosts

# 确保包含以下内容
127.0.0.1 localhost
::1 localhost
```

---

### 问题2: `CORS跨域错误`

**现象**：
```
Access to fetch at 'http://localhost:8001/api' from origin 'http://localhost:5173' 
has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present
```

**解决方案**：

**前端Vite配置**（已修复）：

```typescript
// vite.config.ts
server: {
  proxy: {
    '/api/data': {
      target: 'http://localhost:8001',
      changeOrigin: true,
      rewrite: (path) => path.replace(/^\/api\/data/, '')
    }
  }
}
```

**后端FastAPI配置**（已配置）：

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # 明确指定来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

### 问题3: `端口被占用`

**现象**：
```
Error: listen EADDRINUSE: address already in use :::5173
```

**解决方案**：

**步骤1：查找占用端口的进程**

```bash
# Windows
netstat -ano | findstr :5173
tasklist | findstr <PID>

# Linux/macOS
lsof -i :5173
```

**步骤2：终止占用进程**

```bash
# Windows
taskkill /PID <PID> /F

# Linux/macOS
kill -9 <PID>
```

**步骤3：修改端口**（可选）

```typescript
// vite.config.ts
server: {
  port: 5174  // 修改为其他端口
}
```

---

### 问题4: `服务启动后立即崩溃`

**现象**：
```
服务启动后立即退出，日志显示ImportError
```

**解决方案**：

**步骤1：检查Python依赖**

```bash
cd stock
pip list | findstr fastapi
pip list | findstr uvicorn

# 如果缺失，安装依赖
pip install -r requirements.txt
```

**步骤2：检查Node.js依赖**

```bash
cd frontend
npm list axios
npm list recharts

# 如果缺失，安装依赖
npm install
```

**步骤3：检查Python路径**

```bash
# 确保使用虚拟环境的Python
cd stock/services/data_service
which python  # 应该指向 python313_venv/Scripts/python
```

---

### 问题5: `前端无法连接后端API`

**现象**：
```
NetworkError: Failed to fetch
```

**解决方案**：

**检查API代理配置**：

```typescript
// vite.config.ts
proxy: {
  '/api/data': {
    target: 'http://localhost:8001',  // 确保端口正确
    changeOrigin: true,
    rewrite: (path) => path.replace(/^\/api\/data/, '')
  }
}
```

**检查API调用代码**：

```typescript
// 使用backendApi而不是friendlyApi
import { backendApi } from '../services/api/backendApi'

// 正确
const data = await backendApi.getStockInfo('600000')

// 错误（仍在使用mock数据）
// const data = await friendlyApi.getStockInfo('600000')
```

---

### 问题6: `Windows Defender阻止访问`

**现象**：
```
Windows Defender防火墙已阻止此应用的部分功能
```

**解决方案**：

**方法1：允许应用通过防火墙**

```bash
# 以管理员身份运行PowerShell
New-NetFirewallRule -DisplayName "Stock Data Service" -Direction Inbound -LocalPort 8001 -Protocol TCP -Action Allow
New-NetFirewallRule -DisplayName "Stock Strategy Service" -Direction Inbound -LocalPort 8002 -Protocol TCP -Action Allow
```

**方法2：临时关闭防火墙**（仅限开发环境）

```bash
# 不推荐，仅在开发测试时使用
netsh advfirewall set allprofiles state off
```

---

### 问题7: `Python虚拟环境问题`

**现象**：
```
ModuleNotFoundError: No module named 'fastapi'
```

**解决方案**：

**步骤1：重新创建虚拟环境**

```bash
cd stock
# 删除旧的虚拟环境
rmdir /s /q python313_venv

# 重新创建
python -m venv python313_venv

# 激活虚拟环境
python313_venv\Scripts\activate

# 重新安装依赖
pip install -r requirements.txt
```

**步骤2：验证虚拟环境**

```bash
# 检查Python路径
where python  # 应该显示虚拟环境路径在最前面

# 检查已安装包
pip list | findstr fastapi
```

---

## ⚡ 性能优化

### 1. 内存优化

**问题**：三个服务同时运行占用过多内存

**优化方案**：

```bash
# 限制Python服务内存使用（Windows）
set PYTHONMALLOC=malloc
set PYTHONASYNCIODEBUG=0

# 限制Node.js内存
set NODE_OPTIONS=--max-old-space-size=2048
```

### 2. 启动速度优化

**优化Vite启动**：

```bash
# 使用预构建依赖
cd frontend
npm run dev -- --force  # 强制重新预构建

# 或者配置vite.config.ts
export default defineConfig({
  optimizeDeps: {
    include: ['axios', 'recharts', 'lucide-react']
  }
})
```

**优化Python服务**：

```python
# 使用--no-reload参数生产环境
cd stock/services/data_service
python main.py --no-reload
```

### 3. 日志管理

**日志轮转配置**：

```python
# stock/services/data_service/main.py
import logging
from logging.handlers import RotatingFileHandler

# 配置日志轮转
handler = RotatingFileHandler(
    'logs/data_service.log',
    maxBytes=10*1024*1024,  # 10MB
    backupCount=5
)
```

### 4. 数据库性能

**启用缓存**：

```python
# 在数据服务中启用缓存
from functools import lru_cache

@lru_cache(maxsize=128)
def get_stock_data(symbol: str):
    # 缓存股票数据
    pass
```

---

## 🔒 安全建议

### 1. 开发环境安全

**绑定到localhost而非0.0.0.0**：

```python
# 正确	host = "localhost"
# 错误	host = "0.0.0.0"  # 允许外部访问，不安全
```

### 2. 环境变量管理

**使用.env文件**：

```bash
# .env.local（不提交到Git）
TUSHARE_TOKEN=your_token_here
TIINGO_API_KEY=your_key_here

# 在代码中读取
import os
tushare_token = os.getenv("TUSHARE_TOKEN")
```

### 3. 依赖安全

**定期更新依赖**：

```bash
# 检查过时的依赖
cd frontend
npm outdated

cd stock
pip list --outdated
```

### 4. 日志脱敏

**敏感信息过滤**：

```python
# 在日志中过滤敏感信息
import re

def sanitize_log(message: str) -> str:
    # 隐藏API密钥
    message = re.sub(r'api[_-]?key[=:]\s*[^\s]+', 'api_key=***', message, flags=re.IGNORECASE)
    return message
```

---

## 📊 资源占用参考

### 内存占用

| 服务 | 启动时 | 运行中（平均） | 峰值 |
|------|--------|---------------|------|
| 前端服务 | ~150MB | ~200MB | ~350MB |
| 数据服务 | ~100MB | ~150MB | ~250MB |
| 策略服务 | ~100MB | ~150MB | ~250MB |
| **总计** | **~350MB** | **~500MB** | **~850MB** |

### CPU占用

| 服务 | 空闲时 | 处理请求时 | 批量计算时 |
|------|--------|-----------|-----------|
| 前端服务 | ~1% | ~5% | ~15% |
| 数据服务 | ~1% | ~10% | ~30% |
| 策略服务 | ~1% | ~5% | ~40% |

### 磁盘空间

```bash
# 项目总大小（估算）
frontend/node_modules/        # ~300MB
python313_venv/              # ~500MB
logs/                        # ~10MB（轮转后）
codebase                     # ~50MB
----------------------------------------
总计：                       ~860MB
```

---

## 🎯 最佳实践

### 1. 开发工作流

```bash
# 1. 启动所有服务（推荐）
python start_all_services.py

# 2. 或者按需启动
cd stock/services/data_service && python main.py  # 终端1
cd stock/services/strategy_service && python main.py  # 终端2
cd frontend && npm run dev  # 终端3

# 3. 查看日志
tail -f logs/data_service_*.log
tail -f logs/strategy_service_*.log
tail -f logs/frontend_*.log
```

### 2. 代码热重载

**Python服务**：
- 已配置 `reload=True`（DEBUG模式）
- 修改代码后自动重启

**前端服务**：
- Vite内置HMR（热模块替换）
- 修改组件后页面自动更新

### 3. 调试技巧

**后端调试**：
```python
# 在代码中添加调试断点
import pdb; pdb.set_trace()

# 或者使用logging
import logging
logger = logging.getLogger(__name__)
logger.debug(f"变量值: {variable}")
```

**前端调试**：
```typescript
// 使用React DevTools浏览器扩展
// 在代码中添加debugger
debugger;

// 或者使用console
console.log('组件状态:', state);
```

### 4. 版本管理

```bash
# 提交代码前确保服务可正常启动
git add .
git commit -m "feat: 添加新功能"

# 创建功能分支
git checkout -b feature/new-strategy
git push origin feature/new-strategy
```

---

## 📞 获取帮助

### 日志文件位置

```
d:/dev/stock/
└── logs/
    ├── data_service_20250112.log
    ├── strategy_service_20250112.log
    └── frontend_20250112.log
```

### 常见问题速查

| 问题 | 解决方案 |
|------|----------|
| 端口被占用 | 查看[问题3](#问题3-端口被占用) |
| CORS错误 | 查看[问题2](#问题2-cors跨域错误) |
| 连接被拒绝 | 查看[问题1](#问题1-localhost-拒绝了连接) |
| 模块找不到 | 查看[问题4](#问题4-服务启动后立即崩溃) |

### 提交Issue

在提交问题前，请准备以下信息：

1. **操作系统版本**
2. **Python版本** (`python --version`)
3. **Node.js版本** (`node --version`)
4. **错误日志**（粘贴相关日志内容）
5. **复现步骤**
6. **已尝试的解决方案**

---

## ✅ 检查清单

在启动服务前，请确认：

- [ ] Python 3.8+ 已安装
- [ ] Node.js 18+ 已安装
- [ ] 虚拟环境已激活（stock/python313_venv）
- [ ] 前端依赖已安装（cd frontend && npm install）
- [ ] Python依赖已安装（pip install -r requirements.txt）
- [ ] 端口5173、8001、8002未被占用
- [ ] 防火墙允许本地访问
- [ ] hosts文件配置正确（127.0.0.1 localhost）

---

## 📝 版本历史

- **2025-01-12**: 初版 - 解决localhost连接问题，优化三服务配置

---

## 🔗 相关文档

- [INTEGRATION_PLAN.md](./INTEGRATION_PLAN.md) - 系统整合方案（已归档）
- [ARCHITECTURE_DESIGN.md](./ARCHITECTURE_DESIGN.md) - 架构设计文档（已归档）
- [Vite官方文档](https://vitejs.dev/config/)
- [FastAPI官方文档](https://fastapi.tiangolo.com/)
