import os
import sys
import logging
import time
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/stock_quant_main.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sys
import os

# 获取项目根目录
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import config
from spider.stock_spider import StockSpider
from utils.state_manager import get_state_manager
from utils.task_scheduler import get_task_scheduler
from processing.data_processor import DataProcessor
from model.stock_model import StockModel
from visualization.stock_visualizer import StockVisualizer

class StockQuantSystem:
    """
    股票量化投资系统主类
    """
    
    def __init__(self):
        """
        初始化系统
        """
        logger.info("正在初始化股票量化投资系统...")
        
        # 初始化各个组件
        self.state_manager = get_state_manager()
        self.task_scheduler = get_task_scheduler()
        self.spider = StockSpider()
        self.data_processor = DataProcessor()
        self.stock_model = StockModel()
        self.visualizer = StockVisualizer()
        
        # 系统状态
        self.running = False
        
        logger.info("股票量化投资系统初始化完成")
    
    def start(self):
        """
        启动系统
        """
        if not self.running:
            logger.info("正在启动股票量化投资系统...")
            
            # 启动任务调度器
            self.task_scheduler.start()
            
            self.running = True
            logger.info("股票量化投资系统已启动")
    
    def stop(self):
        """
        停止系统
        """
        if self.running:
            logger.info("正在停止股票量化投资系统...")
            
            # 停止任务调度器
            self.task_scheduler.stop()
            
            self.running = False
            logger.info("股票量化投资系统已停止")
    
    def add_data_acquisition_task(self, symbol, start_date=None, end_date=None, force_update=False, priority='medium'):
        """
        添加数据获取任务
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            force_update: 是否强制更新
            priority: 任务优先级
        
        Returns:
            str: 任务ID
        """
        # 生成任务ID
        task_id = self.state_manager.generate_task_id()
        
        # 创建任务
        task = {
            'task_id': task_id,
            'task_type': 'data_acquisition',
            'priority': priority,
            'context': {
                'symbol': symbol,
                'start_date': start_date,
                'end_date': end_date,
                'force_update': force_update
            }
        }
        
        # 添加任务到调度器
        if self.task_scheduler.add_task(task):
            logger.info(f"已添加数据获取任务: {task_id}，股票代码: {symbol}")
            return task_id
        else:
            logger.error(f"添加数据获取任务失败，股票代码: {symbol}")
            return None
    
    def add_data_processing_task(self, symbol, priority='medium'):
        """
        添加数据处理任务
        
        Args:
            symbol: 股票代码
            priority: 任务优先级
        
        Returns:
            str: 任务ID
        """
        # 生成任务ID
        task_id = self.state_manager.generate_task_id()
        
        # 创建任务
        task = {
            'task_id': task_id,
            'task_type': 'data_processing',
            'priority': priority,
            'context': {
                'symbol': symbol
            }
        }
        
        # 添加任务到调度器
        if self.task_scheduler.add_task(task):
            logger.info(f"已添加数据处理任务: {task_id}，股票代码: {symbol}")
            return task_id
        else:
            logger.error(f"添加数据处理任务失败，股票代码: {symbol}")
            return None
    
    def add_model_training_task(self, symbol, model_name='random_forest', priority='high'):
        """
        添加模型训练任务
        
        Args:
            symbol: 股票代码
            model_name: 模型名称
            priority: 任务优先级
        
        Returns:
            str: 任务ID
        """
        # 生成任务ID
        task_id = self.state_manager.generate_task_id()
        
        # 创建任务
        task = {
            'task_id': task_id,
            'task_type': 'model_training',
            'priority': priority,
            'context': {
                'symbol': symbol,
                'model_name': model_name
            }
        }
        
        # 添加任务到调度器
        if self.task_scheduler.add_task(task):
            logger.info(f"已添加模型训练任务: {task_id}，股票代码: {symbol}，模型: {model_name}")
            return task_id
        else:
            logger.error(f"添加模型训练任务失败，股票代码: {symbol}")
            return None
    
    def add_visualization_task(self, symbol, priority='low'):
        """
        添加可视化任务
        
        Args:
            symbol: 股票代码
            priority: 任务优先级
        
        Returns:
            str: 任务ID
        """
        # 生成任务ID
        task_id = self.state_manager.generate_task_id()
        
        # 创建任务
        task = {
            'task_id': task_id,
            'task_type': 'visualization',
            'priority': priority,
            'context': {
                'symbol': symbol
            }
        }
        
        # 添加任务到调度器
        if self.task_scheduler.add_task(task):
            logger.info(f"已添加可视化任务: {task_id}，股票代码: {symbol}")
            return task_id
        else:
            logger.error(f"添加可视化任务失败，股票代码: {symbol}")
            return None
    
    def run_pipeline(self, symbol, start_date=None, end_date=None, force_update=False, auto_quality_monitor=True):
        """
        运行完整的数据处理 pipeline
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            force_update: 是否强制更新
            auto_quality_monitor: 是否自动进行数据质量监控
        
        Returns:
            dict: 包含任务ID和处理结果的字典
        """
        logger.info(f"开始运行股票 {symbol} 的完整处理流程...")
        
        # 运行结果
        pipeline_result = {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'tasks': {},
            'quality_report': None,
            'status': 'running'
        }
        
        try:
            # 添加数据获取任务
            logger.info(f"步骤 1: 开始获取股票 {symbol} 的数据...")
            data_task_id = self.add_data_acquisition_task(symbol, start_date, end_date, force_update, priority='high')
            pipeline_result['tasks']['data_acquisition'] = {
                'task_id': data_task_id,
                'status': 'started'
            }
            
            # 等待数据获取任务完成
            self._wait_for_task_completion(data_task_id, timeout=60)
            
            # 检查任务状态
            data_task_result = self.get_task_result(data_task_id)
            if not data_task_result or data_task_result.get('status') != 'success':
                raise Exception(f"数据获取任务失败: {data_task_result.get('message') if data_task_result else '未知错误'}")
            
            pipeline_result['tasks']['data_acquisition']['status'] = 'completed'
            logger.info(f"步骤 1: 股票 {symbol} 的数据获取完成")
            
            # 自动数据质量监控
            if auto_quality_monitor:
                logger.info(f"步骤 1.5: 开始监控股票 {symbol} 的数据质量...")
                quality_report = self.data_processor.generate_quality_report(symbol)
                if quality_report:
                    pipeline_result['quality_report'] = quality_report
                    logger.info(f"数据质量报告生成完成，得分: {quality_report['raw_data_quality']['score']}, 等级: {quality_report['raw_data_quality']['grade']}")
                
                # 检查数据质量等级，如果低于C则发出警告
                if quality_report and quality_report['raw_data_quality']['grade'] in ['D', 'F']:
                    logger.warning(f"股票 {symbol} 的数据质量较低 ({quality_report['raw_data_quality']['grade']})，可能影响后续分析结果")
            
            # 添加数据处理任务
            logger.info(f"步骤 2: 开始处理股票 {symbol} 的数据...")
            processing_task_id = self.add_data_processing_task(symbol, priority='high')
            pipeline_result['tasks']['data_processing'] = {
                'task_id': processing_task_id,
                'status': 'started'
            }
            
            # 等待数据处理任务完成
            self._wait_for_task_completion(processing_task_id, timeout=60)
            
            # 检查任务状态
            processing_task_result = self.get_task_result(processing_task_id)
            if not processing_task_result or processing_task_result.get('status') != 'success':
                raise Exception(f"数据处理任务失败: {processing_task_result.get('message') if processing_task_result else '未知错误'}")
            
            pipeline_result['tasks']['data_processing']['status'] = 'completed'
            logger.info(f"步骤 2: 股票 {symbol} 的数据处理完成")
            
            # 添加模型训练任务
            logger.info(f"步骤 3: 开始训练股票 {symbol} 的模型...")
            model_task_id = self.add_model_training_task(symbol, priority='high')
            pipeline_result['tasks']['model_training'] = {
                'task_id': model_task_id,
                'status': 'started'
            }
            
            # 等待模型训练任务完成
            self._wait_for_task_completion(model_task_id, timeout=120)
            
            # 检查任务状态
            model_task_result = self.get_task_result(model_task_id)
            if not model_task_result or model_task_result.get('status') != 'success':
                raise Exception(f"模型训练任务失败: {model_task_result.get('message') if model_task_result else '未知错误'}")
            
            pipeline_result['tasks']['model_training']['status'] = 'completed'
            logger.info(f"步骤 3: 股票 {symbol} 的模型训练完成")
            
            # 添加可视化任务
            logger.info(f"步骤 4: 开始生成股票 {symbol} 的可视化结果...")
            vis_task_id = self.add_visualization_task(symbol, priority='medium')
            pipeline_result['tasks']['visualization'] = {
                'task_id': vis_task_id,
                'status': 'started'
            }
            
            # 等待可视化任务完成
            self._wait_for_task_completion(vis_task_id, timeout=60)
            
            # 检查任务状态
            vis_task_result = self.get_task_result(vis_task_id)
            if vis_task_result and vis_task_result.get('status') == 'success':
                pipeline_result['tasks']['visualization']['status'] = 'completed'
                logger.info(f"步骤 4: 股票 {symbol} 的可视化生成完成")
            else:
                logger.warning(f"可视化任务可能失败: {vis_task_result.get('message') if vis_task_result else '未知错误'}")
                pipeline_result['tasks']['visualization']['status'] = 'failed'
            
            # 更新pipeline结果
            pipeline_result['status'] = 'completed'
            pipeline_result['completion_time'] = datetime.now().isoformat()
            
            logger.info(f"股票 {symbol} 的完整处理流程已完成")
            
            return pipeline_result
        
        except Exception as e:
            logger.error(f"运行股票 {symbol} 的完整处理流程失败: {str(e)}")
            pipeline_result['status'] = 'failed'
            pipeline_result['error_message'] = str(e)
            pipeline_result['completion_time'] = datetime.now().isoformat()
            return pipeline_result
    
    def _wait_for_task_completion(self, task_id, timeout=60):
        """
        等待任务完成
        
        Args:
            task_id: 任务ID
            timeout: 超时时间（秒）
        
        Returns:
            bool: 任务是否成功完成
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            task_status = self.task_scheduler.get_task_status(task_id)
            
            if task_status == 'completed':
                return True
            elif task_status == 'failed':
                return False
            
            # 检查状态管理器中的任务状态
            task_state = self.state_manager.load_state(task_id)
            if task_state:
                current_step = task_state.get('current_step', 'unknown')
                progress = task_state.get('progress', 0.0)
                logger.info(f"任务 {task_id} 正在执行: {current_step}，进度: {progress:.1%}")
            
            # 等待一段时间后再次检查
            time.sleep(2)
        
        logger.warning(f"任务 {task_id} 执行超时")
        return False
    
    def run_batch_pipeline(self, symbols, start_date=None, end_date=None, force_update=False, auto_quality_monitor=True):
        """
        批量运行完整的数据处理 pipeline
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            force_update: 是否强制更新
            auto_quality_monitor: 是否自动进行数据质量监控
        
        Returns:
            dict: 包含所有股票处理结果的字典
        """
        logger.info(f"开始批量运行 {len(symbols)} 个股票的完整处理流程...")
        
        batch_result = {
            'timestamp': datetime.now().isoformat(),
            'total_symbols': len(symbols),
            'results': {}
        }
        
        # 批量运行处理流程
        for symbol in symbols:
            logger.info(f"\n=== 开始处理股票 {symbol} ===")
            result = self.run_pipeline(symbol, start_date, end_date, force_update, auto_quality_monitor)
            batch_result['results'][symbol] = result
        
        # 生成批量处理报告
        self._generate_batch_report(batch_result)
        
        logger.info(f"\n批量处理完成，共处理 {len(symbols)} 个股票")
        return batch_result
    
    def _generate_batch_report(self, batch_result):
        """
        生成批量处理报告
        
        Args:
            batch_result: 批量处理结果
        """
        try:
            logger.info("\n=== 批量处理报告 ===")
            
            # 统计结果
            completed_count = sum(1 for result in batch_result['results'].values() if result['status'] == 'completed')
            failed_count = sum(1 for result in batch_result['results'].values() if result['status'] == 'failed')
            
            logger.info(f"总处理股票数: {batch_result['total_symbols']}")
            logger.info(f"成功完成: {completed_count}")
            logger.info(f"处理失败: {failed_count}")
            
            # 统计数据质量
            quality_reports = [result['quality_report'] for result in batch_result['results'].values() 
                             if result.get('quality_report')]
            
            if quality_reports:
                avg_score = sum(report['raw_data_quality']['score'] for report in quality_reports) / len(quality_reports)
                logger.info(f"平均数据质量得分: {avg_score:.2f}")
            
            # 列出失败的股票
            if failed_count > 0:
                logger.info("\n失败的股票:")
                for symbol, result in batch_result['results'].items():
                    if result['status'] == 'failed':
                        logger.info(f"- {symbol}: {result.get('error_message', '未知错误')}")
            
            logger.info("=== 批量处理报告结束 ===")
        except Exception as e:
            logger.error(f"生成批量处理报告失败: {str(e)}")
    
    def get_system_status(self):
        """
        获取系统状态
        
        Returns:
            dict: 系统状态信息
        """
        # 获取任务统计信息
        task_stats = self.task_scheduler.get_task_stats()
        
        # 获取缓存统计信息
        cache_stats = self.spider.get_cache_stats()
        
        # 构建系统状态
        system_status = {
            'running': self.running,
            'timestamp': datetime.now().isoformat(),
            'task_stats': task_stats,
            'cache_stats': cache_stats,
            'context': self.task_scheduler.get_context(),
            'config': config.get_non_sensitive_dict()
        }
        
        return system_status
    
    def sync_multiple_stocks(self, symbols, start_date=None, end_date=None, force_update=False):
        """
        同步多个股票的数据
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            force_update: 是否强制更新
        """
        logger.info(f"开始同步 {len(symbols)} 个股票的数据...")
        
        task_ids = []
        for symbol in symbols:
            task_id = self.add_data_acquisition_task(symbol, start_date, end_date, force_update, priority='medium')
            if task_id:
                task_ids.append(task_id)
            # 避免请求过于频繁
            time.sleep(0.5)
        
        logger.info(f"已添加 {len(task_ids)} 个数据获取任务")
        return task_ids
    
    def get_task_result(self, task_id):
        """
        获取任务结果
        
        Args:
            task_id: 任务ID
        
        Returns:
            dict: 任务结果
        """
        return self.task_scheduler.get_task_result(task_id)

def main():
    """
    主函数
    """
    # 创建系统实例
    system = StockQuantSystem()
    
    # 启动系统
    system.start()
    
    try:
        # 示例：同步多个股票数据
        symbols = ['600000', '000001', '000002', '600036', '000858']
        system.sync_multiple_stocks(symbols)
        
        # 示例：运行单个股票的完整处理流程
        system.run_pipeline('600000')
        
        # 保持系统运行
        logger.info("系统正在运行，按 Ctrl+C 停止...")
        
        # 定期打印系统状态
        while True:
            status = system.get_system_status()
            logger.info(f"系统状态 - 运行中: {status['running']}, 任务统计: {status['task_stats']}")
            time.sleep(30)  # 每30秒打印一次系统状态
            
    except KeyboardInterrupt:
        logger.info("接收到停止信号，正在停止系统...")
    finally:
        # 停止系统
        system.stop()
        logger.info("系统已停止")

if __name__ == "__main__":
    main()