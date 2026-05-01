"""
主控制器
协调视图和模型，处理业务逻辑
"""

import tkinter as tk
from tkinter import filedialog
from typing import Dict, Any, Optional, List
from datetime import datetime

from core.exceptions import ErrorHandler, ValidationError, handle_error
from config import Config, ui_config, messages

# 模型
from models.ingredient_model import (
    IngredientModel, Ingredient, IngredientStatus, RecognitionResult
)
from models.recipe_model import RecipeModel, RecipeRecommendation
from models.analytics_model import (
    AnalyticsModel, ConsumptionStats, PurchaseSuggestion, 
    WasteAnalysis, MonthlyReport
)

# 视图
from views.main_view import MainView
from views.dialogs import AddEditDialogView, AboutDialogView
from views.ingredient_views import RecognitionResultView, MarkUsedDialogView
from views.analytics_view import ReportDialogView, WasteAnalysisDialogView


class MainController:
    """
    主控制器
    协调视图和模型，处理所有业务逻辑
    """
    
    def __init__(self, 
                 root: tk.Tk,
                 ingredient_model: IngredientModel = None,
                 recipe_model: RecipeModel = None,
                 analytics_model: AnalyticsModel = None):
        """
        构造函数
        支持依赖注入
        
        Args:
            root: Tk根窗口
            ingredient_model: 食材模型（可选，依赖注入）
            recipe_model: 食谱模型（可选，依赖注入）
            analytics_model: 分析模型（可选，依赖注入）
        """
        self._root = root
        
        # 初始化模型（支持依赖注入）
        self._ingredient_model = ingredient_model or IngredientModel()
        self._recipe_model = recipe_model or RecipeModel(self._ingredient_model)
        self._analytics_model = analytics_model or AnalyticsModel()
        
        # 错误处理器
        self._error_handler = ErrorHandler()
        self._module_name = "MainController"
        
        # 创建视图
        self._main_view = MainView(root)
        self._main_view.create_ui()
        
        # 注册回调
        self._register_callbacks()
        
        # 初始化数据
        self._initialize_data()
    
    def _register_callbacks(self):
        """注册所有视图回调"""
        # 主视图回调
        self._register_main_view_callbacks()
        
        # 食材列表视图回调
        self._register_ingredient_list_callbacks()
        
        # 食材详情视图回调
        self._register_ingredient_detail_callbacks()
        
        # 食谱视图回调
        self._register_recipe_view_callbacks()
        
        # 分析视图回调
        self._register_analytics_view_callbacks()
    
    def _register_main_view_callbacks(self):
        """注册主视图回调"""
        view = self._main_view
        
        # 菜单回调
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
            # 刷新食材列表
            self._refresh_ingredients()
            
            # 检查过期预警
            self._check_expiry_alerts()
            
            # 刷新食谱推荐
            self._refresh_recipes()
            
            # 刷新分析数据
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
            
            # 获取筛选条件
            category = list_view.current_category
            sort_by = list_view.current_sort
            
            # 获取食材
            ingredients = self._ingredient_model.get_all_ingredients(
                category=category,
                sort_by=sort_by
            )
            
            # 更新视图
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
            
            # 获取食材详情
            ingredient = self._ingredient_model.get_ingredient_by_id(ingredient_id)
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
            
            # 获取分类列表
            categories = self._ingredient_model.get_all_categories()
            
            # 创建对话框
            dialog = dialog_view.create_dialog(
                self._root,
                ingredient=ingredient,
                categories=categories
            )
            
            # 注册对话框回调
            dialog_view.register_callback(dialog_view.CB_ON_SAVE, lambda: self._on_save_ingredient(dialog_view))
            dialog_view.register_callback(dialog_view.CB_ON_CANCEL, dialog_view.close)
            dialog_view.register_callback(dialog_view.CB_ON_AUTO_EXPIRY, lambda: self._on_auto_calculate_expiry(dialog_view))
            dialog_view.register_callback(dialog_view.CB_ON_CATEGORY_CHANGE, lambda cat: self._on_category_change_in_dialog(dialog_view, cat))
    
    def _on_save_ingredient(self, dialog_view: AddEditDialogView):
        """保存食材"""
        with handle_error(self._module_name) as ctx:
            # 获取输入数据
            data = dialog_view.get_ingredient_data()
            
            # 创建食材对象
            ingredient = Ingredient.from_dict(data)
            
            # 验证
            errors = ingredient.validate()
            if errors:
                self._main_view.show_message(
                    "\n".join(errors),
                    msg_type="error"
                )
                return
            
            # 保存
            if dialog_view.is_edit_mode:
                success = self._ingredient_model.update_ingredient(ingredient)
                if success:
                    self._main_view.show_message(messages.info.edit_success, msg_type="info")
            else:
                new_id = self._ingredient_model.add_ingredient(ingredient)
                if new_id > 0:
                    self._main_view.show_message(messages.info.add_success, msg_type="info")
            
            # 关闭对话框
            dialog_view.close()
            
            # 刷新列表和推荐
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
            expiry_date = self._ingredient_model.calculate_suggested_expiry(
                category, purchase_date
            )
            
            dialog_view.set_expiry_date(expiry_date)
            
            self._main_view.show_message(
                f"已根据分类「{category}」估算保质期至: {expiry_date}",
                msg_type="info"
            )
    
    def _on_category_change_in_dialog(self, dialog_view: AddEditDialogView, category: str):
        """对话框中分类变化"""
        # 编辑模式时不自动计算，只在添加模式时
        if not dialog_view.is_edit_mode:
            # 可以在这里自动计算，但用户可能想手动输入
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
        
        # 确认删除
        confirm_msg = messages.confirm.confirm_delete.format(name=ingredient.name)
        if not self._main_view.show_confirm_dialog(confirm_msg):
            return
        
        with handle_error(self._module_name):
            success = self._ingredient_model.delete_ingredient(ingredient.id)
            if success:
                self._main_view.show_message(messages.info.delete_success, msg_type="info")
                self._refresh_ingredients()
                self._check_expiry_alerts()
                
                # 清空详情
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
            
            # 注册回调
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
            
            success = self._ingredient_model.mark_as_used(ingredient.id, quantity)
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
            # 提示用户
            self._main_view.show_message(
                messages.info.camera_instruction,
                msg_type="info"
            )
            
            # 进行识别
            results, message = self._ingredient_model.recognize_from_camera()
            
            if not results:
                self._main_view.show_message(message, msg_type="warning")
                return
            
            # 显示识别结果对话框
            self._show_recognition_results(results)
    
    def _on_image_recognition(self):
        """从图片识别"""
        with handle_error(self._module_name):
            # 选择图片文件
            file_path = filedialog.askopenfilename(
                title="选择食材图片",
                filetypes=[
                    ("图片文件", "*.jpg *.jpeg *.png *.bmp *.gif"),
                    ("所有文件", "*.*")
                ]
            )
            
            if not file_path:
                return
            
            # 进行识别
            results = self._ingredient_model.recognize_from_image(file_path)
            
            if not results:
                self._main_view.show_message(
                    messages.warning.no_recognition,
                    msg_type="warning"
                )
                return
            
            # 显示识别结果对话框
            self._show_recognition_results(results)
    
    def _show_recognition_results(self, results: List[RecognitionResult]):
        """显示识别结果对话框"""
        with handle_error(self._module_name):
            dialog_view = RecognitionResultView()
            dialog = dialog_view.create_dialog(self._root)
            
            # 更新结果
            dialog_view.update_results(results)
            
            # 注册回调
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
            
            # 添加选中的食材
            count = self._ingredient_model.add_recognition_results(selected_results)
            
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
            
            recommendations = self._recipe_model.get_recommendations()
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
            
            # 获取推荐详情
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
            
            # 获取统计数据
            stats = self._analytics_model.get_consumption_stats()
            
            # 获取过期数量
            alerts = self._ingredient_model.get_expiry_alerts()
            expired_count = sum(
                1 for a in alerts 
                if a.status == IngredientStatus.EXPIRED
            )
            
            # 更新统计显示
            analytics_view.update_stats(stats, expired_count)
            
            # 获取采购建议
            suggestions = self._analytics_model.get_purchase_suggestions()
            analytics_view.update_suggestions(suggestions)
    
    def _on_generate_report(self):
        """生成月度报告"""
        with handle_error(self._module_name):
            report = self._analytics_model.generate_monthly_report()
            
            dialog_view = ReportDialogView()
            dialog = dialog_view.create_dialog(self._root, report)
            
            # 注册回调
            dialog_view.register_callback(
                dialog_view.CB_ON_SAVE,
                lambda: self._on_save_report(dialog_view, report)
            )
            dialog_view.register_callback(dialog_view.CB_ON_CLOSE, dialog_view.close)
    
    def _on_save_report(self, dialog_view: ReportDialogView, report: MonthlyReport):
        """保存报告"""
        with handle_error(self._module_name):
            # 选择保存路径
            default_name = f"冰箱管家报告_{datetime.now().strftime('%Y%m')}.txt"
            file_path = filedialog.asksaveasfilename(
                title="保存报告",
                defaultextension=".txt",
                initialfile=default_name
            )
            
            if not file_path:
                return
            
            # 导出报告文本
            report_text = self._analytics_model.export_report_text(report)
            
            # 保存文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(report_text)
            
            self._main_view.show_message(
                messages.info.report_saved.format(path=file_path),
                msg_type="info"
            )
    
    def _on_waste_analysis(self):
        """浪费分析"""
        with handle_error(self._module_name):
            analysis = self._analytics_model.get_waste_analysis()
            
            dialog_view = WasteAnalysisDialogView()
            dialog = dialog_view.create_dialog(self._root, analysis)
            
            # 注册回调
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
            alerts = self._ingredient_model.get_expiry_alerts(include_expired=True)
            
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
