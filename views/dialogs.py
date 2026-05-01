"""
对话框视图
包含添加/编辑食材等对话框
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime

from views.base_view import StyledView
from config import ui_config, messages
from models.ingredient_model import Ingredient


class AddEditDialogView(StyledView):
    """
    添加/编辑食材对话框视图
    """
    
    # 回调名称常量
    CB_ON_SAVE = "on_save"
    CB_ON_CANCEL = "on_cancel"
    CB_ON_CATEGORY_CHANGE = "on_category_change"
    CB_ON_AUTO_EXPIRY = "on_auto_expiry"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._toplevel: Optional[tk.Toplevel] = None
        self._is_edit: bool = False
        self._current_ingredient: Optional[Ingredient] = None
        
        # 输入控件变量
        self._name_var: Optional[tk.StringVar] = None
        self._category_var: Optional[tk.StringVar] = None
        self._quantity_var: Optional[tk.DoubleVar] = None
        self._unit_var: Optional[tk.StringVar] = None
        self._purchase_date_var: Optional[tk.StringVar] = None
        self._expiry_date_var: Optional[tk.StringVar] = None
        self._storage_var: Optional[tk.StringVar] = None
        self._notes_text: Optional[tk.Text] = None
    
    def create_dialog(self, parent: tk.Tk, 
                      ingredient: Optional[Ingredient] = None,
                      categories: List[str] = None) -> tk.Toplevel:
        """
        创建对话框
        
        Args:
            parent: 父窗口
            ingredient: 食材对象（编辑模式时传入）
            categories: 分类列表
        
        Returns:
            Toplevel对话框
        """
        self._current_ingredient = ingredient
        self._is_edit = ingredient is not None
        
        title = "编辑食材" if self._is_edit else "添加食材"
        
        self._toplevel = tk.Toplevel(parent)
        self._toplevel.title(title)
        self._toplevel.geometry(
            f"{ui_config.dialog.add_edit_width}x{ui_config.dialog.add_edit_height}"
        )
        self._toplevel.transient(parent)
        self._toplevel.grab_set()
        
        self._parent = self._toplevel
        self.create_ui()
        
        # 填充数据（编辑模式）
        if self._is_edit and ingredient:
            self._fill_data(ingredient)
        
        # 设置分类列表
        if categories:
            self._update_categories(categories)
        
        return self._toplevel
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.Frame(self._parent, padding="20")
        self._frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建各个输入区域
        self._create_name_field()
        self._create_category_field()
        self._create_quantity_field()
        self._create_date_fields()
        self._create_storage_field()
        self._create_notes_field()
        self._create_required_label()
        self._create_buttons()
    
    def _create_name_field(self):
        """创建名称输入"""
        self.create_label(self._frame, messages.ui.label_name).grid(
            row=0, column=0, sticky=tk.W, pady=5
        )
        
        self._name_var = tk.StringVar()
        ttk.Entry(self._frame, textvariable=self._name_var, width=30).grid(
            row=0, column=1, sticky=tk.W, pady=5
        )
    
    def _create_category_field(self):
        """创建分类选择"""
        self.create_label(self._frame, messages.ui.label_category_edit).grid(
            row=1, column=0, sticky=tk.W, pady=5
        )
        
        self._category_var = tk.StringVar()
        category_combo = ttk.Combobox(
            self._frame,
            textvariable=self._category_var,
            state='readonly',
            width=28
        )
        category_combo.grid(row=1, column=1, sticky=tk.W, pady=5)
        
        # 绑定分类变化事件
        category_combo.bind(
            '<<ComboboxSelected>>',
            lambda e: self._invoke_callback(self.CB_ON_CATEGORY_CHANGE, self._category_var.get())
        )
    
    def _create_quantity_field(self):
        """创建数量输入"""
        self.create_label(self._frame, messages.ui.label_quantity).grid(
            row=2, column=0, sticky=tk.W, pady=5
        )
        
        qty_frame = ttk.Frame(self._frame)
        qty_frame.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        self._quantity_var = tk.DoubleVar(value=1.0)
        ttk.Spinbox(
            qty_frame,
            from_=0.1, to=999,
            increment=0.1,
            textvariable=self._quantity_var,
            width=10
        ).pack(side=tk.LEFT)
        
        self.create_label(qty_frame, messages.ui.label_unit).pack(side=tk.LEFT, padx=5)
        
        self._unit_var = tk.StringVar(value="个")
        ttk.Combobox(
            qty_frame,
            textvariable=self._unit_var,
            values=messages.ui.unit_options,
            state='readonly',
            width=8
        ).pack(side=tk.LEFT)
    
    def _create_date_fields(self):
        """创建日期输入"""
        # 购买日期
        self.create_label(self._frame, messages.ui.label_purchase_date).grid(
            row=3, column=0, sticky=tk.W, pady=5
        )
        
        self._purchase_date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        ttk.Entry(self._frame, textvariable=self._purchase_date_var, width=30).grid(
            row=3, column=1, sticky=tk.W, pady=5
        )
        
        # 保质期截止
        self.create_label(self._frame, messages.ui.label_expiry_date).grid(
            row=4, column=0, sticky=tk.W, pady=5
        )
        
        expiry_frame = ttk.Frame(self._frame)
        expiry_frame.grid(row=4, column=1, sticky=tk.W, pady=5)
        
        self._expiry_date_var = tk.StringVar()
        ttk.Entry(expiry_frame, textvariable=self._expiry_date_var, width=20).pack(side=tk.LEFT)
        
        self.create_button(
            expiry_frame, messages.ui.label_auto_calculate,
            command=lambda: self._invoke_callback(self.CB_ON_AUTO_EXPIRY),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
    
    def _create_storage_field(self):
        """创建存储位置选择"""
        self.create_label(self._frame, messages.ui.label_storage).grid(
            row=5, column=0, sticky=tk.NW, pady=5
        )
        
        self._storage_var = tk.StringVar()
        ttk.Combobox(
            self._frame,
            textvariable=self._storage_var,
            values=messages.ui.storage_options,
            state='readonly',
            width=28
        ).grid(row=5, column=1, sticky=tk.W, pady=5)
    
    def _create_notes_field(self):
        """创建备注输入"""
        self.create_label(self._frame, messages.ui.label_notes).grid(
            row=6, column=0, sticky=tk.NW, pady=5
        )
        
        self._notes_text = tk.Text(
            self._frame,
            width=30, height=3,
            font=(ui_config.font.default_family, ui_config.font.small_size)
        )
        self._notes_text.grid(row=6, column=1, sticky=tk.W, pady=5)
    
    def _create_required_label(self):
        """创建必填项提示"""
        self.create_label(
            self._frame, messages.ui.label_required,
            style_name=self.STYLE_INFO
        ).grid(row=7, column=0, columnspan=2, sticky=tk.W, pady=10)
    
    def _create_buttons(self):
        """创建按钮"""
        btn_frame = ttk.Frame(self._frame)
        btn_frame.grid(row=8, column=0, columnspan=2, pady=10)
        
        self.create_button(
            btn_frame, messages.common.save,
            command=lambda: self._invoke_callback(self.CB_ON_SAVE),
            style_name=self.STYLE_PRIMARY_BTN
        ).pack(side=tk.LEFT, padx=10)
        
        self.create_button(
            btn_frame, messages.common.cancel,
            command=lambda: self._invoke_callback(self.CB_ON_CANCEL),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=10)
    
    def _fill_data(self, ingredient: Ingredient):
        """填充编辑数据"""
        if self._name_var:
            self._name_var.set(ingredient.name)
        
        if self._category_var:
            self._category_var.set(ingredient.category)
        
        if self._quantity_var:
            self._quantity_var.set(ingredient.quantity)
        
        if self._unit_var:
            self._unit_var.set(ingredient.unit)
        
        if self._purchase_date_var:
            self._purchase_date_var.set(ingredient.purchase_date or "")
        
        if self._expiry_date_var:
            self._expiry_date_var.set(ingredient.expiry_date or "")
        
        if self._storage_var:
            self._storage_var.set(ingredient.storage_location or "")
        
        if self._notes_text and ingredient.notes:
            self._notes_text.delete(1.0, tk.END)
            self._notes_text.insert(tk.END, ingredient.notes)
    
    def _update_categories(self, categories: List[str]):
        """更新分类列表"""
        # 找到分类combobox并更新
        for widget in self._frame.winfo_children():
            if isinstance(widget, ttk.Combobox):
                # 检查是否是分类combobox
                if widget['textvariable'] == str(self._category_var):
                    widget['values'] = categories
                    break
    
    # ==================== 公共方法 ====================
    
    def get_ingredient_data(self) -> Dict[str, Any]:
        """
        获取输入的食材数据
        
        Returns:
            食材数据字典
        """
        data = {
            'name': self._name_var.get().strip() if self._name_var else "",
            'category': self._category_var.get() if self._category_var else "",
            'quantity': self._quantity_var.get() if self._quantity_var else 1.0,
            'unit': self._unit_var.get() if self._unit_var else "个",
            'purchase_date': self._purchase_date_var.get() if self._purchase_date_var else "",
            'expiry_date': self._expiry_date_var.get() if self._expiry_date_var else "",
            'storage_location': self._storage_var.get() if self._storage_var else "",
            'notes': self._notes_text.get(1.0, tk.END).strip() if self._notes_text else "",
        }
        
        # 编辑模式时包含ID
        if self._is_edit and self._current_ingredient:
            data['id'] = self._current_ingredient.id
        
        return data
    
    def set_expiry_date(self, date: str):
        """设置保质期截止日期"""
        if self._expiry_date_var:
            self._expiry_date_var.set(date)
    
    @property
    def current_category(self) -> str:
        """获取当前选择的分类"""
        return self._category_var.get() if self._category_var else ""
    
    @property
    def purchase_date(self) -> str:
        """获取购买日期"""
        return self._purchase_date_var.get() if self._purchase_date_var else ""
    
    @property
    def is_edit_mode(self) -> bool:
        """是否为编辑模式"""
        return self._is_edit
    
    def close(self):
        """关闭对话框"""
        if self._toplevel:
            self._toplevel.destroy()
            self._toplevel = None


class AboutDialogView(StyledView):
    """
    关于对话框视图
    """
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._toplevel: Optional[tk.Toplevel] = None
    
    def show(self, parent: tk.Tk):
        """显示关于对话框"""
        # 使用标准messagebox
        from tkinter import messagebox
        messagebox.showinfo(
            messages.title.about,
            messages.about.app_info
        )
