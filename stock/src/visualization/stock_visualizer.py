import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import sys
from datetime import datetime
import numpy as np
import psutil  # 用于获取系统性能指标
from pathlib import Path

# 导入统一日志配置
sys.path.append(str(Path(__file__).parent.parent.absolute()))
from utils.logger import visualization_logger as logger
from utils.state_manager import get_state_manager

# 动态检测Plotly是否可用
plotly_available = False
try:
    import plotly.graph_objects as go
    import plotly.express as px
    plotly_available = True
    logger.info("Plotly库已成功导入")
except ImportError as e:
    logger.warning(f"Plotly库导入失败: {e}，将使用Matplotlib作为备选方案")
    plotly_available = False

class StockVisualizer:
    def __init__(self, data_dir=None, fig_dir=None):
        # 获取当前文件所在目录的绝对路径
        current_dir = Path(__file__).parent.absolute()
        
        # 如果未提供数据目录，则使用默认绝对路径
        if data_dir is None:
            self.data_dir = (current_dir / "../../data").resolve()
        else:
            self.data_dir = Path(data_dir).resolve()
        
        # 如果未提供图片目录，则使用默认绝对路径
        if fig_dir is None:
            self.fig_dir = (current_dir / "../../figures").resolve()
        else:
            self.fig_dir = Path(fig_dir).resolve()
        
        # 确保目录存在
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.fig_dir.mkdir(parents=True, exist_ok=True)
        
        # 设置中文显示
        plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
        plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号
        
        # 初始化状态管理器
        self.state_manager = get_state_manager()
    
    def load_processed_data(self, symbol):
        """
        加载处理后的数据
        symbol: 股票代码，如'600000'
        """
        try:
            file_path = os.path.join(self.data_dir, f"processed_stock_{symbol}.csv")
            if not os.path.exists(file_path):
                logger.error(f"处理后的数据文件 {file_path} 不存在")
                return None
            
            # 加载数据
            df = pd.read_csv(file_path, encoding='utf-8')
            
            # 转换日期格式
            try:
                df['date'] = pd.to_datetime(df['date'], errors='coerce').dt.to_pydatetime()
                # 移除日期无效的行
                df = df.dropna(subset=['date'])
                
                if df.empty:
                    logger.error(f"处理后的股票 {symbol} 数据中没有有效日期记录")
                    return None
            except KeyError as e:
                logger.error(f"处理后的股票 {symbol} 数据缺少date列")
                return None
            
            logger.info(f"成功加载处理后的股票 {symbol} 数据，共 {len(df)} 条记录")
            return df
        except pd.errors.EmptyDataError:
            logger.error(f"处理后的股票 {symbol} 数据文件为空")
            return None
        except pd.errors.ParserError:
            logger.error(f"解析处理后的股票 {symbol} 数据文件失败")
            return None
        except Exception as e:
            logger.error(f"加载处理后的股票 {symbol} 数据失败: {str(e)}")
            return None
    
    def plot_price_trend(self, df, symbol, save_fig=True, use_plotly=None):
        """
        绘制股票价格走势图
        df: 处理后的股票数据DataFrame
        symbol: 股票代码
        save_fig: 是否保存图片
        use_plotly: 是否使用Plotly绘制交互式图表，None表示自动检测
        """
        try:
            # 输入验证
            if df is None or df.empty:
                logger.error("绘制价格走势图失败：输入数据为空")
                return
            
            # 检查必要列是否存在
            required_cols = ['date', 'close']
            missing_cols = set(required_cols) - set(df.columns)
            if missing_cols:
                logger.error(f"绘制价格走势图失败：缺少必要列 {missing_cols}")
                return
            
            # 自动检测是否使用Plotly
            if use_plotly is None:
                use_plotly = plotly_available
            
            if use_plotly and plotly_available:
                # 使用Plotly绘制交互式图表
                fig = go.Figure()
                
                # 绘制收盘价
                fig.add_trace(go.Scatter(
                    x=df['date'],
                    y=df['close'],
                    mode='lines',
                    name='收盘价',
                    line=dict(color='blue', width=2)
                ))
                
                # 绘制移动平均线
                ma_columns = [('MA5', 'green'), ('MA10', 'red'), ('MA20', 'orange')]
                for ma_col, color in ma_columns:
                    if ma_col in df.columns:
                        fig.add_trace(go.Scatter(
                            x=df['date'],
                            y=df[ma_col],
                            mode='lines',
                            name=ma_col,
                            line=dict(color=color, width=1.5, dash='dash')
                        ))
                
                # 设置图表标题和标签
                fig.update_layout(
                    title=f'{symbol} 股票价格走势图',
                    title_x=0.5,
                    xaxis_title='日期',
                    yaxis_title='价格',
                    legend_title='指标',
                    template='plotly_white',
                    hovermode='x unified',
                    grid=dict(rows=1, columns=1)
                )
                
                if save_fig:
                    # 保存为HTML和PNG
                    html_path = self.fig_dir / f"{symbol}_price_trend.html"
                    png_path = self.fig_dir / f"{symbol}_price_trend.png"
                    
                    try:
                        fig.write_html(str(html_path))
                        fig.write_image(str(png_path), scale=3)
                        logger.info(f"价格走势图已保存到 {html_path} 和 {png_path}")
                    except Exception as e:
                        logger.error(f"保存价格走势图失败：{str(e)}")
            else:
                # 使用传统Matplotlib绘制
                fig, ax = plt.subplots(figsize=(15, 8))
                
                try:
                    # 绘制收盘价
                    ax.plot(df['date'], df['close'], label='收盘价', color='blue', linewidth=2)
                    
                    # 绘制移动平均线
                    ma_columns = [('MA5', 'green'), ('MA10', 'red'), ('MA20', 'orange')]
                    for ma_col, color in ma_columns:
                        if ma_col in df.columns:
                            ax.plot(df['date'], df[ma_col], label=ma_col, color=color, linestyle='--', linewidth=1.5)
                    
                    # 设置图表标题和标签
                    ax.set_title(f'{symbol} 股票价格走势图', fontsize=16)
                    ax.set_xlabel('日期', fontsize=12)
                    ax.set_ylabel('价格', fontsize=12)
                    
                    # 添加图例
                    ax.legend(fontsize=10)
                    
                    # 添加网格线
                    ax.grid(True, alpha=0.3)
                    
                    # 自动调整日期标签
                    fig.autofmt_xdate()
                    
                    if save_fig:
                        fig_path = self.fig_dir / f"{symbol}_price_trend.png"
                        try:
                            plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                            logger.info(f"价格走势图已保存到 {fig_path}")
                        except IOError as e:
                            logger.error(f"保存价格走势图失败：{str(e)}")
                    
                    logger.info("价格走势图绘制完成")
                finally:
                    # 确保图表关闭，避免内存泄漏
                    plt.close(fig)
        except Exception as e:
            logger.error(f"绘制价格走势图失败：{str(e)}", exc_info=True)
            # 确保图表关闭
            plt.close('all')
    
    def plot_volume(self, df, symbol, save_fig=True):
        """
        绘制成交量图
        df: 处理后的股票数据DataFrame
        symbol: 股票代码
        save_fig: 是否保存图片
        """
        try:
            # 输入验证
            if df is None or df.empty:
                logger.error("绘制成交量图失败：输入数据为空")
                return
            
            # 检查必要列是否存在
            required_cols = ['date', 'volume']
            missing_cols = set(required_cols) - set(df.columns)
            if missing_cols:
                logger.error(f"绘制成交量图失败：缺少必要列 {missing_cols}")
                return
            
            # 创建图表对象
            fig, ax = plt.subplots(figsize=(15, 5))
            
            try:
                # 绘制成交量柱状图
                ax.bar(df['date'], df['volume'], color='purple', alpha=0.7, label='成交量')
                
                # 绘制成交量移动平均线
                vol_ma_columns = [('VOL_MA5', 'red'), ('VOL_MA10', 'blue')]
                for ma_col, color in vol_ma_columns:
                    if ma_col in df.columns:
                        ax.plot(df['date'], df[ma_col], label=ma_col, color=color, linewidth=2)
                
                # 设置图表标题和标签
                ax.set_title(f'{symbol} 股票成交量图', fontsize=16)
                ax.set_xlabel('日期', fontsize=12)
                ax.set_ylabel('成交量', fontsize=12)
                
                # 添加图例
                ax.legend(fontsize=10)
                
                # 添加网格线
                ax.grid(True, alpha=0.3, axis='y')
                
                # 自动调整日期标签
                fig.autofmt_xdate()
                
                if save_fig:
                    fig_path = os.path.join(self.fig_dir, f"{symbol}_volume.png")
                    try:
                        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                        logger.info(f"成交量图已保存到 {fig_path}")
                    except IOError as e:
                        logger.error(f"保存成交量图失败：{str(e)}")
                
                logger.info("成交量图绘制完成")
            finally:
                # 确保图表关闭，避免内存泄漏
                plt.close(fig)
        except Exception as e:
            logger.error(f"绘制成交量图失败：{str(e)}", exc_info=True)
            # 确保图表关闭
            plt.close('all')
    
    def plot_rsi(self, df, symbol, save_fig=True):
        """
        绘制RSI指标图
        df: 处理后的股票数据DataFrame
        symbol: 股票代码
        save_fig: 是否保存图片
        """
        try:
            # 输入验证
            if df is None or df.empty:
                logger.error("绘制RSI指标图失败：输入数据为空")
                return
            
            # 检查必要列是否存在
            required_cols = ['date', 'RSI']
            missing_cols = set(required_cols) - set(df.columns)
            if missing_cols:
                logger.error(f"绘制RSI指标图失败：缺少必要列 {missing_cols}")
                return
            
            # 创建图表对象
            fig, ax = plt.subplots(figsize=(15, 6))
            
            try:
                # 绘制RSI曲线
                ax.plot(df['date'], df['RSI'], label='RSI', color='blue', linewidth=2)
                
                # 添加超买超卖线
                ax.axhline(y=70, color='red', linestyle='--', alpha=0.7, label='超买线(70)')
                ax.axhline(y=30, color='green', linestyle='--', alpha=0.7, label='超卖线(30)')
                
                # 设置图表标题和标签
                ax.set_title(f'{symbol} 股票RSI指标图', fontsize=16)
                ax.set_xlabel('日期', fontsize=12)
                ax.set_ylabel('RSI', fontsize=12)
                
                # 设置Y轴范围
                ax.set_ylim(0, 100)
                
                # 添加图例
                ax.legend(fontsize=10)
                
                # 添加网格线
                ax.grid(True, alpha=0.3)
                
                # 自动调整日期标签
                fig.autofmt_xdate()
                
                if save_fig:
                    fig_path = os.path.join(self.fig_dir, f"{symbol}_rsi.png")
                    try:
                        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                        logger.info(f"RSI指标图已保存到 {fig_path}")
                    except IOError as e:
                        logger.error(f"保存RSI指标图失败：{str(e)}")
                
                logger.info("RSI指标图绘制完成")
            finally:
                # 确保图表关闭，避免内存泄漏
                plt.close(fig)
        except Exception as e:
            logger.error(f"绘制RSI指标图失败：{str(e)}", exc_info=True)
            # 确保图表关闭
            plt.close('all')
    
    def plot_macd(self, df, symbol, save_fig=True):
        """
        绘制MACD指标图
        df: 处理后的股票数据DataFrame
        symbol: 股票代码
        save_fig: 是否保存图片
        """
        try:
            # 输入验证
            if df is None or df.empty:
                logger.error("绘制MACD指标图失败：输入数据为空")
                return
            
            # 检查必要列是否存在
            required_cols = ['date', 'close', 'MACD', 'MACD_signal', 'MACD_hist']
            missing_cols = set(required_cols) - set(df.columns)
            if missing_cols:
                logger.error(f"绘制MACD指标图失败：缺少必要列 {missing_cols}")
                return
            
            # 创建图表对象
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 10), sharex=True)
            
            try:
                # 上半部分：绘制收盘价
                ax1.plot(df['date'], df['close'], label='收盘价', color='blue', linewidth=2)
                ax1.set_title(f'{symbol} 股票价格与MACD指标', fontsize=16)
                ax1.set_ylabel('价格', fontsize=12)
                ax1.legend(fontsize=10)
                ax1.grid(True, alpha=0.3)
                
                # 下半部分：绘制MACD
                ax2.plot(df['date'], df['MACD'], label='MACD', color='blue', linewidth=2)
                ax2.plot(df['date'], df['MACD_signal'], label='MACD Signal', color='red', linewidth=2)
                
                # 绘制MACD柱状图
                colors = ['red' if x < 0 else 'green' for x in df['MACD_hist']]
                ax2.bar(df['date'], df['MACD_hist'], label='MACD Hist', color=colors, alpha=0.7)
                
                ax2.set_ylabel('MACD', fontsize=12)
                ax2.set_xlabel('日期', fontsize=12)
                ax2.legend(fontsize=10)
                ax2.grid(True, alpha=0.3)
                
                # 自动调整日期标签
                fig.autofmt_xdate()
                
                plt.tight_layout()
                
                if save_fig:
                    fig_path = os.path.join(self.fig_dir, f"{symbol}_macd.png")
                    try:
                        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                        logger.info(f"MACD指标图已保存到 {fig_path}")
                    except IOError as e:
                        logger.error(f"保存MACD指标图失败：{str(e)}")
                
                logger.info("MACD指标图绘制完成")
            finally:
                # 确保图表关闭，避免内存泄漏
                plt.close(fig)
        except Exception as e:
            logger.error(f"绘制MACD指标图失败：{str(e)}", exc_info=True)
            # 确保图表关闭
            plt.close('all')
    
    def plot_bollinger_bands(self, df, symbol, save_fig=True):
        """
        绘制布林带指标图
        df: 处理后的股票数据DataFrame
        symbol: 股票代码
        save_fig: 是否保存图片
        """
        try:
            # 输入验证
            if df is None or df.empty:
                logger.error("绘制布林带指标图失败：输入数据为空")
                return
            
            # 检查必要列是否存在
            required_cols = ['date', 'close', 'BOLL_upper', 'BOLL_mid', 'BOLL_lower']
            missing_cols = set(required_cols) - set(df.columns)
            if missing_cols:
                logger.error(f"绘制布林带指标图失败：缺少必要列 {missing_cols}")
                return
            
            # 创建图表对象
            fig, ax = plt.subplots(figsize=(15, 8))
            
            try:
                # 绘制收盘价
                ax.plot(df['date'], df['close'], label='收盘价', color='blue', linewidth=2)
                
                # 绘制布林带
                ax.plot(df['date'], df['BOLL_upper'], label='BOLL上轨', color='red', linestyle='--', linewidth=1.5)
                ax.plot(df['date'], df['BOLL_mid'], label='BOLL中轨', color='green', linestyle='--', linewidth=1.5)
                ax.plot(df['date'], df['BOLL_lower'], label='BOLL下轨', color='red', linestyle='--', linewidth=1.5)
                
                # 填充布林带区域
                ax.fill_between(df['date'], df['BOLL_upper'], df['BOLL_lower'], color='gray', alpha=0.1)
                
                # 设置图表标题和标签
                ax.set_title(f'{symbol} 股票布林带指标图', fontsize=16)
                ax.set_xlabel('日期', fontsize=12)
                ax.set_ylabel('价格', fontsize=12)
                
                # 添加图例
                ax.legend(fontsize=10)
                
                # 添加网格线
                ax.grid(True, alpha=0.3)
                
                # 自动调整日期标签
                fig.autofmt_xdate()
                
                if save_fig:
                    fig_path = os.path.join(self.fig_dir, f"{symbol}_bollinger.png")
                    try:
                        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                        logger.info(f"布林带指标图已保存到 {fig_path}")
                    except IOError as e:
                        logger.error(f"保存布林带指标图失败：{str(e)}")
                
                logger.info("布林带指标图绘制完成")
            finally:
                # 确保图表关闭，避免内存泄漏
                plt.close(fig)
        except Exception as e:
            logger.error(f"绘制布林带指标图失败：{str(e)}", exc_info=True)
            # 确保图表关闭
            plt.close('all')
    
    def plot_correlation_heatmap(self, df, symbol, save_fig=True):
        """
        绘制相关性热力图
        df: 处理后的股票数据DataFrame
        symbol: 股票代码
        save_fig: 是否保存图片
        """
        try:
            # 输入验证
            if df is None or df.empty:
                logger.error("绘制相关性热力图失败：输入数据为空")
                return
            
            # 选择数值型列
            numeric_cols = df.select_dtypes(include=['float64', 'int64']).columns
            
            # 确保有足够的数值型列
            if len(numeric_cols) < 2:
                logger.error(f"绘制相关性热力图失败：数值型列不足（仅找到 {len(numeric_cols)} 列）")
                return
            
            # 计算相关性矩阵
            corr_matrix = df[numeric_cols].corr()
            
            # 创建图表对象
            fig, ax = plt.subplots(figsize=(12, 10))
            
            try:
                # 绘制热力图
                sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', fmt='.2f', linewidths=0.5, ax=ax)
                
                # 设置图表标题
                ax.set_title(f'{symbol} 股票数据相关性热力图', fontsize=16)
                
                plt.tight_layout()
                
                if save_fig:
                    fig_path = os.path.join(self.fig_dir, f"{symbol}_correlation.png")
                    try:
                        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                        logger.info(f"相关性热力图已保存到 {fig_path}")
                    except IOError as e:
                        logger.error(f"保存相关性热力图失败：{str(e)}")
                
                logger.info("相关性热力图绘制完成")
            finally:
                # 确保图表关闭，避免内存泄漏
                plt.close(fig)
        except ValueError as e:
            logger.error(f"绘制相关性热力图失败：数值计算错误 - {str(e)}")
            # 关闭图表，避免内存泄漏
            plt.close('all')
        except Exception as e:
            logger.error(f"绘制相关性热力图失败：{str(e)}", exc_info=True)
            # 关闭图表，避免内存泄漏
            plt.close('all')
    
    def plot_system_performance(self, metrics_data, save_fig=True):
        """
        绘制系统性能监控图表
        metrics_data: 性能指标数据，包含时间、CPU使用率、内存使用率等
        save_fig: 是否保存图片
        """
        try:
            if not isinstance(metrics_data, pd.DataFrame):
                logger.error("性能指标数据必须是DataFrame类型")
                return
            
            # 检查必要列是否存在
            required_cols = ['timestamp', 'cpu_usage', 'memory_usage']
            if not all(col in metrics_data.columns for col in required_cols):
                logger.error(f"绘制系统性能图失败：缺少必要列 {set(required_cols) - set(metrics_data.columns)}")
                return
            
            # 转换时间格式为Python原生datetime对象
            metrics_data['timestamp'] = pd.to_datetime(metrics_data['timestamp']).dt.to_pydatetime()
            
            # 创建图表对象
            fig, ax = plt.subplots(figsize=(15, 8))
            
            # 绘制CPU使用率
            ax.plot(metrics_data['timestamp'], metrics_data['cpu_usage'], label='CPU使用率(%)', 
                    color='blue', linewidth=2)
            
            # 绘制内存使用率
            ax.plot(metrics_data['timestamp'], metrics_data['memory_usage'], label='内存使用率(%)', 
                    color='red', linewidth=2)
            
            # 添加磁盘使用率（如果存在）
            if 'disk_usage' in metrics_data.columns:
                ax.plot(metrics_data['timestamp'], metrics_data['disk_usage'], label='磁盘使用率(%)', 
                        color='green', linewidth=2)
            
            # 设置图表标题和标签
            ax.set_title('系统性能监控', fontsize=16)
            ax.set_xlabel('时间', fontsize=12)
            ax.set_ylabel('使用率(%)', fontsize=12)
            
            # 添加图例
            ax.legend(fontsize=10)
            
            # 添加网格线
            ax.grid(True, alpha=0.3)
            
            # 自动调整日期标签
            fig.autofmt_xdate()
            
            plt.tight_layout()
            
            if save_fig:
                fig_path = os.path.join(self.fig_dir, f"system_performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
                plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                logger.info(f"系统性能图已保存到 {fig_path}")
            
            # 关闭图表，避免内存泄漏
            plt.close(fig)
            logger.info("系统性能图绘制完成")
        except Exception as e:
            logger.error(f"绘制系统性能图失败：{e}")
            plt.close('all')
    
    def plot_api_usage(self, api_usage_data, save_fig=True):
        """
        绘制API使用情况监控图表
        api_usage_data: API使用数据，包含时间、请求次数、成功率等
        save_fig: 是否保存图片
        """
        try:
            if not isinstance(api_usage_data, pd.DataFrame):
                logger.error("API使用数据必须是DataFrame类型")
                return
            
            # 检查必要列是否存在
            required_cols = ['timestamp', 'requests_count', 'success_rate']
            if not all(col in api_usage_data.columns for col in required_cols):
                logger.error(f"绘制API使用图失败：缺少必要列 {set(required_cols) - set(api_usage_data.columns)}")
                return
            
            # 转换时间格式为Python原生datetime对象
            api_usage_data['timestamp'] = pd.to_datetime(api_usage_data['timestamp']).dt.to_pydatetime()
            
            # 创建图表对象
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 10), sharex=True)
            
            # 上半部分：绘制请求次数
            ax1.plot(api_usage_data['timestamp'], api_usage_data['requests_count'], 
                    label='请求次数', color='blue', linewidth=2)
            ax1.set_title('API使用情况监控', fontsize=16)
            ax1.set_ylabel('请求次数', fontsize=12)
            ax1.legend(fontsize=10)
            ax1.grid(True, alpha=0.3)
            
            # 下半部分：绘制成功率
            ax2.plot(api_usage_data['timestamp'], api_usage_data['success_rate'], 
                    label='成功率(%)', color='green', linewidth=2)
            ax2.set_ylabel('成功率(%)', fontsize=12)
            ax2.set_xlabel('时间', fontsize=12)
            ax2.set_ylim(0, 100)
            ax2.legend(fontsize=10)
            ax2.grid(True, alpha=0.3)
            
            # 自动调整日期标签
            fig.autofmt_xdate()
            
            plt.tight_layout()
            
            if save_fig:
                fig_path = os.path.join(self.fig_dir, f"api_usage_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
                plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                logger.info(f"API使用图已保存到 {fig_path}")
            
            # 关闭图表，避免内存泄漏
            plt.close(fig)
            logger.info("API使用图绘制完成")
        except Exception as e:
            logger.error(f"绘制API使用图失败：{e}")
            plt.close('all')
    
    def plot_model_performance(self, model_name, metrics, save_fig=True):
        """
        绘制模型性能指标图表
        model_name: 模型名称
        metrics: 模型性能指标，包含训练集和测试集的准确率、召回率等
        save_fig: 是否保存图片
        """
        try:
            if not isinstance(metrics, dict):
                logger.error("模型性能指标必须是字典类型")
                return
            
            # 准备数据
            data = []
            for split in ['train', 'test']:
                for metric_name, value in metrics.get(split, {}).items():
                    data.append({
                        'split': split,
                        'metric': metric_name,
                        'value': value
                    })
            
            df = pd.DataFrame(data)
            
            # 创建图表对象
            fig, ax = plt.subplots(figsize=(12, 8))
            
            # 绘制模型性能指标柱状图
            sns.barplot(x='metric', y='value', hue='split', data=df, ax=ax, palette='viridis')
            
            # 设置图表标题和标签
            ax.set_title(f'{model_name} 模型性能指标', fontsize=16)
            ax.set_xlabel('指标', fontsize=12)
            ax.set_ylabel('值', fontsize=12)
            
            # 添加数值标签
            for p in ax.patches:
                ax.annotate(f'{p.get_height():.4f}', 
                           (p.get_x() + p.get_width() / 2., p.get_height()), 
                           ha='center', va='center', 
                           xytext=(0, 9), textcoords='offset points')
            
            plt.tight_layout()
            
            if save_fig:
                fig_path = os.path.join(self.fig_dir, f"model_{model_name}_performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
                plt.savefig(fig_path, dpi=300, bbox_inches='tight')
                logger.info(f"模型性能图已保存到 {fig_path}")
            
            # 关闭图表，避免内存泄漏
            plt.close(fig)
            logger.info("模型性能图绘制完成")
        except Exception as e:
            logger.error(f"绘制模型性能图失败：{e}")
            plt.close('all')
    
    def visualize_all(self, symbol, task_id=None, include_system=False):
        """
        绘制所有可视化图表，支持断点续传
        symbol: 股票代码
        task_id: 任务ID，用于断点续传
        include_system: 是否包含系统性能监控
        """
        try:
            # 恢复任务状态（如果提供了task_id）
            if task_id:
                state_data = self.state_manager.load_state(task_id)
                if state_data:
                    logger.info(f"恢复可视化任务：{task_id}")
                    context = self.state_manager.restore_context(state_data)
                    # 从上下文恢复进度
                    progress = state_data.get('progress', 0.0)
                    current_step = state_data.get('current_step', 'start')
                    logger.info(f"恢复到进度：{progress:.2%}，当前步骤：{current_step}")
                else:
                    # 任务ID不存在，创建新任务
                    task_id = self.state_manager.generate_task_id()
                    self.state_manager.save_state(
                        task_id=task_id,
                        task_type="visualization",
                        status="running",
                        progress=0.0,
                        current_step="start",
                        context={"symbol": symbol, "include_system": include_system}
                    )
            else:
                # 没有提供task_id，创建新任务
                task_id = self.state_manager.generate_task_id()
                self.state_manager.save_state(
                    task_id=task_id,
                    task_type="visualization",
                    status="running",
                    progress=0.0,
                    current_step="start",
                    context={"symbol": symbol, "include_system": include_system}
                )
            
            # 加载处理后的数据
            self.state_manager.update_state(task_id, progress=0.1, current_step="loading_data")
            df = self.load_processed_data(symbol)
            if df is None:
                self.state_manager.fail_task(task_id, error_message="无法加载处理后的数据")
                return
            
            logger.info(f"开始绘制股票 {symbol} 的所有可视化图表...")
            
            # 绘制价格走势图
            self.state_manager.update_state(task_id, progress=0.20, current_step="plotting_price_trend")
            self.plot_price_trend(df, symbol)
            
            # 绘制成交量图
            self.state_manager.update_state(task_id, progress=0.35, current_step="plotting_volume")
            self.plot_volume(df, symbol)
            
            # 绘制RSI指标图
            self.state_manager.update_state(task_id, progress=0.50, current_step="plotting_rsi")
            self.plot_rsi(df, symbol)
            
            # 绘制MACD指标图
            self.state_manager.update_state(task_id, progress=0.65, current_step="plotting_macd")
            self.plot_macd(df, symbol)
            
            # 绘制布林带指标图
            self.state_manager.update_state(task_id, progress=0.80, current_step="plotting_bollinger_bands")
            self.plot_bollinger_bands(df, symbol)
            
            # 绘制相关性热力图
            self.state_manager.update_state(task_id, progress=0.90, current_step="plotting_correlation_heatmap")
            self.plot_correlation_heatmap(df, symbol)
            
            # 绘制系统性能图（如果需要）
            if include_system:
                self.state_manager.update_state(task_id, progress=0.95, current_step="plotting_system_performance")
                # 直接使用psutil获取系统性能数据
                try:
                    import psutil
                    # 收集系统性能数据
                    metrics = []
                    timestamps = []
                    
                    # 收集30秒的性能数据
                    for _ in range(30):
                        cpu_percent = psutil.cpu_percent(interval=1)
                        memory = psutil.virtual_memory()
                        disk = psutil.disk_usage('/')
                        
                        metrics.append({
                            'timestamp': datetime.now(),
                            'cpu_usage': cpu_percent,
                            'memory_usage': memory.percent,
                            'disk_usage': disk.percent
                        })
                    
                    metrics_df = pd.DataFrame(metrics)
                    if not metrics_df.empty:
                        self.plot_system_performance(metrics_df)
                except Exception as e:
                    logger.error(f"获取系统性能数据失败：{e}")
            
            logger.info(f"所有可视化图表绘制完成")
            
            # 标记任务完成
            self.state_manager.complete_task(task_id, results={"status": "success", "symbol": symbol})
        except Exception as e:
            logger.error(f"绘制可视化图表失败：{e}")
            # 更新任务状态为失败
            if task_id:
                self.state_manager.fail_task(task_id, error_message=str(e))
    
    def auto_visualize(self, symbols, task_id=None):
        """
        自动可视化多个股票，并生成综合报告
        symbols: 股票代码列表
        task_id: 任务ID，用于断点续传
        """
        try:
            # 创建任务ID（如果没有提供）
            if not task_id:
                task_id = self.state_manager.generate_task_id()
            
            self.state_manager.save_state(
                task_id=task_id,
                task_type="auto_visualization",
                status="running",
                progress=0.0,
                current_step="start",
                context={"symbols": symbols, "total_symbols": len(symbols)}
            )
            
            for i, symbol in enumerate(symbols):
                progress = (i + 1) / len(symbols) * 0.95  # 预留5%的进度给最终报告
                self.state_manager.update_state(
                    task_id=task_id,
                    progress=progress,
                    current_step=f"visualizing_{symbol}",
                    context={"current_symbol": symbol, "symbol_index": i + 1}
                )
                
                logger.info(f"正在自动可视化股票 {symbol} ({i + 1}/{len(symbols)})")
                self.visualize_all(symbol)
            
            # 生成综合报告
            self.state_manager.update_state(task_id, progress=0.98, current_step="generating_report")
            logger.info("正在生成综合可视化报告...")
            
            # 标记任务完成
            self.state_manager.update_state(task_id, progress=1.0, current_step="completed")
            self.state_manager.complete_task(
                task_id=task_id,
                results={"status": "success", "visualized_symbols": len(symbols), "symbols": symbols}
            )
            
            logger.info(f"自动可视化完成，共处理 {len(symbols)} 只股票")
        except Exception as e:
            logger.error(f"自动可视化失败：{e}")
            if task_id:
                self.state_manager.fail_task(task_id, error_message=str(e))

if __name__ == "__main__":
    # 测试代码
    visualizer = StockVisualizer()
    visualizer.visualize_all('600000')
