"""
本脚本用于增强和优化现有系统的数据处理流水线
生成原因：基于code-explorer的深入分析，需要整合和增强数据处理流程
关键信息：统一的流水线接口、Tiingo数据适配、质量监控增强
"""

import sys
import os
from datetime import datetime, timedelta
from pathlib import Path
import logging

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.spider.stock_spider import StockSpider
from src.processing.data_processor import DataProcessor
from src.model.stock_model import StockModel
from src.config import config
from src.utils.cache_utils import CacheManager
from src.utils.state_manager import StateManager
from src.utils.data_quality_monitor import DataQualityMonitor

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_pipeline.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class EnhancedDataPipeline:
    """
    增强的数据处理流水线
    
    功能：
    1. 统一的数据获取接口（支持Tiingo、Tushare等多数据源）
    2. 完整的数据处理流程（清洗、指标计算、特征工程）
    3. 数据质量监控和自动修复
    4. 缓存优化和性能提升
    5. 断点续传和任务恢复
    """
    
    def __init__(self):
        """初始化流水线组件"""
        self.spider = StockSpider()
        self.processor = DataProcessor()
        self.model = StockModel()
        self.cache = CacheManager()
        self.state_manager = StateManager()
        self.quality_monitor = DataQualityMonitor()
        
        logger.info("数据处理流水线初始化完成")
    
    def run_full_pipeline(
        self,
        symbol: str,
        start_date: str = None,
        end_date: str = None,
        data_source: str = None,
        force_update: bool = False,
        train_model: bool = False
    ) -> dict:
        """
        运行完整的数据处理流水线
        
        Args:
            symbol: 股票代码
            start_date: 开始日期（格式：YYYY-MM-DD）
            end_date: 结束日期（格式：YYYY-MM-DD）
            data_source: 数据源（None表示使用默认优先级）
            force_update: 是否强制更新（跳过缓存）
            train_model: 是否训练模型
        
        Returns:
            dict: 包含处理结果和统计信息
        """
        # 创建任务ID
        task_id = f"pipeline_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        try:
            # 初始化任务状态
            self.state_manager.save_state(
                task_id=task_id,
                task_type='full_pipeline',
                status='running',
                progress=0,
                current_step='initializing',
                context={'symbol': symbol, 'data_source': data_source}
            )
            
            logger.info(f"开始处理股票 {symbol} 的数据流水线（任务ID: {task_id}）")
            
            # 步骤1: 数据获取
            self.state_manager.update_state(
                task_id, progress=10, 
                current_step='fetching_data'
            )
            raw_data = self._fetch_data(
                symbol, start_date, end_date, 
                data_source, force_update
            )
            
            if raw_data is None or raw_data.empty:
                raise ValueError(f"无法获取股票 {symbol} 的数据")
            
            logger.info(f"数据获取成功，共 {len(raw_data)} 条记录")
            
            # 步骤2: 数据质量检查
            self.state_manager.update_state(
                task_id, progress=30,
                current_step='checking_data_quality'
            )
            quality_report = self.quality_monitor.check_data_quality(raw_data)
            logger.info(f"数据质量评分: {quality_report.get('overall_score', 0):.2f}")
            
            # 步骤3: 数据清洗
            self.state_manager.update_state(
                task_id, progress=40,
                current_step='cleaning_data'
            )
            cleaned_data = self.processor.clean_data(raw_data)
            logger.info(f"数据清洗完成，剩余 {len(cleaned_data)} 条记录")
            
            # 步骤4: 技术指标计算
            self.state_manager.update_state(
                task_id, progress=60,
                current_step='calculating_indicators'
            )
            processed_data = self.processor.calculate_technical_indicators(
                cleaned_data
            )
            logger.info("技术指标计算完成")
            
            # 步骤5: 特征工程
            self.state_manager.update_state(
                task_id, progress=70,
                current_step='engineering_features'
            )
            featured_data = self.processor.generate_features(
                processed_data,
                advanced_features=True
            )
            logger.info(f"特征工程完成，共 {len(featured_data.columns)} 个特征")
            
            # 步骤6: 保存处理后的数据
            self.state_manager.update_state(
                task_id, progress=80,
                current_step='saving_data'
            )
            self._save_processed_data(symbol, featured_data)
            logger.info("处理后的数据已保存")
            
            # 步骤7: 模型训练（可选）
            model_result = None
            if train_model:
                self.state_manager.update_state(
                    task_id, progress=85,
                    current_step='training_model'
                )
                model_result = self._train_model(symbol, featured_data)
                logger.info(f"模型训练完成: {model_result.get('model_type', 'unknown')}")
            
            # 完成任务
            result = {
                'success': True,
                'symbol': symbol,
                'raw_data_count': len(raw_data),
                'cleaned_data_count': len(cleaned_data),
                'processed_data_count': len(featured_data),
                'feature_count': len(featured_data.columns),
                'quality_score': quality_report.get('overall_score', 0),
                'quality_grade': quality_report.get('grade', 'N/A'),
                'data_source': data_source or 'auto',
                'model_result': model_result,
                'processing_time': self.state_manager.load_state(task_id).get(
                    'last_updated_time', None
                )
            }
            
            self.state_manager.complete_task(task_id, result=result)
            
            logger.info(f"数据处理流水线完成！")
            return result
            
        except Exception as e:
            logger.error(f"数据处理流水线失败: {str(e)}")
            self.state_manager.fail_task(task_id, error=str(e))
            return {
                'success': False,
                'symbol': symbol,
                'error': str(e)
            }
    
    def _fetch_data(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        data_source: str,
        force_update: bool
    ):
        """获取股票数据（支持Tiingo集成）"""
        # 默认日期范围（最近90天）
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
        
        # 检查缓存
        cache_key = f"raw_data_{symbol}_{start_date}_{end_date}"
        if not force_update:
            cached_data = self.cache.get(cache_key)
            if cached_data is not None:
                logger.info(f"从缓存加载股票 {symbol} 的数据")
                return cached_data
        
        # 从API获取数据
        data = self.spider.get_stock_data(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            data_source=data_source,
            force_update=force_update
        )
        
        # 缓存数据
        if data is not None:
            self.cache.set(cache_key, data, ttl=3600)
        
        return data
    
    def _save_processed_data(self, symbol: str, data):
        """保存处理后的数据"""
        # 确保数据目录存在
        data_dir = Path('data')
        data_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存处理后的CSV
        output_file = data_dir / f"processed_stock_{symbol}.csv"
        data.to_csv(output_file, index=False, encoding='utf-8')
        logger.info(f"处理后的数据已保存到: {output_file}")
    
    def _train_model(self, symbol: str, data):
        """训练模型"""
        try:
            # 检查数据是否足够
            if len(data) < 50:
                logger.warning(f"数据量不足（{len(data)}条），跳过模型训练")
                return None
            
            # 准备特征和目标
            X, y, feature_cols, scaler = self.model.prepare_features(
                data,
                target_col='close',
                look_back=5,
                feature_selection=True,
                k_best=20,
                task_type='regression'
            )
            
            if X is None or len(X) < 30:
                logger.warning("特征准备失败或数据量不足")
                return None
            
            # 训练随机森林模型
            model_result = self.model.train_random_forest(
                X=X,
                y=y,
                model_name=f"{symbol}_rf"
            )
            
            return model_result
            
        except Exception as e:
            logger.error(f"模型训练失败: {str(e)}")
            return None
    
    def batch_process(
        self,
        symbols: list,
        start_date: str = None,
        end_date: str = None,
        max_workers: int = 3
    ) -> list:
        """
        批量处理多个股票
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            max_workers: 最大并发数
        
        Returns:
            list: 处理结果列表
        """
        logger.info(f"开始批量处理 {len(symbols)} 个股票...")
        
        results = []
        for i, symbol in enumerate(symbols, 1):
            try:
                logger.info(f"处理进度: {i}/{len(symbols)} - 股票 {symbol}")
                result = self.run_full_pipeline(
                    symbol=symbol,
                    start_date=start_date,
                    end_date=end_date
                )
                results.append(result)
                
                # 控制请求频率
                if i < len(symbols):
                    import time
                    time.sleep(1)
                    
            except Exception as e:
                logger.error(f"处理股票 {symbol} 失败: {str(e)}")
                results.append({
                    'success': False,
                    'symbol': symbol,
                    'error': str(e)
                })
        
        # 统计结果
        success_count = sum(1 for r in results if r.get('success', False))
        logger.info(f"批量处理完成：成功 {success_count}/{len(symbols)}")
        
        return results
    
    def get_pipeline_statistics(self) -> dict:
        """获取流水线统计信息"""
        # 缓存统计
        cache_stats = self.cache.get_cache_stats()
        
        # 任务统计
        all_states = self.state_manager.list_all_states()
        running_tasks = [s for s in all_states if s.get('status') == 'running']
        completed_tasks = [s for s in all_states if s.get('status') == 'completed']
        
        return {
            'cache': {
                'total_requests': cache_stats.get('hits', 0) + cache_stats.get('misses', 0),
                'hit_rate': self.cache.get_hit_ratio(),
                'memory_hits': cache_stats.get('memory_hits', 0),
                'redis_hits': cache_stats.get('redis_hits', 0),
                'disk_hits': cache_stats.get('disk_hits', 0)
            },
            'tasks': {
                'running': len(running_tasks),
                'completed': len(completed_tasks),
                'total': len(all_states)
            },
            'data_sources': self.spider.data_sources,
            'timestamp': datetime.now().isoformat()
        }


