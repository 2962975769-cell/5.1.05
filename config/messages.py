"""
消息资源文件
包含所有用户可见的字符串消息
便于国际化和统一管理
"""

from dataclasses import dataclass
from typing import Dict


@dataclass
class CommonMessages:
    """通用消息"""
    confirm: str = "确认"
    cancel: str = "取消"
    save: str = "保存"
    delete: str = "删除"
    edit: str = "编辑"
    add: str = "添加"
    refresh: str = "刷新"
    close: str = "关闭"
    ok: str = "确定"
    yes: str = "是"
    no: str = "否"


@dataclass
class TitleMessages:
    """标题消息"""
    app_title: str = "🧊 智能冰箱管家"
    alert_title: str = "⚠️ 预警提示"
    ingredient_list: str = "📋 食材库存"
    ingredient_detail: str = "📝 食材详情"
    recipe_recommendation: str = "🍳 食谱推荐"
    analytics: str = "📊 数据分析"
    basic_info: str = "基本信息"
    expiry_status: str = "过期状态"
    recommended_recipes: str = "推荐食谱"
    recipe_detail: str = "食谱详情"
    required_ingredients: str = "所需食材"
    cooking_steps: str = "烹饪步骤"
    summary_30d: str = "统计摘要（最近30天）"
    top_ingredients: str = "最常消耗的食材"
    purchase_suggestions: str = "采购建议"
    waste_analysis: str = "🧐 浪费分析报告"
    monthly_report: str = "月度消耗报告"
    about: str = "关于"


@dataclass
class InfoMessages:
    """信息提示消息"""
    all_good: str = "✅ 所有食材状态良好"
    select_ingredient: str = "请先选择一个食材"
    select_recipe: str = "选择一个食谱查看详情"
    no_consumption: str = "暂无消耗记录"
    no_suggestions: str = "✅ 库存充足，暂无采购建议"
    add_success: str = "添加成功"
    edit_success: str = "更新成功"
    delete_success: str = "删除成功"
    save_success: str = "保存成功"
    recognize_success: str = "识别成功"
    report_saved: str = "报告已保存到: {path}"
    camera_instruction: str = "摄像头即将打开，请将食材对准摄像头，按 's' 键拍照，按 'q' 键退出"
    camera_s_key: str = "按 's' 键拍照，按 'q' 键退出"
    align_food: str = "将食材对准摄像头"
    photo_success: str = "拍照成功！正在识别..."


@dataclass
class WarningMessages:
    """警告消息"""
    no_recognition: str = "未能识别到食材"
    user_cancelled: str = "用户取消了拍照"
    camera_unavailable: str = "无法打开摄像头"
    image_read_failed: str = "无法读取图片: {path}"


@dataclass
class ErrorMessages:
    """错误消息"""
    app_start_failed: str = "应用启动失败: {error}"
    operation_failed: str = "操作失败: {error}"
    delete_failed: str = "删除失败"
    save_failed: str = "保存失败: {error}"
    recognize_failed: str = "识别失败: {error}"
    report_failed: str = "生成报告失败: {error}"
    analysis_failed: str = "分析失败: {error}"
    get_info_failed: str = "无法获取食材信息"
    invalid_input: str = "请输入有效的{field}"
    invalid_quantity: str = "请输入有效的数量"
    invalid_date_format: str = "{field}格式错误，请使用 YYYY-MM-DD 格式"
    field_required: str = "请输入{field}"
    category_required: str = "请选择食材分类"
    name_required: str = "请输入食材名称"
    network_error: str = "网络连接失败，请检查网络"
    database_error: str = "数据操作失败，请重试"
    file_error: str = "文件操作失败，请检查权限"


@dataclass
class ConfirmMessages:
    """确认消息"""
    confirm_delete: str = "确定要删除食材「{name}」吗？"


@dataclass
class StatusMessages:
    """状态消息"""
    no_selection: str = "未选择食材"
    expired_days: str = "❌ 已过期 {days} 天"
    expires_today: str = "⚠️ 今天过期"
    remaining_days: str = "📅 剩余 {days} 天 ({status})"
    ingredients_complete: str = "✅ 食材齐全！({available}/{total})"
    ingredients_missing: str = "⚠️ 缺少 {missing} 种食材 ({available}/{total})"


