"""
生成原因：策略引擎核心，实现回测引擎
关键信息：历史回测、绩效计算、多策略对比
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

class BacktestEngine:
    """
    回测引擎
    基于历史数据进行策略回测，计算绩效指标
    """
    
    def __init__(self, initial_capital: float = 100000.0):
        """
        初始化回测引擎
        
        Args:
            initial_capital: 初始资金
        """
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.positions: Dict[str, Dict] = {}  # 持仓 {code: {'quantity': 100, 'avg_price': 10.5, ...}}
        self.cash = initial_capital
        self.trades: List[Dict] = []  # 交易记录
        self.equity_curve: List[Dict] = []  # 资金曲线
        logger.info(f"回测引擎初始化，初始资金: {initial_capital}")
    
    def run_backtest(
        self,
        data: pd.DataFrame,
        strategy,
        commission_rate: float = 0.0003  # 万分之三的手续费
    ) -> Dict:
        """
        运行回测
        
        Args:
            data: 历史数据DataFrame（需包含date, open, high, low, close列）
            strategy: 策略实例
            commission_rate: 手续费率
        
        Returns:
            回测结果
        """
        logger.info(f"开始回测策略: {strategy.name}")
        
        # 重置状态
        self.capital = self.initial_capital
        self.cash = self.initial_capital
        self.positions.clear()
        self.trades.clear()
        self.equity_curve.clear()
        
        # 生成交易信号
        signals = strategy.generate_signals(data)
        
        # 创建信号字典 {date: signal}
        signal_dict = {}
        for signal in signals:
            signal_dict[signal['date']] = signal
        
        # 遍历每个交易日
        for idx, row in data.iterrows():
            date = row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date'])
            
            # 执行当天的交易信号
            if date in signal_dict:
                signal = signal_dict[date]
                self._execute_trade(signal, row, commission_rate)
            
            # 计算当日权益
            self._calculate_equity(row, date)
        
        # 计算绩效指标
        performance = self._calculate_performance()
        
        logger.info(f"回测完成，最终资金: {self.capital:.2f}, 总收益率: {performance['total_return']:.2%}")
        
        return {
            'strategy_name': strategy.name,
            'strategy_params': strategy.params,
            'initial_capital': self.initial_capital,
            'final_capital': self.capital,
            'total_return': performance['total_return'],
            'annualized_return': performance['annualized_return'],
            'sharpe_ratio': performance['sharpe_ratio'],
            'max_drawdown': performance['max_drawdown'],
            'win_rate': performance['win_rate'],
            'trade_count': len(self.trades),
            'performance': performance,
            'trades': self.trades,
            'equity_curve': self.equity_curve
        }
    
    def _execute_trade(self, signal: Dict, row: pd.Series, commission_rate: float):
        """
        执行交易
        
        Args:
            signal: 交易信号
            row: 当日数据
            commission_rate: 手续费率
        """
        action = signal['action']
        code = signal['code']
        price = signal['price']
        
        if action == 'BUY':
            # 买入
            quantity = int(self.cash / price / 100) * 100  # 整手买入
            if quantity > 0:
                amount = price * quantity
                commission = amount * commission_rate
                total_cost = amount + commission
                
                if self.cash >= total_cost:
                    self.cash -= total_cost
                    self.positions[code] = {
                        'quantity': quantity,
                        'avg_price': price,
                        'buy_date': signal['date']
                    }
                    
                    self.trades.append({
                        'date': signal['date'],
                        'code': code,
                        'action': 'BUY',
                        'price': price,
                        'quantity': quantity,
                        'amount': amount,
                        'commission': commission
                    })
                    
                    logger.debug(f"买入 {code}, 价格: {price}, 数量: {quantity}")
        
        elif action == 'SELL' and code in self.positions:
            # 卖出
            position = self.positions[code]
            quantity = position['quantity']
            amount = price * quantity
            commission = amount * commission_rate
            net_amount = amount - commission
            
            # 计算盈亏
            cost = position['avg_price'] * quantity
            profit = net_amount - cost
            profit_percent = profit / cost * 100 if cost > 0 else 0
            
            self.cash += net_amount
            del self.positions[code]
            
            self.trades.append({
                'date': signal['date'],
                'code': code,
                'action': 'SELL',
                'price': price,
                'quantity': quantity,
                'amount': amount,
                'commission': commission,
                'profit': profit,
                'profit_percent': profit_percent
            })
            
            logger.debug(f"卖出 {code}, 价格: {price}, 数量: {quantity}, 盈亏: {profit:.2f} ({profit_percent:.2%})")
    
    def _calculate_equity(self, row: pd.Series, date: str):
        """
        计算当日权益
        
        Args:
            row: 当日数据
            date: 日期
        """
        # 计算持仓市值
        position_value = 0.0
        for code, position in self.positions.items():
            position_value += position['quantity'] * row['close']
        
        # 当日总权益
        equity = self.cash + position_value
        
        self.equity_curve.append({
            'date': date,
            'equity': equity,
            'cash': self.cash,
            'position_value': position_value
        })
    
    def _calculate_performance(self) -> Dict:
        """
        计算绩效指标
        
        Returns:
            绩效指标字典
        """
        if not self.equity_curve:
            return {}
        
        equity_series = pd.Series([e['equity'] for e in self.equity_curve])
        
        # 总收益率
        total_return = (self.capital - self.initial_capital) / self.initial_capital
        
        # 年化收益率（假设250个交易日）
        trading_days = len(self.equity_curve)
        annualized_return = (1 + total_return) ** (250 / trading_days) - 1 if trading_days > 0 else 0
        
        # 最大回撤
        drawdown = (equity_series.cummax() - equity_series) / equity_series.cummax()
        max_drawdown = drawdown.max()
        
        # 夏普比率（假设无风险利率为3%）
        risk_free_rate = 0.03 / 250  # 日无风险利率
        returns = equity_series.pct_change().dropna()
        excess_returns = returns - risk_free_rate
        sharpe_ratio = np.sqrt(250) * excess_returns.mean() / excess_returns.std() if len(returns) > 0 and excess_returns.std() > 0 else 0
        
        # 胜率
        winning_trades = [t for t in self.trades if 'profit' in t and t['profit'] > 0]
        win_rate = len(winning_trades) / len(self.trades) if self.trades else 0
        
        return {
            'total_return': total_return,
            'annualized_return': annualized_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'trading_days': trading_days,
            'profit_trades': len(winning_trades),
            'loss_trades': len(self.trades) - len(winning_trades)
        }

def compare_strategies(
    data: pd.DataFrame,
    strategies: List,
    initial_capital: float = 100000.0
) -> Dict:
    """
    对比多个策略的回测结果
    
    Args:
        data: 历史数据
        strategies: 策略列表
        initial_capital: 初始资金
    
    Returns:
        对比结果
    """
    results = {}
    
    for strategy in strategies:
        engine = BacktestEngine(initial_capital)
        result = engine.run_backtest(data, strategy)
        results[strategy.name] = result
    
    # 找出最佳策略
    best_strategy = max(results.items(), key=lambda x: x[1]['sharpe_ratio'])
    
    return {
        'best_strategy': best_strategy[0],
        'best_sharpe_ratio': best_strategy[1]['sharpe_ratio'],
        'results': results
    }
