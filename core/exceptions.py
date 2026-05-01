"""
统一异常处理中间件
集中处理各模块抛出的错误，避免代码冗余
"""

import traceback
import logging
from typing import Callable, Any, Optional, Type, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ErrorSeverity(Enum):
    """错误严重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """错误分类"""
    DATABASE = "database_error"
    IMAGE_RECOGNITION = "image_recognition_error"
    FILE_SYSTEM = "file_system_error"
    NETWORK = "network_error"
    USER_INPUT = "user_input_error"
    CONFIGURATION = "configuration_error"
    UNKNOWN = "unknown_error"


@dataclass
class ErrorInfo:
    """错误信息封装"""
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    original_exception: Optional[Exception] = None
    timestamp: datetime = None
    module_name: str = ""
    user_message: str = ""
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
        
        if not self.user_message:
            self.user_message = self._get_default_user_message()
    
    def _get_default_user_message(self) -> str:
        """获取默认的用户友好消息"""
        messages = {
            ErrorCategory.DATABASE: "数据操作失败，请重试",
            ErrorCategory.IMAGE_RECOGNITION: "图像识别失败，请检查图片格式",
            ErrorCategory.FILE_SYSTEM: "文件操作失败，请检查权限",
            ErrorCategory.NETWORK: "网络连接失败，请检查网络",
            ErrorCategory.USER_INPUT: "输入数据无效，请检查输入",
            ErrorCategory.CONFIGURATION: "配置错误，请检查设置",
            ErrorCategory.UNKNOWN: "操作失败，请重试"
        }
        return messages.get(self.category, "操作失败，请重试")
    
    def to_log_string(self) -> str:
        """转换为日志字符串"""
        parts = [
            f"[{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}]",
            f"[{self.category.value}]",
            f"[{self.severity.value}]",
            f"Module: {self.module_name}",
            f"Message: {self.message}"
        ]
        
        if self.original_exception:
            parts.append(f"Exception: {type(self.original_exception).__name__}")
        
        return " | ".join(parts)


class FridgeManagerBaseException(Exception):
    """应用程序基异常"""
    
    def __init__(self, 
                 message: str,
                 category: ErrorCategory = ErrorCategory.UNKNOWN,
                 severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                 original_exception: Exception = None):
        super().__init__(message)
        self.error_info = ErrorInfo(
            category=category,
            severity=severity,
            message=message,
            original_exception=original_exception
        )


class DatabaseError(FridgeManagerBaseException):
    """数据库错误"""
    
    def __init__(self, message: str, original_exception: Exception = None):
        super().__init__(
            message=message,
            category=ErrorCategory.DATABASE,
            severity=ErrorSeverity.HIGH,
            original_exception=original_exception
        )


class ImageRecognitionError(FridgeManagerBaseException):
    """图像识别错误"""
    
    def __init__(self, message: str, original_exception: Exception = None):
        super().__init__(
            message=message,
            category=ErrorCategory.IMAGE_RECOGNITION,
            severity=ErrorSeverity.MEDIUM,
            original_exception=original_exception
        )


class ValidationError(FridgeManagerBaseException):
    """数据验证错误"""
    
    def __init__(self, message: str, field_name: str = ""):
        full_message = f"{field_name}: {message}" if field_name else message
        super().__init__(
            message=full_message,
            category=ErrorCategory.USER_INPUT,
            severity=ErrorSeverity.LOW
        )


class ConfigurationError(FridgeManagerBaseException):
    """配置错误"""
    
    def __init__(self, message: str, original_exception: Exception = None):
        super().__init__(
            message=message,
            category=ErrorCategory.CONFIGURATION,
            severity=ErrorSeverity.CRITICAL,
            original_exception=original_exception
        )


class ErrorHandler:
    """
    统一错误处理器
    提供装饰器、上下文管理器和函数包装器
    """
    
    _logger: Optional[logging.Logger] = None
    
    @classmethod
    def _get_logger(cls) -> logging.Logger:
        """获取日志记录器"""
        if cls._logger is None:
            cls._logger = logging.getLogger("FridgeManager")
            cls._logger.setLevel(logging.DEBUG)
            
            # 添加控制台处理器
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.DEBUG)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(formatter)
            cls._logger.addHandler(console_handler)
        
        return cls._logger
    
    @classmethod
    def log_error(cls, error_info: ErrorInfo):
        """记录错误日志"""
        logger = cls._get_logger()
        
        log_levels = {
            ErrorSeverity.LOW: logging.DEBUG,
            ErrorSeverity.MEDIUM: logging.INFO,
            ErrorSeverity.HIGH: logging.WARNING,
            ErrorSeverity.CRITICAL: logging.ERROR
        }
        
        level = log_levels.get(error_info.severity, logging.ERROR)
        logger.log(level, error_info.to_log_string())
        
        # 如果有原始异常，记录详细堆栈
        if error_info.original_exception:
            logger.error("Stack trace:", exc_info=error_info.original_exception)
    
    @classmethod
    def handle_exception(cls, 
                        exception: Exception,
                        module_name: str = "",
                        re_raise: bool = False) -> ErrorInfo:
        """
        处理异常
        
        Args:
            exception: 原始异常
            module_name: 模块名称
            re_raise: 是否重新抛出异常
        
        Returns:
            ErrorInfo: 封装的错误信息
        """
        # 判断异常类型并创建ErrorInfo
        if isinstance(exception, FridgeManagerBaseException):
            error_info = exception.error_info
            error_info.module_name = module_name
        else:
            # 未知异常
            error_info = ErrorInfo(
                category=ErrorCategory.UNKNOWN,
                severity=ErrorSeverity.HIGH,
                message=str(exception),
                original_exception=exception,
                module_name=module_name
            )
        
        # 记录日志
        cls.log_error(error_info)
        
        if re_raise:
            raise exception
        
        return error_info
    
    @classmethod
    def error_handler(cls, 
                      module_name: str = "",
                      default_return: Any = None,
                      show_user_message: bool = True) -> Callable:
        """
        错误处理装饰器
        
        Args:
            module_name: 模块名称
            default_return: 异常时的默认返回值
            show_user_message: 是否显示用户友好消息
        """
        def decorator(func: Callable) -> Callable:
            def wrapper(*args, **kwargs) -> Any:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    error_info = cls.handle_exception(e, module_name)
                    
                    if show_user_message:
                        # 这里可以集成GUI消息框
                        # 暂时只返回默认值
                        pass
                    
                    return default_return
            return wrapper
        return decorator
    
    @classmethod
    def create_error_context(cls, module_name: str = "") -> 'ErrorContext':
        """创建错误处理上下文管理器"""
        return ErrorContext(module_name, cls)


class ErrorContext:
    """
    错误处理上下文管理器
    用于with语句中
    """
    
    def __init__(self, module_name: str, error_handler: ErrorHandler):
        self.module_name = module_name
        self.error_handler = error_handler
        self.error_info: Optional[ErrorInfo] = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_val is not None:
            self.error_info = self.error_handler.handle_exception(
                exc_val, self.module_name
            )
            # 抑制异常，返回True
            return True
        
        return False


# 便捷函数
def handle_error(module_name: str = "") -> ErrorContext:
    """创建错误处理上下文"""
    return ErrorHandler.create_error_context(module_name)


def log_and_raise(exception: Exception, module_name: str = ""):
    """记录日志并重新抛出异常"""
    ErrorHandler.handle_exception(exception, module_name, re_raise=True)
