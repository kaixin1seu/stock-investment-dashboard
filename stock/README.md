# 股票量化投资系统

## 项目介绍

这是一个功能完整的股票量化投资系统，集成了数据获取、清洗、处理、可视化、模型训练和智能推荐等功能。系统采用模块化设计，支持多数据源接入，具备良好的扩展性和可维护性，现已支持Python 3.13。

**核心亮点：**
- 一键启动，简单易用
- 支持多种数据源（Tushare、Akshare、东方财富）
- 集成多种技术指标计算
- 支持多种机器学习模型（回归和分类）
- 智能推荐功能，提供个性化投资建议
- 自动更新机制，保持系统和依赖最新
- 可视化图表丰富，支持多种技术分析
- 友好的Web界面，采用现代化设计
- 完全兼容Python 3.13
- 支持中文路径，解决中文文件名问题

## 系统架构

```
├── src/                      # 源代码目录
│   ├── model/                # 机器学习模型模块
│   ├── processing/           # 数据处理模块
│   ├── spider/               # 数据爬虫模块
│   ├── utils/                # 工具函数
│   ├── visualization/        # 数据可视化模块
│   ├── config.py             # 配置管理
│   └── main.py               # 系统入口
├── data/                     # 数据存储目录
├── logs/                     # 日志文件目录
├── models/                   # 模型保存目录
├── requirements.txt          # 依赖库列表
├── streamlit_app.py          # Web应用入口
├── start.bat                 # Windows一键启动脚本
├── start.sh                  # Linux/macOS一键启动脚本
└── README.md                 # 项目说明文档
```

## 核心功能

### 1. 数据获取
- 支持Tushare API数据获取
- 支持Akshare数据获取
- 支持东方财富API数据获取
- 支持模拟数据生成
- API请求频率限制和缓存机制
- 断点续传功能

### 2. 数据处理
- 数据清洗和预处理
- 缺失值处理
- 异常值检测和处理
- 技术指标计算（MA、EMA、RSI、MACD、布林带等）
- 数据标准化和归一化

### 3. 数据可视化
- 股票价格走势图
- 成交量图
- 技术指标图（RSI、MACD、布林带等）
- 相关性热力图
- 系统性能监控
- API使用情况监控
- 模型性能可视化

### 4. 模型训练
- 支持多种机器学习算法（线性回归、随机森林、SVR、逻辑回归等）
- 模型参数自动调优
- 模型性能评估
- 模型保存和加载
- 分类和回归任务支持

### 5. 智能推荐
- 基于多种技术指标的股票评分系统
- 潜力股票推荐，提供详细推荐理由
- 个性化交易策略生成
- 自动计算止盈止损建议
- 市场概览和统计分析

### 6. 自动更新
- 系统版本自动检查和更新
- 依赖库自动更新和管理
- 一键更新功能，简化维护
- 更新前自动备份重要文件
- 安全可靠的更新机制

### 7. 系统管理
- 统一日志管理
- 任务状态管理
- 断点续传
- 系统性能监控
- 健康检查

## 技术栈

- **编程语言**: Python 3.13+ (完全兼容)
- **数据处理**: pandas, numpy
- **可视化**: matplotlib, seaborn, Streamlit
- **机器学习**: scikit-learn
- **API客户端**: tushare, akshare, requests
- **日志管理**: logging
- **配置管理**: python-dotenv
- **任务调度**: APScheduler
- **缓存机制**: gzip压缩+内存缓存
- **自动更新**: 系统和依赖自动更新
- **智能推荐**: 基于技术指标的股票推荐

## 快速开始

### 一键启动（推荐）

#### Windows系统

系统提供了多个启动脚本，根据不同需求选择：

1. **基础启动**：
   - 双击运行 `start.bat` 脚本
   - 自动检查Python环境，创建虚拟环境，安装依赖，启动应用

2. **简易启动**：
   - 双击运行 `start_easy.bat` 脚本
   - 简化版启动脚本，适合已配置好环境的用户

3. **Python 3.13专用启动**：
   - 双击运行 `start_with_python313.bat` 脚本
   - 专门为Python 3.13优化的启动脚本
   - 确保使用正确的Python 3.13环境

