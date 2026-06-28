"""
生成原因：策略引擎核心，定义策略基类
关键信息：策略抽象、信号生成、回测接口
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from datetime import datetime
import pandas as pd
import logging

logger = logging.getLogger(__name__)

class StrategyBase(ABC):
    """
    策略基类
    所有策略类都需要继承此类
    """
    
    def __init__(self, name: str, params: Optional[Dict] = None):
        """
        初始化策略
        
        Args:
            name: 策略名称
            params: 策略参数
        """
        self.name = name
        self.params = params or {}
        self.positions: Dict[str, Dict] = {}  # 当前持仓 {code: {quantity, avg_price, ...}}
        self.signals: List[Dict] = []  # 交易信号记录
        logger.info(f"初始化策略: {name}, 参数: {params}")
    
    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> List[Dict]:
        """
        生成交易信号
        
        Args:
            data: 历史数据DataFrame
        
        Returns:
            信号列表 [{'code': '000001', 'action': 'BUY', 'price': 10.5, ...}]
        """
        pass
    
    @abstractmethod
    def calculate_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算技术指标
        
        Args:
            data: 原始数据
        
        Returns:
            添加了指标列的DataFrame
        """
        pass
    
    def validate_params(self, params: Dict) -> bool:
        """
        验证参数有效性
        
        Args:
            params: 策略参数
        
        Returns:
            是否有效
        """
        return True
    
    def get_strategy_info(self) -> Dict:
        """获取策略信息"""
        return {
            'name': self.name,
            'params': self.params,
            'positions': self.positions,
            'signal_count': len(self.signals)
        }

class MAStrategy(StrategyBase):
    """
    移动平均线策略
    当短期均线上穿长期均线时买入，下穿时卖出
    """
    
    def __init__(self, name: str = "移动平均线策略", params: Optional[Dict] = None):
        # 默认参数
        default_params = {
            'short_period': 5,   # 短期均线周期
            'long_period': 20,    # 长期均线周期
            'position_size': 100   # 仓位大小
        }
        
        if params:
            default_params.update(params)
        
        super().__init__(name, default_params)
    
    def calculate_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算MA指标"""
        df = data.copy()
        
        short_period = self.params['short_period']
        long_period = self.params['long_period']
        
        df[f'MA{short_period}'] = df['close'].rolling(window=short_period).mean()
        df[f'MA{long_period}'] = df['close'].rolling(window=long_period).mean()
        
        return df
    
    def generate_signals(self, data: pd.DataFrame) -> List[Dict]:
        """生成MA策略信号"""
        df = self.calculate_indicators(data)
        
        # 移除空值
        df = df.dropna()
        
        if len(df) < 2:
            return []
        
        signals = []
        short_ma_col = f"MA{self.params['short_period']}"
        long_ma_col = f"MA{self.params['long_period']}"
        
        # 遍历数据，生成信号
        for i in range(1, len(df)):
            prev_short = df.iloc[i-1][short_ma_col]
            prev_long = df.iloc[i-1][long_ma_col]
            curr_short = df.iloc[i][short_ma_col]
            curr_long = df.iloc[i][long_ma_col]
            
            # 金叉：短期均线上穿长期均线
            if prev_short <= prev_long and curr_short > curr_long:
                signals.append({
                    'code': df.iloc[i].get('code', '000001'),
                    'date': df.index[i].strftime('%Y-%m-%d'),
                    'action': 'BUY',
                    'price': df.iloc[i]['close'],
                    'short_ma': curr_short,
                    'long_ma': curr_long,
                    'reason': '金叉买入信号'
                })
            
            # 死叉：短期均线下穿长期均线
            elif prev_short >= prev_long and curr_short < curr_long:
                signals.append({
                    'code': df.iloc[i].get('code', '000001'),
                    'date': df.index[i].strftime('%Y-%m-%d'),
                    'action': 'SELL',
                    'price': df.iloc[i]['close'],
                    'short_ma': curr_short,
                    'long_ma': curr_long,
                    'reason': '死叉卖出信号'
                })
        
        self.signals.extend(signals)
        logger.info(f"MA策略生成 {len(signals)} 个信号")
        return signals

class MACDStrategy(StrategyBase):
    """
    MACD策略
    当MACD快线上穿慢线时买入，下穿时卖出
    """
    
    def __init__(self, name: str = "MACD策略", params: Optional[Dict] = None):
        default_params = {
            'fast_period': 12,    # 快线周期
            'slow_period': 26,    # 慢线周期
            'signal_period': 9,   # 信号线周期
            'position_size': 100
        }
        
        if params:
            default_params.update(params)
        
        super().__init__(name, default_params)
    
    def calculate_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算MACD指标"""
        df = data.copy()
        
        fast = self.params['fast_period']
        slow = self.params['slow_period']
        signal = self.params['signal_period']
        
        # 计算EMA
        df['EMA_fast'] = df['close'].ewm(span=fast, adjust=False).mean()
        df['EMA_slow'] = df['close'].ewm(span=slow, adjust=False).mean()
        
        # 计算DIF
        df['DIF'] = df['EMA_fast'] - df['EMA_slow']
        
        # 计算DEA
        df['DEA'] = df['DIF'].ewm(span=signal, adjust=False).mean()
        
        # 计算MACD柱
        df['MACD'] = (df['DIF'] - df['DEA']) * 2
        
        return df
    
    def generate_signals(self, data: pd.DataFrame) -> List[Dict]:
        """生成MACD策略信号"""
        df = self.calculate_indicators(data)
        df = df.dropna()
        
        if len(df) < 2:
            return []
        
        signals = []
        
        for i in range(1, len(df)):
            prev_dif = df.iloc[i-1]['DIF']
            prev_dea = df.iloc[i-1]['DEA']
            curr_dif = df.iloc[i]['DIF']
            curr_dea = df.iloc[i]['DEA']
            
            # DIF上穿DEA
            if prev_dif <= prev_dea and curr_dif > curr_dea:
                signals.append({
                    'code': df.iloc[i].get('code', '000001'),
                    'date': df.index[i].strftime('%Y-%m-%d'),
                    'action': 'BUY',
                    'price': df.iloc[i]['close'],
                    'dif': curr_dif,
                    'dea': curr_dea,
                    'macd': df.iloc[i]['MACD'],
                    'reason': 'DIF上穿DEA买入'
                })
            
            # DIF下穿DEA
            elif prev_dif >= prev_dea and curr_dif < curr_dea:
                signals.append({
                    'code': df.iloc[i].get('code', '000001'),
                    'date': df.index[i].strftime('%Y-%m-%d'),
                    'action': 'SELL',
                    'price': df.iloc[i]['close'],
                    'dif': curr_dif,
                    'dea': curr_dea,
                    'macd': df.iloc[i]['MACD'],
                    'reason': 'DIF下穿DEA卖出'
                })
        
        self.signals.extend(signals)
        logger.info(f"MACD策略生成 {len(signals)} 个信号")
        return signals
