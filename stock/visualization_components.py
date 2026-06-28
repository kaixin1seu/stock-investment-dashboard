"""
本脚本用于创建股票数据可视化组件
生成原因：为平台添加专业的股票数据图表和可视化展示功能
关键信息：支持K线图、技术指标图、交互式图表、响应式设计
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
import logging

# 图表库导入
try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    logging.warning("Plotly未安装，图表功能受限")

try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    logging.warning("Matplotlib未安装，部分图表功能受限")


logger = logging.getLogger(__name__)


def render_stock_price_chart(
    df: pd.DataFrame,
    symbol: str = None,
    show_volume: bool = True,
    show_ma: bool = True,
    ma_periods: list = [5, 10, 20, 60]
):
    """
    渲染股票价格K线图（蜡烛图）
    
    Args:
        df: 股票数据DataFrame
        symbol: 股票代码
        show_volume: 是否显示成交量
        show_ma: 是否显示移动平均线
        ma_periods: 移动平均线周期列表
    """
    if df.empty:
        st.warning("暂无数据可显示")
        return
    
    if not PLOTLY_AVAILABLE:
        st.error("需要安装plotly库才能显示K线图")
        return
    
    # 确保日期列存在且为datetime类型
    if 'date' not in df.columns:
        if df.index.name == 'date' or isinstance(df.index, pd.DatetimeIndex):
            df = df.reset_index()
        else:
            st.error("数据中缺少日期列")
            return
    
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    # 确保必需列存在
    required_cols = ['open', 'high', 'low', 'close']
    for col in required_cols:
        if col not in df.columns:
            st.error(f"数据中缺少{col}列")
            return
    
    # 创建子图
    rows = 2 if show_volume else 1
    row_heights = [0.75] if show_volume else [1.0]
    
    if show_volume:
        row_heights.append(0.25)
    
    fig = make_subplots(
        rows=rows,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=row_heights,
        subplot_titles=(
            [f"股价走势 - {symbol or ''}"] if not show_volume else 
            [f"股价走势 - {symbol or ''}", "成交量"]
        )
    )
    
    # 添加K线图（蜡烛图）
    fig.add_trace(
        go.Candlestick(
            x=df['date'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name='K线',
            increasing_line_color='#10b981',
            decreasing_line_color='#ef4444',
            increasing_fillcolor='rgba(16, 185, 129, 0.7)',
            decreasing_fillcolor='rgba(239, 68, 68, 0.7)'
        ),
        row=1, col=1
    )
    
    # 添加移动平均线
    if show_ma:
        colors = ['#3b82f6', '#8b5cf6', '#f59e0b', '#6b7280']
        for i, period in enumerate(ma_periods):
            ma_col = f'MA{period}'
            if ma_col in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df['date'],
                        y=df[ma_col],
                        mode='lines',
                        name=f'MA{period}',
                        line=dict(color=colors[i % len(colors)], width=1.5),
                        opacity=0.8
                    ),
                    row=1, col=1
                )
    
    # 添加成交量图
    if show_volume and 'volume' in df.columns:
        colors = np.where(
            df['close'] >= df['open'],
            '#10b981',
            '#ef4444'
        )
        
        fig.add_trace(
            go.Bar(
                x=df['date'],
                y=df['volume'],
                name='成交量',
                marker_color=colors,
                opacity=0.6
            ),
            row=2 if show_volume else 1, col=1
        )
    
    # 更新布局
    title = f"{symbol} - 股票价格走势" if symbol else "股票价格走势"
    fig.update_layout(
        title=dict(text=title, x=0.5, xanchor='center'),
        xaxis_rangeslider_visible=True,
        xaxis_rangeslider_thickness=0.05,
        hovermode='x unified',
        template='plotly_dark',
        height=700 if show_volume else 500,
        margin=dict(l=10, r=10, t=80, b=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    fig.update_xaxes(
        title_text="日期",
        gridcolor='rgba(128, 128, 128, 0.3)',
        showgrid=True
    )
    
    fig.update_yaxes(
        title_text="价格",
        gridcolor='rgba(128, 128, 128, 0.3)',
        showgrid=True,
        row=1, col=1
    )
    
    if show_volume:
        fig.update_yaxes(
            title_text="成交量",
            gridcolor='rgba(128, 128, 128, 0.3)',
            showgrid=True,
            row=2, col=1
        )
    
    # 显示图表
    st.plotly_chart(fig, use_container_width=True)


def render_technical_indicators_chart(
    df: pd.DataFrame,
    symbol: str = None,
    indicators: list = None
):
    """
    渲染技术指标图表
    
    Args:
        df: 包含技术指标的DataFrame
        symbol: 股票代码
        indicators: 要显示的指标列表
    """
    if df.empty:
        st.warning("暂无数据可显示")
        return
    
    if not PLOTLY_AVAILABLE:
        st.error("需要安装plotly库才能显示技术指标图表")
        return
    
    # 默认指标
    if indicators is None:
        indicators = ['MA', 'MACD', 'RSI', 'BOLL']
    
    # 确保日期列
    if 'date' not in df.columns:
        if df.index.name == 'date' or isinstance(df.index, pd.DatetimeIndex):
            df = df.reset_index()
        else:
            st.error("数据中缺少日期列")
            return
    
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    # 创建技术指标标签页
    tabs = st.tabs([ind.upper() for ind in indicators])
    
    for tab, indicator in zip(tabs, indicators):
        with tab:
            render_indicator_chart(df, indicator, symbol)


def render_indicator_chart(df: pd.DataFrame, indicator: str, symbol: str = None):
    """渲染单个技术指标图表"""
    
    if indicator == 'MA':
        render_ma_chart(df, symbol)
    elif indicator == 'MACD':
        render_macd_chart(df, symbol)
    elif indicator == 'RSI':
        render_rsi_chart(df, symbol)
    elif indicator == 'BOLL':
        render_boll_chart(df, symbol)
    else:
        st.info(f"{indicator} 指标图表开发中...")


def render_ma_chart(df: pd.DataFrame, symbol: str = None):
    """渲染移动平均线图表"""
    ma_cols = [col for col in df.columns if col.startswith('MA') or col.startswith('EMA')]
    
    if not ma_cols:
        st.warning("数据中缺少移动平均线指标")
        return
    
    fig = go.Figure()
    
    # 添加收盘价
    if 'close' in df.columns:
        fig.add_trace(go.Scatter(
            x=df['date'],
            y=df['close'],
            mode='lines',
            name='收盘价',
            line=dict(color='white', width=1),
            opacity=0.7
        ))
    
    # 添加移动平均线
    colors = ['#3b82f6', '#8b5cf6', '#f59e0b', '#10b981', '#6b7280']
    for i, ma_col in enumerate(ma_cols):
        fig.add_trace(go.Scatter(
            x=df['date'],
            y=df[ma_col],
            mode='lines',
            name=ma_col,
            line=dict(color=colors[i % len(colors)], width=1.5)
        ))
    
    fig.update_layout(
        title=f"{symbol} - 移动平均线" if symbol else "移动平均线",
        xaxis_title="日期",
        yaxis_title="价格",
        template='plotly_dark',
        hovermode='x unified',
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_macd_chart(df: pd.DataFrame, symbol: str = None):
    """渲染MACD指标图表"""
    macd_cols = ['MACD', 'MACD_signal', 'MACD_hist']
    available_cols = [col for col in macd_cols if col in df.columns]
    
    if len(available_cols) < 2:
        st.warning("数据中缺少MACD指标")
        return
    
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.6, 0.4],
        subplot_titles=['MACD', 'MACD Histogram']
    )
    
    # MACD线和信号线
    if 'MACD' in df.columns:
        fig.add_trace(go.Scatter(
            x=df['date'],
            y=df['MACD'],
            mode='lines',
            name='MACD',
            line=dict(color='#3b82f6', width=1.5)
        ), row=1, col=1)
    
    if 'MACD_signal' in df.columns:
        fig.add_trace(go.Scatter(
            x=df['date'],
            y=df['MACD_signal'],
            mode='lines',
            name='Signal',
            line=dict(color='#f59e0b', width=1.5)
        ), row=1, col=1)
    
    # MACD柱状图
    if 'MACD_hist' in df.columns:
        colors = np.where(df['MACD_hist'] >= 0, '#10b981', '#ef4444')
        fig.add_trace(go.Bar(
            x=df['date'],
            y=df['MACD_hist'],
            name='Histogram',
            marker_color=colors,
            opacity=0.7
        ), row=2, col=1)
    
    fig.update_layout(
        title=f"{symbol} - MACD指标" if symbol else "MACD指标",
        template='plotly_dark',
        hovermode='x unified',
        height=500
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_rsi_chart(df: pd.DataFrame, symbol: str = None):
    """渲染RSI指标图表"""
    rsi_col = 'RSI' if 'RSI' in df.columns else 'rsi_14'
    
    if rsi_col not in df.columns:
        st.warning("数据中缺少RSI指标")
        return
    
    fig = go.Figure()
    
    # 添加RSI线
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df[rsi_col],
        mode='lines',
        name='RSI',
        line=dict(color='#8b5cf6', width=2)
    ))
    
    # 添加超买超卖区域
    fig.add_hline(y=70, line_dash="dash", line_color="#ef4444", 
                  annotation_text="超买(70)")
    fig.add_hline(y=30, line_dash="dash", line_color="#10b981", 
                  annotation_text="超卖(30)")
    
    fig.update_layout(
        title=f"{symbol} - RSI指标" if symbol else "RSI指标",
        xaxis_title="日期",
        yaxis_title="RSI",
        yaxis_range=[0, 100],
        template='plotly_dark',
        hovermode='x unified',
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_boll_chart(df: pd.DataFrame, symbol: str = None):
    """渲染布林带指标图表"""
    boll_cols = {
        'middle': ['BOLL_mid', 'bb_middle'],
        'upper': ['BOLL_upper', 'bb_upper'],
        'lower': ['BOLL_lower', 'bb_lower']
    }
    
    # 查找可用的布林带列
    available_boll = {}
    for key, col_names in boll_cols.items():
        for col_name in col_names:
            if col_name in df.columns:
                available_boll[key] = col_name
                break
    
    if 'close' not in df.columns or len(available_boll) < 3:
        st.warning("数据中缺少布林带指标")
        return
    
    fig = go.Figure()
    
    # 添加收盘价
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df['close'],
        mode='lines',
        name='收盘价',
        line=dict(color='white', width=1),
        opacity=0.7
    ))
    
    # 添加布林带
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df[available_boll['upper']],
        mode='lines',
        name='上轨',
        line=dict(color='#f59e0b', width=1),
        fill=None
    ))
    
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df[available_boll['lower']],
        mode='lines',
        name='下轨',
        line=dict(color='#f59e0b', width=1),
        fill='tonexty',
        fillcolor='rgba(245, 158, 11, 0.1)'
    ))
    
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df[available_boll['middle']],
        mode='lines',
        name='中轨',
        line=dict(color='#8b5cf6', width=1.5),
        dash='dash'
    ))
    
    fig.update_layout(
        title=f"{symbol} - 布林带" if symbol else "布林带指标",
        xaxis_title="日期",
        yaxis_title="价格",
        template='plotly_dark',
        hovermode='x unified',
        height=450
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_data_table(df: pd.DataFrame, symbol: str = None, max_rows: int = 100):
    """
    渲染数据表格
    
    Args:
        df: 要显示的DataFrame
        symbol: 股票代码
        max_rows: 最大显示行数
    """
    if df.empty:
        st.warning("暂无数据可显示")
        return
    
    # 确保日期列
    if 'date' not in df.columns:
        if df.index.name == 'date' or isinstance(df.index, pd.DatetimeIndex):
            df = df.reset_index()
        else:
            st.error("数据中缺少日期列")
            return
    
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date', ascending=False)
    
    # 格式化数值列
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    for col in numeric_cols:
        if col != 'volume':
            df[col] = df[col].round(2)
    
    # 显示统计信息
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("数据行数", len(df))
    with col2:
        st.metric("数据列数", len(df.columns))
    with col3:
        if symbol:
            st.metric("股票代码", symbol)
    
    st.divider()
    
    # 显示数据表格
    st.subheader("📋 数据详情")
    
    # 如果数据量很大，只显示部分并提示用户
    if len(df) > max_rows:
        st.info(f"数据量较大，仅显示最近 {max_rows} 条记录。下载完整数据请使用导出功能。")
        display_df = df.head(max_rows)
    else:
        display_df = df
    
    st.dataframe(
        display_df,
        use_container_width=True,
        height=400,
        column_config={
            "date": st.column_config.DateColumn("日期", format="YYYY-MM-DD"),
        }
    )
    
    # 提供下载功能
    st.download_button(
        label="📥 下载数据为CSV",
        data=df.to_csv(index=False),
        file_name=f"{symbol}_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv" if symbol else "data.csv",
        mime="text/csv"
    )


def render_comparison_chart(dfs: dict, title: str = "股票对比"):
    """
    渲染多股票对比图表
    
    Args:
        dfs: 字典，key为股票代码，value为DataFrame
        title: 图表标题
    """
    if not PLOTLY_AVAILABLE:
        st.error("需要安装plotly库才能显示对比图表")
        return
    
    fig = go.Figure()
    
    colors = ['#3b82f6', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444']
    
    for i, (symbol, df) in enumerate(dfs.items()):
        if df.empty or 'close' not in df.columns:
            continue
        
        # 归一化价格（以第一条数据为基准）
        df_copy = df.copy()
        if 'date' not in df_copy.columns:
            if df_copy.index.name == 'date':
                df_copy = df_copy.reset_index()
            else:
                continue
        
        df_copy['date'] = pd.to_datetime(df_copy['date'])
        df_copy = df_copy.sort_values('date')
        
        # 归一化
        base_price = df_copy['close'].iloc[0]
        df_copy['normalized'] = (df_copy['close'] / base_price - 1) * 100
        
        fig.add_trace(go.Scatter(
            x=df_copy['date'],
            y=df_copy['normalized'],
            mode='lines',
            name=symbol,
            line=dict(color=colors[i % len(colors)], width=2)
        ))
    
    fig.update_layout(
        title=title,
        xaxis_title="日期",
        yaxis_title="收益率 (%)",
        template='plotly_dark',
        hovermode='x unified',
        height=500
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_statistics_dashboard(df: pd.DataFrame, symbol: str = None):
    """
    渲染统计信息仪表盘
    
    Args:
        df: 股票数据DataFrame
        symbol: 股票代码
    """
    if df.empty:
        st.warning("暂无数据可显示")
        return
    
    # 确保必需列
    if 'close' not in df.columns or 'volume' not in df.columns:
        st.error("数据中缺少必需的列（close, volume）")
        return
    
    # 计算统计指标
    latest_price = df['close'].iloc[-1]
    prev_price = df['close'].iloc[0] if len(df) > 1 else latest_price
    price_change = latest_price - prev_price
    price_change_pct = (price_change / prev_price) * 100 if prev_price != 0 else 0
    
    # 最高价和最低价
    high_price = df['high'].max()
    low_price = df['low'].min()
    price_range = high_price - low_price
    
    # 成交量统计
    avg_volume = df['volume'].mean()
    max_volume = df['volume'].max()
    
    # 波动率
    returns = df['close'].pct_change().dropna()
    volatility = returns.std() * 100 if len(returns) > 0 else 0
    
    # 显示统计卡片
    st.subheader("📊 统计信息")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        delta_color = "normal" if price_change >= 0 else "inverse"
        st.metric(
            "最新价格",
            f"{latest_price:.2f}",
            delta=f"{price_change_pct:.2f}%",
            delta_color=delta_color
        )
    
    with col2:
        st.metric("最高价", f"{high_price:.2f}")
    
    with col3:
        st.metric("最低价", f"{low_price:.2f}")
    
    with col4:
        st.metric("价格区间", f"{price_range:.2f}")
    
    st.divider()
    
    col5, col6, col7 = st.columns(3)
    
    with col5:
        st.metric("平均成交量", f"{avg_volume:,.0f}")
    
    with col6:
        st.metric("最大成交量", f"{max_volume:,.0f}")
    
    with col7:
        st.metric("波动率 (%)", f"{volatility:.2f}")


def main():
    """测试可视化组件"""
    st.set_page_config(
        page_title="股票可视化组件测试",
        page_icon="📊",
        layout="wide"
    )
    
    st.title("📈 股票数据可视化组件测试")
    st.divider()
    
    # 创建示例数据
    dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(100) * 0.5)
    
    example_df = pd.DataFrame({
        'date': dates,
        'open': prices + np.random.randn(100) * 0.2,
        'high': prices + np.abs(np.random.randn(100) * 0.5),
        'low': prices - np.abs(np.random.randn(100) * 0.5),
        'close': prices,
        'volume': np.random.randint(1000000, 5000000, 100)
    })
    
    # 计算技术指标
    example_df['MA5'] = example_df['close'].rolling(window=5).mean()
    example_df['MA10'] = example_df['close'].rolling(window=10).mean()
    example_df['MA20'] = example_df['close'].rolling(window=20).mean()
    
    delta = example_df['close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=14).mean()
    avg_loss = loss.rolling(window=14).mean()
    rs = avg_gain / avg_loss
    example_df['RSI'] = 100 - (100 / (1 + rs))
    
    ema_short = example_df['close'].ewm(span=12).mean()
    ema_long = example_df['close'].ewm(span=26).mean()
    example_df['MACD'] = ema_short - ema_long
    example_df['MACD_signal'] = example_df['MACD'].ewm(span=9).mean()
    example_df['MACD_hist'] = example_df['MACD'] - example_df['MACD_signal']
    
    bb_middle = example_df['close'].rolling(window=20).mean()
    bb_std = example_df['close'].rolling(window=20).std()
    example_df['BOLL_upper'] = bb_middle + 2 * bb_std
    example_df['BOLL_lower'] = bb_middle - 2 * bb_std
    
    # 删除NaN
    example_df = example_df.dropna()
    
    # 显示测试
    test_option = st.selectbox(
        "选择测试内容",
        ["K线图", "技术指标", "数据表格", "统计仪表盘", "股票对比"]
    )
    
    if test_option == "K线图":
        render_stock_price_chart(example_df, symbol="TEST", show_volume=True, show_ma=True)
    elif test_option == "技术指标":
        render_technical_indicators_chart(example_df, symbol="TEST")
    elif test_option == "数据表格":
        render_data_table(example_df, symbol="TEST")
    elif test_option == "统计仪表盘":
        render_statistics_dashboard(example_df, symbol="TEST")
    elif test_option == "股票对比":
        # 创建两个示例股票
        dates2 = pd.date_range(start='2024-01-01', periods=100, freq='D')
        np.random.seed(43)
        prices2 = 90 + np.cumsum(np.random.randn(100) * 0.4)
        
        example_df2 = pd.DataFrame({
            'date': dates2,
            'close': prices2,
            'high': prices2 + np.abs(np.random.randn(100) * 0.5),
            'low': prices2 - np.abs(np.random.randn(100) * 0.5),
            'open': prices2 + np.random.randn(100) * 0.2,
            'volume': np.random.randint(800000, 4000000, 100)
        })
        
        render_comparison_chart(
            {'TEST1': example_df, 'TEST2': example_df2},
            title="示例股票收益率对比"
        )


if __name__ == "__main__":
    main()
