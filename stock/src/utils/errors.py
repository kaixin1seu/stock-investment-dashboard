"""
统一错误码体系
"""

class ErrorCode:
    """
    错误码定义类
    """
    # 通用错误码
    SUCCESS = 0  # 成功
    UNKNOWN_ERROR = 1  # 未知错误
    PARAMETER_ERROR = 2  # 参数错误
    PERMISSION_ERROR = 3  # 权限错误
    RESOURCE_NOT_FOUND = 4  # 资源不存在
    
    # 数据获取相关错误码
    DATA_ACQUISITION_FAILED = 100  # 数据获取失败
    API_CALL_FAILED = 101  # API调用失败
    NETWORK_ERROR = 102  # 网络错误
    RATE_LIMIT_EXCEEDED = 103  # 超过API调用限制
    INVALID_API_KEY = 104  # 无效的API密钥
    DATA_NOT_AVAILABLE = 105  # 数据不可用
    
    # 数据处理相关错误码
    DATA_PROCESSING_FAILED = 200  # 数据处理失败
    DATA_FORMAT_ERROR = 201  # 数据格式错误
    MISSING_REQUIRED_FIELDS = 202  # 缺少必要字段
    INVALID_DATA_VALUE = 203  # 无效的数据值
    DATA_CLEANING_FAILED = 204  # 数据清洗失败
    TECHNICAL_INDICATOR_CALC_FAILED = 205  # 技术指标计算失败
    
    # 模型相关错误码
    MODEL_TRAINING_FAILED = 300  # 模型训练失败
    MODEL_PREDICTION_FAILED = 301  # 模型预测失败
    INVALID_MODEL_TYPE = 302  # 无效的模型类型
    MODEL_SAVE_FAILED = 303  # 模型保存失败
    MODEL_LOAD_FAILED = 304  # 模型加载失败
    FEATURE_SELECTION_FAILED = 305  # 特征选择失败
    
    # 可视化相关错误码
    VISUALIZATION_FAILED = 400  # 可视化失败
    PLOT_CREATION_FAILED = 401  # 图表创建失败
    DATA_VISUALIZATION_ERROR = 402  # 数据可视化错误
    
    # 文件操作相关错误码
    FILE_READ_FAILED = 500  # 文件读取失败
    FILE_WRITE_FAILED = 501  # 文件写入失败
    FILE_NOT_FOUND = 502  # 文件不存在
    INVALID_FILE_FORMAT = 503  # 无效的文件格式
    FILE_PERMISSION_ERROR = 504  # 文件权限错误
    
    # 配置相关错误码
    CONFIG_ERROR = 600  # 配置错误
    MISSING_CONFIG = 601  # 缺少配置
    INVALID_CONFIG_VALUE = 602  # 无效的配置值
    
    # 任务管理相关错误码
    TASK_FAILED = 700  # 任务失败
    TASK_CANCELLED = 701  # 任务被取消
    TASK_TIMEOUT = 702  # 任务超时
    TASK_DUPLICATED = 703  # 任务重复
    TASK_NOT_FOUND = 704  # 任务不存在
    
    # 安全相关错误码
    SECURITY_ERROR = 800  # 安全错误
    INVALID_INPUT = 801  # 无效输入
    INJECTION_ATTEMPT = 802  # 注入攻击尝试
    XSS_ATTEMPT = 803  # XSS攻击尝试
    UNAUTHORIZED_ACCESS = 804  # 未授权访问


class StockQuantException(Exception):
    """
    股票量化系统异常基类
    """
    def __init__(self, error_code, message, details=None):
        """
        初始化异常
        
        参数：
        error_code: 错误码
        message: 错误消息
        details: 错误详情
        """
        self.error_code = error_code
        self.message = message
        self.details = details
        super().__init__(f"[{error_code}] {message}")
    
    def to_dict(self):
        """
        将异常转换为字典格式
        
        返回：
        包含错误信息的字典
        """
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details
        }


class DataAcquisitionException(StockQuantException):
    """
    数据获取异常
    """
    def __init__(self, error_code, message, details=None):
        super().__init__(error_code, message, details)


class DataProcessingException(StockQuantException):
    """
    数据处理异常
    """
    def __init__(self, error_code, message, details=None):
        super().__init__(error_code, message, details)


class ModelException(StockQuantException):
    """
    模型异常
    """
    def __init__(self, error_code, message, details=None):
        super().__init__(error_code, message, details)


class VisualizationException(StockQuantException):
    """
    可视化异常
    """
    def __init__(self, error_code, message, details=None):
        super().__init__(error_code, message, details)


