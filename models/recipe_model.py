"""
食谱模型
封装食谱推荐相关的业务逻辑

实现 IRecipeService 接口
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any

# 从核心层导入数据类和接口（不再重复定义）
from core import (
    IRecipeService, IIngredientService,
    Recipe, RecipeRecommendation
)

from core.exceptions import handle_error, ErrorHandler
from config import messages


@dataclass
class ShoppingItem:
    """购物清单项（内部使用的数据类）"""
    name: str
    quantity: str
    unit: str
    needed_for_recipes: List[str]


class RecipeModel(IRecipeService):
    """
    食谱模型
    
    实现 IRecipeService 接口
    
    设计原则：
    1. 依赖倒置：依赖于 IIngredientService 接口，而非具体实现
    2. 构造函数注入：所有依赖必须通过构造函数传入
    3. 单一职责：只负责食谱推荐的业务逻辑
    
    注意：
    - 这个类不再负责创建底层依赖
    - 底层依赖的创建移到了组装层（Composition Root）
    """
    
    def __init__(self, recipe_recommender=None, ingredient_service: IIngredientService = None):
        """
        构造函数
        
        Args:
            recipe_recommender: 食谱推荐器实例
            ingredient_service: 食材服务（必须实现 IIngredientService 接口）
        """
        self._recommender = recipe_recommender
        self._ingredient_service = ingredient_service
        
        self._error_handler = ErrorHandler()
        self._module_name = "RecipeModel"
    
    @property
    def recommender(self):
        """延迟初始化推荐器（向后兼容）"""
        if self._recommender is None:
            from recipe.recipe_recommender import RecipeRecommender
            self._recommender = RecipeRecommender()
        return self._recommender
    
    @property
    def ingredient_service(self):
        """延迟初始化食材服务（向后兼容）"""
        if self._ingredient_service is None:
            from models.ingredient_model import IngredientModel
            self._ingredient_service = IngredientModel()
        return self._ingredient_service
    
    # ==================== IRecipeService 接口实现 ====================
    
    def get_recommendations(self, max_results: int = 10) -> List[RecipeRecommendation]:
        """
        获取食谱推荐（IRecipeService 接口实现）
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
    
    def get_recipe_by_id(self, recipe_id: int) -> Optional[Recipe]:
        """
        根据ID获取食谱（IRecipeService 接口实现）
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
        搜索食谱（IRecipeService 接口实现）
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
    
    # ==================== 内部辅助方法 ====================
    
    def _get_available_ingredients_data(self) -> List[Dict[str, Any]]:
        """
        获取可用食材数据（用于推荐）
        内部方法，不对外暴露
        """
        from database.db_manager import DatabaseManager
        db = DatabaseManager()
        return db.get_all_ingredients()
    
    # ==================== 扩展方法（非接口必需） ====================
    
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
