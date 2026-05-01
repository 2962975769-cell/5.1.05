"""
应用程序配置
包含路径、API配置、分类等核心配置
"""

import os
from pathlib import Path

# 尝试获取正确的基础路径
# 当从 config 目录导入时，需要向上一级获取项目根目录
if '__file__' in globals():
    BASE_DIR = Path(__file__).parent.parent.absolute()
else:
    # 回退方案
    BASE_DIR = Path.cwd().absolute()


class Config:
    _instance = None
    
    # 项目基础路径
    BASE_DIR = BASE_DIR
    
    # 数据存储路径
    DATA_DIR = BASE_DIR / "data"
    DB_PATH = DATA_DIR / "fridge.db"
    
    # 模型文件路径
    MODELS_DIR = BASE_DIR / "models"
    FOOD_RECOGNITION_MODEL = MODELS_DIR / "food_model.h5"
    
    # 图片临时存储
    TEMP_IMAGE_DIR = DATA_DIR / "temp_images"
    
    # 食谱API配置（可选）
    RECIPE_API_URL = "https://api.spoonacular.com/recipes/findByIngredients"
    RECIPE_API_KEY = ""  # 用户需要自行配置API密钥
    
    # 保质期预警配置（天数）
    EXPIRY_WARNING_DAYS = 3  # 提前3天预警
    EXPIRY_CRITICAL_DAYS = 1  # 提前1天红色预警
    
    # 食材分类
    FOOD_CATEGORIES = {
        "蔬菜水果": ["蔬菜", "水果", "菌菇类"],
        "肉类海鲜": ["猪肉", "牛肉", "羊肉", "鸡肉", "鱼类", "海鲜"],
        "乳制品": ["牛奶", "酸奶", "奶酪", "黄油"],
        "饮料": ["果汁", "碳酸饮料", "茶饮料", "咖啡"],
        "粮油调料": ["米", "面", "油", "盐", "酱油", "醋", "调料"],
        "冷冻食品": ["冷冻肉类", "冷冻蔬菜", "速冻食品"],
        "其他": ["零食", "罐头", "其他"]
    }
    
    # 默认保质期（天）
    DEFAULT_SHELF_LIFE = {
        "新鲜蔬菜": 7,
        "新鲜水果": 5,
        "肉类（冷藏）": 3,
        "肉类（冷冻）": 180,
        "鱼类（冷藏）": 2,
        "鱼类（冷冻）": 90,
        "乳制品": 14,
        "饮料": 30,
        "粮油调料": 365,
        "冷冻食品": 180,
        "其他": 30
    }
    
    @classmethod
    def initialize(cls):
        # 创建必要的目录
        directories = [cls.DATA_DIR, cls.MODELS_DIR, cls.TEMP_IMAGE_DIR]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def get_default_shelf_life(cls, category):
        # 根据食材分类获取默认保质期
        for key, days in cls.DEFAULT_SHELF_LIFE.items():
            if category in key or key in category:
                return days
        return 30  # 默认30天
    
    @classmethod
    def get_all_categories(cls):
        # 获取所有食材分类
        categories = []
        for cat_list in cls.FOOD_CATEGORIES.values():
            categories.extend(cat_list)
        return categories
