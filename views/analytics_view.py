"""
数据分析视图
显示消耗分析和报告
"""

import tkinter as tk
from tkinter import ttk, filedialog
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime

from views.base_view import StyledView
from config import ui_config, messages
from models.analytics_model import ConsumptionStats, PurchaseSuggestion, WasteAnalysis, MonthlyReport


class AnalyticsView(StyledView):
    """
    数据分析视图
    """
    
    # 回调名称常量
    CB_ON_REFRESH = "on_refresh"
    CB_ON_GENERATE_REPORT = "on_generate_report"
    CB_ON_WASTE_ANALYSIS = "on_waste_analysis"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._stats_labels: Dict[str, ttk.Label] = {}
        self._top_text: Optional[tk.Text] = None
        self._suggestions_text: Optional[tk.Text] = None
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.Frame(self._parent, padding="10")
        
        # 标题
        self.create_label(
            self._frame, messages.title.analytics,
            style_name=self.STYLE_SUBTITLE
        ).pack(anchor=tk.W, pady=(0, 10))
        
        # 统计摘要
        self._create_summary_section()
        
        # 热门食材
        self._create_top_ingredients_section()
        
        # 采购建议
        self._create_suggestions_section()
        
        # 按钮区
        self._create_button_section()
    
    def _create_summary_section(self):
        """创建统计摘要区域"""
        summary_frame = ttk.LabelFrame(
            self._frame,
            text=messages.title.summary_30d,
            padding="10"
        )
        summary_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 统计字段配置
        stat_fields = [
            ('total_consumptions', messages.ui.stat_total_consumptions),
            ('total_ingredients_used', messages.ui.stat_total_ingredients),
            ('average_daily', messages.ui.stat_average_daily),
            ('expired_count', messages.ui.stat_expired_count),
        ]
        
        for key, label_text in stat_fields:
            stat_frame = ttk.Frame(summary_frame)
            stat_frame.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
            
            self.create_label(stat_frame, label_text, style_name=self.STYLE_INFO).pack()
            
            self._stats_labels[key] = self.create_label(
                stat_frame, "-", style_name=self.STYLE_SUBTITLE
            )
            self._stats_labels[key].pack()
    
    def _create_top_ingredients_section(self):
        """创建热门食材区域"""
        top_frame = ttk.LabelFrame(
            self._frame,
            text=messages.title.top_ingredients,
            padding="10"
        )
        top_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self._top_text = tk.Text(
            top_frame,
            height=6,
            wrap=tk.WORD,
            font=(ui_config.font.default_family, ui_config.font.small_size)
        )
        self._top_text.pack(fill=tk.BOTH, expand=True)
    
    def _create_suggestions_section(self):
        """创建采购建议区域"""
        suggestion_frame = ttk.LabelFrame(
            self._frame,
            text=messages.title.purchase_suggestions,
            padding="10"
        )
        suggestion_frame.pack(fill=tk.BOTH, expand=True)
        
        self._suggestions_text = tk.Text(
            suggestion_frame,
            height=8,
            wrap=tk.WORD,
            font=(ui_config.font.default_family, ui_config.font.small_size)
        )
        self._suggestions_text.pack(fill=tk.BOTH, expand=True)
    
    def _create_button_section(self):
        """创建按钮区域"""
        btn_frame = ttk.Frame(self._frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        self.create_button(
            btn_frame, messages.ui.btn_refresh,
            command=lambda: self._invoke_callback(self.CB_ON_REFRESH),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
        
        self.create_button(
            btn_frame, messages.ui.btn_generate_report,
            command=lambda: self._invoke_callback(self.CB_ON_GENERATE_REPORT),
            style_name=self.STYLE_PRIMARY_BTN
        ).pack(side=tk.LEFT, padx=5)
        
        self.create_button(
            btn_frame, messages.ui.btn_waste_analysis,
            command=lambda: self._invoke_callback(self.CB_ON_WASTE_ANALYSIS),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
    
    # ==================== 公共方法 ====================
    
    def update_stats(self, stats: ConsumptionStats, expired_count: int = 0):
        """
        更新统计显示
        
        Args:
            stats: 统计数据
            expired_count: 过期食材数量
        """
        if 'total_consumptions' in self._stats_labels:
            self._stats_labels['total_consumptions'].config(
                text=str(stats.total_consumptions)
            )
        
        if 'total_ingredients_used' in self._stats_labels:
            self._stats_labels['total_ingredients_used'].config(
                text=f"{stats.total_ingredients_used:.1f}"
            )
        
        if 'average_daily' in self._stats_labels:
            self._stats_labels['average_daily'].config(
                text=f"{stats.average_daily:.1f}"
            )
        
        if 'expired_count' in self._stats_labels:
            self._stats_labels['expired_count'].config(
                text=str(expired_count)
            )
        
        # 更新热门食材
        self._update_top_ingredients(stats)
    
    def _update_top_ingredients(self, stats: ConsumptionStats):
        """更新热门食材显示"""
        if not self._top_text:
            return
        
        self._top_text.delete(1.0, tk.END)
        
        if not stats.top_ingredients:
            self._top_text.insert(tk.END, messages.info.no_consumption)
            return
        
        for i, ing in enumerate(stats.top_ingredients, 1):
            name = ing.get('name', '未知')
            count = ing.get('usage_count', 0)
            qty = ing.get('total_quantity', 0)
            line = f"{i}. {name} - 使用{count}次，共{qty}单位\n"
            self._top_text.insert(tk.END, line)
    
    def update_suggestions(self, suggestions: List[PurchaseSuggestion]):
        """
        更新采购建议显示
        
        Args:
            suggestions: 建议列表
        """
        if not self._suggestions_text:
            return
        
        self._suggestions_text.delete(1.0, tk.END)
        
        if not suggestions:
            self._suggestions_text.insert(tk.END, messages.info.no_suggestions)
            return
        
        for s in suggestions:
            line = (
                f"{s.urgency_label}: {s.ingredient_name} - "
                f"建议采购{s.suggested_quantity}{s.unit} ({s.reason})\n"
            )
            self._suggestions_text.insert(tk.END, line)


class ReportDialogView(StyledView):
    """
    报告对话框视图
    """
    
    # 回调名称常量
    CB_ON_SAVE = "on_save"
    CB_ON_CLOSE = "on_close"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._report_text: Optional[tk.Text] = None
        self._toplevel: Optional[tk.Toplevel] = None
        self._current_report: Optional[MonthlyReport] = None
    
    def create_dialog(self, parent: tk.Tk, report: MonthlyReport) -> tk.Toplevel:
        """
        创建报告对话框
        """
        self._current_report = report
        
        self._toplevel = tk.Toplevel(parent)
        self._toplevel.title(messages.title.monthly_report)
        self._toplevel.geometry(f"{ui_config.dialog.report_width}x{ui_config.dialog.report_height}")
        
        self._parent = self._toplevel
        self.create_ui()
        
        # 显示报告内容
        if report_text = self._format_report(report)
        self._report_text.delete(1.0, tk.END)
        self._report_text.insert(tk.END, report_text)
        
        return self._toplevel
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.Frame(self._parent, padding="10")
        self._frame.pack(fill=tk.BOTH, expand=True)
        
        # 报告文本区域
        self._report_text = tk.Text(
            self._frame,
            wrap=tk.WORD,
            font=('Consolas', ui_config.font.small_size)
        )
        self._report_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 按钮区
        btn_frame = ttk.Frame(self._frame)
        btn_frame.pack(pady=10)
        
        self.create_button(
            btn_frame, messages.ui.btn_save_report,
            command=lambda: self._invoke_callback(self.CB_ON_SAVE),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
        
        self.create_button(
            btn_frame, messages.common.close,
            command=lambda: self._invoke_callback(self.CB_ON_CLOSE),
            style_name=self.STYLE_ACTION_BTN
        ).pack(side=tk.LEFT, padx=5)
    
    def _format_report(self, report: MonthlyReport) -> str:
        """格式化报告文本"""
        lines = []
        lines.append("=" * 60)
        lines.append(f"智能冰箱管家 - 消耗分析报告")
        lines.append(f"报告周期: {report.period_label}")
        lines.append("=" * 60)
        lines.append("")
        
        # 摘要
        lines.append("【一、月度摘要】")
        lines.append("-" * 60)
        summary = report.summary
        lines.append(f"• 总消耗次数: {summary.get('total_consumptions', 0)} 次")
        lines.append(f"• 总消耗食材量: {summary.get('total_ingredients_used', 0):.1f} 单位")
        lines.append(f"• 过期食材数: {summary.get('expired_count', 0)} 种")
        lines.append("")
        
        # 热门食材
        if report.top_ingredients:
            lines.append("【二、最常消耗的食材】")
            lines.append("-" * 60)
            for i, ing in enumerate(report.top_ingredients, 1):
                name = ing.get('name', '未知')
                count = ing.get('usage_count', 0)
                lines.append(f"{i}. {name}: 使用{count}次")
            lines.append("")
        
        # 分类统计
        if report.category_breakdown:
            lines.append("【三、分类消耗统计】")
            lines.append("-" * 60)
            for cat in report.category_breakdown:
                name = cat.get('category', '未知')
                qty = cat.get('total_quantity', 0)
                lines.append(f"• {name}: {qty:.1f} 单位")
            lines.append("")
        
        # 采购建议
        if report.purchase_suggestions:
            lines.append("【四、采购建议】")
            lines.append("-" * 60)
            for s in report.purchase_suggestions:
                lines.append(
                    f"• [{s.urgency_label}] {s.ingredient_name}: "
                    f"建议采购{s.suggested_quantity}{s.unit} ({s.reason})"
                )
            lines.append("")
        
        # 小贴士
        lines.append("【五、减少浪费小贴士】")
        lines.append("-" * 60)
        for i, tip in enumerate(report.waste_analysis.prevention_tips, 1):
            lines.append(f"{i}. {tip}")
        
        lines.append("")
        lines.append("=" * 60)
        lines.append(f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("=" * 60)
        
        return "\n".join(lines)
    
    def get_report_text(self) -> str:
        """获取报告文本"""
        if self._report_text:
            return self._report_text.get(1.0, tk.END)
        return ""
    
    def close(self):
        """关闭对话框"""
        if self._toplevel:
            self._toplevel.destroy()
            self._toplevel = None


class WasteAnalysisDialogView(StyledView):
    """
    浪费分析对话框视图
    """
    
    # 回调名称常量
    CB_ON_CLOSE = "on_close"
    
    def __init__(self, parent: tk.Widget = None):
        super().__init__(parent)
        self._analysis_text: Optional[tk.Text] = None
        self._toplevel: Optional[tk.Toplevel] = None
    
    def create_dialog(self, parent: tk.Tk, analysis: WasteAnalysis) -> tk.Toplevel:
        """
        创建浪费分析对话框
        """
        self._toplevel = tk.Toplevel(parent)
        self._toplevel.title(messages.title.waste_analysis)
        self._toplevel.geometry("500x500")
        
        self._parent = self._toplevel
        self.create_ui()
        
        # 显示分析内容
        analysis_text = self._format_analysis(analysis)
        self._analysis_text.delete(1.0, tk.END)
        self._analysis_text.insert(tk.END, analysis_text)
        
        return self._toplevel
    
    def create_ui(self):
        """创建UI"""
        self._frame = ttk.Frame(self._parent, padding="10")
        self._frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        self.create_label(
            self._frame, messages.title.waste_analysis,
            style_name=self.STYLE_SUBTITLE
        ).pack(pady=10)
        
        # 分析文本区域
        self._analysis_text = tk.Text(
            self._frame,
            wrap=tk.WORD,
            font=(ui_config.font.default_family, ui_config.font.default_size)
        )
        self._analysis_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 关闭按钮
        self.create_button(
            self._frame, messages.common.close,
            command=lambda: self._invoke_callback(self.CB_ON_CLOSE),
            style_name=self.STYLE_ACTION_BTN
        ).pack(pady=10)
    
    def _format_analysis(self, analysis: WasteAnalysis) -> str:
        """格式化浪费分析文本"""
        lines = []
        
        # 摘要
        lines.append("【统计摘要】")
        lines.append("-" * 40)
        lines.append(f"• 已过期食材: {analysis.expired_count} 种")
        lines.append(f"• 即将过期: {analysis.critical_count} 种")
        lines.append(f"• 临期预警: {analysis.warning_count} 种")
        lines.append(f"• 估计浪费金额: ¥{analysis.estimated_wasted_value:.2f}")
        lines.append(f"• 风险金额: ¥{analysis.estimated_at_risk_value:.2f}")
        lines.append("")
        
        # 已过期食材
        if analysis.expired_items:
            lines.append("【已过期食材】")
            lines.append("-" * 40)
            for item in analysis.expired_items:
                name = item.get('name', '未知')
                days = item.get('expired_days_ago', 0)
                lines.append(f"  • {name}: 过期{days}天")
            lines.append("")
        
        # 风险食材
        if analysis.at_risk_items:
            lines.append("【即将过期食材】")
            lines.append("-" * 40)
            for item in analysis.at_risk_items:
                name = item.get('name', '未知')
                days = item.get('days_remaining', 0)
                lines.append(f"  • {name}: 剩余{days}天")
            lines.append("")
        
        # 小贴士
        lines.append("【减少浪费小贴士】")
        lines.append("-" * 40)
        for i, tip in enumerate(analysis.prevention_tips, 1):
            lines.append(f"{i}. {tip}")
        
        return "\n".join(lines)
    
    def close(self):
        """关闭对话框"""
        if self._toplevel:
            self._toplevel.destroy()
            self._toplevel = None
