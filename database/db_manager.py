import sqlite3
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from contextlib import contextmanager
from config import Config

class DatabaseManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self.db_path = str(Config.DB_PATH)
        self._initialized = True
        self._initialize_database()
    
    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _initialize_database(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 创建食材库存表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ingredients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    quantity REAL NOT NULL DEFAULT 1,
                    unit TEXT NOT NULL DEFAULT '个',
                    purchase_date DATE NOT NULL,
                    expiry_date DATE NOT NULL,
                    storage_location TEXT,
                    notes TEXT,
                    image_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建消耗记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS consumption_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ingredient_id INTEGER NOT NULL,
                    quantity_used REAL NOT NULL,
                    consumption_date DATE NOT NULL,
                    meal_type TEXT,  -- 早餐、午餐、晚餐、零食等
                    notes TEXT,
                    FOREIGN KEY (ingredient_id) REFERENCES ingredients (id)
                )
            ''')
            
            # 创建食谱表（本地缓存）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS recipes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    category TEXT,
                    difficulty TEXT,
                    cook_time INTEGER,
                    ingredients TEXT NOT NULL,  -- JSON格式存储
                    instructions TEXT,  -- JSON格式存储
                    image_url TEXT,
                    source_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建索引以提高查询性能
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_ingredients_expiry ON ingredients(expiry_date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_ingredients_category ON ingredients(category)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_consumption_logs_date ON consumption_logs(consumption_date)')
            
            conn.commit()
    
    # ==================== 食材管理方法 ====================
    
    def add_ingredient(self, name: str, category: str, quantity: float, unit: str,
                       purchase_date: str, expiry_date: str, storage_location: str = "",
                       notes: str = "", image_path: str = "") -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO ingredients 
                (name, category, quantity, unit, purchase_date, expiry_date, 
                 storage_location, notes, image_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, category, quantity, unit, purchase_date, expiry_date,
                  storage_location, notes, image_path))
            conn.commit()
            return cursor.lastrowid
    
    def update_ingredient(self, ingredient_id: int, **kwargs) -> bool:
        valid_fields = ['name', 'category', 'quantity', 'unit', 'purchase_date',
                       'expiry_date', 'storage_location', 'notes', 'image_path']
        
        update_fields = []
        update_values = []
        
        for field, value in kwargs.items():
            if field in valid_fields:
                update_fields.append(f"{field} = ?")
                update_values.append(value)
        
        if not update_fields:
            return False
        
        update_fields.append("updated_at = CURRENT_TIMESTAMP")
        update_values.append(ingredient_id)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f'''
                UPDATE ingredients 
                SET {', '.join(update_fields)}
                WHERE id = ?
            ''', update_values)
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_ingredient(self, ingredient_id: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM ingredients WHERE id = ?', (ingredient_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def get_ingredient(self, ingredient_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM ingredients WHERE id = ?', (ingredient_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_ingredients(self, category: str = None, sort_by: str = 'expiry_date',
                           ascending: bool = True) -> List[Dict[str, Any]]:
        query = 'SELECT * FROM ingredients WHERE 1=1'
        params = []
        
        if category:
            query += ' AND category = ?'
            params.append(category)
        
        valid_sort_fields = ['name', 'category', 'expiry_date', 'purchase_date', 'quantity']
        if sort_by in valid_sort_fields:
            order = 'ASC' if ascending else 'DESC'
            query += f' ORDER BY {sort_by} {order}'
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_expiring_ingredients(self, days: int = 3) -> List[Dict[str, Any]]:
        today = datetime.now().strftime('%Y-%m-%d')
        expiry_threshold = (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM ingredients 
                WHERE expiry_date <= ? AND expiry_date >= ?
                ORDER BY expiry_date ASC
            ''', (expiry_threshold, today))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_expired_ingredients(self) -> List[Dict[str, Any]]:
        today = datetime.now().strftime('%Y-%m-%d')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM ingredients 
                WHERE expiry_date < ?
                ORDER BY expiry_date ASC
            ''', (today,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    # ==================== 消耗记录方法 ====================
    
    def add_consumption(self, ingredient_id: int, quantity_used: float, 
                        consumption_date: str = None, meal_type: str = "",
                        notes: str = "") -> int:
        if consumption_date is None:
            consumption_date = datetime.now().strftime('%Y-%m-%d')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 记录消耗
            cursor.execute('''
                INSERT INTO consumption_logs 
                (ingredient_id, quantity_used, consumption_date, meal_type, notes)
                VALUES (?, ?, ?, ?, ?)
            ''', (ingredient_id, quantity_used, consumption_date, meal_type, notes))
            
            # 更新库存
            cursor.execute('''
                UPDATE ingredients 
                SET quantity = quantity - ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (quantity_used, ingredient_id))
            
            # 如果数量为0，删除记录或标记为已用完
            cursor.execute('''
                DELETE FROM ingredients 
                WHERE id = ? AND quantity <= 0
            ''', (ingredient_id,))
            
            conn.commit()
            return cursor.lastrowid
    
    def get_consumption_stats(self, days: int = 30) -> Dict[str, Any]:
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 按食材分类统计消耗
            cursor.execute('''
                SELECT i.category, SUM(cl.quantity_used) as total_quantity
                FROM consumption_logs cl
                JOIN ingredients i ON cl.ingredient_id = i.id
                WHERE cl.consumption_date >= ?
                GROUP BY i.category
                ORDER BY total_quantity DESC
            ''', (start_date,))
            category_stats = [dict(row) for row in cursor.fetchall()]
            
            # 按日期统计消耗
            cursor.execute('''
                SELECT consumption_date, COUNT(*) as count, SUM(quantity_used) as total_quantity
                FROM consumption_logs
                WHERE consumption_date >= ?
                GROUP BY consumption_date
                ORDER BY consumption_date DESC
            ''', (start_date,))
            daily_stats = [dict(row) for row in cursor.fetchall()]
            
            # 最常消耗的食材
            cursor.execute('''
                SELECT i.name, COUNT(*) as usage_count, SUM(cl.quantity_used) as total_quantity
                FROM consumption_logs cl
                JOIN ingredients i ON cl.ingredient_id = i.id
                WHERE cl.consumption_date >= ?
                GROUP BY i.name
                ORDER BY usage_count DESC
                LIMIT 10
            ''', (start_date,))
            top_ingredients = [dict(row) for row in cursor.fetchall()]
            
            return {
                'category_stats': category_stats,
                'daily_stats': daily_stats,
                'top_ingredients': top_ingredients,
                'period_days': days
            }
    
    # ==================== 食谱管理方法 ====================
    
    def add_recipe(self, name: str, ingredients: str, category: str = "",
                   difficulty: str = "", cook_time: int = 0, instructions: str = "",
                   image_url: str = "", source_url: str = "") -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT OR IGNORE INTO recipes 
                    (name, category, difficulty, cook_time, ingredients, instructions, image_url, source_url)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (name, category, difficulty, cook_time, ingredients, instructions, image_url, source_url))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                return 0
    
    def search_recipes_by_ingredients(self, ingredients: List[str]) -> List[Dict[str, Any]]:
        # 简单的本地搜索，实际项目中可使用更复杂的算法
        ingredient_list = [ing.lower() for ing in ingredients]
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM recipes')
            rows = cursor.fetchall()
            
            matching_recipes = []
            for row in rows:
                recipe_ingredients = row['ingredients'].lower()
                matches = sum(1 for ing in ingredient_list if ing in recipe_ingredients)
                if matches > 0:
                    recipe_dict = dict(row)
                    recipe_dict['match_count'] = matches
                    matching_recipes.append(recipe_dict)
            
            return sorted(matching_recipes, key=lambda x: x['match_count'], reverse=True)
