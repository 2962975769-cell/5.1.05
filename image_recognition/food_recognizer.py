import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime
from config import Config
import json
import random

# 尝试导入OpenCV，如果失败则使用模拟模式
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("警告: OpenCV未安装，图像识别功能将使用模拟模式")

class FoodRecognizer:
    _instance = None
    
    # 常见食材数据库（模拟预训练模型的识别结果）
    COMMON_FOODS = {
        # 水果类
        "apple": {"name": "苹果", "category": "水果", "unit": "个", "shelf_life": 5},
        "banana": {"name": "香蕉", "category": "水果", "unit": "根", "shelf_life": 3},
        "orange": {"name": "橙子", "category": "水果", "unit": "个", "shelf_life": 7},
        "lemon": {"name": "柠檬", "category": "水果", "unit": "个", "shelf_life": 14},
        "grape": {"name": "葡萄", "category": "水果", "unit": "串", "shelf_life": 3},
        "strawberry": {"name": "草莓", "category": "水果", "unit": "盒", "shelf_life": 2},
        "pear": {"name": "梨", "category": "水果", "unit": "个", "shelf_life": 5},
        "peach": {"name": "桃子", "category": "水果", "unit": "个", "shelf_life": 3},
        "watermelon": {"name": "西瓜", "category": "水果", "unit": "个", "shelf_life": 7},
        
        # 蔬菜类
        "tomato": {"name": "西红柿", "category": "蔬菜", "unit": "个", "shelf_life": 7},
        "cucumber": {"name": "黄瓜", "category": "蔬菜", "unit": "根", "shelf_life": 5},
        "carrot": {"name": "胡萝卜", "category": "蔬菜", "unit": "根", "shelf_life": 14},
        "potato": {"name": "土豆", "category": "蔬菜", "unit": "个", "shelf_life": 30},
        "onion": {"name": "洋葱", "category": "蔬菜", "unit": "个", "shelf_life": 30},
        "broccoli": {"name": "西兰花", "category": "蔬菜", "unit": "棵", "shelf_life": 5},
        "cauliflower": {"name": "菜花", "category": "蔬菜", "unit": "棵", "shelf_life": 5},
        "spinach": {"name": "菠菜", "category": "蔬菜", "unit": "把", "shelf_life": 3},
        "lettuce": {"name": "生菜", "category": "蔬菜", "unit": "棵", "shelf_life": 3},
        "cabbage": {"name": "卷心菜", "category": "蔬菜", "unit": "棵", "shelf_life": 14},
        "eggplant": {"name": "茄子", "category": "蔬菜", "unit": "个", "shelf_life": 5},
        "pepper": {"name": "青椒", "category": "蔬菜", "unit": "个", "shelf_life": 5},
        "red_pepper": {"name": "红椒", "category": "蔬菜", "unit": "个", "shelf_life": 5},
        "garlic": {"name": "大蒜", "category": "蔬菜", "unit": "头", "shelf_life": 60},
        "ginger": {"name": "姜", "category": "蔬菜", "unit": "块", "shelf_life": 30},
        
        # 肉类
        "chicken": {"name": "鸡肉", "category": "肉类（冷藏）", "unit": "斤", "shelf_life": 3},
        "beef": {"name": "牛肉", "category": "肉类（冷藏）", "unit": "斤", "shelf_life": 3},
        "pork": {"name": "猪肉", "category": "肉类（冷藏）", "unit": "斤", "shelf_life": 3},
        "fish": {"name": "鱼", "category": "鱼类（冷藏）", "unit": "条", "shelf_life": 2},
        "shrimp": {"name": "虾", "category": "海鲜", "unit": "斤", "shelf_life": 2},
        
        # 蛋类
        "egg": {"name": "鸡蛋", "category": "其他", "unit": "个", "shelf_life": 30},
        
        # 乳制品
        "milk": {"name": "牛奶", "category": "乳制品", "unit": "盒", "shelf_life": 7},
        "yogurt": {"name": "酸奶", "category": "乳制品", "unit": "盒", "shelf_life": 14},
        "cheese": {"name": "奶酪", "category": "乳制品", "unit": "块", "shelf_life": 30},
        "butter": {"name": "黄油", "category": "乳制品", "unit": "块", "shelf_life": 90},
        
        # 饮料
        "juice": {"name": "果汁", "category": "饮料", "unit": "瓶", "shelf_life": 7},
        "cola": {"name": "可乐", "category": "饮料", "unit": "瓶", "shelf_life": 180},
        "water": {"name": "矿泉水", "category": "饮料", "unit": "瓶", "shelf_life": 365},
        
        # 面包类
        "bread": {"name": "面包", "category": "其他", "unit": "袋", "shelf_life": 5},
        "toast": {"name": "吐司", "category": "其他", "unit": "袋", "shelf_life": 7},
    }
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._load_model()
    
    def _load_model(self):
        # 模拟加载预训练模型
        # 实际项目中这里会加载真正的深度学习模型，如：
        # self.model = tf.keras.models.load_model(Config.FOOD_RECOGNITION_MODEL)
        print("食物识别模型已加载（模拟模式）")
    
    def recognize(self, image_path: str) -> List[Dict[str, Any]]:
        """
        识别图片中的食材
        返回格式：[{
            "name": "食材名称",
            "category": "分类",
            "quantity": 预估数量,
            "unit": "单位",
            "shelf_life": 保质期(天),
            "confidence": 置信度
        }]
        """
        if not CV2_AVAILABLE:
            # OpenCV不可用时，直接返回模拟结果
            return self._simulate_recognition_no_image(image_path)
        
        # 读取图片
        image = cv2.imread(image_path)
        if image is None:
            # 如果无法读取图片，返回模拟结果
            return self._simulate_recognition_no_image(image_path)
        
        # 模拟识别过程
        # 实际项目中这里会调用真正的图像识别模型
        return self._simulate_recognition(image, image_path)
    
    def _generate_random_results(self, image_path: str = None) -> List[Dict[str, Any]]:
        """
        生成随机的识别结果（模拟模式）
        """
        from datetime import datetime, timedelta
        
        # 食材数量范围
        min_items = 1
        max_items = 3
        
        # 随机选择食材数量
        num_items = random.randint(min_items, max_items)
        
        # 随机选择食材
        food_names = list(self.COMMON_FOODS.keys())
        selected_foods = random.sample(food_names, num_items)
        
        results = []
        for food_key in selected_foods:
            food_info = self.COMMON_FOODS[food_key]
            
            # 随机生成数量和置信度
            quantity = round(random.uniform(1, 5), 1)
            confidence = round(random.uniform(0.7, 0.95), 2)
            
            # 计算保质期截止日期
            purchase_date = datetime.now().strftime('%Y-%m-%d')
            expiry_date = (datetime.now() + timedelta(days=food_info['shelf_life'])).strftime('%Y-%m-%d')
            
            result = {
                "name": food_info['name'],
                "category": food_info['category'],
                "quantity": quantity,
                "unit": food_info['unit'],
                "shelf_life": food_info['shelf_life'],
                "purchase_date": purchase_date,
                "expiry_date": expiry_date,
                "confidence": confidence,
                "image_path": image_path
            }
            results.append(result)
        
        return results
    
    def _simulate_recognition(self, image, image_path: str) -> List[Dict[str, Any]]:
        """
        模拟识别过程，返回预设的食材列表
        实际项目中应替换为真正的图像识别算法
        """
        return self._generate_random_results(image_path)
    
    def _simulate_recognition_no_image(self, image_path: str) -> List[Dict[str, Any]]:
        """
        在没有图片的情况下生成模拟识别结果
        """
        return self._generate_random_results(image_path)
    
    def recognize_from_camera(self, save_path: str = None) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
        """
        从摄像头捕获图像并识别
        返回 (识别结果, 图片保存路径)
        """
        if not CV2_AVAILABLE:
            # OpenCV不可用时，返回模拟结果
            results = self._generate_random_results()
            return results, "模拟模式（OpenCV未安装）"
        
        # 打开摄像头
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            # 无法打开摄像头时，返回模拟结果
            results = self._generate_random_results()
            return results, "无法打开摄像头，使用模拟模式"
        
        # 设置摄像头分辨率
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        # 创建窗口
        cv2.namedWindow('智能冰箱管家 - 拍照识别', cv2.WINDOW_NORMAL)
        
        captured_frame = None
        result_text = "按 's' 键拍照，按 'q' 键退出"
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # 在画面上显示提示文字
            cv2.putText(frame, result_text, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.putText(frame, "将食材对准摄像头", (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            cv2.imshow('智能冰箱管家 - 拍照识别', frame)
            
            # 等待按键
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('s'):  # 拍照
                captured_frame = frame.copy()
                result_text = "拍照成功！正在识别..."
                cv2.putText(captured_frame, result_text, (10, 90), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
                cv2.imshow('智能冰箱管家 - 拍照识别', captured_frame)
                cv2.waitKey(500)
                break
            
            elif key == ord('q'):  # 退出
                break
        
        # 释放摄像头和关闭窗口
        cap.release()
        cv2.destroyAllWindows()
        cv2.waitKey(1)  # 确保窗口完全关闭
        
        if captured_frame is None:
            # 用户取消时返回模拟结果
            results = self._generate_random_results()
            return results, "用户取消拍照，使用模拟模式"
        
        # 保存图片
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = str(Config.TEMP_IMAGE_DIR / f"capture_{timestamp}.jpg")
        
        cv2.imwrite(save_path, captured_frame)
        
        # 进行识别
        try:
            results = self.recognize(save_path)
            return results, save_path
        except Exception as e:
            # 识别失败时返回模拟结果
            results = self._generate_random_results(save_path)
            return results, f"识别失败，使用模拟模式: {str(e)}"
    
    def get_available_foods(self) -> List[Dict[str, str]]:
        """获取所有可识别的食材列表"""
        return [
            {"key": key, "name": info['name'], "category": info['category']}
            for key, info in self.COMMON_FOODS.items()
        ]
    
    def get_food_info(self, food_name: str) -> Optional[Dict[str, Any]]:
        """根据食材名称获取详细信息"""
        # 尝试直接匹配
        if food_name in self.COMMON_FOODS:
            return self.COMMON_FOODS[food_name]
        
        # 尝试模糊匹配
        for key, info in self.COMMON_FOODS.items():
            if info['name'] == food_name or food_name in info['name']:
                return info
        
        return None