4. **UTF-8编码支持启动**：
   - 双击运行 `start_utf8.bat` 脚本
   - 解决中文路径和文件名问题
   - 强制使用UTF-8编码

5. **PowerShell启动**：
   - 右键运行 `start_with_python313.ps1` 脚本
   - 使用PowerShell执行，提供更好的错误处理

所有脚本功能：
   - 自动检查Python环境
   - 创建和激活虚拟环境（如果需要）
   - 安装或更新依赖包
   - 启动Streamlit应用
   - 自动打开浏览器访问应用

#### Linux/macOS系统

1. 下载项目源码到本地
2. 打开终端，进入项目目录
3. 赋予脚本执行权限：`chmod +x start.sh`
4. 运行脚本：`./start.sh`
5. 脚本会自动：
   - 检查Python环境
   - 创建虚拟环境（如果需要）
   - 安装依赖包
   - 启动Streamlit应用
   - 打开浏览器访问应用

### 手动安装

#### 1. 安装依赖

```bash
pip install -r requirements.txt
```

#### 2. 配置API密钥

复制 `.env.example` 文件并重命名为 `.env`，然后在其中配置Tushare API密钥：

```
# Tushare API 令牌 - 必须配置
TUSHARE_TOKEN=your_tushare_token_here
```

#### 3. 启动应用

```bash
streamlit run streamlit_app.py
```

#### 4. 访问应用

打开浏览器，访问 `http://localhost:8501`

## 使用说明

### 1. Web界面使用

1. **数据获取**：在左侧菜单选择"数据获取"，输入股票代码和日期范围，点击"获取数据"按钮
2. **数据处理**：在左侧菜单选择"数据处理"，选择股票代码，点击"处理数据"按钮
3. **模型训练**：在左侧菜单选择"模型训练"，选择股票代码和模型类型（支持6种模型），点击"训练模型"按钮
4. **可视化**：在左侧菜单选择"可视化"，选择股票代码和可视化类型，点击"生成可视化"按钮
5. **智能推荐**：在左侧菜单选择"智能推荐"，查看市场概览和潜力股票推荐
   - 系统自动根据技术指标综合评分推荐股票
   - 提供详细的推荐理由和技术分析
   - 支持一键生成所有推荐股票的交易策略
   - 包含止盈止损建议，帮助控制风险
6. **自动更新**：在左侧菜单选择"自动更新"
   - 检查系统更新，获取最新版本
   - 检查依赖更新，确保所有库都是最新
   - 支持一键更新系统和依赖
   - 更新前自动备份重要文件
7. **任务管理**：在左侧菜单选择"任务管理"，查看和管理系统任务

### 2. Python代码使用

#### 获取单只股票数据

```python
from src.spider.stock_spider import StockSpider

# 创建爬虫实例
spider = StockSpider()

# 获取股票历史数据
stock_data = spider.get_stock_data('600000')
```

#### 处理股票数据

```python
from src.processing.data_processor import DataProcessor

# 创建数据处理器实例
processor = DataProcessor()

# 处理单只股票数据
processed_data = processor.process_data('600000')
```

#### 训练预测模型

```python
from src.model.stock_model import StockModel

# 创建模型实例
model = StockModel()

# 训练模型
model.train_and_evaluate('600000', model_type='random_forest')
```

#### 生成可视化图表

```python
from src.visualization.stock_visualizer import StockVisualizer

# 创建可视化实例
visualizer = StockVisualizer()

# 可视化单只股票
visualizer.visualize_all('600000')
```

## 系统配置

### 配置文件

配置文件路径：`.env`

主要配置项：

```
# Tushare API 令牌 - 必须配置
TUSHARE_TOKEN=your_tushare_token_here

# 日志级别：DEBUG, INFO, WARNING, ERROR, CRITICAL
# LOG_LEVEL=INFO

# 默认数据源：tushare, eastmoney, simulated
# DEFAULT_DATA_SOURCE=tushare

# API请求间隔（秒）
# REQUEST_INTERVAL=1.2

# 最大重试次数
# MAX_RETRIES=3

# 缓存有效期（秒）
# CACHE_TTL=3600
```

