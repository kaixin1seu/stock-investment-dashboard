"""
生成原因：数据服务层，提供统一的数据爬取服务
关键信息：多数据源适配、自动切换、健康检查、错误重试
"""

from typing import Optional, Dict, List
from datetime import datetime
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class DataSourceBase(ABC):
    """数据源基类"""
    
    def __init__(self, name: str, priority: int):
        self.name = name
        self.priority = priority  # 优先级，数字越小优先级越高
        self.enabled = True
        self.health = True
        self.last_check = datetime.now()
        self.error_count = 0
        self.max_retries = 3
    
    @abstractmethod
    def fetch_realtime(self, code: str) -> Optional[Dict]:
        """获取实时数据"""
        pass
    
    @abstractmethod
    def fetch_history(self, code: str, start_date: str, end_date: str) -> Optional[List[Dict]]:
        """获取历史数据"""
        pass
    
    def check_health(self) -> bool:
        """健康检查"""
        try:
            # 简单的健康检查：获取一个股票的数据
            test_code = "000001"  # 平安银行
            data = self.fetch_realtime(test_code)
            if data:
                self.health = True
                self.error_count = 0
                self.last_check = datetime.now()
                return True
            else:
                self.health = False
                return False
        except Exception as e:
            logger.error(f"数据源{self.name}健康检查失败: {str(e)}")
            self.health = False
            self.error_count += 1
            self.last_check = datetime.now()
            return False
    
    def is_healthy(self) -> bool:
        """判断数据源是否健康"""
        return self.enabled and self.health and self.error_count < self.max_retries

