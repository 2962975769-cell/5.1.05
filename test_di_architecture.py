# -*- coding: utf-8 -*-
"""
测试重构后的依赖注入架构
"""

import sys
sys.stdout.reconfigure(encoding='utf-8')

def test_core_imports():
    """测试核心模块导入"""
    print("Testing core imports...")
    from core import (
        IIngredientService, IRecipeService, IAnalyticsService,
        Ingredient, IngredientStatus, RecognitionResult, ExpiryAlert,
        Recipe, RecipeRecommendation,
        ConsumptionStats, PurchaseSuggestion, UrgencyLevel, WasteAnalysis, MonthlyReport
    )
    print("  [OK] Core interfaces and data classes imported successfully")
    return True

def test_model_classes():
    """测试模型类是否正确实现接口"""
    print("\nTesting model classes...")
    
    from models.ingredient_model import IngredientModel
    from models.recipe_model import RecipeModel
    from models.analytics_model import AnalyticsModel
    from core import IIngredientService, IRecipeService, IAnalyticsService
    
    # 检查继承关系
    test1 = issubclass(IngredientModel, IIngredientService)
    test2 = issubclass(RecipeModel, IRecipeService)
    test3 = issubclass(AnalyticsModel, IAnalyticsService)
    
    print(f"  IngredientModel implements IIngredientService: {test1}")
    print(f"  RecipeModel implements IRecipeService: {test2}")
    print(f"  AnalyticsModel implements IAnalyticsService: {test3}")
    
    return test1 and test2 and test3

def test_bootstrap():
    """测试组装层"""
    print("\nTesting bootstrap (Composition Root)...")
    
    from bootstrap import (
        get_composition_root,
        get_ingredient_service,
        get_recipe_service,
        get_analytics_service
    )
    from core import IIngredientService, IRecipeService, IAnalyticsService
    
    # 获取服务实例
    root = get_composition_root()
    ingredient_service = get_ingredient_service()
    recipe_service = get_recipe_service()
    analytics_service = get_analytics_service()
    
    print(f"  IngredientService type: {type(ingredient_service).__name__}")
    print(f"  RecipeService type: {type(recipe_service).__name__}")
    print(f"  AnalyticsService type: {type(analytics_service).__name__}")
    
    # 验证接口类型
    test1 = isinstance(ingredient_service, IIngredientService)
    test2 = isinstance(recipe_service, IRecipeService)
    test3 = isinstance(analytics_service, IAnalyticsService)
    
    print(f"\n  IngredientService is IIngredientService: {test1}")
    print(f"  RecipeService is IRecipeService: {test2}")
    print(f"  AnalyticsService is IAnalyticsService: {test3}")
    
    return test1 and test2 and test3

def test_main_controller():
    """测试 MainController 构造函数"""
    print("\nTesting MainController constructor...")
    
    from controllers.main_controller import MainController
    import inspect
    
    # 获取构造函数签名
    sig = inspect.signature(MainController.__init__)
    params = list(sig.parameters.keys())
    print(f"  Constructor params: {params}")
    
    # 验证没有默认值（除了 self）
    required_params = []
    for name, param in sig.parameters.items():
        if name != 'self':
            has_default = param.default is not inspect.Parameter.empty
            print(f"    {name}: has_default={has_default}")
            if not has_default:
                required_params.append(name)
    
    # 期望的参数
    expected = ['root', 'ingredient_service', 'recipe_service', 'analytics_service']
    
    # 检查参数是否匹配
    all_match = all(p in params for p in expected)
    print(f"\n  Expected params: {expected}")
    print(f"  All expected params present: {all_match}")
    
    # 检查是否没有默认值（强制依赖注入）
    all_required = all(p in required_params for p in ['ingredient_service', 'recipe_service', 'analytics_service'])
    print(f"  All services are required (no default): {all_required}")
    
    return all_match and all_required

def main():
    """运行所有测试"""
    print("=" * 60)
    print("Testing Dependency Injection Architecture")
    print("=" * 60)
    
    tests = [
        ("Core imports", test_core_imports),
        ("Model classes implement interfaces", test_model_classes),
        ("Bootstrap (Composition Root)", test_bootstrap),
        ("MainController constructor", test_main_controller),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result, None))
        except Exception as e:
            results.append((name, False, str(e)))
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    all_passed = True
    for name, result, error in results:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {name}")
        if error:
            print(f"       Error: {error}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("All tests PASSED!")
    else:
        print("Some tests FAILED!")
    print("=" * 60)
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
