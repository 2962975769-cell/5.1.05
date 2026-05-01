"""
分析模型
封装消耗分析和报告生成的业务逻辑

实现 IAnalyticsService 接口
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

# 从核心层导入数据类和接口（不再重复定义）
from core import (
    IAnalyticsService, IIngredientService,
    ConsumptionStats, PurchaseSuggestion, WasteAnalysis, MonthlyReport,
    UrgencyLevel
)

from core.exceptions import handle_error, ErrorHandler
from config import messages


class AnalyticsModel(IAnalyticsService):
    """
    分析模型
    
    实现 IAnalyticsService 接口
    
    设计原则：
    1. 依赖倒置：依赖于 IIngredientService 接口，而非具体实现
    2. 构造函数注入：所有依赖必须通过构造函数传入
    3. 单一职责：只负责数据分析的业务逻辑
    
    注意：
    - 这个类不再负责创建底层依赖
    - 底层依赖的创建移到了组装层（Composition Root）
    """
    
    def __init__(self, consumption_analyzer=None, ingredient_service: IIngredientService = None):
        """
        构造函数
        
        Args:
            consumption_analyzer: 消耗分析器实例
            ingredient_service: 食材服务（必须实现 IIngredientService 接口）
        """
        self._analyzer = consumption_analyzer
        self._ingredient_service = ingredient_service
        
        self._error_handler = ErrorHandler()
        self._module_name = "AnalyticsModel"
    
    @property
    def analyzer(self):
        """延迟初始化分析器（向后兼容）"""
        if self._analyzer is None:
            from analytics.consumption_analyzer import ConsumptionAnalyzer
            self._analyzer = ConsumptionAnalyzer()
        return self._analyzer
    
    @property
    def ingredient_service(self):
        """延迟初始化食材服务（向后兼容）"""
        if self._ingredient_service is None:
            from models.ingredient_model import IngredientModel
            self._ingredient_service = IngredientModel()
        return self._ingredient_service
    
    # ==================== IAnalyticsService 接口实现 ====================
    
    def get_consumption_stats(self, days: int = 30) -> ConsumptionStats:
        """
        获取消耗统计（IAnalyticsService 接口实现）
        """
        with handle_error(self._module_name) as ctx:
            raw_stats = self.analyzer.get_consumption_stats(days)
            patterns = self.analyzer.analyze_consumption_patterns(days)
            
            return ConsumptionStats(
                period_days=raw_stats.period_days,
                total_consumptions=raw_stats.total_consumptions,
                total_ingredients_used=raw_stats.total_ingredients_used,
                top_ingredients=raw_stats.top_ingredients,
                category_breakdown=raw_stats.category_breakdown,
                daily_usage=raw_stats.daily_usage,
                average_daily=patterns.get('average_daily_consumption', 0.0)
            )
        
        return ConsumptionStats()
    
    def get_purchase_suggestions(self) -> List[PurchaseSuggestion]:
        """
        获取采购建议（IAnalyticsService 接口实现）
        """
        with handle_error(self._module_name) as ctx:
            raw_suggestions = self.analyzer.generate_purchase_suggestions()
            
            # 转换紧急程度
            urgency_map = {
                'high': UrgencyLevel.HIGH,
                'medium': UrgencyLevel.MEDIUM,
                'low': UrgencyLevel.LOW,
            }
            
            suggestions = []
            for raw in raw_suggestions:
                urgency = urgency_map.get(raw.urgency, UrgencyLevel.MEDIUM)
                suggestions.append(PurchaseSuggestion(
                    ingredient_name=raw.ingredient_name,
                    category=raw.category,
                    suggested_quantity=raw.suggested_quantity,
                    unit=raw.unit,
                    reason=raw.reason,
                    urgency=urgency
                ))
            
            # 按紧急程度排序
            priority = {UrgencyLevel.HIGH: 0, UrgencyLevel.MEDIUM: 1, UrgencyLevel.LOW: 2}
            suggestions.sort(key=lambda x: priority.get(x.urgency, 999))
            
            return suggestions
        
        return []
    
    def get_waste_analysis(self, days: int = 90) -> WasteAnalysis:
        """
        获取浪费分析（IAnalyticsService 接口实现）
        """
        with handle_error(self._module_name) as ctx:
            raw_analysis = self.analyzer.generate_waste_analysis(days)
            
            return WasteAnalysis(
                period_days=raw_analysis.get('period_days', days),
                expired_count=raw_analysis.get('expired_count', 0),
                critical_count=raw_analysis.get('critical_count', 0),
                warning_count=raw_analysis.get('warning_count', 0),
                estimated_wasted_value=raw_analysis.get('estimated_wasted_value', 0.0),
                estimated_at_risk_value=raw_analysis.get('estimated_at_risk_value', 0.0),
                expired_items=raw_analysis.get('expired_items', []),
                at_risk_items=raw_analysis.get('at_risk_items', []),
                prevention_tips=raw_analysis.get('waste_prevention_tips', 
                                                 messages.ui.waste_prevention_tips)
            )
        
        return WasteAnalysis()
    
    def generate_monthly_report(self, year: int = None, month: int = None) -> MonthlyReport:
        """
        生成月度报告（IAnalyticsService 接口实现）
        """
        if year is None:
            year = datetime.now().year
        if month is None:
            month = datetime.now().month
        
        with handle_error(self._module_name) as ctx:
            raw_report = self.analyzer.generate_monthly_report(year, month)
            
            # 转换采购建议
            raw_suggestions = raw_report.get('purchase_suggestions', [])
            urgency_map = {
                'high': UrgencyLevel.HIGH,
                'medium': UrgencyLevel.MEDIUM,
                'low': UrgencyLevel.LOW,
            }
            
            suggestions = []
            for raw in raw_suggestions:
                urgency = urgency_map.get(raw.get('urgency', 'medium'), UrgencyLevel.MEDIUM)
                suggestions.append(PurchaseSuggestion(
                    ingredient_name=raw.get('name', ''),
                    category=raw.get('category', ''),
                    suggested_quantity=raw.get('suggested_quantity', 0),
                    unit=raw.get('unit', ''),
                    reason=raw.get('reason', ''),
                    urgency=urgency
                ))
            
            # 转换浪费分析
            waste = raw_report.get('waste_analysis', {})
            waste_analysis = WasteAnalysis(
                expired_count=waste.get('expired_count', 0),
                critical_count=waste.get('critical_count', 0),
                warning_count=waste.get('warning_count', 0),
                estimated_wasted_value=waste.get('estimated_wasted_value', 0.0),
                estimated_at_risk_value=waste.get('estimated_at_risk_value', 0.0),
                expired_items=waste.get('expired_items', []),
                at_risk_items=waste.get('at_risk_items', []),
                prevention_tips=waste.get('waste_prevention_tips', 
                                         messages.ui.waste_prevention_tips)
            )
            
            return MonthlyReport(
                year=year,
                month=month,
                summary=raw_report.get('summary', {}),
                top_ingredients=raw_report.get('top_ingredients', []),
                category_breakdown=raw_report.get('category_breakdown', []),
                purchase_suggestions=suggestions,
                waste_analysis=waste_analysis
            )
        
        # 返回空报告
        return MonthlyReport(
            year=year,
            month=month,
            summary={},
            top_ingredients=[],
            category_breakdown=[],
            purchase_suggestions=[],
            waste_analysis=WasteAnalysis()
        )
    
    def export_report_text(self, report: MonthlyReport) -> str:
        """
        导出报告为文本（IAnalyticsService 接口实现）
        """
        try:
            return self.analyzer.export_report_text({
                'period': report.period_label,
                'summary': report.summary,
                'top_ingredients': report.top_ingredients,
                'category_breakdown': report.category_breakdown,
                'purchase_suggestions': [
                    {
                        'name': s.ingredient_name,
                        'category': s.category,
                        'suggested_quantity': s.suggested_quantity,
                        'unit': s.unit,
                        'reason': s.reason,
                        'urgency': s.urgency.value
                    }
                    for s in report.purchase_suggestions
                ],
                'waste_analysis': {
                    'expired_items': report.waste_analysis.expired_items,
                    'waste_prevention_tips': report.waste_analysis.prevention_tips
                }
            })
        except Exception:
            return self._generate_simple_report_text(report)
    
    # ==================== 内部辅助方法 ====================
    
    def _generate_simple_report_text(self, report: MonthlyReport) -> str:
        """
        生成简单的报告文本（备用）
        """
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
                lines.append(f"{i}. {ing.get('name', '未知')}: 使用{ing.get('usage_count', 0)}次")
            lines.append("")
        
        # 分类统计
        if report.category_breakdown:
            lines.append("【三、分类消耗统计】")
            lines.append("-" * 60)
            for cat in report.category_breakdown:
                lines.append(f"• {cat.get('category', '未知')}: {cat.get('total_quantity', 0):.1f} 单位")
            lines.append("")
        
        # 采购建议
        if report.purchase_suggestions:
            lines.append("【四、采购建议】")
            lines.append("-" * 60)
            for s in report.purchase_suggestions:
                lines.append(f"• [{s.urgency_label}] {s.ingredient_name}: 建议采购{s.suggested_quantity}{s.unit} ({s.reason})")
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
    
    # ==================== 扩展方法（非接口必需） ====================
    
    def format_top_ingredients_text(self, stats: ConsumptionStats) -> str:
        """
        格式化热门食材文本
        """
        if not stats.top_ingredients:
            return messages.info.no_consumption
        
        lines = []
        for i, ing in enumerate(stats.top_ingredients, 1):
            name = ing.get('name', '未知')
            count = ing.get('usage_count', 0)
            qty = ing.get('total_quantity', 0)
            lines.append(f"{i}. {name} - 使用{count}次，共{qty}单位")
        
        return "\n".join(lines)
    
    def format_suggestions_text(self, suggestions: List[PurchaseSuggestion]) -> str:
        """
        格式化采购建议文本
        """
        if not suggestions:
            return messages.info.no_suggestions
        
        lines = []
        for s in suggestions:
            lines.append(
                f"{s.urgency_label}: {s.ingredient_name} - "
                f"建议采购{s.suggested_quantity}{s.unit} ({s.reason})"
            )
        
        return "\n".join(lines)
    
    def format_stats_labels(self, stats: ConsumptionStats) -> Dict[str, str]:
        """
        格式化统计标签
        返回用于UI显示的字典
        """
        return {
            'total_consumptions': str(stats.total_consumptions),
            'total_ingredients_used': f"{stats.total_ingredients_used:.1f}",
            'average_daily': f"{stats.average_daily:.1f}",
            'expired_count': '0'  # 这个需要另外获取
        }
