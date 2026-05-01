from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from collections import defaultdict
from config import Config
from database.db_manager import DatabaseManager

@dataclass
class ConsumptionStats:
    period_days: int
    total_consumptions: int
    total_ingredients_used: float
    top_ingredients: List[Dict[str, Any]]
    category_breakdown: List[Dict[str, Any]]
    daily_usage: List[Dict[str, Any]]

@dataclass
class PurchaseSuggestion:
    ingredient_name: str
    category: str
    suggested_quantity: float
    unit: str
    reason: str
    urgency: str  # 'high', 'medium', 'low'

class ConsumptionAnalyzer:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.db = DatabaseManager()
    
    def get_consumption_stats(self, days: int = 30) -> ConsumptionStats:
        """获取消耗统计数据"""
        stats = self.db.get_consumption_stats(days)
        
        return ConsumptionStats(
            period_days=stats['period_days'],
            total_consumptions=sum(1 for d in stats['daily_stats']),
            total_ingredients_used=sum(d['total_quantity'] for d in stats['daily_stats']),
            top_ingredients=stats['top_ingredients'],
            category_breakdown=stats['category_stats'],
            daily_usage=stats['daily_stats']
        )
    
    def analyze_consumption_patterns(self, days: int = 30) -> Dict[str, Any]:
        """分析消耗模式"""
        stats = self.get_consumption_stats(days)
        
        patterns = {
            'most_consumed_category': None,
            'most_consumed_ingredient': None,
            'busiest_days': [],
            'average_daily_consumption': 0,
            'consumption_trend': 'stable'
        }
        
        # 找出消耗最多的分类
        if stats.category_breakdown:
            patterns['most_consumed_category'] = max(
                stats.category_breakdown,
                key=lambda x: x['total_quantity']
            )
        
        # 找出消耗最多的食材
        if stats.top_ingredients:
            patterns['most_consumed_ingredient'] = stats.top_ingredients[0]
        
        # 分析最繁忙的日子
        if stats.daily_usage:
            sorted_days = sorted(
                stats.daily_usage,
                key=lambda x: x['total_quantity'],
                reverse=True
            )
            patterns['busiest_days'] = sorted_days[:3]
        
        # 计算平均日消耗量
        if stats.period_days > 0 and stats.daily_usage:
            total = sum(d['total_quantity'] for d in stats.daily_usage)
            patterns['average_daily_consumption'] = total / stats.period_days
        
        # 简单的趋势分析
        if len(stats.daily_usage) >= 7:
            recent = stats.daily_usage[:7]
            earlier = stats.daily_usage[7:14] if len(stats.daily_usage) >= 14 else stats.daily_usage
            
            if earlier:
                recent_avg = sum(d['total_quantity'] for d in recent) / len(recent)
                earlier_avg = sum(d['total_quantity'] for d in earlier) / len(earlier)
                
                if recent_avg > earlier_avg * 1.2:
                    patterns['consumption_trend'] = 'increasing'
                elif recent_avg < earlier_avg * 0.8:
                    patterns['consumption_trend'] = 'decreasing'
                else:
                    patterns['consumption_trend'] = 'stable'
        
        return patterns
    
    def generate_purchase_suggestions(self) -> List[PurchaseSuggestion]:
        """生成采购建议"""
        suggestions = []
        
        # 获取当前库存
        current_ingredients = self.db.get_all_ingredients(sort_by='quantity')
        
        # 获取最近30天的消耗模式
        stats = self.get_consumption_stats(30)
        
        # 分析需要补充的食材
        for ing in current_ingredients:
            # 检查库存是否不足
            if ing['quantity'] < 1:  # 假设单位是"个"或类似
                # 检查是否是常用食材
                is_frequent = any(
                    top['name'] == ing['name'] for top in stats.top_ingredients
                )
                
                urgency = 'high' if is_frequent else 'medium'
                reason = '库存不足' if is_frequent else '库存较低'
                
                # 根据历史消耗计算建议采购量
                suggested_qty = 3 if is_frequent else 2
                
                suggestions.append(PurchaseSuggestion(
                    ingredient_name=ing['name'],
                    category=ing['category'],
                    suggested_quantity=suggested_qty,
                    unit=ing['unit'],
                    reason=reason,
                    urgency=urgency
                ))
        
        # 检查常用食材但库存为0的情况
        for top_ing in stats.top_ingredients[:5]:  # 前5种常用食材
            exists_in_stock = any(
                ing['name'] == top_ing['name'] for ing in current_ingredients
            )
            
            if not exists_in_stock:
                # 从数据库查找该食材的历史记录
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT i.category, i.unit 
                        FROM consumption_logs cl
                        JOIN ingredients i ON cl.ingredient_id = i.id
                        WHERE i.name = ?
                        LIMIT 1
                    ''', (top_ing['name'],))
                    row = cursor.fetchone()
                    
                    if row:
                        category = row['category']
                        unit = row['unit']
                    else:
                        category = '其他'
                        unit = '个'
                
                suggestions.append(PurchaseSuggestion(
                    ingredient_name=top_ing['name'],
                    category=category,
                    suggested_quantity=3,
                    unit=unit,
                    reason='常用食材，库存为空',
                    urgency='high'
                ))
        
        # 按紧急程度排序
        urgency_order = {'high': 0, 'medium': 1, 'low': 2}
        suggestions.sort(key=lambda x: urgency_order[x.urgency])
        
        return suggestions
    
    def generate_waste_analysis(self, days: int = 90) -> Dict[str, Any]:
        """生成浪费分析"""
        from utils.expiry_manager import ExpiryManager, ExpiryStatus
        
        expiry_manager = ExpiryManager()
        all_alerts = expiry_manager.check_all_ingredients()
        
        # 统计过期食材
        expired = [a for a in all_alerts if a.status == ExpiryStatus.EXPIRED]
        critical = [a for a in all_alerts if a.status == ExpiryStatus.CRITICAL]
        warning = [a for a in all_alerts if a.status == ExpiryStatus.WARNING]
        
        # 计算浪费价值（模拟）
        def estimate_value(alert):
            # 简单的价值估算，实际项目中可以有更复杂的逻辑
            base_price = {
                '蔬菜': 5,
                '水果': 8,
                '肉类（冷藏）': 30,
                '鱼类（冷藏）': 25,
                '乳制品': 10,
                '其他': 5
            }
            
            category = alert.category
            for key in base_price:
                if key in category:
                    return alert.quantity * base_price[key]
            return alert.quantity * 5
        
        wasted_value = sum(estimate_value(a) for a in expired)
        at_risk_value = sum(estimate_value(a) for a in critical + warning)
        
        analysis = {
            'period_days': days,
            'expired_count': len(expired),
            'critical_count': len(critical),
            'warning_count': len(warning),
            'estimated_wasted_value': round(wasted_value, 2),
            'estimated_at_risk_value': round(at_risk_value, 2),
            'expired_items': [
                {
                    'name': a.name,
                    'category': a.category,
                    'quantity': a.quantity,
                    'unit': a.unit,
                    'expired_days_ago': abs(a.days_remaining)
                }
                for a in expired
            ],
            'at_risk_items': [
                {
                    'name': a.name,
                    'category': a.category,
                    'quantity': a.quantity,
                    'unit': a.unit,
                    'days_remaining': a.days_remaining
                }
                for a in critical + warning
            ],
            'waste_prevention_tips': self._get_waste_prevention_tips()
        }
        
        return analysis
    
    def _get_waste_prevention_tips(self) -> List[str]:
        """获取防止浪费的建议"""
        return [
            "定期检查冰箱，及时处理临期食材",
            "根据实际需求采购，避免过量购买",
            "合理规划每餐，减少剩菜剩饭",
            "了解不同食材的最佳保存方式",
            "使用保鲜盒、保鲜膜等延长食材保质期",
            "将易过期的食材放在显眼位置提醒自己",
            "记录食材消耗习惯，优化采购计划",
            "考虑将剩余食材制作成其他菜品"
        ]
    
    def generate_monthly_report(self, year: int = None, month: int = None) -> Dict[str, Any]:
        """生成月度报告"""
        if year is None:
            year = datetime.now().year
        if month is None:
            month = datetime.now().month
        
        # 计算该月的第一天和最后一天
        first_day = datetime(year, month, 1)
        if month == 12:
            last_day = datetime(year + 1, 1, 1) - timedelta(days=1)
        else:
            last_day = datetime(year, month + 1, 1) - timedelta(days=1)
        
        days_in_month = (last_day - first_day).days + 1
        
        # 获取该月的统计数据
        stats = self.get_consumption_stats(days_in_month)
        patterns = self.analyze_consumption_patterns(days_in_month)
        waste_analysis = self.generate_waste_analysis(days_in_month)
        suggestions = self.generate_purchase_suggestions()
        
        report = {
            'period': f"{year}年{month}月",
            'summary': {
                'total_consumptions': stats.total_consumptions,
                'total_ingredients_used': stats.total_ingredients_used,
                'average_daily_consumption': patterns.get('average_daily_consumption', 0),
                'expired_count': waste_analysis['expired_count'],
                'estimated_wasted_value': waste_analysis['estimated_wasted_value']
            },
            'top_ingredients': stats.top_ingredients,
            'category_breakdown': stats.category_breakdown,
            'consumption_patterns': patterns,
            'waste_analysis': waste_analysis,
            'purchase_suggestions': [
                {
                    'name': s.ingredient_name,
                    'category': s.category,
                    'suggested_quantity': s.suggested_quantity,
                    'unit': s.unit,
                    'reason': s.reason,
                    'urgency': s.urgency
                }
                for s in suggestions
            ]
        }
        
        return report
    
    def export_report_text(self, report: Dict[str, Any]) -> str:
        """将报告导出为文本格式"""
        lines = []
        lines.append("=" * 60)
        lines.append(f"智能冰箱管家 - 消耗分析报告")
        lines.append(f"报告周期: {report['period']}")
        lines.append("=" * 60)
        lines.append("")
        
        # 摘要
        lines.append("【一、月度摘要】")
        lines.append("-" * 60)
        summary = report['summary']
        lines.append(f"• 总消耗次数: {summary['total_consumptions']} 次")
        lines.append(f"• 总消耗食材量: {summary['total_ingredients_used']:.1f} 单位")
        lines.append(f"• 平均日消耗量: {summary['average_daily_consumption']:.1f} 单位")
        lines.append(f"• 过期食材数: {summary['expired_count']} 种")
        lines.append(f"• 估计浪费金额: ¥{summary['estimated_wasted_value']:.2f}")
        lines.append("")
        
        # 热门食材
        lines.append("【二、最常消耗的食材】")
        lines.append("-" * 60)
        for i, ing in enumerate(report['top_ingredients'], 1):
            lines.append(f"{i}. {ing['name']}: 使用{ing['usage_count']}次, 共{ing['total_quantity']}{ing.get('unit', '')}")
        lines.append("")
        
        # 分类统计
        lines.append("【三、分类消耗统计】")
        lines.append("-" * 60)
        for cat in report['category_breakdown']:
            lines.append(f"• {cat['category']}: {cat['total_quantity']:.1f} 单位")
        lines.append("")
        
        # 浪费分析
        waste = report['waste_analysis']
        if waste['expired_items']:
            lines.append("【四、过期食材明细】")
            lines.append("-" * 60)
            for item in waste['expired_items']:
                lines.append(f"• {item['name']} ({item['category']}): {item['quantity']}{item['unit']}, 已过期{item['expired_days_ago']}天")
            lines.append("")
        
        # 采购建议
        if report['purchase_suggestions']:
            lines.append("【五、采购建议】")
            lines.append("-" * 60)
            urgency_map = {'high': '高', 'medium': '中', 'low': '低'}
            for s in report['purchase_suggestions']:
                urgency = urgency_map.get(s['urgency'], s['urgency'])
                lines.append(f"• [{ urgency}优先级] {s['name']}: 建议采购{s['suggested_quantity']}{s['unit']} ({s['reason']})")
            lines.append("")
        
        # 小贴士
        lines.append("【六、减少浪费小贴士】")
        lines.append("-" * 60)
        for i, tip in enumerate(waste['waste_prevention_tips'], 1):
            lines.append(f"{i}. {tip}")
        
        lines.append("")
        lines.append("=" * 60)
        lines.append(f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("=" * 60)
        
        return "\n".join(lines)