class FileException(StockQuantException):
    """
    文件操作异常
    """
    def __init__(self, error_code, message, details=None):
        super().__init__(error_code, message, details)


class ConfigException(StockQuantException):
    """
    配置异常
    """
    def __init__(self, error_code, message, details=None):
        super().__init__(error_code, message, details)


class TaskException(StockQuantException):
    """
    任务管理异常
    """
    def __init__(self, error_code, message, details=None):
        super().__init__(error_code, message, details)


class SecurityException(StockQuantException):
    """
    安全异常
    """
    def __init__(self, error_code, message, details=None):
        super().__init__(error_code, message, details)


# 错误码到错误消息的映射
ERROR_MESSAGES = {
    # 通用错误码
    ErrorCode.SUCCESS: "操作成功",
    ErrorCode.UNKNOWN_ERROR: "未知错误",
    ErrorCode.PARAMETER_ERROR: "参数错误",
    ErrorCode.PERMISSION_ERROR: "权限错误",
    ErrorCode.RESOURCE_NOT_FOUND: "资源不存在",
    
    # 数据获取相关错误码
    ErrorCode.DATA_ACQUISITION_FAILED: "数据获取失败",
    ErrorCode.API_CALL_FAILED: "API调用失败",
    ErrorCode.NETWORK_ERROR: "网络错误",
    ErrorCode.RATE_LIMIT_EXCEEDED: "超过API调用限制",
    ErrorCode.INVALID_API_KEY: "无效的API密钥",
    ErrorCode.DATA_NOT_AVAILABLE: "数据不可用",
    
    # 数据处理相关错误码
    ErrorCode.DATA_PROCESSING_FAILED: "数据处理失败",
    ErrorCode.DATA_FORMAT_ERROR: "数据格式错误",
    ErrorCode.MISSING_REQUIRED_FIELDS: "缺少必要字段",
    ErrorCode.INVALID_DATA_VALUE: "无效的数据值",
    ErrorCode.DATA_CLEANING_FAILED: "数据清洗失败",
    ErrorCode.TECHNICAL_INDICATOR_CALC_FAILED: "技术指标计算失败",
    
    # 模型相关错误码
    ErrorCode.MODEL_TRAINING_FAILED: "模型训练失败",
    ErrorCode.MODEL_PREDICTION_FAILED: "模型预测失败",
    ErrorCode.INVALID_MODEL_TYPE: "无效的模型类型",
    ErrorCode.MODEL_SAVE_FAILED: "模型保存失败",
    ErrorCode.MODEL_LOAD_FAILED: "模型加载失败",
    ErrorCode.FEATURE_SELECTION_FAILED: "特征选择失败",
    
    # 可视化相关错误码
    ErrorCode.VISUALIZATION_FAILED: "可视化失败",
    ErrorCode.PLOT_CREATION_FAILED: "图表创建失败",
    ErrorCode.DATA_VISUALIZATION_ERROR: "数据可视化错误",
    
    # 文件操作相关错误码
    ErrorCode.FILE_READ_FAILED: "文件读取失败",
    ErrorCode.FILE_WRITE_FAILED: "文件写入失败",
    ErrorCode.FILE_NOT_FOUND: "文件不存在",
    ErrorCode.INVALID_FILE_FORMAT: "无效的文件格式",
    ErrorCode.FILE_PERMISSION_ERROR: "文件权限错误",
    
    # 配置相关错误码
    ErrorCode.CONFIG_ERROR: "配置错误",
    ErrorCode.MISSING_CONFIG: "缺少配置",
    ErrorCode.INVALID_CONFIG_VALUE: "无效的配置值",
    
    # 任务管理相关错误码
    ErrorCode.TASK_FAILED: "任务失败",
    ErrorCode.TASK_CANCELLED: "任务被取消",
    ErrorCode.TASK_TIMEOUT: "任务超时",
    ErrorCode.TASK_DUPLICATED: "任务重复",
    ErrorCode.TASK_NOT_FOUND: "任务不存在",
    
    # 安全相关错误码
    ErrorCode.SECURITY_ERROR: "安全错误",
    ErrorCode.INVALID_INPUT: "无效输入",
    ErrorCode.INJECTION_ATTEMPT: "注入攻击尝试",
    ErrorCode.XSS_ATTEMPT: "XSS攻击尝试",
    ErrorCode.UNAUTHORIZED_ACCESS: "未授权访问"
}


def get_error_message(error_code):
    """
    根据错误码获取错误消息
    
    参数：
    error_code: 错误码
    
    返回：
    错误消息
    """
    return ERROR_MESSAGES.get(error_code, "未知错误")
