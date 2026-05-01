"""
抽象接口定义
定义所有服务接口，实现依赖倒置原则

数据类设计原则：
1. 数据类定义在核心层，所有模块共享
2. 数据类是稳定的，不依赖于具体实现
3. 模型类实现接口时使用这些数据类
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Optional, Dict, Any, Tuple

from config import ui_config, messages


# ==================== 枚举定义 ====================

class IngredientStatus(Enum):
    """食材状态枚举"""
    FRESH = "新鲜"
    WARNING = "临期预警"
    CRITICAL = "即将过期"
    EXPIRED = "已过期"
    
    @property
    def color(self) -> str:
        """获取状态对应的颜色"""
        color_map = {
            IngredientStatus.FRESH: ui_config.color.success,
            IngredientStatus.WARNING: ui_config.color.warning,
            IngredientStatus.CRITICAL: ui_config.color.danger,
            IngredientStatus.EXPIRED: ui_config.color.expired,
        }
        return color_map.get(self, ui_config.color.text_secondary)


class UrgencyLevel(Enum):
    """紧急程度"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    
    @property
    def label(self) -> str:
        """获取紧急程度标签"""
        labels = {
            UrgencyLevel.HIGH: messages.ui.urgency_high if hasattr(messages, 'ui') else "🔴 高优先级",
            UrgencyLevel.MEDIUM: messages.ui.urgency_medium if hasattr(messages, 'ui') else "🟡 中优先级",
            UrgencyLevel.LOW: messages.ui.urgency_low if hasattr(messages, 'ui') else "🟢 低优先级",
        }
        return labels.get(self, str(self))


# ==================== 数据类定义 ====================

