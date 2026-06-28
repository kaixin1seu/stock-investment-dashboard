import pandas as pd
import numpy as np
from datetime import datetime
import os
import sys
from pathlib import Path

# 导入统一日志配置和配置管理
sys.path.append(str(Path(__file__).parent.parent.absolute()))
from utils.logger import processor_logger as logger
from utils.state_manager import get_state_manager
from config import config
from utils.errors import (
    ErrorCode,
    StockQuantException,
    DataProcessingException
)
from utils.cache_utils import cache

class DataProcessor:
    def __init__(self, data_dir=None):
        # 使用配置管理中的数据目录
        if data_dir is None:
            self.data_dir = config.DATA_DIR
        else:
            self.data_dir = data_dir
        # 转换为绝对路径
        self.data_dir = Path(self.data_dir).absolute()
        # 确保数据目录存在
        self.data_dir.mkdir(parents=True, exist_ok=True)
        # 初始化状态管理器
        self.state_manager = get_state_manager()
    
    @cache()
    def load_data(self, symbol):
        """
        加载股票数据
        symbol: 股票代码，如'600000'
        """
        try:
            file_path = self.data_dir / f"stock_{symbol}.csv"
            if not file_path.exists():
                logger.error(f"数据文件 {file_path} 不存在")
                return None
            
            # 加载数据
            df = pd.read_csv(file_path, encoding='utf-8')
            
            # 转换日期格式
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
            
            # 检查日期转换是否成功
            if df['date'].isnull().all():
                logger.error(f"无法解析股票 {symbol} 的日期格式")
                return None
            
            # 移除日期无效的行
            df = df.dropna(subset=['date'])
            
            logger.info(f"成功加载股票 {symbol} 的数据，共 {len(df)} 条记录")
            return df
        except pd.errors.EmptyDataError:
            logger.error(f"股票 {symbol} 的数据文件为空")
            return None
        except pd.errors.ParserError:
            logger.error(f"解析股票 {symbol} 的数据文件失败")
            return None
        except Exception as e:
            logger.error(f"加载股票 {symbol} 的数据失败: {str(e)}")
            return None
    
    @cache()
    def clean_data(self, df):
        """
        数据清洗
        df: 原始股票数据DataFrame
        """
        try:
            logger.info("开始数据清洗...")
            
            # 1. 确保数据按日期排序
            df = df.sort_values('date')
            
            # 2. 检查并处理缺失值
            missing_values = df.isnull().sum()
            logger.info(f"原始数据缺失值情况：\n{missing_values}")
            
            # 检查是否包含关键列
            critical_cols = ['open', 'high', 'low', 'close']
            missing_critical_cols = [col for col in critical_cols if col not in df.columns]
            if missing_critical_cols:
                logger.error(f"数据缺少关键列：{missing_critical_cols}")
                raise DataProcessingException(f"数据缺少关键列：{missing_critical_cols}")
            
            # 只删除关键列（open, high, low, close）有缺失值的行
            df = df.dropna(subset=critical_cols)
            
            if df.empty:
                logger.warning("数据清洗后无有效记录")
                return df
            
            # 对非关键列（volume, amount, change_percent）的缺失值使用前向填充
            non_critical_cols = ['volume', 'amount', 'change_percent']
            for col in non_critical_cols:
                if col in df.columns:
                    df[col] = df[col].fillna(method='ffill').fillna(method='bfill')
            
            # 3. 检查并处理异常值 - 增强版
            # 使用更严格的多方法异常值检测
            logger.info("开始检测并处理异常值...")
            
            # 3.1 基于IQR方法的异常值检测（适用于所有数值列）
            iqr_outliers = {}
            for col in ['open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent']:
                if col in df.columns:
                    # 使用更严格的IQR乘数 (2.0)
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    lower_bound = Q1 - 2.0 * IQR
                    upper_bound = Q3 + 2.0 * IQR
                    
                    # 计算异常值数量
                    outliers = df[(df[col] < lower_bound) | (df[col] > upper_bound)]
                    outliers_count = len(outliers)
                    if outliers_count > 0:
                        iqr_outliers[col] = outliers.index
                        logger.info(f"IQR方法：列 {col} 检测到 {outliers_count} 个异常值")
            
            # 3.2 基于Z-score的异常值检测（适用于近似正态分布的列）
            zscore_outliers = {}
            for col in ['open', 'high', 'low', 'close', 'change_percent']:
                if col in df.columns:
                    # 计算Z-score
                    z_scores = np.abs((df[col] - df[col].mean()) / df[col].std())
                    # 使用3倍标准差作为阈值（更严格）
                    outliers = df[z_scores > 3.5]
                    outliers_count = len(outliers)
                    if outliers_count > 0:
                        zscore_outliers[col] = outliers.index
                        logger.info(f"Z-score方法：列 {col} 检测到 {outliers_count} 个异常值")
            
            # 3.3 基于价格合理性的异常值检测
            price_outliers = []
            # 检查价格逻辑关系
            price_logic_outliers = df[(df['high'] < df['open']) | 
                                      (df['high'] < df['close']) | 
                                      (df['low'] > df['open']) | 
                                      (df['low'] > df['close']) |
                                      (df['close'] <= 0) |
                                      (df['open'] <= 0) |
                                      (df['high'] <= 0) |
                                      (df['low'] <= 0)]
            if not price_logic_outliers.empty:
                price_outliers.extend(price_logic_outliers.index.tolist())
                logger.info(f"价格逻辑检查：检测到 {len(price_logic_outliers)} 个异常值")
            
            # 3.4 基于交易量突变的异常值检测
            volume_outliers = []
            if 'volume' in df.columns:
                # 计算交易量的滚动统计
                df['volume_ma7'] = df['volume'].rolling(window=7).mean()
                df['volume_std7'] = df['volume'].rolling(window=7).std()
                
                # 检测交易量突变（超过5倍标准差）
                volume_spike_outliers = df[df['volume'] > df['volume_ma7'] + 5 * df['volume_std7']]
                if not volume_spike_outliers.empty:
                    volume_outliers.extend(volume_spike_outliers.index.tolist())
                    logger.info(f"交易量突变检测：检测到 {len(volume_spike_outliers)} 个异常值")
                
                # 移除临时列
                df = df.drop(['volume_ma7', 'volume_std7'], axis=1)
            
            # 3.5 合并所有异常值检测结果
            all_outliers = set()
            
            # 合并IQR异常值
            for col, indices in iqr_outliers.items():
                all_outliers.update(indices.tolist())
            
            # 合并Z-score异常值
            for col, indices in zscore_outliers.items():
                all_outliers.update(indices.tolist())
            
            # 合并价格异常值
            all_outliers.update(price_outliers)
            
            # 合并交易量异常值
            all_outliers.update(volume_outliers)
            
            logger.info(f"异常值检测完成，共检测到 {len(all_outliers)} 个异常记录")
            
            # 3.6 处理异常值
            if all_outliers:
                # 对于价格类异常值，使用移动平均值填充
                for col in ['open', 'high', 'low', 'close']:
                    if col in df.columns:
                        # 计算5天移动平均线
                        df[f'{col}_ma5'] = df[col].rolling(window=5, min_periods=3).mean()
                        
                        # 对异常值使用移动平均值填充
                        df.loc[list(all_outliers), col] = df.loc[list(all_outliers), f'{col}_ma5']
                        
                        # 移除临时列
                        df = df.drop(f'{col}_ma5', axis=1)
                
                # 对于交易量和金额异常值，使用前向填充
                for col in ['volume', 'amount']:
                    if col in df.columns:
                        df.loc[list(all_outliers), col] = df[col].shift(1).loc[list(all_outliers)]
                
                # 重新检查并填充任何新产生的缺失值
                df = df.fillna(method='ffill').fillna(method='bfill')
                
                logger.info("异常值处理完成")
            
            # 4. 数据一致性检查与修复
            logger.info("开始数据一致性检查...")
            
            # 4.1 计算实际涨跌幅，修复不一致的数据
            if all(col in df.columns for col in ['open', 'close', 'change_percent']):
                # 计算实际涨跌幅
                actual_change = (df['close'] - df['open']) / df['open'] * 100
                
                # 检测涨跌幅不一致的记录
                change_diff = abs(df['change_percent'] - actual_change)
                inconsistent_change = df[change_diff > 1.0]  # 差异超过1%视为不一致
                
                if not inconsistent_change.empty:
                    logger.info(f"修复 {len(inconsistent_change)} 条涨跌幅不一致的记录")
                    # 使用实际计算的涨跌幅替换
                    df['change_percent'] = actual_change
            
            # 4.2 确保价格在合理范围内
            for col in ['open', 'high', 'low', 'close']:
                if col in df.columns:
                    # 移除价格为0或负数的记录
                    df = df[df[col] > 0]
            
            # 5. 重置索引
            df = df.reset_index(drop=True)
            
            # 6. 确保数据类型正确
            for col in ['open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # 7. 最终数据质量检查
            final_missing = df.isnull().sum().sum()
            if final_missing > 0:
                logger.warning(f"数据清洗后仍有 {final_missing} 个缺失值，已使用填充方法处理")
                df = df.fillna(method='ffill').fillna(method='bfill')
            
            logger.info(f"数据清洗完成，剩余 {len(df)} 条记录")
            return df
        except DataProcessingException:
            raise
        except Exception as e:
            logger.error(f"数据清洗失败: {str(e)}")
            raise DataProcessingException(f"数据清洗失败: {str(e)}") from e
    
    @cache()
    def standardize_data(self, df, columns=None, method='zscore'):
        """
        数据标准化
        df: 输入数据DataFrame
        columns: 需要标准化的列列表，默认为所有数值列
        method: 标准化方法，可选 'zscore' 或 'minmax'
        
        Returns:
            DataFrame: 标准化后的数据
        """
        try:
            logger.info(f"开始数据标准化，方法: {method}")
            
            if df.empty:
                logger.warning("输入数据为空，无法进行标准化")
                return df
            
            # 如果没有指定列，默认使用所有数值列
            if columns is None:
                columns = df.select_dtypes(include=['float64', 'int64']).columns.tolist()
            
            # 排除日期列
            columns = [col for col in columns if col != 'date']
            
            if not columns:
                logger.warning("没有找到需要标准化的数值列")
                return df
            
            df_standardized = df.copy()
            
            # 执行标准化
            for col in columns:
                if col not in df.columns:
                    logger.warning(f"列 {col} 不存在，跳过标准化")
                    continue
                
                if method == 'zscore':
                    # Z-score标准化
                    mean = df[col].mean()
                    std = df[col].std()
                    if std != 0:
                        df_standardized[f'{col}_zscore'] = (df[col] - mean) / std
                    else:
                        df_standardized[f'{col}_zscore'] = 0.0
                elif method == 'minmax':
                    # Min-Max标准化
                    min_val = df[col].min()
                    max_val = df[col].max()
                    if max_val != min_val:
                        df_standardized[f'{col}_minmax'] = (df[col] - min_val) / (max_val - min_val)
                    else:
                        df_standardized[f'{col}_minmax'] = 0.0
                else:
                    logger.error(f"不支持的标准化方法: {method}")
                    return df
            
            logger.info("数据标准化完成")
            return df_standardized
        except Exception as e:
            logger.error(f"数据标准化失败: {str(e)}")
            raise DataProcessingException(f"数据标准化失败: {str(e)}") from e
    
    @cache()
    def normalize_data(self, df, columns=None, method='l1'):
        """
        数据归一化
        df: 输入数据DataFrame
        columns: 需要归一化的列列表，默认为所有数值列
        method: 归一化方法，可选 'l1' 或 'l2'
        
        Returns:
            DataFrame: 归一化后的数据
        """
        try:
            logger.info(f"开始数据归一化，方法: {method}")
            
            if df.empty:
                logger.warning("输入数据为空，无法进行归一化")
                return df
            
            # 如果没有指定列，默认使用所有数值列
            if columns is None:
                columns = df.select_dtypes(include=['float64', 'int64']).columns.tolist()
            
            # 排除日期列
            columns = [col for col in columns if col != 'date']
            
            if not columns:
                logger.warning("没有找到需要归一化的数值列")
                return df
            
            df_normalized = df.copy()
            
            # 执行归一化
            for col in columns:
                if col not in df.columns:
                    logger.warning(f"列 {col} 不存在，跳归一化")
                    continue
                
                if method == 'l1':
                    # L1归一化（曼哈顿距离）
                    l1_norm = df[col].abs().sum()
                    if l1_norm != 0:
                        df_normalized[f'{col}_l1'] = df[col] / l1_norm
                    else:
                        df_normalized[f'{col}_l1'] = 0.0
                elif method == 'l2':
                    # L2归一化（欧几里得距离）
                    l2_norm = np.sqrt((df[col] ** 2).sum())
                    if l2_norm != 0:
                        df_normalized[f'{col}_l2'] = df[col] / l2_norm
                    else:
                        df_normalized[f'{col}_l2'] = 0.0
                else:
                    logger.error(f"不支持的归一化方法: {method}")
                    return df
            
            logger.info("数据归一化完成")
            return df_normalized
        except Exception as e:
            logger.error(f"数据归一化失败: {str(e)}")
            raise DataProcessingException(f"数据归一化失败: {str(e)}") from e
    
    @cache()
    def generate_features(self, df, look_back=5):
        """
        生成特征工程
        df: 输入数据DataFrame
        look_back: 回看周期，用于生成滞后特征
        
        Returns:
            DataFrame: 包含新特征的数据
        """
        try:
            logger.info(f"开始特征工程，回看周期: {look_back}")
            
            if df.empty:
                logger.warning("输入数据为空，无法进行特征工程")
                return df
            
            df_features = df.copy()
            
            # 1. 价格相关特征
            if 'close' in df.columns:
                # 计算价格变化率
                df_features['close_pct_change'] = df['close'].pct_change() * 100
                df_features['close_pct_change'] = df_features['close_pct_change'].fillna(0)
                
                # 计算价格波动率（滚动标准差）
                df_features['close_volatility_5d'] = df['close'].rolling(window=5).std()
                df_features['close_volatility_10d'] = df['close'].rolling(window=10).std()
                
                # 计算价格动量
                df_features['close_momentum_5d'] = df['close'] / df['close'].shift(5) - 1
                df_features['close_momentum_10d'] = df['close'] / df['close'].shift(10) - 1
            
            # 2. 成交量相关特征
            if 'volume' in df.columns:
                # 成交量变化率
                df_features['volume_pct_change'] = df['volume'].pct_change() * 100
                df_features['volume_pct_change'] = df_features['volume_pct_change'].fillna(0)
                
                # 成交量平滑
                df_features['volume_smooth'] = df['volume'].rolling(window=3).mean()
            
            # 3. 生成滞后特征
            lag_columns = ['close', 'open', 'high', 'low', 'volume']
            for col in lag_columns:
                if col in df.columns:
                    for i in range(1, look_back + 1):
                        df_features[f'{col}_lag_{i}'] = df[col].shift(i)
            
            # 4. 生成滚动统计特征
            rolling_columns = ['close', 'volume']
            for col in rolling_columns:
                if col in df.columns:
                    # 滚动平均值
                    df_features[f'{col}_rolling_mean_3d'] = df[col].rolling(window=3).mean()
                    df_features[f'{col}_rolling_mean_7d'] = df[col].rolling(window=7).mean()
                    
                    # 滚动标准差
                    df_features[f'{col}_rolling_std_3d'] = df[col].rolling(window=3).std()
                    df_features[f'{col}_rolling_std_7d'] = df[col].rolling(window=7).std()
                    
                    # 滚动最大值和最小值
                    df_features[f'{col}_rolling_max_3d'] = df[col].rolling(window=3).max()
                    df_features[f'{col}_rolling_min_3d'] = df[col].rolling(window=3).min()
            
            # 5. 时间特征
            df_features['day_of_week'] = df['date'].dt.dayofweek
            df_features['month'] = df['date'].dt.month
            df_features['quarter'] = df['date'].dt.quarter
            df_features['is_month_end'] = df['date'].dt.is_month_end.astype(int)
            df_features['is_month_start'] = df['date'].dt.is_month_start.astype(int)
            
            # 6. 处理缺失值
            df_features = df_features.fillna(method='bfill').fillna(method='ffill').fillna(0)
            
            logger.info("特征工程完成")
            return df_features
        except Exception as e:
            logger.error(f"特征工程失败: {str(e)}")
            raise DataProcessingException(f"特征工程失败: {str(e)}") from e
    
    @cache()
    def smooth_time_series(self, df, columns=None, method='sma', window=5):
        """
        时间序列平滑
        df: 输入数据DataFrame
        columns: 需要平滑的列列表，默认为所有数值列
        method: 平滑方法，可选 'sma'（简单移动平均）、'ema'（指数移动平均）或 'wma'（加权移动平均）
        window: 平滑窗口大小
        
        Returns:
            DataFrame: 平滑后的数据
        """
        try:
            logger.info(f"开始时间序列平滑，方法: {method}，窗口大小: {window}")
            
            if df.empty:
                logger.warning("输入数据为空，无法进行时间序列平滑")
                return df
            
            # 如果没有指定列，默认使用所有数值列
            if columns is None:
                columns = df.select_dtypes(include=['float64', 'int64']).columns.tolist()
            
            # 排除日期列
            columns = [col for col in columns if col != 'date']
            
            if not columns:
                logger.warning("没有找到需要平滑的数值列")
                return df
            
            df_smoothed = df.copy()
            
            # 执行平滑
            for col in columns:
                if col not in df.columns:
                    logger.warning(f"列 {col} 不存在，跳过平滑")
                    continue
                
                if method == 'sma':
                    # 简单移动平均
                    df_smoothed[f'{col}_sma_{window}'] = df[col].rolling(window=window).mean().fillna(method='bfill')
                elif method == 'ema':
                    # 指数移动平均
                    df_smoothed[f'{col}_ema_{window}'] = df[col].ewm(span=window, adjust=False).mean().fillna(method='bfill')
                elif method == 'wma':
                    # 加权移动平均
                    weights = np.arange(1, window + 1)
                    df_smoothed[f'{col}_wma_{window}'] = df[col].rolling(window=window).apply(lambda x: np.dot(x, weights) / weights.sum(), raw=True).fillna(method='bfill')
                else:
                    logger.error(f"不支持的平滑方法: {method}")
                    return df
            
            logger.info("时间序列平滑完成")
            return df_smoothed
        except Exception as e:
            logger.error(f"时间序列平滑失败: {str(e)}")
            raise DataProcessingException(f"时间序列平滑失败: {str(e)}") from e
    
    @cache()
    def calculate_technical_indicators(self, df):
        """
        计算技术指标
        df: 清洗后的股票数据DataFrame
        """
        try:
            logger.info("开始计算技术指标...")
            
            if df.empty:
                logger.warning("输入数据为空，无法计算技术指标")
                return df
            
            # 检查是否包含必要列
            if 'close' not in df.columns:
                logger.error("数据缺少close列，无法计算技术指标")
                raise DataProcessingException("数据缺少close列，无法计算技术指标")
            
            # 1. 移动平均线（MA）
            try:
                df['MA5'] = df['close'].rolling(window=5).mean().fillna(method='bfill')
                df['MA10'] = df['close'].rolling(window=10).mean().fillna(method='bfill')
                df['MA20'] = df['close'].rolling(window=20).mean().fillna(method='bfill')
                df['MA60'] = df['close'].rolling(window=60).mean().fillna(method='bfill')
            except Exception as e:
                logger.error(f"计算移动平均线指标失败: {str(e)}")
            
            # 2. 指数移动平均线（EMA）
            try:
                df['EMA5'] = df['close'].ewm(span=5, adjust=False).mean().fillna(method='bfill')
                df['EMA10'] = df['close'].ewm(span=10, adjust=False).mean().fillna(method='bfill')
            except Exception as e:
                logger.error(f"计算指数移动平均线指标失败: {str(e)}")
            
            # 3. 相对强弱指标（RSI）
            try:
                delta = df['close'].diff()
                gain = delta.where(delta > 0, 0)
                loss = -delta.where(delta < 0, 0)
                
                # 使用平滑移动平均（RMA）计算RSI
                avg_gain = gain.rolling(window=14).mean()
                avg_loss = loss.rolling(window=14).mean()
                
                # 避免除零错误
                rs = np.where(avg_loss == 0, 0, avg_gain / avg_loss)
                df['RSI'] = 100 - (100 / (1 + rs))
                df['RSI'] = df['RSI'].fillna(method='bfill')
            except Exception as e:
                logger.error(f"计算RSI指标失败: {str(e)}")
                df['RSI'] = 50.0  # 默认值
            
            # 4. MACD指标
            try:
                df['MACD_short'] = df['close'].ewm(span=12, adjust=False).mean().fillna(method='bfill')
                df['MACD_long'] = df['close'].ewm(span=26, adjust=False).mean().fillna(method='bfill')
                df['MACD'] = df['MACD_short'] - df['MACD_long']
                df['MACD_signal'] = df['MACD'].ewm(span=9, adjust=False).mean().fillna(method='bfill')
                df['MACD_hist'] = df['MACD'] - df['MACD_signal']
            except Exception as e:
                logger.error(f"计算MACD指标失败: {str(e)}")
                df['MACD'] = 0.0
                df['MACD_signal'] = 0.0
                df['MACD_hist'] = 0.0
            
            # 5. 布林带（BOLL）
            try:
                df['BOLL_mid'] = df['close'].rolling(window=20).mean().fillna(method='bfill')
                df['BOLL_std'] = df['close'].rolling(window=20).std().fillna(method='bfill')
                df['BOLL_upper'] = df['BOLL_mid'] + 2 * df['BOLL_std']
                df['BOLL_lower'] = df['BOLL_mid'] - 2 * df['BOLL_std']
            except Exception as e:
                logger.error(f"计算布林带指标失败: {str(e)}")
                df['BOLL_mid'] = df['close']
                df['BOLL_upper'] = df['close'] * 1.05
                df['BOLL_lower'] = df['close'] * 0.95
            
            # 6. 成交量相关指标
            if 'volume' in df.columns:
                try:
                    df['VOL_MA5'] = df['volume'].rolling(window=5).mean().fillna(method='bfill')
                    df['VOL_MA10'] = df['volume'].rolling(window=10).mean().fillna(method='bfill')
                except Exception as e:
                    logger.error(f"计算成交量指标失败: {str(e)}")
            
            # 7. 价格变化率
            df['PCT_change'] = df['close'].pct_change() * 100
            df['PCT_change'] = df['PCT_change'].fillna(0)  # 首日涨跌幅为0
            
            # 8. 处理所有NaN值，确保输出数据完整性
            df = df.fillna(method='bfill').fillna(method='ffill')
            
            logger.info("技术指标计算完成")
            return df
        except DataProcessingException:
            raise
        except Exception as e:
            logger.error(f"计算技术指标失败: {str(e)}")
            raise DataProcessingException(f"计算技术指标失败: {str(e)}") from e
    
    @cache()
    def evaluate_data_quality(self, df):
        """
        评估数据质量，包含完整性、准确性、一致性指标
        df: 股票数据DataFrame
        
        Returns:
            dict: 数据质量评估结果
        """
        try:
            logger.info("开始评估数据质量...")
            
            if df.empty:
                logger.warning("输入数据为空，数据质量评估失败")
                return {
                    'status': 'failed',
                    'message': '输入数据为空',
                    'metrics': {
                        'completeness': 0.0,
                        'accuracy': 0.0,
                        'consistency': 0.0,
                        'timeliness': 0.0
                    },
                    'score': 0.0
                }
            
            # 1. 完整性评估
            total_cells = df.shape[0] * df.shape[1]
            missing_cells = df.isnull().sum().sum()
            completeness = (1 - missing_cells / total_cells) * 100
            
            # 关键列完整性
            critical_cols = ['open', 'high', 'low', 'close', 'date']
            critical_missing = df[critical_cols].isnull().sum().sum()
            critical_total = len(critical_cols) * df.shape[0]
            critical_completeness = (1 - critical_missing / critical_total) * 100
            
            # 2. 准确性评估
            # 检查价格合理性（最高价 >= 收盘价/开盘价 >= 最低价）
            valid_price_rows = ((df['high'] >= df['close']) & 
                              (df['high'] >= df['open']) & 
                              (df['low'] <= df['close']) & 
                              (df['low'] <= df['open']) & 
                              (df['close'] > 0) & 
                              (df['open'] > 0)).sum()
            price_accuracy = (valid_price_rows / df.shape[0]) * 100
            
            # 检查成交量合理性（成交量 >= 0）
            valid_volume_rows = (df['volume'] >= 0).sum()
            volume_accuracy = (valid_volume_rows / df.shape[0]) * 100
            
            accuracy = (price_accuracy + volume_accuracy) / 2
            
            # 3. 一致性评估
            # 检查日期连续性
            df_sorted = df.sort_values('date')
            date_diff = df_sorted['date'].diff().dropna()
            expected_diff = pd.Timedelta(days=1)
            consistent_dates = (date_diff <= expected_diff * 3).sum()  # 允许最多3天的间隔
            date_consistency = (consistent_dates / len(date_diff)) * 100
            
            # 检查数据类型一致性
            numeric_cols = ['open', 'high', 'low', 'close', 'volume', 'amount', 'change_percent']
            valid_dtypes = True
            for col in numeric_cols:
                if col in df.columns:
                    if not pd.api.types.is_numeric_dtype(df[col]):
                        valid_dtypes = False
                        break
            dtype_consistency = 100.0 if valid_dtypes else 0.0
            
            consistency = (date_consistency + dtype_consistency) / 2
            
            # 4. 时效性评估
            latest_date = df['date'].max()
            current_date = datetime.now()
            days_since_latest = (current_date - latest_date).days
            timeliness = max(0, 100 - min(days_since_latest * 2, 100))  # 每天扣2分，最多扣100分
            
            # 5. 计算综合得分
            score = (completeness * 0.3 + accuracy * 0.3 + consistency * 0.2 + timeliness * 0.2)
            
            # 生成质量报告
            quality_report = {
                'status': 'success',
                'message': '数据质量评估完成',
                'metrics': {
                    'completeness': {
                        'overall': round(completeness, 2),
                        'critical_columns': round(critical_completeness, 2),
                        'missing_cells': int(missing_cells),
                        'total_cells': int(total_cells)
                    },
                    'accuracy': {
                        'overall': round(accuracy, 2),
                        'price_accuracy': round(price_accuracy, 2),
                        'volume_accuracy': round(volume_accuracy, 2)
                    },
                    'consistency': {
                        'overall': round(consistency, 2),
                        'date_consistency': round(date_consistency, 2),
                        'dtype_consistency': round(dtype_consistency, 2)
                    },
                    'timeliness': {
                        'overall': round(timeliness, 2),
                        'latest_date': latest_date.strftime('%Y-%m-%d'),
                        'days_since_latest': days_since_latest
                    }
                },
                'score': round(score, 2),
                'grade': self._get_quality_grade(score),
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info(f"数据质量评估完成，综合得分: {quality_report['score']}, 等级: {quality_report['grade']}")
            return quality_report
        except Exception as e:
            logger.error(f"数据质量评估失败: {str(e)}")
            raise DataProcessingException(f"数据质量评估失败: {str(e)}") from e
    
    def _get_quality_grade(self, score):
        """
        根据数据质量得分获取等级
        score: 数据质量综合得分
        
        Returns:
            str: 质量等级 (A+, A, B, C, D, F)
        """
        if score >= 95:
            return 'A+'
        elif score >= 90:
            return 'A'
        elif score >= 80:
            return 'B'
        elif score >= 70:
            return 'C'
        elif score >= 60:
            return 'D'
        else:
            return 'F'
    
    def generate_quality_report(self, symbol):
        """
        生成股票数据质量报告
        symbol: 股票代码
        
        Returns:
            dict: 数据质量报告
        """
        try:
            logger.info(f"开始生成股票 {symbol} 的数据质量报告...")
            
            # 加载原始数据
            raw_df = self.load_data(symbol)
            if raw_df is None:
                logger.error(f"无法加载股票 {symbol} 的原始数据")
                return None
            
            # 生成原始数据质量报告
            raw_quality = self.evaluate_data_quality(raw_df)
            
            # 加载处理后的数据
            processed_file_path = os.path.join(self.data_dir, f"processed_stock_{symbol}.csv")
            if os.path.exists(processed_file_path):
                processed_df = pd.read_csv(processed_file_path, encoding='utf-8')
                processed_df['date'] = pd.to_datetime(processed_df['date'], errors='coerce')
                processed_quality = self.evaluate_data_quality(processed_df)
            else:
                processed_quality = None
            
            # 生成综合报告
            report = {
                'symbol': symbol,
                'timestamp': datetime.now().isoformat(),
                'raw_data_quality': raw_quality,
                'processed_data_quality': processed_quality,
                'summary': {
                    'symbol': symbol,
                    'raw_data_score': raw_quality['score'],
                    'processed_data_score': processed_quality['score'] if processed_quality else None,
                    'recommendation': self._get_quality_recommendation(raw_quality)
                }
            }
            
            logger.info(f"股票 {symbol} 的数据质量报告生成完成")
            return report
        except Exception as e:
            logger.error(f"生成数据质量报告失败: {str(e)}")
            return None
    
    def monitor_data_quality(self, symbols=None, generate_report=True):
        """
        监控数据质量，定期检查并生成报告
        symbols: 股票代码列表，如不提供则检查所有股票
        generate_report: 是否生成综合报告
        
        Returns:
            dict: 数据质量监控结果
        """
        try:
            logger.info("开始执行数据质量监控...")
            
            # 获取所有股票代码
            if symbols is None:
                # 从数据目录获取所有股票代码
                symbols = []
                for filename in os.listdir(self.data_dir):
                    if filename.startswith('stock_') and filename.endswith('.csv'):
                        symbol = filename[6:-4]  # 提取股票代码
                        symbols.append(symbol)
            
            if not symbols:
                logger.warning("没有找到需要监控的股票数据")
                return None
            
            # 监控结果
            monitoring_results = {
                'timestamp': datetime.now().isoformat(),
                'total_symbols': len(symbols),
                'results': {},
                'summary': {
                    'high_quality_count': 0,  # A+ 和 A 等级
                    'medium_quality_count': 0,  # B 和 C 等级
                    'low_quality_count': 0,     # D 和 F 等级
                    'average_score': 0.0
                }
            }
            
            # 监控每个股票的数据质量
            total_score = 0
            for symbol in symbols:
                logger.info(f"监控股票 {symbol} 的数据质量...")
                
                # 生成质量报告
                quality_report = self.generate_quality_report(symbol)
                if quality_report:
                    monitoring_results['results'][symbol] = quality_report
                    
                    # 更新统计信息
                    raw_score = quality_report['raw_data_quality']['score']
                    total_score += raw_score
                    
                    grade = quality_report['raw_data_quality']['grade']
                    if grade in ['A+', 'A']:
                        monitoring_results['summary']['high_quality_count'] += 1
                    elif grade in ['B', 'C']:
                        monitoring_results['summary']['medium_quality_count'] += 1
                    else:
                        monitoring_results['summary']['low_quality_count'] += 1
            
            # 计算平均分数
            if symbols:
                monitoring_results['summary']['average_score'] = round(total_score / len(symbols), 2)
            
            # 生成质量警报
            self._generate_quality_alerts(monitoring_results)
            
            logger.info(f"数据质量监控完成，共检查 {len(symbols)} 个股票")
            logger.info(f"数据质量统计：高质量 {monitoring_results['summary']['high_quality_count']} 个，中质量 {monitoring_results['summary']['medium_quality_count']} 个，低质量 {monitoring_results['summary']['low_quality_count']} 个")
            logger.info(f"平均数据质量分数：{monitoring_results['summary']['average_score']}")
            
            return monitoring_results
        except Exception as e:
            logger.error(f"数据质量监控失败: {str(e)}")
            raise DataProcessingException(f"数据质量监控失败: {str(e)}") from e
    
    def _generate_quality_alerts(self, monitoring_results):
        """
        生成数据质量警报
        monitoring_results: 监控结果
        """
        try:
            logger.info("开始生成数据质量警报...")
            
            # 生成警报列表
            alerts = []
            
            # 检查整体数据质量
            avg_score = monitoring_results['summary']['average_score']
            if avg_score < 70:
                alerts.append({
                    'level': 'high',
                    'message': f"系统整体数据质量较低，平均分数为 {avg_score}，建议立即检查数据采集和处理流程",
                    'timestamp': datetime.now().isoformat()
                })
            elif avg_score < 80:
                alerts.append({
                    'level': 'medium',
                    'message': f"系统整体数据质量一般，平均分数为 {avg_score}，建议优化数据处理流程",
                    'timestamp': datetime.now().isoformat()
                })
            
            # 检查单个股票数据质量
            for symbol, report in monitoring_results['results'].items():
                raw_score = report['raw_data_quality']['score']
                if raw_score < 60:
                    alerts.append({
                        'level': 'high',
                        'message': f"股票 {symbol} 的数据质量严重不合格，分数为 {raw_score}，建议重新采集数据",
                        'timestamp': datetime.now().isoformat(),
                        'symbol': symbol
                    })
                elif raw_score < 70:
                    alerts.append({
                        'level': 'medium',
                        'message': f"股票 {symbol} 的数据质量较差，分数为 {raw_score}，建议优化数据处理",
                        'timestamp': datetime.now().isoformat(),
                        'symbol': symbol
                    })
            
            # 记录警报
            if alerts:
                logger.info(f"生成 {len(alerts)} 条数据质量警报")
                for alert in alerts:
                    if alert['level'] == 'high':
                        logger.error(f"[高优先级警报] {alert['message']}")
                    elif alert['level'] == 'medium':
                        logger.warning(f"[中优先级警报] {alert['message']}")
                    else:
                        logger.info(f"[低优先级警报] {alert['message']}")
            else:
                logger.info("未发现数据质量问题")
            
            return alerts
        except Exception as e:
            logger.error(f"生成数据质量警报失败: {str(e)}")
            return []
    
    def create_data_improvement_plan(self, monitoring_results):
        """
        根据监控结果创建数据质量改进计划
        monitoring_results: 监控结果
        
        Returns:
            dict: 数据质量改进计划
        """
        try:
            logger.info("开始创建数据质量改进计划...")
            
            # 分析问题
            improvement_plan = {
                'timestamp': datetime.now().isoformat(),
                'summary': monitoring_results['summary'],
                'problems': [],
                'actions': []
            }
            
            # 识别主要问题
            avg_score = monitoring_results['summary']['average_score']
            low_quality_count = monitoring_results['summary']['low_quality_count']
            
            if avg_score < 70:
                improvement_plan['problems'].append({
                    'id': 'P001',
                    'description': '系统整体数据质量较低',
                    'severity': 'high',
                    'impact': '影响所有模型训练和分析结果',
                    'root_cause': '可能是数据采集流程存在问题，或者数据清洗不够严格'
                })
            
            if low_quality_count > 0:
                improvement_plan['problems'].append({
                    'id': 'P002',
                    'description': f'{low_quality_count} 个股票的数据质量不合格',
                    'severity': 'medium',
                    'impact': '影响特定股票的分析结果',
                    'root_cause': '可能是这些股票的数据来源不稳定或者数据格式不一致'
                })
            
            # 制定改进措施
            if 'P001' in [p['id'] for p in improvement_plan['problems']]:
                improvement_plan['actions'].append({
                    'id': 'A001',
                    'description': '优化数据采集流程',
                    'priority': 'high',
                    'responsible': '数据团队',
                    'timeline': '7天',
                    'expected_outcome': '提高数据完整性和准确性'
                })
                
                improvement_plan['actions'].append({
                    'id': 'A002',
                    'description': '增强数据清洗算法',
                    'priority': 'high',
                    'responsible': '开发团队',
                    'timeline': '5天',
                    'expected_outcome': '减少异常值和不一致数据'
                })
            
            if 'P002' in [p['id'] for p in improvement_plan['problems']]:
                improvement_plan['actions'].append({
                    'id': 'A003',
                    'description': '重新采集低质量股票的数据',
                    'priority': 'medium',
                    'responsible': '数据团队',
                    'timeline': '3天',
                    'expected_outcome': '提高低质量股票的数据质量'
                })
            
            # 为每个低质量股票制定具体措施
            for symbol, report in monitoring_results['results'].items():
                raw_score = report['raw_data_quality']['score']
                if raw_score < 70:
                    improvement_plan['actions'].append({
                        'id': f'A004_{symbol}',
                        'description': f'优化股票 {symbol} 的数据处理流程',
                        'priority': 'medium',
                        'responsible': '开发团队',
                        'timeline': '2天',
                        'expected_outcome': f'提高股票 {symbol} 的数据质量分数至80以上'
                    })
            
            logger.info("数据质量改进计划创建完成")
            return improvement_plan
        except Exception as e:
            logger.error(f"创建数据质量改进计划失败: {str(e)}")
            raise DataProcessingException(f"创建数据质量改进计划失败: {str(e)}") from e
    
    def _get_quality_recommendation(self, quality_report):
        """
        根据数据质量报告生成改进建议
        quality_report: 数据质量评估结果
        
        Returns:
            str: 改进建议
        """
        score = quality_report['score']
        
        if score >= 90:
            return "数据质量优秀，建议保持当前数据采集和处理流程"
        elif score >= 80:
            return "数据质量良好，建议定期监控数据质量变化"
        elif score >= 70:
            return "数据质量一般，建议增强数据清洗和验证机制"
        elif score >= 60:
            return "数据质量较差，建议优化数据采集流程，增强数据清洗"
        else:
            return "数据质量严重不合格，建议重新采集数据并优化处理流程"
    
    def process_data(self, symbol, task_id=None):
        """
        完整的数据处理流程，支持断点续传
        symbol: 股票代码，如'600000'
        task_id: 任务ID，用于断点续传
        """
        try:
            # 输入验证：确保symbol是合法的股票代码格式
            if not isinstance(symbol, str):
                error_msg = f"无效的股票代码类型：{type(symbol).__name__}，必须是字符串"
                logger.error(error_msg)
                if task_id:
                    self.state_manager.fail_task(task_id, error_message=error_msg)
                raise DataProcessingException(error_msg)
            
            if len(symbol) != 6:
                error_msg = f"无效的股票代码长度：{len(symbol)}，必须是6位数字字符串"
                logger.error(error_msg)
                if task_id:
                    self.state_manager.fail_task(task_id, error_message=error_msg)
                raise DataProcessingException(error_msg)
            
            # 输入验证：确保symbol只包含数字
            if not symbol.isdigit():
                error_msg = f"无效的股票代码：{symbol}，必须只包含数字"
                logger.error(error_msg)
                if task_id:
                    self.state_manager.fail_task(task_id, error_message=error_msg)
                raise DataProcessingException(error_msg)
            
            # 输入验证：确保symbol是合法的交易所代码
            valid_exchange_prefixes = ['60', '00', '30']
            if not any(symbol.startswith(prefix) for prefix in valid_exchange_prefixes):
                logger.warning(f"股票代码 {symbol} 可能不是A股代码（A股代码以60、00或30开头）")
            
            # 恢复任务状态（如果提供了task_id）
            if task_id:
                try:
                    state_data = self.state_manager.load_state(task_id)
                    if state_data:
                        logger.info(f"恢复数据处理任务：{task_id}")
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
                            task_type="data_processing",
                            status="running",
                            progress=0.0,
                            current_step="start",
                            context={"symbol": symbol}
                        )
                except Exception as e:
                    error_msg = f"恢复任务状态失败：{str(e)}"
                    logger.error(error_msg)
                    # 创建新任务
                    task_id = self.state_manager.generate_task_id()
                    self.state_manager.save_state(
                        task_id=task_id,
                        task_type="data_processing",
                        status="running",
                        progress=0.0,
                        current_step="start",
                        context={"symbol": symbol}
                    )
            else:
                # 没有提供task_id，创建新任务
                task_id = self.state_manager.generate_task_id()
                self.state_manager.save_state(
                    task_id=task_id,
                    task_type="data_processing",
                    status="running",
                    progress=0.0,
                    current_step="start",
                    context={"symbol": symbol}
                )
            
            # 1. 加载数据
            self.state_manager.update_state(task_id, progress=0.2, current_step="loading_data")
            df = self.load_data(symbol)
            if df is None:
                error_msg = f"无法加载股票 {symbol} 的原始数据"
                logger.error(error_msg)
                self.state_manager.fail_task(task_id, error_message=error_msg)
                raise DataProcessingException(error_msg)
            
            # 2. 数据质量评估
            self.state_manager.update_state(task_id, progress=0.3, current_step="evaluating_data_quality")
            quality_report = self.evaluate_data_quality(df)
            logger.info(f"数据质量评估完成，得分: {quality_report['score']}, 等级: {quality_report['grade']}")
            
            # 3. 数据清洗
            self.state_manager.update_state(task_id, progress=0.5, current_step="cleaning_data")
            df = self.clean_data(df)
            if df is None or df.empty:
                error_msg = f"数据清洗后无有效数据"
                logger.error(error_msg)
                self.state_manager.fail_task(task_id, error_message=error_msg)
                raise DataProcessingException(error_msg)
            
            # 4. 计算技术指标
            self.state_manager.update_state(task_id, progress=0.7, current_step="calculating_indicators")
            df = self.calculate_technical_indicators(df)
            if df is None or df.empty:
                error_msg = f"计算技术指标后无有效数据"
                logger.error(error_msg)
                self.state_manager.fail_task(task_id, error_message=error_msg)
                raise DataProcessingException(error_msg)
            
            # 5. 保存处理后的数据
            self.state_manager.update_state(task_id, progress=0.9, current_step="saving_data")
            processed_file_path = self.data_dir / f"processed_stock_{symbol}.csv"
            
            try:
                df.to_csv(processed_file_path, index=False, encoding='utf-8')
                logger.info(f"数据处理完成，处理后的数据已保存到 {processed_file_path}")
            except IOError as e:
                error_msg = f"保存处理后的数据失败：{str(e)}"
                logger.error(error_msg)
                self.state_manager.fail_task(task_id, error_message=error_msg)
                raise DataProcessingException(error_msg) from e
            
            # 6. 生成最终数据质量报告
            try:
                final_quality_report = self.generate_quality_report(symbol)
            except Exception as e:
                logger.warning(f"生成数据质量报告失败：{str(e)}")
                final_quality_report = None
            
            # 标记任务完成
            self.state_manager.complete_task(task_id, results={
                "status": "success", 
                "file_path": processed_file_path,
                "quality_report": final_quality_report,
                "records_count": len(df)
            })
            return df
        except DataProcessingException:
            # 已处理的数据处理异常，直接传播
            raise
        except Exception as e:
            error_msg = f"数据处理失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            # 更新任务状态为失败
            if task_id:
                self.state_manager.fail_task(task_id, error_message=error_msg)
            # 转换为DataProcessingException重新抛出
            raise DataProcessingException(error_msg) from e

if __name__ == "__main__":
    # 测试代码
    processor = DataProcessor()
    df = processor.process_data('600000')
    if df is not None:
        print("\n处理后的数据预览：")
        print(df.tail())
