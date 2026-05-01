"""
食谱推荐视图
显示食谱推荐和详情
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Dict, Any, Optional, Callable

from views.base_view import StyledView
from config import ui_config, messages
from models.recipe_model import Recipe, RecipeRecommendation


class RecipeView(StyledView):
    """
    食谱推荐视图
    """
    
    # 回调名称常量
    CB_ON_REFRESH = "on_refresh"
    CB_ON_SELECT = "on_select"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._recommendations: List[RecipeRecommendation] = []
        self._selected_id: Optional[int] = None
        self._tree: Optional[ttk.Treeview] = None
        self._match_label: Optional[ttk.Label] = None
        self._ingredients_text: Optional[tk.Text] = None
        self._steps_text: Optional[tk.Text] = None
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.Frame(self._parent, padding="10")
        
        # 标题栏
        self._create_header()
        
        # 食谱列表
        self._create_recipe_list()
        
        # 食谱详情
        self._create_recipe_detail()
    
    def _create_header(self):
        """创建标题栏"""
        header = ttk.Frame(self._frame)
        header.pack(fill=tk.X, pady=(0, 10))
        
        self.create_label(
            header, messages.title.recipe_recommendation,
            style_name=self.STYLE_SUBTITLE
        ).pack(side=tk.LEFT)
        
        self.create_button(
            header, messages.ui.btn_refresh_recommendation,
            command=lambda: self._invoke_callback(self.CB_ON_REFRESH),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.RIGHT)
    
    def _create_recipe_list(self):
        """创建食谱列表"""
        list_frame = ttk.LabelFrame(
            self._frame,
            text=messages.title.recommended_recipes,
            padding="5"
        )
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        self._tree, tree_frame = self.create_scrollable_treeview(
            list_frame,
            columns=ui_config.treeview.recipe_columns,
            headings=ui_config.treeview.recipe_headings,
            widths=ui_config.treeview.recipe_widths,
            height=10
        )
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        # 绑定选择事件
        self._tree.bind('<<TreeviewSelect>>', self._on_select)
    
    def _create_recipe_detail(self):
        """创建食谱详情区域"""
        detail_frame = ttk.LabelFrame(
            self._frame,
            text=messages.title.recipe_detail,
            padding="5"
        )
        detail_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # 匹配状态
        match_frame = ttk.Frame(detail_frame)
        match_frame.pack(fill=tk.X, pady=(0, 5))
        
        self._match_label = self.create_label(
            match_frame, messages.status.select_recipe,
            style_name=self.STYLE_INFO
        )
        self._match_label.pack(anchor=tk.W)
        
        # 食材列表
        ingredients_frame = ttk.LabelFrame(
            detail_frame,
            text=messages.title.required_ingredients,
            padding="5"
        )
        ingredients_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        self._ingredients_text = tk.Text(
            ingredients_frame,
            height=5,
            wrap=tk.WORD,
            font=(ui_config.font.default_family, ui_config.font.small_size)
        )
        self._ingredients_text.pack(fill=tk.BOTH, expand=True)
        
        # 配置标签颜色
        self._ingredients_text.tag_configure('available', foreground=ui_config.color.success)
        self._ingredients_text.tag_configure('missing', foreground=ui_config.color.danger)
        
        # 烹饪步骤
        steps_frame = ttk.LabelFrame(
            detail_frame,
            text=messages.title.cooking_steps,
            padding="5"
        )
        steps_frame.pack(fill=tk.BOTH, expand=True)
        
        self._steps_text = tk.Text(
            steps_frame,
            height=8,
            wrap=tk.WORD,
            font=(ui_config.font.default_family, ui_config.font.small_size)
        )
        self._steps_text.pack(fill=tk.BOTH, expand=True)
    
    def _on_select(self, event):
        """选择事件"""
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
    
    def update_recommendations(self, recommendations: List[RecipeRecommendation]):
        """
        更新推荐列表
        
        Args:
            recommendations: 推荐列表
        """
        self._recommendations = recommendations
        
        # 清空列表
        for item in self._tree.get_children():
            self._tree.delete(item)
        
        if not recommendations:
            # 显示提示
            self._tree.insert(
                '', tk.END,
                values=("暂无推荐，请先添加食材", "", "", "", "")
            )
            return
        
        # 添加新数据
        for rec in recommendations:
            recipe = rec.recipe
            cook_time_str = f"{recipe.cook_time}分钟" if recipe.cook_time > 0 else "-"
            
            self._tree.insert(
                '', tk.END,
                values=(
                    recipe.name,
                    recipe.category,
                    recipe.difficulty,
                    cook_time_str,
                    rec.match_percentage
                ),
                iid=str(recipe.id)
            )
    
    def update_detail(self, recommendation: Optional[RecipeRecommendation]):
        """
        更新详情显示
        
        Args:
            recommendation: 推荐结果，为None时清空显示
        """
        # 清空文本框
        if self._ingredients_text:
            self._ingredients_text.delete(1.0, tk.END)
        if self._steps_text:
            self._steps_text.delete(1.0, tk.END)
        
        if recommendation is None:
            if self._match_label:
                self._match_label.config(text=messages.status.select_recipe)
            return
        
        recipe = recommendation.recipe
        
        # 更新匹配状态
        if self._match_label:
            available = len(recommendation.available_ingredients)
            missing = len(recommendation.missing_ingredients)
            total = available + missing
            
            if missing == 0:
                match_text = messages.status.ingredients_complete.format(
                    available=available, total=total
                )
            else:
                match_text = messages.status.ingredients_missing.format(
                    missing=missing, available=available, total=total
                )
            self._match_label.config(text=match_text)
        
        # 更新食材列表
        if self._ingredients_text:
            # 已有食材
            if recommendation.available_ingredients:
                self._ingredients_text.insert(tk.END, "✅ 已有食材:\n", 'available')
                for ing in recommendation.available_ingredients:
                    line = self._format_ingredient_line(ing)
                    self._ingredients_text.insert(tk.END, f"  • {line}\n")
            
            # 缺少食材
            if recommendation.missing_ingredients:
                if recommendation.available_ingredients:
                    self._ingredients_text.insert(tk.END, "\n")
                self._ingredients_text.insert(tk.END, "❌ 缺少食材:\n", 'missing')
                for ing in recommendation.missing_ingredients:
                    line = self._format_ingredient_line(ing)
                    self._ingredients_text.insert(tk.END, f"  • {line}\n")
        
        # 更新烹饪步骤
        if self._steps_text:
            if not recipe.instructions:
                self._steps_text.insert(tk.END, "暂无详细步骤")
            else:
                for i, step in enumerate(recipe.instructions, 1):
                    self._steps_text.insert(tk.END, f"{i}. {step}\n\n")
    
    def _format_ingredient_line(self, ingredient: Dict[str, str]) -> str:
        """格式化食材行"""
        name = ingredient.get('name', '')
        qty = ingredient.get('quantity', '')
        unit = ingredient.get('unit', '')
        
        line = name
        if qty:
            line += f" {qty}"
        if unit:
            line += f" {unit}"
        
        return line
    
    @property
    def selected_recipe_id(self) -> Optional[int]:
        """获取选中的食谱ID"""
        return self._selected_id
    
    def get_recommendation_by_id(self, recipe_id: int) -> Optional[RecipeRecommendation]:
        """
        根据ID获取推荐结果
        """
        for rec in self._recommendations:
            if rec.recipe.id == recipe_id:
                return rec
        return None
