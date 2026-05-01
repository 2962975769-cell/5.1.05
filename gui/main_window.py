import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
from typing import Optional, List
from config import Config
from database.db_manager import DatabaseManager
from image_recognition.food_recognizer import FoodRecognizer
from utils.expiry_manager import ExpiryManager, ExpiryStatus
from recipe.recipe_recommender import RecipeRecommender
from analytics.consumption_analyzer import ConsumptionAnalyzer

class MainWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("智能冰箱管家")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # 初始化管理器
        self.db = DatabaseManager()
        self.food_recognizer = FoodRecognizer()
        self.expiry_manager = ExpiryManager()
        self.recipe_recommender = RecipeRecommender()
        self.analyzer = ConsumptionAnalyzer()
        
        # 当前选中的食材ID
        self.selected_ingredient_id: Optional[int] = None
        
        # 配置样式
        self._configure_styles()
        
        # 创建界面
        self._create_menu()
        self._create_main_layout()
        
        # 检查过期预警
        self._check_expiry_alerts()
        
        # 刷新数据
        self._refresh_ingredient_list()
    
    def _configure_styles(self):
        """配置ttk样式"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # 配置标签样式
        style.configure('Title.TLabel', font=('微软雅黑', 14, 'bold'))
        style.configure('Subtitle.TLabel', font=('微软雅黑', 11, 'bold'))
        style.configure('Info.TLabel', font=('微软雅黑', 10))
        style.configure('Warning.TLabel', font=('微软雅黑', 10, 'bold'), foreground='#E74C3C')
        style.configure('Success.TLabel', font=('微软雅黑', 10, 'bold'), foreground='#27AE60')
        
        # 配置按钮样式
        style.configure('Action.TButton', font=('微软雅黑', 10), padding=5)
        style.configure('Primary.TButton', font=('微软雅黑', 10, 'bold'), padding=5)
        style.configure('Danger.TButton', font=('微软雅黑', 10), padding=5, foreground='#E74C3C')
    
    def _create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="刷新数据", command=self._refresh_all)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        # 工具菜单
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tools_menu)
        tools_menu.add_command(label="拍照识别食材", command=self._open_camera_recognition)
        tools_menu.add_command(label="从图片识别食材", command=self._open_image_recognition)
        tools_menu.add_separator()
        tools_menu.add_command(label="生成月度报告", command=self._generate_monthly_report)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self._show_about)
    
    def _create_main_layout(self):
        """创建主布局"""
        # 主容器
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部标题栏
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(header_frame, text="🧊 智能冰箱管家", style='Title.TLabel')
        title_label.pack(side=tk.LEFT)
        
        # 预警提示区
        self.alert_frame = ttk.LabelFrame(header_frame, text="⚠️ 预警提示", padding="5")
        self.alert_frame.pack(side=tk.RIGHT, padx=10)
        
        self.alert_label = ttk.Label(self.alert_frame, text="检查中...", style='Info.TLabel')
        self.alert_label.pack()
        
        # 中间内容区（分为左右两部分）
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：食材列表
        left_frame = ttk.LabelFrame(content_frame, text="📋 食材库存", padding="5")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # 工具栏
        toolbar_frame = ttk.Frame(left_frame)
        toolbar_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(toolbar_frame, text="➕ 添加", command=self._open_add_dialog, 
                  style='Action.TButton').pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar_frame, text="📷 拍照识别", command=self._open_camera_recognition,
                  style='Action.TButton').pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar_frame, text="🖼️ 图片识别", command=self._open_image_recognition,
                  style='Action.TButton').pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar_frame, text="🔄 刷新", command=self._refresh_ingredient_list,
                  style='Action.TButton').pack(side=tk.LEFT, padx=2)
        
        # 筛选和排序
        filter_frame = ttk.Frame(left_frame)
        filter_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(filter_frame, text="分类:").pack(side=tk.LEFT, padx=2)
        self.category_var = tk.StringVar(value="全部")
        categories = ["全部"] + Config.get_all_categories()
        self.category_combo = ttk.Combobox(filter_frame, textvariable=self.category_var,
                                            values=categories, state='readonly', width=12)
        self.category_combo.pack(side=tk.LEFT, padx=2)
        self.category_combo.bind('<<ComboboxSelected>>', lambda e: self._refresh_ingredient_list())
        
        ttk.Label(filter_frame, text="排序:").pack(side=tk.LEFT, padx=(10, 2))
        self.sort_var = tk.StringVar(value="保质期")
        sort_options = ["保质期", "名称", "分类", "数量", "购买日期"]
        self.sort_combo = ttk.Combobox(filter_frame, textvariable=self.sort_var,
                                        values=sort_options, state='readonly', width=10)
        self.sort_combo.pack(side=tk.LEFT, padx=2)
        self.sort_combo.bind('<<ComboboxSelected>>', lambda e: self._refresh_ingredient_list())
        
        # 食材列表
        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Treeview
        columns = ('name', 'category', 'quantity', 'expiry', 'status')
        self.ingredient_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        # 设置列标题
        self.ingredient_tree.heading('name', text='食材名称')
        self.ingredient_tree.heading('category', text='分类')
        self.ingredient_tree.heading('quantity', text='数量')
        self.ingredient_tree.heading('expiry', text='保质期')
        self.ingredient_tree.heading('status', text='状态')
        
        # 设置列宽
        self.ingredient_tree.column('name', width=150)
        self.ingredient_tree.column('category', width=100)
        self.ingredient_tree.column('quantity', width=80)
        self.ingredient_tree.column('expiry', width=100)
        self.ingredient_tree.column('status', width=100)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.ingredient_tree.yview)
        self.ingredient_tree.configure(yscrollcommand=scrollbar.set)
        
        self.ingredient_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定选择事件
        self.ingredient_tree.bind('<<TreeviewSelect>>', self._on_ingredient_select)
        
        # 右侧：详情和功能区（使用Notebook）
        right_frame = ttk.Frame(content_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # 标签页1：食材详情
        self.detail_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.detail_frame, text="📝 食材详情")
        self._create_detail_tab()
        
        # 标签页2：食谱推荐
        self.recipe_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.recipe_frame, text="🍳 食谱推荐")
        self._create_recipe_tab()
        
        # 标签页3：数据分析
        self.analytics_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.analytics_frame, text="📊 数据分析")
        self._create_analytics_tab()
    
    def _create_detail_tab(self):
        """创建食材详情标签页"""
        # 标题
        ttk.Label(self.detail_frame, text="食材详细信息", style='Subtitle.TLabel').pack(anchor=tk.W, pady=(0, 10))
        
        # 详情显示区
        info_frame = ttk.LabelFrame(self.detail_frame, text="基本信息", padding="10")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 使用网格布局
        self.detail_labels = {}
        fields = [
            ('name', '名称'),
            ('category', '分类'),
            ('quantity', '数量'),
            ('purchase_date', '购买日期'),
            ('expiry_date', '保质期截止'),
            ('storage_location', '存储位置'),
            ('notes', '备注')
        ]
        
        for i, (key, label) in enumerate(fields):
            row = i // 2
            col = (i % 2) * 2
            
            ttk.Label(info_frame, text=f"{label}:", style='Info.TLabel').grid(
                row=row, column=col, sticky=tk.W, padx=5, pady=3
            )
            self.detail_labels[key] = ttk.Label(info_frame, text="-", style='Info.TLabel')
            self.detail_labels[key].grid(row=row, column=col+1, sticky=tk.W, padx=5, pady=3)
        
        # 状态显示
        status_frame = ttk.LabelFrame(self.detail_frame, text="过期状态", padding="10")
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_value_label = ttk.Label(status_frame, text="未选择食材", style='Info.TLabel')
        self.status_value_label.pack()
        
        # 操作按钮
        action_frame = ttk.Frame(self.detail_frame)
        action_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(action_frame, text="✏️ 编辑", command=self._open_edit_dialog,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="🗑️ 删除", command=self._delete_ingredient,
                  style='Danger.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="✅ 标记已使用", command=self._mark_as_used,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
    
    def _create_recipe_tab(self):
        """创建食谱推荐标签页"""
        # 标题和刷新按钮
        header_frame = ttk.Frame(self.recipe_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(header_frame, text="根据现有食材推荐", style='Subtitle.TLabel').pack(side=tk.LEFT)
        ttk.Button(header_frame, text="🔄 刷新推荐", command=self._refresh_recipe_recommendations,
                  style='Action.TButton').pack(side=tk.RIGHT)
        
        # 食谱列表
        list_frame = ttk.LabelFrame(self.recipe_frame, text="推荐食谱", padding="5")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ('name', 'category', 'difficulty', 'cook_time', 'match_score')
        self.recipe_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=10)
        
        self.recipe_tree.heading('name', text='食谱名称')
        self.recipe_tree.heading('category', text='分类')
        self.recipe_tree.heading('difficulty', text='难度')
        self.recipe_tree.heading('cook_time', text='烹饪时间')
        self.recipe_tree.heading('match_score', text='匹配度')
        
        self.recipe_tree.column('name', width=150)
        self.recipe_tree.column('category', width=80)
        self.recipe_tree.column('difficulty', width=60)
        self.recipe_tree.column('cook_time', width=80)
        self.recipe_tree.column('match_score', width=60)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.recipe_tree.yview)
        self.recipe_tree.configure(yscrollcommand=scrollbar.set)
        
        self.recipe_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.recipe_tree.bind('<<TreeviewSelect>>', self._on_recipe_select)
        
        # 食谱详情区
        detail_frame = ttk.LabelFrame(self.recipe_frame, text="食谱详情", padding="5")
        detail_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # 食材匹配情况
        match_frame = ttk.Frame(detail_frame)
        match_frame.pack(fill=tk.X, pady=(0, 5))
        
        self.recipe_match_label = ttk.Label(match_frame, text="选择一个食谱查看详情", style='Info.TLabel')
        self.recipe_match_label.pack(anchor=tk.W)
        
        # 食材列表
        ingredients_frame = ttk.LabelFrame(detail_frame, text="所需食材", padding="5")
        ingredients_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        self.recipe_ingredients_text = tk.Text(ingredients_frame, height=5, wrap=tk.WORD, font=('微软雅黑', 9))
        self.recipe_ingredients_text.pack(fill=tk.BOTH, expand=True)
        
        # 烹饪步骤
        steps_frame = ttk.LabelFrame(detail_frame, text="烹饪步骤", padding="5")
        steps_frame.pack(fill=tk.BOTH, expand=True)
        
        self.recipe_steps_text = tk.Text(steps_frame, height=8, wrap=tk.WORD, font=('微软雅黑', 9))
        self.recipe_steps_text.pack(fill=tk.BOTH, expand=True)
    
    def _create_analytics_tab(self):
        """创建数据分析标签页"""
        # 标题
        ttk.Label(self.analytics_frame, text="消耗分析与采购建议", style='Subtitle.TLabel').pack(anchor=tk.W, pady=(0, 10))
        
        # 统计摘要
        summary_frame = ttk.LabelFrame(self.analytics_frame, text="统计摘要（最近30天）", padding="10")
        summary_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.stats_labels = {}
        stats_fields = [
            ('total_consumptions', '总消耗次数'),
            ('total_ingredients_used', '总消耗食材量'),
            ('average_daily', '平均日消耗量'),
            ('expired_count', '过期食材数')
        ]
        
        for i, (key, label) in enumerate(stats_fields):
            frame = ttk.Frame(summary_frame)
            frame.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
            
            ttk.Label(frame, text=label, style='Info.TLabel').pack()
            self.stats_labels[key] = ttk.Label(frame, text="-", style='Subtitle.TLabel')
            self.stats_labels[key].pack()
        
        # 热门食材
        top_frame = ttk.LabelFrame(self.analytics_frame, text="最常消耗的食材", padding="10")
        top_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.top_ingredients_text = tk.Text(top_frame, height=6, wrap=tk.WORD, font=('微软雅黑', 9))
        self.top_ingredients_text.pack(fill=tk.BOTH, expand=True)
        
        # 采购建议
        suggestion_frame = ttk.LabelFrame(self.analytics_frame, text="采购建议", padding="10")
        suggestion_frame.pack(fill=tk.BOTH, expand=True)
        
        self.suggestions_text = tk.Text(suggestion_frame, height=8, wrap=tk.WORD, font=('微软雅黑', 9))
        self.suggestions_text.pack(fill=tk.BOTH, expand=True)
        
        # 刷新按钮
        btn_frame = ttk.Frame(self.analytics_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(btn_frame, text="🔄 刷新数据", command=self._refresh_analytics,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📄 生成月度报告", command=self._generate_monthly_report,
                  style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="⚠️ 浪费分析", command=self._show_waste_analysis,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
    
    def _check_expiry_alerts(self):
        """检查过期预警"""
        alerts = self.expiry_manager.get_expiring_alerts(include_expired=True)
        
        if not alerts:
            self.alert_label.config(text="✅ 所有食材状态良好", style='Success.TLabel')
            return
        
        expired_count = sum(1 for a in alerts if a.status == ExpiryStatus.EXPIRED)
        critical_count = sum(1 for a in alerts if a.status == ExpiryStatus.CRITICAL)
        warning_count = sum(1 for a in alerts if a.status == ExpiryStatus.WARNING)
        
        messages = []
        if expired_count > 0:
            messages.append(f"{expired_count}种已过期")
        if critical_count > 0:
            messages.append(f"{critical_count}种即将过期")
        if warning_count > 0:
            messages.append(f"{warning_count}种临期")
        
        alert_text = "⚠️ " + "，".join(messages)
        self.alert_label.config(text=alert_text, style='Warning.TLabel')
    
    def _refresh_ingredient_list(self):
        """刷新食材列表"""
        # 清空当前列表
        for item in self.ingredient_tree.get_children():
            self.ingredient_tree.delete(item)
        
        # 获取筛选条件
        category = self.category_var.get()
        if category == "全部":
            category = None
        
        # 获取排序条件
        sort_map = {
            "保质期": "expiry_date",
            "名称": "name",
            "分类": "category",
            "数量": "quantity",
            "购买日期": "purchase_date"
        }
        sort_by = sort_map.get(self.sort_var.get(), "expiry_date")
        
        # 获取食材列表
        ingredients = self.db.get_all_ingredients(
            category=category,
            sort_by=sort_by,
            ascending=True
        )
        
        # 添加到列表
        for ing in ingredients:
            alert = self.expiry_manager.check_expiry_status(ing)
            
            # 格式化显示
            quantity_str = f"{ing['quantity']} {ing['unit']}"
            expiry_str = ing['expiry_date']
            
            if alert.days_remaining < 0:
                status_str = f"已过期{abs(alert.days_remaining)}天"
            else:
                status_str = f"剩余{alert.days_remaining}天"
            
            # 添加到treeview
            item = self.ingredient_tree.insert('', tk.END, values=(
                ing['name'],
                ing['category'],
                quantity_str,
                expiry_str,
                status_str
            ), iid=str(ing['id']))
            
            # 设置颜色
            color = self.expiry_manager.get_status_color(alert.status)
            self.ingredient_tree.tag_configure(str(ing['id']), foreground=color)
            self.ingredient_tree.item(item, tags=(str(ing['id']),))
        
        # 更新预警
        self._check_expiry_alerts()
    
    def _refresh_recipe_recommendations(self):
        """刷新食谱推荐"""
        # 清空列表
        for item in self.recipe_tree.get_children():
            self.recipe_tree.delete(item)
        
        # 获取推荐
        recommendations = self.recipe_recommender.recommend_recipes(max_results=10)
        
        if not recommendations:
            # 显示提示
            self.recipe_tree.insert('', tk.END, values=("暂无推荐，请先添加食材", "", "", "", ""))
            return
        
        for rec in recommendations:
            recipe = rec.recipe
            match_pct = f"{rec.match_score*100:.0f}%"
            
            self.recipe_tree.insert('', tk.END, values=(
                recipe.name,
                recipe.category,
                recipe.difficulty,
                f"{recipe.cook_time}分钟",
                match_pct
            ), iid=str(recipe.id))
        
        # 清空详情
        self.recipe_ingredients_text.delete(1.0, tk.END)
        self.recipe_steps_text.delete(1.0, tk.END)
        self.recipe_match_label.config(text="选择一个食谱查看详情")
    
    def _refresh_analytics(self):
        """刷新数据分析"""
        try:
            stats = self.analyzer.get_consumption_stats(30)
            patterns = self.analyzer.analyze_consumption_patterns(30)
            suggestions = self.analyzer.generate_purchase_suggestions()
            waste_analysis = self.analyzer.generate_waste_analysis(30)
            
            # 更新统计标签
            self.stats_labels['total_consumptions'].config(text=str(stats.total_consumptions))
            self.stats_labels['total_ingredients_used'].config(text=f"{stats.total_ingredients_used:.1f}")
            self.stats_labels['average_daily'].config(text=f"{patterns.get('average_daily_consumption', 0):.1f}")
            self.stats_labels['expired_count'].config(text=str(waste_analysis['expired_count']))
            
            # 更新热门食材
            self.top_ingredients_text.delete(1.0, tk.END)
            if stats.top_ingredients:
                for i, ing in enumerate(stats.top_ingredients, 1):
                    line = f"{i}. {ing['name']} - 使用{ing['usage_count']}次，共{ing['total_quantity']}单位\n"
                    self.top_ingredients_text.insert(tk.END, line)
            else:
                self.top_ingredients_text.insert(tk.END, "暂无消耗记录")
            
            # 更新采购建议
            self.suggestions_text.delete(1.0, tk.END)
            if suggestions:
                urgency_map = {'high': '🔴 高优先级', 'medium': '🟡 中优先级', 'low': '🟢 低优先级'}
                for s in suggestions:
                    urgency = urgency_map.get(s.urgency, s.urgency)
                    line = f"{urgency}: {s.ingredient_name} - 建议采购{s.suggested_quantity}{s.unit} ({s.reason})\n"
                    self.suggestions_text.insert(tk.END, line)
            else:
                self.suggestions_text.insert(tk.END, "✅ 库存充足，暂无采购建议")
        except Exception as e:
            messagebox.showerror("错误", f"刷新数据分析失败: {str(e)}")
    
    def _refresh_all(self):
        """刷新所有数据"""
        self._refresh_ingredient_list()
        self._refresh_recipe_recommendations()
        self._refresh_analytics()
    
    def _on_ingredient_select(self, event):
        """食材选择事件"""
        selection = self.ingredient_tree.selection()
        if not selection:
            self.selected_ingredient_id = None
            return
        
        item_id = selection[0]
        try:
            self.selected_ingredient_id = int(item_id)
        except ValueError:
            return
        
        # 获取食材详情
        ingredient = self.db.get_ingredient(self.selected_ingredient_id)
        if not ingredient:
            return
        
        # 更新详情标签
        self.detail_labels['name'].config(text=ingredient['name'])
        self.detail_labels['category'].config(text=ingredient['category'])
        self.detail_labels['quantity'].config(text=f"{ingredient['quantity']} {ingredient['unit']}")
        self.detail_labels['purchase_date'].config(text=ingredient['purchase_date'])
        self.detail_labels['expiry_date'].config(text=ingredient['expiry_date'])
        self.detail_labels['storage_location'].config(text=ingredient.get('storage_location', '-') or '-')
        self.detail_labels['notes'].config(text=ingredient.get('notes', '-') or '-')
        
        # 更新状态
        alert = self.expiry_manager.check_expiry_status(ingredient)
        color = self.expiry_manager.get_status_color(alert.status)
        
        if alert.days_remaining < 0:
            status_text = f"❌ 已过期 {abs(alert.days_remaining)} 天"
        elif alert.days_remaining == 0:
            status_text = f"⚠️ 今天过期"
        else:
            status_text = f"📅 剩余 {alert.days_remaining} 天 ({alert.status.value})"
        
        self.status_value_label.config(text=status_text, foreground=color)
    
    def _on_recipe_select(self, event):
        """食谱选择事件"""
        selection = self.recipe_tree.selection()
        if not selection:
            return
        
        item_id = selection[0]
        try:
            recipe_id = int(item_id)
        except ValueError:
            return
        
        # 获取推荐详情
        available_ingredients = self.recipe_recommender.get_available_ingredients()
        recommendations = self.recipe_recommender.recommend_recipes(
            available_ingredients=available_ingredients,
            max_results=20
        )
        
        selected_rec = None
        for rec in recommendations:
            if rec.recipe.id == recipe_id:
                selected_rec = rec
                break
        
        if not selected_rec:
            return
        
        recipe = selected_rec.recipe
        
        # 更新匹配信息
        available_count = len(selected_rec.available_ingredients)
        missing_count = len(selected_rec.missing_ingredients)
        total = available_count + missing_count
        
        if missing_count == 0:
            match_text = f"✅ 食材齐全！({available_count}/{total})"
        else:
            match_text = f"⚠️ 缺少 {missing_count} 种食材 ({available_count}/{total})"
        
        self.recipe_match_label.config(text=match_text)
        
        # 更新食材列表
        self.recipe_ingredients_text.delete(1.0, tk.END)
        
        self.recipe_ingredients_text.insert(tk.END, "✅ 已有食材:\n", 'available')
        for ing in selected_rec.available_ingredients:
            line = f"  • {ing['name']} {ing.get('quantity', '')} {ing.get('unit', '')}\n"
            self.recipe_ingredients_text.insert(tk.END, line)
        
        if selected_rec.missing_ingredients:
            self.recipe_ingredients_text.insert(tk.END, "\n❌ 缺少食材:\n", 'missing')
            for ing in selected_rec.missing_ingredients:
                line = f"  • {ing['name']} {ing.get('quantity', '')} {ing.get('unit', '')}\n"
                self.recipe_ingredients_text.insert(tk.END, line)
        
        # 配置标签颜色
        self.recipe_ingredients_text.tag_configure('available', foreground='#27AE60')
        self.recipe_ingredients_text.tag_configure('missing', foreground='#E74C3C')
        
        # 更新烹饪步骤
        self.recipe_steps_text.delete(1.0, tk.END)
        if recipe.instructions:
            for i, step in enumerate(recipe.instructions, 1):
                line = f"{i}. {step}\n\n"
                self.recipe_steps_text.insert(tk.END, line)
        else:
            self.recipe_steps_text.insert(tk.END, "暂无详细步骤")
    
    def _open_add_dialog(self):
        """打开添加食材对话框"""
        AddEditDialog(self.root, self.db, self.expiry_manager, self._refresh_ingredient_list)
    
    def _open_edit_dialog(self):
        """打开编辑食材对话框"""
        if not self.selected_ingredient_id:
            messagebox.showwarning("提示", "请先选择一个食材")
            return
        
        ingredient = self.db.get_ingredient(self.selected_ingredient_id)
        if not ingredient:
            messagebox.showerror("错误", "无法获取食材信息")
            return
        
        AddEditDialog(self.root, self.db, self.expiry_manager, 
                      self._refresh_ingredient_list, ingredient, is_edit=True)
    
    def _delete_ingredient(self):
        """删除食材"""
        if not self.selected_ingredient_id:
            messagebox.showwarning("提示", "请先选择一个食材")
            return
        
        ingredient = self.db.get_ingredient(self.selected_ingredient_id)
        if not ingredient:
            return
        
        if messagebox.askyesno("确认删除", f"确定要删除食材「{ingredient['name']}」吗？"):
            if self.db.delete_ingredient(self.selected_ingredient_id):
                messagebox.showinfo("成功", "删除成功")
                self.selected_ingredient_id = None
                self._refresh_ingredient_list()
                
                # 清空详情
                for label in self.detail_labels.values():
                    label.config(text="-")
                self.status_value_label.config(text="未选择食材")
            else:
                messagebox.showerror("错误", "删除失败")
    
    def _mark_as_used(self):
        """标记为已使用"""
        if not self.selected_ingredient_id:
            messagebox.showwarning("提示", "请先选择一个食材")
            return
        
        ingredient = self.db.get_ingredient(self.selected_ingredient_id)
        if not ingredient:
            return
        
        # 询问使用数量
        dialog = tk.Toplevel(self.root)
        dialog.title("标记已使用")
        dialog.geometry("300x150")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text=f"食材: {ingredient['name']}").pack(pady=5)
        ttk.Label(dialog, text=f"当前库存: {ingredient['quantity']} {ingredient['unit']}").pack(pady=5)
        
        frame = ttk.Frame(dialog)
        frame.pack(pady=10)
        
        ttk.Label(frame, text="使用数量:").pack(side=tk.LEFT, padx=5)
        quantity_var = tk.DoubleVar(value=ingredient['quantity'])
        spinbox = ttk.Spinbox(frame, from_=0.1, to=ingredient['quantity'], 
                              increment=0.1, textvariable=quantity_var, width=10)
        spinbox.pack(side=tk.LEFT, padx=5)
        ttk.Label(frame, text=ingredient['unit']).pack(side=tk.LEFT)
        
        def confirm():
            qty = quantity_var.get()
            if qty <= 0 or qty > ingredient['quantity']:
                messagebox.showerror("错误", "请输入有效的数量")
                return
            
            try:
                self.db.add_consumption(
                    ingredient_id=self.selected_ingredient_id,
                    quantity_used=qty
                )
                messagebox.showinfo("成功", "已记录消耗")
                dialog.destroy()
                self._refresh_ingredient_list()
                self._refresh_analytics()
            except Exception as e:
                messagebox.showerror("错误", f"操作失败: {str(e)}")
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="确认", command=confirm).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
    
    def _open_camera_recognition(self):
        """打开摄像头识别"""
        try:
            messagebox.showinfo("提示", "摄像头即将打开，请将食材对准摄像头，按 's' 键拍照，按 'q' 键退出")
            
            results, message = self.food_recognizer.recognize_from_camera()
            
            if results is None:
                messagebox.showwarning("提示", message)
                return
            
            if not results:
                messagebox.showinfo("提示", "未能识别到食材")
                return
            
            # 显示识别结果
            self._show_recognition_results(results)
            
        except Exception as e:
            messagebox.showerror("错误", f"识别失败: {str(e)}")
    
    def _open_image_recognition(self):
        """从图片识别"""
        file_path = filedialog.askopenfilename(
            title="选择食材图片",
            filetypes=[("图片文件", "*.jpg *.jpeg *.png *.bmp *.gif"), ("所有文件", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            results = self.food_recognizer.recognize(file_path)
            
            if not results:
                messagebox.showinfo("提示", "未能识别到食材")
                return
            
            self._show_recognition_results(results, file_path)
            
        except Exception as e:
            messagebox.showerror("错误", f"识别失败: {str(e)}")
    
    def _show_recognition_results(self, results: List[dict], image_path: str = None):
        """显示识别结果"""
        dialog = tk.Toplevel(self.root)
        dialog.title("识别结果")
        dialog.geometry("600x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="识别结果", style='Title.TLabel').pack(pady=10)
        
        # 创建列表
        columns = ('name', 'category', 'quantity', 'confidence')
        tree = ttk.Treeview(dialog, columns=columns, show='headings', height=10)
        
        tree.heading('name', text='食材名称')
        tree.heading('category', text='分类')
        tree.heading('quantity', text='数量')
        tree.heading('confidence', text='置信度')
        
        tree.column('name', width=150)
        tree.column('category', width=100)
        tree.column('quantity', width=100)
        tree.column('confidence', width=80)
        
        # 存储选中的结果
        selected_results = {}
        
        for i, result in enumerate(results):
            quantity_str = f"{result['quantity']} {result['unit']}"
            confidence_str = f"{result['confidence']*100:.0f}%"
            
            item_id = tree.insert('', tk.END, values=(
                result['name'],
                result['category'],
                quantity_str,
                confidence_str
            ), iid=str(i))
            
            selected_results[i] = {
                'selected': True,
                'data': result
            }
        
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 说明
        ttk.Label(dialog, text="提示: 取消勾选不添加的食材，然后点击确认添加", 
                  style='Info.TLabel').pack(pady=5)
        
        def add_selected():
            added_count = 0
            for idx, item in selected_results.items():
                if item['selected']:
                    data = item['data']
                    try:
                        self.db.add_ingredient(
                            name=data['name'],
                            category=data['category'],
                            quantity=data['quantity'],
                            unit=data['unit'],
                            purchase_date=data['purchase_date'],
                            expiry_date=data['expiry_date'],
                            image_path=image_path or ""
                        )
                        added_count += 1
                    except Exception as e:
                        messagebox.showerror("错误", f"添加「{data['name']}」失败: {str(e)}")
            
            if added_count > 0:
                messagebox.showinfo("成功", f"成功添加 {added_count} 种食材")
                dialog.destroy()
                self._refresh_ingredient_list()
                self._refresh_recipe_recommendations()
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="确认添加选中的食材", command=add_selected,
                  style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        
        # 添加双击切换选择功能
        def on_double_click(event):
            selection = tree.selection()
            if not selection:
                return
            
            item_id = selection[0]
            idx = int(item_id)
            
            if idx in selected_results:
                selected_results[idx]['selected'] = not selected_results[idx]['selected']
                
                # 更新显示颜色
                if selected_results[idx]['selected']:
                    tree.item(item_id, tags=())
                else:
                    tree.item(item_id, tags=('deselected',))
                    tree.tag_configure('deselected', foreground='#95A5A6')
        
        tree.bind('<Double-1>', on_double_click)
    
    def _generate_monthly_report(self):
        """生成月度报告"""
        try:
            report = self.analyzer.generate_monthly_report()
            report_text = self.analyzer.export_report_text(report)
            
            # 显示报告
            dialog = tk.Toplevel(self.root)
            dialog.title("月度消耗报告")
            dialog.geometry("700x600")
            
            text = tk.Text(dialog, wrap=tk.WORD, font=('Consolas', 10))
            text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            text.insert(tk.END, report_text)
            text.config(state=tk.DISABLED)
            
            def save_report():
                file_path = filedialog.asksaveasfilename(
                    title="保存报告",
                    defaultextension=".txt",
                    initialfile=f"冰箱管家报告_{datetime.now().strftime('%Y%m')}.txt"
                )
                if file_path:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(report_text)
                    messagebox.showinfo("成功", f"报告已保存到: {file_path}")
            
            btn_frame = ttk.Frame(dialog)
            btn_frame.pack(pady=10)
            
            ttk.Button(btn_frame, text="保存报告", command=save_report).pack(side=tk.LEFT, padx=5)
            ttk.Button(btn_frame, text="关闭", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
            
        except Exception as e:
            messagebox.showerror("错误", f"生成报告失败: {str(e)}")
    
    def _show_waste_analysis(self):
        """显示浪费分析"""
        try:
            analysis = self.analyzer.generate_waste_analysis(90)
            
            dialog = tk.Toplevel(self.root)
            dialog.title("浪费分析")
            dialog.geometry("500x500")
            
            ttk.Label(dialog, text="🧐 浪费分析报告", style='Title.TLabel').pack(pady=10)
            
            text = tk.Text(dialog, wrap=tk.WORD, font=('微软雅黑', 10))
            text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
            
            text.insert(tk.END, f"【统计摘要】\n")
            text.insert(tk.END, f"• 已过期食材: {analysis['expired_count']} 种\n")
            text.insert(tk.END, f"• 即将过期: {analysis['critical_count']} 种\n")
            text.insert(tk.END, f"• 临期预警: {analysis['warning_count']} 种\n")
            text.insert(tk.END, f"• 估计浪费金额: ¥{analysis['estimated_wasted_value']:.2f}\n")
            text.insert(tk.END, f"• 风险金额: ¥{analysis['estimated_at_risk_value']:.2f}\n\n")
            
            if analysis['expired_items']:
                text.insert(tk.END, f"【已过期食材】\n")
                for item in analysis['expired_items']:
                    text.insert(tk.END, f"  • {item['name']}: 过期{item['expired_days_ago']}天\n")
                text.insert(tk.END, "\n")
            
            if analysis['at_risk_items']:
                text.insert(tk.END, f"【即将过期食材】\n")
                for item in analysis['at_risk_items']:
                    text.insert(tk.END, f"  • {item['name']}: 剩余{item['days_remaining']}天\n")
                text.insert(tk.END, "\n")
            
            text.insert(tk.END, f"【减少浪费小贴士】\n")
            for i, tip in enumerate(analysis['waste_prevention_tips'], 1):
                text.insert(tk.END, f"{i}. {tip}\n")
            
            text.config(state=tk.DISABLED)
            
            ttk.Button(dialog, text="关闭", command=dialog.destroy).pack(pady=10)
            
        except Exception as e:
            messagebox.showerror("错误", f"分析失败: {str(e)}")
    
    def _show_about(self):
        """显示关于对话框"""
        messagebox.showinfo(
            "关于",
            "🧊 智能冰箱管家 v1.0\n\n"
            "一款智能的家庭食材管理应用\n\n"
            "功能特点:\n"
            "• 拍照识别食材\n"
            "• 智能库存管理\n"
            "• 保质期预警\n"
            "• 食谱推荐\n"
            "• 消耗分析\n\n"
            "帮助您减少食物浪费，优化采购计划！"
        )


class AddEditDialog:
    """添加/编辑食材对话框"""
    
    def __init__(self, parent, db, expiry_manager, refresh_callback, 
                 ingredient: dict = None, is_edit: bool = False):
        self.db = db
        self.expiry_manager = expiry_manager
        self.refresh_callback = refresh_callback
        self.ingredient = ingredient
        self.is_edit = is_edit
        
        # 创建对话框
        self.dialog = tk.Toplevel(parent)
        title = "编辑食材" if is_edit else "添加食材"
        self.dialog.title(title)
        self.dialog.geometry("450x450")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self._create_widgets()
        
        if is_edit and ingredient:
            self._fill_data()
    
    def _create_widgets(self):
        """创建控件"""
        # 主框架
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 食材名称
        ttk.Label(main_frame, text="食材名称 *:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.name_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.name_var, width=30).grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # 分类
        ttk.Label(main_frame, text="分类 *:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.category_var = tk.StringVar()
        categories = Config.get_all_categories()
        self.category_combo = ttk.Combobox(main_frame, textvariable=self.category_var,
                                            values=categories, state='readonly', width=28)
        self.category_combo.grid(row=1, column=1, sticky=tk.W, pady=5)
        self.category_combo.bind('<<ComboboxSelected>>', self._on_category_change)
        
        # 数量
        ttk.Label(main_frame, text="数量 *:").grid(row=2, column=0, sticky=tk.W, pady=5)
        qty_frame = ttk.Frame(main_frame)
        qty_frame.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        self.quantity_var = tk.DoubleVar(value=1.0)
        ttk.Spinbox(qty_frame, from_=0.1, to=999, increment=0.1, 
                    textvariable=self.quantity_var, width=10).pack(side=tk.LEFT)
        
        ttk.Label(qty_frame, text="单位:").pack(side=tk.LEFT, padx=5)
        self.unit_var = tk.StringVar(value="个")
        units = ["个", "斤", "克", "千克", "盒", "瓶", "袋", "根", "棵", "包", "块", "罐"]
        ttk.Combobox(qty_frame, textvariable=self.unit_var, values=units, 
                    state='readonly', width=8).pack(side=tk.LEFT)
        
        # 购买日期
        ttk.Label(main_frame, text="购买日期 *:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.purchase_date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        ttk.Entry(main_frame, textvariable=self.purchase_date_var, width=30).grid(row=3, column=1, sticky=tk.W, pady=5)
        
        # 保质期截止
        ttk.Label(main_frame, text="保质期截止 *:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.expiry_date_var = tk.StringVar()
        expiry_frame = ttk.Frame(main_frame)
        expiry_frame.grid(row=4, column=1, sticky=tk.W, pady=5)
        
        ttk.Entry(expiry_frame, textvariable=self.expiry_date_var, width=20).pack(side=tk.LEFT)
        ttk.Button(expiry_frame, text="智能估算", command=self._auto_calculate_expiry).pack(side=tk.LEFT, padx=5)
        
        # 存储位置
        ttk.Label(main_frame, text="存储位置:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.storage_var = tk.StringVar()
        storage_options = ["", "冷藏室", "冷冻室", "保鲜层", "常温"]
        ttk.Combobox(main_frame, textvariable=self.storage_var, values=storage_options,
                      state='readonly', width=28).grid(row=5, column=1, sticky=tk.W, pady=5)
        
        # 备注
        ttk.Label(main_frame, text="备注:").grid(row=6, column=0, sticky=tk.NW, pady=5)
        self.notes_text = tk.Text(main_frame, width=30, height=3, font=('微软雅黑', 9))
        self.notes_text.grid(row=6, column=1, sticky=tk.W, pady=5)
        
        # 提示
        ttk.Label(main_frame, text="* 为必填项", style='Info.TLabel').grid(row=7, column=0, columnspan=2, sticky=tk.W, pady=10)
        
        # 按钮
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=8, column=0, columnspan=2, pady=10)
        
        ttk.Button(btn_frame, text="保存", command=self._save, 
                  style='Primary.TButton').pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=self.dialog.destroy).pack(side=tk.LEFT, padx=10)
    
    def _fill_data(self):
        """填充编辑数据"""
        if not self.ingredient:
            return
        
        self.name_var.set(self.ingredient['name'])
        self.category_var.set(self.ingredient['category'])
        self.quantity_var.set(self.ingredient['quantity'])
        self.unit_var.set(self.ingredient['unit'])
        self.purchase_date_var.set(self.ingredient['purchase_date'])
        self.expiry_date_var.set(self.ingredient['expiry_date'])
        self.storage_var.set(self.ingredient.get('storage_location', ''))
        
        notes = self.ingredient.get('notes', '')
        if notes:
            self.notes_text.insert(1.0, notes)
    
    def _on_category_change(self, event):
        """分类改变时自动估算保质期"""
        if not self.is_edit:
            self._auto_calculate_expiry()
    
    def _auto_calculate_expiry(self):
        """自动估算保质期"""
        category = self.category_var.get()
        purchase_date = self.purchase_date_var.get()
        
        if not category:
            messagebox.showwarning("提示", "请先选择食材分类")
            return
        
        try:
            # 验证购买日期格式
            datetime.strptime(purchase_date, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("错误", "购买日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        expiry_date = self.expiry_manager.calculate_suggested_expiry(category, purchase_date)
        self.expiry_date_var.set(expiry_date)
        messagebox.showinfo("成功", f"已根据分类「{category}」估算保质期至: {expiry_date}")
    
    def _save(self):
        """保存数据"""
        # 验证必填项
        name = self.name_var.get().strip()
        category = self.category_var.get()
        quantity = self.quantity_var.get()
        purchase_date = self.purchase_date_var.get()
        expiry_date = self.expiry_date_var.get()
        
        if not name:
            messagebox.showerror("错误", "请输入食材名称")
            return
        
        if not category:
            messagebox.showerror("错误", "请选择食材分类")
            return
        
        if quantity <= 0:
            messagebox.showerror("错误", "请输入有效的数量")
            return
        
        # 验证日期格式
        try:
            datetime.strptime(purchase_date, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("错误", "购买日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        try:
            datetime.strptime(expiry_date, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("错误", "保质期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        # 获取其他数据
        unit = self.unit_var.get()
        storage = self.storage_var.get()
        notes = self.notes_text.get(1.0, tk.END).strip()
        
        try:
            if self.is_edit and self.ingredient:
                # 更新
                success = self.db.update_ingredient(
                    ingredient_id=self.ingredient['id'],
                    name=name,
                    category=category,
                    quantity=quantity,
                    unit=unit,
                    purchase_date=purchase_date,
                    expiry_date=expiry_date,
                    storage_location=storage,
                    notes=notes
                )
                if success:
                    messagebox.showinfo("成功", "更新成功")
                else:
                    messagebox.showerror("错误", "更新失败")
            else:
                # 添加
                self.db.add_ingredient(
                    name=name,
                    category=category,
                    quantity=quantity,
                    unit=unit,
                    purchase_date=purchase_date,
                    expiry_date=expiry_date,
                    storage_location=storage,
                    notes=notes
                )
                messagebox.showinfo("成功", "添加成功")
            
            self.dialog.destroy()
            self.refresh_callback()
            
        except Exception as e:
            messagebox.showerror("错误", f"保存失败: {str(e)}")
