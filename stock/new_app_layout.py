"""
新的股票量化投资系统界面布局
生成原因：基于用户需求改造为完全隐藏代码层的易用本地软件平台
关键信息：零代码操作、向导式流程、可视化配置、智能默认值
"""

import streamlit as st
from pathlib import Path
import sys

# 添加项目根目录到Python路径
current_dir = Path(__file__).parent.parent.absolute()
sys.path.append(str(current_dir))

# 导入配置
from src.config import config

# 导入可视化组件
from visualization_components import (
    render_stock_price_chart,
    render_technical_indicators_chart,
    render_data_table,
    render_comparison_chart,
    render_statistics_dashboard
)


def render_header():
    """渲染页面头部"""
    st.markdown("""
    <style>
        /* 现代化头部样式 */
        .modern-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 1.5rem 2rem;
            border-radius: 12px;
            margin-bottom: 2rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
            color: white;
        }
        .modern-header h1 {
            color: white;
            font-weight: 700;
            margin: 0;
            font-size: 1.8rem;
        }
        .modern-header p {
            color: rgba(255, 255, 255, 0.9);
            margin: 0.5rem 0 0 0;
            font-size: 0.95rem;
        }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div class="modern-header">
        <h1>📊 股票量化投资系统</h1>
        <p>完全本地化 · 零代码操作 · 智能数据分析</p>
    </div>
    """, unsafe_allow_html=True)


