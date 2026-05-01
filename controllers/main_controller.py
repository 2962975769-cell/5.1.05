"""
主控制器
协调视图和模型，处理业务逻辑

遵循依赖倒置原则：
- 依赖于抽象接口，而非具体实现
- 所有依赖必须通过构造函数注入，不允许内部硬编码创建
"""

import tkinter as tk
from tkinter import filedialog
from typing import Dict, Any, Optional, List
from datetime import datetime

# 核心组件 - 使用抽象接口而非具体实现
from core import (
    # 接口
    IIngredientService, IRecipeService, IAnalyticsService,
    # 数据类（数据类不属于实现细节，可以直接使用）
    Ingredient, IngredientStatus, RecognitionResult,
    Recipe, RecipeRecommendation,
    ConsumptionStats, PurchaseSuggestion, WasteAnalysis, MonthlyReport,
    # 异常处理
    ErrorHandler, handle_error
)

from config import ui_config, messages

# 视图 - 视图层是稳定的，可以直接导入
from views.main_view import MainView
from views.dialogs import AddEditDialogView, AboutDialogView
from views.ingredient_views import RecognitionResultView, MarkUsedDialogView
from views.analytics_view import ReportDialogView, WasteAnalysisDialogView


class MainController:
    """
    主控制器
    
    设计原则：
    1. 依赖倒置：依赖于抽象接口 IIngredientService, IRecipeService, IAnalyticsService
    2. 构造函数注入：所有依赖必须通过构造函数传入，不允许内部硬编码创建
    3. 单一职责：只负责协调视图和服务，不包含具体业务逻辑
    """
    
    def __init__(self, 
                 root: tk.Tk,
                 ingredient_service: IIngredientService,
                 recipe_service: IRecipeService,
                 analytics_service: IAnalyticsService):
        """
        构造函数 - 强制依赖注入
        
        重要：所有依赖必须通过外部传入，不允许内部硬编码创建实例
        这确保了：
        1. 完全的控制反转
        2. 易于单元测试（可以注入Mock对象）
        3. 未来替换实现时无需修改控制器代码
        
        Args:
            root: Tk根窗口
            ingredient_service: 食材服务（必须实现 IIngredientService 接口）
            recipe_service: 食谱服务（必须实现 IRecipeService 接口）
            analytics_service: 分析服务（必须实现 IAnalyticsService 接口）
        
        Raises:
            ValueError: 如果任何依赖为 None
        """
        # 强制验证依赖 - 不允许 None
        self._validate_dependencies(ingredient_service, recipe_service, analytics_service)
        
        self._root = root
        
        # 存储依赖（使用接口类型注解）
        self._ingredient_service: IIngredientService = ingredient_service
        self._recipe_service: IRecipeService = recipe_service
        self._analytics_service: IAnalyticsService = analytics_service
        
        # 错误处理器
        self._error_handler = ErrorHandler()
        self._module_name = "MainController"
        
        # 创建视图（视图层是稳定的，可以直接创建）
        self._main_view = MainView(root)
        self._main_view.create_ui()
        
        # 注册回调
        self._register_callbacks()
        
        # 初始化数据
        self._initialize_data()
    
    def _validate_dependencies(self, 
                                ingredient_service: IIngredientService,
                                recipe_service: IRecipeService,
                                analytics_service: IAnalyticsService):
        """
        验证依赖是否为 None
        
        这是一个关键的保护措施，确保：
        1. 外部容器必须提供所有依赖
        2. 不允许意外的 None 值
        """
        if ingredient_service is None:
            raise ValueError("ingredient_service 必须通过依赖注入提供，不能为 None")
        
        if recipe_service is None:
            raise ValueError("recipe_service 必须通过依赖注入提供，不能为 None")
        
        if analytics_service is None:
            raise ValueError("analytics_service 必须通过依赖注入提供，不能为 None")
        
        # 可选：验证是否实现了接口
        # 注意：Python 是动态类型语言，这里我们只验证是否为 None
        # 如果需要严格的接口验证，可以使用 isinstance 检查
    
    # ==================== 回调注册 ====================
    
    def _register_callbacks(self):
        """注册所有视图回调"""
        self._register_main_view_callbacks()
        self._register_ingredient_list_callbacks()
        self._register_ingredient_detail_callbacks()
        self._register_recipe_view_callbacks()
        self._register_analytics_view_callbacks()
    
    def _register_main_view_callbacks(self):
        """注册主视图回调"""
        view = self._main_view
        view.register_callback(view.CB_ON_REFRESH_ALL, self._on_refresh_all)
        view.register_callback(view.CB_ON_EXIT, self._on_exit)
        view.register_callback(view.CB_ON_CAMERA_RECOGNITION, self._on_camera_recognition)
        view.register_callback(view.CB_ON_IMAGE_RECOGNITION, self._on_image_recognition)
        view.register_callback(view.CB_ON_GENERATE_REPORT, self._on_generate_report)
        view.register_callback(view.CB_ON_ABOUT, self._on_about)
    
    def _register_ingredient_list_callbacks(self):
        """注册食材列表视图回调"""
        view = self._main_view.ingredient_list_view
        if not view:
            return
        
        view.register_callback(view.CB_ON_SELECT, self._on_ingredient_select)
        view.register_callback(view.CB_ON_ADD, self._on_add_ingredient)
        view.register_callback(view.CB_ON_CAMERA, self._on_camera_recognition)
        view.register_callback(view.CB_ON_IMAGE, self._on_image_recognition)
        view.register_callback(view.CB_ON_REFRESH, self._on_refresh_ingredients)
        view.register_callback(view.CB_ON_CATEGORY_CHANGE, self._on_category_change)
        view.register_callback(view.CB_ON_SORT_CHANGE, self._on_sort_change)
    
    def _register_ingredient_detail_callbacks(self):
        """注册食材详情视图回调"""
        view = self._main_view.ingredient_detail_view
        if not view:
            return
        
        view.register_callback(view.CB_ON_EDIT, self._on_edit_ingredient)
        view.register_callback(view.CB_ON_DELETE, self._on_delete_ingredient)
        view.register_callback(view.CB_ON_MARK_USED, self._on_mark_used)
    
    def _register_recipe_view_callbacks(self):
        """注册食谱视图回调"""
        view = self._main_view.recipe_view
        if not view:
            return
        
        view.register_callback(view.CB_ON_REFRESH, self._on_refresh_recipes)
        view.register_callback(view.CB_ON_SELECT, self._on_recipe_select)
    
    def _register_analytics_view_callbacks(self):
        """注册分析视图回调"""
        view = self._main_view.analytics_view
        if not view:
            return
        
        view.register_callback(view.CB_ON_REFRESH, self._on_refresh_analytics)
        view.register_callback(view.CB_ON_GENERATE_REPORT, self._on_generate_report)
        view.register_callback(view.CB_ON_WASTE_ANALYSIS, self._on_waste_analysis)
    
    def _initialize_data(self):
        """初始化数据"""
        with handle_error(self._module_name):
            self._refresh_ingredients()
            self._check_expiry_alerts()
            self._refresh_recipes()
            self._refresh_analytics()
    
    # ==================== 食材相关回调 ====================
    
    def _on_refresh_ingredients(self):
        """刷新食材列表"""
        self._refresh_ingredients()
        self._check_expiry_alerts()
    
    def _refresh_ingredients(self):
        """内部刷新方法"""
        with handle_error(self._module_name):
            list_view = self._main_view.ingredient_list_view
            if not list_view:
                return
            
            category = list_view.current_category
            sort_by = list_view.current_sort
            
            # 调用服务接口 - 不关心具体实现
            ingredients = self._ingredient_service.get_all_ingredients(
                category=category,
                sort_by=sort_by
            )
            
            list_view.update_ingredients(ingredients)
    
    def _on_ingredient_select(self, ingredient_id: Optional[int]):
        """食材选择事件"""
        with handle_error(self._module_name):
            detail_view = self._main_view.ingredient_detail_view
            if not detail_view:
                return
            
            if ingredient_id is None:
                detail_view.update_detail(None)
                return
            
            ingredient = self._ingredient_service.get_ingredient_by_id(ingredient_id)
            detail_view.update_detail(ingredient)
    
    def _on_category_change(self, category: str):
        """分类筛选变化"""
        self._refresh_ingredients()
    
    def _on_sort_change(self, sort_by: str):
        """排序变化"""
        self._refresh_ingredients()
    
    def _on_add_ingredient(self):
        """添加食材"""
        self._show_add_edit_dialog(is_edit=False)
    
    def _on_edit_ingredient(self):
        """编辑食材"""
        detail_view = self._main_view.ingredient_detail_view
        if not detail_view or not detail_view.current_ingredient:
            self._main_view.show_message(
                messages.info.select_ingredient,
                msg_type="warning"
            )
            return
        
        self._show_add_edit_dialog(
            is_edit=True,
            ingredient=detail_view.current_ingredient
        )
    
    def _show_add_edit_dialog(self, is_edit: bool, ingredient: Ingredient = None):
        """显示添加/编辑对话框"""
        with handle_error(self._module_name):
            dialog_view = AddEditDialogView()
            
            # 从服务获取分类
            categories = self._ingredient_service.get_all_categories()
            
            dialog = dialog_view.create_dialog(
                self._root,
                ingredient=ingredient,
                categories=categories
            )
            
            # 注册回调
            dialog_view.register_callback(
                dialog_view.CB_ON_SAVE, 
                lambda: self._on_save_ingredient(dialog_view)
            )
            dialog_view.register_callback(dialog_view.CB_ON_CANCEL, dialog_view.close)
            dialog_view.register_callback(
                dialog_view.CB_ON_AUTO_EXPIRY, 
                lambda: self._on_auto_calculate_expiry(dialog_view)
            )
            dialog_view.register_callback(
                dialog_view.CB_ON_CATEGORY_CHANGE, 
                lambda cat: self._on_category_change_in_dialog(dialog_view, cat)
            )
    
    def _on_save_ingredient(self, dialog_view: AddEditDialogView):
        """保存食材"""
        with handle_error(self._module_name) as ctx:
            data = dialog_view.get_ingredient_data()
            ingredient = Ingredient(**data)
            
            # 注意：验证逻辑应该在服务层实现
            # 这里只负责协调
            
            if dialog_view.is_edit_mode:
                success = self._ingredient_service.update_ingredient(ingredient)
                if success:
                    self._main_view.show_message(messages.info.edit_success, msg_type="info")
            else:
                new_id = self._ingredient_service.add_ingredient(ingredient)
                if new_id > 0:
                    self._main_view.show_message(messages.info.add_success, msg_type="info")
            
            dialog_view.close()
            self._refresh_ingredients()
            self._refresh_recipes()
            self._check_expiry_alerts()
    
    def _on_auto_calculate_expiry(self, dialog_view: AddEditDialogView):
        """自动计算保质期"""
        with handle_error(self._module_name):
            category = dialog_view.current_category
            if not category:
                self._main_view.show_message(
                    messages.error.category_required,
                    msg_type="warning"
                )
                return
            
            purchase_date = dialog_view.purchase_date
            expiry_date = self._ingredient_service.calculate_suggested_expiry(
                category, purchase_date
            )
            
            dialog_view.set_expiry_date(expiry_date)
            
            self._main_view.show_message(
                f"已根据分类「{category}」估算保质期至: {expiry_date}",
                msg_type="info"
            )
    
    def _on_category_change_in_dialog(self, dialog_view: AddEditDialogView, category: str):
        """对话框中分类变化"""
        pass
    
    def _on_delete_ingredient(self):
        """删除食材"""
        detail_view = self._main_view.ingredient_detail_view
        if not detail_view or not detail_view.current_ingredient:
            self._main_view.show_message(
                messages.info.select_ingredient,
                msg_type="warning"
            )
            return
        
        ingredient = detail_view.current_ingredient
        
        confirm_msg = messages.confirm.confirm_delete.format(name=ingredient.name)
        if not self._main_view.show_confirm_dialog(confirm_msg):
            return
        
        with handle_error(self._module_name):
            success = self._ingredient_service.delete_ingredient(ingredient.id)
            if success:
                self._main_view.show_message(messages.info.delete_success, msg_type="info")
                self._refresh_ingredients()
                self._check_expiry_alerts()
                detail_view.update_detail(None)
            else:
                self._main_view.show_message(messages.error.delete_failed, msg_type="error")
    
    def _on_mark_used(self):
        """标记已使用"""
        detail_view = self._main_view.ingredient_detail_view
        if not detail_view or not detail_view.current_ingredient:
            self._main_view.show_message(
                messages.info.select_ingredient,
                msg_type="warning"
            )
            return
        
        ingredient = detail_view.current_ingredient
        
        with handle_error(self._module_name):
            dialog_view = MarkUsedDialogView()
            dialog = dialog_view.create_dialog(self._root, ingredient)
            
            dialog_view.register_callback(
                dialog_view.CB_ON_CONFIRM, 
                lambda: self._on_confirm_mark_used(dialog_view, ingredient)
            )
            dialog_view.register_callback(dialog_view.CB_ON_CANCEL, dialog_view.close)
    
    def _on_confirm_mark_used(self, dialog_view: MarkUsedDialogView, ingredient: Ingredient):
        """确认标记已使用"""
        with handle_error(self._module_name):
            quantity = dialog_view.quantity
            
            if quantity <= 0 or quantity > ingredient.quantity:
                self._main_view.show_message(
                    messages.error.invalid_quantity,
                    msg_type="error"
                )
                return
            
            success = self._ingredient_service.mark_as_used(ingredient.id, quantity)
            if success:
                self._main_view.show_message("已记录消耗", msg_type="info")
                dialog_view.close()
                self._refresh_ingredients()
                self._refresh_analytics()
                self._check_expiry_alerts()
            else:
                self._main_view.show_message(messages.error.operation_failed.format(error=""), msg_type="error")
    
    # ==================== 图像识别相关回调 ====================
    
    def _on_camera_recognition(self):
        """摄像头识别"""
        with handle_error(self._module_name):
            self._main_view.show_message(
                messages.info.camera_instruction,
                msg_type="info"
            )
            
            # 调用服务接口
            results, message = self._ingredient_service.recognize_from_camera()
            
            if not results:
                self._main_view.show_message(message, msg_type="warning")
                return
            
            self._show_recognition_results(results)
    
    def _on_image_recognition(self):
        """从图片识别"""
        with handle_error(self._module_name):
            file_path = filedialog.askopenfilename(
                title="选择食材图片",
                filetypes=[
                    ("图片文件", "*.jpg *.jpeg *.png *.bmp *.gif"),
                    ("所有文件", "*.*")
                ]
            )
            
            if not file_path:
                return
            
            results = self._ingredient_service.recognize_from_image(file_path)
            
            if not results:
                self._main_view.show_message(
                    messages.warning.no_recognition,
                    msg_type="warning"
                )
                return
            
            self._show_recognition_results(results)
    
    def _show_recognition_results(self, results: List[RecognitionResult]):
        """显示识别结果对话框"""
        with handle_error(self._module_name):
            dialog_view = RecognitionResultView()
            dialog = dialog_view.create_dialog(self._root)
            
            dialog_view.update_results(results)
            
            dialog_view.register_callback(
                dialog_view.CB_ON_CONFIRM,
                lambda: self._on_confirm_recognition(dialog_view)
            )
            dialog_view.register_callback(dialog_view.CB_ON_CANCEL, dialog_view.close)
    
    def _on_confirm_recognition(self, dialog_view: RecognitionResultView):
        """确认添加识别结果"""
        with handle_error(self._module_name):
            selected_results = dialog_view.get_selected_results()
            
            if not selected_results:
                self._main_view.show_message(
                    "未选择任何食材",
                    msg_type="warning"
                )
                return
            
            count = self._ingredient_service.add_recognition_results(selected_results)
            
            if count > 0:
                self._main_view.show_message(
                    f"成功添加 {count} 种食材",
                    msg_type="info"
                )
                dialog_view.close()
                self._refresh_ingredients()
                self._refresh_recipes()
                self._check_expiry_alerts()
    
    # ==================== 食谱相关回调 ====================
    
    def _on_refresh_recipes(self):
        """刷新食谱推荐"""
        self._refresh_recipes()
    
    def _refresh_recipes(self):
        """内部刷新食谱"""
        with handle_error(self._module_name):
            recipe_view = self._main_view.recipe_view
            if not recipe_view:
                return
            
            # 调用服务接口
            recommendations = self._recipe_service.get_recommendations()
            recipe_view.update_recommendations(recommendations)
    
    def _on_recipe_select(self, recipe_id: Optional[int]):
        """食谱选择事件"""
        with handle_error(self._module_name):
            recipe_view = self._main_view.recipe_view
            if not recipe_view:
                return
            
            if recipe_id is None:
                recipe_view.update_detail(None)
                return
            
            # 注意：这里使用视图的缓存数据
            # 实际项目中可以选择从服务重新获取
            recommendation = recipe_view.get_recommendation_by_id(recipe_id)
            recipe_view.update_detail(recommendation)
    
    # ==================== 分析相关回调 ====================
    
    def _on_refresh_analytics(self):
        """刷新分析数据"""
        self._refresh_analytics()
    
    def _refresh_analytics(self):
        """内部刷新分析数据"""
        with handle_error(self._module_name):
            analytics_view = self._main_view.analytics_view
            if not analytics_view:
                return
            
            # 调用服务接口
            stats = self._analytics_service.get_consumption_stats()
            
            # 获取过期数量 - 从食材服务获取
            alerts = self._ingredient_service.get_expiry_alerts()
            expired_count = sum(
                1 for a in alerts 
                if a.status == IngredientStatus.EXPIRED
            )
            
            analytics_view.update_stats(stats, expired_count)
            
            # 获取采购建议
            suggestions = self._analytics_service.get_purchase_suggestions()
            analytics_view.update_suggestions(suggestions)
    
    def _on_generate_report(self):
        """生成月度报告"""
        with handle_error(self._module_name):
            report = self._analytics_service.generate_monthly_report()
            
            dialog_view = ReportDialogView()
            dialog = dialog_view.create_dialog(self._root, report)
            
            dialog_view.register_callback(
                dialog_view.CB_ON_SAVE,
                lambda: self._on_save_report(dialog_view, report)
            )
            dialog_view.register_callback(dialog_view.CB_ON_CLOSE, dialog_view.close)
    
    def _on_save_report(self, dialog_view: ReportDialogView, report: MonthlyReport):
        """保存报告"""
        with handle_error(self._module_name):
            default_name = f"冰箱管家报告_{datetime.now().strftime('%Y%m')}.txt"
            file_path = filedialog.asksaveasfilename(
                title="保存报告",
                defaultextension=".txt",
                initialfile=default_name
            )
            
            if not file_path:
                return
            
            report_text = self._analytics_service.export_report_text(report)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(report_text)
            
            self._main_view.show_message(
                messages.info.report_saved.format(path=file_path),
                msg_type="info"
            )
    
    def _on_waste_analysis(self):
        """浪费分析"""
        with handle_error(self._module_name):
            analysis = self._analytics_service.get_waste_analysis()
            
            dialog_view = WasteAnalysisDialogView()
            dialog = dialog_view.create_dialog(self._root, analysis)
            
            dialog_view.register_callback(dialog_view.CB_ON_CLOSE, dialog_view.close)
    
    # ==================== 其他回调 ====================
    
    def _on_refresh_all(self):
        """刷新所有数据"""
        self._refresh_ingredients()
        self._refresh_recipes()
        self._refresh_analytics()
        self._check_expiry_alerts()
    
    def _on_exit(self):
        """退出应用"""
        if self._main_view.show_confirm_dialog("确定要退出吗？"):
            self._main_view.quit()
    
    def _on_about(self):
        """显示关于对话框"""
        AboutDialogView().show(self._root)
    
    # ==================== 预警相关方法 ====================
    
    def _check_expiry_alerts(self):
        """检查过期预警"""
        with handle_error(self._module_name):
            # 调用服务接口
            alerts = self._ingredient_service.get_expiry_alerts(include_expired=True)
            
            if not alerts:
                self._main_view.update_alert(
                    messages.info.all_good,
                    is_warning=False
                )
                return
            
            # 统计各类预警
            expired_count = sum(
                1 for a in alerts if a.status == IngredientStatus.EXPIRED
            )
            critical_count = sum(
                1 for a in alerts if a.status == IngredientStatus.CRITICAL
            )
            warning_count = sum(
                1 for a in alerts if a.status == IngredientStatus.WARNING
            )
            
            # 构建消息
            messages_parts = []
            if expired_count > 0:
                messages_parts.append(messages.alert.expired_items.format(count=expired_count))
            if critical_count > 0:
                messages_parts.append(messages.alert.critical_items.format(count=critical_count))
            if warning_count > 0:
                messages_parts.append(messages.alert.warning_items.format(count=warning_count))
            
            alert_text = "⚠️ " + "，".join(messages_parts)
            self._main_view.update_alert(alert_text, is_warning=True)
    
    # ==================== 公共方法 ====================
    
    def run(self):
        """运行主循环"""
        self._root.mainloop()
