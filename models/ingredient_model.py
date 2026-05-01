"""
食材模型
封装食材相关的业务逻辑，不依赖GUI
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Callable, Tuple
from enum import Enum

from core.di_container import inject_dependencies
from core.exceptions import (
    ErrorHandler, DatabaseError, ValidationError, 
    ErrorCategory, ErrorSeverity, handle_error
)
from config import Config, ui_config, messages


class IngredientStatus(Enum):
    """食材状态枚举"""
    FRESH = "新鲜"
    WARNING = "临期预警"
    CRITICAL = "即将过期"
    EXPIRED = "已过期"


@dataclass
class Ingredient:
    """食材数据类"""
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
    
    # 计算属性
    days_remaining: Optional[int] = field(default=None, repr=False)
    status: Optional[IngredientStatus] = field(default=None, repr=False)
    
    def __post_init__(self):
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
        """转换为字典"""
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
            errors.append(messages.error.name_required)
        
        if not self.category:
            errors.append(messages.error.category_required)
        
        if self.quantity <= 0:
            errors.append(messages.error.invalid_quantity)
        
        # 验证日期格式
        if self.purchase_date:
            try:
                datetime.strptime(self.purchase_date, '%Y-%m-%d')
            except ValueError:
                errors.append(messages.error.invalid_date_format.format(field="购买日期"))
        
        if self.expiry_date:
            try:
                datetime.strptime(self.expiry_date, '%Y-%m-%d')
            except ValueError:
                errors.append(messages.error.invalid_date_format.format(field="保质期截止"))
        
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
        color_map = {
            IngredientStatus.FRESH: ui_config.color.success,
            IngredientStatus.WARNING: ui_config.color.warning,
            IngredientStatus.CRITICAL: ui_config.color.danger,
            IngredientStatus.EXPIRED: ui_config.color.expired,
        }
        return color_map.get(self.status, ui_config.color.text_secondary)


class IngredientModel:
    """
    食材模型
    封装食材相关的业务逻辑
    通过依赖注入接收数据库和识别器
    """
    
    def __init__(self, db_manager=None, food_recognizer=None, expiry_manager=None):
        """
        构造函数
        支持依赖注入
        """
        self._db = db_manager
        self._recognizer = food_recognizer
        self._expiry_manager = expiry_manager
        
        # 错误处理器
        self._error_handler = ErrorHandler()
        self._module_name = "IngredientModel"
    
    @property
    def db(self):
        """延迟初始化数据库管理器"""
        if self._db is None:
            from database.db_manager import DatabaseManager
            self._db = DatabaseManager()
        return self._db
    
    @property
    def recognizer(self):
        """延迟初始化识别器"""
        if self._recognizer is None:
            from image_recognition.food_recognizer import FoodRecognizer
            self._recognizer = FoodRecognizer()
        return self._recognizer
    
    @property
    def expiry_manager(self):
        """延迟初始化过期管理器"""
        if self._expiry_manager is None:
            from utils.expiry_manager import ExpiryManager
            self._expiry_manager = ExpiryManager()
        return self._expiry_manager
    
    # ==================== 库存管理方法 ====================
    
    def get_all_ingredients(self, 
                           category: str = None,
                           sort_by: str = 'expiry_date',
                           ascending: bool = True) -> List[Ingredient]:
        """
        获取所有食材
        """
        with handle_error(self._module_name) as ctx:
            # 转换排序字段名
            sort_map = {
                messages.ui.sort_by_name: 'name',
                messages.ui.sort_by_category: 'category',
                messages.ui.sort_by_quantity: 'quantity',
                messages.ui.sort_by_purchase_date: 'purchase_date',
                messages.ui.sort_by_expiry: 'expiry_date',
            }
            actual_sort = sort_map.get(sort_by, sort_by)
            
            # 处理"全部"分类
            actual_category = None if category == messages.ui.label_all else category
            
            data_list = self.db.get_all_ingredients(
                category=actual_category,
                sort_by=actual_sort,
                ascending=ascending
            )
            
            ingredients = [Ingredient.from_dict(data) for data in data_list]
            
            # 计算状态
            for ing in ingredients:
                self._calculate_status(ing)
            
            return ingredients
        
        return []
    
    def get_ingredient_by_id(self, ingredient_id: int) -> Optional[Ingredient]:
        """
        根据ID获取食材
        """
        with handle_error(self._module_name) as ctx:
            data = self.db.get_ingredient(ingredient_id)
            if data:
                ing = Ingredient.from_dict(data)
                self._calculate_status(ing)
                return ing
            return None
        
        return None
    
    def add_ingredient(self, ingredient: Ingredient) -> int:
        """
        添加食材
        返回新食材的ID
        """
        # 验证数据
        errors = ingredient.validate()
        if errors:
            raise ValidationError("\n".join(errors))
        
        with handle_error(self._module_name) as ctx:
            return self.db.add_ingredient(**ingredient.to_dict())
        
        return -1
    
    def update_ingredient(self, ingredient: Ingredient) -> bool:
        """
        更新食材
        """
        if ingredient.id is None:
            raise ValidationError("食材ID不能为空")
        
        # 验证数据
        errors = ingredient.validate()
        if errors:
            raise ValidationError("\n".join(errors))
        
        with handle_error(self._module_name) as ctx:
            return self.db.update_ingredient(ingredient.id, **ingredient.to_dict())
        
        return False
    
    def delete_ingredient(self, ingredient_id: int) -> bool:
        """
        删除食材
        """
        with handle_error(self._module_name) as ctx:
            return self.db.delete_ingredient(ingredient_id)
        
        return False
    
    def mark_as_used(self, ingredient_id: int, quantity: float) -> bool:
        """
        标记食材为已使用
        """
        with handle_error(self._module_name) as ctx:
            self.db.add_consumption(
                ingredient_id=ingredient_id,
                quantity_used=quantity
            )
            return True
        
        return False
    
    # ==================== 过期管理方法 ====================
    
    def _calculate_status(self, ingredient: Ingredient):
        """
        计算食材的过期状态
        """
        if not ingredient.expiry_date:
            ingredient.days_remaining = None
            ingredient.status = None
            return
        
        try:
            today = datetime.now().date()
            expiry = datetime.strptime(ingredient.expiry_date, '%Y-%m-%d').date()
            
            days_remaining = (expiry - today).days
            ingredient.days_remaining = days_remaining
            
            if days_remaining < 0:
                ingredient.status = IngredientStatus.EXPIRED
            elif days_remaining < ui_config.expiry_warning.critical_days:
                ingredient.status = IngredientStatus.CRITICAL
            elif days_remaining < ui_config.expiry_warning.warning_days:
                ingredient.status = IngredientStatus.WARNING
            else:
                ingredient.status = IngredientStatus.FRESH
        
        except (ValueError, TypeError):
            ingredient.days_remaining = None
            ingredient.status = None
    
    def get_expiry_alerts(self, include_expired: bool = True) -> List[ExpiryAlert]:
        """
        获取过期预警列表
        """
        ingredients = self.get_all_ingredients(sort_by='expiry_date')
        
        alerts = []
        for ing in ingredients:
            if ing.status is None:
                continue
            
            if include_expired:
                if ing.status in [IngredientStatus.WARNING, IngredientStatus.CRITICAL, IngredientStatus.EXPIRED]:
                    alerts.append(ExpiryAlert(ing, ing.days_remaining, ing.status))
            else:
                if ing.status in [IngredientStatus.WARNING, IngredientStatus.CRITICAL]:
                    alerts.append(ExpiryAlert(ing, ing.days_remaining, ing.status))
        
        # 按优先级排序
        priority = {
            IngredientStatus.EXPIRED: 0,
            IngredientStatus.CRITICAL: 1,
            IngredientStatus.WARNING: 2,
        }
        alerts.sort(key=lambda x: priority.get(x.status, 999))
        
        return alerts
    
    def get_alert_summary(self) -> Dict[str, Any]:
        """
        获取预警摘要
        """
        alerts = self.get_expiry_alerts(include_expired=True)
        
        summary = {
            'total': len(alerts),
            IngredientStatus.EXPIRED.value: 0,
            IngredientStatus.CRITICAL.value: 0,
            IngredientStatus.WARNING.value: 0,
        }
        
        for alert in alerts:
            summary[alert.status.value] = summary.get(alert.status.value, 0) + 1
        
        return summary
    
    def calculate_suggested_expiry(self, category: str, purchase_date: str = None) -> str:
        """
        根据分类计算建议的保质期
        """
        if purchase_date is None:
            purchase_date = datetime.now().strftime('%Y-%m-%d')
        
        shelf_life = Config.get_default_shelf_life(category)
        
        try:
            purchase_dt = datetime.strptime(purchase_date, '%Y-%m-%d')
            expiry_dt = purchase_dt + timedelta(days=shelf_life)
            return expiry_dt.strftime('%Y-%m-%d')
        except ValueError:
            # 如果日期格式错误，返回从今天开始的计算
            today = datetime.now()
            expiry_dt = today + timedelta(days=shelf_life)
            return expiry_dt.strftime('%Y-%m-%d')
    
    # ==================== 图像识别方法 ====================
    
    def recognize_from_camera(self) -> Tuple[List[RecognitionResult], str]:
        """
        从摄像头识别食材
        返回 (识别结果列表, 消息)
        """
        with handle_error(self._module_name) as ctx:
            results, message = self.recognizer.recognize_from_camera()
            
            if results is None:
                return [], message
            
            recognition_results = [
                RecognitionResult(
                    name=r['name'],
                    category=r['category'],
                    quantity=r['quantity'],
                    unit=r['unit'],
                    shelf_life=r['shelf_life'],
                    confidence=r['confidence'],
                    purchase_date=r.get('purchase_date', ''),
                    expiry_date=r.get('expiry_date', ''),
                    image_path=r.get('image_path', '')
                )
                for r in results
            ]
            
            return recognition_results, message
        
        return [], "识别过程中发生错误"
    
    def recognize_from_image(self, image_path: str) -> List[RecognitionResult]:
        """
        从图片文件识别食材
        """
        with handle_error(self._module_name) as ctx:
            results = self.recognizer.recognize(image_path)
            
            return [
                RecognitionResult(
                    name=r['name'],
                    category=r['category'],
                    quantity=r['quantity'],
                    unit=r['unit'],
                    shelf_life=r['shelf_life'],
                    confidence=r['confidence'],
                    purchase_date=r.get('purchase_date', ''),
                    expiry_date=r.get('expiry_date', ''),
                    image_path=r.get('image_path', image_path)
                )
                for r in results
            ]
        
        return []
    
    def add_recognition_results(self, results: List[RecognitionResult]) -> int:
        """
        批量添加识别结果
        返回成功添加的数量
        """
        count = 0
        for result in results:
            if not result.selected:
                continue
            
            try:
                ingredient = Ingredient(
                    name=result.name,
                    category=result.category,
                    quantity=result.quantity,
                    unit=result.unit,
                    purchase_date=result.purchase_date,
                    expiry_date=result.expiry_date,
                    image_path=result.image_path
                )
                
                if self.add_ingredient(ingredient) > 0:
                    count += 1
            except Exception:
                continue
        
        return count
    
    # ==================== 配置数据方法 ====================
    
    def get_all_categories(self) -> List[str]:
        """获取所有分类"""
        return Config.get_all_categories()
    
    def get_available_foods(self) -> List[Dict[str, str]]:
        """获取所有可识别的食材"""
        return self.recognizer.get_available_foods()