def render_welcome_section():
    """渲染欢迎区域"""
    st.markdown("""
    <style>
        .welcome-card {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
            margin-bottom: 2rem;
        }
        .feature-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-top: 1.5rem;
        }
        .feature-item {
            background: #f8f9fa;
            padding: 1.2rem;
            border-radius: 8px;
            transition: transform 0.2s ease;
        }
        .feature-item:hover {
            transform: translateY(-2px);
            background: #e9ecef;
        }
        .feature-icon {
            font-size: 2rem;
            margin-bottom: 0.5rem;
        }
        .feature-title {
            font-weight: 600;
            color: #2c3e50;
            margin-bottom: 0.3rem;
        }
        .feature-desc {
            font-size: 0.9rem;
            color: #6b7280;
        }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div class="welcome-card">
        <h2>👋 欢迎使用智能量化投资平台</h2>
        <p>本系统提供专业的股票数据分析、策略回测和智能预测功能，完全本地化运行，无需联网配置。</p>
        
        <div class="feature-grid">
            <div class="feature-item">
                <div class="feature-icon">📈</div>
                <div class="feature-title">智能数据获取</div>
                <div class="feature-desc">多数据源自动切换，支持A股和美股</div>
            </div>
            <div class="feature-item">
                <div class="feature-icon">🔬</div>
                <div class="feature-title">深度分析引擎</div>
                <div class="feature-desc">30+技术指标，机器学习预测</div>
            </div>
            <div class="feature-item">
                <div class="feature-icon">📊</div>
                <div class="feature-title">可视化仪表盘</div>
                <div class="feature-desc">实时图表，交互式数据探索</div>
            </div>
            <div class="feature-item">
                <div class="feature-icon">🎯</div>
                <div class="feature-title">向导式操作</div>
                <div class="feature-desc">零代码，简单点击即可完成分析</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_data_source_config():
    """渲染数据源配置卡片"""
    st.markdown("""
    <style>
        .config-card {
            background: white;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
            margin-bottom: 1.5rem;
        }
        .config-card h3 {
            color: #2c3e50;
            font-weight: 600;
            margin-bottom: 1rem;
        }
        .status-badge {
            display: inline-block;
            padding: 0.3rem 0.8rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 500;
            margin-left: 0.5rem;
        }
        .status-active {
            background: #10b981;
            color: white;
        }
        .status-inactive {
            background: #f59e0b;
            color: white;
        }
    </style>
    """, unsafe_allow_html=True)
    
    with st.container():
        st.markdown('<div class="config-card">', unsafe_allow_html=True)
        st.markdown('<h3>🔧 数据源配置</h3>', unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown('**主要数据源** <span class="status-badge status-active">Tushare</span>', unsafe_allow_html=True)
            st.info("国内A股市场首选数据源，提供完整历史数据")
            if st.button("配置Tushare", key="config_tushare"):
                st.session_state['show_config'] = 'tushare'
        
        with col2:
            st.markdown('**备用数据源** <span class="status-badge status-active">Tiingo</span>', unsafe_allow_html=True)
            st.info("国际市场数据，高质量美股数据支持")
            if st.button("配置Tiingo", key="config_tiingo"):
                st.session_state['show_config'] = 'tiingo'
        
        with col3:
            st.markdown('**其他数据源** <span class="status-badge status-active">多个</span>', unsafe_allow_html=True)
            st.info("Akshare、东方财富等多个备选数据源")
            if st.button("查看更多", key="config_more"):
                st.session_state['show_config'] = 'more'
        
        st.markdown('</div>', unsafe_allow_html=True)


def render_data_view():
    """渲染数据视图页面"""
    st.subheader("📊 数据视图")
    
    # 股票选择和数据源选择
    col1, col2, col3 = st.columns([2, 2, 2])
    
    with col1:
        symbol = st.text_input(
            "股票代码",
            value="600000",
            help="输入股票代码，如600000（A股）或AAPL（美股）"
        )
    
    with col2:
        data_source = st.selectbox(
            "数据源",
            options=["tushare", "tiingo", "akshare", "eastmoney"],
            index=0,
            help="选择数据源"
        )
    
    with col3:
        st.markdown('<br>', unsafe_allow_html=True)
        load_button = st.button("📥 加载数据", type="primary")
    
    # 模拟数据加载（实际应用中调用spider获取数据）
    if load_button:
        with st.spinner("正在获取数据..."):
            st.success(f"成功加载 {symbol} 的数据！")
            # 这里应该调用 spider.get_stock_data(symbol=symbol, data_source=data_source)
            # 示例数据（仅用于演示）
            import pandas as pd
            import numpy as np
            from datetime import datetime, timedelta
            
            dates = [datetime.now() - timedelta(days=i) for i in range(100, 0, -1)]
            np.random.seed(42)
            prices = 10 + np.cumsum(np.random.randn(100) * 0.1)
            
            st.session_state['current_data'] = pd.DataFrame({
                'date': dates,
                'open': prices + np.random.randn(100) * 0.05,
                'high': prices + np.abs(np.random.randn(100) * 0.1),
                'low': prices - np.abs(np.random.randn(100) * 0.1),
                'close': prices,
                'volume': np.random.randint(1000000, 5000000, 100)
            })
            
            # 计算技术指标
            df = st.session_state['current_data']
            df['MA5'] = df['close'].rolling(window=5).mean()
            df['MA10'] = df['close'].rolling(window=10).mean()
            df['MA20'] = df['close'].rolling(window=20).mean()
            df['MA60'] = df['close'].rolling(window=60).mean()
            
            delta = df['close'].diff()
            gain = delta.where(delta > 0, 0)
            loss = -delta.where(delta < 0, 0)
            avg_gain = gain.rolling(window=14).mean()
            avg_loss = loss.rolling(window=14).mean()
            rs = avg_gain / avg_loss
            df['RSI'] = 100 - (100 / (1 + rs))
            
            ema_short = df['close'].ewm(span=12).mean()
            ema_long = df['close'].ewm(span=26).mean()
            df['MACD'] = ema_short - ema_long
            df['MACD_signal'] = df['MACD'].ewm(span=9).mean()
            df['MACD_hist'] = df['MACD'] - df['MACD_signal']
            
            bb_middle = df['close'].rolling(window=20).mean()
            bb_std = df['close'].rolling(window=20).std()
            df['BOLL_mid'] = bb_middle
            df['BOLL_upper'] = bb_middle + 2 * bb_std
            df['BOLL_lower'] = bb_middle - 2 * bb_std
            
            df = df.dropna()
            st.session_state['current_data'] = df
    
    st.divider()
    
    # 如果有数据，显示可视化
    if 'current_data' in st.session_state and not st.session_state['current_data'].empty:
        data = st.session_state['current_data']
        
        # 视图选择标签页
        view_tabs = st.tabs([
            "📈 K线图", 
            "🔬 技术指标", 
            "📋 数据表格", 
            "📊 统计信息"
        ])
        
        with view_tabs[0]:
            st.subheader("K线图（蜡烛图）")
            render_stock_price_chart(
                data, 
                symbol=symbol,
                show_volume=True,
                show_ma=True,
                ma_periods=[5, 10, 20, 60]
            )
        
        with view_tabs[1]:
            st.subheader("技术指标分析")
            render_technical_indicators_chart(
                data,
                symbol=symbol,
                indicators=['MA', 'MACD', 'RSI', 'BOLL']
            )
        
        with view_tabs[2]:
            st.subheader("原始数据表格")
            render_data_table(data, symbol=symbol, max_rows=50)
        
        with view_tabs[3]:
            st.subheader("统计信息仪表盘")
            render_statistics_dashboard(data, symbol=symbol)
    else:
        st.info("👋 请输入股票代码并点击"加载数据"按钮开始分析")


def render_quick_actions():
    """渲染快速操作区域"""
    st.markdown("""
    <style>
        .action-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
        }
        .action-card {
            background: white;
            border-radius: 10px;
            padding: 1.5rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
            text-align: center;
            cursor: pointer;
            transition: all 0.2s ease;
            border: 2px solid transparent;
        }
        .action-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12);
            border-color: #667eea;
        }
        .action-icon {
            font-size: 2.5rem;
            margin-bottom: 0.8rem;
        }
        .action-title {
            font-weight: 600;
            color: #2c3e50;
            margin-bottom: 0.3rem;
        }
    </style>
    """, unsafe_allow_html=True)
    
    st.subheader("🚀 快速操作")
    st.markdown('<div class="action-grid">', unsafe_allow_html=True)
    
    actions = [
        {"icon": "📥", "title": "获取股票数据", "action": "get_data"},
        {"icon": "🔍", "title": "数据分析", "action": "analyze"},
        {"icon": "📈", "title": "策略回测", "action": "backtest"},
        {"icon": "🤖", "title": "智能预测", "action": "predict"},
        {"icon": "📊", "title": "可视化展示", "action": "visualize"},
        {"icon": "⚙️", "title": "系统设置", "action": "settings"},
    ]
    
    for action in actions:
        st.markdown(f"""
        <div class="action-card">
            <div class="action-icon">{action['icon']}</div>
            <div class="action-title">{action['title']}</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)


