"""
主视图
整合所有子视图，创建主窗口
"""

import tkinter as tk
from tkinter import ttk, Menu
from typing import Dict, Any, Optional, Callable, List

from views.base_view import StyledView
from config import ui_config, messages
from views.ingredient_views import IngredientListView, IngredientDetailView
from views.recipe_view import RecipeView
from views.analytics_view import AnalyticsView


class MainView(StyledView):
    """
    主视图
    整合所有子视图，管理主窗口
    """
    
    # 回调名称常量
    # 菜单回调
    CB_ON_REFRESH_ALL = "on_refresh_all"
    CB_ON_EXIT = "on_exit"
    CB_ON_CAMERA_RECOGNITION = "on_camera_recognition"
    CB_ON_IMAGE_RECOGNITION = "on_image_recognition"
    CB_ON_GENERATE_REPORT = "on_generate_report"
    CB_ON_ABOUT = "on_about"
    
    # 预警相关
    CB_ON_CHECK_ALERTS = "on_check_alerts"
    
    def __init__(self, root: tk.Tk):
        """
        构造函数
        
        Args:
            root: Tk根窗口
        """
        super().__init__(root)
        self._root = root
        
        # 子视图
        self._ingredient_list_view: Optional[IngredientListView] = None
        self._ingredient_detail_view: Optional[IngredientDetailView] = None
        self._recipe_view: Optional[RecipeView] = None
        self._analytics_view: Optional[AnalyticsView] = None
        
        # UI组件
        self._alert_label: Optional[ttk.Label] = None
        self._notebook: Optional[ttk.Notebook] = None
    
    def create_ui(self):
        """创建主UI"""
        # 配置窗口
        self._configure_window()
        
        # 配置样式
        self.configure_styles()
        
        # 创建菜单栏
        self._create_menu()
        
        # 创建主布局
        self._create_main_layout()
    
    def _configure_window(self):
        """配置窗口"""
        self._root.title(ui_config.window.title)
        self._root.geometry(f"{ui_config.window.width}x{ui_config.window.height}")
        self._root.minsize(ui_config.window.min_width, ui_config.window.min_height)
        
        # 创建主框架
        self._frame = ttk.Frame(self._root, padding=ui_config.window.padding)
        self._frame.pack(fill=tk.BOTH, expand=True)
    
    def _create_menu(self):
        """创建菜单栏"""
        menubar = Menu(self._root)
        self._root.config(menu=menubar)
        
        # 文件菜单
        file_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        file_menu.add_command(
            label="刷新数据",
            command=lambda: self._invoke_callback(self.CB_ON_REFRESH_ALL)
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="退出",
            command=lambda: self._invoke_callback(self.CB_ON_EXIT)
        )
        
        # 工具菜单
        tools_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tools_menu)
        
        tools_menu.add_command(
            label=messages.ui.btn_camera,
            command=lambda: self._invoke_callback(self.CB_ON_CAMERA_RECOGNITION)
        )
        tools_menu.add_command(
            label=messages.ui.btn_image,
            command=lambda: self._invoke_callback(self.CB_ON_IMAGE_RECOGNITION)
        )
        tools_menu.add_separator()
        tools_menu.add_command(
            label=messages.ui.btn_generate_report,
            command=lambda: self._invoke_callback(self.CB_ON_GENERATE_REPORT)
        )
        
        # 帮助菜单
        help_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        
        help_menu.add_command(
            label="关于",
            command=lambda: self._invoke_callback(self.CB_ON_ABOUT)
        )
    
    def _create_main_layout(self):
        """创建主布局"""
        # 顶部标题栏
        self._create_header()
        
        # 中间内容区
        self._create_content_area()
    
    def _create_header(self):
        """创建顶部标题栏"""
        header_frame = ttk.Frame(self._frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 标题
        self.create_label(
            header_frame, messages.title.app_title,
            style_name=self.STYLE_TITLE
        ).pack(side=tk.LEFT)
        
        # 预警提示区
        alert_frame = ttk.LabelFrame(
            header_frame,
            text=messages.title.alert_title,
            padding="5"
        )
        alert_frame.pack(side=tk.RIGHT, padx=10)
        
        self._alert_label = self.create_label(
            alert_frame, "检查中...",
            style_name=self.STYLE_INFO
        )
        self._alert_label.pack()
    
    def _create_content_area(self):
        """创建内容区域（Notebook标签页）"""
        content_frame = ttk.Frame(self._frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Notebook
        self._notebook = ttk.Notebook(content_frame)
        self._notebook.pack(fill=tk.BOTH, expand=True)
        
        # 标签页1：食材管理（列表 + 详情）
        ingredient_frame = ttk.Frame(self._notebook, padding="5")
        self._notebook.add(ingredient_frame, text=messages.title.ingredient_list)
        
        # 食材管理区域分为左右两部分
        self._create_ingredient_tab(ingredient_frame)
        
        # 标签页2：食谱推荐
        recipe_frame = ttk.Frame(self._notebook, padding="5")
        self._notebook.add(recipe_frame, text=messages.title.recipe_recommendation)
        
        self._recipe_view = RecipeView(recipe_frame)
        self._recipe_view.create_ui()
        self._recipe_view.frame.pack(fill=tk.BOTH, expand=True)
        
        # 标签页3：数据分析
        analytics_frame = ttk.Frame(self._notebook, padding="5")
        self._notebook.add(analytics_frame, text=messages.title.analytics)
        
        self._analytics_view = AnalyticsView(analytics_frame)
        self._analytics_view.create_ui()
        self._analytics_view.frame.pack(fill=tk.BOTH, expand=True)
    
    def _create_ingredient_tab(self, parent: ttk.Frame):
        """创建食材管理标签页"""
        # 分为左右两部分
        paned = ttk.PanedWindow(parent, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：食材列表
        left_frame = ttk.Frame(paned)
        paned.add(left_frame, weight=2)
        
        self._ingredient_list_view = IngredientListView(left_frame)
        self._ingredient_list_view.create_ui()
        self._ingredient_list_view.frame.pack(fill=tk.BOTH, expand=True)
        
        # 右侧：食材详情
        right_frame = ttk.Frame(paned)
        paned.add(right_frame, weight=1)
        
        self._ingredient_detail_view = IngredientDetailView(right_frame)
        self._ingredient_detail_view.create_ui()
        self._ingredient_detail_view.frame.pack(fill=tk.BOTH, expand=True)
    
    # ==================== 子视图访问方法 ====================
    
    @property
    def ingredient_list_view(self) -> Optional[IngredientListView]:
        """获取食材列表视图"""
        return self._ingredient_list_view
    
    @property
    def ingredient_detail_view(self) -> Optional[IngredientDetailView]:
        """获取食材详情视图"""
        return self._ingredient_detail_view
    
    @property
    def recipe_view(self) -> Optional[RecipeView]:
        """获取食谱视图"""
        return self._recipe_view
    
    @property
    def analytics_view(self) -> Optional[AnalyticsView]:
        """获取分析视图"""
        return self._analytics_view
    
    # ==================== 公共方法 ====================
    
    def update_alert(self, message: str, is_warning: bool = False):
        """
        更新预警显示
        
        Args:
            message: 预警消息
            is_warning: 是否为警告状态
        """
        if not self._alert_label:
            return
        
        if is_warning:
            self._alert_label.config(
                text=message,
                style=self.STYLE_WARNING
            )
        else:
            self._alert_label.config(
                text=message,
                style=self.STYLE_SUCCESS
            )
    
    def show_message(self, message: str, title: str = "", msg_type: str = "info"):
        """显示消息框"""
        super().show_message(message, title, msg_type)
    
    def show_confirm_dialog(self, message: str, title: str = "") -> bool:
        """显示确认对话框"""
        return super().show_confirm_dialog(message, title)
    
    def quit(self):
        """退出应用"""
        self._root.quit()
