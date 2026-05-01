import json
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from config import Config
from database.db_manager import DatabaseManager

@dataclass
class Recipe:
    id: int
    name: str
    category: str
    difficulty: str
    cook_time: int
    ingredients: List[Dict[str, str]]
    instructions: List[str]
    image_url: str
    source_url: str

@dataclass
class RecipeRecommendation:
    recipe: Recipe
    available_ingredients: List[Dict[str, str]]
    missing_ingredients: List[Dict[str, str]]
    match_score: float

class RecipeRecommender:
    _instance = None
    
    # 内置的示例食谱数据库
    BUILTIN_RECIPES = [
        {
            "name": "番茄炒蛋",
            "category": "家常菜",
            "difficulty": "简单",
            "cook_time": 15,
            "ingredients": [
                {"name": "西红柿", "quantity": "2", "unit": "个"},
                {"name": "鸡蛋", "quantity": "3", "unit": "个"},
                {"name": "盐", "quantity": "适量", "unit": "克"},
                {"name": "油", "quantity": "适量", "unit": "毫升"},
                {"name": "葱", "quantity": "少许", "unit": "根"}
            ],
            "instructions": [
                "西红柿洗净切块，鸡蛋打散加少许盐",
                "锅中放油，油热后倒入鸡蛋液，炒至金黄盛出",
                "锅中再放少许油，放入西红柿翻炒出汁",
                "加入炒好的鸡蛋，加盐调味，翻炒均匀",
                "撒上葱花即可出锅"
            ],
            "image_url": "",
            "source_url": ""
        },
        {
            "name": "青椒肉丝",
            "category": "家常菜",
            "difficulty": "中等",
            "cook_time": 20,
            "ingredients": [
                {"name": "猪肉", "quantity": "200", "unit": "克"},
                {"name": "青椒", "quantity": "3", "unit": "个"},
                {"name": "蒜", "quantity": "3", "unit": "瓣"},
                {"name": "姜", "quantity": "少许", "unit": "克"},
                {"name": "酱油", "quantity": "适量", "unit": "毫升"},
                {"name": "盐", "quantity": "适量", "unit": "克"},
                {"name": "淀粉", "quantity": "适量", "unit": "克"}
            ],
            "instructions": [
                "猪肉切丝，加酱油、淀粉腌制10分钟",
                "青椒切丝，蒜切片，姜切丝",
                "锅中放油，油热后放入肉丝滑炒至变色盛出",
                "锅中留底油，放入蒜片、姜丝爆香",
                "加入青椒丝翻炒至断生",
                "加入肉丝，加盐调味，翻炒均匀即可"
            ],
            "image_url": "",
            "source_url": ""
        },
        {
            "name": "蒜蓉西兰花",
            "category": "素菜",
            "difficulty": "简单",
            "cook_time": 10,
            "ingredients": [
                {"name": "西兰花", "quantity": "1", "unit": "棵"},
                {"name": "大蒜", "quantity": "5", "unit": "瓣"},
                {"name": "盐", "quantity": "适量", "unit": "克"},
                {"name": "油", "quantity": "适量", "unit": "毫升"},
                {"name": "生抽", "quantity": "少许", "unit": "毫升"}
            ],
            "instructions": [
                "西兰花切小朵，洗净备用",
                "大蒜切末",
                "锅中放水烧开，加少许盐，放入西兰花焯水1分钟",
                "捞出西兰花过凉水，沥干水分",
                "锅中放油，油热后放入蒜末爆香",
                "加入西兰花翻炒，加盐、生抽调味即可"
            ],
            "image_url": "",
            "source_url": ""
        },
        {
            "name": "红烧茄子",
            "category": "家常菜",
            "difficulty": "中等",
            "cook_time": 25,
            "ingredients": [
                {"name": "茄子", "quantity": "2", "unit": "个"},
                {"name": "猪肉", "quantity": "100", "unit": "克"},
                {"name": "蒜", "quantity": "4", "unit": "瓣"},
                {"name": "姜", "quantity": "少许", "unit": "克"},
                {"name": "酱油", "quantity": "适量", "unit": "毫升"},
                {"name": "老抽", "quantity": "少许", "unit": "毫升"},
                {"name": "糖", "quantity": "少许", "unit": "克"},
                {"name": "盐", "quantity": "适量", "unit": "克"}
            ],
            "instructions": [
                "茄子切滚刀块，用淡盐水浸泡10分钟",
                "猪肉切末，蒜切末，姜切末",
                "茄子沥干水分，锅中放油，油热后放入茄子炸至金黄盛出",
                "锅中留底油，放入肉末炒至变色",
                "加入蒜末、姜末爆香",
                "加入茄子，加酱油、老抽、糖、盐调味",
                "加少许水焖煮3分钟，大火收汁即可"
            ],
            "image_url": "",
            "source_url": ""
        },
        {
            "name": "土豆炖牛肉",
            "category": "炖菜",
            "difficulty": "中等",
            "cook_time": 90,
            "ingredients": [
                {"name": "牛肉", "quantity": "500", "unit": "克"},
                {"name": "土豆", "quantity": "2", "unit": "个"},
                {"name": "胡萝卜", "quantity": "1", "unit": "根"},
                {"name": "洋葱", "quantity": "1", "unit": "个"},
                {"name": "姜", "quantity": "3", "unit": "片"},
                {"name": "料酒", "quantity": "适量", "unit": "毫升"},
                {"name": "酱油", "quantity": "适量", "unit": "毫升"},
                {"name": "盐", "quantity": "适量", "unit": "克"}
            ],
            "instructions": [
                "牛肉切块，冷水下锅焯水，撇去浮沫",
                "土豆、胡萝卜、洋葱切块",
                "锅中放油，油热后放入姜片爆香",
                "加入牛肉块翻炒，加料酒、酱油调味",
                "加入没过牛肉的水，大火烧开后转小火炖60分钟",
                "加入土豆、胡萝卜、洋葱，继续炖20分钟",
                "加盐调味，大火收汁即可"
            ],
            "image_url": "",
            "source_url": ""
        },
        {
            "name": "黄瓜炒蛋",
            "category": "家常菜",
            "difficulty": "简单",
            "cook_time": 10,
            "ingredients": [
                {"name": "黄瓜", "quantity": "2", "unit": "根"},
                {"name": "鸡蛋", "quantity": "3", "unit": "个"},
                {"name": "盐", "quantity": "适量", "unit": "克"},
                {"name": "油", "quantity": "适量", "unit": "毫升"},
                {"name": "葱", "quantity": "少许", "unit": "根"}
            ],
            "instructions": [
                "黄瓜切片，鸡蛋打散加少许盐",
                "锅中放油，油热后倒入鸡蛋液，炒至金黄盛出",
                "锅中再放少许油，放入黄瓜片翻炒",
                "加入炒好的鸡蛋，加盐调味",
                "撒上葱花即可出锅"
            ],
            "image_url": "",
            "source_url": ""
        },
        {
            "name": "酸辣土豆丝",
            "category": "素菜",
            "difficulty": "简单",
            "cook_time": 15,
            "ingredients": [
                {"name": "土豆", "quantity": "2", "unit": "个"},
                {"name": "干辣椒", "quantity": "3", "unit": "个"},
                {"name": "蒜", "quantity": "3", "unit": "瓣"},
                {"name": "醋", "quantity": "适量", "unit": "毫升"},
                {"name": "盐", "quantity": "适量", "unit": "克"},
                {"name": "油", "quantity": "适量", "unit": "毫升"}
            ],
            "instructions": [
                "土豆去皮切丝，用清水浸泡去除淀粉",
                "干辣椒切段，蒜切片",
                "土豆丝沥干水分",
                "锅中放油，油热后放入干辣椒、蒜片爆香",
                "加入土豆丝大火快炒",
                "加醋、盐调味，翻炒均匀即可"
            ],
            "image_url": "",
            "source_url": ""
        },
        {
            "name": "清蒸鱼",
            "category": "海鲜",
            "difficulty": "中等",
            "cook_time": 20,
            "ingredients": [
                {"name": "鱼", "quantity": "1", "unit": "条"},
                {"name": "姜", "quantity": "适量", "unit": "克"},
                {"name": "葱", "quantity": "适量", "unit": "根"},
                {"name": "料酒", "quantity": "适量", "unit": "毫升"},
                {"name": "蒸鱼豉油", "quantity": "适量", "unit": "毫升"},
                {"name": "油", "quantity": "适量", "unit": "毫升"}
            ],
            "instructions": [
                "鱼洗净，两面划几刀，抹上料酒和盐",
                "鱼身上放姜片和葱段",
                "水开后放入鱼，大火蒸8-10分钟",
                "取出鱼，倒掉盘中的水",
                "鱼身上放新鲜葱丝，淋上蒸鱼豉油",
                "锅中烧热油，淋在葱丝上即可"
            ],
            "image_url": "",
            "source_url": ""
        }
    ]
    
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
        self._initialize_recipes()
    
    def _initialize_recipes(self):
        """初始化内置食谱到数据库"""
        for recipe_data in self.BUILTIN_RECIPES:
            self.db.add_recipe(
                name=recipe_data['name'],
                ingredients=json.dumps(recipe_data['ingredients'], ensure_ascii=False),
                category=recipe_data['category'],
                difficulty=recipe_data['difficulty'],
                cook_time=recipe_data['cook_time'],
                instructions=json.dumps(recipe_data['instructions'], ensure_ascii=False),
                image_url=recipe_data['image_url'],
                source_url=recipe_data['source_url']
            )
    
    def get_available_ingredients(self) -> List[Dict[str, Any]]:
        """获取当前可用的食材列表"""
        return self.db.get_all_ingredients(sort_by='expiry_date')
    
    def _parse_ingredients(self, ingredients_json: str) -> List[Dict[str, str]]:
        """解析食材JSON字符串"""
        try:
            return json.loads(ingredients_json)
        except:
            return []
    
    def _parse_instructions(self, instructions_json: str) -> List[str]:
        """解析步骤JSON字符串"""
        try:
            return json.loads(instructions_json)
        except:
            return []
    
    def _is_ingredient_available(self, recipe_ingredient: Dict[str, str], 
                                   available_ingredients: List[Dict[str, Any]]) -> bool:
        """检查食谱食材是否在可用食材中"""
        recipe_name = recipe_ingredient['name'].lower()
        
        for available in available_ingredients:
            available_name = available['name'].lower()
            
            # 模糊匹配
            if (recipe_name in available_name or 
                available_name in recipe_name or
                any(word in available_name for word in recipe_name.split())):
                return True
        
        return False
    
    def recommend_recipes(self, available_ingredients: List[Dict[str, Any]] = None,
                         max_results: int = 10) -> List[RecipeRecommendation]:
        """
        根据可用食材推荐食谱
        """
        if available_ingredients is None:
            available_ingredients = self.get_available_ingredients()
        
        if not available_ingredients:
            return []
        
        # 获取所有食谱
        all_recipes = self._get_all_recipes()
        
        recommendations = []
        
        for recipe in all_recipes:
            recipe_ingredients = self._parse_ingredients(recipe.get('ingredients', '[]'))
            
            available = []
            missing = []
            
            for ing in recipe_ingredients:
                if self._is_ingredient_available(ing, available_ingredients):
                    available.append(ing)
                else:
                    missing.append(ing)
            
            # 计算匹配分数
            total_ingredients = len(recipe_ingredients)
            if total_ingredients > 0:
                match_score = len(available) / total_ingredients
            else:
                match_score = 0
            
            # 只推荐有匹配食材的食谱
            if match_score > 0:
                recipe_obj = Recipe(
                    id=recipe['id'],
                    name=recipe['name'],
                    category=recipe.get('category', ''),
                    difficulty=recipe.get('difficulty', ''),
                    cook_time=recipe.get('cook_time', 0),
                    ingredients=recipe_ingredients,
                    instructions=self._parse_instructions(recipe.get('instructions', '[]')),
                    image_url=recipe.get('image_url', ''),
                    source_url=recipe.get('source_url', '')
                )
                
                recommendation = RecipeRecommendation(
                    recipe=recipe_obj,
                    available_ingredients=available,
                    missing_ingredients=missing,
                    match_score=match_score
                )
                
                recommendations.append(recommendation)
        
        # 按匹配分数排序
        recommendations.sort(key=lambda x: x.match_score, reverse=True)
        
        return recommendations[:max_results]
    
    def _get_all_recipes(self) -> List[Dict[str, Any]]:
        """获取所有食谱"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM recipes')
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_recipe_by_id(self, recipe_id: int) -> Optional[Recipe]:
        """根据ID获取食谱详情"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM recipes WHERE id = ?', (recipe_id,))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            recipe_dict = dict(row)
            
            return Recipe(
                id=recipe_dict['id'],
                name=recipe_dict['name'],
                category=recipe_dict.get('category', ''),
                difficulty=recipe_dict.get('difficulty', ''),
                cook_time=recipe_dict.get('cook_time', 0),
                ingredients=self._parse_ingredients(recipe_dict.get('ingredients', '[]')),
                instructions=self._parse_instructions(recipe_dict.get('instructions', '[]')),
                image_url=recipe_dict.get('image_url', ''),
                source_url=recipe_dict.get('source_url', '')
            )
    
    def search_recipes(self, keyword: str) -> List[Recipe]:
        """搜索食谱"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM recipes 
                WHERE name LIKE ? OR category LIKE ? OR ingredients LIKE ?
            ''', (f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'))
            rows = cursor.fetchall()
            
            recipes = []
            for row in rows:
                recipe_dict = dict(row)
                recipes.append(Recipe(
                    id=recipe_dict['id'],
                    name=recipe_dict['name'],
                    category=recipe_dict.get('category', ''),
                    difficulty=recipe_dict.get('difficulty', ''),
                    cook_time=recipe_dict.get('cook_time', 0),
                    ingredients=self._parse_ingredients(recipe_dict.get('ingredients', '[]')),
                    instructions=self._parse_instructions(recipe_dict.get('instructions', '[]')),
                    image_url=recipe_dict.get('image_url', ''),
                    source_url=recipe_dict.get('source_url', '')
                ))
            
            return recipes
    
    def get_shopping_list(self, recommendations: List[RecipeRecommendation]) -> List[Dict[str, Any]]:
        """
        根据推荐食谱生成购物清单
        返回缺少的食材列表
        """
        shopping_dict = {}
        
        for rec in recommendations:
            for missing in rec.missing_ingredients:
                name = missing['name']
                if name not in shopping_dict:
                    shopping_dict[name] = {
                        'name': name,
                        'quantity': missing.get('quantity', ''),
                        'unit': missing.get('unit', ''),
                        'needed_for': []
                    }
                shopping_dict[name]['needed_for'].append(rec.recipe.name)
        
        return list(shopping_dict.values())