@dataclass
class Ingredient:
    """
    食材数据类
    
    这是核心数据结构，所有模块共享
    """
    id: Optional[int] = None
    name: str = ""
    category: str = ""
    quantity: float = 1.0
    unit: str = "个"
    purchase_date: str = ""
    expiry_date: str = ""
    storage_location: str = ""
    notes: str = ""
    image_path: str = ""
    
    # 计算属性（非持久化）
    days_remaining: Optional[int] = field(default=None, repr=False)
    status: Optional[IngredientStatus] = field(default=None, repr=False)
    
    def __post_init__(self):
        """初始化后处理"""
        if not self.purchase_date:
            self.purchase_date = datetime.now().strftime('%Y-%m-%d')
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Ingredient':
        """从字典创建食材实例"""
        return cls(
            id=data.get('id'),
            name=data.get('name', ''),
            category=data.get('category', ''),
            quantity=float(data.get('quantity', 1.0)),
            unit=data.get('unit', '个'),
            purchase_date=data.get('purchase_date', ''),
            expiry_date=data.get('expiry_date', ''),
            storage_location=data.get('storage_location', ''),
            notes=data.get('notes', ''),
            image_path=data.get('image_path', '')
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（用于持久化）"""
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'quantity': self.quantity,
            'unit': self.unit,
            'purchase_date': self.purchase_date,
            'expiry_date': self.expiry_date,
            'storage_location': self.storage_location,
            'notes': self.notes,
            'image_path': self.image_path
        }
    
    def validate(self) -> List[str]:
        """
        验证数据有效性
        返回错误列表，如果为空则表示验证通过
        """
        errors = []
        
        if not self.name.strip():
            errors.append(messages.error.name_required if hasattr(messages, 'error') else "食材名称不能为空")
        
        if not self.category:
            errors.append(messages.error.category_required if hasattr(messages, 'error') else "请选择食材分类")
        
        if self.quantity <= 0:
            errors.append(messages.error.invalid_quantity if hasattr(messages, 'error') else "数量必须大于0")
        
        # 验证日期格式
        if self.purchase_date:
            try:
                datetime.strptime(self.purchase_date, '%Y-%m-%d')
            except ValueError:
                errors.append(f"购买日期格式无效")
        
        if self.expiry_date:
            try:
                datetime.strptime(self.expiry_date, '%Y-%m-%d')
            except ValueError:
                errors.append(f"保质期格式无效")
        
        return errors


@dataclass
class RecognitionResult:
    """识别结果数据类"""
    name: str
    category: str
    quantity: float
    unit: str
    shelf_life: int
    confidence: float
    purchase_date: str = ""
    expiry_date: str = ""
    image_path: str = ""
    selected: bool = True


@dataclass
class ExpiryAlert:
    """过期预警数据类"""
    ingredient: Ingredient
    days_remaining: int
    status: IngredientStatus
    
    @property
    def status_color(self) -> str:
        """获取状态颜色"""
        return self.status.color


@dataclass
class Recipe:
    """食谱数据类"""
    id: Optional[int] = None
    name: str = ""
    category: str = ""
    difficulty: str = ""
    cook_time: int = 0
    ingredients: List[Dict[str, str]] = None
    instructions: List[str] = None
    image_url: str = ""
    source_url: str = ""
    
    def __post_init__(self):
        if self.ingredients is None:
            self.ingredients = []
        if self.instructions is None:
            self.instructions = []


@dataclass
class RecipeRecommendation:
    """食谱推荐结果"""
    recipe: Recipe
    available_ingredients: List[Dict[str, str]] = None
    missing_ingredients: List[Dict[str, str]] = None
    match_score: float = 0.0
    
    def __post_init__(self):
        if self.available_ingredients is None:
            self.available_ingredients = []
        if self.missing_ingredients is None:
            self.missing_ingredients = []
    
    @property
    def is_complete(self) -> bool:
        """是否食材齐全"""
        return len(self.missing_ingredients) == 0
    
    @property
    def match_percentage(self) -> str:
        """匹配百分比显示"""
        return f"{self.match_score * 100:.0f}%"


@dataclass
class ConsumptionStats:
    """消耗统计数据"""
    period_days: int = 30
    total_consumptions: int = 0
    total_ingredients_used: float = 0.0
    top_ingredients: List[Dict[str, Any]] = None
    category_breakdown: List[Dict[str, Any]] = None
    daily_usage: List[Dict[str, Any]] = None
    average_daily: float = 0.0
    
    def __post_init__(self):
        if self.top_ingredients is None:
            self.top_ingredients = []
        if self.category_breakdown is None:
            self.category_breakdown = []
        if self.daily_usage is None:
            self.daily_usage = []


@dataclass
class PurchaseSuggestion:
    """采购建议"""
    ingredient_name: str
    category: str
    suggested_quantity: float
    unit: str
    reason: str
    urgency: UrgencyLevel
    
    @property
    def urgency_label(self) -> str:
        """获取紧急程度标签"""
        return self.urgency.label


@dataclass
class WasteAnalysis:
    """浪费分析"""
    period_days: int = 90
    expired_count: int = 0
    critical_count: int = 0
    warning_count: int = 0
    estimated_wasted_value: float = 0.0
    estimated_at_risk_value: float = 0.0
    expired_items: List[Dict[str, Any]] = None
    at_risk_items: List[Dict[str, Any]] = None
    prevention_tips: List[str] = None
    
    def __post_init__(self):
        if self.expired_items is None:
            self.expired_items = []
        if self.at_risk_items is None:
            self.at_risk_items = []
        if self.prevention_tips is None:
            self.prevention_tips = []


@dataclass
class MonthlyReport:
    """月度报告"""
    year: int
    month: int
    summary: Dict[str, Any]
    top_ingredients: List[Dict[str, Any]]
    category_breakdown: List[Dict[str, Any]]
    purchase_suggestions: List[PurchaseSuggestion]
    waste_analysis: WasteAnalysis
    
    def __post_init__(self):
        if self.summary is None:
            self.summary = {}
        if self.top_ingredients is None:
            self.top_ingredients = []
        if self.category_breakdown is None:
            self.category_breakdown = []
        if self.purchase_suggestions is None:
            self.purchase_suggestions = []
    
    @property
    def period_label(self) -> str:
        """获取期间标签"""
        return f"{self.year}年{self.month}月"


# ==================== 接口定义 ====================

class IIngredientService(ABC):
    """
    食材服务接口
    定义食材管理相关的核心操作
    
    实现类：
    - IngredientModel: 默认实现，使用数据库和图像识别
    - MockIngredientService: 测试用模拟实现
    """
    
    @abstractmethod
    def get_all_ingredients(self, 
                           category: str = None,
                           sort_by: str = 'expiry_date',
                           ascending: bool = True) -> List[Ingredient]:
        """
        获取所有食材
        
        Args:
            category: 分类筛选（None表示全部）
            sort_by: 排序字段
            ascending: 是否升序
        
        Returns:
            食材列表
        """
        pass
    
    @abstractmethod
    def get_ingredient_by_id(self, ingredient_id: int) -> Optional[Ingredient]:
        """
        根据ID获取食材
        
        Args:
            ingredient_id: 食材ID
        
        Returns:
            食材对象，不存在则返回None
        """
        pass
    
    @abstractmethod
    def add_ingredient(self, ingredient: Ingredient) -> int:
        """
        添加食材
        
        Args:
            ingredient: 食材对象
        
        Returns:
            新食材的ID
        """
        pass
    
    @abstractmethod
    def update_ingredient(self, ingredient: Ingredient) -> bool:
        """
        更新食材
        
        Args:
            ingredient: 食材对象（必须包含ID）
        
        Returns:
            是否成功
        """
        pass
    
    @abstractmethod
    def delete_ingredient(self, ingredient_id: int) -> bool:
        """
        删除食材
        
        Args:
            ingredient_id: 食材ID
        
        Returns:
            是否成功
        """
        pass
    
    @abstractmethod
    def mark_as_used(self, ingredient_id: int, quantity: float) -> bool:
        """
        标记食材为已使用
        
        Args:
            ingredient_id: 食材ID
            quantity: 使用数量
        
        Returns:
            是否成功
        """
        pass
    
    @abstractmethod
    def get_expiry_alerts(self, include_expired: bool = True) -> List[ExpiryAlert]:
        """
        获取过期预警列表
        
        Args:
            include_expired: 是否包含已过期的
        
        Returns:
            预警列表
        """
        pass
    
    @abstractmethod
    def calculate_suggested_expiry(self, category: str, purchase_date: str = None) -> str:
        """
        根据分类计算建议的保质期
        
        Args:
            category: 食材分类
            purchase_date: 购买日期（默认今天）
        
        Returns:
            保质期截止日期字符串（YYYY-MM-DD）
        """
        pass
    
    @abstractmethod
    def get_all_categories(self) -> List[str]:
        """
        获取所有分类
        
        Returns:
            分类列表
        """
        pass
    
    @abstractmethod
    def recognize_from_camera(self) -> Tuple[List[RecognitionResult], str]:
        """
        从摄像头识别食材
        
        Returns:
            (识别结果列表, 消息)
        """
        pass
    
    @abstractmethod
    def recognize_from_image(self, image_path: str) -> List[RecognitionResult]:
        """
        从图片文件识别食材
        
        Args:
            image_path: 图片路径
        
        Returns:
            识别结果列表
        """
        pass
    
    @abstractmethod
    def add_recognition_results(self, results: List[RecognitionResult]) -> int:
        """
        批量添加识别结果
        
        Args:
            results: 识别结果列表
        
        Returns:
            成功添加的数量
        """
        pass


class IRecipeService(ABC):
    """
    食谱服务接口
    定义食谱推荐相关的核心操作
    
    实现类：
    - RecipeModel: 默认实现
    - MockRecipeService: 测试用模拟实现
    """
    
    @abstractmethod
    def get_recommendations(self, max_results: int = 10) -> List[RecipeRecommendation]:
        """
        获取食谱推荐
        
        Args:
            max_results: 最大返回数量
        
        Returns:
            推荐列表
        """
        pass
    
    @abstractmethod
    def get_recipe_by_id(self, recipe_id: int) -> Optional[Recipe]:
        """
        根据ID获取食谱
        
        Args:
            recipe_id: 食谱ID
        
        Returns:
            食谱对象，不存在则返回None
        """
        pass
    
    @abstractmethod
    def search_recipes(self, keyword: str) -> List[Recipe]:
        """
        搜索食谱
        
        Args:
            keyword: 搜索关键词
        
        Returns:
            匹配的食谱列表
        """
        pass


class IAnalyticsService(ABC):
    """
    分析服务接口
    定义数据分析相关的核心操作
    
    实现类：
    - AnalyticsModel: 默认实现
    - MockAnalyticsService: 测试用模拟实现
    """
    
    @abstractmethod
    def get_consumption_stats(self, days: int = 30) -> ConsumptionStats:
        """
        获取消耗统计
        
        Args:
            days: 统计天数
        
        Returns:
            统计数据
        """
        pass
    
    @abstractmethod
    def get_purchase_suggestions(self) -> List[PurchaseSuggestion]:
        """
        获取采购建议
        
        Returns:
            建议列表
        """
        pass
    
    @abstractmethod
    def get_waste_analysis(self, days: int = 90) -> WasteAnalysis:
        """
        获取浪费分析
        
        Args:
            days: 统计天数
        
        Returns:
            分析结果
        """
        pass
    
    @abstractmethod
    def generate_monthly_report(self, year: int = None, month: int = None) -> MonthlyReport:
        """
        生成月度报告
        
        Args:
            year: 年份（默认当前年）
            month: 月份（默认当前月）
        
        Returns:
            月度报告
        """
        pass
    
    @abstractmethod
    def export_report_text(self, report: MonthlyReport) -> str:
        """
        导出报告为文本
        
        Args:
            report: 月度报告
        
        Returns:
            格式化的文本
        """
        pass