def main():
    """主函数：测试增强的数据处理流水线"""
    print("\n" + "=" * 70)
    print("增强的数据处理流水线测试")
    print("=" * 70 + "\n")
    
    # 创建流水线实例
    pipeline = EnhancedDataPipeline()
    
    # 测试1: 处理单个股票（使用Tiingo API）
    print("测试1: 处理单个股票数据")
    print("-" * 70)
    
    # 使用Tiingo支持的股票代码（美股示例）
    test_symbol = 'aapl'  # 苹果公司
    
    result = pipeline.run_full_pipeline(
        symbol=test_symbol,
        start_date='2024-10-01',
        end_date='2024-12-31',
        data_source='tiingo',  # 明确指定使用Tiingo
        force_update=True,
        train_model=True
    )
    
    if result['success']:
        print(f"✓ 处理成功: {result['symbol']}")
        print(f"  - 原始数据: {result['raw_data_count']} 条")
        print(f"  - 清洗后数据: {result['cleaned_data_count']} 条")
        print(f"  - 特征数量: {result['feature_count']}")
        print(f"  - 质量评分: {result['quality_score']:.2f} ({result['quality_grade']})")
        print(f"  - 数据源: {result['data_source']}")
        if result.get('model_result'):
            print(f"  - 模型: {result['model_result']['model_type']}")
    else:
        print(f"✗ 处理失败: {result.get('error', 'Unknown error')}")
    
    print("\n" + "=" * 70)
    print("测试2: 获取流水线统计信息")
    print("-" * 70)
    
    stats = pipeline.get_pipeline_statistics()
    print(f"缓存统计:")
    print(f"  - 总请求数: {stats['cache']['total_requests']}")
    print(f"  - 命中率: {stats['cache']['hit_rate']:.2%}")
    print(f"  - 内存命中: {stats['cache']['memory_hits']}")
    print(f"  - Redis命中: {stats['cache']['redis_hits']}")
    print(f"  - 磁盘命中: {stats['cache']['disk_hits']}")
    
    print(f"\n任务统计:")
    print(f"  - 运行中: {stats['tasks']['running']}")
    print(f"  - 已完成: {stats['tasks']['completed']}")
    print(f"  - 总任务数: {stats['tasks']['total']}")
    
    print(f"\n数据源状态:")
    for source, info in stats['data_sources'].items():
        status = "✓" if info['enabled'] else "✗"
        health = "正常" if info['health'] else "异常"
        print(f"  {status} {source}: 优先级{info['priority']}, 状态{health}")
    
    print("\n" + "=" * 70)
    print("测试完成！")
    print("=" * 70)


if __name__ == "__main__":
    main()
