from typing import Dict, Any, Callable, List, Optional
from dataclasses import dataclass, field
from enum import Enum
import inspect

class HookPriority(Enum):
    LOWEST = 0
    LOW = 25
    NORMAL = 50
    HIGH = 75
    HIGHEST = 100
    OVERRIDE = 999

@dataclass
class HookRegistration:
    name: str
    callback: Callable
    priority: HookPriority = HookPriority.NORMAL
    is_decorator: bool = False
    wraps_original: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    active: bool = True

class HookContext:
    def __init__(self, hook_name: str, engine: Any):
        self.hook_name = hook_name
        self.engine = engine
        self.interrupted = False
        self.return_value = None
        self.modified_args: Dict[str, Any] = {}
    
    def interrupt(self, return_value=None):
        self.interrupted = True
        self.return_value = return_value
    
    def modify_arg(self, name: str, value: Any):
        self.modified_args[name] = value

class HookManager:
    def __init__(self, engine: Any):
        self.engine = engine
        self._hooks: Dict[str, List[HookRegistration]] = {}
        self._original_functions: Dict[str, Callable] = {}
        self._hook_descriptions: Dict[str, Dict[str, Any]] = {}
        
        self._register_builtin_hooks()
    
    def _register_builtin_hooks(self):
        self.register_hook_type(
            name='update_gravity',
            description='每一帧更新重力和物理',
            signature={'player': 'Player对象', 'dt': '时间增量(秒)', 'physics': '物理参数字典'},
            default_priority=HookPriority.NORMAL
        )
        
        self.register_hook_type(
            name='update_velocity',
            description='更新玩家速度',
            signature={'player': 'Player对象', 'dt': '时间增量(秒)'},
            default_priority=HookPriority.NORMAL
        )
        
        self.register_hook_type(
            name='update_position',
            description='更新玩家位置',
            signature={'player': 'Player对象', 'dt': '时间增量(秒)'},
            default_priority=HookPriority.NORMAL
        )
        
        self.register_hook_type(
            name='platform_collision',
            description='检测并处理平台碰撞',
            signature={'player': 'Player对象', 'platforms': '平台列表'},
            default_priority=HookPriority.NORMAL
        )
        
        self.register_hook_type(
            name='enemy_collision',
            description='检测并处理敌人/Bug碰撞',
            signature={'player': 'Player对象', 'enemies': '敌人列表'},
            default_priority=HookPriority.NORMAL
        )
        
        self.register_hook_type(
            name='hazard_collision',
            description='检测并处理危险物（激光等）碰撞',
            signature={'player': 'Player对象', 'hazards': '危险物列表'},
            default_priority=HookPriority.NORMAL
        )
        
        self.register_hook_type(
            name='goal_collision',
            description='检测目标点碰撞',
            signature={'player': 'Player对象', 'goals': '目标点列表'},
            default_priority=HookPriority.NORMAL
        )
        
        self.register_hook_type(
            name='on_player_damage',
            description='玩家受伤时调用',
            signature={'player': 'Player对象', 'damage_source': '伤害来源', 'damage_amount': '伤害值'},
            default_priority=HookPriority.HIGH
        )
        
        self.register_hook_type(
            name='shield_generator',
            description='生成或更新护盾',
            signature={'player': 'Player对象', 'context': '游戏上下文'},
            default_priority=HookPriority.NORMAL
        )
        
        self.register_hook_type(
            name='game_tick',
            description='游戏主循环每帧调用',
            signature={'dt': '时间增量(秒)'},
            default_priority=HookPriority.NORMAL
        )
    
    def register_hook_type(self, name: str, description: str, signature: Dict[str, str],
                           default_priority: HookPriority = HookPriority.NORMAL):
        self._hook_descriptions[name] = {
            'description': description,
            'signature': signature,
            'default_priority': default_priority
        }
        if name not in self._hooks:
            self._hooks[name] = []
    
    def register_hook(self, hook_name: str, callback: Callable, 
                      priority: HookPriority = HookPriority.NORMAL,
                      is_decorator: bool = False,
                      wraps_original: bool = False,
                      metadata: Dict[str, Any] = None) -> bool:
        if hook_name not in self._hook_descriptions:
            return False
        
        registration = HookRegistration(
            name=hook_name,
            callback=callback,
            priority=priority,
            is_decorator=is_decorator,
            wraps_original=wraps_original,
            metadata=metadata or {}
        )
        
        self._hooks[hook_name].append(registration)
        self._hooks[hook_name].sort(key=lambda x: x.priority.value, reverse=True)
        
        return True
    
    def unregister_hook(self, hook_name: str, callback: Callable = None) -> int:
        if hook_name not in self._hooks:
            return 0
        
        before_count = len(self._hooks[hook_name])
        
        if callback:
            self._hooks[hook_name] = [
                h for h in self._hooks[hook_name] if h.callback != callback
            ]
        else:
            self._hooks[hook_name].clear()
        
        return before_count - len(self._hooks[hook_name])
    
    def set_original(self, hook_name: str, func: Callable):
        self._original_functions[hook_name] = func
    
    def execute_hook(self, hook_name: str, **kwargs) -> HookContext:
        context = HookContext(hook_name, self.engine)
        
        if hook_name not in self._hooks:
            return context
        
        hooks = [h for h in self._hooks[hook_name] if h.active]
        
        original_func = self._original_functions.get(hook_name)
        
        for registration in hooks:
            if context.interrupted:
                break
            
            try:
                callback = registration.callback
                
                if registration.is_decorator and registration.wraps_original:
                    if original_func:
                        wrapped_func = callback(original_func)
                        result = wrapped_func(**kwargs)
                    else:
                        continue
                elif registration.is_decorator:
                    pass
                else:
                    sig = inspect.signature(callback)
                    params = list(sig.parameters.keys())
                    
                    call_kwargs = {}
                    for key, value in kwargs.items():
                        if key in params or '**' in str(sig):
                            call_kwargs[key] = value
                    
                    if 'context' in params:
                        call_kwargs['context'] = context
                    
                    if 'engine' in params:
                        call_kwargs['engine'] = self.engine
                    
                    result = callback(**call_kwargs)
                
                if result is not None:
                    context.return_value = result
                
            except Exception as e:
                registration.metadata['last_error'] = str(e)
                registration.active = False
        
        if not context.interrupted and original_func and not any(h.wraps_original for h in hooks):
            try:
                result = original_func(**kwargs)
                if result is not None:
                    context.return_value = result
            except Exception as e:
                pass
        
        return context
    
    def get_hook_info(self, hook_name: str = None) -> Dict[str, Any]:
        if hook_name:
            return self._hook_descriptions.get(hook_name, {})
        return self._hook_descriptions.copy()
    
    def get_active_hooks(self, hook_name: str = None) -> Dict[str, List[Dict]]:
        result = {}
        
        if hook_name:
            names = [hook_name]
        else:
            names = list(self._hooks.keys())
        
        for name in names:
            if name in self._hooks:
                result[name] = [
                    {
                        'callback': str(h.callback),
                        'priority': h.priority.name,
                        'is_decorator': h.is_decorator,
                        'active': h.active,
                        'metadata': h.metadata
                    }
                    for h in self._hooks[name]
                ]
        
        return result
    
    def clear_all_hooks(self):
        for hooks in self._hooks.values():
            hooks.clear()
    
    def clear_player_hooks(self):
        for hook_name, hooks in self._hooks.items():
            self._hooks[hook_name] = [
                h for h in hooks 
                if not h.metadata.get('from_player', False)
            ]
