#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能推荐模块，用于推荐股票和分析策略
"""

import os
import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

# 导入配置
sys.path.append(str(Path(__file__).parent.parent.absolute()))
from config import config
from src.processing.data_processor import DataProcessor

# 设置日志
logger = logging.getLogger(__name__)

class SmartRecommender:
    """
    智能推荐器，用于推荐股票和分析策略
    """
    def __init__(self):
        self.data_processor = DataProcessor()
        self.data_dir = config.DATA_DIR
    
    def recommend_stocks(self, top_n: int = 5):
        """
        推荐潜力股票
        
        Args:
            top_n: 推荐的股票数量
            
        Returns:
            list: 推荐的股票列表，包含股票代码和推荐理由
        """
        try:
            logger.info(f"开始推荐潜力股票，推荐数量: {top_n}")
            
            # 获取所有已处理的股票数据
            processed_stocks = []
            for file in self.data_dir.iterdir():
                if file.name.startswith("processed_stock_") and file.name.endswith(".csv"):
                    symbol = file.name.replace("processed_stock_", "").replace(".csv", "")
                    processed_stocks.append(symbol)
            
            if not processed_stocks:
                logger.warning("没有找到已处理的股票数据")
                return []
            
            # 计算每个股票的评分
            stock_scores = []
            for symbol in processed_stocks:
                try:
                    df = self.data_processor.load_data(symbol)
                    if df is None or df.empty:
                        continue
                    
                    # 计算技术指标
                    df = self.data_processor.calculate_technical_indicators(df)
                    
                    # 计算评分
                    score, reasons = self._calculate_stock_score(df, symbol)
                    stock_scores.append((symbol, score, reasons))
                except Exception as e:
                    logger.error(f"计算股票 {symbol} 评分失败: {str(e)}")
                    continue
            
            # 按评分排序，取前N个
            stock_scores.sort(key=lambda x: x[1], reverse=True)
            recommended_stocks = stock_scores[:top_n]
            
            logger.info(f"推荐股票完成，共推荐 {len(recommended_stocks)} 个股票")
            return recommended_stocks
        except Exception as e:
            logger.error(f"推荐股票失败: {str(e)}")
            return []
    
    def _calculate_stock_score(self, df: pd.DataFrame, symbol: str):
        """
        计算单个股票的评分
        
        Args:
            df: 股票数据
            symbol: 股票代码
            
        Returns:
            tuple: (评分, 推荐理由)
        """
        score = 0
        reasons = []
        
        # 获取最近的交易数据
        recent_data = df.tail(20)
        latest_data = df.tail(1).iloc[0]
        
        # 1. 价格趋势评分（权重：25%）
        price_trend = self._calculate_price_trend_score(recent_data)
        score += price_trend * 0.25
        if price_trend > 75:
            reasons.append("价格走势强劲，近期持续上涨")
        elif price_trend > 60:
            reasons.append("价格走势良好，呈现上涨趋势")
        elif price_trend < 30:
            reasons.append("价格走势疲软，近期持续下跌")
        elif price_trend < 45:
            reasons.append("价格走势较弱，呈现下跌趋势")
        
        # 2. RSI指标评分（权重：15%）
        rsi_score = self._calculate_rsi_score(latest_data)
        score += rsi_score * 0.15
        if rsi_score < 30:
            reasons.append("RSI指标显示超卖，可能反弹")
        elif rsi_score > 70:
            reasons.append("RSI指标显示超买，可能回调")
        elif 40 < rsi_score < 60:
            reasons.append("RSI指标处于正常区间，走势稳定")
        
        # 3. MACD指标评分（权重：15%）
        macd_score = self._calculate_macd_score(latest_data)
        score += macd_score * 0.15
        if macd_score > 80:
            reasons.append("MACD金叉，显示买入信号")
        elif macd_score < 20:
            reasons.append("MACD死叉，显示卖出信号")
        
        # 4. 布林带评分（权重：15%）
        boll_score = self._calculate_boll_score(latest_data)
        score += boll_score * 0.15
        if boll_score > 80:
            reasons.append("价格突破布林带上轨，可能继续上涨")
        elif boll_score < 20:
            reasons.append("价格跌破布林带下轨，可能继续下跌")
        elif 40 < boll_score < 60:
            reasons.append("价格处于布林带中轨附近，走势稳定")
        
        # 5. 成交量评分（权重：15%）
        volume_score = self._calculate_volume_score(recent_data)
        score += volume_score * 0.15
        if volume_score > 75:
            reasons.append("成交量明显放大，市场关注度高")
        elif volume_score < 25:
            reasons.append("成交量萎缩，市场关注度低")
        
        # 6. 移动平均线评分（权重：10%）
        ma_score = self._calculate_ma_score(latest_data)
        score += ma_score * 0.10
        if ma_score > 80:
            reasons.append("均线多头排列，显示强势上涨趋势")
        elif ma_score < 20:
            reasons.append("均线空头排列，显示弱势下跌趋势")
        
        # 7. 动量指标评分（权重：5%）
        momentum_score = self._calculate_momentum_score(recent_data)
        score += momentum_score * 0.05
        if momentum_score > 80:
            reasons.append("动量强劲，上涨动力足")
        elif momentum_score < 20:
            reasons.append("动量不足，上涨动力弱")
        
        return round(score, 2), reasons
    
    def _calculate_price_trend_score(self, df: pd.DataFrame):
        """
        计算价格趋势评分
        """
        if len(df) < 10:
            return 50
        
        # 计算最近10天的涨幅
        recent_close = df['close'].tail(10)
        return np.mean(recent_close.pct_change() * 100) * 10 + 50
    
    def _calculate_rsi_score(self, latest_data):
        """
        计算RSI指标评分
        """
        rsi = latest_data.get('RSI', 50)
        if rsi < 30:
            return 80  # 超卖，有反弹可能
        elif rsi > 70:
            return 20  # 超买，有回调风险
        else:
            return 50  # 正常区间
    
    def _calculate_macd_score(self, latest_data):
        """
        计算MACD指标评分
        """
        macd = latest_data.get('MACD', 0)
        macd_signal = latest_data.get('MACD_signal', 0)
        macd_hist = latest_data.get('MACD_hist', 0)
        
        if macd > macd_signal and macd_hist > 0:
            return 80  # 金叉，买入信号
        elif macd < macd_signal and macd_hist < 0:
            return 20  # 死叉，卖出信号
        else:
            return 50  # 无明显信号
    
    def _calculate_boll_score(self, latest_data):
        """
        计算布林带评分
        """
        close = latest_data.get('close', 0)
        boll_upper = latest_data.get('BOLL_upper', close * 1.1)
        boll_lower = latest_data.get('BOLL_lower', close * 0.9)
        
        if close > boll_upper:
            return 70  # 突破上轨，有上涨潜力
        elif close < boll_lower:
            return 30  # 突破下轨，有下跌风险
        else:
            return 50  # 在轨道内
    
    def _calculate_volume_score(self, df: pd.DataFrame):
        """
        计算成交量评分
        """
        if len(df) < 5:
            return 50
        
        # 计算最近5天的成交量变化
        recent_volume = df['volume'].tail(5)
        avg_volume = recent_volume.mean()
        prev_avg = df['volume'].tail(10).head(5).mean()
        
        if prev_avg == 0:
            return 50
        
        volume_ratio = avg_volume / prev_avg
        if volume_ratio > 1.5:
            return 80  # 成交量明显放大
        elif volume_ratio < 0.5:
            return 20  # 成交量明显萎缩
        else:
            return 50  # 成交量正常
    
    def recommend_strategy(self, symbol: str):
        """
        为特定股票推荐交易策略
        
        Args:
            symbol: 股票代码
            
        Returns:
            dict: 推荐的交易策略
        """
        try:
            logger.info(f"为股票 {symbol} 推荐交易策略")
            
            # 加载股票数据
            df = self.data_processor.load_data(symbol)
            if df is None or df.empty:
                logger.warning(f"没有找到股票 {symbol} 的数据")
                return {}
            
            # 计算技术指标
            df = self.data_processor.calculate_technical_indicators(df)
            
            # 获取最近的交易数据
            latest_data = df.tail(1).iloc[0]
            
            # 生成策略
            strategy = {
                'symbol': symbol,
                'timestamp': datetime.now().isoformat(),
                'signal': self._generate_signal(latest_data),
                'technical_indicators': {
                    'rsi': round(latest_data.get('RSI', 50), 2),
                    'macd': round(latest_data.get('MACD', 0), 4),
                    'macd_signal': round(latest_data.get('MACD_signal', 0), 4),
                    'macd_hist': round(latest_data.get('MACD_hist', 0), 4),
                    'boll_upper': round(latest_data.get('BOLL_upper', 0), 2),
                    'boll_mid': round(latest_data.get('BOLL_mid', 0), 2),
                    'boll_lower': round(latest_data.get('BOLL_lower', 0), 2),
                    'close': round(latest_data.get('close', 0), 2)
                },
                'recommendation': self._generate_recommendation(latest_data),
                'stop_loss': self._calculate_stop_loss(latest_data),
                'take_profit': self._calculate_take_profit(latest_data)
            }
            
            logger.info(f"为股票 {symbol} 推荐交易策略完成")
            return strategy
        except Exception as e:
            logger.error(f"为股票 {symbol} 推荐交易策略失败: {str(e)}")
            return {}
    
    def _generate_signal(self, latest_data):
        """
        生成交易信号
        """
        rsi = latest_data.get('RSI', 50)
        macd = latest_data.get('MACD', 0)
        macd_signal = latest_data.get('MACD_signal', 0)
        close = latest_data.get('close', 0)
        boll_upper = latest_data.get('BOLL_upper', close * 1.1)
        boll_lower = latest_data.get('BOLL_lower', close * 0.9)
        
        # 综合多个指标生成信号
        buy_signals = 0
        sell_signals = 0
        
        if rsi < 30:
            buy_signals += 1
        elif rsi > 70:
            sell_signals += 1
        
        if macd > macd_signal:
            buy_signals += 1
        else:
            sell_signals += 1
        
        if close > boll_upper:
            buy_signals += 1
        elif close < boll_lower:
            sell_signals += 1
        
        if buy_signals > sell_signals:
            return "买入"
        elif sell_signals > buy_signals:
            return "卖出"
        else:
            return "持有"
    
    def _generate_recommendation(self, latest_data):
        """
        生成推荐建议
        """
        signal = self._generate_signal(latest_data)
        if signal == "买入":
            return "建议买入，技术指标显示有上涨潜力"
        elif signal == "卖出":
            return "建议卖出，技术指标显示有下跌风险"
        else:
            return "建议持有，技术指标显示市场走势平稳"
    
    def _calculate_stop_loss(self, latest_data):
        """
        计算止损价
        """
        close = latest_data.get('close', 0)
        boll_lower = latest_data.get('BOLL_lower', close * 0.9)
        return round(min(boll_lower, close * 0.95), 2)
    
    def _calculate_take_profit(self, latest_data):
        """
        计算止盈价
        """
        close = latest_data.get('close', 0)
        boll_upper = latest_data.get('BOLL_upper', close * 1.1)
        return round(max(boll_upper, close * 1.05), 2)
    
    def get_market_overview(self):
        """
        获取市场概览
        
        Returns:
            dict: 市场概览信息
        """
        try:
            logger.info("获取市场概览")
            
            # 获取所有已处理的股票数据
            processed_stocks = []
            for file in self.data_dir.iterdir():
                if file.name.startswith("processed_stock_") and file.name.endswith(".csv"):
                    symbol = file.name.replace("processed_stock_", "").replace(".csv", "")
                    processed_stocks.append(symbol)
            
            if not processed_stocks:
                logger.warning("没有找到已处理的股票数据")
                return {}
            
            # 计算市场统计数据
            market_stats = {
                'total_stocks': len(processed_stocks),
                'average_score': 0,
                'buy_signals': 0,
                'sell_signals': 0,
                'hold_signals': 0
            }
            
            total_score = 0
            for symbol in processed_stocks:
                try:
                    df = self.data_processor.load_data(symbol)
                    if df is None or df.empty:
                        continue
                    
                    # 计算技术指标
                    df = self.data_processor.calculate_technical_indicators(df)
                    
                    # 计算评分和信号
                    score, _ = self._calculate_stock_score(df, symbol)
                    total_score += score
                    
                    latest_data = df.tail(1).iloc[0]
                    signal = self._generate_signal(latest_data)
                    if signal == "买入":
                        market_stats['buy_signals'] += 1
                    elif signal == "卖出":
                        market_stats['sell_signals'] += 1
                    else:
                        market_stats['hold_signals'] += 1
                except Exception as e:
                    logger.error(f"处理股票 {symbol} 失败: {str(e)}")
                    continue
            
            # 计算平均评分
            if len(processed_stocks) > 0:
                market_stats['average_score'] = round(total_score / len(processed_stocks), 2)
            
            return market_stats
        except Exception as e:
            logger.error(f"获取市场概览失败: {str(e)}")
            return {}

# 创建全局智能推荐器实例
smart_recommender = SmartRecommender()
