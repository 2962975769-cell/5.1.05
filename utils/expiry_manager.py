from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
from config import Config
from database.db_manager import DatabaseManager

class ExpiryStatus(Enum):
    FRESH = "新鲜"
    WARNING = "临期预警"
    CRITICAL = "即将过期"
    EXPIRED = "已过期"

@dataclass
class ExpiryAlert:
    ingredient_id: int
    name: str
    category: str
    quantity: float
    unit: str
    purchase_date: str
    expiry_date: str
    days_remaining: int
    status: ExpiryStatus
    notes: str = ""

class ExpiryManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.db = DatabaseManager()
    
    def check_expiry_status(self, ingredient: Dict[str, Any]) -> ExpiryAlert:
        """检查单个食材的过期状态"""
        today = datetime.now().date()
        expiry_date = datetime.strptime(ingredient['expiry_date'], '%Y-%m-%d').date()
        
        days_remaining = (expiry_date - today).days
        
        if days_remaining < 0:
            status = ExpiryStatus.EXPIRED
        elif days_remaining < Config.EXPIRY_CRITICAL_DAYS:
            status = ExpiryStatus.CRITICAL
        elif days_remaining < Config.EXPIRY_WARNING_DAYS:
            status = ExpiryStatus.WARNING
        else:
            status = ExpiryStatus.FRESH
        
        return ExpiryAlert(
            ingredient_id=ingredient['id'],
            name=ingredient['name'],
            category=ingredient['category'],
            quantity=ingredient['quantity'],
            unit=ingredient['unit'],
            purchase_date=ingredient['purchase_date'],
            expiry_date=ingredient['expiry_date'],
            days_remaining=days_remaining,
            status=status,
            notes=ingredient.get('notes', '')
        )
    
    def check_all_ingredients(self) -> List[ExpiryAlert]:
        """检查所有食材的过期状态"""
        ingredients = self.db.get_all_ingredients(sort_by='expiry_date')
        alerts = []
        
        for ing in ingredients:
            alert = self.check_expiry_status(ing)
            alerts.append(alert)
        
        return alerts
    
    def get_expiring_alerts(self, include_expired: bool = True) -> List[ExpiryAlert]:
        """获取需要预警的食材列表"""
        all_alerts = self.check_all_ingredients()
        
        warning_alerts = [
            alert for alert in all_alerts
            if alert.status in [ExpiryStatus.WARNING, ExpiryStatus.CRITICAL]
        ]
        
        if include_expired:
            expired_alerts = [
                alert for alert in all_alerts
                if alert.status == ExpiryStatus.EXPIRED
            ]
            warning_alerts = expired_alerts + warning_alerts
        
        return warning_alerts
    
    def get_expired_ingredients(self) -> List[ExpiryAlert]:
        """获取已过期的食材"""
        all_alerts = self.check_all_ingredients()
        return [alert for alert in all_alerts if alert.status == ExpiryStatus.EXPIRED]
    
    def get_status_color(self, status: ExpiryStatus) -> str:
        """获取状态对应的颜色（用于GUI显示）"""
        color_map = {
            ExpiryStatus.FRESH: "#2ECC71",  # 绿色
            ExpiryStatus.WARNING: "#F39C12",  # 橙色
            ExpiryStatus.CRITICAL: "#E74C3C",  # 红色
            ExpiryStatus.EXPIRED: "#8E44AD",  # 紫色
        }
        return color_map.get(status, "#95A5A6")
    
    def get_status_priority(self, status: ExpiryStatus) -> int:
        """获取状态优先级，用于排序"""
        priority_map = {
            ExpiryStatus.EXPIRED: 0,
            ExpiryStatus.CRITICAL: 1,
            ExpiryStatus.WARNING: 2,
            ExpiryStatus.FRESH: 3,
        }
        return priority_map.get(status, 4)
    
    def calculate_suggested_expiry(self, category: str, purchase_date: str = None) -> str:
        """
        根据食材分类和购买日期计算建议的过期日期
        """
        if purchase_date is None:
            purchase_date = datetime.now().strftime('%Y-%m-%d')
        
        shelf_life_days = Config.get_default_shelf_life(category)
        
        purchase_dt = datetime.strptime(purchase_date, '%Y-%m-%d')
        expiry_dt = purchase_dt + timedelta(days=shelf_life_days)
        
        return expiry_dt.strftime('%Y-%m-%d')
    
    def get_expiry_summary(self) -> Dict[str, Any]:
        """获取过期状态摘要"""
        all_alerts = self.check_all_ingredients()
        
        summary = {
            'total': len(all_alerts),
            ExpiryStatus.FRESH.value: 0,
            ExpiryStatus.WARNING.value: 0,
            ExpiryStatus.CRITICAL.value: 0,
            ExpiryStatus.EXPIRED.value: 0,
            'details': {
                ExpiryStatus.FRESH.value: [],
                ExpiryStatus.WARNING.value: [],
                ExpiryStatus.CRITICAL.value: [],
                ExpiryStatus.EXPIRED.value: [],
            }
        }
        
        for alert in all_alerts:
            status_value = alert.status.value
            summary[status_value] += 1
            summary['details'][status_value].append({
                'id': alert.ingredient_id,
                'name': alert.name,
                'category': alert.category,
                'quantity': alert.quantity,
                'unit': alert.unit,
                'days_remaining': alert.days_remaining,
                'expiry_date': alert.expiry_date
            })
        
        return summary
    
    def should_alert_user(self) -> bool:
        """检查是否需要向用户发出预警"""
        alerts = self.get_expiring_alerts(include_expired=True)
        return len(alerts) > 0
    
    def get_alert_message(self) -> str:
        """生成预警消息"""
        alerts = self.get_expiring_alerts(include_expired=True)
        
        if not alerts:
            return "所有食材状态良好！"
        
        expired_count = sum(1 for a in alerts if a.status == ExpiryStatus.EXPIRED)
        critical_count = sum(1 for a in alerts if a.status == ExpiryStatus.CRITICAL)
        warning_count = sum(1 for a in alerts if a.status == ExpiryStatus.WARNING)
        
        message_parts = []
        
        if expired_count > 0:
            message_parts.append(f"⚠️ 有 {expired_count} 种食材已过期")
        
        if critical_count > 0:
            message_parts.append(f"🚨 有 {critical_count} 种食材即将过期（1天内）")
        
        if warning_count > 0:
            message_parts.append(f"⚠️ 有 {warning_count} 种食材临期（3天内）")
        
        return "\n".join(message_parts)
    
    def mark_as_used(self, ingredient_id: int, quantity: float = None) -> bool:
        """
        标记食材为已使用
        如果不指定数量，则全部标记为已使用
        """
        ingredient = self.db.get_ingredient(ingredient_id)
        if not ingredient:
            return False
        
        if quantity is None or quantity >= ingredient['quantity']:
            return self.db.delete_ingredient(ingredient_id)
        else:
            return self.db.update_ingredient(
                ingredient_id,
                quantity=ingredient['quantity'] - quantity
            )
    
    def extend_expiry(self, ingredient_id: int, additional_days: int) -> bool:
        """
        延长食材的保质期
        """
        ingredient = self.db.get_ingredient(ingredient_id)
        if not ingredient:
            return False
        
        current_expiry = datetime.strptime(ingredient['expiry_date'], '%Y-%m-%d')
        new_expiry = current_expiry + timedelta(days=additional_days)
        
        return self.db.update_ingredient(
            ingredient_id,
            expiry_date=new_expiry.strftime('%Y-%m-%d')
        )
