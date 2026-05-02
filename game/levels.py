import pygame
from typing import Dict, Any, Callable, List, Optional
from game.engine import GameObject, GameEngine
from game.ui import UIManager

class Level:
    def __init__(self, level_id: int, title: str):
        self.level_id = level_id
        self.title = title
        self.objective = ""
        self.hint = ""
        self.initial_code = ""
        self.game_objects: List[GameObject] = []
        self.player_start_x = 100
        self.player_start_y = 400
        self.validation_function: Optional[Callable] = None
        self.on_code_execute: Optional[Callable] = None
    
    def add_object(self, obj: GameObject):
        self.game_objects.append(obj)
    
    def validate(self, result: Dict[str, Any], game_engine: GameEngine) -> bool:
        if self.validation_function:
            return self.validation_function(result, game_engine)
        return result.get('success', False)
    
    def execute_hook(self, result: Dict[str, Any], game_engine: GameEngine):
        if self.on_code_execute:
            self.on_code_execute(result, game_engine)


class LevelManager:
    def __init__(self, game_engine: GameEngine):
        self.game_engine = game_engine
        self.current_level_id = 1
        self.levels: Dict[int, Level] = {}
        
        self._initialize_levels()
    
    def _initialize_levels(self):
        self.levels[1] = self._create_level_1()
        self.levels[2] = self._create_level_2()
        self.levels[3] = self._create_level_3()
        self.levels[4] = self._create_level_4()
    
    def _create_level_1(self) -> Level:
        level = Level(1, "列表推导式: 防御盾生成")
        
        level.objective = "Bug正在向你逼近！使用列表推导式生成防御盾来保护自己。"
        level.hint = "尝试使用: shield = [True for _ in range(5)] 来生成持续5秒的护盾"
        
        level.initial_code = """# 关卡 1: 生成防御盾
# Bug正在逼近！使用列表推导式生成护盾

# 提示: 创建一个名为 'shield' 的列表
# 列表推导式格式: [expression for item in iterable]

# 示例: shield = [True for _ in range(5)]
# 这将生成持续5秒的护盾

# 在这里编写你的代码:


"""
        
        level.player_start_x = 100
        level.player_start_y = 500
        
        level.add_object(GameObject(
            x=0, y=550, width=1200, height=50,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=900, y=470, width=60, height=60,
            object_type='goal'
        ))
        
        level.add_object(GameObject(
            x=600, y=510, width=40, height=40,
            object_type='bug',
            properties={
                'speed': 80,
                'direction': -1,
                'min_x': 300,
                'max_x': 800
            }
        ))
        
        level.add_object(GameObject(
            x=400, y=510, width=40, height=40,
            object_type='bug',
            properties={
                'speed': 60,
                'direction': 1,
                'min_x': 200,
                'max_x': 600
            }
        ))
        
        def validate_shield(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            local_vars = result.get('local_vars', {})
            if 'shield' in local_vars:
                shield = local_vars['shield']
                if isinstance(shield, list) and len(shield) > 0:
                    duration = min(len(shield) * 0.5, 5.0)
                    if engine.player:
                        engine.player.has_shield = True
                        engine.player.shield_duration = duration
                    return True
            return False
        
        level.validation_function = validate_shield
        
        return level
    
    def _create_level_2(self) -> Level:
        level = Level(2, "装饰器: 重力操控")
        
        level.objective = "前方是深坑！使用装饰器修改重力方向，让你能够跨越障碍。"
        level.hint = "创建一个装饰器来修改重力方向，然后使用 @gravity_flip 装饰一个函数"
        
        level.initial_code = """# 关卡 2: 重力操控
# 前方是深坑！使用装饰器修改重力方向

# 提示: 创建一个装饰器来翻转重力
# 装饰器格式:
# def gravity_flip(func):
#     def wrapper():
#         # 在这里执行 func 并返回 True 表示翻转重力
#         func()
#         return True
#     return wrapper

# 然后使用 @gravity_flip 装饰一个函数
# 最后调用该函数来激活重力翻转

# 在这里编写你的代码:


"""
        
        level.player_start_x = 100
        level.player_start_y = 300
        
        level.add_object(GameObject(
            x=0, y=350, width=300, height=50,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=500, y=350, width=700, height=50,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=300, y=750, width=200, height=50,
            object_type='platform',
            properties={'color': (80, 30, 30)}
        ))
        
        level.add_object(GameObject(
            x=1000, y=270, width=60, height=60,
            object_type='goal'
        ))
        
        def validate_gravity(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            local_vars = result.get('local_vars', {})
            
            for var_name, var_value in local_vars.items():
                if callable(var_value):
                    try:
                        call_result = var_value()
                        if call_result is True:
                            engine.physics['gravity_direction'] = -1
                            return True
                    except:
                        pass
            
            return False
        
        level.validation_function = validate_gravity
        
        return level
    
    def _create_level_3(self) -> Level:
        level = Level(3, "面条代码重构: 断裂的桥梁")
        
        level.objective = "桥梁代码一团糟！重构这段混乱的代码，让桥梁能够正常工作。"
        level.hint = "把混乱的代码整理成简洁的列表推导式，创建一个名为 'bridge_segments' 的列表"
        
        level.initial_code = """# 关卡 3: 重构面条代码
# 桥梁代码一团糟！重构这段代码让桥梁正常工作

# 原始的混乱代码:
# bridge_segments = []
# bridge_segments.append(1)
# bridge_segments.append(2)
# if True:
#     bridge_segments.append(3)
# bridge_segments.append(4)
# for i in range(2):
#     bridge_segments.append(5 + i)

# 任务: 使用列表推导式重构上面的代码
# 创建一个简洁的 'bridge_segments' 列表

# 提示: 列表推导式可以包含条件
# 示例: [x for x in range(10) if x > 5]

# 在这里编写你的代码:


"""
        
        level.player_start_x = 100
        level.player_start_y = 400
        
        level.add_object(GameObject(
            x=0, y=450, width=300, height=50,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=800, y=450, width=400, height=50,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        for i in range(5):
            level.add_object(GameObject(
                x=300 + i * 100, y=450, width=95, height=20,
                object_type='bridge',
                properties={'segment': i}
            ))
        
        level.add_object(GameObject(
            x=1050, y=370, width=60, height=60,
            object_type='goal'
        ))
        
        def validate_bridge(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            local_vars = result.get('local_vars', {})
            if 'bridge_segments' in local_vars:
                bridge = local_vars['bridge_segments']
                if isinstance(bridge, list) and len(bridge) >= 5:
                    engine.bridges_intact = True
                    return True
            return False
        
        level.validation_function = validate_bridge
        
        return level
    
    def _create_level_4(self) -> Level:
        level = Level(4, "缩进错误: 停止激光")
        
        level.objective = "激光因为缩进错误而失控！修复代码中的缩进问题来停止激光。"
        level.hint = "检查代码的缩进，确保条件语句内的代码正确缩进。停止激光需要设置 'laser_active = False'"
        
        level.initial_code = """# 关卡 4: 修复缩进错误
# 激光因为缩进错误而失控！

# 这段代码有缩进问题，修复它:
# def stop_laser():
# if should_stop:  # 这里需要缩进!
# laser_active = False  # 这里也需要缩进!

# should_stop = True
# stop_laser()

# 任务: 正确缩进上面的代码
# 确保在 should_stop 为 True 时
# laser_active 被设置为 False

# 在这里编写修复后的代码:


"""
        
        level.player_start_x = 100
        level.player_start_y = 400
        
        level.add_object(GameObject(
            x=0, y=450, width=1200, height=50,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        for i in range(3):
            level.add_object(GameObject(
                x=300 + i * 250, y=200, width=20, height=250,
                object_type='laser',
                properties={'laser_id': i}
            ))
        
        level.add_object(GameObject(
            x=1050, y=370, width=60, height=60,
            object_type='goal'
        ))
        
        def validate_indent(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            local_vars = result.get('local_vars', {})
            
            if 'laser_active' in local_vars:
                if local_vars['laser_active'] is False:
                    engine.lasers_active = False
                    return True
            
            for var_name, var_value in local_vars.items():
                if callable(var_value):
                    try:
                        var_value()
                        if 'laser_active' in local_vars and local_vars['laser_active'] is False:
                            engine.lasers_active = False
                            return True
                    except:
                        pass
            
            return False
        
        level.validation_function = validate_indent
        
        return level
    
    def load_level(self, level_id: int, ui_manager: Optional[UIManager] = None):
        if level_id not in self.levels:
            return False
        
        level = self.levels[level_id]
        self.current_level_id = level_id
        
        self.game_engine.clear_game_objects()
        
        for obj in level.game_objects:
            self.game_engine.add_game_object(GameObject(
                x=obj.x, y=obj.y,
                width=obj.width, height=obj.height,
                object_type=obj.object_type,
                properties=obj.properties.copy(),
                is_active=obj.is_active
            ))
        
        self.game_engine.init_player(level.player_start_x, level.player_start_y)
        
        self.game_engine.level_complete = False
        self.game_engine.lasers_active = True
        self.game_engine.bridges_intact = False
        self.game_engine.physics['gravity_direction'] = 1
        
        if ui_manager:
            ui_manager.set_level_info(
                title=level.title,
                objective=level.objective,
                hint=level.hint
            )
            ui_manager.set_initial_code(level.initial_code)
            ui_manager.game_status['level_complete'] = False
            ui_manager.game_status['player_alive'] = True
        
        return True
    
    def execute_code(self, code: str, ui_manager: UIManager) -> Dict[str, Any]:
        if self.current_level_id not in self.levels:
            return {'success': False, 'error': 'No level loaded'}
        
        level = self.levels[self.current_level_id]
        
        result = self.game_engine.code_executor.execute_code(code)
        
        if result['success']:
            ui_manager.add_output("代码执行成功!", is_error=False)
            if result['local_vars']:
                ui_manager.add_output(f"定义的变量: {list(result['local_vars'].keys())}")
            
            if level.validate(result, self.game_engine):
                ui_manager.add_output("关卡目标达成!", is_error=False)
            else:
                ui_manager.add_output("代码运行了，但还没有达成目标...", is_error=False)
        else:
            error_msg = result.get('error', '未知错误')
            ui_manager.add_output(f"错误: {error_msg}", is_error=True)
        
        level.execute_hook(result, self.game_engine)
        
        return result
    
    def next_level(self, ui_manager: UIManager) -> bool:
        next_id = self.current_level_id + 1
        if next_id in self.levels:
            return self.load_level(next_id, ui_manager)
        return False
    
    def has_next_level(self) -> bool:
        return (self.current_level_id + 1) in self.levels
    
    def get_current_level(self) -> Optional[Level]:
        return self.levels.get(self.current_level_id)