@dataclass
class AlertMessages:
    """预警消息"""
    expired_items: str = "⚠️ 有 {count} 种食材已过期"
    critical_items: str = "🚨 有 {count} 种食材即将过期（1天内）"
    warning_items: str = "⚠️ 有 {count} 种食材临期（3天内）"


@dataclass
class AboutMessages:
    """关于对话框消息"""
    app_info: str = """🧊 智能冰箱管家 v1.0

一款智能的家庭食材管理应用

功能特点:
• 拍照识别食材
• 智能库存管理
• 保质期预警
• 食谱推荐
• 消耗分析

帮助您减少食物浪费，优化采购计划！"""


@dataclass
class UIText:
    """UI界面文本"""
    # 工具栏按钮
    btn_add: str = "➕ 添加"
    btn_camera: str = "📷 拍照识别"
    btn_image: str = "🖼️ 图片识别"
    btn_refresh: str = "🔄 刷新"
    btn_edit: str = "✏️ 编辑"
    btn_delete: str = "🗑️ 删除"
    btn_mark_used: str = "✅ 标记已使用"
    btn_refresh_recommendation: str = "🔄 刷新推荐"
    btn_generate_report: str = "📄 生成月度报告"
    btn_waste_analysis: str = "⚠️ 浪费分析"
    btn_save_report: str = "保存报告"
    
    # 筛选标签
    label_category: str = "分类:"
    label_sort: str = "排序:"
    label_all: str = "全部"
    
    # 排序选项
    sort_by_expiry: str = "保质期"
    sort_by_name: str = "名称"
    sort_by_category: str = "分类"
    sort_by_quantity: str = "数量"
    sort_by_purchase_date: str = "购买日期"
    
    # 添加/编辑对话框标签
    label_name: str = "食材名称 *:"
    label_category_edit: str = "分类 *:"
    label_quantity: str = "数量 *:"
    label_unit: str = "单位:"
    label_purchase_date: str = "购买日期 *:"
    label_expiry_date: str = "保质期截止 *:"
    label_storage: str = "存储位置:"
    label_notes: str = "备注:"
    label_required: str = "* 为必填项"
    label_auto_calculate: str = "智能估算"
    
    # 存储位置选项
    storage_options = ["", "冷藏室", "冷冻室", "保鲜层", "常温"]
    
    # 单位选项
    unit_options = ["个", "斤", "克", "千克", "盒", "瓶", "袋", "根", "棵", "包", "块", "罐"]
    
    # 标记已使用对话框
    label_current_stock: str = "当前库存: {quantity} {unit}"
    label_usage_quantity: str = "使用数量:"
    
    # 识别结果对话框
    title_recognition_result: str = "识别结果"
    instruction_recognition: str = "提示: 双击取消勾选不添加的食材，然后点击确认添加"
    btn_confirm_add: str = "确认添加选中的食材"
    
    # 统计标签
    stat_total_consumptions: str = "总消耗次数"
    stat_total_ingredients: str = "总消耗食材量"
    stat_average_daily: str = "平均日消耗量"
    stat_expired_count: str = "过期食材数"
    
    # 优先级标签
    urgency_high: str = "🔴 高优先级"
    urgency_medium: str = "🟡 中优先级"
    urgency_low: str = "🟢 低优先级"
    
    # 减少浪费小贴士
    waste_prevention_tips = [
        "定期检查冰箱，及时处理临期食材",
        "根据实际需求采购，避免过量购买",
        "合理规划每餐，减少剩菜剩饭",
        "了解不同食材的最佳保存方式",
        "使用保鲜盒、保鲜膜等延长食材保质期",
        "将易过期的食材放在显眼位置提醒自己",
        "记录食材消耗习惯，优化采购计划",
        "考虑将剩余食材制作成其他菜品"
    ]


class Messages:
    """
    消息资源聚合类
    """
    
    # 单例模式
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.common = CommonMessages()
        self.title = TitleMessages()
        self.info = InfoMessages()
        self.warning = WarningMessages()
        self.error = ErrorMessages()
        self.confirm = ConfirmMessages()
        self.status = StatusMessages()
        self.alert = AlertMessages()
        self.about = AboutMessages()
        self.ui = UIText()
        
        self._initialized = True
    
    @classmethod
    def get_instance(cls) -> 'Messages':
        """获取单例实例"""
        return cls()


# 便捷访问
messages = Messages.get_instance()
