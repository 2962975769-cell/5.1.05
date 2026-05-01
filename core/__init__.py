# 核心模块 - 包含依赖注入、异常处理等基础组件
from .interfaces import (
    # 数据类
    Ingredient, IngredientStatus, RecognitionResult, ExpiryAlert,
    Recipe, RecipeRecommendation,
    ConsumptionStats, PurchaseSuggestion, UrgencyLevel, WasteAnalysis, MonthlyReport,
    # 接口
    IIngredientService, IRecipeService, IAnalyticsService
)
from .di_container import DIContainer, container, ServiceLifetime, inject_dependencies
from .exceptions import (
    ErrorHandler, ErrorCategory, ErrorSeverity, ErrorInfo,
    FridgeManagerBaseException, DatabaseError, ImageRecognitionError,
    ValidationError, ConfigurationError,
    handle_error, log_and_raise
)

__all__ = [
    # 数据类
    'Ingredient', 'IngredientStatus', 'RecognitionResult', 'ExpiryAlert',
    'Recipe', 'RecipeRecommendation',
    'ConsumptionStats', 'PurchaseSuggestion', 'UrgencyLevel', 'WasteAnalysis', 'MonthlyReport',
    # 接口
    'IIngredientService', 'IRecipeService', 'IAnalyticsService',
    # DI容器
    'DIContainer', 'container', 'ServiceLifetime', 'inject_dependencies',
    # 异常处理
    'ErrorHandler', 'ErrorCategory', 'ErrorSeverity', 'ErrorInfo',
    'FridgeManagerBaseException', 'DatabaseError', 'ImageRecognitionError',
    'ValidationError', 'ConfigurationError',
    'handle_error', 'log_and_raise'
]
