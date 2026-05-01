"""
食材相关视图
包含食材列表、详情等视图组件
"""

import tkinter as tk
from tkinter import ttk, filedialog
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime

from views.base_view import StyledView
from config import ui_config, messages
from models.ingredient_model import Ingredient, IngredientStatus, RecognitionResult


class IngredientListView(StyledView):
    """
    食材列表视图
    显示食材列表，提供筛选和排序功能
    """
    
    # 回调名称常量
    CB_ON_SELECT = "on_select"
    CB_ON_ADD = "on_add"
    CB_ON_CAMERA = "on_camera"
    CB_ON_IMAGE = "on_image"
    CB_ON_REFRESH = "on_refresh"
    CB_ON_CATEGORY_CHANGE = "on_category_change"
    CB_ON_SORT_CHANGE = "on_sort_change"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._selected_id: Optional[int] = None
        self._tree: Optional[ttk.Treeview] = None
        self._category_var: Optional[tk.StringVar] = None
        self._sort_var: Optional[tk.StringVar] = None
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.LabelFrame(
            self._parent, 
            text=messages.title.ingredient_list,
            padding="5"
        )
        
        # 工具栏
        self._create_toolbar()
        
        # 筛选栏
        self._create_filter_bar()
        
        # 列表
        self._create_ingredient_list()
    
    def _create_toolbar(self):
        """创建工具栏"""
        toolbar = ttk.Frame(self._frame)
        toolbar.pack(fill=tk.X, pady=(0, 5))
        
        # 添加按钮
        self.create_button(
            toolbar, messages.ui.btn_add,
            command=lambda: self._invoke_callback(self.CB_ON_ADD),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=2)
        
        # 拍照识别按钮
        self.create_button(
            toolbar, messages.ui.btn_camera,
            command=lambda: self._invoke_callback(self.CB_ON_CAMERA),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=2)
        
        # 图片识别按钮
        self.create_button(
            toolbar, messages.ui.btn_image,
            command=lambda: self._invoke_callback(self.CB_ON_IMAGE),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=2)
        
        # 刷新按钮
        self.create_button(
            toolbar, messages.ui.btn_refresh,
            command=lambda: self._invoke_callback(self.CB_ON_REFRESH),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=2)
    
    def _create_filter_bar(self):
        """创建筛选栏"""
        filter_frame = ttk.Frame(self._frame)
        filter_frame.pack(fill=tk.X, pady=(0, 5))
        
        # 分类筛选
        self.create_label(filter_frame, messages.ui.label_category).pack(side=tk.LEFT, padx=2)
        
        self._category_var = tk.StringVar(value=messages.ui.label_all)
        categories = [messages.ui.label_all] + self._get_categories()
        category_combo = ttk.Combobox(
            filter_frame, 
            textvariable=self._category_var,
            values=categories,
            state='readonly',
            width=12
        )
        category_combo.pack(side=tk.LEFT, padx=2)
        category_combo.bind(
            '<<ComboboxSelected>>', 
            lambda e: self._invoke_callback(self.CB_ON_CATEGORY_CHANGE, self._category_var.get())
        )
        
        # 排序
        self.create_label(filter_frame, messages.ui.label_sort).pack(side=tk.LEFT, padx=(10, 2))
        
        self._sort_var = tk.StringVar(value=messages.ui.sort_by_expiry)
        sort_options = [
            messages.ui.sort_by_expiry,
            messages.ui.sort_by_name,
            messages.ui.sort_by_category,
            messages.ui.sort_by_quantity,
            messages.ui.sort_by_purchase_date
        ]
        sort_combo = ttk.Combobox(
            filter_frame, 
            textvariable=self._sort_var,
            values=sort_options,
            state='readonly',
            width=10
        )
        sort_combo.pack(side=tk.LEFT, padx=2)
        sort_combo.bind(
            '<<ComboboxSelected>>', 
            lambda e: self._invoke_callback(self.CB_ON_SORT_CHANGE, self._sort_var.get())
        )
    
    def _create_ingredient_list(self):
        """创建食材列表"""
        list_frame = ttk.Frame(self._frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Treeview
        self._tree, tree_frame = self.create_scrollable_treeview(
            list_frame,
            columns=ui_config.treeview.ingredient_columns,
            headings=ui_config.treeview.ingredient_headings,
            widths=ui_config.treeview.ingredient_widths,
            height=ui_config.treeview.height
        )
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        # 绑定选择事件
        self._tree.bind('<<TreeviewSelect>>', self._on_tree_select)
    
    def _get_categories(self) -> List[str]:
        """获取分类列表"""
        # 从配置获取，或者通过回调获取
        # 这里暂时返回空列表，实际使用时由控制器填充
        return []
    
    def _on_tree_select(self, event):
        """列表选择事件"""
        selection = self._tree.selection()
        if not selection:
            self._selected_id = None
            self._invoke_callback(self.CB_ON_SELECT, None)
            return
        
        item_id = selection[0]
        try:
            self._selected_id = int(item_id)
            self._invoke_callback(self.CB_ON_SELECT, self._selected_id)
        except ValueError:
            self._selected_id = None
    
    # ==================== 公共方法 ====================
    
    def update_ingredients(self, ingredients: List[Ingredient]):
        """
        更新食材列表
        
        Args:
            ingredients: 食材列表
        """
        # 清空当前列表
        for item in self._tree.get_children():
            self._tree.delete(item)
        
        if not ingredients:
            return
        
        # 添加新数据
        for ing in ingredients:
            # 格式化显示
            quantity_str = f"{ing.quantity} {ing.unit}"
            expiry_str = ing.expiry_date or "-"
            
            # 状态显示
            if ing.days_remaining is None:
                status_str = "-"
            elif ing.days_remaining < 0:
                status_str = f"已过期{abs(ing.days_remaining)}天"
            else:
                status_str = f"剩余{ing.days_remaining}天"
            
            # 添加到treeview
            item_values = (
                ing.name,
                ing.category,
                quantity_str,
                expiry_str,
                status_str
            )
            
            # 使用ID作为iid
            item = self._tree.insert(
                '', tk.END, 
                values=item_values,
                iid=str(ing.id) if ing.id else ""
            )
            
            # 设置颜色
            if ing.status:
                color_map = {
                    IngredientStatus.FRESH: ui_config.color.success,
                    IngredientStatus.WARNING: ui_config.color.warning,
                    IngredientStatus.CRITICAL: ui_config.color.danger,
                    IngredientStatus.EXPIRED: ui_config.color.expired,
                }
                color = color_map.get(ing.status, ui_config.color.text_secondary)
                
                tag_name = f"tag_{ing.id}"
                self._tree.tag_configure(tag_name, foreground=color)
                self._tree.item(item, tags=(tag_name,))
    
    def update_categories(self, categories: List[str]):
        """
        更新分类列表
        """
        if self._category_var:
            current = self._category_var.get()
            all_categories = [messages.ui.label_all] + categories
            self._tree.nametowidget('.').children.get('!combobox')
            # 找到combobox并更新
            for widget in self._frame.winfo_children():
                if isinstance(widget, ttk.Frame):
                    for child in widget.winfo_children():
                        if isinstance(child, ttk.Combobox):
                            if child['textvariable'] == str(self._category_var):
                                child['values'] = all_categories
                                break
    
    @property
    def selected_id(self) -> Optional[int]:
        """获取当前选中的食材ID"""
        return self._selected_id
    
    @property
    def current_category(self) -> str:
        """获取当前选择的分类"""
        return self._category_var.get() if self._category_var else messages.ui.label_all
    
    @property
    def current_sort(self) -> str:
        """获取当前选择的排序方式"""
        return self._sort_var.get() if self._sort_var else messages.ui.sort_by_expiry


class IngredientDetailView(StyledView):
    """
    食材详情视图
    显示选中食材的详细信息
    """
    
    # 回调名称常量
    CB_ON_EDIT = "on_edit"
    CB_ON_DELETE = "on_delete"
    CB_ON_MARK_USED = "on_mark_used"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._detail_labels: Dict[str, ttk.Label] = {}
        self._status_label: Optional[ttk.Label] = None
        self._current_ingredient: Optional[Ingredient] = None
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.Frame(self._parent, padding="10")
        
        # 标题
        self.create_label(
            self._frame, messages.title.ingredient_detail,
            style_name=self.STYLE_SUBTITLE
        ).pack(anchor=tk.W, pady=(0, 10))
        
        # 基本信息
        self._create_info_section()
        
        # 状态显示
        self._create_status_section()
        
        # 操作按钮
        self._create_action_buttons()
    
    def _create_info_section(self):
        """创建基本信息区域"""
        info_frame = ttk.LabelFrame(
            self._frame, 
            text=messages.title.basic_info,
            padding="10"
        )
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 字段配置
        fields = [
            ('name', '名称'),
            ('category', '分类'),
            ('quantity', '数量'),
            ('purchase_date', '购买日期'),
            ('expiry_date', '保质期截止'),
            ('storage_location', '存储位置'),
            ('notes', '备注')
        ]
        
        # 创建标签
        for i, (key, label) in enumerate(fields):
            row = i // 2
            col = (i % 2) * 2
            
            self.create_label(info_frame, f"{label}:", style_name=self.STYLE_INFO).grid(
                row=row, column=col, sticky=tk.W, padx=5, pady=3
            )
            self._detail_labels[key] = self.create_label(
                info_frame, "-", style_name=self.STYLE_INFO
            )
            self._detail_labels[key].grid(row=row, column=col+1, sticky=tk.W, padx=5, pady=3)
    
    def _create_status_section(self):
        """创建状态显示区域"""
        status_frame = ttk.LabelFrame(
            self._frame, 
            text=messages.title.expiry_status,
            padding="10"
        )
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self._status_label = self.create_label(
            status_frame, messages.status.no_selection,
            style_name=self.STYLE_INFO
        )
        self._status_label.pack()
    
    def _create_action_buttons(self):
        """创建操作按钮"""
        action_frame = ttk.Frame(self._frame)
        action_frame.pack(fill=tk.X, pady=10)
        
        # 编辑按钮
        self.create_button(
            action_frame, messages.ui.btn_edit,
            command=lambda: self._invoke_callback(self.CB_ON_EDIT),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
        
        # 删除按钮
        self.create_button(
            action_frame, messages.ui.btn_delete,
            command=lambda: self._invoke_callback(self.CB_ON_DELETE),
            style_name=self.STYLE_DANGER_BTN
        ).pack(side=tk.LEFT, padx=5)
        
        # 标记已使用按钮
        self.create_button(
            action_frame, messages.ui.btn_mark_used,
            command=lambda: self._invoke_callback(self.CB_ON_MARK_USED),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
    
    # ==================== 公共方法 ====================
    
    def update_detail(self, ingredient: Optional[Ingredient]):
        """
        更新详情显示
        
        Args:
            ingredient: 食材对象，为None时清空显示
        """
        self._current_ingredient = ingredient
        
        if ingredient is None:
            # 清空显示
            for label in self._detail_labels.values():
                label.config(text="-")
            if self._status_label:
                self._status_label.config(text=messages.status.no_selection)
            return
        
        # 更新基本信息
        self._detail_labels['name'].config(text=ingredient.name)
        self._detail_labels['category'].config(text=ingredient.category)
        self._detail_labels['quantity'].config(text=f"{ingredient.quantity} {ingredient.unit}")
        self._detail_labels['purchase_date'].config(text=ingredient.purchase_date or "-")
        self._detail_labels['expiry_date'].config(text=ingredient.expiry_date or "-")
        self._detail_labels['storage_location'].config(text=ingredient.storage_location or "-")
        self._detail_labels['notes'].config(text=ingredient.notes or "-")
        
        # 更新状态
        self._update_status_display(ingredient)
    
    def _update_status_display(self, ingredient: Ingredient):
        """更新状态显示"""
        if ingredient.days_remaining is None or ingredient.status is None:
            if self._status_label:
                self._status_label.config(text="-")
            return
        
        # 构建状态文本
        if ingredient.days_remaining < 0:
            status_text = messages.status.expired_days.format(days=abs(ingredient.days_remaining))
        elif ingredient.days_remaining == 0:
            status_text = messages.status.expires_today
        else:
            status_text = messages.status.remaining_days.format(
                days=ingredient.days_remaining,
                status=ingredient.status.value
            )
        
        # 获取状态颜色
        color_map = {
            IngredientStatus.FRESH: ui_config.color.success,
            IngredientStatus.WARNING: ui_config.color.warning,
            IngredientStatus.CRITICAL: ui_config.color.danger,
            IngredientStatus.EXPIRED: ui_config.color.expired,
        }
        color = color_map.get(ingredient.status, ui_config.color.text_secondary)
        
        if self._status_label:
            self._status_label.config(text=status_text, foreground=color)
    
    @property
    def current_ingredient(self) -> Optional[Ingredient]:
        """获取当前显示的食材"""
        return self._current_ingredient


class RecognitionResultView(StyledView):
    """
    识别结果视图
    显示图像识别的结果，允许用户选择要添加的食材
    """
    
    # 回调名称常量
    CB_ON_CONFIRM = "on_confirm"
    CB_ON_CANCEL = "on_cancel"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._results: List[RecognitionResult] = []
        self._tree: Optional[ttk.Treeview] = None
        self._toplevel: Optional[tk.Toplevel] = None
    
    def create_dialog(self, parent: tk.Tk) -> tk.Toplevel:
        """
        创建对话框窗口
        
        Args:
            parent: 父窗口
        
        Returns:
            Toplevel对话框
        """
        self._toplevel = tk.Toplevel(parent)
        self._toplevel.title(messages.title_recognition_result)
        self._toplevel.geometry(f"{ui_config.dialog.add_edit_width}x400")
        self._toplevel.transient(parent)
        self._toplevel.grab_set()
        
        self._parent = self._toplevel
        self.create_ui()
        
        return self._toplevel
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.Frame(self._parent, padding="10")
        self._frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        self.create_label(
            self._frame, messages.title_recognition_result,
            style_name=self.STYLE_SUBTITLE
        ).pack(pady=10)
        
        # 结果列表
        self._create_result_list()
        
        # 提示文字
        self.create_label(
            self._frame, messages.instruction_recognition,
            style_name=self.STYLE_INFO
        ).pack(pady=5)
        
        # 按钮
        self._create_buttons()
    
    def _create_result_list(self):
        """创建结果列表"""
        columns = ('name', 'category', 'quantity', 'confidence')
        headings = ('食材名称', '分类', '数量', '置信度')
        widths = (150, 100, 100, 80)
        
        self._tree, tree_frame = self.create_scrollable_treeview(
            self._frame,
            columns=columns,
            headings=headings,
            widths=widths,
            height=10
        )
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 绑定双击事件切换选择
        self._tree.bind('<Double-1>', self._on_double_click)
    
    def _create_buttons(self):
        """创建按钮"""
        btn_frame = ttk.Frame(self._frame)
        btn_frame.pack(pady=10)
        
        self.create_button(
            btn_frame, messages.ui.btn_confirm_add,
            command=lambda: self._invoke_callback(self.CB_ON_CONFIRM),
            style_name=self.STYLE_PRIMARY_BTN
        ).pack(side=tk.LEFT, padx=5)
        
        self.create_button(
            btn_frame, messages.common.cancel,
            command=lambda: self._invoke_callback(self.CB_ON_CANCEL),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
    
    def _on_double_click(self, event):
        """双击切换选择状态"""
        selection = self._tree.selection()
        if not selection:
            return
        
        item_id = selection[0]
        try:
            idx = int(item_id)
            if 0 <= idx < len(self._results):
                self._results[idx].selected = not self._results[idx].selected
                
                # 更新显示颜色
                if self._results[idx].selected:
                    self._tree.item(item_id, tags=())
                else:
                    self._tree.item(item_id, tags=('deselected',))
                    self._tree.tag_configure('deselected', foreground=ui_config.color.text_secondary)
        except ValueError:
            pass
    
    # ==================== 公共方法 ====================
    
    def update_results(self, results: List[RecognitionResult]):
        """
        更新识别结果
        
        Args:
            results: 识别结果列表
        """
        self._results = results
        
        # 清空列表
        for item in self._tree.get_children():
            self._tree.delete(item)
        
        if not results:
            return
        
        # 添加新数据
        for i, result in enumerate(results):
            quantity_str = f"{result.quantity} {result.unit}"
            confidence_str = f"{result.confidence * 100:.0f}%"
            
            self._tree.insert(
                '', tk.END,
                values=(result.name, result.category, quantity_str, confidence_str),
                iid=str(i)
            )
    
    def get_selected_results(self) -> List[RecognitionResult]:
        """
        获取选中的结果
        """
        return [r for r in self._results if r.selected]
    
    def close(self):
        """关闭对话框"""
        if self._toplevel:
            self._toplevel.destroy()
            self._toplevel = None


class MarkUsedDialogView(StyledView):
    """
    标记已使用对话框视图
    """
    
    # 回调名称常量
    CB_ON_CONFIRM = "on_confirm"
    CB_ON_CANCEL = "on_cancel"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._quantity_var: Optional[tk.DoubleVar] = None
        self._toplevel: Optional[tk.Toplevel] = None
        self._current_ingredient: Optional[Ingredient] = None
    
    def create_dialog(self, parent: tk.Tk, ingredient: Ingredient) -> tk.Toplevel:
        """
        创建对话框
        """
        self._current_ingredient = ingredient
        
        self._toplevel = tk.Toplevel(parent)
        self._toplevel.title("标记已使用")
        self._toplevel.geometry("300x180")
        self._toplevel.transient(parent)
        self._toplevel.grab_set()
        
        self._parent = self._toplevel
        self.create_ui()
        
        return self._toplevel
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.Frame(self._parent, padding="20")
        self._frame.pack(fill=tk.BOTH, expand=True)
        
        if self._current_ingredient:
            # 显示食材名称
            self.create_label(
                self._frame, f"食材: {self._current_ingredient.name}",
                style_name=self.STYLE_INFO
            ).pack(pady=5)
            
            # 显示当前库存
            stock_text = messages.status.label_current_stock.format(
                quantity=self._current_ingredient.quantity,
                unit=self._current_ingredient.unit
            )
            self.create_label(
                self._frame, stock_text,
                style_name=self.STYLE_INFO
            ).pack(pady=5)
        
        # 数量输入
        input_frame = ttk.Frame(self._frame)
        input_frame.pack(pady=10)
        
        self.create_label(input_frame, messages.ui.label_usage_quantity).pack(side=tk.LEFT, padx=5)
        
        self._quantity_var = tk.DoubleVar(
            value=self._current_ingredient.quantity if self._current_ingredient else 1.0
        )
        
        max_val = self._current_ingredient.quantity if self._current_ingredient else 999
        ttk.Spinbox(
            input_frame,
            from_=0.1, to=max_val,
            increment=0.1,
            textvariable=self._quantity_var,
            width=10
        ).pack(side=tk.LEFT, padx=5)
        
        if self._current_ingredient:
            self.create_label(
                input_frame, self._current_ingredient.unit
            ).pack(side=tk.LEFT)
        
        # 按钮
        btn_frame = ttk.Frame(self._frame)
        btn_frame.pack(pady=10)
        
        self.create_button(
            btn_frame, messages.common.confirm,
            command=lambda: self._invoke_callback(self.CB_ON_CONFIRM),
            style_name=self.STYLE_PRIMARY_BTN
        ).pack(side=tk.LEFT, padx=5)
        
        self.create_button(
            btn_frame, messages.common.cancel,
            command=lambda: self._invoke_callback(self.CB_ON_CANCEL),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
    
    @property
    def quantity(self) -> float:
        """获取输入的数量"""
        return self._quantity_var.get() if self._quantity_var else 0.0
    
    def close(self):
        """关闭对话框"""
        if self._toplevel:
            self._toplevel.destroy()
            self._toplevel = None
