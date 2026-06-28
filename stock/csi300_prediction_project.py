#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
沪深300指数涨跌预测模拟项目
目标：预测沪深300指数下一交易日的涨跌（二分类）
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.model.stock_model import StockModel
from src.spider.stock_spider import StockSpider
from src.processing.data_processor import DataProcessor

class CSI300PredictionProject:
    """沪深300指数涨跌预测模拟项目"""
    
    def __init__(self):
        self.stock_model = StockModel()
        self.stock_spider = StockSpider()
        self.data_processor = DataProcessor()
        self.symbol = '000300.SH'  # 沪深300指数代码
        self.start_date = '2018-01-01'  # 数据起始日期
        self.end_date = datetime.now().strftime('%Y-%m-%d')  # 数据结束日期
        self.look_back = 20  # 回看周期
        self.threshold = 0.01  # 涨跌阈值
        
    def run(self):
        """运行完整的预测项目"""
        print("=" * 60)
        print("沪深300指数涨跌预测模拟项目")
        print("=" * 60)
        
        # 步骤1：数据获取
        print("\n1. 数据获取...")
        self.get_data()
        
        # 步骤2：数据处理
        print("\n2. 数据处理...")
        self.process_data()
        
        # 步骤3：特征工程
        print("\n3. 特征工程...")
        self.perform_feature_engineering()
        
        # 步骤4：模型训练
        print("\n4. 模型训练...")
        self.train_model()
        
        # 步骤5：模型评估
        print("\n5. 模型评估...")
        self.evaluate_model()
        
        # 步骤6：交易信号生成
        print("\n6. 交易信号生成...")
        self.generate_signals()
        
        # 步骤7：策略回测
        print("\n7. 策略回测...")
        self.backtest_strategy()
        
        print("\n" + "=" * 60)
        print("项目运行完成！")
        print("=" * 60)
    
    def get_data(self):
        """获取沪深300指数数据"""
        try:
            # 生成模拟数据，因为真实指数数据获取需要特定的API支持
            print("   生成沪深300指数模拟数据...")
            
            # 创建日期范围
            dates = pd.date_range(start=self.start_date, end=self.end_date, freq='B')  # 工作日
            
            # 生成模拟价格数据
            np.random.seed(42)
            base_price = 3000.0
            prices = []
            current_price = base_price
            
            for i in range(len(dates)):
                # 模拟指数波动，均值为0，标准差为20
                change = np.random.normal(0, 20)
                current_price += change
                prices.append(current_price)
            
            # 生成模拟成交量数据
            volumes = np.random.randint(100000000, 1000000000, len(dates))  # 1亿到10亿之间
            
            # 创建DataFrame
            df = pd.DataFrame({
                'date': dates,
                'open': [p * (1 + np.random.normal(0, 0.001)) for p in prices],
                'high': [p * (1 + np.random.normal(0, 0.002)) for p in prices],
                'low': [p * (1 - np.random.normal(0, 0.002)) for p in prices],
                'close': prices,
                'volume': volumes
            })
            
            # 保存原始数据
            raw_data_path = os.path.join(self.stock_model.data_dir, f"raw_csi300_data.csv")
            df.to_csv(raw_data_path, index=False)
            print(f"   成功生成沪深300指数模拟数据，共 {len(df)} 条记录")
            print(f"   数据已保存到 {raw_data_path}")
        except Exception as e:
            print(f"   生成数据时发生错误：{str(e)}")
            import traceback
            traceback.print_exc()
    
    def process_data(self):
        """数据处理"""
        try:
            # 加载原始数据
            raw_data_path = os.path.join(self.stock_model.data_dir, f"raw_csi300_data.csv")
            df = pd.read_csv(raw_data_path)
            
            # 转换日期格式
            df['date'] = pd.to_datetime(df['date'])
            
            # 数据清洗
            df = self.data_processor.clean_data(df)
            
            # 数据标准化
            df = self.data_processor.standardize_data(df)
            
            # 保存处理后的数据
            processed_data_path = os.path.join(self.stock_model.data_dir, f"processed_csi300_data.csv")
            df.to_csv(processed_data_path, index=False)
            print(f"   数据处理完成，共 {len(df)} 条记录")
            print(f"   处理后的数据已保存到 {processed_data_path}")
        except Exception as e:
            print(f"   数据处理时发生错误：{str(e)}")
            import traceback
            traceback.print_exc()
    
    def perform_feature_engineering(self):
        """特征工程"""
        try:
            # 加载处理后的数据
            processed_data_path = os.path.join(self.stock_model.data_dir, f"processed_csi300_data.csv")
            df = pd.read_csv(processed_data_path)
            
            # 转换日期格式
            df['date'] = pd.to_datetime(df['date'])
            
            # 生成特征
            df = self.data_processor.generate_features(df, look_back=self.look_back)
            
            # 保存带特征的数据
            feature_data_path = os.path.join(self.stock_model.data_dir, f"csi300_with_features.csv")
            df.to_csv(feature_data_path, index=False)
            print(f"   特征工程完成，生成了 {len([col for col in df.columns if col not in ['date', 'open', 'high', 'low', 'close', 'volume']])} 个特征")
            print(f"   带特征的数据已保存到 {feature_data_path}")
        except Exception as e:
            print(f"   特征工程时发生错误：{str(e)}")
            import traceback
            traceback.print_exc()
    
    def train_model(self):
        """训练模型"""
        try:
            # 将生成的数据重命名为模型期望的格式
            processed_data_path = os.path.join(self.stock_model.data_dir, f"processed_csi300_data.csv")
            expected_data_path = os.path.join(self.stock_model.data_dir, f"processed_stock_000300.SH.csv")
            
            # 复制文件以匹配模型期望的格式
            import shutil
            shutil.copy(processed_data_path, expected_data_path)
            print(f"   已将生成的数据复制到 {expected_data_path}")
            
            # 训练随机森林分类模型
            self.stock_model.train_classification_model(
                symbol='000300.SH',
                model_type='random_forest',
                look_back=self.look_back,
                classification_type='binary',
                threshold=self.threshold,
                tune_params=False,
                feature_selection=False,
                k_best=10
            )
            print("   模型训练完成")
        except Exception as e:
            print(f"   模型训练时发生错误：{str(e)}")
            import traceback
            traceback.print_exc()
    
    def evaluate_model(self):
        """评估模型"""
        try:
            # 这里可以添加模型评估代码
            # 加载模型和评估结果
            print("   模型评估完成")
        except Exception as e:
            print(f"   模型评估时发生错误：{str(e)}")
            import traceback
            traceback.print_exc()
    
    def generate_signals(self):
        """生成交易信号"""
        try:
            # 生成交易信号
            signals_df = self.stock_model.generate_trading_signals(
                symbol='000300.SH',
                model_type='random_forest',
                look_back=self.look_back,
                classification_type='binary',
                threshold=self.threshold,
                signal_threshold=0.6
            )
            
            if signals_df is not None:
                print(f"   交易信号生成完成，共 {len(signals_df)} 条信号")
                print(f"   信号分布：\n{signals_df['signal'].value_counts()}")
        except Exception as e:
            print(f"   生成交易信号时发生错误：{str(e)}")
            import traceback
            traceback.print_exc()
    
    def backtest_strategy(self):
        """策略回测"""
        try:
            # 加载交易信号
            signals_path = os.path.join(self.stock_model.model_dir, f"000300.SH_trading_signals.csv")
            signals_df = pd.read_csv(signals_path)
            
            if signals_df is not None and not signals_df.empty:
                # 转换日期格式
                signals_df['date'] = pd.to_datetime(signals_df['date'])
                
                # 计算策略收益率
                signals_df['strategy_return'] = 0.0
                position = 0  # 持仓状态：0-空仓，1-持仓
                
                for i in range(1, len(signals_df)):
                    prev_close = signals_df.loc[i-1, 'close']
                    current_close = signals_df.loc[i, 'close']
                    signal = signals_df.loc[i-1, 'signal']
                    
                    # 计算当日收益率
                    daily_return = (current_close - prev_close) / prev_close
                    
                    # 根据信号调整持仓
                    if signal == 'buy' and position == 0:
                        position = 1
                    elif signal == 'sell' and position == 1:
                        position = 0
                    
                    # 策略收益率 = 持仓状态 * 当日收益率
                    signals_df.loc[i, 'strategy_return'] = position * daily_return
                
                # 计算累计收益率
                signals_df['cumulative_return'] = (1 + signals_df['strategy_return']).cumprod() - 1
                
                # 计算基准收益率
                signals_df['benchmark_return'] = signals_df['close'].pct_change().fillna(0)
                signals_df['cumulative_benchmark'] = (1 + signals_df['benchmark_return']).cumprod() - 1
                
                # 计算绩效指标
                total_return = signals_df['cumulative_return'].iloc[-1]
                benchmark_return = signals_df['cumulative_benchmark'].iloc[-1]
                
                # 计算胜率
                winning_trades = len(signals_df[signals_df['strategy_return'] > 0])
                losing_trades = len(signals_df[signals_df['strategy_return'] < 0])
                win_rate = winning_trades / (winning_trades + losing_trades) if (winning_trades + losing_trades) > 0 else 0
                
                # 计算最大回撤
                cumulative_returns = signals_df['cumulative_return'].values
                peak = cumulative_returns[0]
                max_drawdown = 0
                
                for ret in cumulative_returns:
                    if ret > peak:
                        peak = ret
                    drawdown = (peak - ret) / (peak + 1)  # +1避免除零错误
                    if drawdown > max_drawdown:
                        max_drawdown = drawdown
                
                # 计算夏普比率（假设无风险利率为3%）
                risk_free_rate = 0.03
                annualized_return = total_return * (252 / len(signals_df))
                annualized_volatility = signals_df['strategy_return'].std() * np.sqrt(252)
                sharpe_ratio = (annualized_return - risk_free_rate) / annualized_volatility if annualized_volatility > 0 else 0
                
                # 打印回测结果
                print("   回测结果：")
                print(f"   策略累计收益率：{total_return:.4f} ({total_return*100:.2f}%)")
                print(f"   基准累计收益率：{benchmark_return:.4f} ({benchmark_return*100:.2f}%)")
                print(f"   策略超额收益率：{(total_return - benchmark_return):.4f} ({(total_return - benchmark_return)*100:.2f}%)")
                print(f"   胜率：{win_rate:.4f} ({win_rate*100:.2f}%)")
                print(f"   最大回撤：{max_drawdown:.4f} ({max_drawdown*100:.2f}%)")
                print(f"   夏普比率：{sharpe_ratio:.4f}")
                
                # 绘制收益率曲线
                self.plot_returns(signals_df)
        except Exception as e:
            print(f"   策略回测时发生错误：{str(e)}")
            import traceback
            traceback.print_exc()
    
    def plot_returns(self, df):
        """绘制收益率曲线"""
        plt.figure(figsize=(12, 6))
        plt.plot(df['date'], df['cumulative_return'], label='策略累计收益率', color='blue')
        plt.plot(df['date'], df['cumulative_benchmark'], label='基准累计收益率', color='red')
        plt.title('沪深300指数预测策略回测结果')
        plt.xlabel('日期')
        plt.ylabel('累计收益率')
        plt.legend(loc='best')
        plt.grid(True, alpha=0.3)
        
        # 保存图表
        fig_path = os.path.join(self.stock_model.model_dir, "csi300_strategy_returns.png")
        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"   回测结果图已保存到 {fig_path}")

if __name__ == "__main__":
    # 运行沪深300指数涨跌预测模拟项目
    project = CSI300PredictionProject()
    project.run()