class TushareDataSource(DataSourceBase):
    """Tushare数据源"""
    
    def __init__(self, token: str):
        super().__init__("tushare", priority=1)
        self.token = token
        # TODO: 初始化tushare API
    
    def fetch_realtime(self, code: str) -> Optional[Dict]:
        """获取实时数据"""
        try:
            # TODO: 调用tushare API获取实时数据
            logger.debug(f"Tushare获取实时数据: {code}")
            
            # 模拟数据
            return {
                'source': 'tushare',
                'code': code,
                'price': 10.5,
                'change': 0.25,
                'change_percent': 2.44,
                'volume': 1000000,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Tushare获取实时数据失败: {str(e)}")
            raise
    
    def fetch_history(self, code: str, start_date: str, end_date: str) -> Optional[List[Dict]]:
        """获取历史数据"""
        try:
            # TODO: 调用tushare API获取历史数据
            logger.debug(f"Tushare获取历史数据: {code}, {start_date} ~ {end_date}")
            
            # 模拟数据
            return [
                {
                    'source': 'tushare',
                    'date': '2024-01-10',
                    'open': 10.35,
                    'high': 10.60,
                    'low': 10.30,
                    'close': 10.50,
                    'volume': 1000000
                }
            ]
        except Exception as e:
            logger.error(f"Tushare获取历史数据失败: {str(e)}")
            raise

class TiingoDataSource(DataSourceBase):
    """Tiingo数据源"""
    
    def __init__(self, api_key: str):
        super().__init__("tiingo", priority=2)
        self.api_key = api_key
        # TODO: 初始化Tiingo API
    
    def fetch_realtime(self, code: str) -> Optional[Dict]:
        """获取实时数据"""
        try:
            # TODO: 调用Tiingo API获取实时数据
            logger.debug(f"Tiingo获取实时数据: {code}")
            
            return {
                'source': 'tiingo',
                'code': code,
                'price': 10.5,
                'change': 0.25,
                'change_percent': 2.44,
                'volume': 1000000,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Tiingo获取实时数据失败: {str(e)}")
            raise
    
    def fetch_history(self, code: str, start_date: str, end_date: str) -> Optional[List[Dict]]:
        """获取历史数据"""
        try:
            # TODO: 调用Tiingo API获取历史数据
            logger.debug(f"Tiingo获取历史数据: {code}, {start_date} ~ {end_date}")
            
            return [
                {
                    'source': 'tiingo',
                    'date': '2024-01-10',
                    'open': 10.35,
                    'high': 10.60,
                    'low': 10.30,
                    'close': 10.50,
                    'volume': 1000000
                }
            ]
        except Exception as e:
            logger.error(f"Tiingo获取历史数据失败: {str(e)}")
            raise

class SimulatedDataSource(DataSourceBase):
    """模拟数据源（用于测试）"""
    
    def __init__(self):
        super().__init__("simulated", priority=8)
    
    def fetch_realtime(self, code: str) -> Optional[Dict]:
        """获取模拟实时数据"""
        import random
        return {
            'source': 'simulated',
            'code': code,
            'price': round(random.uniform(10, 20), 2),
            'change': round(random.uniform(-1, 1), 2),
            'change_percent': round(random.uniform(-5, 5), 2),
            'volume': random.randint(100000, 10000000),
            'timestamp': datetime.now().isoformat()
        }
    
    def fetch_history(self, code: str, start_date: str, end_date: str) -> Optional[List[Dict]]:
        """获取模拟历史数据"""
        import random
        from datetime import timedelta
        import pandas as pd
        
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        data = []
        price = random.uniform(10, 20)
        
        for date in date_range:
            change = random.uniform(-0.5, 0.5)
            price += change
            data.append({
                'source': 'simulated',
                'date': date.strftime('%Y-%m-%d'),
                'open': round(price + random.uniform(-0.1, 0.1), 2),
                'high': round(price + random.uniform(0, 0.3), 2),
                'low': round(price - random.uniform(0, 0.3), 2),
                'close': round(price, 2),
                'volume': random.randint(100000, 10000000)
            })
        
        return data

class SpiderService:
    """
    统一数据爬取服务
    管理多个数据源，自动切换，健康检查
    """
    
    def __init__(self):
        self.data_sources: List[DataSourceBase] = []
        self.current_source: Optional[DataSourceBase] = None
    
    def register_source(self, source: DataSourceBase):
        """注册数据源"""
        self.data_sources.append(source)
        logger.info(f"注册数据源: {source.name}, 优先级: {source.priority}")
    
    def get_best_source(self) -> Optional[DataSourceBase]:
        """获取最佳数据源（按优先级和健康状态）"""
        # 过滤出健康的数据源
        healthy_sources = [s for s in self.data_sources if s.is_healthy()]
        
        if not healthy_sources:
            logger.warning("没有健康的数据源")
            return None
        
        # 按优先级排序
        healthy_sources.sort(key=lambda s: s.priority)
        
        return healthy_sources[0]
    
    def fetch_realtime(self, code: str, source_name: Optional[str] = None) -> Optional[Dict]:
        """
        获取实时数据
        
        Args:
            code: 股票代码
            source_name: 指定数据源（None则自动选择）
        
        Returns:
            实时数据
        """
        # 如果指定了数据源，使用指定的
        if source_name:
            source = next((s for s in self.data_sources if s.name == source_name), None)
            if source and source.is_healthy():
                return source.fetch_realtime(code)
        
        # 自动选择最佳数据源
        source = self.get_best_source()
        if source:
            logger.info(f"使用数据源: {source.name} 获取实时数据: {code}")
            self.current_source = source
            return source.fetch_realtime(code)
        else:
            logger.error(f"无法获取实时数据: {code}（没有健康的数据源）")
            return None
    
    def fetch_history(
        self, 
        code: str, 
        start_date: str, 
        end_date: str,
        source_name: Optional[str] = None
    ) -> Optional[List[Dict]]:
        """
        获取历史数据
        
        Args:
            code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            source_name: 指定数据源（None则自动选择）
        
        Returns:
            历史数据列表
        """
        # 如果指定了数据源，使用指定的
        if source_name:
            source = next((s for s in self.data_sources if s.name == source_name), None)
            if source and source.is_healthy():
                return source.fetch_history(code, start_date, end_date)
        
        # 自动选择最佳数据源
        source = self.get_best_source()
        if source:
            logger.info(f"使用数据源: {source.name} 获取历史数据: {code}")
            self.current_source = source
            return source.fetch_history(code, start_date, end_date)
        else:
            logger.error(f"无法获取历史数据: {code}（没有健康的数据源）")
            return None
    
    def health_check_all(self) -> Dict[str, bool]:
        """检查所有数据源的健康状态"""
        results = {}
        for source in self.data_sources:
            results[source.name] = source.check_health()
        return results
    
    def get_source_status(self) -> List[Dict]:
        """获取所有数据源的状态"""
        return [
            {
                'name': s.name,
                'priority': s.priority,
                'enabled': s.enabled,
                'health': s.health,
                'error_count': s.error_count,
                'last_check': s.last_check.isoformat()
            }
            for s in self.data_sources
        ]

# 创建全局爬取服务实例
spider_service = SpiderService()