def render_status_panel():
    """渲染系统状态面板"""
    st.markdown("""
    <style>
        .status-panel {
            background: white;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
        }
        .status-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.8rem 0;
            border-bottom: 1px solid #e5e7eb;
        }
        .status-item:last-child {
            border-bottom: none;
        }
        .status-label {
            color: #6b7280;
            font-size: 0.9rem;
        }
        .status-value {
            font-weight: 600;
            color: #2c3e50;
        }
        .status-good {
            color: #10b981;
        }
        .status-warning {
            color: #f59e0b;
        }
        .status-bad {
            color: #ef4444;
        }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="status-panel">', unsafe_allow_html=True)
    st.markdown('<h3>📊 系统状态</h3>', unsafe_allow_html=True)
    
    # 模拟状态数据（实际应用中从状态管理器获取）
    status_items = [
        {"label": "数据缓存状态", "value": "正常", "class": "status-good"},
        {"label": "最后更新时间", "value": "2小时前", "class": "status-good"},
        {"label": "已处理股票数", "value": "3,547", "class": "status-good"},
        {"label": "可用存储空间", "value": "1.2 GB", "class": "status-good"},
    ]
    
    for item in status_items:
        st.markdown(f"""
        <div class="status-item">
            <span class="status-label">{item['label']}</span>
            <span class="status-value {item['class']}">{item['value']}</span>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)


def render_help_section():
    """渲染帮助和提示区域"""
    with st.expander("💡 使用提示"):
        st.markdown("""
        **快速开始指南：**
        
        1. **配置数据源**：点击左侧"数据源配置"按钮，设置Tushare或Tiingo API密钥
        2. **获取数据**：使用"快速操作"中的"获取股票数据"，输入股票代码和时间范围
        3. **分析数据**：系统自动计算技术指标，选择分析方法开始探索
        4. **策略回测**：定义量化策略，系统自动执行历史回测
        5. **查看结果**：可视化展示回测绩效和预测结果
        
        **数据源说明：**
        - **Tushare**：中国A股市场数据，需要API Token
        - **Tiingo**：美国和全球市场数据，支持调整后价格，API密钥：`api916debe8d1a787d683b9b478cdcf77dcaac5314e`
        - **Akshare**：免费的中国市场数据源，无需API密钥
        
        **系统特点：**
        ✅ 完全本地运行，无需联网配置  
        ✅ 零代码操作，向导式流程  
        ✅ 智能缓存，减少API调用  
        ✅ 多数据源自动切换，确保数据完整性  
        ✅ 支持断点续传，中断可恢复
        """)


def main_layout():
    """主布局函数"""
    # 页面配置
    st.set_page_config(
        page_title="股票量化投资系统",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # 渲染头部
    render_header()
    
    # 侧边栏导航
    with st.sidebar:
        st.markdown('<h3 style="color: #2c3e50; font-weight: 600;">📍 导航菜单</h3>', unsafe_allow_html=True)
        
        page = st.radio(
            "选择功能",
            ["首页", "数据视图", "数据管理", "分析工具", "策略回测", "智能预测", "系统设置"],
            label_visibility="collapsed"
        )
        
        st.divider()
        
        # 配置快捷链接
        if st.button("⚙️ 数据源配置", key="sidebar_config"):
            st.session_state['page'] = 'config'
        if st.button("📊 系统状态", key="sidebar_status"):
            st.session_state['page'] = 'status'
        if st.button("📖 帮助文档", key="sidebar_help"):
            st.session_state['page'] = 'help'
    
    # 主内容区域
    if page == "首页":
        render_welcome_section()
        st.divider()
        render_quick_actions()
        st.divider()
        render_status_panel()
        render_help_section()
    
    elif page == "数据视图":
        render_data_view()
    elif page == "数据管理":
        render_data_source_config()
    elif page == "分析工具":
        st.subheader("🔬 数据分析工具")
        st.info("分析工具功能开发中...")
    elif page == "策略回测":
        st.subheader("📈 策略回测")
        st.info("策略回测功能开发中...")
    elif page == "智能预测":
        st.subheader("🤖 智能预测")
        st.info("智能预测功能开发中...")
    elif page == "系统设置":
        st.subheader("⚙️ 系统设置")
        st.info("系统设置功能开发中...")


if __name__ == "__main__":
    main_layout()
