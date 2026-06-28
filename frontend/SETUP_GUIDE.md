# 图形化量化策略平台 - 设置与测试指南

## 项目概述
这是一个面向非技术用户的股票量化投资平台，通过完全图形化界面隐藏所有代码实现，让零编程基础的用户能够轻松创建、回测和执行量化策略。

## 技术栈
- **前端框架**: React 18 + TypeScript
- **构建工具**: Vite 5
- **样式**: Tailwind CSS 3.4 + 毛玻璃效果
- **组件库**: TDesign React
- **图表库**: Recharts 2.15
- **流程图**: ReactFlow 11.11
- **状态管理**: Zustand 5.0
- **路由**: React Router DOM 6.26

## 快速开始

### 1. 安装依赖
```bash
cd d:\dev\stock\frontend
npm install
```

### 2. 启动开发服务器
```bash
npm run dev
```

访问 `http://localhost:5173` 查看应用

### 3. 构建生产版本
```bash
npm run build
```

## 功能测试流程

### 完整用户流程测试
按照以下步骤验证系统的完整功能：

#### 步骤1：访问仪表盘
1. 打开浏览器访问 `http://localhost:5173`
2. 验证以下组件正常显示：
   - ✅ 顶部导航栏（包含4个主要菜单）
   - ✅ 欢迎区域和账户总资产
   - ✅ 快速操作卡片（新建策略、我的策略库、最近回测）
   - ✅ 市场数据概览（带迷你趋势图）
   - ✅ 模拟交易概览
   - ✅ 性能指标面板

#### 步骤2：创建量化策略
1. 点击导航栏"策略编辑器"或快速操作"新建策略"
2. 验证策略编辑器页面：
   - ✅ 左侧模块库（技术指标、条件判断、买卖信号等6类模块）
   - ✅ 中央流程图画布（预置示例策略）
   - ✅ 右侧属性面板（选中节点时可编辑参数）
3. 测试拖拽功能：
   - 从左侧拖拽"技术指标"模块到画布
   - 连接节点创建策略逻辑
   - 点击节点，在右侧面板配置参数

#### 步骤3：运行回测
1. 点击编辑器顶部"快速回测"按钮，或从导航栏进入"回测"页面
2. 配置回测参数：
   - ✅ 初始资金（输入框，默认100,000）
   - ✅ 时间范围（选择器：最近一年/三年/五年）
   - ✅ 手续费率（滑块，默认0.1%）
   - ✅ 滑点设置（滑块，默认0.05%）
3. 点击"运行回测"按钮
4. 等待模拟API响应（约2秒模拟延迟）

#### 步骤4：分析回测结果
回测完成后验证以下可视化组件：

**图表区域（左侧）：**
- ✅ 收益曲线图（默认标签页）
- ✅ 回撤分析图
- ✅ 交易详情图（买卖点分布）
- ✅ 绩效指标雷达图（夏普比率、最大回撤等6个维度）

**关键指标面板（右侧）：**
- ✅ 总收益率（+42.3%）
- ✅ 年化收益率（+28.7%）
- ✅ 最大回撤（-15.2%）
- ✅ 夏普比率（2.45）
- ✅ 交易统计（总次数156、胜率64.2%等）

#### 步骤5：模拟交易
1. 从回测结果页面点击"创建模拟交易"（如有实现）
2. 或从导航栏进入"模拟交易"页面
3. 验证模拟交易控制台：
   - ✅ 账户概览信息
   - ✅ 持仓列表表格
   - ✅ 实时盈亏计算

## 模块架构验证

### 核心功能模块
1. **策略可视化编辑器** (`/src/features/strategy-builder/`)
   - `NodePalette.tsx` - 左侧模块库 ✅
   - `FlowCanvas.tsx` - 中央流程图画布 ✅
   - `PropertyPanel.tsx` - 右侧属性面板 ✅
   - `useStrategyFlow.ts` - 画布状态管理 ✅

2. **回测系统** (`/src/pages/Backtest.tsx`)
   - 图形化参数配置 ✅
   - 多图表结果展示 ✅
   - 关键绩效指标面板 ✅

3. **数据可视化组件** (`/src/components/charts/`)
   - `EquityCurveChart.tsx` - 收益曲线图 ✅
   - `DrawdownChart.tsx` - 回撤分析图 ✅
   - `TradeDetailsChart.tsx` - 交易详情图 ✅
   - `PerformanceRadarChart.tsx` - 绩效雷达图 ✅
   - `MiniTrendChart.tsx` - 迷你趋势图 ✅

4. **仪表盘组件** (`/src/components/dashboard/`)
   - `MarketOverview.tsx` - 市场概览 ✅
   - `SimulationOverview.tsx` - 模拟交易概览 ✅
   - `PerformanceMetrics.tsx` - 性能指标 ✅
   - `QuickActions.tsx` - 快速操作 ✅

### API服务层
- `friendlyApi.ts` - 图形化友好API封装 ✅
- 模拟数据生成器 - `mockData.ts` ✅
- 类型定义 - `friendly.ts` ✅

## 已知问题与解决方案

### 1. 依赖安装失败
**症状**: `npm install` 报错找不到 package.json
**解决方案**:
```bash
# 确保在正确的目录
cd d:\dev\stock\frontend
# 清除npm缓存
npm cache clean --force
# 重新安装
npm install
```

### 2. TypeScript编译错误
**症状**: `npm run build` 报类型错误
**解决方案**:
- 已修复 friendlyApi.ts 中的 `testResult` 未定义问题
- 如需进一步调试：`npx tsc --noEmit`

### 3. 开发服务器无法启动
**症状**: `npm run dev` 报端口占用或其他错误
**解决方案**:
```bash
# 检查端口占用
netstat -ano | findstr :5173
# 或使用其他端口
npm run dev -- --port 3000
```

## 自动化测试建议

### 单元测试（待实现）
```bash
# 安装测试依赖
npm install --save-dev jest @testing-library/react @testing-library/jest-dom

# 运行测试
npm test
```

### 集成测试（待实现）
使用 Cypress 或 Playwright 测试完整用户流程

## 项目状态总结
✅ **已完成的核心功能**:
1. 毛玻璃风格UI界面设计
2. 可视化策略编辑器（拖拽式流程图）
3. 图形化回测配置与结果展示
4. 丰富的数据可视化图表
5. 模拟交易控制台
6. 完整的路由导航系统

🚧 **待完善项**:
1. 真实后端API集成（当前为模拟API）
2. 自动化测试套件
3. 生产环境部署配置

## 联系方式
如有问题或建议，请参考项目文档或联系开发团队。

---
*最后更新: 2026-01-11*