### 高级配置

详细配置说明请参考 `.env.example` 文件，其中包含所有可用配置项及其默认值。

## 最佳实践

1. **API使用建议**:
   - 利用缓存机制减少API请求次数
   - 合理设置请求间隔，避免触发频率限制
   - 优先使用本地缓存数据，减少API调用
   - 定期更新Tushare API密钥

2. **数据处理建议**:
   - 定期清理过期数据
   - 对重要数据进行备份
   - 建立数据质量监控机制
   - 使用多种数据源进行交叉验证

3. **模型训练建议**:
   - 选择合适的特征和模型
   - 定期更新模型
   - 结合多种模型进行综合预测
   - 对模型进行交叉验证

4. **系统维护建议**:
   - 定期检查日志文件
   - 监控系统性能指标
   - 及时更新依赖库
   - 定期备份配置文件和重要数据

## 系统监控

### 1. 系统性能监控

系统会自动监控CPU使用率、内存使用率和磁盘使用率，并生成可视化报告。

### 2. API使用情况监控

系统会记录API请求次数、成功率等指标，并生成可视化报告。

### 3. 任务执行监控

通过任务状态管理，可以实时查看任务执行进度和状态。

## 常见问题

### 1. 应用启动失败

- 检查Python版本是否为3.7或更高
- 检查依赖库是否正确安装
- 检查配置文件是否正确配置
- 查看日志文件获取详细错误信息

### 2. API请求失败

- 检查Tushare API密钥是否正确
- 检查网络连接是否正常
- 检查API请求频率是否超过限制
- 检查API积分是否充足

### 3. 数据获取为空

- 检查股票代码是否正确
- 检查日期范围是否合理
- 尝试使用备用数据源
- 检查数据源是否支持该股票

### 4. 模型预测效果不佳

- 检查特征选择是否合理
- 调整模型参数
- 尝试不同的模型算法
- 增加训练数据量
- 检查数据质量是否良好

## 测试

运行测试脚本：

```bash
python test_classification_model.py
python test_directional_prediction.py
python test_market_state.py
python test_portfolio_optimization.py
python test_trading_signals.py
```

## 版本更新

### v2.1.0 (2026-01-10)
- 完全兼容Python 3.13
- 支持中文路径和文件名
- 实现智能推荐功能，提供股票评分和策略推荐
- 添加自动更新机制，支持系统和依赖自动更新
- 优化Web界面，采用现代化卡片式设计
- 增强模型训练功能，支持6种模型（3种回归+3种分类）
- 实现高效缓存机制，提升系统性能
- 改进错误处理和日志管理
- 提供多种启动脚本，适应不同环境需求

### v2.0.0 (2026-01-10)
- 优化一键启动功能
- 添加Akshare数据源支持
- 优化配置管理
- 改进Web界面
- 修复多个bug
- 增强错误处理

### v1.0.0 (2025-12-30)
- 初始版本发布
- 实现基本的数据获取、处理和可视化功能
- 支持线性回归、随机森林和SVR模型

## 注意事项

1. **API使用限制**:
   - 严格遵守API提供商的使用规则
   - 合理设置请求频率，避免触发限制
   - 保护好API密钥，避免泄露

2. **数据合法性**:
   - 确保数据获取和使用符合相关法律法规
   - 尊重数据版权

3. **系统安全性**:
   - 定期更新系统和依赖库
   - 加强输入验证，防止注入攻击
   - 保护好敏感数据

4. **性能优化**:
   - 对于大量数据处理，考虑使用并行计算
   - 合理设置缓存策略，提高系统响应速度

5. **免责声明**:
   - 本系统仅用于学习和研究目的，不构成任何投资建议
   - 投资者应根据自身情况独立做出投资决策
   - 开发者不对使用本系统导致的任何损失负责

## 联系方式

如有问题或建议，欢迎联系开发者：

- Email: developer@example.com
- GitHub: https://github.com/example/stock-prediction-system

## 许可证

本项目采用MIT许可证，详见LICENSE文件。
