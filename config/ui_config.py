"""
UI配置文件
包含所有UI相关的硬编码配置：尺寸、样式、颜色等
便于维护和主题切换
"""

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass
class WindowConfig:
    """窗口配置"""
    title: str = "智能冰箱管家"
    width: int = 1200
    height: int = 800
    min_width: int = 1000
    min_height: int = 700
    padding: int = 10


@dataclass
class FontConfig:
    """字体配置"""
    default_family: str = "微软雅黑"
    title_size: int = 14
    subtitle_size: int = 11
    default_size: int = 10
    small_size: int = 9


@dataclass
class ColorConfig:
    """颜色配置"""
    # 状态颜色
    success: str = "#27AE60"
    warning: str = "#F39C12"
    danger: str = "#E74C3C"
    info: str = "#3498DB"
    expired: str = "#8E44AD"
    
    # 过期状态颜色映射
    expiry_status: Dict[str, str] = None
    
    # UI颜色
    background: str = "#FFFFFF"
    text_primary: str = "#2C3E50"
    text_secondary: str = "#7F8C8D"
    border: str = "#BDC3C7"
    
    def __post_init__(self):
        if self.expiry_status is None:
            self.expiry_status = {
                "FRESH": self.success,
                "WARNING": self.warning,
                "CRITICAL": self.danger,
                "EXPIRED": self.expired
            }


@dataclass
class TreeviewConfig:
    """Treeview配置"""
    # 列配置
    ingredient_columns: Tuple[str, ...] = ('name', 'category', 'quantity', 'expiry', 'status')
    ingredient_headings: Tuple[str, ...] = ('食材名称', '分类', '数量', '保质期', '状态')
    ingredient_widths: Tuple[int, ...] = (150, 100, 80, 100, 100)
    
    recipe_columns: Tuple[str, ...] = ('name', 'category', 'difficulty', 'cook_time', 'match_score')
    recipe_headings: Tuple[str, ...] = ('食谱名称', '分类', '难度', '烹饪时间', '匹配度')
    recipe_widths: Tuple[int, ...] = (150, 80, 60, 80, 60)
    
    # 显示行数
    height: int = 15


@dataclass
class DialogConfig:
    """对话框配置"""
    add_edit_width: int = 450
    add_edit_height: int = 450
    report_width: int = 700
    report_height: int = 600


@dataclass
class StyleNames:
    """样式名称常量"""
    title_label: str = "Title.TLabel"
    subtitle_label: str = "Subtitle.TLabel"
    info_label: str = "Info.TLabel"
    warning_label: str = "Warning.TLabel"
    success_label: str = "Success.TLabel"
    
    action_button: str = "Action.TButton"
    primary_button: str = "Primary.TButton"
    danger_button: str = "Danger.TButton"


@dataclass
class ExpiryWarningConfig:
    """过期预警配置"""
    warning_days: int = 3
    critical_days: int = 1


class UIConfig:
    """
    UI配置聚合类
    """
    
    # 单例模式
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.window = WindowConfig()
        self.font = FontConfig()
        self.color = ColorConfig()
        self.treeview = TreeviewConfig()
        self.dialog = DialogConfig()
        self.style = StyleNames()
        self.expiry_warning = ExpiryWarningConfig()
        
        self._initialized = True
    
    @classmethod
    def get_instance(cls) -> 'UIConfig':
        """获取单例实例"""
        return cls()


# 便捷访问
ui_config = UIConfig.get_instance()
