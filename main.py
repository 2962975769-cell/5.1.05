"""
智能冰箱管家 - 主入口文件
使用MVC架构和依赖注入
"""

import tkinter as tk
from tkinter import messagebox

# 配置初始化
from config import Config

# 核心组件
from core.di_container import container, ServiceLifetime
from core.exceptions import ErrorHandler

# 模型层
from models.ingredient_model import IngredientModel
from models.recipe_model import RecipeModel
from models.analytics_model import AnalyticsModel

# 控制层
from controllers.main_controller import MainController


def initialize_dependencies():
    """
    初始化依赖注入容器
    注册所有服务
    """
    # 注册模型层服务
    # 使用单例模式，确保整个应用使用同一个实例
    container.register_singleton(IngredientModel, IngredientModel)
    container.register_singleton(RecipeModel, RecipeModel)
    container.register_singleton(AnalyticsModel, AnalyticsModel)
    
    # 也可以使用工厂函数进行更复杂的初始化
    # 例如：
    # container.register_singleton(
    #     IngredientModel,
    #     factory=lambda: IngredientModel(
    #         db_manager=CustomDBManager(),
    #         food_recognizer=CustomRecognizer()
    #     )
    # )


def main():
    """
    主函数
    初始化应用并启动主循环
    """
    try:
        # 初始化配置
        Config.initialize()
        
        # 初始化依赖注入容器
        initialize_dependencies()
        
        # 配置错误处理器（可选）
        # 可以在这里配置日志文件输出等
        
        # 创建Tk根窗口
        root = tk.Tk()
        
        # 创建控制器
        # 方式1：直接创建（当前使用）
        controller = MainController(root)
        
        # 方式2：使用依赖注入解析（未来扩展）
        # controller = container.resolve(MainController)
        
        # 启动主循环
        controller.run()
        
    except Exception as e:
        # 记录错误
        ErrorHandler.handle_exception(e, "Main")
        
        # 显示错误消息
        messagebox.showerror("错误", f"应用启动失败: {str(e)}")
        
        # 重新抛出以便调试
        raise


if __name__ == "__main__":
    main()
