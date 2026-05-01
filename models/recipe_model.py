"""
食谱模型
封装食谱推荐相关的业务逻辑
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum

from core.exceptions import handle_error, ErrorHandler
from config import messages


@dataclass
class Recipe:
    """食谱数据类"""
    id: Optional[int] = None
    name: str = ""
    category: str = ""
    difficulty: str = ""
    cook_time: int = 0
    ingredients: List[Dict[str, str]] = field(default_factory=list)
    instructions: List[str] = field(default_factory=list)
    image_url: str = ""
    source_url: str = ""


@dataclass
class RecipeRecommendation:
    """食谱推荐结果"""
    recipe: Recipe
    available_ingredients: List[Dict[str, str]] = field(default_factory=list)
    missing_ingredients: List[Dict[str, str]] = field(default_factory=list)
    match_score: float = 0.0
    
    @property
    def is_complete(self) -> bool:
        """是否食材齐全"""
        return len(self.missing_ingredients) == 0
    
    @property
    def match_percentage(self) -> str:
        """匹配百分比显示"""
        return f"{self.match_score * 100:.0f}%"


@dataclass
class ShoppingItem:
    """购物清单项"""
    name: str
    quantity: str
    unit: str
    needed_for_recipes: List[str]


class RecipeModel:
    """
    食谱模型
    封装食谱推荐相关的业务逻辑
    """
    
    def __init__(self, recipe_recommender=None, ingredient_model=None):
        """
        构造函数
        支持依赖注入
        """
        self._recommender = recipe_recommender
        self._ingredient_model = ingredient_model
        
        self._error_handler = ErrorHandler()
        self._module_name = "RecipeModel"
    
    @property
    def recommender(self):
        """延迟初始化推荐器"""
        if self._recommender is None:
            from recipe.recipe_recommender import RecipeRecommender
            self._recommender = RecipeRecommender()
        return self._recommender
    
    @property
    def ingredient_model(self):
        """延迟初始化食材模型"""
        if self._ingredient_model is None:
            from models.ingredient_model import IngredientModel
            self._ingredient_model = IngredientModel()
        return self._ingredient_model
    
    def get_recommendations(self, max_results: int = 10) -> List[RecipeRecommendation]:
        """
        获取食谱推荐
        """
        with handle_error(self._module_name) as ctx:
            # 获取当前库存
            available_ingredients = self._get_available_ingredients_data()
            
            # 获取推荐
            raw_recommendations = self.recommender.recommend_recipes(
                available_ingredients=available_ingredients,
                max_results=max_results
            )
            
            # 转换为数据类
            recommendations = []
            for raw in raw_recommendations:
                recipe = Recipe(
                    id=raw.recipe.id,
                    name=raw.recipe.name,
                    category=raw.recipe.category,
                    difficulty=raw.recipe.difficulty,
                    cook_time=raw.recipe.cook_time,
                    ingredients=raw.recipe.ingredients,
                    instructions=raw.recipe.instructions,
                    image_url=raw.recipe.image_url,
                    source_url=raw.recipe.source_url
                )
                
                rec = RecipeRecommendation(
                    recipe=recipe,
                    available_ingredients=raw.available_ingredients,
                    missing_ingredients=raw.missing_ingredients,
                    match_score=raw.match_score
                )
                recommendations.append(rec)
            
            return recommendations
        
        return []
    
    def _get_available_ingredients_data(self) -> List[Dict[str, Any]]:
        """
        获取可用食材数据（用于推荐）
        内部方法，不对外暴露
        """
        # 直接访问推荐器的方法获取原始数据格式
        # 这是一个简化实现，实际项目中应该有更清晰的接口
        from database.db_manager import DatabaseManager
        db = DatabaseManager()
        return db.get_all_ingredients()
    
    def get_recipe_by_id(self, recipe_id: int) -> Optional[Recipe]:
        """
        根据ID获取食谱详情
        """
        with handle_error(self._module_name) as ctx:
            raw_recipe = self.recommender.get_recipe_by_id(recipe_id)
            if raw_recipe:
                return Recipe(
                    id=raw_recipe.id,
                    name=raw_recipe.name,
                    category=raw_recipe.category,
                    difficulty=raw_recipe.difficulty,
                    cook_time=raw_recipe.cook_time,
                    ingredients=raw_recipe.ingredients,
                    instructions=raw_recipe.instructions,
                    image_url=raw_recipe.image_url,
                    source_url=raw_recipe.source_url
                )
            return None
        
        return None
    
    def search_recipes(self, keyword: str) -> List[Recipe]:
        """
        搜索食谱
        """
        with handle_error(self._module_name) as ctx:
            raw_recipes = self.recommender.search_recipes(keyword)
            return [
                Recipe(
                    id=r.id,
                    name=r.name,
                    category=r.category,
                    difficulty=r.difficulty,
                    cook_time=r.cook_time,
                    ingredients=r.ingredients,
                    instructions=r.instructions,
                    image_url=r.image_url,
                    source_url=r.source_url
                )
                for r in raw_recipes
            ]
        
        return []
    
    def generate_shopping_list(self, recommendations: List[RecipeRecommendation]) -> List[ShoppingItem]:
        """
        根据推荐生成购物清单
        """
        shopping_dict: Dict[str, ShoppingItem] = {}
        
        for rec in recommendations:
            for missing in rec.missing_ingredients:
                name = missing.get('name', '')
                if not name:
                    continue
                
                if name not in shopping_dict:
                    shopping_dict[name] = ShoppingItem(
                        name=name,
                        quantity=missing.get('quantity', ''),
                        unit=missing.get('unit', ''),
                        needed_for_recipes=[]
                    )
                
                if rec.recipe.name not in shopping_dict[name].needed_for_recipes:
                    shopping_dict[name].needed_for_recipes.append(rec.recipe.name)
        
        return list(shopping_dict.values())
    
    def get_formatted_match_message(self, recommendation: RecipeRecommendation) -> str:
        """
        获取格式化的匹配消息
        """
        available = len(recommendation.available_ingredients)
        missing = len(recommendation.missing_ingredients)
        total = available + missing
        
        if missing == 0:
            return messages.status.ingredients_complete.format(available=available, total=total)
        else:
            return messages.status.ingredients_missing.format(
                missing=missing, available=available, total=total
            )
    
    def get_formatted_ingredients_text(self, recommendation: RecipeRecommendation) -> str:
        """
        获取格式化的食材列表文本
        """
        lines = []
        
        # 已有食材
        if recommendation.available_ingredients:
            lines.append(messages.title.required_ingredients)
            lines.append("")
            lines.append("✅ 已有食材:")
            for ing in recommendation.available_ingredients:
                qty = ing.get('quantity', '')
                unit = ing.get('unit', '')
                line = f"  • {ing['name']}"
                if qty:
                    line += f" {qty}"
                if unit:
                    line += f" {unit}"
                lines.append(line)
        
        # 缺少食材
        if recommendation.missing_ingredients:
            if recommendation.available_ingredients:
                lines.append("")
            lines.append("❌ 缺少食材:")
            for ing in recommendation.missing_ingredients:
                qty = ing.get('quantity', '')
                unit = ing.get('unit', '')
                line = f"  • {ing['name']}"
                if qty:
                    line += f" {qty}"
                if unit:
                    line += f" {unit}"
                lines.append(line)
        
        return "\n".join(lines)
    
    def get_formatted_instructions_text(self, recipe: Recipe) -> str:
        """
        获取格式化的烹饪步骤文本
        """
        if not recipe.instructions:
            return "暂无详细步骤"
        
        lines = []
        for i, step in enumerate(recipe.instructions, 1):
            lines.append(f"{i}. {step}")
            lines.append("")
        
        return "\n".join(lines)
