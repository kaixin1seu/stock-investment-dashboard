import os
import re
import sys
import yaml
from pathlib import Path
from typing import Any, Optional, Union, Set, Dict
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """
    系统配置类，集中管理所有配置项
    实现安全的配置管理，包括敏感信息保护、输入验证和类型转换
    支持多环境配置管理
    """
    
    # 环境类型
    ENVIRONMENTS: Set[str] = {'development', 'testing', 'production'}
    
    # 配置文件名称
    CONFIG_FILES: Dict[str, str] = {
        'development': 'config_dev.yaml',
        'testing': 'config_test.yaml',
        'production': 'config_prod.yaml'
    }
    
    # 安全配置常量
    _SENSITIVE_KEYS: Set[str] = {'TUSHARE_TOKEN', 'ENCRYPTION_KEY'}  # 敏感配置项列表
    _VALID_LOG_LEVELS: Set[str] = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}  # 有效日志级别
    _VALID_DATA_SOURCES: Set[str] = {'tushare', 'eastmoney', 'simulated', 'akshare', 'baostock', 'sina', 'yahoo', 'tiingo'}  # 有效数据源
    _VALID_TASK_PRIORITIES: Set[str] = {'low', 'medium', 'high'}  # 有效任务优先级
    
    # 当前环境
    _current_env: str = os.environ.get('ENVIRONMENT', 'development')
    
    def __init__(self) -> None:
        """
        初始化配置，加载环境变量和配置文件
        """
        # 项目根目录
        self.BASE_DIR: Path = Path(__file__).parent.parent.absolute()
        
        # 配置目录
        self.CONFIG_DIR: Path = self.BASE_DIR / 'config'
        self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        
        # 获取当前环境
        self.ENVIRONMENT: str = self._get_environment()
        
        # 加载配置文件
        self._config_data: Dict[str, Any] = self._load_config_file()
        
        # 数据目录配置
        self.DATA_DIR: Path = self._get_path_config('DATA_DIR', 'data')
        
        # 状态文件目录
        self.STATE_DIR: Path = self._get_path_config('STATE_DIR', '.state')
        
        # 模型保存目录
        self.MODEL_SAVE_DIR: Path = self._get_path_config('MODEL_SAVE_DIR', 'models')
        
        # 日志配置
        self.LOG_LEVEL: str = self._get_validated_config('LOG_LEVEL', 'INFO', self._VALID_LOG_LEVELS)
        self.LOG_FILE: Path = self._get_path_config('LOG_FILE', 'logs/stock_quant.log', is_file=True)
        self.LOG_ROTATION: str = self._get_config_value('LOG_ROTATION', 'midnight')
        self.LOG_BACKUP_COUNT: int = self._get_int_config('LOG_BACKUP_COUNT', '7', min_value=1, max_value=365)
        
        # 加密密钥 - 敏感信息
        self.ENCRYPTION_KEY: str = self._get_sensitive_config('ENCRYPTION_KEY', 'default_encryption_key_1234567890123456')
        
        # Tushare API配置 - 敏感信息
        self.TUSHARE_TOKEN: str = self._get_sensitive_config('TUSHARE_TOKEN', '')
        
        # Tiingo API配置 - 敏感信息
        self.TIINGO_API_KEY: str = self._get_sensitive_config('TIINGO_API_KEY', 'api916debe8d1a787d683b9b478cdcf77dcaac5314e')
        self.TIINGO_BASE_URL: str = self._get_config_value('TIINGO_BASE_URL', 'https://api.tiingo.com/tiingo/')
        self.TIINGO_REQUEST_LIMIT: int = self._get_int_config('TIINGO_REQUEST_LIMIT', '50', min_value=1, max_value=500)
        
        # 数据源配置
        self.DEFAULT_DATA_SOURCE: str = self._get_validated_config('DEFAULT_DATA_SOURCE', 'tushare', self._VALID_DATA_SOURCES)
        self.BACKUP_DATA_SOURCE: str = self._get_validated_config('BACKUP_DATA_SOURCE', 'tiingo', self._VALID_DATA_SOURCES)
        
        # API请求配置
        self.REQUEST_INTERVAL: float = self._get_float_config('REQUEST_INTERVAL', '1.0', min_value=0.1, max_value=10.0)
        self.MAX_RETRIES: int = self._get_int_config('MAX_RETRIES', '3', min_value=0, max_value=10)
        self.RETRY_DELAY: float = self._get_float_config('RETRY_DELAY', '2.0', min_value=0.5, max_value=30.0)
        
        # 缓存配置
        self.CACHE_TTL: int = self._get_int_config('CACHE_TTL', '3600', min_value=60, max_value=86400)
        self.MIN_UPDATE_INTERVAL: int = self._get_int_config('MIN_UPDATE_INTERVAL', '600', min_value=60, max_value=3600)
        self.CACHE_VERSION: str = self._get_config_value('CACHE_VERSION', 'v1')  # 缓存版本，用于管理缓存结构变更
        
        # Redis配置
        self.REDIS_HOST: str = self._get_config_value('REDIS_HOST', 'localhost')
        self.REDIS_PORT: int = self._get_int_config('REDIS_PORT', '6379', min_value=1, max_value=65535)
        self.REDIS_PASSWORD: str = self._get_sensitive_config('REDIS_PASSWORD', '')
        self.REDIS_DB: int = self._get_int_config('REDIS_DB', '0', min_value=0, max_value=15)
        
        # 任务配置
        self.DEFAULT_TASK_PRIORITY: str = self._get_validated_config('DEFAULT_TASK_PRIORITY', 'medium', self._VALID_TASK_PRIORITIES)
        self.MAX_CONCURRENT_TASKS: int = self._get_int_config('MAX_CONCURRENT_TASKS', '5', min_value=1, max_value=20)
        
        # 模型配置
        self.DEFAULT_MODEL: str = self._get_config_value('DEFAULT_MODEL', 'random_forest')
        
        # 数据处理配置
        self.CLEAN_DATA: bool = self._get_bool_config('CLEAN_DATA', 'True')  # 是否自动清洗数据
        self.CALCULATE_INDICATORS: bool = self._get_bool_config('CALCULATE_INDICATORS', 'True')  # 是否自动计算技术指标
        
        # 安全配置
        self.MAX_FILE_SIZE: int = self._get_int_config('MAX_FILE_SIZE', str(10 * 1024 * 1024), min_value=1024, max_value=100 * 1024 * 1024)  # 最大文件大小，10MB
        self.ALLOWED_EXTENSIONS: Set[str] = {'.csv', '.json', '.pkl'}  # 允许的文件扩展名
        
        # 验证敏感配置
        self._validate_sensitive_configs()
        
        # 确保必要的目录存在
        self._ensure_directories_exist()
    
    def _get_environment(self) -> str:
        """
        获取当前环境
        
        Returns:
            当前环境名称
        """
        env = os.environ.get('ENVIRONMENT', 'development')
        if env not in self.ENVIRONMENTS:
            print(f"WARNING: Invalid environment {env}, using development environment")
            return 'development'
        return env
    
    def _load_config_file(self) -> Dict[str, Any]:
        """
        加载配置文件
        
        Returns:
            配置文件内容
        """
        config_file = self.CONFIG_FILES.get(self.ENVIRONMENT, self.CONFIG_FILES['development'])
        config_path = self.CONFIG_DIR / config_file
        
        config_data: Dict[str, Any] = {}
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f) or {}
                print(f"INFO: Loaded configuration from {config_path}")
            except Exception as e:
                print(f"ERROR: Failed to load configuration file {config_path}: {str(e)}")
        else:
            print(f"INFO: Configuration file {config_path} not found, using default configuration")
        
        return config_data
    
    def _get_config_value(self, key: str, default: str) -> str:
        """
        从配置文件或环境变量中获取配置值
        
        Args:
            key: 配置键名
            default: 默认值
            
        Returns:
            配置值
        """
        # 优先从环境变量获取
        if key in os.environ:
            return os.environ[key]
        
        # 从配置文件获取
        if key in self._config_data:
            return str(self._config_data[key])
        
        # 返回默认值
        return default
    
    def _get_bool_config(self, env_key: str, default: str) -> bool:
        """
        获取布尔类型的配置值
        
        Args:
            env_key: 环境变量键名
            default: 默认值
            
        Returns:
            布尔值
        """
        value = self._get_config_value(env_key, default)
        return value.lower() in ('true', '1', 'yes', 'y', 't')
    
    def _get_path_config(self, env_key: str, default: str, is_file: bool = False) -> Path:
        """
        获取路径配置，确保路径安全且有效
        
        Args:
            env_key: 环境变量键名
            default: 默认值
            is_file: 是否为文件路径
            
        Returns:
            绝对路径
        """
        path = os.environ.get(env_key, default)
        
        # 防止路径遍历攻击 - 更强的验证
        path_obj = Path(path)
        
        # 清理路径，移除所有..和.组件
        clean_path = Path("/")
        for part in path_obj.parts:
            if part == "..":
                # 如果是父目录引用，尝试向上移动，但不允许移出根目录
                if len(clean_path.parts) > 1:
                    clean_path = clean_path.parent
            elif part != "." and part != "":
                # 只添加非当前目录和非空的路径组件
                clean_path = clean_path / part
        
        # 如果是相对路径，使用项目根目录作为基础
        if not path_obj.is_absolute():
            # 确保路径不在项目根目录之外
            full_path = self.BASE_DIR / clean_path
        else:
            # 对于绝对路径，确保它在项目根目录内
            full_path = clean_path
        
        # 确保路径在项目根目录内
        try:
            # 计算相对路径，如果抛出异常说明路径不在项目根目录内
            full_path.relative_to(self.BASE_DIR)
        except ValueError:
            # 路径不在项目根目录内，使用默认路径
            print(f"WARNING: Path {full_path} is outside project directory, using default path")
            full_path = self.BASE_DIR / Path(default)
        
        # 转换为绝对路径
        full_path = full_path.absolute()
        
        if is_file:
            # 确保目录存在
            full_path.parent.mkdir(parents=True, exist_ok=True)
            # 确保文件扩展名安全
            allowed_extensions = {'.csv', '.log', '.json', '.pkl', '.txt', '.md'}
            if full_path.suffix and full_path.suffix not in allowed_extensions:
                print(f"WARNING: File extension {full_path.suffix} is not allowed, using default path")
                full_path = self.BASE_DIR / Path(default)
        else:
            # 确保目录存在
            full_path.mkdir(parents=True, exist_ok=True)
        
        return full_path
    
    def _get_int_config(self, env_key: str, default: str, min_value: Optional[int] = None, max_value: Optional[int] = None) -> int:
        """
        获取整数配置，进行范围验证
        
        Args:
            env_key: 环境变量键名
            default: 默认值
            min_value: 最小值（可选）
            max_value: 最大值（可选）
            
        Returns:
            验证后的整数值
        """
        try:
            value = int(self._get_config_value(env_key, default))
            if min_value is not None and value < min_value:
                return min_value
            if max_value is not None and value > max_value:
                return max_value
            return value
        except ValueError:
            return int(default)
    
    def _get_float_config(self, env_key: str, default: str, min_value: Optional[float] = None, max_value: Optional[float] = None) -> float:
        """
        获取浮点数配置，进行范围验证
        
        Args:
            env_key: 环境变量键名
            default: 默认值
            min_value: 最小值（可选）
            max_value: 最大值（可选）
            
        Returns:
            验证后的浮点数值
        """
        try:
            value = float(self._get_config_value(env_key, default))
            if min_value is not None and value < min_value:
                return min_value
            if max_value is not None and value > max_value:
                return max_value
            return value
        except ValueError:
            return float(default)
    
    def _get_validated_config(self, env_key: str, default: str, valid_values: Set[str]) -> str:
        """
        获取配置并验证值是否在允许范围内
        
        Args:
            env_key: 环境变量键名
            default: 默认值
            valid_values: 允许的值集合
            
        Returns:
            验证后的配置值
        """
        value = self._get_config_value(env_key, default)
        return value if value in valid_values else default
    
    def _get_sensitive_config(self, env_key: str, default: str) -> str:
        """
        获取敏感配置，进行特殊处理
        
        Args:
            env_key: 环境变量键名
            default: 默认值
            
        Returns:
            敏感配置值
        """
        value = self._get_config_value(env_key, default)
        # 敏感信息保护：如果值为空，记录警告
        if not value and env_key in {'TUSHARE_TOKEN', 'ENCRYPTION_KEY'}:
            print(f"WARNING: 敏感配置项 {env_key} 未设置")
        # 检查值是否已加密（以enc:开头）
        if value.startswith('enc:'):
            # 解密值
            value = self.decrypt_sensitive_data(value[4:])
        return value
    
    def _validate_sensitive_configs(self) -> None:
        """
        验证敏感配置项
        """
        # 检查Tushare Token格式
        if self.TUSHARE_TOKEN:
            if not re.match(r'^[a-f0-9]{40,100}$', self.TUSHARE_TOKEN):
                print(f"WARNING: TUSHARE_TOKEN format may be invalid. Please check your configuration.")
        else:
            print("WARNING: TUSHARE_TOKEN is not set. Some features may not work properly.")
    
    def encrypt_sensitive_data(self, data: str) -> str:
        """
        加密敏感数据，使用AES-256加密算法
        
        Args:
            data: 需要加密的数据
            
        Returns:
            加密后的数据，格式为enc:密文
        """
        if not data:
            return ""
        
        try:
            from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
            from cryptography.hazmat.backends import default_backend
            import base64
            import os
            
            # 使用环境变量或默认值作为密钥
            key = os.environ.get('ENCRYPTION_KEY', 'default_encryption_key_1234567890123456').encode()
            # 确保密钥长度为32字节（AES-256）
            if len(key) != 32:
                key = key.ljust(32, b'0')[:32]
            
            # 生成随机IV
            iv = os.urandom(16)
            
            # 创建加密器
            cipher = Cipher(algorithms.AES(key), modes.CFB(iv), backend=default_backend())
            encryptor = cipher.encryptor()
            
            # 加密数据
            ciphertext = encryptor.update(data.encode()) + encryptor.finalize()
            
            # 编码为base64字符串
            encrypted = base64.b64encode(iv + ciphertext).decode()
            
            return f"enc:{encrypted}"
        except ImportError:
            # 如果cryptography库不可用，回退到base64编码
            import base64
            return f"enc:{base64.b64encode(data.encode()).decode()}"
        except Exception as e:
            print(f"ERROR: Failed to encrypt sensitive data: {str(e)}")
            # 加密失败时，回退到base64编码
            import base64
            return f"enc:{base64.b64encode(data.encode()).decode()}"
    
    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """
        解密敏感数据，使用AES-256解密算法
        
        Args:
            encrypted_data: 加密的数据
            
        Returns:
            解密后的数据
        """
        if not encrypted_data:
            return ""
        
        try:
            from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
            from cryptography.hazmat.backends import default_backend
            import base64
            import os
            
            # 解码base64字符串
            decoded = base64.b64decode(encrypted_data.encode())
            
            # 提取IV和密文
            iv = decoded[:16]
            ciphertext = decoded[16:]
            
            # 使用环境变量或默认值作为密钥
            key = os.environ.get('ENCRYPTION_KEY', 'default_encryption_key_1234567890123456').encode()
            # 确保密钥长度为32字节（AES-256）
            if len(key) != 32:
                key = key.ljust(32, b'0')[:32]
            
            # 创建解密器
            cipher = Cipher(algorithms.AES(key), modes.CFB(iv), backend=default_backend())
            decryptor = cipher.decryptor()
            
            # 解密数据
            plaintext = decryptor.update(ciphertext) + decryptor.finalize()
            
            return plaintext.decode()
        except ImportError:
            # 如果cryptography库不可用，回退到base64解码
            import base64
            try:
                return base64.b64decode(encrypted_data.encode()).decode()
            except Exception as e:
                print(f"ERROR: Failed to decrypt sensitive data (base64 fallback): {str(e)}")
                return ""
        except Exception as e:
            print(f"ERROR: Failed to decrypt sensitive data (AES): {str(e)}")
            # 解密失败时，尝试回退到base64解码
            import base64
            try:
                return base64.b64decode(encrypted_data.encode()).decode()
            except Exception as fallback_e:
                print(f"ERROR: Failed to decrypt sensitive data (base64 fallback): {str(fallback_e)}")
                return ""
    
    def sanitize_input(self, input_str: str, max_length: int = 100) -> str:
        """
        清理输入，防止注入攻击和跨站脚本攻击
        
        Args:
            input_str: 输入字符串
            max_length: 最大长度限制
            
        Returns:
            清理后的输入
        """
        if not isinstance(input_str, str):
            return input_str
        
        # 移除潜在的恶意字符和HTML标签
        sanitized = re.sub(r'<[^>]*>', '', input_str)  # 移除HTML标签
        sanitized = re.sub(r'[<>"&;\x00-\x1f\x7f]', '', sanitized)  # 移除特殊字符和控制字符
        sanitized = re.sub(r'javascript:', '', sanitized, flags=re.IGNORECASE)  # 移除JavaScript伪协议
        sanitized = re.sub(r'vbscript:', '', sanitized, flags=re.IGNORECASE)  # 移除VBScript伪协议
        
        # 限制长度
        sanitized = sanitized[:max_length]
        
        return sanitized
    
    def _ensure_directories_exist(self) -> None:
        """
        确保必要的目录存在
        """
        directories = [
            self.DATA_DIR,
            self.STATE_DIR,
            self.MODEL_SAVE_DIR,
            self.LOG_FILE.parent
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    def reload_config(self) -> None:
        """
        重新加载配置，支持动态更新
        """
        print(f"INFO: Reloading configuration for {self.ENVIRONMENT} environment")
        self._config_data = self._load_config_file()
        
        # 重新初始化所有配置项
        self.__init__()
    
    def export_config(self, export_path: Union[str, Path]) -> bool:
        """
        导出当前配置到文件
        
        Args:
            export_path: 导出路径
            
        Returns:
            是否导出成功
        """
        try:
            export_path = Path(export_path)
            # 获取非敏感配置字典
            config_dict = self.get_non_sensitive_dict()
            
            # 移除内部属性和路径对象
            config_dict.pop('_config_data', None)
            config_dict.pop('BASE_DIR', None)
            config_dict.pop('CONFIG_DIR', None)
            
            # 将Path对象转换为字符串
            for key, value in list(config_dict.items()):
                if isinstance(value, Path):
                    config_dict[key] = str(value.relative_to(self.BASE_DIR)) if value.is_relative_to(self.BASE_DIR) else str(value)
            
            # 写入配置文件
            with open(export_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
            
            print(f"INFO: Configuration exported to {export_path}")
            return True
        except Exception as e:
            print(f"ERROR: Failed to export configuration: {str(e)}")
            return False
    
    def import_config(self, import_path: Union[str, Path]) -> bool:
        """
        从文件导入配置
        
        Args:
            import_path: 导入路径
            
        Returns:
            是否导入成功
        """
        try:
            import_path = Path(import_path)
            if not import_path.exists():
                print(f"ERROR: Import configuration file {import_path} not found")
                return False
            
            # 加载导入的配置
            with open(import_path, 'r', encoding='utf-8') as f:
                imported_config = yaml.safe_load(f) or {}
            
            # 保存到当前环境的配置文件
            config_file = self.CONFIG_FILES.get(self.ENVIRONMENT, self.CONFIG_FILES['development'])
            config_path = self.CONFIG_DIR / config_file
            
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(imported_config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
            
            print(f"INFO: Configuration imported from {import_path} to {config_path}")
            
            # 重新加载配置
            self.reload_config()
            return True
        except Exception as e:
            print(f"ERROR: Failed to import configuration: {str(e)}")
            return False
    
    def __str__(self) -> str:
        """
        字符串表示，隐藏敏感信息
        """
        config_dict = self.__dict__.copy()
        for key in self._SENSITIVE_KEYS:
            if key in config_dict:
                config_dict[key] = '***REDACTED***'
        return str(config_dict)
    
    def get_non_sensitive_dict(self) -> Dict[str, Any]:
        """
        获取非敏感配置字典
        
        Returns:
            不包含敏感信息的配置字典
        """
        config_dict = self.__dict__.copy()
        for key in self._SENSITIVE_KEYS:
            if key in config_dict:
                config_dict[key] = '***REDACTED***'
        return config_dict
    
    @staticmethod
    def get_instance() -> 'Config':
        """
        单例模式，获取配置实例
        
        Returns:
            Config实例
        """
        if not hasattr(Config, '_instance'):
            Config._instance = Config()
        return Config._instance

# 创建全局配置实例
config = Config.get_instance()

# 确保必要的目录存在
config.DATA_DIR.mkdir(parents=True, exist_ok=True)
config.STATE_DIR.mkdir(parents=True, exist_ok=True)
config.MODEL_SAVE_DIR.mkdir(parents=True, exist_ok=True)
config.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
