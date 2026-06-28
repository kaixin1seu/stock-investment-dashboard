import os
import sys
import threading
import time
from datetime import datetime
import logging
import traceback
from typing import Any, Optional

# 导入配置管理和状态管理器
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config
from utils.state_manager import get_state_manager
from spider.stock_spider import StockSpider
from processing.data_processor import DataProcessor
from model.stock_model import StockModel
from visualization.stock_visualizer import StockVisualizer

# 配置日志
logger = logging.getLogger(__name__)

class TaskScheduler:
    """
    任务调度器，负责管理任务队列、自动规划和执行任务
    """
    
    def __init__(self):
        """
        初始化任务调度器
        """
        # 任务队列 - 按优先级排序
        self.task_queue = []
        # 当前正在执行的任务
        self.current_task = None
        # 任务执行锁
        self.task_lock = threading.Lock()
        # 状态管理器
        self.state_manager = get_state_manager()
        # 上下文信息
        self.context = {}
        # 调度器状态
        self.running = False
        # 调度器线程
        self.scheduler_thread = None
        # 调度间隔
        self.schedule_interval = 5.0  # 调度器检查间隔，单位秒
        # 任务执行结果
        self.task_results = {}
        # 任务优先级映射
        self.priority_map = {
            'low': 0,
            'medium': 1,
            'high': 2
        }
        # 系统组件实例
        self.spider = StockSpider()
        self.data_processor = DataProcessor()
        self.stock_model = StockModel()
        self.visualizer = StockVisualizer()
        
        logger.info("任务调度器初始化完成")
    
    def start(self):
        """
        启动任务调度器
        """
        if not self.running:
            self.running = True
            self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self.scheduler_thread.start()
            logger.info("任务调度器已启动")
    
    def stop(self):
        """
        停止任务调度器
        """
        if self.running:
            self.running = False
            if self.scheduler_thread:
                self.scheduler_thread.join(timeout=10.0)
            logger.info("任务调度器已停止")
    
    def _scheduler_loop(self):
        """
        调度器主循环
        """
        while self.running:
            try:
                # 检查是否有任务需要执行
                self._check_tasks()
                # 休眠指定时间
                time.sleep(self.schedule_interval)
            except Exception as e:
                logger.error(f"调度器主循环出错: {str(e)}")
                time.sleep(1.0)  # 出错后短暂休眠再重试
    
    def _check_tasks(self):
        """
        检查并执行任务
        """
        with self.task_lock:
            # 如果没有正在执行的任务且任务队列不为空
            if not self.current_task and self.task_queue:
                # 按优先级排序任务队列
                self.task_queue.sort(key=lambda x: self.priority_map[x['priority']], reverse=True)
                # 获取下一个任务
                self.current_task = self.task_queue.pop(0)
                logger.info(f"开始执行任务: {self.current_task['task_id']}，类型: {self.current_task['task_type']}")
                
                # 启动任务执行线程
                task_thread = threading.Thread(target=self._execute_task, args=(self.current_task,))
                task_thread.daemon = True
                task_thread.start()
    
    def _execute_task(self, task):
        """
        执行任务
        
        Args:
            task: 任务字典
        """
        try:
            # 执行任务前的准备工作
            self._before_task_execution(task)
            
            # 设置任务开始时间
            task['start_time'] = datetime.now()
            
            # 执行任务
            task_result = self._run_task(task)
            
            # 任务执行后的处理
            self._after_task_execution(task, task_result)
        except Exception as e:
            logger.error(f"执行任务 {task['task_id']} 出错: {str(e)}")
            # 标记任务失败
            self._mark_task_failed(task, str(e))
            # 记录错误详情
            error_details = {
                'error_type': type(e).__name__,
                'error_message': str(e),
                'stack_trace': traceback.format_exc()[:500],  # 限制堆栈跟踪长度
                'timestamp': datetime.now().isoformat()
            }
            # 更新任务结果，包含详细错误信息
            self.task_results[task['task_id']]['error_details'] = error_details
        finally:
            # 清理当前任务
            with self.task_lock:
                self.current_task = None
    
    def _before_task_execution(self, task):
        """
        任务执行前的准备工作
        
        Args:
            task: 任务字典
        """
        # 更新任务状态为运行中
        self.state_manager.save_state(
            task_id=task['task_id'],
            task_type=task['task_type'],
            status="running",
            progress=0.0,
            current_step="start",
            context={**self.context, **task.get('context', {})}
        )
        logger.info(f"任务 {task['task_id']} 已开始执行")
    
    def _run_task(self, task):
        """
        实际执行任务的逻辑
        
        Args:
            task: 任务字典
        
        Returns:
            dict: 任务执行结果
        """
        task_type = task.get('task_type', 'unknown')
        task_id = task.get('task_id', 'unknown')
        context = task.get('context', {})
        
        logger.info(f"执行任务类型: {task_type}，任务ID: {task_id}")
        
        try:
            # 根据任务类型调用相应的执行函数
            if task_type == 'data_acquisition':
                # 数据获取任务
                result = self._execute_data_acquisition_task(task, context)
            elif task_type == 'data_processing':
                # 数据处理任务
                result = self._execute_data_processing_task(task, context)
            elif task_type == 'model_training':
                # 模型训练任务
                result = self._execute_model_training_task(task, context)
            elif task_type == 'visualization':
                # 可视化任务
                result = self._execute_visualization_task(task, context)
            else:
                # 未知任务类型
                logger.error(f"未知任务类型: {task_type}")
                result = {
                    'status': 'failed',
                    'message': f"未知任务类型: {task_type}",
                    'data': {}
                }
            
            return result
        except Exception as e:
            logger.error(f"执行任务 {task_id} 出错: {str(e)}")
            return {
                'status': 'failed',
                'message': str(e),
                'data': {}
            }
    
    def _execute_data_acquisition_task(self, task, context):
        """
        执行数据获取任务
        
        Args:
            task: 任务字典
            context: 任务上下文
        
        Returns:
            dict: 任务执行结果
        """
        symbol = context.get('symbol')
        start_date = context.get('start_date')
        end_date = context.get('end_date')
        force_update = context.get('force_update', False)
        
        if not symbol:
            return {
                'status': 'failed',
                'message': "缺少股票代码",
                'data': {}
            }
        
        # 调用爬虫获取数据
        df = self.spider.get_stock_data(symbol, start_date, end_date, force_update, task_id=task['task_id'])
        
        if df is not None:
            return {
                'status': 'success',
                'message': f"成功获取股票 {symbol} 的数据，共 {len(df)} 条记录",
                'data': {
                    'symbol': symbol,
                    'record_count': len(df),
                    'start_date': df['date'].min().strftime('%Y-%m-%d') if not df.empty else None,
                    'end_date': df['date'].max().strftime('%Y-%m-%d') if not df.empty else None
                }
            }
        else:
            return {
                'status': 'failed',
                'message': f"获取股票 {symbol} 的数据失败",
                'data': {
                    'symbol': symbol
                }
            }
    
    def _execute_data_processing_task(self, task, context):
        """
        执行数据处理任务
        
        Args:
            task: 任务字典
            context: 任务上下文
        
        Returns:
            dict: 任务执行结果
        """
        symbol = context.get('symbol')
        
        if not symbol:
            return {
                'status': 'failed',
                'message': "缺少股票代码",
                'data': {}
            }
        
        # 调用数据处理器处理数据
        processed_data = self.data_processor.process_data(symbol)
        
        if processed_data:
            return {
                'status': 'success',
                'message': f"成功处理股票 {symbol} 的数据",
                'data': {
                    'symbol': symbol,
                    'processed_data': processed_data.to_dict() if hasattr(processed_data, 'to_dict') else processed_data
                }
            }
        else:
            return {
                'status': 'failed',
                'message': f"处理股票 {symbol} 的数据失败",
                'data': {
                    'symbol': symbol
                }
            }
    
    def _execute_model_training_task(self, task, context):
        """
        执行模型训练任务
        
        Args:
            task: 任务字典
            context: 任务上下文
        
        Returns:
            dict: 任务执行结果
        """
        symbol = context.get('symbol')
        model_name = context.get('model_name', 'random_forest')
        
        if not symbol:
            return {
                'status': 'failed',
                'message': "缺少股票代码",
                'data': {}
            }
        
        # 调用模型训练器训练模型
        model_result = self.stock_model.train_model(symbol, model_name=model_name)
        
        if model_result:
            return {
                'status': 'success',
                'message': f"成功训练股票 {symbol} 的 {model_name} 模型",
                'data': {
                    'symbol': symbol,
                    'model_name': model_name,
                    'model_result': model_result
                }
            }
        else:
            return {
                'status': 'failed',
                'message': f"训练股票 {symbol} 的 {model_name} 模型失败",
                'data': {
                    'symbol': symbol,
                    'model_name': model_name
                }
            }
    
    def _execute_visualization_task(self, task, context):
        """
        执行可视化任务
        
        Args:
            task: 任务字典
            context: 任务上下文
        
        Returns:
            dict: 任务执行结果
        """
        symbol = context.get('symbol')
        
        if not symbol:
            return {
                'status': 'failed',
                'message': "缺少股票代码",
                'data': {}
            }
        
        # 调用可视化器生成可视化结果
        visualization_result = self.visualizer.visualize(symbol)
        
        if visualization_result:
            return {
                'status': 'success',
                'message': f"成功生成股票 {symbol} 的可视化结果",
                'data': {
                    'symbol': symbol,
                    'visualization_result': visualization_result
                }
            }
        else:
            return {
                'status': 'failed',
                'message': f"生成股票 {symbol} 的可视化结果失败",
                'data': {
                    'symbol': symbol
                }
            }
    
    def _after_task_execution(self, task, result):
        """
        任务执行后的处理
        
        Args:
            task: 任务字典
            result: 任务执行结果
        """
        try:
            # 计算任务执行时间
            execution_time = (datetime.now() - task.get('start_time', datetime.now())).total_seconds()
            
            # 增强任务结果信息
            enhanced_result = {
                **result,
                'execution_time': round(execution_time, 2),
                'task_id': task['task_id'],
                'task_type': task['task_type'],
                'priority': task['priority'],
                'start_time': task.get('start_time', datetime.now()).isoformat(),
                'end_time': datetime.now().isoformat(),
                'status': result.get('status', 'success')
            }
            
            # 标记任务完成
            self._mark_task_completed(task, enhanced_result)
            
            # 更新上下文信息
            self._update_context(task, enhanced_result)
            
            # 压缩上下文信息
            self._compress_context()
            
            # 自动规划下一个任务
            self._auto_plan_next_task(task, enhanced_result)
            
            # 生成详细的任务完成日志
            logger.info(
                f"任务 {task['task_id']} 执行完成: "
                f"类型={task['task_type']}, "
                f"状态={enhanced_result['status']}, "
                f"耗时={enhanced_result['execution_time']}秒, "
                f"优先级={task['priority']}"
            )
            
            # 如果是关键任务，发送通知
            if task['priority'] == 'high' and enhanced_result['status'] == 'success':
                logger.info(f"✅ 高优先级任务 {task['task_id']} 成功完成，耗时 {enhanced_result['execution_time']} 秒")
            elif task['priority'] == 'high' and enhanced_result['status'] == 'failed':
                logger.error(f"❌ 高优先级任务 {task['task_id']} 执行失败，耗时 {enhanced_result['execution_time']} 秒")
        except Exception as e:
            logger.error(f"处理任务结果出错: {str(e)}")
            # 记录错误详情
            error_details = {
                'error_type': type(e).__name__,
                'error_message': str(e),
                'stack_trace': traceback.format_exc()[:500],
                'timestamp': datetime.now().isoformat()
            }
            logger.error(f"错误详情: {error_details}")
    
    def _mark_task_completed(self, task, result):
        """
        标记任务完成
        
        Args:
            task: 任务字典
            result: 任务执行结果
        """
        # 更新任务状态为完成
        self.state_manager.complete_task(
            task_id=task['task_id'],
            results=result
        )
        
        # 保存任务结果
        self.task_results[task['task_id']] = result
    
    def _mark_task_failed(self, task, error_message):
        """
        标记任务失败
        
        Args:
            task: 任务字典
            error_message: 错误信息
        """
        # 更新任务状态为失败
        self.state_manager.fail_task(
            task_id=task['task_id'],
            error_message=error_message
        )
        
        # 保存任务结果
        self.task_results[task['task_id']] = {
            'status': 'failed',
            'message': error_message,
            'data': {}
        }
    
    def _update_context(self, task, result):
        """
        更新上下文信息
        
        Args:
            task: 任务字典
            result: 任务执行结果
        """
        # 更新上下文信息
        context_update = {
            'last_task_id': task['task_id'],
            'last_task_type': task['task_type'],
            'last_task_status': result['status'],
            'last_task_time': datetime.now().isoformat(),
            'task_count': self.context.get('task_count', 0) + 1
        }
        
        # 根据任务类型和结果更新上下文
        if task['task_type'] == 'data_acquisition':
            # 数据获取任务完成后更新相关上下文
            context_update['last_data_symbol'] = task.get('context', {}).get('symbol')
            context_update['last_data_date'] = datetime.now().isoformat()
        elif task['task_type'] == 'data_processing':
            # 数据处理任务完成后更新相关上下文
            context_update['last_processing_result'] = result.get('data')
        elif task['task_type'] == 'model_training':
            # 模型训练任务完成后更新相关上下文
            context_update['last_model_name'] = task.get('context', {}).get('model_name')
            context_update['last_model_score'] = result.get('data', {}).get('score')
        
        # 更新上下文
        self.context.update(context_update)
        logger.info(f"上下文信息已更新，当前上下文: {list(self.context.keys())}")
    
    def _compress_context(self):
        """
        压缩上下文信息
        """
        # 这里实现上下文压缩逻辑
        # 例如，删除过期的上下文信息，合并重复的信息等
        
        # 示例：保留最近10个任务的结果
        task_ids = list(self.task_results.keys())
        if len(task_ids) > 10:
            # 删除最旧的任务结果
            old_task_ids = task_ids[:-10]
            for task_id in old_task_ids:
                if task_id in self.task_results:
                    del self.task_results[task_id]
            logger.info(f"上下文已压缩，保留了最近10个任务结果")
    
    def _auto_plan_next_task(self, current_task, result):
        """
        自动规划下一个任务
        
        Args:
            current_task: 当前任务字典
            result: 当前任务执行结果
        """
        # 根据当前任务类型和结果自动规划下一个任务
        if current_task['task_type'] == 'data_acquisition' and result['status'] == 'success':
            # 数据获取任务完成后，自动规划数据处理任务
            next_task = self._create_data_processing_task(current_task)
            if next_task:
                self.add_task(next_task)
        elif current_task['task_type'] == 'data_processing' and result['status'] == 'success':
            # 数据处理任务完成后，自动规划回归模型训练任务和分类模型训练任务
            
            # 规划回归模型训练任务
            regression_task = self._create_model_training_task(current_task)
            if regression_task:
                self.add_task(regression_task)
            
            # 规划分类模型训练任务
            classification_task = self._create_classification_training_task(current_task)
            if classification_task:
                self.add_task(classification_task)
        elif current_task['task_type'] == 'model_training' and result['status'] == 'success':
            # 模型训练任务完成后，自动规划可视化任务
            visualization_task = self._create_visualization_task(current_task)
            if visualization_task:
                self.add_task(visualization_task)
        
        logger.info(f"自动规划任务完成")
    
    def _create_data_processing_task(self, current_task):
        """
        创建数据处理任务
        
        Args:
            current_task: 当前任务字典
        
        Returns:
            dict: 数据处理任务字典
        """
        symbol = current_task.get('context', {}).get('symbol')
        if symbol:
            return {
                'task_id': self.state_manager.generate_task_id(),
                'task_type': 'data_processing',
                'priority': 'medium',
                'context': {
                    'symbol': symbol,
                    'source_task_id': current_task['task_id']
                },
                'created_time': datetime.now().isoformat()
            }
        return None
    
    def _create_model_training_task(self, current_task):
        """
        创建回归模型训练任务
        
        Args:
            current_task: 当前任务字典
        
        Returns:
            dict: 回归模型训练任务字典
        """
        symbol = current_task.get('context', {}).get('symbol')
        if symbol:
            return {
                'task_id': self.state_manager.generate_task_id(),
                'task_type': 'model_training',
                'priority': 'high',
                'context': {
                    'symbol': symbol,
                    'source_task_id': current_task['task_id'],
                    'model_type': 'random_forest',
                    'task_type': 'regression'  # 回归任务
                },
                'created_time': datetime.now().isoformat()
            }
        return None
    
    def _create_classification_training_task(self, current_task):
        """
        创建分类模型训练任务
        
        Args:
            current_task: 当前任务字典
        
        Returns:
            dict: 分类模型训练任务字典
        """
        symbol = current_task.get('context', {}).get('symbol')
        if symbol:
            # 创建二分类预测任务
            binary_task = {
                'task_id': self.state_manager.generate_task_id(),
                'task_type': 'model_training',
                'priority': 'high',
                'context': {
                    'symbol': symbol,
                    'source_task_id': current_task['task_id'],
                    'model_type': 'random_forest',
                    'task_type': 'classification',  # 分类任务
                    'classification_type': 'binary',  # 二分类
                    'threshold': 0.01  # 1% 涨跌阈值
                },
                'created_time': datetime.now().isoformat()
            }
            return binary_task
        return None
    
    def _create_visualization_task(self, current_task):
        """
        创建可视化任务
        
        Args:
            current_task: 当前任务字典
        
        Returns:
            dict: 可视化任务字典
        """
        symbol = current_task.get('context', {}).get('symbol')
        if symbol:
            return {
                'task_id': self.state_manager.generate_task_id(),
                'task_type': 'visualization',
                'priority': 'medium',
                'context': {
                    'symbol': symbol,
                    'source_task_id': current_task['task_id']
                },
                'created_time': datetime.now().isoformat()
            }
        return None
    
    def add_task(self, task: Dict[str, Any]):
        """
        添加任务到任务队列
        
        Args:
            task: 任务字典
        """
        # 验证任务格式
        if not self._validate_task(task):
            logger.error(f"无效的任务格式: {task}")
            return False
        
        # 确保任务包含必要的字段
        task = self._ensure_task_fields(task)
        
        with self.task_lock:
            # 添加任务到队列
            self.task_queue.append(task)
            logger.info(f"任务 {task['task_id']} 已添加到队列，当前队列长度: {len(self.task_queue)}")
        
        return True
    
    def _validate_task(self, task: Dict[str, Any]) -> bool:
        """
        验证任务格式
        
        Args:
            task: 任务字典
        
        Returns:
            bool: 任务格式是否有效
        """
        # 检查必要字段
        required_fields = ['task_id', 'task_type', 'priority']
        for field in required_fields:
            if field not in task:
                logger.error(f"任务缺少必要字段: {field}")
                return False
        
        # 检查任务类型是否有效
        valid_task_types = ['data_acquisition', 'data_processing', 'model_training', 'visualization']
        if task['task_type'] not in valid_task_types:
            logger.error(f"无效的任务类型: {task['task_type']}")
            return False
        
        # 检查优先级是否有效
        if task['priority'] not in self.priority_map:
            logger.error(f"无效的任务优先级: {task['priority']}")
            return False
        
        return True
    
    def _ensure_task_fields(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        确保任务包含所有必要字段
        
        Args:
            task: 任务字典
        
        Returns:
            dict: 完整的任务字典
        """
        # 确保任务包含上下文信息
        if 'context' not in task:
            task['context'] = {}
        
        # 确保任务包含创建时间
        if 'created_time' not in task:
            task['created_time'] = datetime.now().isoformat()
        
        # 确保任务包含进度信息
        if 'progress' not in task:
            task['progress'] = 0.0
        
        # 确保任务包含当前步骤
        if 'current_step' not in task:
            task['current_step'] = 'start'
        
        return task
    
    def get_task_queue(self) -> List[Dict[str, Any]]:
        """
        获取任务队列
        
        Returns:
            list: 任务队列列表
        """
        with self.task_lock:
            return self.task_queue.copy()
    
    def get_current_task(self) -> Optional[Dict[str, Any]]:
        """
        获取当前正在执行的任务
        
        Returns:
            dict: 当前任务字典
        """
        with self.task_lock:
            return self.current_task
    
    def get_context(self) -> Dict[str, Any]:
        """
        获取上下文信息
        
        Returns:
            dict: 上下文信息字典
        """
        return self.context.copy()
    
    def clear_task_queue(self):
        """
        清空任务队列
        """
        with self.task_lock:
            self.task_queue.clear()
            logger.info("任务队列已清空")
    
    def pause_current_task(self):
        """
        暂停当前正在执行的任务
        """
        if self.current_task:
            # 暂停任务
            self.state_manager.pause_task(self.current_task['task_id'])
            logger.info(f"任务 {self.current_task['task_id']} 已暂停")
    
    def resume_current_task(self):
        """
        恢复当前正在执行的任务
        """
        if self.current_task:
            # 恢复任务
            self.state_manager.resume_task(self.current_task['task_id'])
            logger.info(f"任务 {self.current_task['task_id']} 已恢复")
    
    def cancel_task(self, task_id: str):
        """
        取消指定任务
        
        Args:
            task_id: 任务ID
        """
        with self.task_lock:
            # 如果是当前任务，无法取消
            if self.current_task and self.current_task['task_id'] == task_id:
                logger.warning(f"无法取消正在执行的任务: {task_id}")
                return False
            
            # 从任务队列中移除任务
            self.task_queue = [task for task in self.task_queue if task['task_id'] != task_id]
            logger.info(f"任务 {task_id} 已从队列中移除")
            return True
    
    def get_task_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        获取任务结果
        
        Args:
            task_id: 任务ID
        
        Returns:
            dict: 任务结果字典
        """
        return self.task_results.get(task_id)
    
    def get_task_stats(self) -> Dict[str, Any]:
        """
        获取任务统计信息
        
        Returns:
            dict: 任务统计信息
        """
        # 统计任务状态
        task_states = self.state_manager.list_states()
        stats = {
            'total_tasks': len(task_states),
            'running_tasks': sum(1 for task in task_states if task['status'] == 'running'),
            'completed_tasks': sum(1 for task in task_states if task['status'] == 'completed'),
            'failed_tasks': sum(1 for task in task_states if task['status'] == 'failed'),
            'paused_tasks': sum(1 for task in task_states if task['status'] == 'paused'),
            'queue_length': len(self.task_queue),
            'context_size': len(self.context),
            'results_count': len(self.task_results)
        }
        
        return stats

# 单例模式
_task_scheduler_instance = None

def get_task_scheduler():
    """
    获取任务调度器实例（单例模式）
    """
    global _task_scheduler_instance
    if _task_scheduler_instance is None:
        _task_scheduler_instance = TaskScheduler()
    return _task_scheduler_instance

if __name__ == "__main__":
    # 测试代码
    import logging
    
    # 配置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # 创建任务调度器
    scheduler = TaskScheduler()
    
    # 启动调度器
    scheduler.start()
    
    # 创建测试任务
    state_manager = get_state_manager()
    task1 = {
        'task_id': state_manager.generate_task_id(),
        'task_type': 'data_acquisition',
        'priority': 'high',
        'context': {
            'symbol': '600000',
            'start_date': '2025-01-01',
            'end_date': '2025-12-31'
        }
    }
    
    task2 = {
        'task_id': state_manager.generate_task_id(),
        'task_type': 'data_processing',
        'priority': 'medium',
        'context': {
            'symbol': '600000'
        }
    }
    
    # 添加任务到队列
    scheduler.add_task(task1)
    scheduler.add_task(task2)
    
    # 等待任务执行
    time.sleep(15)
    
    # 获取任务统计信息
    stats = scheduler.get_task_stats()
    print(f"任务统计信息: {stats}")
    
    # 停止调度器
    scheduler.stop()