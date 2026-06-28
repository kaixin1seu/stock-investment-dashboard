"""
Tiingo API数据获取模块
生成原因：集成Tiingo API作为高质量数据源，支持美股和国际市场数据
关键信息：API密钥api916debe8d1a787d683b9b478cdcf77dcaac5314e，支持历史价格、调整后价格
"""

import pandas as pd
import requests
from datetime import datetime
from typing import Optional


def fetch_tiingo_data(symbol: str, start_date: datetime, end_date: datetime, api_key: str, base_url: str) -> Optional[pd.DataFrame]:
    """
    从Tiingo API获取股票历史数据
    
    Args:
        symbol: 股票代码（Tiingo使用ticker格式，如'aapl'代表苹果公司）
        start_date: 开始日期
        end_date: 结束日期
        api_key: Tiingo API密钥
        base_url: Tiingo API基础URL
        
    Returns:
        pandas.DataFrame: 获取到的数据，失败返回None
    """
    try:
        # 转换日期格式为Tiingo要求的格式（YYYY-MM-DD）
        start_date_str = start_date.strftime('%Y-%m-%d')
        end_date_str = end_date.strftime('%Y-%m-%d')
        
        # 构建请求URL
        url = f"{base_url}daily/{symbol}/prices"
        params = {
            'token': api_key,
            'startDate': start_date_str,
            'endDate': end_date_str,
            'format': 'json'  # 使用JSON格式以获取更丰富的元数据
        }
        
        # 发送请求
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        # 解析响应
        data = response.json()
        
        if not data or not isinstance(data, list):
            print(f"警告：Tiingo API返回的数据格式异常: {type(data)}")
            return None
        
        # 转换为DataFrame
        df = pd.DataFrame(data)
        
        # 重命名字段以匹配系统统一格式
        field_mapping = {
            'date': 'date',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'volume': 'volume',
            'adjOpen': 'adj_open',
            'adjHigh': 'adj_high',
            'adjLow': 'adj_low',
            'adjClose': 'adj_close',
            'adjVolume': 'adj_volume'
        }
        
        # 重命名存在的字段
        for old_name, new_name in field_mapping.items():
            if old_name in df.columns:
                df = df.rename(columns={old_name: new_name})
        
        # 确保日期字段是datetime类型
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        
        # 添加涨跌幅计算（如果不存在）
        if 'adj_close' in df.columns and 'adj_close' not in df.columns:
            df['change_percent'] = df['adj_close'].pct_change() * 100
        
        # 按日期排序
        if 'date' in df.columns:
            df = df.sort_values('date')
        
        # 重置索引
        df = df.reset_index(drop=True)
        
        return df
        
    except requests.exceptions.RequestException as e:
        print(f"网络请求错误（Tiingo API）: {str(e)}")
        return None
    except ValueError as e:
        print(f"数据解析错误（Tiingo API）: {str(e)}")
        return None
    except Exception as e:
        print(f"未知错误（Tiingo API）: {str(e)}")
        return None


def fetch_tiingo_meta(symbol: str, api_key: str, base_url: str) -> Optional[dict]:
    """
    获取Tiingo股票元数据
    
    Args:
        symbol: 股票代码
        api_key: Tiingo API密钥
        base_url: Tiingo API基础URL
        
    Returns:
        dict: 元数据信息，失败返回None
    """
    try:
        url = f"{base_url}daily/{symbol}"
        params = {
            'token': api_key
        }
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        meta_data = response.json()
        
        # 提取关键元数据
        result = {
            'ticker': meta_data.get('ticker'),
            'name': meta_data.get('name'),
            'exchange': meta_data.get('exchangeCode'),
            'description': meta_data.get('description'),
            'start_date': meta_data.get('startDate'),
            'end_date': meta_data.get('endDate')
        }
        
        return result
        
    except Exception as e:
        print(f"获取Tiingo元数据失败: {str(e)}")
        return None


def validate_tiingo_symbol(symbol: str) -> tuple[bool, str]:
    """
    验证Tiingo股票代码格式
    
    Args:
        symbol: 股票代码
        
    Returns:
        tuple: (是否有效, 原因/说明)
    """
    # Tiingo支持标准的ticker格式
    # 常见格式：AAPL, MSFT, GOOGL（大写字母）
    # 或带类别的格式：BRK-A, BRK-B（使用破折号）
    
    if not symbol:
        return False, "股票代码不能为空"
    
    # 去除空格并转为大写
    symbol = symbol.strip().upper()
    
    # 检查基本格式（字母和破折号）
    import re
    if not re.match(r'^[A-Z\-]+$', symbol):
        return False, "股票代码只能包含大写字母和破折号(-)"
    
    # 检查长度（1-10个字符）
    if len(symbol) < 1 or len(symbol) > 10:
        return False, "股票代码长度必须在1-10个字符之间"
    
    # 特殊检查：中国A股代码转换为Tiingo格式
    # 如果用户输入的是6位数字代码，尝试转换
    import re
    if re.match(r'^[0-9]{6}$', symbol):
        # 这是A股代码，需要特殊处理或提示用户
        return False, "检测到A股代码格式，Tiingo主要支持美股，请使用美股代码（如AAPL）"
    
    return True, symbol


def get_tiingo_supported_markets(api_key: str, base_url: str) -> Optional[list]:
    """
    获取Tiingo支持的市场列表
    
    Args:
        api_key: Tiingo API密钥
        base_url: Tiingo API基础URL
        
    Returns:
        list: 支持的市场代码列表
    """
    try:
        url = f"{base_url}reference/tiingo/collections?token={api_key}"
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        return data.get('tickers', [])
        
    except Exception as e:
        print(f"获取Tiingo市场列表失败: {str(e)}")
        return None


# 导出函数
__all__ = [
    'fetch_tiingo_data',
    'fetch_tiingo_meta',
    'validate_tiingo_symbol',
    'get_tiingo_supported_markets'
]
