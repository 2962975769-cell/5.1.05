"""
智能冰箱管家 - 主入口文件
使用MVC架构和完整的依赖注入

依赖关系：
main.py -> bootstrap.py (组装层) -> 具体实现类
                    ↓
              MainController (只依赖接口)
                    ↓
         ┌──────────┼──────────┐
         ↓          ↓          ↓
IIngredientService IRecipeService IAnalyticsService
   (接口)           (接口)          (接口)
"""

import tkinter as tk
from tkinter import messagebox

# 组装层 - 这是唯一知道具体实现的地方
from bootstrap import (
    get_composition_root,
    get_ingredient_service,
    get_recipe_service,
    get_analytics_service,
    initialize_app
)

# 核心组件（只导入接口和抽象）
from core.exceptions import ErrorHandler

# 控制层（只依赖接口）
from controllers.main_controller import MainController


def main():
    """
    主函数
    
    遵循依赖注入原则：
    1. 所有依赖在组装层创建
    2. 控制器只依赖于抽象接口
    3. 具体实现类只在组装层被引用
    """
    try:
        # 初始化应用（配置、依赖等）
        initialize_app()
        
        # 获取组装根
        root_container = get_composition_root()
        
        # 从组装层获取所有服务（接口类型）
        # 注意：这里返回的是 IIngredientService, IRecipeService, IAnalyticsService 接口类型
        ingredient_service = get_ingredient_service()
        recipe_service = get_recipe_service()
        analytics_service = get_analytics_service()
        
        # 创建Tk根窗口
        root = tk.Tk()
        
        # 创建控制器 - 强制依赖注入
        # 所有服务必须通过构造函数传入，控制器不负责创建
        controller = MainController(
            root=root,
            ingredient_service=ingredient_service,
            recipe_service=recipe_service,
            analytics_service=analytics_service
        )
        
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
