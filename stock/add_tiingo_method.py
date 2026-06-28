"""
本脚本用于将 _get_tiingo_data 方法追加到 stock_spider.py 文件中
生成原因：需要将Tiingo API集成方法添加到现有代码中
关键信息：方法包含完整的API请求、数据解析和错误处理逻辑
"""

import re

# 读取原始文件
file_path = r'd:\dev\stock\stock\src\spider\stock_spider.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Tiingo方法代码
tiingo_method = '''
    def _get_tiingo_data(self, symbol, start_date, end_date):
        """
        使用Tiingo API获取股票数据
        
        Args:
            symbol: 股票代码（Tiingo使用ticker格式，如'aapl'代表苹果公司）
            start_date: 开始日期（datetime对象）
            end_date: 结束日期（datetime对象）
        
        Returns:
            pandas.DataFrame: 获取到的数据，失败返回None
        """
        try:
            if not config.TIINGO_API_KEY:
                logger.warning("Tiingo API密钥未配置")
                return None
            
            logger.info(f"正在从Tiingo获取股票 {symbol} 从 {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')} 的数据...")
            
            # 转换日期格式为Tiingo要求的格式（YYYY-MM-DD）
            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
            
            # 构建请求URL和参数
            url = f"{config.TIINGO_BASE_URL}daily/{symbol}/prices"
            params = {
                'token': config.TIINGO_API_KEY,
                'startDate': start_date_str,
                'endDate': end_date_str,
                'format': 'json'
            }
            
            # 发送请求
            response = self.tiingo_api.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # 解析响应
            data = response.json()
            
            if not data or not isinstance(data, list):
                logger.warning(f"Tiingo API返回的数据格式异常: {type(data)}")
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
            
            for old_name, new_name in field_mapping.items():
                if old_name in df.columns:
                    df = df.rename(columns={old_name: new_name})
            
            # 确保日期字段是datetime类型
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
            
            # 添加涨跌幅计算
            if 'adj_close' in df.columns and 'change_percent' not in df.columns:
                df['change_percent'] = df['adj_close'].pct_change() * 100
            else:
                df['change_percent'] = df['close'].pct_change() * 100
            
            # 添加成交额字段（Tiingo不直接提供，可以计算）
            if 'close' in df.columns and 'volume' in df.columns and 'amount' not in df.columns:
                df['amount'] = df['close'] * df['volume']
            
            # 筛选必填字段
            required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
            for col in required_columns:
                if col not in df.columns:
                    df[col] = None
            
            # 按日期排序
            df = df.sort_values('date')
            
            # 重置索引
            df = df.reset_index(drop=True)
            
            logger.info(f"Tiingo获取成功，共 {len(df)} 条记录")
            
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"网络请求错误（Tiingo API）: {str(e)}")
            return None
        except ValueError as e:
            logger.error(f"数据解析错误（Tiingo API）: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"未知错误（Tiingo API）: {str(e)}")
            return None
'''

# 在 if __name__ == "__main__" 之前插入方法
insert_pattern = r'if __name__ == "__main__":'
replacement = f'{tiingo_method}\nif __name__ == "__main__":'

new_content = re.sub(insert_pattern, replacement, content)

# 写回文件
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Tiingo方法已成功添加到 stock_spider.py")
print(f"文件路径: {file_path}")
