import json
import os
import uuid
import shutil
from datetime import datetime, timedelta
import logging

# 导入配置管理
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StateManager:
    """
    状态管理器，用于保存和恢复任务状态
    """
    
    def __init__(self, state_dir=None):
        """
        初始化状态管理器
        state_dir: 状态文件保存目录，默认使用配置管理中的STATE_DIR
        """
        if state_dir is None:
            # 使用配置管理中的状态目录
            self.state_dir = config.STATE_DIR
        else:
            self.state_dir = state_dir
        
        # 转换为绝对路径
        self.state_dir = os.path.abspath(self.state_dir)
        
        # 确保状态目录和备份目录存在
        self.backup_dir = os.path.join(self.state_dir, 'backups')
        os.makedirs(self.state_dir, exist_ok=True)
        os.makedirs(self.backup_dir, exist_ok=True)
        
        logger.info(f"状态管理器初始化完成，状态文件将保存在：{self.state_dir}")
        logger.info(f"状态备份将保存在：{self.backup_dir}")
    
    def generate_task_id(self):
        """
        生成唯一的任务ID
        """
        return str(uuid.uuid4())
    
    def _validate_state_data(self, state_data):
        """
        验证状态数据的完整性和正确性
        
        参数：
        state_data: 状态数据字典
        
        返回：
        bool: 状态数据是否有效
        """
        required_fields = ['task_id', 'task_type', 'status', 'progress', 'current_step', 'created_time', 'last_updated_time']
        
        # 检查必填字段
        for field in required_fields:
            if field not in state_data:
                logger.error(f"状态数据缺少必填字段：{field}")
                return False
        
        # 检查状态值
        valid_statuses = ['running', 'paused', 'completed', 'failed']
        if state_data['status'] not in valid_statuses:
            logger.error(f"无效的状态值：{state_data['status']}")
            return False
        
        # 检查进度范围
        if not (0.0 <= state_data['progress'] <= 1.0):
            logger.error(f"无效的进度值：{state_data['progress']}")
            return False
        
        return True
    
    def _create_backup(self, task_id):
        """
        为任务状态创建备份
        
        参数：
        task_id: 任务ID
        """
        try:
            state_file = os.path.join(self.state_dir, f"{task_id}.json")
            if os.path.exists(state_file):
                # 创建带时间戳的备份文件名
                backup_filename = f"{task_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.json"
                backup_file = os.path.join(self.backup_dir, backup_filename)
                # 复制文件到备份目录
                shutil.copy2(state_file, backup_file)
                logger.debug(f"已为任务 {task_id} 创建状态备份")
        except Exception as e:
            logger.error(f"创建状态备份失败：{e}")
    
    def save_state(self, task_id, task_type, status, progress, current_step, context=None, results=None):
        """
        保存任务状态
        
        参数：
        task_id: 任务ID
        task_type: 任务类型（data_acquisition, data_processing, model_training）
        status: 任务状态（running, paused, completed, failed）
        progress: 任务进度（0.0 - 1.0）
        current_step: 当前执行步骤
        context: 任务上下文信息
        results: 已完成步骤的结果
        """
        try:
            # 创建状态数据
            state_data = {
                "task_id": task_id,
                "task_type": task_type,
                "status": status,
                "progress": progress,
                "current_step": current_step,
                "created_time": datetime.now().isoformat(),
                "last_updated_time": datetime.now().isoformat(),
                "context": context or {},
                "results": results or {},
                "retry_count": 0
            }
            
            # 验证状态数据
            if not self._validate_state_data(state_data):
                return False
            
            # 保存状态到文件
            state_file = os.path.join(self.state_dir, f"{task_id}.json")
            
            # 在保存前创建备份（如果文件已存在）
            if os.path.exists(state_file):
                self._create_backup(task_id)
            
            with open(state_file, 'w', encoding='utf-8') as f:
                json.dump(state_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"任务状态已保存：{task_id}，当前状态：{status}，进度：{progress:.2%}")
            return True
        except Exception as e:
            logger.error(f"保存任务状态失败：{e}")
            return False
    
    def save_snapshot(self, task_id, snapshot_name=None):
        """
        保存任务快照，用于更细粒度的断点续传
        
        参数：
        task_id: 任务ID
        snapshot_name: 快照名称，可选
        
        返回：
        bool: 是否保存成功
        """
        try:
            # 加载当前状态
            state_data = self.load_state(task_id)
            if state_data is None:
                logger.error(f"保存快照失败：任务状态不存在 {task_id}")
                return False
            
            # 创建快照目录
            snapshot_dir = os.path.join(self.state_dir, f"{task_id}_snapshots")
            os.makedirs(snapshot_dir, exist_ok=True)
            
            # 生成快照文件名
            if snapshot_name is None:
                snapshot_name = f"snapshot_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # 添加快照信息
            state_data['snapshot_name'] = snapshot_name
            state_data['snapshot_time'] = datetime.now().isoformat()
            
            # 保存快照
            snapshot_file = os.path.join(snapshot_dir, f"{snapshot_name}.json")
            with open(snapshot_file, 'w', encoding='utf-8') as f:
                json.dump(state_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"任务快照已保存：{task_id}，快照名称：{snapshot_name}")
            return True
        except Exception as e:
            logger.error(f"保存任务快照失败：{e}")
            return False
    
    def load_state(self, task_id):
        """
        加载任务状态
        
        参数：
        task_id: 任务ID
        
        返回：
        状态数据字典，如果文件不存在或加载失败则返回None
        """
        try:
            state_file = os.path.join(self.state_dir, f"{task_id}.json")
            if not os.path.exists(state_file):
                logger.warning(f"状态文件不存在：{task_id}")
                return None
            
            with open(state_file, 'r', encoding='utf-8') as f:
                state_data = json.load(f)
            
            # 验证状态数据
            if not self._validate_state_data(state_data):
                logger.error(f"无效的状态数据：{task_id}")
                return None
            
            logger.info(f"任务状态已加载：{task_id}，当前状态：{state_data['status']}")
            return state_data
        except json.JSONDecodeError as e:
            logger.error(f"解析状态文件失败：{e}，尝试从备份恢复")
            # 尝试从备份恢复
            return self._recover_from_backup(task_id)
        except Exception as e:
            logger.error(f"加载任务状态失败：{e}")
            return None
    
    def _recover_from_backup(self, task_id):
        """
        从备份中恢复任务状态
        
        参数：
        task_id: 任务ID
        
        返回：
        dict: 恢复的状态数据字典，如果恢复失败则返回None
        """
        try:
            # 查找最新的备份文件
            backup_files = []
            for filename in os.listdir(self.backup_dir):
                if filename.startswith(f"{task_id}_") and filename.endswith('.json'):
                    backup_files.append(filename)
            
            if not backup_files:
                logger.error(f"没有找到任务 {task_id} 的备份文件")
                return None
            
            # 按时间戳排序，最新的备份排在最后
            backup_files.sort()
            latest_backup = backup_files[-1]
            
            # 加载最新备份
            backup_file = os.path.join(self.backup_dir, latest_backup)
            with open(backup_file, 'r', encoding='utf-8') as f:
                state_data = json.load(f)
            
            # 验证恢复的数据
            if self._validate_state_data(state_data):
                # 更新最后恢复时间
                state_data['last_recovered_time'] = datetime.now().isoformat()
                # 保存恢复后的状态
                state_file = os.path.join(self.state_dir, f"{task_id}.json")
                with open(state_file, 'w', encoding='utf-8') as f:
                    json.dump(state_data, f, ensure_ascii=False, indent=2)
                
                logger.info(f"已从备份恢复任务状态：{task_id}")
                return state_data
            else:
                logger.error(f"恢复的状态数据无效：{task_id}")
                return None
        except Exception as e:
            logger.error(f"从备份恢复任务状态失败：{e}")
            return None
    
    def load_snapshot(self, task_id, snapshot_name=None):
        """
        加载任务快照
        
        参数：
        task_id: 任务ID
        snapshot_name: 快照名称，可选，None表示加载最新快照
        
        返回：
        dict: 快照数据字典，如果加载失败则返回None
        """
        try:
            snapshot_dir = os.path.join(self.state_dir, f"{task_id}_snapshots")
            if not os.path.exists(snapshot_dir):
                logger.warning(f"快照目录不存在：{snapshot_dir}")
                return None
            
            if snapshot_name is None:
                # 加载最新快照
                snapshots = []
                for filename in os.listdir(snapshot_dir):
                    if filename.endswith('.json'):
                        snapshots.append(filename)
                
                if not snapshots:
                    logger.warning(f"没有可用的快照：{task_id}")
                    return None
                
                # 按文件名排序，最新的快照排在最后
                snapshots.sort()
                snapshot_name = snapshots[-1].replace('.json', '')
            
            # 加载指定快照
            snapshot_file = os.path.join(snapshot_dir, f"{snapshot_name}.json")
            if not os.path.exists(snapshot_file):
                logger.warning(f"快照文件不存在：{snapshot_file}")
                return None
            
            with open(snapshot_file, 'r', encoding='utf-8') as f:
                snapshot_data = json.load(f)
            
            logger.info(f"任务快照已加载：{task_id}，快照名称：{snapshot_name}")
            return snapshot_data
        except Exception as e:
            logger.error(f"加载任务快照失败：{e}")
            return None
    
    def list_states(self, status=None):
        """
        列出所有状态文件
        
        参数：
        status: 状态过滤，可选值：running, paused, completed, failed
        
        返回：
        状态文件列表
        """
        try:
            state_files = []
            for filename in os.listdir(self.state_dir):
                if filename.endswith('.json') and '_snapshots' not in filename:
                    file_path = os.path.join(self.state_dir, filename)
                    with open(file_path, 'r', encoding='utf-8') as f:
                        state_data = json.load(f)
                    
                    if self._validate_state_data(state_data):
                        if status is None or state_data['status'] == status:
                            state_files.append(state_data)
            
            # 按最后更新时间排序
            state_files.sort(key=lambda x: x['last_updated_time'], reverse=True)
            
            return state_files
        except Exception as e:
            logger.error(f"列出状态文件失败：{e}")
            return []
    
    def update_state(self, task_id, **kwargs):
        """
        更新任务状态
        
        参数：
        task_id: 任务ID
        **kwargs: 要更新的状态字段
        """
        try:
            # 加载当前状态
            state_data = self.load_state(task_id)
            if state_data is None:
                logger.error(f"更新状态失败：任务状态不存在 {task_id}")
                return False
            
            # 创建备份
            self._create_backup(task_id)
            
            # 更新状态字段
            for key, value in kwargs.items():
                state_data[key] = value
            
            # 更新最后更新时间
            state_data['last_updated_time'] = datetime.now().isoformat()
            
            # 验证更新后的状态数据
            if not self._validate_state_data(state_data):
                logger.error(f"更新后的状态数据无效：{task_id}")
                return False
            
            # 保存更新后的状态
            state_file = os.path.join(self.state_dir, f"{task_id}.json")
            with open(state_file, 'w', encoding='utf-8') as f:
                json.dump(state_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"任务状态已更新：{task_id}")
            return True
        except Exception as e:
            logger.error(f"更新任务状态失败：{e}")
            return False
    
    def delete_state(self, task_id):
        """
        删除任务状态
        
        参数：
        task_id: 任务ID
        """
        try:
            # 删除主状态文件
            state_file = os.path.join(self.state_dir, f"{task_id}.json")
            if os.path.exists(state_file):
                os.remove(state_file)
                logger.info(f"任务状态已删除：{task_id}")
            
            # 删除快照目录
            snapshot_dir = os.path.join(self.state_dir, f"{task_id}_snapshots")
            if os.path.exists(snapshot_dir):
                shutil.rmtree(snapshot_dir)
                logger.info(f"任务快照目录已删除：{task_id}")
            
            return True
        except Exception as e:
            logger.error(f"删除任务状态失败：{e}")
            return False
    
    def pause_task(self, task_id):
        """
        暂停任务
        
        参数：
        task_id: 任务ID
        """
        # 保存快照
        self.save_snapshot(task_id, f"paused_{datetime.now().strftime('%Y%m%d%H%M%S')}")
        return self.update_state(task_id, status="paused")
    
    def resume_task(self, task_id):
        """
        恢复任务
        
        参数：
        task_id: 任务ID
        """
        # 保存恢复前的快照
        self.save_snapshot(task_id, f"resumed_{datetime.now().strftime('%Y%m%d%H%M%S')}")
        return self.update_state(task_id, status="running")
    
    def complete_task(self, task_id, results=None):
        """
        完成任务
        
        参数：
        task_id: 任务ID
        results: 任务结果
        """
        # 保存最终快照
        self.save_snapshot(task_id, "completed")
        return self.update_state(task_id, status="completed", progress=1.0, results=results)
    
    def fail_task(self, task_id, error_message=None):
        """
        标记任务失败
        
        参数：
        task_id: 任务ID
        error_message: 错误信息
        """
        # 保存失败前的快照
        self.save_snapshot(task_id, f"failed_{datetime.now().strftime('%Y%m%d%H%M%S')}")
        return self.update_state(task_id, status="failed", results={"error": error_message})
    
    def cleanup_old_backups(self, days=7):
        """
        清理旧的备份文件
        
        参数：
        days: 保留备份的天数
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            deleted_count = 0
            
            for filename in os.listdir(self.backup_dir):
                backup_file = os.path.join(self.backup_dir, filename)
                # 获取文件的修改时间
                mtime = datetime.fromtimestamp(os.path.getmtime(backup_file))
                # 删除超过指定天数的备份
                if mtime < cutoff_date:
                    os.remove(backup_file)
                    deleted_count += 1
            
            logger.info(f"已清理 {deleted_count} 个旧的备份文件")
            return deleted_count
        except Exception as e:
            logger.error(f"清理旧备份失败：{e}")
            return 0
    
    def get_latest_state(self, task_type=None):
        """
        获取最新的任务状态
        
        参数：
        task_type: 任务类型过滤
        
        返回：
        最新的状态数据，如果没有则返回None
        """
        states = self.list_states()
        if not states:
            return None
        
        # 如果指定了任务类型，过滤后再选择最新的
        if task_type:
            filtered_states = [state for state in states if state['task_type'] == task_type]
            if not filtered_states:
                return None
            return filtered_states[0]
        
        return states[0]
    
    def restore_context(self, state_data):
        """
        从状态数据中恢复上下文
        
        参数：
        state_data: 状态数据字典
        
        返回：
        恢复的上下文信息
        """
        try:
            context = state_data.get('context', {})
            logger.info(f"上下文恢复完成，包含 {len(context)} 个字段")
            return context
        except Exception as e:
            logger.error(f"恢复上下文失败：{e}")
            return {}

# 单例模式
_state_manager_instance = None

def get_state_manager(state_dir=None):
    """
    获取状态管理器实例（单例模式）
    """
    global _state_manager_instance
    if _state_manager_instance is None:
        _state_manager_instance = StateManager(state_dir)
    return _state_manager_instance

if __name__ == "__main__":
    # 测试代码
    state_manager = StateManager()
    
    # 生成任务ID
    task_id = state_manager.generate_task_id()
    print(f"生成的任务ID: {task_id}")
    
    # 保存任务状态
    state_manager.save_state(
        task_id=task_id,
        task_type="data_acquisition",
        status="running",
        progress=0.5,
        current_step="fetching_data",
        context={"symbol": "600000", "start_date": "2025-01-01", "end_date": "2025-12-31"},
        results={"step1": "completed"}
    )
    
    # 加载任务状态
    loaded_state = state_manager.load_state(task_id)
    print(f"加载的任务状态: {loaded_state['status']}")
    
    # 更新任务状态
    state_manager.update_state(task_id, progress=0.8, current_step="processing_data")
    
    # 列出所有状态
    states = state_manager.list_states()
    print(f"共有 {len(states)} 个任务状态")
    
    # 暂停任务
    state_manager.pause_task(task_id)
    
    # 删除任务状态
    state_manager.delete_state(task_id)
    print("测试完成")
