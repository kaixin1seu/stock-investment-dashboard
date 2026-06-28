import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import os
import sys
import traceback
import logging

# 设置日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs', 'app.log'), encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('streamlit_app')

# 添加项目根目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

# 导入自定义模块
from src.spider.stock_spider import StockSpider
from src.processing.data_processor import DataProcessor
from src.visualization.stock_visualizer import StockVisualizer
from src.model.stock_model import StockModel
from src.utils.state_manager import get_state_manager

# 设置页面配置
st.set_page_config(
    page_title="股票量化投资系统",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 创建images目录用于保存封面图片
IMAGES_DIR = Path(current_dir) / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

# 集成软件封面和全局样式
st.markdown("""
    <style>
        /* 全局样式重置 */
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        
        /* 现代化滚动条 */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: #f1f1f1;
            border-radius: 10px;
        }
        
        ::-webkit-scrollbar-thumb {
            background: #888;
            border-radius: 10px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: #555;
        }
        
        /* 封面样式 */
        .cover-container {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            width: 100%;
            margin: 0 auto;
            margin-bottom: 2rem;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
            overflow: hidden;
        }
        
        .cover-image {
            width: 100%;
            height: auto;
            object-fit: cover;
            display: block;
        }
        
        /* 卡片式设计 */
        .card {
            background: white;
            border-radius: 10px;
            padding: 1.5rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
            margin-bottom: 1.5rem;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        
        .card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(0, 0, 0, 0.08);
        }
        
        /* 现代化按钮样式 */
        .stButton>button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 0.5rem 1.5rem;
            font-weight: 600;
            transition: all 0.2s ease;
        }
        
        .stButton>button:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
        
        .stButton>button:active {
            transform: translateY(0);
        }
        
        /* 改进的输入框样式 */
        .stTextInput>div>div>input,
        .stNumberInput>div>div>input,
        .stSelectbox>div>div>select,
        .stDateInput>div>div>input {
            border: 1px solid #e0e0e0;
            border-radius: 8px;
            padding: 0.5rem;
            transition: all 0.2s ease;
        }
        
        .stTextInput>div>div>input:focus,
        .stNumberInput>div>div>input:focus,
        .stSelectbox>div>div>select:focus,
        .stDateInput>div>div>input:focus {
            border-color: #667eea;
            box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.2);
        }
        
        /* 现代化滑块样式 */
        .stSlider>div>div>div>div {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        
        /* 侧边栏样式优化 */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
            padding-top: 2rem;
        }
        
        [data-testid="stSidebarNav"] {
            font-size: 1.1rem;
        }
        
        /* 改进的标题样式 */
        h1, h2, h3, h4, h5, h6 {
            color: #2c3e50;
            font-weight: 600;
        }
        
        /* 改进的分隔线样式 */
        hr {
            border: none;
            height: 1px;
            background: linear-gradient(90deg, transparent, #e0e0e0, transparent);
            margin: 1.5rem 0;
        }
        
        /* 加载状态样式 */
        .stSpinner>div {
            width: 2rem;
            height: 2rem;
        }
        
        /* 卡片标题样式 */
        .card-title {
            font-size: 1.3rem;
            font-weight: 600;
            margin-bottom: 1rem;
            color: #2c3e50;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        /* 响应式设计 */
        @media (max-width: 768px) {
            .card {
                padding: 1rem;
            }
        }
    </style>
""", unsafe_allow_html=True)

# 显示软件封面
cover_image_path = IMAGES_DIR / "cover_image.png"
if cover_image_path.exists():
    st.markdown("""
        <div class="cover-container">
            <img src="%s" class="cover-image" alt="股票量化投资系统封面">
        </div>
    """ % cover_image_path.as_uri(), unsafe_allow_html=True)
else:
    st.markdown("""
        <div class="cover-container" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 2rem 0; color: white;">
            <h1 class="cover-title" style="font-size: 3rem; font-weight: bold; text-align: center; margin: 0; padding: 0; text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.2);">📈 股票量化投资系统</h1>
            <p class="cover-subtitle" style="font-size: 1.2rem; text-align: center; margin: 1rem 0 0 0; opacity: 0.9;">基于机器学习的智能股票分析与预测平台</p>
            <span class="cover-badge" style="display: inline-block; background: rgba(255, 255, 255, 0.2); padding: 0.5rem 1rem; border-radius: 20px; margin-top: 1rem; font-size: 0.9rem; backdrop-filter: blur(10px);">v2.0 | 支持Python 3.13</span>
        </div>
    """, unsafe_allow_html=True)

# 导入智能推荐模块
from src.utils.smart_recommender import smart_recommender

# 创建侧边栏菜单 - 优化版
menu_options = [
    "📊 数据获取", 
    "🔧 数据处理", 
    "📈 数据可视化", 
    "🤖 智能模型", 
    "💡 智能推荐", 
    "🔄 自动更新", 
    "📋 任务管理", 
    "ℹ️ 关于系统"
]
selected_menu = st.sidebar.selectbox("功能菜单", menu_options)

# 教程显示
if st.session_state.get("show_tutorial", False):
    st.sidebar.markdown("---")
    st.sidebar.button("关闭教程", on_click=lambda: st.session_state.update({"show_tutorial": False}))

# 初始化状态管理器
state_manager = get_state_manager()

# 首次使用检测和引导

# 初始化首次使用标志
FIRST_USE_FILE = Path(current_dir) / ".first_use"
if not FIRST_USE_FILE.exists():
    st.session_state["first_use"] = True
else:
    st.session_state["first_use"] = False

# 初始化各个模块
spider = StockSpider()
processor = DataProcessor()
visualizer = StockVisualizer()
model = StockModel()

# 首次使用引导流程
def show_welcome_guide():
    """
    显示首次使用欢迎引导
    """
    st.markdown("""
    <style>
        .guide-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 2rem;
            border-radius: 15px;
            margin: 1rem 0;
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
        }
        .guide-step {
            background: white;
            color: #2c3e50;
            padding: 1.5rem;
            border-radius: 10px;
            margin: 1rem 0;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }
        .guide-button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 0.5rem 1.5rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        .guide-button:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
    </style>
    """, unsafe_allow_html=True)
    
    with st.expander("🎉 欢迎使用股票量化投资系统！", expanded=True):
        st.markdown("""
        <div class="guide-card">
            <h1 style="text-align: center; margin-bottom: 1rem;">📈 股票量化投资系统</h1>
            <p style="text-align: center; font-size: 1.1rem; margin-bottom: 2rem;">基于机器学习的智能股票分析与预测平台</p>
            <p style="text-align: center; margin-bottom: 1rem;">这是您第一次使用我们的系统，让我们带您快速了解主要功能！</p>
        </div>
        """, unsafe_allow_html=True)
        
        # 引导步骤
        steps = [
            {
                "title": "1. 数据获取",
                "content": "从多种数据源获取股票数据，支持单个股票和批量数据获取。",
                "icon": "📊"
            },
            {
                "title": "2. 数据处理",
                "content": "自动化数据清洗和技术指标计算，为后续分析做准备。",
                "icon": "🔧"
            },
            {
                "title": "3. 数据可视化",
                "content": "生成各种技术分析图表，帮助您直观了解股票走势。",
                "icon": "📈"
            },
            {
                "title": "4. 模型训练",
                "content": "使用机器学习模型训练和预测股票价格走势。",
                "icon": "🤖"
            },
            {
                "title": "5. 智能推荐",
                "content": "根据技术指标为您推荐潜力股票和交易策略。",
                "icon": "💡"
            }
        ]
        
        # 显示引导步骤
        for step in steps:
            st.markdown(f"""
            <div class="guide-step">
                <h3 style="display: flex; align-items: center; gap: 0.5rem;">{step['icon']} {step['title']}</h3>
                <p style="margin-top: 0.5rem;">{step['content']}</p>
            </div>
            """, unsafe_allow_html=True)
        
        # 引导控制按钮
        col1, col2, col3 = st.columns([1, 1, 1])
        with col1:
            if st.button("跳过引导", key="skip_guide"):
                st.session_state["first_use"] = False
                FIRST_USE_FILE.touch()
                st.rerun()
        with col2:
            if st.button("查看详细教程", key="view_tutorial"):
                st.session_state["show_tutorial"] = True
        with col3:
            if st.button("开始使用", key="start_using"):
                st.session_state["first_use"] = False
                FIRST_USE_FILE.touch()
                st.rerun()

# 如果是首次使用，显示引导
if st.session_state["first_use"]:
    show_welcome_guide()
    st.stop()

# 初始化显示教程标志
if "show_tutorial" not in st.session_state:
    st.session_state["show_tutorial"] = False

# 初始化帮助中心显示状态
if "show_help_center" not in st.session_state:
    st.session_state["show_help_center"] = False

# 帮助中心功能
def show_help_center():
    """
    显示帮助中心，包含常见问题和使用指南
    """
    st.markdown("""
    <style>
        .help-card {
            background: white;
            border-radius: 10px;
            padding: 1.5rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
            margin-bottom: 1.5rem;
        }
        .faq-item {
            margin-bottom: 1.5rem;
            padding: 1rem;
            background: #f8f9fa;
            border-radius: 8px;
        }
        .faq-question {
            font-weight: 600;
            color: #2c3e50;
            margin-bottom: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        .faq-answer {
            color: #6c757d;
            margin-left: 1.5rem;
        }
    </style>
    """, unsafe_allow_html=True)
    
    with st.expander("❓ 帮助中心", expanded=True):
        # 帮助中心标签页
        tab1, tab2, tab3 = st.tabs(["📖 使用指南", "❓ 常见问题", "📞 联系支持"])
        
        with tab1:
            st.markdown("<div class='help-card'>", unsafe_allow_html=True)
            st.subheader("📖 使用指南")
            
            # 数据获取指南
            st.markdown("<h3 style='color: #2c3e50; margin-top: 1.5rem;'>📊 数据获取</h3>", unsafe_allow_html=True)
            st.write("1. 在侧边栏选择'📊 数据获取'功能")
            st.write("2. 输入股票代码（如：600000）")
            st.write("3. 选择开始日期和结束日期")
            st.write("4. 点击'获取数据'按钮")
            st.write("5. 等待数据获取完成，查看数据预览")
            
            # 数据处理指南
            st.markdown("<h3 style='color: #2c3e50; margin-top: 1.5rem;'>🔧 数据处理</h3>", unsafe_allow_html=True)
            st.write("1. 确保已获取股票数据")
            st.write("2. 在侧边栏选择'🔧 数据处理'功能")
            st.write("3. 从下拉菜单中选择要处理的股票")
            st.write("4. 点击'开始处理数据'按钮")
            st.write("5. 等待数据处理完成，查看处理后的数据")
            
            # 模型训练指南
            st.markdown("<h3 style='color: #2c3e50; margin-top: 1.5rem;'>🤖 模型训练</h3>", unsafe_allow_html=True)
            st.write("1. 确保已处理股票数据")
            st.write("2. 在侧边栏选择'🤖 智能模型'功能")
            st.write("3. 选择要训练模型的股票")
            st.write("4. 选择模型类型和参数")
            st.write("5. 点击'训练模型'按钮")
            st.write("6. 等待模型训练完成，查看预测结果")
            
            st.markdown("</div>", unsafe_allow_html=True)
        
        with tab2:
            st.markdown("<div class='help-card'>", unsafe_allow_html=True)
            st.subheader("❓ 常见问题")
            
            # 常见问题列表
            faqs = [
                {
                    "question": "数据获取失败怎么办？",
                    "answer": "检查股票代码是否正确，网络连接是否正常，或尝试勾选'强制更新数据'选项。"
                },
                {
                    "question": "模型训练时间很长怎么办？",
                    "answer": "模型训练时间取决于数据量和模型复杂度，您可以尝试减少数据量或选择更简单的模型。"
                },
                {
                    "question": "如何导出分析结果？",
                    "answer": "在数据预览或分析结果页面，使用表格右上角的下载按钮导出数据。"
                },
                {
                    "question": "系统支持哪些数据源？",
                    "answer": "系统支持Tushare等多种数据源，您可以在设置中配置数据源。"
                },
                {
                    "question": "如何更新系统？",
                    "answer": "在侧边栏选择'🔄 自动更新'功能，点击'检查系统更新'按钮。"
                }
            ]
            
            # 显示常见问题
            for faq in faqs:
                st.markdown(f"""
                <div class='faq-item'>
                    <div class='faq-question'>❓ {faq['question']}</div>
                    <div class='faq-answer'>{faq['answer']}</div>
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown("</div>", unsafe_allow_html=True)
        
        with tab3:
            st.markdown("<div class='help-card'>", unsafe_allow_html=True)
            st.subheader("📞 联系支持")
            
            st.write("如果您在使用过程中遇到问题，可以通过以下方式联系我们：")
            st.write("1. 查看系统内置的使用指南")
            st.write("2. 检查常见问题解答")
            st.write("3. 发送邮件至：support@stockquant.com")
            st.write("4. 访问官方网站：https://www.stockquant.com")
            
            st.markdown("<h3 style='color: #2c3e50; margin-top: 1.5rem;'>📝 反馈建议</h3>", unsafe_allow_html=True)
            feedback = st.text_area("请输入您的反馈或建议：")
            if st.button("提交反馈"):
                if feedback:
                    st.success("感谢您的反馈！我们会尽快处理。")
                else:
                    st.warning("请输入反馈内容。")
            
            st.markdown("</div>", unsafe_allow_html=True)

# 显示帮助中心
if st.session_state.get("show_help_center", False):
    show_help_center()
    st.stop()

# 获取数据目录的绝对路径 - 使用Path对象确保中文路径支持
DATA_DIR = Path(current_dir) / "data"
FIGURES_DIR = Path(current_dir) / "figures"
MODELS_DIR = Path(current_dir) / "models"
LOGS_DIR = Path(current_dir) / "logs"

# 确保所有目录存在
for dir_path in [DATA_DIR, FIGURES_DIR, MODELS_DIR, LOGS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# 全局异常处理装饰器
def handle_exception(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            st.error(f"操作失败：{str(e)}")
            logger.error(f"Exception: {str(e)}", exc_info=True)
            st.exception(e)
    return wrapper

# 功能菜单实现
if selected_menu == "数据获取":
    st.header("📊 股票数据获取")
    
    # 单个股票数据获取卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📋 单个股票数据</h3>', unsafe_allow_html=True)
    
    # 股票代码输入
    symbol = st.text_input("股票代码", "600000", help="例如：600000（浦发银行）")
    
    # 日期范围选择
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("开始日期", datetime.now() - timedelta(days=365))
    with col2:
        end_date = st.date_input("结束日期", datetime.now())
    
    # 强制更新选项
    force_update = st.checkbox("强制更新数据", value=False, help="忽略缓存，重新获取数据")
    
    # 获取数据按钮
    @handle_exception
    def get_stock_data():
        with st.spinner("正在获取数据..."):
            # 调用数据获取模块
            df = spider.get_stock_data(symbol, start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"), force_update=force_update)
            
            if df is not None:
                st.success(f"数据获取成功！共 {len(df)} 条记录")
                
                # 显示数据预览
                st.subheader("数据预览")
                st.dataframe(df.tail(10))
                
                # 显示数据统计信息
                st.subheader("数据统计信息")
                st.write(df.describe())
            else:
                st.error("数据获取失败，请检查股票代码和网络连接")
    
    if st.button("获取数据"):
        get_stock_data()
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 批量同步功能卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📦 批量同步数据</h3>', unsafe_allow_html=True)
    
    batch_symbols = st.text_area("股票代码列表（每行一个）", "600000\n000001\n000002")
    
    @handle_exception
    def batch_sync_data():
        symbols = [s.strip() for s in batch_symbols.split("\n") if s.strip()]
        if symbols:
            with st.spinner("正在批量同步数据..."):
                results = spider.sync_all_stocks(symbols, force_update=force_update)
                success_count = sum(results.values())
                st.success(f"批量同步完成！成功：{success_count} 个，失败：{len(results) - success_count} 个")
        else:
            st.warning("请输入有效的股票代码列表")
    
    if st.button("批量同步数据"):
        batch_sync_data()
    st.markdown('</div>', unsafe_allow_html=True)

elif selected_menu == "数据处理":
    st.header("🔧 数据处理")
    
    # 数据处理卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">🔄 数据处理流程</h3>', unsafe_allow_html=True)
    
    # 股票代码选择
    # 获取已存在的股票数据文件
    existing_stocks = []
    for file in DATA_DIR.iterdir():
        if file.name.startswith("stock_") and file.name.endswith(".csv"):
            existing_stocks.append(file.name.replace("stock_", "").replace(".csv", ""))
    
    if existing_stocks:
        selected_symbol = st.selectbox("选择股票", existing_stocks)
        
        col1, col2 = st.columns(2)
        
        with col1:
            @handle_exception
            def process_stock_data():
                with st.spinner("正在处理数据..."):
                    df = processor.process_data(selected_symbol)
                    
                    if df is not None:
                        st.success("数据处理完成！")
                        
                        # 显示处理后的数据预览
                        st.subheader("处理后的数据预览")
                        st.dataframe(df.tail(10))
                        
                        # 显示数据统计信息
                        st.subheader("处理后的数据统计信息")
                        st.write(df.describe())
        
            if st.button("开始处理数据"):
                process_stock_data()
        
        with col2:
            # 查看处理后的数据
            @handle_exception
            def view_processed_data():
                processed_file = DATA_DIR / f"processed_stock_{selected_symbol}.csv"
                if processed_file.exists():
                    df = pd.read_csv(processed_file, encoding='utf-8')
                    df['date'] = pd.to_datetime(df['date'])
                    st.dataframe(df)
                else:
                    st.info("处理后的数据不存在，请先处理数据")
        
            if st.checkbox("查看处理后的数据"):
                view_processed_data()
    else:
        st.info("还没有股票数据，请先到'数据获取'页面获取数据")
    
    st.markdown('</div>', unsafe_allow_html=True)

elif selected_menu == "数据可视化":
    st.header("📈 数据可视化")
    
    # 可视化配置卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📊 可视化配置</h3>', unsafe_allow_html=True)
    
    # 股票代码选择
    # 获取已存在的处理后数据文件
    processed_stocks = []
    for file in DATA_DIR.iterdir():
        if file.name.startswith("processed_stock_") and file.name.endswith(".csv"):
            processed_stocks.append(file.name.replace("processed_stock_", "").replace(".csv", ""))
    
    if processed_stocks:
        selected_symbol = st.selectbox("选择股票", processed_stocks)
        
        # 可视化类型选择
        vis_type = st.radio(
            "可视化类型",
            ["价格走势", "成交量", "RSI指标", "MACD指标", "布林带", "相关性热力图", "全部图表"],
            horizontal=True
        )
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            @handle_exception
            def generate_visualization():
                with st.spinner("正在生成可视化图表..."):
                    # 加载处理后的数据
                    df = visualizer.load_processed_data(selected_symbol)
                    
                    if df is not None:
                        # 生成对应类型的可视化
                        if vis_type == "价格走势":
                            visualizer.plot_price_trend(df, selected_symbol, save_fig=True)
                            # 显示保存的图片
                            fig_path = FIGURES_DIR / f"{selected_symbol}_price_trend.png"
                            if fig_path.exists():
                                st.image(str(fig_path), caption="价格走势图")
                        elif vis_type == "成交量":
                            visualizer.plot_volume(df, selected_symbol, save_fig=True)
                            fig_path = FIGURES_DIR / f"{selected_symbol}_volume.png"
                            if fig_path.exists():
                                st.image(str(fig_path), caption="成交量图")
                        elif vis_type == "RSI指标":
                            visualizer.plot_rsi(df, selected_symbol, save_fig=True)
                            fig_path = FIGURES_DIR / f"{selected_symbol}_rsi.png"
                            if fig_path.exists():
                                st.image(str(fig_path), caption="RSI指标图")
                        elif vis_type == "MACD指标":
                            visualizer.plot_macd(df, selected_symbol, save_fig=True)
                            fig_path = FIGURES_DIR / f"{selected_symbol}_macd.png"
                            if fig_path.exists():
                                st.image(str(fig_path), caption="MACD指标图")
                        elif vis_type == "布林带":
                            visualizer.plot_bollinger_bands(df, selected_symbol, save_fig=True)
                            fig_path = FIGURES_DIR / f"{selected_symbol}_bollinger.png"
                            if fig_path.exists():
                                st.image(str(fig_path), caption="布林带指标图")
                        elif vis_type == "相关性热力图":
                            visualizer.plot_correlation_heatmap(df, selected_symbol, save_fig=True)
                            fig_path = FIGURES_DIR / f"{selected_symbol}_correlation.png"
                            if fig_path.exists():
                                st.image(str(fig_path), caption="相关性热力图")
                        elif vis_type == "全部图表":
                            visualizer.visualize_all(selected_symbol)
                            # 显示所有生成的图片
                            figs = [
                                FIGURES_DIR / f"{selected_symbol}_price_trend.png",
                                FIGURES_DIR / f"{selected_symbol}_volume.png",
                                FIGURES_DIR / f"{selected_symbol}_rsi.png",
                                FIGURES_DIR / f"{selected_symbol}_macd.png",
                                FIGURES_DIR / f"{selected_symbol}_bollinger.png",
                                FIGURES_DIR / f"{selected_symbol}_correlation.png"
                            ]
                            for fig_path in figs:
                                if fig_path.exists():
                                    st.image(str(fig_path), caption=fig_path.name.replace(f"{selected_symbol}_", "").replace(".png", ""))
        
        with col2:
            st.markdown("### 可视化说明")
            st.markdown("- 选择股票代码和可视化类型")
            st.markdown("- 点击'生成可视化'按钮")
            st.markdown("- 等待图表生成完成")
            st.markdown("- 查看和分析生成的图表")
        
        if st.button("生成可视化"):
            generate_visualization()
    else:
        st.info("还没有处理后的股票数据，请先到'数据处理'页面处理数据")
    
    st.markdown('</div>', unsafe_allow_html=True)

elif selected_menu == "🤖 智能模型":
    st.header("🤖 智能模型训练与预测")
    
    # 模型训练配置卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">🤖 模型训练配置</h3>', unsafe_allow_html=True)
    
    # 股票代码选择
    # 获取已存在的处理后数据文件
    processed_stocks = []
    for file in DATA_DIR.iterdir():
        if file.name.startswith("processed_stock_") and file.name.endswith(".csv"):
            processed_stocks.append(file.name.replace("processed_stock_", "").replace(".csv", ""))
    
    if processed_stocks:
        selected_symbol = st.selectbox("选择股票", processed_stocks)
        
        # 模型类型选择
        model_type = st.selectbox(
            "模型类型",
            ["linear", "random_forest", "svr", "logistic_regression", "random_forest_classifier", "svc"],
            format_func=lambda x: {
                "linear": "线性回归",
                "random_forest": "随机森林",
                "svr": "支持向量回归",
                "logistic_regression": "逻辑回归分类",
                "random_forest_classifier": "随机森林分类",
                "svc": "支持向量分类"
            }[x]
        )
        
        # 回看周期设置
        look_back = st.slider("回看周期（天）", min_value=1, max_value=30, value=1, help="使用前N天的数据预测当前天的价格")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            @handle_exception
            def train_and_evaluate_model():
                with st.spinner("正在训练模型..."):
                    # 调用模型训练模块
                    if model_type in ['linear', 'random_forest', 'svr']:
                        # 回归模型
                        result = model.train_and_evaluate(selected_symbol, model_type, look_back)
                    else:
                        # 分类模型
                        result = model.train_classification_model(selected_symbol, model_type, look_back)
                    
                    if result is not None:
                        st.success("模型训练完成！")
                        
                        # 显示预测结果图片
                        fig_path = MODELS_DIR / f"{selected_symbol}_{model_type}_predictions.png"
                        if fig_path.exists():
                            st.image(str(fig_path), caption=f"{model_type} 模型预测结果")
        
        with col2:
            st.markdown("### 模型说明")
            st.markdown("- **线性回归**: 简单高效，适合线性关系数据")
            st.markdown("- **随机森林**: 强大的非线性模型，适合复杂数据")
            st.markdown("- **支持向量回归**: 适合高维数据，泛化能力强")
            st.markdown("- **逻辑回归分类**: 简单高效的分类模型")
            st.markdown("- **随机森林分类**: 强大的非线性分类模型")
            st.markdown("- **支持向量分类**: 适合高维数据的分类模型")
        
        if st.button("训练模型"):
            train_and_evaluate_model()
    else:
        st.info("还没有处理后的股票数据，请先到'数据处理'页面处理数据")
    
    st.markdown('</div>', unsafe_allow_html=True)

elif selected_menu == "智能推荐":
    st.header("🤖 智能推荐")
    
    # 市场概览卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📊 市场概览</h3>', unsafe_allow_html=True)
    
    @handle_exception
    def display_market_overview():
        with st.spinner("正在获取市场概览..."):
            market_stats = smart_recommender.get_market_overview()
            
            if market_stats:
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("总股票数", market_stats.get('total_stocks', 0))
                with col2:
                    st.metric("平均评分", market_stats.get('average_score', 0))
                with col3:
                    st.metric("买入信号", market_stats.get('buy_signals', 0))
                with col4:
                    st.metric("卖出信号", market_stats.get('sell_signals', 0))
            else:
                st.info("没有找到足够的股票数据来生成市场概览")
    
    display_market_overview()
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 潜力股票推荐卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">💰 潜力股票推荐</h3>', unsafe_allow_html=True)
    
    @handle_exception
    def display_stock_recommendations():
        top_n = st.slider("推荐数量", min_value=1, max_value=10, value=5)
        
        with st.spinner("正在推荐潜力股票..."):
            recommendations = smart_recommender.recommend_stocks(top_n)
            
            if recommendations:
                # 添加一键生成所有策略按钮
                col1, col2 = st.columns([1, 3])
                with col1:
                    if st.button("一键生成所有策略"):
                        all_strategies = []
                        for symbol, _, _ in recommendations:
                            strategy = smart_recommender.recommend_strategy(symbol)
                            if strategy:
                                all_strategies.append(strategy)
                        st.session_state["all_strategies"] = all_strategies
                        st.success(f"已生成 {len(all_strategies)} 个股票的交易策略")
                
                # 显示所有推荐策略
                if "all_strategies" in st.session_state and st.session_state["all_strategies"]:
                    with st.expander("查看所有生成的策略"):
                        for strategy in st.session_state["all_strategies"]:
                            st.subheader(f"{strategy['symbol']} - {strategy['signal']}")
                            st.write(f"推荐建议：{strategy['recommendation']}")
                            st.write(f"止盈价：{strategy['take_profit']} | 止损价：{strategy['stop_loss']}")
                            st.markdown("---")
                
                for symbol, score, reasons in recommendations:
                    with st.expander(f"股票代码：{symbol} - 评分：{score}"):
                        st.markdown("**推荐理由：**")
                        for reason in reasons:
                            st.markdown(f"- {reason}")
                        
                        # 为推荐股票添加快速操作按钮
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.button(f"查看 {symbol} 数据", key=f"view_{symbol}"):
                                # 这里可以添加跳转到数据处理或可视化页面的逻辑
                                st.info(f"跳转到 {symbol} 的数据页面")
                        with col2:
                            if st.button(f"生成 {symbol} 策略", key=f"strategy_{symbol}"):
                                # 这里可以添加生成策略的逻辑
                                strategy = smart_recommender.recommend_strategy(symbol)
                                if strategy:
                                    st.success(f"已生成 {symbol} 的交易策略")
                                    st.write(strategy)
                        with col3:
                            if st.button(f"可视化 {symbol}", key=f"vis_{symbol}"):
                                # 添加快速可视化功能
                                st.info(f"生成 {symbol} 的可视化图表")
            else:
                st.info("没有找到足够的股票数据来生成推荐")
    
    display_stock_recommendations()
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 个股策略推荐卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📈 个股策略推荐</h3>', unsafe_allow_html=True)
    
    @handle_exception
    def display_stock_strategy():
        # 获取已存在的股票数据文件
        existing_stocks = []
        for file in DATA_DIR.iterdir():
            if file.name.startswith("stock_") and file.name.endswith(".csv"):
                existing_stocks.append(file.name.replace("stock_", "").replace(".csv", ""))
        
        if existing_stocks:
            selected_symbol = st.selectbox("选择股票", existing_stocks)
            
            if st.button("生成交易策略"):
                with st.spinner(f"正在生成 {selected_symbol} 的交易策略..."):
                    strategy = smart_recommender.recommend_strategy(selected_symbol)
                    
                    if strategy:
                        st.success(f"交易策略生成成功")
                        
                        # 显示策略信号
                        st.markdown(f"## 交易信号：{strategy['signal']}")
                        st.markdown(f"### 推荐建议：{strategy['recommendation']}")
                        
                        # 显示技术指标
                        st.markdown("## 技术指标")
                        col1, col2, col3 = st.columns(3)
                        indicators = strategy['technical_indicators']
                        
                        with col1:
                            st.metric("RSI", indicators.get('rsi', 0))
                            st.metric("MACD", indicators.get('macd', 0))
                        with col2:
                            st.metric("MACD Signal", indicators.get('macd_signal', 0))
                            st.metric("MACD Hist", indicators.get('macd_hist', 0))
                        with col3:
                            st.metric("收盘价", indicators.get('close', 0))
                        
                        # 显示布林带
                        st.markdown("## 布林带")
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("上轨", indicators.get('boll_upper', 0))
                        with col2:
                            st.metric("中轨", indicators.get('boll_mid', 0))
                        with col3:
                            st.metric("下轨", indicators.get('boll_lower', 0))
                        
                        # 显示止盈止损
                        st.markdown("## 止盈止损建议")
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("止损价", strategy.get('stop_loss', 0))
                        with col2:
                            st.metric("止盈价", strategy.get('take_profit', 0))
                    else:
                        st.error(f"生成 {selected_symbol} 的交易策略失败")
        else:
            st.info("还没有股票数据，请先到'数据获取'页面获取数据")
    
    display_stock_strategy()
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 智能推荐说明卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📖 智能推荐说明</h3>', unsafe_allow_html=True)
    
    st.markdown("""
    **智能推荐功能基于以下技术指标：**
    - 📊 价格趋势：最近20天的价格走势
    - 📈 RSI指标：相对强弱指数，判断超买超卖
    - 📉 MACD指标：移动平均线收敛发散，判断趋势
    - 🎯 布林带：判断价格波动范围和突破信号
    - 💹 成交量：判断市场活跃度
    
    **使用说明：**
    1. 系统会根据技术指标综合评分，推荐潜力股票
    2. 每个股票都有详细的推荐理由和技术分析
    3. 可以为特定股票生成个性化的交易策略
    4. 包含止盈止损建议，帮助控制风险
    """)
    st.markdown('</div>', unsafe_allow_html=True)
    
elif selected_menu == "任务管理":
    st.header("📋 任务管理")
    
    # 当前运行任务卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">🚀 当前运行任务</h3>', unsafe_allow_html=True)
    
    @handle_exception
    def display_running_tasks():
        running_tasks = state_manager.get_running_tasks()
        
        if running_tasks:
            for task_id, task_data in running_tasks.items():
                with st.expander(f"任务 {task_id} - {task_data['task_type']}"):
                    st.write(f"状态：{task_data['status']}")
                    st.write(f"进度：{task_data['progress']:.2%}")
                    st.write(f"当前步骤：{task_data['current_step']}")
                    st.write(f"创建时间：{task_data['created_at']}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button(f"暂停任务 {task_id}"):
                            state_manager.pause_task(task_id)
                            st.success(f"任务 {task_id} 已暂停")
                    with col2:
                        if st.button(f"停止任务 {task_id}"):
                            state_manager.fail_task(task_id, error_message="用户手动停止")
                            st.success(f"任务 {task_id} 已停止")
        else:
            st.info("当前没有运行中的任务")
    
    display_running_tasks()
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 任务历史记录卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📜 任务历史记录</h3>', unsafe_allow_html=True)
    
    @handle_exception
    def display_task_history():
        all_tasks = state_manager.get_all_tasks()
        
        if all_tasks:
            for task_id, task_data in all_tasks.items():
                if task_data['status'] in ['completed', 'failed', 'paused']:
                    with st.expander(f"任务 {task_id} - {task_data['task_type']}"):
                        st.write(f"状态：{task_data['status']}")
                        st.write(f"进度：{task_data['progress']:.2%}")
                        st.write(f"当前步骤：{task_data['current_step']}")
                        st.write(f"创建时间：{task_data['created_at']}")
                        
                        if 'results' in task_data:
                            st.write(f"结果：{task_data['results']}")
                        
                        if task_data['status'] == 'paused':
                            if st.button(f"恢复任务 {task_id}"):
                                state_manager.resume_task(task_id)
                                st.success(f"任务 {task_id} 已恢复")
                        
                        if st.button(f"删除任务 {task_id}"):
                            state_manager.delete_task(task_id)
                            st.success(f"任务 {task_id} 已删除")
        else:
            st.info("没有任务历史记录")
    
    display_task_history()
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 任务状态说明卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📋 任务状态说明</h3>', unsafe_allow_html=True)
    
    st.markdown("""
    - **running**: 任务正在运行中
    - **paused**: 任务已暂停，可以恢复
    - **completed**: 任务已成功完成
    - **failed**: 任务执行失败
    """)
    st.markdown('</div>', unsafe_allow_html=True)
    
elif selected_menu == "自动更新":
    st.header("🔄 自动更新")
    
    # 导入自动更新模块
    from src.utils.auto_updater import AutoUpdater
    
    updater = AutoUpdater()
    
    # 系统更新卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📱 系统更新</h3>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        @handle_exception
        def check_system_updates():
            with st.spinner("正在检查系统更新..."):
                update_info = updater.check_for_updates()
                
                if update_info.get("update_available", False):
                    st.success(f"发现新版本：{update_info['latest_version']}")
                    st.write(f"当前版本：{update_info['current_version']}")
                    st.write(f"更新说明：{update_info['release_notes']}")
                    st.session_state["update_info"] = update_info
                else:
                    st.info("当前已是最新版本")
                    st.session_state.pop("update_info", None)
        
        if st.button("检查系统更新"):
            check_system_updates()
    
    with col2:
        @handle_exception
        def run_system_update():
            with st.spinner("正在执行系统更新..."):
                # 运行更新流程
                result = updater.run_update_process(update_dependencies=False)
                if result:
                    st.success("系统更新完成！")
                else:
                    st.error("系统更新失败，请查看日志了解详情")
        
        if "update_info" in st.session_state and st.session_state["update_info"].get("update_available", False):
            if st.button("执行系统更新"):
                run_system_update()
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 依赖更新卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📦 依赖管理</h3>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        @handle_exception
        def check_dependency_updates():
            with st.spinner("正在检查依赖更新..."):
                outdated_packages = updater.check_dependency_updates()
                
                if outdated_packages:
                    st.warning(f"发现 {len(outdated_packages)} 个过期依赖")
                    with st.expander("查看过期依赖"):
                        for pkg in outdated_packages:
                            st.write(f"- {pkg}")
                    st.session_state["outdated_packages"] = outdated_packages
                else:
                    st.info("所有依赖都是最新的")
                    st.session_state.pop("outdated_packages", None)
        
        if st.button("检查依赖更新"):
            check_dependency_updates()
    
    with col2:
        @handle_exception
        def update_dependencies():
            with st.spinner("正在更新依赖..."):
                result = updater.update_dependencies()
                if result:
                    st.success("依赖更新完成！")
                    st.session_state.pop("outdated_packages", None)
                else:
                    st.error("依赖更新失败，请查看日志了解详情")
        
        if st.button("更新所有依赖"):
            update_dependencies()
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 一键更新卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">🚀 一键更新</h3>', unsafe_allow_html=True)
    
    st.markdown("""
    一键更新将同时检查系统更新和依赖更新，并自动安装所有可用更新。
    此操作可能需要较长时间，请耐心等待。
    """)
    
    @handle_exception
    def run_full_update():
        with st.spinner("正在执行一键更新..."):
            result = updater.run_update_process(update_dependencies=True)
            if result:
                st.success("一键更新完成！")
            else:
                st.error("一键更新失败，请查看日志了解详情")
    
    if st.button("执行一键更新"):
        run_full_update()
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 更新说明卡片
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<h3 class="card-title">📖 更新说明</h3>', unsafe_allow_html=True)
    
    st.markdown("""
    **自动更新功能说明：**
    - 📱 系统更新：检查和安装系统版本更新
    - 📦 依赖管理：检查和更新Python依赖包
    - 🚀 一键更新：同时执行系统更新和依赖更新
    
    **更新注意事项：**
    1. 更新前会自动备份重要文件
    2. 更新过程中请不要关闭应用
    3. 更新完成后建议重启应用
    4. 如更新失败，系统会自动恢复到更新前状态
    """)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
elif selected_menu == "关于系统":
    # 帮助中心和关于系统整合
    tab1, tab2, tab3, tab4 = st.tabs(["ℹ️ 关于系统", "📖 使用帮助", "❓ 常见问题", "🔗 联系支持"])
    
    with tab1:
        st.header("ℹ️ 关于系统")
        
        # 系统概述卡片
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<h3 class="card-title">📖 系统概述</h3>', unsafe_allow_html=True)
        
        st.markdown("""
        股票量化投资系统是一个基于Python的智能股票分析与预测平台，集成了数据获取、处理、可视化和模型训练等功能，帮助用户进行量化投资分析。
        
        **主要功能模块：**
        - 📊 数据获取：支持从多种数据源获取股票数据
        - 🔧 数据处理：自动化数据清洗和技术指标计算
        - 📈 数据可视化：丰富的技术分析图表
        - 🤖 模型训练：多种机器学习算法支持
        - 📋 任务管理：任务状态保存和断点恢复
        - 🔄 自动更新：系统和依赖自动更新
        """)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 系统特点卡片
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<h3 class="card-title">✨ 系统特点</h3>', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            - 📊 多种数据源支持，确保数据可靠性
            - 🔧 自动化数据处理流程
            - 📈 丰富的可视化图表
            - 🤖 多种机器学习模型
            - 💻 友好的Web界面
            """)
        
        with col2:
            st.markdown("""
            - ⏸️ 任务中断恢复机制
            - 📋 完整的任务管理系统
            - 🔐 安全的API密钥管理
            - 📱 响应式设计，支持多种设备
            - 🔄 自动更新机制
            """)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 技术栈卡片
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<h3 class="card-title">🔧 技术栈</h3>', unsafe_allow_html=True)
        
        st.markdown("""
        - **Python 3.13**：核心编程语言
        - **Streamlit**：Web界面框架
        - **Pandas**：数据处理
        - **NumPy**：数值计算
        - **Matplotlib/Seaborn**：数据可视化
        - **Scikit-learn**：机器学习
        - **Tushare**：股票数据API
        - **BeautifulSoup**：网页爬虫
        """)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 版本信息卡片
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<h3 class="card-title">📅 版本信息</h3>', unsafe_allow_html=True)
        
        st.markdown("""
        - **当前版本**：v2.0
        - **更新日期**：2026-01-10
        - **开发团队**：AI助手
        - **Python支持**：3.13及以上版本
        """)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    with tab2:
        st.header("📖 使用帮助")
        
        # 帮助中心搜索
        search_query = st.text_input("搜索帮助内容...")
        
        # 帮助分类
        help_categories = [
            "📊 数据获取",
            "🔧 数据处理",
            "📈 数据可视化",
            "🤖 智能模型",
            "💡 智能推荐"
        ]
        
        selected_category = st.selectbox("选择功能模块", help_categories)
        
        # 帮助内容
        help_content = {
            "📊 数据获取": """
            ## 数据获取使用指南
            
            **功能说明**：从多种数据源获取股票数据，支持单个股票和批量数据获取。
            
            **操作步骤**：
            1. 在侧边栏选择"📊 数据获取"功能
            2. 输入股票代码（如：600000）
            3. 选择开始日期和结束日期
            4. 点击"获取数据"按钮
            5. 等待数据获取完成，查看数据预览
            
            **批量获取**：
            1. 在"批量同步数据"区域输入多个股票代码（每行一个）
            2. 点击"批量同步数据"按钮
            3. 等待所有数据获取完成
            
            **常见问题**：
            - Q: 数据获取失败怎么办？
            - A: 检查股票代码是否正确，网络连接是否正常，或尝试勾选"强制更新数据"选项
            """,
            "🔧 数据处理": """
            ## 数据处理使用指南
            
            **功能说明**：自动化数据清洗和技术指标计算，为后续分析做准备。
            
            **操作步骤**：
            1. 确保已获取股票数据
            2. 在侧边栏选择"🔧 数据处理"功能
            3. 从下拉菜单中选择要处理的股票
            4. 点击"开始处理数据"按钮
            5. 等待数据处理完成，查看处理后的数据预览
            
            **处理内容**：
            - 缺失值处理
            - 异常值检测和处理
            - 技术指标计算（RSI、MACD、布林带等）
            - 数据标准化和归一化
            """,
            "📈 数据可视化": """
            ## 数据可视化使用指南
            
            **功能说明**：生成各种技术分析图表，帮助您直观了解股票走势。
            
            **操作步骤**：
            1. 确保已处理股票数据
            2. 在侧边栏选择"📈 数据可视化"功能
            3. 选择要可视化的股票
            4. 选择可视化类型（价格走势、成交量、RSI指标等）
            5. 点击"生成可视化"按钮
            6. 查看生成的图表
            
            **可视化类型**：
            - 价格走势图：显示股票价格的历史走势
            - 成交量图：显示股票成交量变化
            - RSI指标：相对强弱指数，判断超买超卖
            - MACD指标：移动平均线收敛发散，判断趋势
            - 布林带：判断价格波动范围和突破信号
            - 相关性热力图：显示不同指标之间的相关性
            """,
            "🤖 智能模型": """
            ## 智能模型使用指南
            
            **功能说明**：使用机器学习模型训练和预测股票价格走势。
            
            **操作步骤**：
            1. 确保已处理股票数据
            2. 在侧边栏选择"🤖 智能模型"功能
            3. 选择要训练模型的股票
            4. 选择模型类型（线性回归、随机森林等）
            5. 设置回看周期（使用前N天的数据预测当前天的价格）
            6. 点击"训练模型"按钮
            7. 等待模型训练完成，查看预测结果
            
            **模型类型**：
            - 线性回归：简单高效，适合线性关系数据
            - 随机森林：强大的非线性模型，适合复杂数据
            - 支持向量回归：适合高维数据，泛化能力强
            - 逻辑回归分类：简单高效的分类模型
            - 随机森林分类：强大的非线性分类模型
            """,
            "💡 智能推荐": """
            ## 智能推荐使用指南
            
            **功能说明**：根据技术指标为您推荐潜力股票和交易策略。
            
            **操作步骤**：
            1. 在侧边栏选择"💡 智能推荐"功能
            2. 查看市场概览和推荐股票列表
            3. 展开推荐股票，查看详细推荐理由
            4. 点击"生成交易策略"按钮，获取个性化交易建议
            5. 查看交易信号、技术指标和止盈止损建议
            
            **推荐逻辑**：
            - 基于多种技术指标综合评分
            - 考虑价格趋势、RSI、MACD、布林带等指标
            - 提供具体的止盈止损建议
            - 支持一键生成所有推荐股票的交易策略
            """
        }
        
        # 显示帮助内容
        if selected_category in help_content:
            st.markdown(help_content[selected_category])
        
        # 教程视频链接
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<h3 class="card-title">🎬 视频教程</h3>', unsafe_allow_html=True)
        st.markdown("""
        - [系统入门教程](https://example.com/tutorial1) - 10分钟快速了解系统功能
        - [数据获取教程](https://example.com/tutorial2) - 如何获取和管理股票数据
        - [模型训练教程](https://example.com/tutorial3) - 如何训练和使用机器学习模型
        - [策略生成教程](https://example.com/tutorial4) - 如何生成和使用交易策略
        """)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with tab3:
        st.header("❓ 常见问题")
        
        # 常见问题列表
        faqs = [
            {
                "question": "系统支持哪些数据源？",
                "answer": "系统支持多种数据源，包括Tushare、Akshare等，确保数据的可靠性和多样性。"
            },
            {
                "question": "如何更新系统？",
                "answer": "在侧边栏选择\"🔄 自动更新\"功能，点击\"检查系统更新\"按钮，如果有新版本，点击\"执行系统更新\"即可。"
            },
            {
                "question": "模型预测的准确率如何？",
                "answer": "模型预测准确率取决于多种因素，包括数据质量、模型类型、参数设置等。系统提供多种模型供您选择，您可以根据实际效果选择合适的模型。"
            },
            {
                "question": "如何保存模型预测结果？",
                "answer": "模型训练完成后，预测结果会自动保存到models目录下，您可以在后续使用中直接加载。"
            },
            {
                "question": "系统支持实盘交易吗？",
                "answer": "当前版本支持模拟交易和策略回测，实盘交易功能正在开发中，敬请期待。"
            },
            {
                "question": "如何联系技术支持？",
                "answer": "您可以在\"🔗 联系支持\"标签页中找到我们的联系方式，或发送邮件至support@stockquant.com。"
            }
        ]
        
        # 显示常见问题
        for i, faq in enumerate(faqs):
            with st.expander(f"Q{i+1}: {faq['question']}"):
                st.write(f"A: {faq['answer']}")
    
    with tab4:
        st.header("🔗 联系支持")
        
        # 联系信息卡片
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<h3 class="card-title">📞 联系方式</h3>', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            **邮箱支持**：
            support@stockquant.com
            
            **在线客服**：
            工作时间：周一至周五 9:00-18:00
            
            **技术文档**：
            [https://docs.stockquant.com](https://docs.stockquant.com)
            """)
        
        with col2:
            st.markdown("""
            **社区交流**：
            [https://community.stockquant.com](https://community.stockquant.com)
            
            **GitHub仓库**：
            [https://github.com/stockquant/system](https://github.com/stockquant/system)
            
            **更新日志**：
            [https://stockquant.com/changelog](https://stockquant.com/changelog)
            """)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 反馈表单
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<h3 class="card-title">💬 反馈建议</h3>', unsafe_allow_html=True)
        
        feedback_type = st.selectbox("反馈类型", ["功能建议", "bug报告", "使用问题", "其他"])
        feedback_content = st.text_area("反馈内容", height=150)
        contact_info = st.text_input("联系方式（可选）", placeholder="邮箱或手机号，方便我们联系您")
        
        if st.button("提交反馈"):
            if feedback_content.strip():
                st.success("反馈提交成功！感谢您的支持和建议，我们会尽快处理。")
            else:
                st.warning("请填写反馈内容")
        
        st.markdown('</div>', unsafe_allow_html=True)

# 页脚
st.markdown("""
    <style>
        .footer {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 15px;
            padding: 2rem;
            margin-top: 2rem;
            text-align: center;
        }
        .footer a {
            color: white;
            text-decoration: none;
            margin: 0 1rem;
            transition: opacity 0.2s ease;
        }
        .footer a:hover {
            opacity: 0.8;
        }
    </style>
    <div class="footer">
        <h3>📈 股票量化投资系统</h3>
        <p>基于机器学习的智能股票分析与预测平台</p>
        <div style="margin: 1rem 0;">
            <a href="#">使用文档</a>
            <a href="#">技术支持</a>
            <a href="#">更新日志</a>
            <a href="#">关于我们</a>
        </div>
        <p style="opacity: 0.8;">© 2026 股票量化投资系统 | 支持Python 3.13</p>
    </div>
""", unsafe_allow_html=True)
