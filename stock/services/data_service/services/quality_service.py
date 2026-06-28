"""
生成原因：数据服务层，提供数据质量监控服务
关键信息：完整性检查、准确性检查、时效性检查、异常检测
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging
import pandas as pd

logger = logging.getLogger(__name__)

class DataQualityMonitor:
    """
    数据质量监控器
    监控数据的完整性、准确性、时效性
    """
    
    def __init__(self):
        self.quality_reports: Dict[str, Dict] = {}
    
    def check_completeness(self, data: Dict, required_fields: List[str]) -> Dict:
        """
        检查数据完整性
        
        Args:
            data: 要检查的数据
            required_fields: 必需字段列表
        
        Returns:
            完整性检查结果
        """
        missing_fields = [field for field in required_fields if field not in data]
        is_complete = len(missing_fields) == 0
        
        result = {
            'is_complete': is_complete,
            'missing_fields': missing_fields,
            'required_count': len(required_fields),
            'present_count': len(required_fields) - len(missing_fields),
            'timestamp': datetime.now().isoformat()
        }
        
        logger.debug(f"完整性检查: {'通过' if is_complete else '失败'}, 缺失字段: {missing_fields}")
        return result
    
    def check_accuracy(self, data: Dict) -> Dict:
        """
        检查数据准确性
        
        Args:
            data: 要检查的数据
        
        Returns:
            准确性检查结果
        """
        errors = []
        
        # 检查价格是否为正数
        if 'price' in data:
            if data['price'] is None or data['price'] <= 0:
                errors.append("price must be positive")
        
        # 检查成交量是否为非负数
        if 'volume' in data:
            if data['volume'] is None or data['volume'] < 0:
                errors.append("volume must be non-negative")
        
        # 检查高低价关系
        if 'high' in data and 'low' in data:
            if data['high'] < data['low']:
                errors.append("high must be >= low")
        
        # 检查开盘和收盘价
        if 'open' in data and 'close' in data:
            if data['open'] <= 0 or data['close'] <= 0:
                errors.append("open and close must be positive")
        
        # 检查涨跌幅
        if 'change_percent' in data:
            if abs(data['change_percent']) > 20:  # 涨跌幅超过20%（涨停/跌停）
                errors.append("change_percent exceeds limit (±20%)")
        
        is_accurate = len(errors) == 0
        
        result = {
            'is_accurate': is_accurate,
            'errors': errors,
            'error_count': len(errors),
            'timestamp': datetime.now().isoformat()
        }
        
        logger.debug(f"准确性检查: {'通过' if is_accurate else '失败'}, 错误: {errors}")
        return result
    
    def check_timeliness(self, data: Dict, max_age_minutes: int = 5) -> Dict:
        """
        检查数据时效性
        
        Args:
            data: 要检查的数据（需包含timestamp字段）
            max_age_minutes: 最大允许延迟（分钟）
        
        Returns:
            时效性检查结果
        """
        if 'timestamp' not in data:
            return {
                'is_timely': False,
                'error': "missing timestamp field",
                'timestamp': datetime.now().isoformat()
            }
        
        try:
            data_time = datetime.fromisoformat(data['timestamp'])
            current_time = datetime.now()
            age_seconds = (current_time - data_time).total_seconds()
            age_minutes = age_seconds / 60
            
            is_timely = age_minutes <= max_age_minutes
            
            result = {
                'is_timely': is_timely,
                'age_seconds': age_seconds,
                'age_minutes': age_minutes,
                'max_age_minutes': max_age_minutes,
                'timestamp': current_time.isoformat()
            }
            
            logger.debug(f"时效性检查: {'通过' if is_timely else '失败'}, 延迟: {age_minutes:.2f}分钟")
            return result
        except Exception as e:
            logger.error(f"时效性检查失败: {str(e)}")
            return {
                'is_timely': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def detect_anomalies(self, df: pd.DataFrame) -> Dict:
        """
        检测数据异常
        
        Args:
            df: 数据DataFrame
        
        Returns:
            异常检测结果
        """
        anomalies = []
        
        if df.empty:
            return {
                'has_anomalies': False,
                'anomalies': [],
                'timestamp': datetime.now().isoformat()
            }
        
        # 检测价格异常（超过3个标准差）
        if 'close' in df.columns:
            mean = df['close'].mean()
            std = df['close'].std()
            threshold = 3 * std
            
            outlier_mask = (df['close'] < mean - threshold) | (df['close'] > mean + threshold)
            outliers = df[outlier_mask]
            
            if not outliers.empty:
                anomalies.append({
                    'type': 'price_outlier',
                    'count': len(outliers),
                    'percentage': round(len(outliers) / len(df) * 100, 2),
                    'mean': mean,
                    'std': std,
                    'threshold': threshold
                })
        
        # 检测成交量异常（异常突增/突减）
        if 'volume' in df.columns:
            df['volume_change'] = df['volume'].pct_change()
            volume_anomalies = df[abs(df['volume_change']) > 2]  # 超过200%的变化
            
            if not volume_anomalies.empty:
                anomalies.append({
                    'type': 'volume_spike',
                    'count': len(volume_anomalies),
                    'percentage': round(len(volume_anomalies) / len(df) * 100, 2)
                })
        
        # 检测数据缺失
        missing_count = df.isnull().sum().sum()
        if missing_count > 0:
            anomalies.append({
                'type': 'missing_values',
                'count': missing_count,
                'percentage': round(missing_count / (len(df) * len(df.columns)) * 100, 2)
            })
        
        has_anomalies = len(anomalies) > 0
        
        result = {
            'has_anomalies': has_anomalies,
            'anomalies': anomalies,
            'anomaly_count': len(anomalies),
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"异常检测: {'发现异常' if has_anomalies else '无异常'}, 异常数量: {len(anomalies)}")
        return result
    
    def comprehensive_check(
        self, 
        data: Dict, 
        required_fields: Optional[List[str]] = None,
        max_age_minutes: int = 5
    ) -> Dict:
        """
        综合质量检查
        
        Args:
            data: 要检查的数据
            required_fields: 必需字段列表
            max_age_minutes: 最大允许延迟
        
        Returns:
            综合检查结果
        """
        if required_fields is None:
            required_fields = ['code', 'price', 'change', 'change_percent', 'volume']
        
        # 完整性检查
        completeness = self.check_completeness(data, required_fields)
        
        # 准确性检查
        accuracy = self.check_accuracy(data)
        
        # 时效性检查
        timeliness = self.check_timeliness(data, max_age_minutes)
        
        # 综合评分
        score = 100
        if not completeness['is_complete']:
            score -= 30
        if not accuracy['is_accurate']:
            score -= 30
        if not timeliness['is_timely']:
            score -= 40
        
        is_passed = score >= 60  # 60分及格
        
        result = {
            'is_passed': is_passed,
            'score': max(0, score),
            'completeness': completeness,
            'accuracy': accuracy,
            'timeliness': timeliness,
            'timestamp': datetime.now().isoformat()
        }
        
        # 保存报告
        data_key = data.get('code', 'unknown')
        self.quality_reports[data_key] = result
        
        logger.info(f"综合质量检查: {'通过' if is_passed else '失败'}, 评分: {max(0, score)}")
        return result
    
    def get_report(self, data_key: str) -> Optional[Dict]:
        """获取指定数据的质量报告"""
        return self.quality_reports.get(data_key)
    
    def get_all_reports(self) -> Dict[str, Dict]:
        """获取所有质量报告"""
        return self.quality_reports
    
    def clear_reports(self):
        """清除所有报告"""
        self.quality_reports.clear()
        logger.info("已清除所有质量报告")

# 创建全局数据质量监控实例
quality_monitor = DataQualityMonitor()
