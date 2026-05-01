"""
组装层 (Composition Root)

这是应用中唯一知道具体实现类的位置。
负责创建和组装所有依赖关系。

设计原则：
1. 这是唯一导入具体实现类的模块
2. 其他模块只依赖于抽象接口
3. 所有依赖在这里创建，然后注入到需要的地方

依赖关系图：
MainController
    ├── IIngredientService (IngredientModel)
    │       ├── DatabaseManager
    │       ├── FoodRecognizer
    │       └── ExpiryManager
    ├── IRecipeService (RecipeModel)
    │       ├── RecipeRecommender
    │       └── IIngredientService (共享)
    └── IAnalyticsService (AnalyticsModel)
            ├── ConsumptionAnalyzer
            └── IIngredientService (共享)
"""

from typing import Optional

# 核心接口和数据类
from core import (
    IIngredientService, IRecipeService, IAnalyticsService
)

# 具体实现类（只有组装层知道具体实现）
from database.db_manager import DatabaseManager
from image_recognition.food_recognizer import FoodRecognizer
from utils.expiry_manager import ExpiryManager
from recipe.recipe_recommender import RecipeRecommender
from analytics.consumption_analyzer import ConsumptionAnalyzer

from models.ingredient_model import IngredientModel
from models.recipe_model import RecipeModel
from models.analytics_model import AnalyticsModel

from config import Config


class CompositionRoot:
    """
    组装根类
    
    负责创建和管理所有对象的生命周期。
    这是应用中唯一知道具体实现类的位置。
    """
    
    def __init__(self):
        # 单例缓存
        self._db_manager: Optional[DatabaseManager] = None
        self._food_recognizer: Optional[FoodRecognizer] = None
        self._expiry_manager: Optional[ExpiryManager] = None
        self._recipe_recommender: Optional[RecipeRecommender] = None
        self._consumption_analyzer: Optional[ConsumptionAnalyzer] = None
        
        self._ingredient_service: Optional[IIngredientService] = None
        self._recipe_service: Optional[IRecipeService] = None
        self._analytics_service: Optional[IAnalyticsService] = None
    
    # ==================== 底层依赖创建（单例） ====================
    
    def get_db_manager(self) -> DatabaseManager:
        """获取数据库管理器（单例）"""
        if self._db_manager is None:
            self._db_manager = DatabaseManager()
        return self._db_manager
    
    def get_food_recognizer(self) -> FoodRecognizer:
        """获取图像识别器（单例）"""
        if self._food_recognizer is None:
            self._food_recognizer = FoodRecognizer()
        return self._food_recognizer
    
    def get_expiry_manager(self) -> ExpiryManager:
        """获取过期管理器（单例）"""
        if self._expiry_manager is None:
            self._expiry_manager = ExpiryManager()
        return self._expiry_manager
    
    def get_recipe_recommender(self) -> RecipeRecommender:
        """获取食谱推荐器（单例）"""
        if self._recipe_recommender is None:
            self._recipe_recommender = RecipeRecommender()
        return self._recipe_recommender
    
    def get_consumption_analyzer(self) -> ConsumptionAnalyzer:
        """获取消耗分析器（单例）"""
        if self._consumption_analyzer is None:
            self._consumption_analyzer = ConsumptionAnalyzer()
        return self._consumption_analyzer
    
    # ==================== 服务层创建（单例，共享依赖） ====================
    
    def get_ingredient_service(self) -> IIngredientService:
        """
        获取食材服务（单例）
        
        这是 IIngredientService 接口的具体实现。
        所有需要食材服务的地方都应该使用这个方法。
        """
        if self._ingredient_service is None:
            self._ingredient_service = IngredientModel(
                db_manager=self.get_db_manager(),
                food_recognizer=self.get_food_recognizer(),
                expiry_manager=self.get_expiry_manager()
            )
        return self._ingredient_service
    
    def get_recipe_service(self) -> IRecipeService:
        """
        获取食谱服务（单例）
        
        注意：食谱服务依赖于食材服务，
        这里传入的是同一个 IIngredientService 实例（共享）。
        """
        if self._recipe_service is None:
            self._recipe_service = RecipeModel(
                recipe_recommender=self.get_recipe_recommender(),
                ingredient_service=self.get_ingredient_service()  # 共享实例
            )
        return self._recipe_service
    
    def get_analytics_service(self) -> IAnalyticsService:
        """
        获取分析服务（单例）
        
        注意：分析服务依赖于食材服务，
        这里传入的是同一个 IIngredientService 实例（共享）。
        """
        if self._analytics_service is None:
            self._analytics_service = AnalyticsModel(
                consumption_analyzer=self.get_consumption_analyzer(),
                ingredient_service=self.get_ingredient_service()  # 共享实例
            )
        return self._analytics_service
    
    # ==================== 工厂方法（每次调用创建新实例） ====================
    
    def create_ingredient_service(self) -> IIngredientService:
        """
        创建新的食材服务实例（工厂方法）
        
        每次调用都会创建一个新实例。
        适合需要隔离上下文的场景（如测试）。
        """
        return IngredientModel(
            db_manager=self.get_db_manager(),
            food_recognizer=self.get_food_recognizer(),
            expiry_manager=self.get_expiry_manager()
        )
    
    def create_recipe_service(self, ingredient_service: IIngredientService = None) -> IRecipeService:
        """
        创建新的食谱服务实例（工厂方法）
        
        Args:
            ingredient_service: 可选的食材服务实例，如果不提供则使用共享实例
        """
        return RecipeModel(
            recipe_recommender=self.get_recipe_recommender(),
            ingredient_service=ingredient_service or self.get_ingredient_service()
        )
    
    def create_analytics_service(self, ingredient_service: IIngredientService = None) -> IAnalyticsService:
        """
        创建新的分析服务实例（工厂方法）
        
        Args:
            ingredient_service: 可选的食材服务实例，如果不提供则使用共享实例
        """
        return AnalyticsModel(
            consumption_analyzer=self.get_consumption_analyzer(),
            ingredient_service=ingredient_service or self.get_ingredient_service()
        )
    
    # ==================== 应用初始化 ====================
    
    def initialize_application(self):
        """
        初始化整个应用
        
        在应用启动时调用，确保所有依赖都正确初始化。
        """
        # 初始化配置
        Config.initialize()
        
        # 预先创建所有单例依赖（可选，用于预热）
        # 这样可以在应用启动时完成所有初始化，而不是延迟到第一次使用
        _ = self.get_ingredient_service()
        _ = self.get_recipe_service()
        _ = self.get_analytics_service()


# 全局组装根实例（方便使用）
_composition_root: Optional[CompositionRoot] = None


def get_composition_root() -> CompositionRoot:
    """
    获取全局组装根实例
    
    这是获取组装根的推荐方式，确保整个应用使用同一个组装根。
    """
    global _composition_root
    if _composition_root is None:
        _composition_root = CompositionRoot()
    return _composition_root


# ==================== 便捷函数 ====================

def get_ingredient_service() -> IIngredientService:
    """便捷函数：获取食材服务"""
    return get_composition_root().get_ingredient_service()


def get_recipe_service() -> IRecipeService:
    """便捷函数：获取食谱服务"""
    return get_composition_root().get_recipe_service()


def get_analytics_service() -> IAnalyticsService:
    """便捷函数：获取分析服务"""
    return get_composition_root().get_analytics_service()


def initialize_app():
    """便捷函数：初始化应用"""
    get_composition_root().initialize_application()
