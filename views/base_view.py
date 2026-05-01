"""
基础视图类
提供视图的通用功能
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Any, Optional, Callable, List
from abc import ABC, abstractmethod

from config import ui_config, messages


class BaseView(ABC):
    """
    视图基类
    所有视图都应该继承此类
    """
    
    def __init__(self, parent: tk.Widget = None):
        """
        构造函数
        
        Args:
            parent: 父组件
        """
        self._parent = parent
        self._frame: Optional[ttk.Frame] = None
        self._callbacks: Dict[str, Callable] = {}
        
        # 子视图字典
        self._child_views: Dict[str, 'BaseView'] = {}
    
    @property
    def frame(self) -> ttk.Frame:
        """获取主框架"""
        if self._frame is None:
            raise RuntimeError("视图尚未初始化")
        return self._frame
    
    def register_callback(self, name: str, callback: Callable):
        """
        注册回调函数
        控制器通过此方法将业务逻辑回调注入视图
        """
        self._callbacks[name] = callback
    
    def _invoke_callback(self, name: str, *args, **kwargs) -> Any:
        """
        调用回调函数
        视图通过此方法触发控制器的业务逻辑
        """
        if name in self._callbacks:
            return self._callbacks[name](*args, **kwargs)
        return None
    
    @abstractmethod
    def create_ui(self):
        """
        创建UI组件
        子类必须实现此方法
        """
        pass
    
    def show_message(self, message: str, title: str = "", msg_type: str = "info"):
        """
        显示消息框
        
        Args:
            message: 消息内容
            title: 标题
            msg_type: 消息类型: info, warning, error, question
        """
        if msg_type == "info":
            messagebox.showinfo(title or messages.common.ok, message)
        elif msg_type == "warning":
            messagebox.showwarning(title or "警告", message)
        elif msg_type == "error":
            messagebox.showerror(title or "错误", message)
        elif msg_type == "question":
            return messagebox.askyesno(title or "确认", message)
        return None
    
    def show_confirm_dialog(self, message: str, title: str = "") -> bool:
        """
        显示确认对话框
        """
        return self.show_message(message, title, "question") == True


class StyledView(BaseView):
    """
    带样式的视图基类
    提供样式配置功能
    """
    
    # 样式名称常量（从配置文件获取）
    STYLE_TITLE = ui_config.style.title_label
    STYLE_SUBTITLE = ui_config.style.subtitle_label
    STYLE_INFO = ui_config.style.info_label
    STYLE_WARNING = ui_config.style.warning_label
    STYLE_SUCCESS = ui_config.style.success_label
    
    STYLE_ACTION_BTN = ui_config.style.action_button
    STYLE_PRIMARY_BTN = ui_config.style.primary_button
    STYLE_DANGER_BTN = ui_config.style.danger_button
    
    def configure_styles(self):
        """
        配置ttk样式
        应该在创建UI之前调用
        """
        style = ttk.Style()
        
        # 配置标签样式
        style.configure(self.STYLE_TITLE, 
                       font=(ui_config.font.default_family, ui_config.font.title_size, 'bold'))
        style.configure(self.STYLE_SUBTITLE, 
                       font=(ui_config.font.default_family, ui_config.font.subtitle_size, 'bold'))
        style.configure(self.STYLE_INFO, 
                       font=(ui_config.font.default_family, ui_config.font.default_size))
        style.configure(self.STYLE_WARNING, 
                       font=(ui_config.font.default_family, ui_config.font.default_size, 'bold'),
                       foreground=ui_config.color.danger)
        style.configure(self.STYLE_SUCCESS, 
                       font=(ui_config.font.default_family, ui_config.font.default_size, 'bold'),
                       foreground=ui_config.color.success)
        
        # 配置按钮样式
        style.configure(self.STYLE_ACTION_BTN, 
                       font=(ui_config.font.default_family, ui_config.font.default_size),
                       padding=5)
        style.configure(self.STYLE_PRIMARY_BTN, 
                       font=(ui_config.font.default_family, ui_config.font.default_size, 'bold'),
                       padding=5)
        style.configure(self.STYLE_DANGER_BTN, 
                       font=(ui_config.font.default_family, ui_config.font.default_size),
                       padding=5,
                       foreground=ui_config.color.danger)
    
    def create_label(self, parent: tk.Widget, text: str, 
                    style_name: str = None, **kwargs) -> ttk.Label:
        """
        创建标签的便捷方法
        """
        label_kwargs = {'text': text}
        if style_name:
            label_kwargs['style'] = style_name
        label_kwargs.update(kwargs)
        return ttk.Label(parent, **label_kwargs)
    
    def create_button(self, parent: tk.Widget, text: str, 
                      command: Callable = None,
                      style_name: str = None, **kwargs) -> ttk.Button:
        """
        创建按钮的便捷方法
        """
        btn_kwargs = {'text': text}
        if command:
            btn_kwargs['command'] = command
        if style_name:
            btn_kwargs['style'] = style_name
        btn_kwargs.update(kwargs)
        return ttk.Button(parent, **btn_kwargs)
    
    def create_treeview(self, parent: tk.Widget, 
                        columns: tuple,
                        headings: tuple,
                        widths: tuple = None,
                        height: int = 15,
                        **kwargs) -> ttk.Treeview:
        """
        创建Treeview的便捷方法
        """
        tree = ttk.Treeview(parent, columns=columns, show='headings', height=height, **kwargs)
        
        # 设置列标题
        for col, heading in zip(columns, headings):
            tree.heading(col, text=heading)
        
        # 设置列宽
        if widths:
            for col, width in zip(columns, widths):
                tree.column(col, width=width)
        
        return tree
    
    def create_scrollable_treeview(self, parent: tk.Widget,
                                    columns: tuple,
                                    headings: tuple,
                                    widths: tuple = None,
                                    height: int = 15) -> tuple:
        """
        创建带滚动条的Treeview
        返回 (treeview, frame)
        """
        frame = ttk.Frame(parent)
        
        tree = self.create_treeview(frame, columns, headings, widths, height)
        
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        return tree, frame
