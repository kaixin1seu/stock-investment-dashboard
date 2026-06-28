import pandas as pd
import numpy as np
import glob
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.svm import SVR, SVC
from sklearn.metrics import (
    mean_squared_error, r2_score, 
    accuracy_score, precision_score, recall_score, 
    f1_score, roc_auc_score, classification_report, 
    confusion_matrix
)
from sklearn.preprocessing import StandardScaler, LabelEncoder
import matplotlib.pyplot as plt
import os
import sys
from datetime import datetime, timedelta
import joblib
from sklearn.feature_selection import SelectKBest, f_regression, f_classif
from scipy.optimize import minimize
from scipy.stats import norm
from collections import deque

# 导入统一日志配置和配置管理
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.logger import model_logger as logger
from config import config

class StockModel:
    def __init__(self, data_dir=None, model_dir=None):
        # 使用配置管理替代硬编码路径
        self.data_dir = data_dir if data_dir else config.DATA_DIR
        self.model_dir = model_dir if model_dir else config.MODEL_SAVE_DIR
        
        # 设置中文显示
        plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
        plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号
        
        # 模型保存路径
        self.model_save_dir = os.path.join(self.model_dir, "saved_models")
        os.makedirs(self.model_save_dir, exist_ok=True)
        
        # 初始化状态管理器
        from utils.state_manager import get_state_manager
        self.state_manager = get_state_manager()
    
    def load_processed_data(self, symbol):
        """
        加载处理后的数据
        symbol: 股票代码，如'600000'
        """
        file_path = os.path.join(self.data_dir, f"processed_stock_{symbol}.csv")
        if not os.path.exists(file_path):
            logger.error(f"处理后的数据文件 {file_path} 不存在")
            return None
        
        # 加载数据
        df = pd.read_csv(file_path, encoding='utf-8')
        
        # 转换日期格式
        df['date'] = pd.to_datetime(df['date'])
        
        logger.info(f"成功加载处理后的股票 {symbol} 数据，共 {len(df)} 条记录")
        return df
    
    def check_data_sufficiency(self, df, model_type='linear', task_type='regression'):
        """
        检查数据量是否足够进行模型训练
        df: 处理后的股票数据DataFrame
        model_type: 模型类型
        task_type: 任务类型，可选 'regression' 或 'classification'
        
        Returns:
            bool: 数据量是否足够
            int: 当前数据量
            int: 建议最小数据量
            dict: 建议的模型参数调整（针对小数据集）
        """
        # 定义不同模型和任务类型所需的最小数据量阈值
        min_data_requirements = {
            'regression': {
                'linear': 50,          # 线性回归至少需要50条记录
                'random_forest': 100,   # 随机森林至少需要100条记录
                'svr': 80              # SVR至少需要80条记录
            },
            'classification': {
                'logistic_regression': 50,          # 逻辑回归至少需要50条记录
                'random_forest': 100,               # 随机森林分类至少需要100条记录
                'svc': 80                          # SVC至少需要80条记录
            }
        }
        
        # 针对小数据集的参数调整建议
        small_data_params = {
            'regression': {
                'linear': {},  # 线性回归对小数据集天然适应，不需要特殊调整
                'random_forest': {
                    'n_estimators': 50,  # 减少树的数量
                    'max_depth': 5,      # 限制树的深度，防止过拟合
                    'min_samples_split': 5,  # 增加最小分裂样本数
                    'min_samples_leaf': 3   # 增加最小叶子节点样本数
                },
                'svr': {
                    'C': 1,        # 减小正则化参数
                    'gamma': 0.1,  # 调整核函数参数
                    'epsilon': 0.2 # 增加允许的误差范围
                }
            },
            'classification': {
                'logistic_regression': {
                    'C': 0.1,      # 增加正则化强度
                    'solver': 'liblinear'  # 使用适合小数据集的求解器
                },
                'random_forest': {
                    'n_estimators': 50,  # 减少树的数量
                    'max_depth': 5,      # 限制树的深度
                    'min_samples_split': 5,  # 增加最小分裂样本数
                    'min_samples_leaf': 3   # 增加最小叶子节点样本数
                },
                'svc': {
                    'C': 1,        # 减小正则化参数
                    'gamma': 0.1,  # 调整核函数参数
                    'kernel': 'linear'  # 线性核适合小数据集
                }
            }
        }
        
        current_size = len(df)
        
        # 获取当前模型类型的最小数据量要求
        try:
            min_required = min_data_requirements[task_type][model_type]
        except KeyError:
            # 如果模型类型不在定义中，使用默认值
            min_required = 100
        
        # 检查数据量是否足够
        is_sufficient = current_size >= min_required
        
        if not is_sufficient:
            logger.warning(f"数据量不足！当前数据量：{current_size} 条，建议最小数据量：{min_required} 条")
            logger.warning(f"对于 {model_type} {task_type} 模型，将自动调整参数以适应小数据集")
            
            # 返回针对小数据集的参数调整建议
            return is_sufficient, current_size, min_required, small_data_params[task_type][model_type]
        
        return is_sufficient, current_size, min_required, {}
    
    def adjust_model_for_small_data(self, model, model_type, task_type, data_size):
        """
        根据数据量调整模型参数，以适应小数据集
        model: 原始模型对象
        model_type: 模型类型
        task_type: 任务类型
        data_size: 当前数据量
        
        Returns:
            model: 调整后的模型对象
        """
        logger.info(f"针对小数据集调整模型参数，数据量：{data_size} 条")
        
        # 基于数据量的参数调整
        if data_size < 50:
            logger.warning(f"数据量极少（{data_size} 条），将使用更保守的模型参数")
        
        # 根据模型类型和任务类型调整参数
        if task_type == 'regression':
            if model_type == 'random_forest' and hasattr(model, 'set_params'):
                model.set_params(
                    n_estimators=30,
                    max_depth=3,
                    min_samples_split=3,
                    min_samples_leaf=2
                )
                logger.info(f"已调整随机森林回归模型参数，适应小数据集")
            elif model_type == 'svr' and hasattr(model, 'set_params'):
                model.set_params(
                    C=0.1,
                    gamma=0.01,
                    epsilon=0.3
                )
                logger.info(f"已调整SVR模型参数，适应小数据集")
        
        elif task_type == 'classification':
            if model_type == 'random_forest' and hasattr(model, 'set_params'):
                model.set_params(
                    n_estimators=30,
                    max_depth=3,
                    min_samples_split=3,
                    min_samples_leaf=2
                )
                logger.info(f"已调整随机森林分类模型参数，适应小数据集")
            elif model_type == 'logistic_regression' and hasattr(model, 'set_params'):
                model.set_params(
                    C=0.01,
                    solver='liblinear'
                )
                logger.info(f"已调整逻辑回归模型参数，适应小数据集")
            elif model_type == 'svc' and hasattr(model, 'set_params'):
                model.set_params(
                    C=0.1,
                    gamma=0.01,
                    kernel='linear'
                )
                logger.info(f"已调整SVC模型参数，适应小数据集")
        
        return model
    
    def prepare_features(self, df, target_col='close', look_back=1, feature_selection=False, k_best=10, task_type='regression', advanced_features=False):
        """
        准备特征数据
        df: 处理后的股票数据DataFrame
        target_col: 目标列，默认为收盘价
        look_back: 回看周期，默认为1天
        feature_selection: 是否进行特征选择
        k_best: 选择前k个最优特征
        task_type: 任务类型，可选 'regression' 或 'classification'
        advanced_features: 是否创建高级技术指标特征
        """
        logger.info(f"准备特征数据，目标列：{target_col}，回看周期：{look_back} 天，任务类型：{task_type}，高级特征：{advanced_features}")
        
        # 如果启用高级特征，创建技术指标
        if advanced_features:
            logger.info("创建高级技术指标特征...")
            df = self.create_advanced_features(df, target_col)
        
        # 选择用于训练的特征列（排除日期和目标列）
        feature_cols = [col for col in df.columns if col not in ['date', target_col]]
        
        # 只保留数值型特征
        feature_cols = [col for col in feature_cols if df[col].dtype in ['float64', 'int64']]
        
        logger.info(f"初始选择的特征列：{feature_cols}")
        
        # 处理NaN值
        df = df.dropna()
        
        # 标准化特征
        scaler = StandardScaler()
        df_scaled = df.copy()
        df_scaled[feature_cols] = scaler.fit_transform(df_scaled[feature_cols])
        
        # 创建特征和标签
        X = []
        y = []
        
        for i in range(look_back, len(df_scaled)):
            # 提取回看周期内的特征
            X.append(df_scaled[feature_cols].iloc[i-look_back:i].values.flatten())
            # 提取当前的目标值
            y.append(df_scaled[target_col].iloc[i])
        
        X = np.array(X)
        y = np.array(y)
        
        # 进行特征选择
        if feature_selection and X.shape[1] > k_best:
            logger.info(f"进行特征选择，选择前 {k_best} 个最优特征")
            
            # 调整X的形状以适应特征选择
            n_features = len(feature_cols) * look_back
            X_reshaped = X.reshape(X.shape[0], n_features)
            
            # 根据任务类型选择不同的特征选择方法
            if task_type == 'regression':
                selector = SelectKBest(score_func=f_regression, k=k_best)
            else:
                selector = SelectKBest(score_func=f_classif, k=k_best)
            
            X_selected = selector.fit_transform(X_reshaped, y)
            
            # 重塑X
            X = X_selected
            
            logger.info(f"特征选择完成，保留了 {X.shape[1]} 个特征")
        
        logger.info(f"特征数据形状：{X.shape}，标签数据形状：{y.shape}")
        return X, y, feature_cols, scaler
    
    def create_advanced_features(self, df, target_col='close'):
        """
        创建高级技术指标特征
        
        Args:
            df: 股票数据DataFrame
            target_col: 目标列，默认为收盘价
            
        Returns:
            DataFrame: 添加了高级特征的DataFrame
        """
        logger.info("创建高级技术指标特征...")
        
        # 确保数据按日期排序
        df = df.sort_values('date').copy()
        
        # 基本价格特征
        df['price_range'] = df['high'] - df['low']
        df['price_mean'] = (df['high'] + df['low'] + df['close']) / 3
        
        # 成交量特征
        if 'volume' in df.columns:
            # 成交量移动平均
            df['volume_ma_5'] = df['volume'].rolling(window=5).mean()
            df['volume_ma_20'] = df['volume'].rolling(window=20).mean()
            # 成交量比率
            df['volume_ratio'] = df['volume'] / df['volume'].rolling(window=20).mean()
        
        if 'amount' in df.columns:
            df['amount_ma_5'] = df['amount'].rolling(window=5).mean()
            df['amount_ma_20'] = df['amount'].rolling(window=20).mean()
        
        # 价格移动平均
        df['ma_5'] = df[target_col].rolling(window=5).mean()
        df['ma_10'] = df[target_col].rolling(window=10).mean()
        df['ma_20'] = df[target_col].rolling(window=20).mean()
        df['ma_60'] = df[target_col].rolling(window=60).mean()
        
        # 移动平均比率
        df['ma_ratio_5_20'] = df['ma_5'] / df['ma_20']
        df['ma_ratio_10_20'] = df['ma_10'] / df['ma_20']
        
        # 价格动量指标
        df['momentum_5'] = df[target_col] / df[target_col].shift(5) - 1
        df['momentum_10'] = df[target_col] / df[target_col].shift(10) - 1
        df['momentum_20'] = df[target_col] / df[target_col].shift(20) - 1
        
        # 波动率特征
        df['volatility_5'] = df[target_col].pct_change().rolling(window=5).std()
        df['volatility_10'] = df[target_col].pct_change().rolling(window=10).std()
        df['volatility_20'] = df[target_col].pct_change().rolling(window=20).std()
        
        # RSI指标（相对强弱指数）
        def calculate_rsi(prices, window=14):
            deltas = prices.diff()
            gain = (deltas.where(deltas > 0, 0)).rolling(window=window).mean()
            loss = (-deltas.where(deltas < 0, 0)).rolling(window=window).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi
        
        df['rsi_14'] = calculate_rsi(df[target_col], window=14)
        
        # MACD指标
        exp1 = df[target_col].ewm(span=12, adjust=False).mean()
        exp2 = df[target_col].ewm(span=26, adjust=False).mean()
        df['macd'] = exp1 - exp2
        df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
        df['macd_hist'] = df['macd'] - df['macd_signal']
        
        # 布林带
        df['bb_middle'] = df[target_col].rolling(window=20).mean()
        bb_std = df[target_col].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + 2 * bb_std
        df['bb_lower'] = df['bb_middle'] - 2 * bb_std
        df['bb_width'] = df['bb_upper'] - df['bb_lower']
        df['bb_position'] = (df[target_col] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
        
        # 价格位置特征
        df['price_position'] = (df[target_col] - df['low']) / (df['high'] - df['low'])
        
        # 技术指标交叉信号
        df['ma_cross_5_20'] = (df['ma_5'] > df['ma_20']).astype(int)
        df['ma_cross_10_20'] = (df['ma_10'] > df['ma_20']).astype(int)
        
        # 滞后特征
        for lag in [1, 2, 3, 5, 10]:
            df[f'lag_{lag}'] = df[target_col].shift(lag)
        
        # 价格变化百分比
        for period in [1, 2, 3, 5, 10]:
            df[f'return_{period}'] = df[target_col].pct_change(period)
        
        # 时间特征
        if 'date' in df.columns:
            df['year'] = df['date'].dt.year
            df['month'] = df['date'].dt.month
            df['day'] = df['date'].dt.day
            df['weekday'] = df['date'].dt.weekday
            df['quarter'] = df['date'].dt.quarter
        
        # 删除NaN值（由于移动窗口计算产生的）
        original_len = len(df)
        df = df.dropna()
        logger.info(f"高级特征创建完成，从 {original_len} 条记录中移除了 {original_len - len(df)} 条NaN记录")
        
        return df
    
    def prepare_classification_features(self, df, look_back=1, feature_selection=False, k_best=10, 
                                      classification_type='binary', threshold=0.01, advanced_features=False):
        """
        准备分类预测的特征数据
        df: 处理后的股票数据DataFrame
        look_back: 回看周期，默认为1天
        feature_selection: 是否进行特征选择
        k_best: 选择前k个最优特征
        classification_type: 分类类型，可选 'binary'（二分类）或 'multi'（多分类）
        threshold: 分类阈值，用于确定涨跌幅度，默认为0.01（1%）
        advanced_features: 是否创建高级技术指标特征
        
        Returns:
            X: 特征数据
            y: 分类标签
            feature_cols: 特征列名称
            scaler: 特征缩放器
            label_encoder: 标签编码器（多分类时使用）
        """
        logger.info(f"准备分类特征数据，回看周期：{look_back} 天，分类类型：{classification_type}，阈值：{threshold}，高级特征：{advanced_features}")
        
        # 如果启用高级特征，创建技术指标
        if advanced_features:
            logger.info("创建高级技术指标特征...")
            df = self.create_advanced_features(df, 'close')
        
        # 复制DataFrame以避免SettingWithCopyWarning
        df = df.copy()
        
        # 计算未来收益率
        df['future_return'] = df['close'].pct_change(periods=1).shift(-1)
        
        # 处理NaN值
        df = df.dropna(subset=['future_return'])
        
        # 根据分类类型创建标签
        if classification_type == 'binary':
            # 二分类：涨（1）或跌（0）
            df['label'] = np.where(df['future_return'] > threshold, 1, 0)
            label_encoder = None
        else:
            # 多分类：大涨、小涨、持平、小跌、大跌
            def get_multi_class_label(return_val):
                if return_val > threshold * 2:
                    return '大涨'
                elif return_val > threshold:
                    return '小涨'
                elif return_val > -threshold:
                    return '持平'
                elif return_val > -threshold * 2:
                    return '小跌'
                else:
                    return '大跌'
            
            df['label'] = df['future_return'].apply(get_multi_class_label)
            
            # 使用LabelEncoder编码标签
            label_encoder = LabelEncoder()
            df['label'] = label_encoder.fit_transform(df['label'])
        
        # 准备特征数据
        X, y, feature_cols, scaler = self.prepare_features(
            df, target_col='label', look_back=look_back, 
            feature_selection=feature_selection, k_best=k_best, 
            task_type='classification'
        )
        
        logger.info(f"分类特征准备完成，标签分布：{np.bincount(y) if classification_type == 'binary' else dict(zip(label_encoder.classes_, np.bincount(y)))}")
        return X, y, feature_cols, scaler, label_encoder
    
    def train_linear_regression(self, X, y):
        """
        训练线性回归模型
        X: 特征数据
        y: 标签数据
        """
        logger.info("开始训练线性回归模型...")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # 创建模型
        model = LinearRegression()
        
        # 训练模型
        model.fit(X_train, y_train)
        
        # 预测
        y_train_pred = model.predict(X_train)
        y_test_pred = model.predict(X_test)
        
        # 评估模型
        train_mse = mean_squared_error(y_train, y_train_pred)
        test_mse = mean_squared_error(y_test, y_test_pred)
        train_r2 = r2_score(y_train, y_train_pred)
        test_r2 = r2_score(y_test, y_test_pred)
        
        logger.info(f"线性回归模型训练完成")
        logger.info(f"训练集 MSE: {train_mse:.4f}, R²: {train_r2:.4f}")
        logger.info(f"测试集 MSE: {test_mse:.4f}, R²: {test_r2:.4f}")
        
        return model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred
    
    def train_random_forest(self, X, y, tune_params=False, feature_cols=None, look_back=1):
        """
        训练随机森林回归模型
        X: 特征数据
        y: 标签数据
        tune_params: 是否进行参数调优
        feature_cols: 特征列名称列表
        look_back: 回看周期
        """
        logger.info("开始训练随机森林回归模型...")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        if tune_params:
            # 参数调优
            logger.info("进行参数调优...")
            param_grid = {
                'n_estimators': [100, 200, 300],
                'max_depth': [5, 10, 15, None],
                'min_samples_split': [2, 5, 10],
                'min_samples_leaf': [1, 2, 4]
            }
            
            grid_search = GridSearchCV(estimator=RandomForestRegressor(random_state=42),
                                      param_grid=param_grid,
                                      cv=3,
                                      n_jobs=-1,
                                      scoring='r2')
            
            grid_search.fit(X_train, y_train)
            model = grid_search.best_estimator_
            
            logger.info(f"最佳参数: {grid_search.best_params_}")
        else:
            # 创建模型
            model = RandomForestRegressor(n_estimators=100, random_state=42)
            
            # 训练模型
            model.fit(X_train, y_train)
        
        # 预测
        y_train_pred = model.predict(X_train)
        y_test_pred = model.predict(X_test)
        
        # 评估模型
        train_mse = mean_squared_error(y_train, y_train_pred)
        test_mse = mean_squared_error(y_test, y_test_pred)
        train_r2 = r2_score(y_train, y_train_pred)
        test_r2 = r2_score(y_test, y_test_pred)
        
        logger.info(f"随机森林回归模型训练完成")
        logger.info(f"训练集 MSE: {train_mse:.4f}, R²: {train_r2:.4f}")
        logger.info(f"测试集 MSE: {test_mse:.4f}, R²: {test_r2:.4f}")
        
        # 特征重要性评估（如果特征列信息可用）
        if hasattr(model, 'feature_importances_') and feature_cols:
            logger.info("评估特征重要性...")
            
            # 计算特征重要性
            if X.shape[1] == len(feature_cols) * look_back:
                # 重塑特征重要性，按原始特征列聚合
                feature_importances = model.feature_importances_.reshape(look_back, len(feature_cols))
                avg_importances = np.mean(feature_importances, axis=0)
                
                # 打印特征重要性
                importance_df = pd.DataFrame({
                    'feature': feature_cols,
                    'importance': avg_importances
                }).sort_values('importance', ascending=False)
                
                logger.info("特征重要性排序：")
                for _, row in importance_df.iterrows():
                    logger.info(f"  {row['feature']}: {row['importance']:.4f}")
        
        return model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred
    
    def train_svr(self, X, y, tune_params=False):
        """
        训练支持向量回归模型
        X: 特征数据
        y: 标签数据
        tune_params: 是否进行参数调优
        """
        logger.info("开始训练支持向量回归模型...")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        if tune_params:
            # 参数调优
            logger.info("进行参数调优...")
            param_grid = {
                'C': [1, 10, 100, 1000],
                'gamma': [0.001, 0.01, 0.1, 1],
                'epsilon': [0.01, 0.1, 0.2, 0.5]
            }
            
            grid_search = GridSearchCV(estimator=SVR(kernel='rbf'),
                                      param_grid=param_grid,
                                      cv=3,
                                      n_jobs=-1,
                                      scoring='r2')
            
            grid_search.fit(X_train, y_train)
            model = grid_search.best_estimator_
            
            logger.info(f"最佳参数: {grid_search.best_params_}")
        else:
            # 创建模型
            model = SVR(kernel='rbf', C=100, gamma=0.1, epsilon=0.1)
            
            # 训练模型
            model.fit(X_train, y_train)
        
        # 预测
        y_train_pred = model.predict(X_train)
        y_test_pred = model.predict(X_test)
        
        # 评估模型
        train_mse = mean_squared_error(y_train, y_train_pred)
        test_mse = mean_squared_error(y_test, y_test_pred)
        train_r2 = r2_score(y_train, y_train_pred)
        test_r2 = r2_score(y_test, y_test_pred)
        
        logger.info(f"支持向量回归模型训练完成")
        logger.info(f"训练集 MSE: {train_mse:.4f}, R²: {train_r2:.4f}")
        logger.info(f"测试集 MSE: {test_mse:.4f}, R²: {test_r2:.4f}")
        
        return model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred
    
    def train_logistic_regression(self, X, y, tune_params=False):
        """
        训练逻辑回归模型（分类）
        X: 特征数据
        y: 标签数据
        tune_params: 是否进行参数调优
        """
        logger.info("开始训练逻辑回归模型...")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        if tune_params:
            # 参数调优
            logger.info("进行参数调优...")
            param_grid = {
                'C': [0.01, 0.1, 1, 10, 100],
                'solver': ['liblinear', 'lbfgs']
            }
            
            grid_search = GridSearchCV(estimator=LogisticRegression(random_state=42),
                                      param_grid=param_grid,
                                      cv=3,
                                      n_jobs=-1,
                                      scoring='accuracy')
            
            grid_search.fit(X_train, y_train)
            model = grid_search.best_estimator_
            
            logger.info(f"最佳参数: {grid_search.best_params_}")
        else:
            # 创建模型
            model = LogisticRegression(random_state=42)
            
            # 训练模型
            model.fit(X_train, y_train)
        
        # 预测
        y_train_pred = model.predict(X_train)
        y_test_pred = model.predict(X_test)
        y_train_pred_proba = model.predict_proba(X_train)[:, 1] if hasattr(model, 'predict_proba') else None
        y_test_pred_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, 'predict_proba') else None
        
        # 评估模型
        train_accuracy = accuracy_score(y_train, y_train_pred)
        test_accuracy = accuracy_score(y_test, y_test_pred)
        
        logger.info(f"逻辑回归模型训练完成")
        logger.info(f"训练集准确率: {train_accuracy:.4f}")
        logger.info(f"测试集准确率: {test_accuracy:.4f}")
        
        return model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba
    
    def train_random_forest_classifier(self, X, y, tune_params=False, feature_cols=None, look_back=1):
        """
        训练随机森林分类模型
        X: 特征数据
        y: 标签数据
        tune_params: 是否进行参数调优
        feature_cols: 特征列名称列表
        look_back: 回看周期
        """
        logger.info("开始训练随机森林分类模型...")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        if tune_params:
            # 参数调优
            logger.info("进行参数调优...")
            param_grid = {
                'n_estimators': [100, 200, 300],
                'max_depth': [5, 10, 15, None],
                'min_samples_split': [2, 5, 10],
                'min_samples_leaf': [1, 2, 4]
            }
            
            grid_search = GridSearchCV(estimator=RandomForestClassifier(random_state=42),
                                      param_grid=param_grid,
                                      cv=3,
                                      n_jobs=-1,
                                      scoring='accuracy')
            
            grid_search.fit(X_train, y_train)
            model = grid_search.best_estimator_
            
            logger.info(f"最佳参数: {grid_search.best_params_}")
        else:
            # 创建模型
            model = RandomForestClassifier(n_estimators=100, random_state=42)
            
            # 训练模型
            model.fit(X_train, y_train)
        
        # 预测
        y_train_pred = model.predict(X_train)
        y_test_pred = model.predict(X_test)
        y_train_pred_proba = model.predict_proba(X_train)[:, 1] if hasattr(model, 'predict_proba') and len(np.unique(y)) == 2 else None
        y_test_pred_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, 'predict_proba') and len(np.unique(y)) == 2 else None
        
        # 评估模型
        train_accuracy = accuracy_score(y_train, y_train_pred)
        test_accuracy = accuracy_score(y_test, y_test_pred)
        
        logger.info(f"随机森林分类模型训练完成")
        logger.info(f"训练集准确率: {train_accuracy:.4f}")
        logger.info(f"测试集准确率: {test_accuracy:.4f}")
        
        # 特征重要性评估（如果特征列信息可用）
        if hasattr(model, 'feature_importances_') and feature_cols:
            logger.info("评估特征重要性...")
            
            # 计算特征重要性
            if X.shape[1] == len(feature_cols) * look_back:
                # 重塑特征重要性，按原始特征列聚合
                feature_importances = model.feature_importances_.reshape(look_back, len(feature_cols))
                avg_importances = np.mean(feature_importances, axis=0)
                
                # 打印特征重要性
                importance_df = pd.DataFrame({
                    'feature': feature_cols,
                    'importance': avg_importances
                }).sort_values('importance', ascending=False)
                
                logger.info("特征重要性排序：")
                for _, row in importance_df.iterrows():
                    logger.info(f"  {row['feature']}: {row['importance']:.4f}")
        
        return model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba
    
    def train_svc(self, X, y, tune_params=False):
        """
        训练支持向量分类模型
        X: 特征数据
        y: 标签数据
        tune_params: 是否进行参数调优
        """
        logger.info("开始训练支持向量分类模型...")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        if tune_params:
            # 参数调优
            logger.info("进行参数调优...")
            param_grid = {
                'C': [1, 10, 100, 1000],
                'gamma': [0.001, 0.01, 0.1, 1],
                'kernel': ['rbf', 'linear']
            }
            
            grid_search = GridSearchCV(estimator=SVC(random_state=42, probability=True),
                                      param_grid=param_grid,
                                      cv=3,
                                      n_jobs=-1,
                                      scoring='accuracy')
            
            grid_search.fit(X_train, y_train)
            model = grid_search.best_estimator_
            
            logger.info(f"最佳参数: {grid_search.best_params_}")
        else:
            # 创建模型
            model = SVC(random_state=42, probability=True)
            
            # 训练模型
            model.fit(X_train, y_train)
        
        # 预测
        y_train_pred = model.predict(X_train)
        y_test_pred = model.predict(X_test)
        y_train_pred_proba = model.predict_proba(X_train)[:, 1] if hasattr(model, 'predict_proba') and len(np.unique(y)) == 2 else None
        y_test_pred_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, 'predict_proba') and len(np.unique(y)) == 2 else None
        
        # 评估模型
        train_accuracy = accuracy_score(y_train, y_train_pred)
        test_accuracy = accuracy_score(y_test, y_test_pred)
        
        logger.info(f"支持向量分类模型训练完成")
        logger.info(f"训练集准确率: {train_accuracy:.4f}")
        logger.info(f"测试集准确率: {test_accuracy:.4f}")
        
        return model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba
    
    def plot_predictions(self, y_train, y_train_pred, y_test, y_test_pred, model_name, symbol, task_type='regression'):
        """
        绘制预测结果
        y_train: 训练集真实值
        y_train_pred: 训练集预测值
        y_test: 测试集真实值
        y_test_pred: 测试集预测值
        model_name: 模型名称
        symbol: 股票代码
        task_type: 任务类型，可选 'regression'（回归）或 'classification'（分类）
        """
        if task_type == 'regression':
            # 创建图表对象
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 8))
            
            # 绘制训练集结果
            ax1.plot(y_train, label='真实值', color='blue')
            ax1.plot(y_train_pred, label='预测值', color='red', alpha=0.7)
            ax1.set_title(f'{symbol} {model_name} 训练集预测结果')
            ax1.set_xlabel('样本索引')
            ax1.set_ylabel('价格')
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            
            # 绘制测试集结果
            ax2.plot(y_test, label='真实值', color='blue')
            ax2.plot(y_test_pred, label='预测值', color='red', alpha=0.7)
            ax2.set_title(f'{symbol} {model_name} 测试集预测结果')
            ax2.set_xlabel('样本索引')
            ax2.set_ylabel('价格')
            ax2.legend()
            ax2.grid(True, alpha=0.3)
        else:
            # 分类结果可视化
            fig, axes = plt.subplots(2, 2, figsize=(15, 12))
            
            # 训练集准确率
            train_accuracy = accuracy_score(y_train, y_train_pred)
            axes[0, 0].bar(['训练集准确率'], [train_accuracy], color='blue')
            axes[0, 0].set_ylim(0, 1)
            axes[0, 0].set_title(f'{symbol} {model_name} 训练集准确率')
            axes[0, 0].text(0, train_accuracy + 0.05, f'{train_accuracy:.4f}', ha='center')
            
            # 测试集准确率
            test_accuracy = accuracy_score(y_test, y_test_pred)
            axes[0, 1].bar(['测试集准确率'], [test_accuracy], color='green')
            axes[0, 1].set_ylim(0, 1)
            axes[0, 1].set_title(f'{symbol} {model_name} 测试集准确率')
            axes[0, 1].text(0, test_accuracy + 0.05, f'{test_accuracy:.4f}', ha='center')
            
            # 训练集混淆矩阵
            cm_train = confusion_matrix(y_train, y_train_pred)
            im1 = axes[1, 0].imshow(cm_train, interpolation='nearest', cmap=plt.cm.Blues)
            axes[1, 0].set_title(f'{symbol} {model_name} 训练集混淆矩阵')
            plt.colorbar(im1, ax=axes[1, 0])
            
            # 测试集混淆矩阵
            cm_test = confusion_matrix(y_test, y_test_pred)
            im2 = axes[1, 1].imshow(cm_test, interpolation='nearest', cmap=plt.cm.Blues)
            axes[1, 1].set_title(f'{symbol} {model_name} 测试集混淆矩阵')
            plt.colorbar(im2, ax=axes[1, 1])
        
        plt.tight_layout()
        
        # 保存图片
        fig_path = os.path.join(self.model_dir, f"{symbol}_{model_name}_predictions.png")
        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
        logger.info(f"预测结果图已保存到 {fig_path}")
        
        # 关闭图表，避免内存泄漏
        plt.close(fig)
        logger.info("预测结果图绘制完成")
    
    def train_classification_model(self, symbol, model_type='random_forest', look_back=1, classification_type='binary', 
                                 threshold=0.01, tune_params=False, feature_selection=False, k_best=10, advanced_features=False, task_id=None):
        """
        完整的分类模型训练和评估流程
        symbol: 股票代码，如'600000'
        model_type: 模型类型，可选 'logistic_regression'、'random_forest'、'svc'
        look_back: 回看周期，默认为1天
        classification_type: 分类类型，可选 'binary'（二分类）或 'multi'（多分类）
        threshold: 分类阈值，用于确定涨跌幅度，默认为0.01（1%）
        tune_params: 是否进行参数调优
        feature_selection: 是否进行特征选择
        k_best: 选择前k个最优特征
        advanced_features: 是否创建高级技术指标特征
        task_id: 任务ID，用于断点续传
        
        Returns:
            tuple: 包含模型、训练结果和评估指标的元组
        """
        try:
            # 恢复任务状态（如果提供了task_id）
            if task_id:
                state_data = self.state_manager.load_state(task_id)
                if state_data:
                    logger.info(f"恢复模型训练任务：{task_id}")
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
                        task_type="model_training",
                        status="running",
                        progress=0.0,
                        current_step="start",
                        context={
                        "symbol": symbol, 
                        "model_type": model_type,
                        "look_back": look_back,
                        "classification_type": classification_type,
                        "threshold": threshold,
                        "tune_params": tune_params,
                        "feature_selection": feature_selection,
                        "k_best": k_best,
                        "advanced_features": advanced_features
                    }
                    )
            else:
                # 没有提供task_id，创建新任务
                task_id = self.state_manager.generate_task_id()
                self.state_manager.save_state(
                    task_id=task_id,
                    task_type="model_training",
                    status="running",
                    progress=0.0,
                    current_step="start",
                    context={
                        "symbol": symbol, 
                        "model_type": model_type,
                        "look_back": look_back,
                        "classification_type": classification_type,
                        "threshold": threshold,
                        "tune_params": tune_params,
                        "feature_selection": feature_selection,
                        "k_best": k_best,
                        "advanced_features": advanced_features
                    }
                )
            
            # 加载数据
            self.state_manager.update_state(task_id, progress=0.1, current_step="loading_data")
            df = self.load_processed_data(symbol)
            if df is None:
                self.state_manager.fail_task(task_id, error_message="无法加载处理后的数据")
                return None
            
            # 检查数据量是否足够
            is_sufficient, current_size, min_required, small_data_params = self.check_data_sufficiency(df, model_type, 'classification')
            
            # 准备分类特征数据
            self.state_manager.update_state(task_id, progress=0.3, current_step="preparing_features")
            X, y, feature_cols, scaler, label_encoder = self.prepare_classification_features(
                df, look_back=look_back, 
                classification_type=classification_type, 
                threshold=threshold,
                feature_selection=feature_selection,
                k_best=k_best,
                advanced_features=advanced_features
            )
            
            # 训练分类模型
            self.state_manager.update_state(task_id, progress=0.5, current_step="training_model")
            if model_type == 'logistic_regression':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba = self.train_logistic_regression(X, y, tune_params=tune_params)
                # 如果数据量不足，调整模型参数
                if not is_sufficient:
                    model = self.adjust_model_for_small_data(model, model_type, 'classification', current_size)
            elif model_type == 'random_forest':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba = self.train_random_forest_classifier(
                    X, y, tune_params=tune_params, feature_cols=feature_cols, look_back=look_back
                )
                # 如果数据量不足，调整模型参数
                if not is_sufficient:
                    model = self.adjust_model_for_small_data(model, model_type, 'classification', current_size)
            elif model_type == 'svc':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba = self.train_svc(X, y, tune_params=tune_params)
                # 如果数据量不足，调整模型参数
                if not is_sufficient:
                    model = self.adjust_model_for_small_data(model, model_type, 'classification', current_size)
            else:
                logger.error(f"不支持的分类模型类型：{model_type}")
                self.state_manager.fail_task(task_id, error_message=f"不支持的分类模型类型：{model_type}")
                return None
            
            # 保存模型
            self.state_manager.update_state(task_id, progress=0.7, current_step="saving_model")
            model_filename = f"{symbol}_{model_type}_{classification_type}_model.pkl"
            model_path = os.path.join(self.model_save_dir, model_filename)
            
            # 保存模型和相关信息
            model_info = {
                'model': model,
                'scaler': scaler,
                'label_encoder': label_encoder,
                'feature_cols': feature_cols,
                'look_back': look_back,
                'classification_type': classification_type,
                'threshold': threshold,
                'model_type': model_type
            }
            
            joblib.dump(model_info, model_path)
            logger.info(f"分类模型已保存到 {model_path}")
            
            # 绘制预测结果
            self.state_manager.update_state(task_id, progress=0.9, current_step="plotting_results")
            self.plot_predictions(y_train, y_train_pred, y_test, y_test_pred, 
                                f"{model_type}_{classification_type}", symbol, task_type='classification')
            
            # 计算评估指标
            metrics = {
                'accuracy': accuracy_score(y_test, y_test_pred),
                'precision': precision_score(y_test, y_test_pred, average='weighted'),
                'recall': recall_score(y_test, y_test_pred, average='weighted'),
                'f1_score': f1_score(y_test, y_test_pred, average='weighted')
            }
            
            # 如果是二分类，添加AUC指标
            if classification_type == 'binary' and y_test_pred_proba is not None:
                metrics['auc'] = roc_auc_score(y_test, y_test_pred_proba)
            
            # 生成分类报告
            class_report = classification_report(y_test, y_test_pred, output_dict=True)
            
            logger.info(f"{model_type} 分类模型训练和评估完成")
            logger.info(f"测试集准确率: {metrics['accuracy']:.4f}")
            logger.info(f"测试集F1分数: {metrics['f1_score']:.4f}")
            
            # 标记任务完成
            self.state_manager.complete_task(task_id, results={
                "status": "success", 
                "model_path": model_path,
                "model_type": model_type,
                "symbol": symbol,
                "classification_type": classification_type,
                "data_sufficiency": {
                    "is_sufficient": is_sufficient,
                    "current_size": current_size,
                    "min_required": min_required
                },
                "metrics": metrics,
                "classification_report": class_report
            })
            
            return model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, metrics
        except Exception as e:
            logger.error(f"分类模型训练失败: {str(e)}")
            # 更新任务状态为失败
            if task_id:
                self.state_manager.fail_task(task_id, error_message=str(e))
            return None
    
    def train_and_evaluate(self, symbol, model_type='linear', look_back=1, tune_params=False, feature_selection=False, k_best=10, advanced_features=False, task_id=None):
        """
        完整的模型训练和评估流程，支持断点续传
        symbol: 股票代码，如'600000'
        model_type: 模型类型，可选 'linear'、'random_forest'、'svr'
        look_back: 回看周期，默认为1天
        tune_params: 是否进行参数调优
        feature_selection: 是否进行特征选择
        k_best: 选择前k个最优特征
        advanced_features: 是否创建高级技术指标特征
        task_id: 任务ID，用于断点续传
        """
        try:
            # 恢复任务状态（如果提供了task_id）
            if task_id:
                state_data = self.state_manager.load_state(task_id)
                if state_data:
                    logger.info(f"恢复模型训练任务：{task_id}")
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
                        task_type="model_training",
                        status="running",
                        progress=0.0,
                        current_step="start",
                        context={
                            "symbol": symbol, 
                            "model_type": model_type,
                            "look_back": look_back,
                            "tune_params": tune_params,
                            "feature_selection": feature_selection,
                            "k_best": k_best
                        }
                    )
            else:
                # 没有提供task_id，创建新任务
                task_id = self.state_manager.generate_task_id()
                self.state_manager.save_state(
                    task_id=task_id,
                    task_type="model_training",
                    status="running",
                    progress=0.0,
                    current_step="start",
                    context={
                        "symbol": symbol, 
                        "model_type": model_type,
                        "look_back": look_back,
                        "tune_params": tune_params,
                        "feature_selection": feature_selection,
                        "k_best": k_best
                    }
                )
            
            # 加载数据
            self.state_manager.update_state(task_id, progress=0.1, current_step="loading_data")
            df = self.load_processed_data(symbol)
            if df is None:
                self.state_manager.fail_task(task_id, error_message="无法加载处理后的数据")
                return None
            
            # 检查数据量是否足够
            is_sufficient, current_size, min_required, small_data_params = self.check_data_sufficiency(df, model_type, 'regression')
            
            # 准备特征数据
            self.state_manager.update_state(task_id, progress=0.3, current_step="preparing_features")
            X, y, feature_cols, scaler = self.prepare_features(df, look_back=look_back, 
                                                              feature_selection=feature_selection, 
                                                              k_best=k_best,
                                                              advanced_features=advanced_features)
            
            # 训练模型
            self.state_manager.update_state(task_id, progress=0.5, current_step="training_model")
            if model_type == 'linear':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = self.train_linear_regression(X, y)
            elif model_type == 'random_forest':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = self.train_random_forest(
                    X, y, tune_params=tune_params, feature_cols=feature_cols, look_back=look_back
                )
                # 如果数据量不足，调整模型参数
                if not is_sufficient:
                    model = self.adjust_model_for_small_data(model, model_type, 'regression', current_size)
            elif model_type == 'svr':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = self.train_svr(X, y, tune_params=tune_params)
                # 如果数据量不足，调整模型参数
                if not is_sufficient:
                    model = self.adjust_model_for_small_data(model, model_type, 'regression', current_size)
            else:
                logger.error(f"不支持的模型类型：{model_type}")
                self.state_manager.fail_task(task_id, error_message=f"不支持的模型类型：{model_type}")
                return None
            
            # 保存模型
            self.state_manager.update_state(task_id, progress=0.7, current_step="saving_model")
            model_filename = f"{symbol}_{model_type}_model.pkl"
            model_path = os.path.join(self.model_save_dir, model_filename)
            joblib.dump(model, model_path)
            logger.info(f"模型已保存到 {model_path}")
            
            # 绘制预测结果
            self.state_manager.update_state(task_id, progress=0.9, current_step="plotting_results")
            self.plot_predictions(y_train, y_train_pred, y_test, y_test_pred, model_type, symbol)
            
            # 计算评估指标
            train_mse = mean_squared_error(y_train, y_train_pred)
            test_mse = mean_squared_error(y_test, y_test_pred)
            train_r2 = r2_score(y_train, y_train_pred)
            test_r2 = r2_score(y_test, y_test_pred)
            
            logger.info(f"{model_type} 模型训练和评估完成")
            
            # 标记任务完成
            self.state_manager.complete_task(task_id, results={
                "status": "success", 
                "model_path": model_path,
                "model_type": model_type,
                "symbol": symbol,
                "data_sufficiency": {
                    "is_sufficient": is_sufficient,
                    "current_size": current_size,
                    "min_required": min_required
                },
                "metrics": {
                    "train_mse": train_mse,
                    "test_mse": test_mse,
                    "train_r2": train_r2,
                    "test_r2": test_r2
                }
            })
            
            return model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, {"train_mse": train_mse, "test_mse": test_mse, "train_r2": train_r2, "test_r2": test_r2}
        except Exception as e:
            logger.error(f"模型训练失败: {str(e)}")
            # 更新任务状态为失败
            if task_id:
                self.state_manager.fail_task(task_id, error_message=str(e))
            return None
    
    def auto_compare_models(self, symbol, look_back=1, tune_params=False, feature_selection=False, k_best=10, advanced_features=False, task_id=None):
        """
        自动比较多种模型并选择最优模型
        symbol: 股票代码，如'600000'
        look_back: 回看周期，默认为1天
        tune_params: 是否进行参数调优
        feature_selection: 是否进行特征选择
        k_best: 选择前k个最优特征
        advanced_features: 是否创建高级技术指标特征
        task_id: 任务ID，用于断点续传
        """
        logger.info(f"开始自动比较模型，股票代码：{symbol}")
        
        try:
            # 创建任务
            if not task_id:
                task_id = self.state_manager.generate_task_id()
                self.state_manager.save_state(
                    task_id=task_id,
                    task_type="model_comparison",
                    status="running",
                    progress=0.0,
                    current_step="start",
                    context={
                        "symbol": symbol,
                        "look_back": look_back,
                        "tune_params": tune_params,
                        "feature_selection": feature_selection,
                        "k_best": k_best,
                        "advanced_features": advanced_features
                    }
                )
            
            # 支持的模型类型
            model_types = ['linear', 'random_forest', 'svr']
            results = {}
            
            # 加载数据并准备特征（只做一次）
            self.state_manager.update_state(task_id, progress=0.1, current_step="loading_data")
            df = self.load_processed_data(symbol)
            if df is None:
                self.state_manager.fail_task(task_id, error_message="无法加载处理后的数据")
                return None
            
            self.state_manager.update_state(task_id, progress=0.2, current_step="preparing_features")
            X, y, feature_cols, scaler = self.prepare_features(df, look_back=look_back, 
                                                              feature_selection=feature_selection, 
                                                              k_best=k_best,
                                                              advanced_features=advanced_features)
            
            # 训练并评估每种模型
            for i, model_type in enumerate(model_types):
                logger.info(f"训练 {model_type} 模型...")
                progress = 0.3 + (i / len(model_types)) * 0.5
                self.state_manager.update_state(task_id, progress=progress, current_step=f"training_{model_type}")
                
                try:
                    if model_type == 'linear':
                        model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = self.train_linear_regression(X, y)
                    elif model_type == 'random_forest':
                        model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = self.train_random_forest(
                            X, y, tune_params=tune_params, feature_cols=feature_cols, look_back=look_back
                        )
                    elif model_type == 'svr':
                        model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = self.train_svr(X, y, tune_params=tune_params)
                    
                    # 计算评估指标
                    metrics = {
                        "train_mse": mean_squared_error(y_train, y_train_pred),
                        "test_mse": mean_squared_error(y_test, y_test_pred),
                        "train_r2": r2_score(y_train, y_train_pred),
                        "test_r2": r2_score(y_test, y_test_pred)
                    }
                    
                    # 保存模型
                    model_filename = f"{symbol}_{model_type}_model.pkl"
                    model_path = os.path.join(self.model_save_dir, model_filename)
                    joblib.dump(model, model_path)
                    
                    # 保存结果
                    results[model_type] = {
                        "model": model,
                        "model_path": model_path,
                        "metrics": metrics,
                        "predictions": {
                            "train": y_train_pred,
                            "test": y_test_pred
                        },
                        "data": {
                            "X_train": X_train,
                            "X_test": X_test,
                            "y_train": y_train,
                            "y_test": y_test
                        }
                    }
                    
                    # 绘制预测结果
                    self.plot_predictions(y_train, y_train_pred, y_test, y_test_pred, model_type, symbol)
                    
                except Exception as e:
                    logger.error(f"{model_type} 模型训练失败: {str(e)}")
                    continue
            
            if not results:
                logger.error("所有模型训练失败")
                self.state_manager.fail_task(task_id, error_message="所有模型训练失败")
                return None
            
            # 选择最优模型（基于测试集R²值）
            best_model_type = max(results.keys(), key=lambda x: results[x]['metrics']['test_r2'])
            best_model = results[best_model_type]
            
            logger.info(f"最优模型：{best_model_type}，测试集R²：{best_model['metrics']['test_r2']:.4f}")
            
            # 生成比较报告
            self.state_manager.update_state(task_id, progress=0.9, current_step="generating_report")
            self._generate_model_comparison_report(symbol, results, best_model_type)
            
            # 保存最优模型标记
            best_model_marker = os.path.join(self.model_save_dir, f"{symbol}_best_model.txt")
            with open(best_model_marker, 'w') as f:
                f.write(f"best_model_type: {best_model_type}\n")
                f.write(f"model_path: {best_model['model_path']}\n")
                f.write(f"test_r2: {best_model['metrics']['test_r2']:.4f}\n")
            
            # 标记任务完成
            self.state_manager.complete_task(task_id, results={
                "status": "success",
                "symbol": symbol,
                "best_model_type": best_model_type,
                "best_model_path": best_model['model_path'],
                "model_comparisons": {k: v['metrics'] for k, v in results.items()}
            })
            
            logger.info(f"模型自动比较完成，最优模型：{best_model_type}")
            return best_model, results
        except Exception as e:
            logger.error(f"模型自动比较失败: {str(e)}")
            if task_id:
                self.state_manager.fail_task(task_id, error_message=str(e))
            return None
    
    def _generate_model_comparison_report(self, symbol, results, best_model_type):
        """
        生成模型比较报告
        symbol: 股票代码
        results: 模型结果字典
        best_model_type: 最优模型类型
        """
        logger.info(f"生成模型比较报告，股票代码：{symbol}")
        
        # 创建比较图表
        fig, axes = plt.subplots(2, 1, figsize=(15, 12))
        
        # 准备数据
        model_types = list(results.keys())
        train_r2 = [results[mt]['metrics']['train_r2'] for mt in model_types]
        test_r2 = [results[mt]['metrics']['test_r2'] for mt in model_types]
        train_mse = [results[mt]['metrics']['train_mse'] for mt in model_types]
        test_mse = [results[mt]['metrics']['test_mse'] for mt in model_types]
        
        # 绘制R²比较
        x = range(len(model_types))
        axes[0].bar(x, train_r2, width=0.3, label='训练集 R²', align='center')
        axes[0].bar([i + 0.3 for i in x], test_r2, width=0.3, label='测试集 R²', align='center')
        axes[0].set_xlabel('模型类型')
        axes[0].set_ylabel('R² 得分')
        axes[0].set_title(f'{symbol} 模型 R² 得分比较')
        axes[0].set_xticks([i + 0.15 for i in x])
        axes[0].set_xticklabels(model_types)
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # 在最优模型上标记
        best_idx = model_types.index(best_model_type)
        axes[0].annotate('最优模型', xy=(best_idx + 0.15, max(test_r2)), 
                        xytext=(best_idx + 0.15, max(test_r2) + 0.05),
                        arrowprops=dict(facecolor='red', shrink=0.05),
                        ha='center')
        
        # 绘制MSE比较
        axes[1].bar(x, train_mse, width=0.3, label='训练集 MSE', align='center')
        axes[1].bar([i + 0.3 for i in x], test_mse, width=0.3, label='测试集 MSE', align='center')
        axes[1].set_xlabel('模型类型')
        axes[1].set_ylabel('MSE 值')
        axes[1].set_title(f'{symbol} 模型 MSE 比较')
        axes[1].set_xticks([i + 0.15 for i in x])
        axes[1].set_xticklabels(model_types)
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # 保存比较图
        comparison_path = os.path.join(self.model_dir, f"{symbol}_model_comparison.png")
        plt.savefig(comparison_path, dpi=300, bbox_inches='tight')
        logger.info(f"模型比较图已保存到 {comparison_path}")
        
        plt.close(fig)
        
        # 生成文本报告
        report_path = os.path.join(self.model_dir, f"{symbol}_model_comparison_report.txt")
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(f"股票代码：{symbol}\n")
            f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 50 + "\n")
            f.write("模型比较结果\n")
            f.write("=" * 50 + "\n")
            
            for model_type in model_types:
                metrics = results[model_type]['metrics']
                f.write(f"\n{model_type} 模型：\n")
                f.write(f"  训练集 MSE：{metrics['train_mse']:.6f}\n")
                f.write(f"  测试集 MSE：{metrics['test_mse']:.6f}\n")
                f.write(f"  训练集 R²：{metrics['train_r2']:.6f}\n")
                f.write(f"  测试集 R²：{metrics['test_r2']:.6f}\n")
            
            f.write("\n" + "=" * 50 + "\n")
            f.write(f"最优模型：{best_model_type}\n")
            f.write(f"最优模型测试集 R²：{results[best_model_type]['metrics']['test_r2']:.6f}\n")
            f.write(f"最优模型路径：{results[best_model_type]['model_path']}\n")
        
        logger.info(f"模型比较报告已保存到 {report_path}")
    
    def generate_trading_signals(self, symbol, model_type='random_forest', look_back=5, 
                               classification_type='binary', threshold=0.01, 
                               signal_threshold=0.6, task_id=None):
        """
        生成交易信号
        symbol: 股票代码，如'600000'
        model_type: 模型类型，可选 'logistic_regression'、'random_forest'、'svc'
        look_back: 回看周期，默认为5天
        classification_type: 分类类型，可选 'binary'（二分类）或 'multi'（多分类）
        threshold: 分类阈值，用于确定涨跌幅度，默认为0.01（1%）
        signal_threshold: 交易信号阈值，超过此阈值生成交易信号，默认为0.6
        task_id: 任务ID，用于断点续传
        
        Returns:
            DataFrame: 包含交易信号的数据
        """
        logger.info(f"开始生成交易信号，股票代码：{symbol}")
        
        try:
            # 创建任务
            if not task_id:
                task_id = self.state_manager.generate_task_id()
                self.state_manager.save_state(
                    task_id=task_id,
                    task_type="trading_signal_generation",
                    status="running",
                    progress=0.0,
                    current_step="start",
                    context={
                        "symbol": symbol,
                        "model_type": model_type,
                        "look_back": look_back,
                        "classification_type": classification_type,
                        "threshold": threshold,
                        "signal_threshold": signal_threshold
                    }
                )
            
            # 加载处理后的数据
            self.state_manager.update_state(task_id, progress=0.2, current_step="loading_data")
            df = self.load_processed_data(symbol)
            if df is None:
                self.state_manager.fail_task(task_id, error_message="无法加载处理后的数据")
                return None
            
            # 准备分类特征数据
            self.state_manager.update_state(task_id, progress=0.4, current_step="preparing_features")
            X, y, feature_cols, scaler, label_encoder = self.prepare_classification_features(
                df, look_back=look_back,
                classification_type=classification_type,
                threshold=threshold
            )
            
            # 训练分类模型
            self.state_manager.update_state(task_id, progress=0.6, current_step="training_model")
            if model_type == 'logistic_regression':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba = self.train_logistic_regression(X, y)
            elif model_type == 'random_forest':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba = self.train_random_forest_classifier(
                    X, y, feature_cols=feature_cols, look_back=look_back
                )
            elif model_type == 'svc':
                model, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred, y_train_pred_proba, y_test_pred_proba = self.train_svc(X, y)
            else:
                logger.error(f"不支持的分类模型类型：{model_type}")
                self.state_manager.fail_task(task_id, error_message=f"不支持的分类模型类型：{model_type}")
                return None
            
            # 生成交易信号
            self.state_manager.update_state(task_id, progress=0.8, current_step="generating_signals")
            
            # 预测所有数据
            y_pred_proba = model.predict_proba(X)[:, 1] if hasattr(model, 'predict_proba') else None
            y_pred = model.predict(X)
            
            # 复制数据并计算未来收益率，以便对齐索引
            df_with_future = df.copy()
            df_with_future['future_return'] = df_with_future['close'].pct_change(periods=1).shift(-1)
            
            # 删除包含NaN值的行，与prepare_classification_features方法保持一致
            df_with_future = df_with_future.dropna(subset=['future_return'])
            
            # 确保df_with_future从look_back开始
            df_with_future = df_with_future.iloc[look_back:].copy()
            
            # 创建信号DataFrame
            signals_df = df_with_future.copy()
            
            # 确保预测结果长度与signals_df一致
            if len(y_pred) != len(signals_df):
                logger.warning(f"预测结果长度({len(y_pred)})与信号数据长度({len(signals_df)})不一致，将截断信号数据")
                signals_df = signals_df.iloc[:len(y_pred)].copy()
            
            if y_pred_proba is not None:
                # 二分类信号生成
                if classification_type == 'binary':
                    # 上涨概率
                    signals_df['up_probability'] = y_pred_proba
                    # 下跌概率
                    signals_df['down_probability'] = 1 - y_pred_proba
                    
                    # 生成交易信号：
                    # 1. 买入信号：上涨概率 > signal_threshold
                    # 2. 卖出信号：下跌概率 > signal_threshold
                    # 3. 持有信号：其他情况
                    signals_df['signal'] = 'hold'
                    signals_df.loc[signals_df['up_probability'] > signal_threshold, 'signal'] = 'buy'
                    signals_df.loc[signals_df['down_probability'] > signal_threshold, 'signal'] = 'sell'
                else:
                    # 多分类信号生成
                    signals_df['predicted_class'] = y_pred
                    
                    # 映射多分类结果到交易信号
                    # 大涨/小涨 -> buy
                    # 持平 -> hold
                    # 小跌/大跌 -> sell
                    class_to_signal = {
                        0: 'sell',  # 大跌
                        1: 'sell',  # 小跌
                        2: 'hold',  # 持平
                        3: 'buy',   # 小涨
                        4: 'buy'    # 大涨
                    }
                    signals_df['signal'] = signals_df['predicted_class'].map(class_to_signal)
            else:
                # 没有概率输出，直接使用预测结果
                signals_df['predicted_class'] = y_pred
                
                # 二分类直接映射
                if classification_type == 'binary':
                    signals_df['signal'] = signals_df['predicted_class'].map({0: 'sell', 1: 'buy'})
                else:
                    # 多分类映射
                    class_to_signal = {
                        0: 'sell',  # 大跌
                        1: 'sell',  # 小跌
                        2: 'hold',  # 持平
                        3: 'buy',   # 小涨
                        4: 'buy'    # 大涨
                    }
                    signals_df['signal'] = signals_df['predicted_class'].map(class_to_signal)
            
            # 保存交易信号
            signal_file_path = os.path.join(self.model_dir, f"{symbol}_trading_signals.csv")
            signals_df.to_csv(signal_file_path, index=False, encoding='utf-8')
            logger.info(f"交易信号已保存到 {signal_file_path}")
            
            # 标记任务完成
            self.state_manager.complete_task(task_id, results={
                "status": "success",
                "symbol": symbol,
                "model_type": model_type,
                "signal_file_path": signal_file_path,
                "signal_count": {
                    "buy": len(signals_df[signals_df['signal'] == 'buy']),
                    "sell": len(signals_df[signals_df['signal'] == 'sell']),
                    "hold": len(signals_df[signals_df['signal'] == 'hold'])
                }
            })
            
            logger.info(f"交易信号生成完成，共生成 {len(signals_df)} 条信号")
            logger.info(f"信号分布：买入 {len(signals_df[signals_df['signal'] == 'buy'])} 条，卖出 {len(signals_df[signals_df['signal'] == 'sell'])} 条，持有 {len(signals_df[signals_df['signal'] == 'hold'])} 条")
            
            return signals_df
            
        except Exception as e:
            logger.error(f"生成交易信号失败: {str(e)}")
            self.state_manager.fail_task(task_id, error_message=str(e))
            return None
    
    def calculate_expected_returns(self, returns_df, method='historical'):
        """
        计算预期收益率
        returns_df: 各资产的收益率DataFrame，索引为日期，列为资产代码
        method: 计算方法，可选 'historical'（历史平均）、'exponential'（指数加权）
        
        Returns:
            Series: 各资产的预期收益率
        """
        logger.info(f"计算预期收益率，方法：{method}")
        
        if method == 'historical':
            expected_returns = returns_df.mean()
        elif method == 'exponential':
            expected_returns = returns_df.ewm(span=252).mean().iloc[-1]
        else:
            raise ValueError(f"不支持的预期收益率计算方法：{method}")
        
        logger.info(f"预期收益率计算完成")
        return expected_returns
    
    def calculate_covariance_matrix(self, returns_df, method='historical'):
        """
        计算协方差矩阵
        returns_df: 各资产的收益率DataFrame，索引为日期，列为资产代码
        method: 计算方法，可选 'historical'（历史协方差）、'exponential'（指数加权）
        
        Returns:
            DataFrame: 协方差矩阵
        """
        logger.info(f"计算协方差矩阵，方法：{method}")
        
        if method == 'historical':
            cov_matrix = returns_df.cov()
        elif method == 'exponential':
            cov_matrix = returns_df.ewm(span=252).cov().iloc[-len(returns_df.columns):]
        else:
            raise ValueError(f"不支持的协方差矩阵计算方法：{method}")
        
        logger.info(f"协方差矩阵计算完成")
        return cov_matrix
    
    def portfolio_volatility(self, weights, cov_matrix):
        """
        计算投资组合波动率
        weights: 资产权重数组
        cov_matrix: 协方差矩阵
        
        Returns:
            float: 投资组合波动率
        """
        return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
    
    def portfolio_return(self, weights, expected_returns):
        """
        计算投资组合收益率
        weights: 资产权重数组
        expected_returns: 预期收益率数组
        
        Returns:
            float: 投资组合收益率
        """
        return np.sum(weights * expected_returns)
    
    def sharpe_ratio(self, weights, expected_returns, cov_matrix, risk_free_rate=0.03):
        """
        计算夏普比率
        weights: 资产权重数组
        expected_returns: 预期收益率数组
        cov_matrix: 协方差矩阵
        risk_free_rate: 无风险利率，默认为3%
        
        Returns:
            float: 夏普比率
        """
        port_return = self.portfolio_return(weights, expected_returns)
        port_volatility = self.portfolio_volatility(weights, cov_matrix)
        return (port_return - risk_free_rate) / port_volatility
    
    def optimize_portfolio(self, expected_returns, cov_matrix, optimization_type='max_sharpe', 
                         risk_free_rate=0.03, constraints=None, bounds=None):
        """
        投资组合优化
        expected_returns: 预期收益率数组
        cov_matrix: 协方差矩阵
        optimization_type: 优化类型，可选 'max_sharpe'（最大夏普比率）、'min_volatility'（最小波动率）、
                           'max_return'（最大收益）、'efficient_risk'（给定风险下最大收益）
        risk_free_rate: 无风险利率，默认为3%
        constraints: 自定义约束条件
        bounds: 资产权重边界，默认为(0, 1)即不允许做空
        
        Returns:
            dict: 包含最优权重、预期收益、波动率和夏普比率的字典
        """
        logger.info(f"开始投资组合优化，优化类型：{optimization_type}")
        
        # 获取资产数量
        num_assets = len(expected_returns)
        
        # 默认约束：权重和为1
        default_constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
        
        if constraints:
            all_constraints = default_constraints + constraints
        else:
            all_constraints = default_constraints
        
        # 默认边界：不允许做空
        if bounds is None:
            bounds = tuple((0, 1) for asset in range(num_assets))
        
        # 初始权重：等权重
        initial_weights = np.array([1.0 / num_assets] * num_assets)
        
        # 根据优化类型定义目标函数
        if optimization_type == 'max_sharpe':
            # 最大化夏普比率，即最小化负夏普比率
            objective = lambda weights: -self.sharpe_ratio(weights, expected_returns, cov_matrix, risk_free_rate)
        elif optimization_type == 'min_volatility':
            # 最小化波动率
            objective = lambda weights: self.portfolio_volatility(weights, cov_matrix)
        elif optimization_type == 'max_return':
            # 最大化收益
            objective = lambda weights: -self.portfolio_return(weights, expected_returns)
        else:
            raise ValueError(f"不支持的优化类型：{optimization_type}")
        
        # 执行优化
        result = minimize(objective, initial_weights, method='SLSQP', 
                         bounds=bounds, constraints=all_constraints)
        
        if not result.success:
            logger.error(f"投资组合优化失败：{result.message}")
            raise ValueError(f"投资组合优化失败：{result.message}")
        
        # 获取最优权重
        optimal_weights = result.x
        
        # 计算投资组合指标
        port_return = self.portfolio_return(optimal_weights, expected_returns)
        port_volatility = self.portfolio_volatility(optimal_weights, cov_matrix)
        sharpe = self.sharpe_ratio(optimal_weights, expected_returns, cov_matrix, risk_free_rate)
        
        logger.info(f"投资组合优化完成")
        logger.info(f"最优权重：{dict(zip(expected_returns.index, optimal_weights))}")
        logger.info(f"预期收益：{port_return:.4f}，波动率：{port_volatility:.4f}，夏普比率：{sharpe:.4f}")
        
        return {
            'weights': optimal_weights,
            'expected_return': port_return,
            'volatility': port_volatility,
            'sharpe_ratio': sharpe,
            'optimization_type': optimization_type
        }
    
    def generate_efficient_frontier(self, expected_returns, cov_matrix, num_points=100, bounds=None):
        """
        生成有效前沿
        expected_returns: 预期收益率数组
        cov_matrix: 协方差矩阵
        num_points: 有效前沿上的点数量
        bounds: 资产权重边界
        
        Returns:
            DataFrame: 包含有效前沿上各点的收益率、波动率和权重的DataFrame
        """
        logger.info(f"生成有效前沿，点数量：{num_points}")
        
        # 默认边界：不允许做空
        if bounds is None:
            bounds = tuple((0, 1) for asset in range(len(expected_returns)))
        
        # 生成目标收益率范围
        min_return = self.portfolio_return(np.zeros(len(expected_returns)), expected_returns)
        max_return = self.portfolio_return(np.ones(len(expected_returns)) / len(expected_returns), expected_returns)
        target_returns = np.linspace(min_return, max_return, num_points)
        
        # 有效前沿数据
        efficient_frontier = []
        
        for target_return in target_returns:
            # 约束：权重和为1，且达到目标收益率
            constraints = [
                {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},
                {'type': 'eq', 'fun': lambda x: self.portfolio_return(x, expected_returns) - target_return}
            ]
            
            # 初始权重
            initial_weights = np.array([1.0 / len(expected_returns)] * len(expected_returns))
            
            # 最小化波动率
            result = minimize(self.portfolio_volatility, initial_weights, args=(cov_matrix,), 
                            method='SLSQP', bounds=bounds, constraints=constraints)
            
            if result.success:
                volatility = result.fun
                weights = result.x
                efficient_frontier.append({
                    'expected_return': target_return,
                    'volatility': volatility,
                    'weights': weights
                })
        
        # 转换为DataFrame
        ef_df = pd.DataFrame(efficient_frontier)
        
        logger.info(f"有效前沿生成完成，共 {len(ef_df)} 个点")
        return ef_df
    
    def get_portfolio_weights(self, symbols, optimization_type='max_sharpe', look_back=252, 
                           expected_return_method='historical', cov_method='historical',
                           risk_free_rate=0.03):
        """
        获取投资组合权重
        symbols: 资产代码列表，如['600000', '600001', '000001']
        optimization_type: 优化类型，可选 'max_sharpe'、'min_volatility'、'max_return'
        look_back: 回看周期，默认为252天
        expected_return_method: 预期收益率计算方法
        cov_method: 协方差矩阵计算方法
        risk_free_rate: 无风险利率
        
        Returns:
            dict: 包含最优权重和相关指标的字典
        """
        logger.info(f"获取投资组合权重，资产列表：{symbols}，优化类型：{optimization_type}")
        
        # 加载所有资产的处理后数据
        returns_data = {}
        for symbol in symbols:
            df = self.load_processed_data(symbol)
            if df is not None:
                # 计算日收益率
                df['return'] = df['close'].pct_change()
                returns_data[symbol] = df[['date', 'return']].set_index('date')['return']
        
        # 创建收益率DataFrame
        returns_df = pd.DataFrame(returns_data)
        
        # 计算预期收益率和协方差矩阵
        expected_returns = self.calculate_expected_returns(returns_df, method=expected_return_method)
        cov_matrix = self.calculate_covariance_matrix(returns_df, method=cov_method)
        
        # 执行优化
        optimal_portfolio = self.optimize_portfolio(expected_returns, cov_matrix, 
                                                  optimization_type=optimization_type, 
                                                  risk_free_rate=risk_free_rate)
        
        # 将权重转换为字典格式
        weights_dict = dict(zip(symbols, optimal_portfolio['weights']))
        optimal_portfolio['weights_dict'] = weights_dict
        
        logger.info(f"投资组合权重计算完成，最优权重：{weights_dict}")
        return optimal_portfolio
    
    def plot_efficient_frontier(self, ef_df, optimal_portfolio=None, risk_free_rate=0.03):
        """
        绘制有效前沿
        ef_df: 有效前沿DataFrame，包含expected_return和volatility列
        optimal_portfolio: 最优投资组合字典，用于标记
        risk_free_rate: 无风险利率，用于绘制资本市场线
        """
        logger.info("绘制有效前沿")
        
        # 创建图表
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # 绘制有效前沿
        ax.plot(ef_df['volatility'], ef_df['expected_return'], 'b-', label='有效前沿')
        
        # 标记最优投资组合
        if optimal_portfolio:
            ax.scatter(optimal_portfolio['volatility'], optimal_portfolio['expected_return'], 
                      marker='*', s=200, c='r', label=f'最优组合 ({optimal_portfolio["optimization_type"]})')
        
        # 设置图表属性
        ax.set_xlabel('波动率 (风险)')
        ax.set_ylabel('预期收益率')
        ax.set_title('投资组合有效前沿')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)
        
        # 保存图表
        fig_path = os.path.join(self.model_dir, "efficient_frontier.png")
        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
        logger.info(f"有效前沿图已保存到 {fig_path}")
        
        plt.close(fig)
        logger.info("有效前沿图绘制完成")
    
    def extract_market_state_features(self, df, look_back=20):
        """
        提取市场状态特征
        df: 包含价格数据的DataFrame，必须包含'close'列
        look_back: 回看周期，默认为20天
        
        Returns:
            DataFrame: 包含市场状态特征的数据
        """
        logger.info(f"提取市场状态特征，回看周期：{look_back}")
        
        # 复制数据以避免修改原始数据
        df = df.copy()
        
        # 计算收益率
        df['return'] = df['close'].pct_change()
        
        # 计算波动率（滚动标准差）
        df['volatility'] = df['return'].rolling(window=look_back).std() * np.sqrt(252)
        
        # 计算收益率均值
        df['return_mean'] = df['return'].rolling(window=look_back).mean() * 252
        
        # 计算趋势强度（基于MACD）
        df['ema12'] = df['close'].ewm(span=12).mean()
        df['ema26'] = df['close'].ewm(span=26).mean()
        df['macd'] = df['ema12'] - df['ema26']
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        df['macd_histogram'] = df['macd'] - df['macd_signal']
        df['trend_strength'] = np.where(df['macd'] > df['macd_signal'], 1, -1) * df['macd_histogram'].abs()
        
        # 计算相对强弱指数（RSI）
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        avg_gain = gain.rolling(window=look_back).mean()
        avg_loss = loss.rolling(window=look_back).mean()
        rs = avg_gain / avg_loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # 计算布林带指标
        df['bb_middle'] = df['close'].rolling(window=look_back).mean()
        df['bb_std'] = df['close'].rolling(window=look_back).std()
        df['bb_upper'] = df['bb_middle'] + 2 * df['bb_std']
        df['bb_lower'] = df['bb_middle'] - 2 * df['bb_std']
        df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
        
        # 计算市场动量
        df['momentum'] = df['close'] / df['close'].shift(look_back) - 1
        
        # 计算成交量变化率
        if 'volume' in df.columns:
            df['volume_change'] = df['volume'].pct_change()
            df['volume_ma_ratio'] = df['volume'] / df['volume'].rolling(window=look_back).mean()
        
        # 选择市场状态特征
        market_state_features = [
            'return', 'volatility', 'return_mean', 'trend_strength', 
            'rsi', 'bb_width', 'momentum'
        ]
        
        if 'volume_change' in df.columns:
            market_state_features.extend(['volume_change', 'volume_ma_ratio'])
        
        # 填充NaN值
        df = df.dropna()
        
        logger.info(f"市场状态特征提取完成，共 {len(market_state_features)} 个特征")
        return df, market_state_features
    
    def classify_market_state(self, df, look_back=20, state_type='four_state'):
        """
        对市场状态进行分类
        df: 包含价格数据的DataFrame，必须包含'close'列
        look_back: 回看周期，默认为20天
        state_type: 市场状态类型，可选 'four_state'（牛市、熊市、高波动、横盘）或 'volatility'（基于波动率的状态）
        
        Returns:
            DataFrame: 包含市场状态分类的数据
        """
        logger.info(f"对市场状态进行分类，状态类型：{state_type}")
        
        # 提取市场状态特征
        df, _ = self.extract_market_state_features(df, look_back=look_back)
        
        # 基于不同的状态类型进行分类
        if state_type == 'four_state':
            # 四状态分类：牛市、熊市、高波动、横盘
            
            # 定义阈值
            trend_threshold = 0.001 * look_back  # 趋势强度阈值
            volatility_threshold = df['volatility'].quantile(0.7)  # 波动率高的30%
            
            # 计算未来收益率（用于评估当前状态）
            df['future_return'] = df['close'].pct_change(periods=5).shift(-5)
            
            # 创建状态标签
            def get_four_state_label(row):
                if row['future_return'] > trend_threshold and row['volatility'] <= volatility_threshold:
                    return '牛市'
                elif row['future_return'] < -trend_threshold and row['volatility'] <= volatility_threshold:
                    return '熊市'
                elif row['volatility'] > volatility_threshold:
                    return '高波动'
                else:
                    return '横盘'
            
            df['market_state'] = df.apply(get_four_state_label, axis=1)
        elif state_type == 'volatility':
            # 基于波动率的三状态分类：低波动、中波动、高波动
            df['market_state'] = pd.qcut(df['volatility'], q=3, labels=['低波动', '中波动', '高波动'])
        else:
            raise ValueError(f"不支持的市场状态类型：{state_type}")
        
        # 编码市场状态
        from sklearn.preprocessing import LabelEncoder
        le = LabelEncoder()
        df['market_state_code'] = le.fit_transform(df['market_state'])
        
        logger.info(f"市场状态分类完成，状态分布：\n{df['market_state'].value_counts()}")
        return df, le
    
    def train_market_state_model(self, symbol, look_back=20, state_type='four_state', 
                               model_type='random_forest', tune_params=False):
        """
        训练市场状态分类模型
        symbol: 资产代码
        look_back: 回看周期，默认为20天
        state_type: 市场状态类型
        model_type: 模型类型，可选 'logistic_regression'、'random_forest'、'svc'
        tune_params: 是否进行参数调优
        
        Returns:
            tuple: 包含模型、特征缩放器、标签编码器和评估指标的元组
        """
        logger.info(f"训练市场状态分类模型，资产：{symbol}，模型类型：{model_type}")
        
        # 加载数据
        df = self.load_processed_data(symbol)
        if df is None:
            return None
        
        # 提取市场状态特征和分类
        df, le = self.classify_market_state(df, look_back=look_back, state_type=state_type)
        
        # 准备特征和标签
        feature_cols = ['return', 'volatility', 'return_mean', 'trend_strength', 
                       'rsi', 'bb_width', 'momentum']
        
        if 'volume_change' in df.columns:
            feature_cols.extend(['volume_change', 'volume_ma_ratio'])
        
        X = df[feature_cols]
        y = df['market_state_code']
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # 特征缩放
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # 训练模型
        if model_type == 'logistic_regression':
            model = LogisticRegression(random_state=42, multi_class='ovr')
        elif model_type == 'random_forest':
            model = RandomForestClassifier(n_estimators=100, random_state=42)
        elif model_type == 'svc':
            model = SVC(random_state=42, probability=True)
        else:
            raise ValueError(f"不支持的模型类型：{model_type}")
        
        model.fit(X_train_scaled, y_train)
        
        # 预测
        y_pred = model.predict(X_test_scaled)
        y_pred_proba = model.predict_proba(X_test_scaled) if hasattr(model, 'predict_proba') else None
        
        # 评估模型
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, average='weighted')
        recall = recall_score(y_test, y_pred, average='weighted')
        f1 = f1_score(y_test, y_pred, average='weighted')
        
        logger.info(f"市场状态分类模型训练完成")
        logger.info(f"准确率：{accuracy:.4f}，精确率：{precision:.4f}，召回率：{recall:.4f}，F1分数：{f1:.4f}")
        
        # 保存模型
        model_filename = f"{symbol}_market_state_{model_type}_{state_type}_model.pkl"
        model_path = os.path.join(self.model_save_dir, model_filename)
        
        model_info = {
            'model': model,
            'scaler': scaler,
            'label_encoder': le,
            'feature_cols': feature_cols,
            'look_back': look_back,
            'state_type': state_type,
            'model_type': model_type
        }
        
        joblib.dump(model_info, model_path)
        logger.info(f"市场状态分类模型已保存到 {model_path}")
        
        return model, scaler, le, {'accuracy': accuracy, 'precision': precision, 'recall': recall, 'f1': f1}
    
    def predict_market_state(self, symbol, model_path=None):
        """
        预测市场状态
        symbol: 资产代码
        model_path: 模型路径，如果不提供则使用默认路径
        
        Returns:
            tuple: 包含预测的市场状态和概率
        """
        logger.info(f"预测市场状态，资产：{symbol}")
        
        # 加载数据
        df = self.load_processed_data(symbol)
        if df is None:
            return None
        
        # 加载模型
        if model_path is None:
            # 使用默认模型路径
            model_files = glob.glob(os.path.join(self.model_save_dir, f"{symbol}_market_state_*.pkl"))
            if not model_files:
                logger.error(f"未找到市场状态分类模型文件")
                return None
            model_path = model_files[-1]  # 使用最新的模型
        
        model_info = joblib.load(model_path)
        model = model_info['model']
        scaler = model_info['scaler']
        le = model_info['label_encoder']
        feature_cols = model_info['feature_cols']
        look_back = model_info['look_back']
        
        # 提取最新的市场状态特征
        df, _ = self.extract_market_state_features(df, look_back=look_back)
        latest_features = df[feature_cols].iloc[-1:]
        
        # 缩放特征
        latest_features_scaled = scaler.transform(latest_features)
        
        # 预测
        predicted_code = model.predict(latest_features_scaled)[0]
        predicted_state = le.inverse_transform([predicted_code])[0]
        
        # 预测概率
        predicted_proba = None
        if hasattr(model, 'predict_proba'):
            predicted_proba = model.predict_proba(latest_features_scaled)[0]
            proba_dict = dict(zip(le.classes_, predicted_proba))
        
        logger.info(f"预测的市场状态：{predicted_state}")
        if predicted_proba is not None:
            logger.info(f"预测概率：{proba_dict}")
        
        return predicted_state, predicted_proba
    
    def plot_market_states(self, df, symbol):
        """
        绘制市场状态变化图
        df: 包含市场状态分类的数据
        symbol: 资产代码
        """
        logger.info(f"绘制市场状态变化图，资产：{symbol}")
        
        # 复制数据以避免修改原始数据
        df = df.copy()
        
        # 确保日期列是字符串格式，避免matplotlib的datetime64转换问题
        df['date_str'] = df['date'].astype(str)
        
        # 创建图表
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 12), sharex=True)
        
        # 绘制价格走势
        ax1.plot(range(len(df)), df['close'], label='收盘价', color='blue')
        ax1.set_title(f'{symbol} 价格走势与市场状态')
        ax1.set_ylabel('价格')
        ax1.legend(loc='best')
        ax1.grid(True, alpha=0.3)
        
        # 绘制市场状态
        market_state_colors = {
            '牛市': 'green',
            '熊市': 'red',
            '高波动': 'orange',
            '横盘': 'gray',
            '低波动': 'green',
            '中波动': 'yellow',
            '高波动': 'red'
        }
        
        # 将market_state转换为数值以便绘制
        state_values = {
            '牛市': 3,
            '高波动': 2,
            '横盘': 1,
            '熊市': 0,
            '高波动': 2,
            '中波动': 1,
            '低波动': 0
        }
        
        df['state_value'] = df['market_state'].map(state_values)
        
        # 绘制市场状态
        for state, color in market_state_colors.items():
            mask = df['market_state'] == state
            ax2.scatter(range(len(df[mask])), df.loc[mask, 'state_value'], 
                       label=state, color=color, alpha=0.6, s=50)
        
        ax2.set_title('市场状态变化')
        ax2.set_xlabel('样本索引')
        ax2.set_ylabel('市场状态')
        ax2.set_yticks(list(state_values.values()))
        ax2.set_yticklabels(list(state_values.keys()))
        ax2.legend(loc='best')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # 保存图表
        fig_path = os.path.join(self.model_dir, f"{symbol}_market_states.png")
        plt.savefig(fig_path, dpi=300, bbox_inches='tight')
        logger.info(f"市场状态变化图已保存到 {fig_path}")
        
        plt.close(fig)
        logger.info("市场状态变化图绘制完成")
    
    def prepare_high_frequency_features(self, df, look_back=10, prediction_horizon=1):
        """
        准备高频数据特征
        df: 高频交易数据DataFrame，包含timestamp, price, volume, bid_price, ask_price, bid_volume, ask_volume等列
        look_back: 回看周期，单位为高频数据的时间间隔
        prediction_horizon: 预测 horizon，单位为高频数据的时间间隔
        
        Returns:
            X: 特征数据
            y: 标签数据（未来prediction_horizon的价格变化）
            feature_cols: 特征列名称
            scaler: 特征缩放器
        """
        logger.info(f"准备高频数据特征，回看周期：{look_back}，预测 horizon：{prediction_horizon}")
        
        # 复制DataFrame以避免SettingWithCopyWarning
        df = df.copy()
        
        # 计算价格变化
        df['price_change'] = df['price'].diff()
        
        # 计算收益率
        df['return'] = df['price'].pct_change()
        
        # 计算买卖价差
        df['spread'] = df['ask_price'] - df['bid_price']
        
        # 计算订单簿不平衡
        df['order_book_imbalance'] = (df['bid_volume'] - df['ask_volume']) / (df['bid_volume'] + df['ask_volume'])
        
        # 计算成交量加权平均价格 (VWAP)
        df['vwap'] = (df['price'] * df['volume']).cumsum() / df['volume'].cumsum()
        
        # 计算滚动统计特征
        rolling_window = 5
        df['rolling_return_std'] = df['return'].rolling(window=rolling_window).std()
        df['rolling_volume_mean'] = df['volume'].rolling(window=rolling_window).mean()
        df['rolling_spread_mean'] = df['spread'].rolling(window=rolling_window).mean()
        
        # 生成滞后特征
        lag_features = ['price', 'volume', 'spread', 'order_book_imbalance', 'return']
        for feature in lag_features:
            for i in range(1, look_back + 1):
                df[f'{feature}_lag_{i}'] = df[feature].shift(i)
        
        # 生成目标变量：未来prediction_horizon的价格变化方向
        df['future_price'] = df['price'].shift(-prediction_horizon)
        df['future_return'] = df['future_price'] / df['price'] - 1
        df['label'] = np.where(df['future_return'] > 0, 1, 0)  # 二分类：涨(1)或跌(0)
        
        # 移除包含NaN值的行
        df = df.dropna()
        
        # 选择特征列
        feature_cols = [col for col in df.columns if col not in ['timestamp', 'price', 'future_price', 'future_return', 'label']]
        feature_cols = [col for col in feature_cols if df[col].dtype in ['float64', 'int64']]
        
        # 准备特征和标签
        X = df[feature_cols].values
        y = df['label'].values
        
        # 特征标准化
        scaler = StandardScaler()
        X = scaler.fit_transform(X)
        
        logger.info(f"高频特征准备完成，特征数量：{X.shape[1]}，样本数量：{X.shape[0]}")
        return X, y, feature_cols, scaler
    
    def train_high_frequency_model(self, X, y, model_type='random_forest'):
        """
        训练高频预测模型
        X: 特征数据
        y: 标签数据
        model_type: 模型类型，可选 'logistic_regression'、'random_forest'、'svc'
        
        Returns:
            model: 训练好的模型
            metrics: 模型评估指标
        """
        logger.info(f"训练高频预测模型，模型类型：{model_type}")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # 训练模型
        if model_type == 'logistic_regression':
            model = LogisticRegression(random_state=42)
            model.fit(X_train, y_train)
        elif model_type == 'random_forest':
            model = RandomForestClassifier(n_estimators=100, random_state=42)
            model.fit(X_train, y_train)
        elif model_type == 'svc':
            model = SVC(random_state=42, probability=True)
            model.fit(X_train, y_train)
        else:
            logger.error(f"不支持的模型类型：{model_type}")
            return None, None
        
        # 预测
        y_pred = model.predict(X_test)
        y_pred_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, 'predict_proba') else None
        
        # 评估模型
        metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred),
            'recall': recall_score(y_test, y_pred),
            'f1_score': f1_score(y_test, y_pred)
        }
        
        # 如果是二分类且支持概率预测，添加AUC指标
        if y_pred_proba is not None:
            metrics['auc'] = roc_auc_score(y_test, y_pred_proba)
        
        logger.info(f"高频预测模型训练完成，准确率：{metrics['accuracy']:.4f}，F1分数：{metrics['f1_score']:.4f}")
        return model, metrics
    
    def predict_short_term_movement(self, model, scaler, current_data, feature_cols, look_back=10):
        """
        预测短期价格变动
        model: 训练好的高频预测模型
        scaler: 特征缩放器
        current_data: 当前高频数据，包含最近look_back个时间点的数据
        feature_cols: 特征列名称
        look_back: 回看周期
        
        Returns:
            prediction: 预测结果（1表示涨，0表示跌）
            probability: 预测概率（如果模型支持）
        """
        logger.info("预测短期价格变动")
        
        # 确保current_data包含足够的历史数据
        if len(current_data) < look_back:
            logger.error(f"当前数据不足，需要至少{look_back}个时间点的数据")
            return None, None
        
        # 使用最近look_back个时间点的数据
        recent_data = current_data[-look_back:].copy()
        
        # 计算特征（与prepare_high_frequency_features方法一致）
        # 计算价格变化
        recent_data['price_change'] = recent_data['price'].diff()
        
        # 计算收益率
        recent_data['return'] = recent_data['price'].pct_change()
        
        # 计算买卖价差
        recent_data['spread'] = recent_data['ask_price'] - recent_data['bid_price']
        
        # 计算订单簿不平衡
        recent_data['order_book_imbalance'] = (recent_data['bid_volume'] - recent_data['ask_volume']) / (recent_data['bid_volume'] + recent_data['ask_volume'])
        
        # 计算成交量加权平均价格 (VWAP)
        recent_data['vwap'] = (recent_data['price'] * recent_data['volume']).cumsum() / recent_data['volume'].cumsum()
        
        # 计算滚动统计特征
        rolling_window = 5
        recent_data['rolling_return_std'] = recent_data['return'].rolling(window=rolling_window).std()
        recent_data['rolling_volume_mean'] = recent_data['volume'].rolling(window=rolling_window).mean()
        recent_data['rolling_spread_mean'] = recent_data['spread'].rolling(window=rolling_window).mean()
        
        # 生成滞后特征
        lag_features = ['price', 'volume', 'spread', 'order_book_imbalance', 'return']
        for feature in lag_features:
            for i in range(1, look_back + 1):
                recent_data[f'{feature}_lag_{i}'] = recent_data[feature].shift(i)
        
        # 只使用最后一行数据进行预测
        latest_data = recent_data.iloc[-1]
        
        # 选择特征
        X = latest_data[feature_cols].values.reshape(1, -1)
        
        # 特征标准化
        X_scaled = scaler.transform(X)
        
        # 预测
        prediction = model.predict(X_scaled)[0]
        probability = model.predict_proba(X_scaled)[:, 1][0] if hasattr(model, 'predict_proba') else None
        
        logger.info(f"短期价格预测结果：{'涨' if prediction == 1 else '跌'}，概率：{probability:.4f}")
        return prediction, probability
    
    def process_order_flow_data(self, order_flow_df):
        """
        处理订单流数据
        order_flow_df: 订单流数据DataFrame，包含timestamp, order_type, price, volume等列
        
        Returns:
            processed_df: 处理后的订单流数据，包含各种订单流特征
        """
        logger.info("处理订单流数据")
        
        # 复制DataFrame以避免SettingWithCopyWarning
        df = order_flow_df.copy()
        
        # 计算累积成交量
        df['cumulative_volume'] = df['volume'].cumsum()
        
        # 区分买单和卖单
        df['is_buy'] = np.where(df['order_type'] == 'buy', 1, 0)
        df['is_sell'] = np.where(df['order_type'] == 'sell', 1, 0)
        
        # 计算累积买单和卖单成交量
        df['cumulative_buy_volume'] = (df['is_buy'] * df['volume']).cumsum()
        df['cumulative_sell_volume'] = (df['is_sell'] * df['volume']).cumsum()
        
        # 计算订单流不平衡
        df['order_flow_imbalance'] = (df['cumulative_buy_volume'] - df['cumulative_sell_volume']) / df['cumulative_volume']
        
        # 计算最近N笔交易的订单流不平衡
        window_sizes = [5, 10, 20]
        for window in window_sizes:
            df[f'order_flow_imbalance_{window}'] = df['is_buy'].rolling(window=window).sum() - df['is_sell'].rolling(window=window).sum()
            df[f'order_flow_imbalance_{window}'] = df[f'order_flow_imbalance_{window}'] / window
        
        # 计算价格冲击
        df['price_impact'] = df['price'].diff() / df['volume']
        
        logger.info("订单流数据处理完成")
        return df
    
    def generate_microstructure_features(self, df, window_sizes=[5, 10, 20]):
        """
        生成微观结构特征
        df: 高频交易数据DataFrame
        window_sizes: 滚动窗口大小列表
        
        Returns:
            df: 包含微观结构特征的数据
        """
        logger.info("生成微观结构特征")
        
        # 复制DataFrame以避免SettingWithCopyWarning
        df = df.copy()
        
        # 1. 流动性特征
        # 买卖价差
        df['spread'] = df['ask_price'] - df['bid_price']
        df['relative_spread'] = df['spread'] / df['price']
        
        # 订单簿深度
        df['depth'] = df['bid_volume'] + df['ask_volume']
        
        # 2. 波动性特征
        for window in window_sizes:
            df[f'volatility_{window}'] = df['price'].rolling(window=window).std()
            df[f'return_volatility_{window}'] = df['price'].pct_change().rolling(window=window).std()
        
        # 3. 交易量特征
        for window in window_sizes:
            df[f'volume_mean_{window}'] = df['volume'].rolling(window=window).mean()
            df[f'volume_std_{window}'] = df['volume'].rolling(window=window).std()
        
        # 4. 价格跳跃检测（基于Z-score）
        df['price_jump'] = 0
        returns = df['price'].pct_change()
        return_mean = returns.rolling(window=20).mean()
        return_std = returns.rolling(window=20).std()
        z_score = (returns - return_mean) / return_std
        df.loc[z_score.abs() > 3, 'price_jump'] = 1
        
        # 5. 趋势特征
        for window in window_sizes:
            df[f'trend_{window}'] = df['price'].rolling(window=window).apply(lambda x: np.polyfit(range(window), x, 1)[0])
        
        logger.info("微观结构特征生成完成")
        return df
    
    def simulate_high_frequency_data(self, symbol, start_datetime, end_datetime, interval_seconds=1):
        """
        模拟高频交易数据
        symbol: 股票代码
        start_datetime: 开始时间
        end_datetime: 结束时间
        interval_seconds: 数据间隔，单位秒
        
        Returns:
            df: 模拟的高频交易数据
        """
        logger.info(f"模拟高频交易数据，股票代码：{symbol}，时间间隔：{interval_seconds}秒")
        
        # 生成时间序列
        timestamps = pd.date_range(start=start_datetime, end=end_datetime, freq=f'{interval_seconds}S')
        
        # 生成模拟价格数据（基于随机游走）
        np.random.seed(int(symbol))
        base_price = 10.0
        prices = []
        current_price = base_price
        
        for _ in range(len(timestamps)):
            # 价格波动
            change = np.random.normal(0, 0.001)  # 均值0，标准差0.1%
            current_price *= (1 + change)
            prices.append(current_price)
        
        # 生成成交量数据
        volumes = np.random.normal(1000, 500, len(timestamps)).astype(int)  # 均值1000股，标准差500股
        volumes = np.maximum(volumes, 100)  # 最小成交量100股
        
        # 生成买卖盘数据
        bid_prices = [p * (1 - np.random.uniform(0, 0.0005)) for p in prices]  # 买一价略低于当前价
        ask_prices = [p * (1 + np.random.uniform(0, 0.0005)) for p in prices]  # 卖一价略高于当前价
        bid_volumes = np.random.normal(5000, 2000, len(timestamps)).astype(int)  # 买一量
        ask_volumes = np.random.normal(5000, 2000, len(timestamps)).astype(int)  # 卖一量
        
        # 创建DataFrame
        df = pd.DataFrame({
            'timestamp': timestamps,
            'price': prices,
            'volume': volumes,
            'bid_price': bid_prices,
            'ask_price': ask_prices,
            'bid_volume': bid_volumes,
            'ask_volume': ask_volumes
        })
        
        logger.info(f"高频交易数据模拟完成，共 {len(df)} 条记录")
        return df
    
    def backtest_high_frequency_strategy(self, df, model, scaler, feature_cols, look_back=10, prediction_horizon=1, commission=0.001, interval_seconds=1):
        """
        回测高频交易策略
        df: 高频交易数据
        model: 训练好的高频预测模型
        scaler: 特征缩放器
        feature_cols: 特征列名称
        look_back: 回看周期
        prediction_horizon: 预测 horizon
        commission: 交易佣金率
        interval_seconds: 数据间隔，单位秒
        
        Returns:
            backtest_results: 回测结果
        """
        logger.info("回测高频交易策略")
        
        # 初始化回测结果
        backtest_results = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_return': 0.0,
            'profit_factor': 0.0,
            'max_drawdown': 0.0,
            'sharpe_ratio': 0.0
        }
        
        # 初始化持仓和资金
        position = 0  # 持仓量
        cash = 100000  # 初始资金
        portfolio_value = [cash]  # 组合价值历史
        trades = []  # 交易记录
        
        # 滑动窗口回测
        for i in range(look_back, len(df) - prediction_horizon):
            # 获取当前窗口数据
            current_window = df.iloc[i - look_back:i]
            
            # 预测短期价格变动
            prediction, probability = self.predict_short_term_movement(
                model, scaler, current_window, feature_cols, look_back
            )
            
            if prediction is None:
                continue
            
            # 当前价格和未来价格
            current_price = df.iloc[i]['price']
            future_price = df.iloc[i + prediction_horizon]['price']
            
            # 交易决策
            if prediction == 1 and position == 0:  # 预测上涨且为空仓，买入
                # 计算可买数量
                buy_quantity = int(cash * 0.95 / current_price)  # 使用95%的资金买入
                if buy_quantity > 0:
                    # 执行买入
                    cost = buy_quantity * current_price
                    commission_cost = cost * commission
                    cash -= (cost + commission_cost)
                    position = buy_quantity
                    
                    # 记录交易
                    trades.append({
                        'timestamp': df.iloc[i]['timestamp'],
                        'type': 'buy',
                        'price': current_price,
                        'quantity': buy_quantity,
                        'cost': cost + commission_cost,
                        'cash': cash,
                        'position': position,
                        'commission_cost': commission_cost
                    })
                    backtest_results['total_trades'] += 1
            elif prediction == 0 and position > 0:  # 预测下跌且有持仓，卖出
                # 执行卖出
                proceeds = position * current_price
                commission_cost = proceeds * commission
                cash += (proceeds - commission_cost)
                
                # 计算交易收益
                trade_return = (proceeds - commission_cost) - trades[-1]['cost']
                
                # 更新交易记录
                trades[-1]['exit_timestamp'] = df.iloc[i]['timestamp']
                trades[-1]['exit_price'] = current_price
                trades[-1]['proceeds'] = proceeds
                trades[-1]['commission_cost_exit'] = commission_cost
                trades[-1]['return'] = trade_return
                
                # 更新回测结果
                if trade_return > 0:
                    backtest_results['winning_trades'] += 1
                else:
                    backtest_results['losing_trades'] += 1
                
                position = 0
                backtest_results['total_trades'] += 1
            
            # 更新组合价值
            current_portfolio_value = cash + (position * current_price)
            portfolio_value.append(current_portfolio_value)
        
        # 计算最终回测结果
        if portfolio_value:
            backtest_results['total_return'] = (portfolio_value[-1] - portfolio_value[0]) / portfolio_value[0]
            
            # 计算最大回撤
            max_value = portfolio_value[0]
            max_drawdown = 0
            for value in portfolio_value:
                if value > max_value:
                    max_value = value
                drawdown = (max_value - value) / max_value
                if drawdown > max_drawdown:
                    max_drawdown = drawdown
            backtest_results['max_drawdown'] = max_drawdown
            
            # 计算夏普比率（假设无风险利率为0）
            daily_returns = [portfolio_value[i] / portfolio_value[i-1] - 1 for i in range(1, len(portfolio_value))]
            if daily_returns:
                mean_return = np.mean(daily_returns)
                return_std = np.std(daily_returns)
                if return_std > 0:
                    # 年化夏普比率，假设一年有252个交易日，每个交易日有(24*3600/interval_seconds)个数据点
                    annualization_factor = np.sqrt(252 * (24*3600/interval_seconds))
                    backtest_results['sharpe_ratio'] = mean_return / return_std * annualization_factor
        
        # 计算盈利因子
        if trades:
            total_profit = sum(trade['return'] for trade in trades if trade['return'] > 0)
            total_loss = sum(abs(trade['return']) for trade in trades if trade['return'] < 0)
            if total_loss > 0:
                backtest_results['profit_factor'] = total_profit / total_loss
        
        logger.info(f"高频交易策略回测完成，总交易次数：{backtest_results['total_trades']}，总收益率：{backtest_results['total_return']:.4f}")
        return backtest_results

if __name__ == "__main__":
    # 测试代码
    stock_model = StockModel()
    # 使用线性回归模型训练和评估
    # stock_model.train_and_evaluate('600000', model_type='linear', look_back=1)
    # 或者使用自动比较模型功能
    # stock_model.auto_compare_models('600000', look_back=1)
    # 测试投资组合优化
    # stock_model.get_portfolio_weights(['600000', '600001', '000001'], optimization_type='max_sharpe')