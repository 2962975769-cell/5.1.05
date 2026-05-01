"""
依赖注入容器
实现依赖注入模式，降低模块间耦合度
"""

from typing import Dict, Any, Type, Optional, Callable
from abc import ABC, abstractmethod
import threading


class ServiceLifetime:
    """服务生命周期枚举"""
    SINGLETON = "singleton"
    TRANSIENT = "transient"
    SCOPED = "scoped"


class IDependencyResolver(ABC):
    """依赖解析器接口"""
    
    @abstractmethod
    def resolve(self, service_type: Type) -> Any:
        """解析服务实例"""
        pass
    
    @abstractmethod
    def try_resolve(self, service_type: Type) -> Optional[Any]:
        """尝试解析服务实例，不存在时返回None"""
        pass


class DIContainer(IDependencyResolver):
    """
    依赖注入容器
    支持单例、瞬态和作用域三种生命周期
    """
    
    _instance: Optional['DIContainer'] = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._services: Dict[Type, Dict[str, Any]] = {}
        self._singleton_instances: Dict[Type, Any] = {}
        self._initialized = True
    
    def register(self, 
                 service_type: Type, 
                 implementation_type: Type = None,
                 instance: Any = None,
                 factory: Callable[[], Any] = None,
                 lifetime: str = ServiceLifetime.SINGLETON) -> 'DIContainer':
        """
        注册服务
        
        Args:
            service_type: 服务接口/类型
            implementation_type: 实现类型（如果为None则使用service_type）
            instance: 已创建的实例（用于单例）
            factory: 工厂函数
            lifetime: 生命周期
        """
        if implementation_type is None:
            implementation_type = service_type
        
        self._services[service_type] = {
            'implementation_type': implementation_type,
            'instance': instance,
            'factory': factory,
            'lifetime': lifetime
        }
        
        return self
    
    def register_singleton(self, 
                           service_type: Type, 
                           implementation_type: Type = None,
                           instance: Any = None) -> 'DIContainer':
        """注册单例服务"""
        return self.register(service_type, implementation_type, instance, 
                            lifetime=ServiceLifetime.SINGLETON)
    
    def register_transient(self, 
                           service_type: Type, 
                           implementation_type: Type = None,
                           factory: Callable[[], Any] = None) -> 'DIContainer':
        """注册瞬态服务（每次解析创建新实例）"""
        return self.register(service_type, implementation_type, factory=factory,
                            lifetime=ServiceLifetime.TRANSIENT)
    
    def resolve(self, service_type: Type) -> Any:
        """
        解析服务实例
        
        Raises:
            KeyError: 如果服务未注册
        """
        if service_type not in self._services:
            raise KeyError(f"服务未注册: {service_type}")
        
        service = self._services[service_type]
        lifetime = service['lifetime']
        implementation_type = service['implementation_type']
        
        if lifetime == ServiceLifetime.SINGLETON:
            # 检查是否已有实例
            if service_type in self._singleton_instances:
                return self._singleton_instances[service_type]
            
            # 使用已提供的实例
            if service['instance'] is not None:
                instance = service['instance']
            # 使用工厂函数
            elif service['factory'] is not None:
                instance = service['factory']()
            # 直接实例化
            else:
                instance = self._create_instance(implementation_type)
            
            self._singleton_instances[service_type] = instance
            return instance
        
        elif lifetime == ServiceLifetime.TRANSIENT:
            if service['factory'] is not None:
                return service['factory']()
            return self._create_instance(implementation_type)
        
        elif lifetime == ServiceLifetime.SCOPED:
            # 作用域模式暂按单例处理
            return self.resolve(service_type)
        
        raise ValueError(f"未知的生命周期: {lifetime}")
    
    def try_resolve(self, service_type: Type) -> Optional[Any]:
        """尝试解析服务实例，不存在时返回None"""
        try:
            return self.resolve(service_type)
        except KeyError:
            return None
    
    def _create_instance(self, implementation_type: Type) -> Any:
        """
        创建实例，尝试使用依赖注入构造函数
        """
        import inspect
        
        # 获取构造函数签名
        signature = inspect.signature(implementation_type.__init__)
        
        # 收集需要注入的参数
        inject_kwargs = {}
        
        for param_name, param in signature.parameters.items():
            if param_name == 'self':
                continue
            
            # 检查参数是否有类型注解
            if param.annotation != inspect.Parameter.empty:
                param_type = param.annotation
                # 尝试从容器解析
                if param_type in self._services:
                    inject_kwargs[param_name] = self.resolve(param_type)
        
        # 创建实例
        return implementation_type(**inject_kwargs)
    
    def is_registered(self, service_type: Type) -> bool:
        """检查服务是否已注册"""
        return service_type in self._services
    
    def clear(self):
        """清空所有注册（用于测试）"""
        self._services.clear()
        self._singleton_instances.clear()


# 全局容器实例
container = DIContainer()


def inject_dependencies(cls: Type) -> Type:
    """
    依赖注入装饰器
    自动将容器中的服务注入到类的构造函数
    """
    original_init = cls.__init__
    
    def new_init(self, *args, **kwargs):
        import inspect
        
        # 获取构造函数签名
        signature = inspect.signature(original_init)
        
        # 尝试解析未提供的参数
        for param_name, param in signature.parameters.items():
            if param_name == 'self':
                continue
            if param_name in kwargs:
                continue
            
            if param.annotation != inspect.Parameter.empty:
                param_type = param.annotation
                if param_type in container._services:
                    kwargs[param_name] = container.resolve(param_type)
        
        return original_init(self, *args, **kwargs)
    
    cls.__init__ = new_init
    return cls
