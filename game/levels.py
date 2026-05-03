import pygame
from typing import Dict, Any, Callable, List, Optional
from game.engine import GameObject, GameEngine, Player
from game.ui import UIManager
from game.hooks import HookPriority


class Level:
    def __init__(self, level_id: int, title: str):
        self.level_id = level_id
        self.title = title
        self.objective = ""
        self.hint = ""
        self.initial_code = ""
        self.game_objects: List[GameObject] = []
        self.player_start_x = 100.0
        self.player_start_y = 400.0
        self.validation_function: Optional[Callable] = None
        self.on_load: Optional[Callable] = None
        self.on_unload: Optional[Callable] = None
    
    def add_object(self, obj: GameObject):
        self.game_objects.append(obj)
    
    def validate(self, result: Dict[str, Any], game_engine: GameEngine) -> bool:
        if self.validation_function:
            return self.validation_function(result, game_engine)
        return result.get('success', False)
    
    def load(self, engine: GameEngine):
        engine.clear_game_objects()
        
        for obj in self.game_objects:
            engine.add_game_object(GameObject(
                x=obj.x, y=obj.y,
                width=obj.width, height=obj.height,
                object_type=obj.object_type,
                properties=obj.properties.copy(),
                is_active=obj.is_active,
                tags=obj.tags.copy()
            ))
        
        engine.init_player(self.player_start_x, self.player_start_y)
        
        engine.level_complete = False
        engine.lasers_active = True
        engine.bridges_intact = False
        engine.game_time = 0.0
        engine.hook_manager.clear_player_hooks()
        engine.code_executor.clear_defined_functions()
        
        engine.physics = {
            'gravity': 980.0,
            'gravity_x': 0.0,
            'friction': 0.85,
            'air_resistance': 0.98,
            'max_velocity_x': 800.0,
            'max_velocity_y': 1200.0,
            'bounce_factor': 0.0,
        }
        
        if self.on_load:
            self.on_load(engine)
    
    def unload(self, engine: GameEngine):
        if self.on_unload:
            self.on_unload(engine)
        engine.hook_manager.clear_player_hooks()


class LevelManager:
    def __init__(self, game_engine: GameEngine):
        self.game_engine = game_engine
        self.current_level_id = 1
        self.levels: Dict[int, Level] = {}
        
        self._initialize_levels()
    
    def _initialize_levels(self):
        self.levels[1] = self._create_level_1_basics()
        self.levels[2] = self._create_level_2_gravity_hook()
        self.levels[3] = self._create_level_3_decorator_shield()
        self.levels[4] = self._create_level_4_game_tick()
        self.levels[5] = self._create_level_5_advanced_physics()
    
    def _create_level_1_basics(self) -> Level:
        level = Level(1, "入门: 游戏API与护盾")
        
        level.objective = "Bug正在逼近！使用 game.give_shield() 生成护盾保护自己。"
        level.hint = "调用 game.give_shield(duration=5.0, power=3) 获得5秒护盾，可以抵挡3次伤害"
        
        level.initial_code = """# ==========================================
# 关卡 1: 入门 - 认识 GameAPI
# ==========================================
# 
# 你现在可以通过 'game' 对象直接控制游戏世界！
# 
# 可用的 API:
#   game.give_shield(duration, power)  - 给玩家护盾
#   game.make_invincible(duration)      - 让玩家无敌
#   game.get_player()                    - 获取玩家对象
#   game.win_level()                     - 直接通关
#   game.kill_player()                   - 杀死玩家(别这样)
#   game.add_hook(hook_name, callback)  - 注册钩子函数
# 
# Bug正在向你逼近！快给自己一个护盾！

# 示例: game.give_shield(duration=5.0, power=3)
# 这会给你5秒的护盾，可以抵挡3次伤害

# 在这里编写你的代码:


"""
        
        level.player_start_x = 100.0
        level.player_start_y = 500.0
        
        level.add_object(GameObject(
            x=0.0, y=550.0, width=1200.0, height=50.0,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=1050.0, y=470.0, width=60.0, height=60.0,
            object_type='goal'
        ))
        
        level.add_object(GameObject(
            x=600.0, y=510.0, width=40.0, height=40.0,
            object_type='bug',
            properties={
                'speed': 100.0,
                'direction': -1,
                'min_x': 300.0,
                'max_x': 900.0
            }
        ))
        
        level.add_object(GameObject(
            x=400.0, y=510.0, width=40.0, height=40.0,
            object_type='bug',
            properties={
                'speed': 80.0,
                'direction': 1,
                'min_x': 200.0,
                'max_x': 700.0
            }
        ))
        
        def validate(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            local_vars = result.get('local_vars', {})
            defined_funcs = result.get('defined_functions', [])
            
            if engine.player and engine.player.has_shield:
                return True
            
            if 'shield' in local_vars:
                shield = local_vars['shield']
                if isinstance(shield, list) and len(shield) > 0:
                    duration = min(len(shield) * 0.5, 5.0)
                    if engine.player:
                        engine.player.has_shield = True
                        engine.player.shield_duration = duration
                        engine.player.shield_power = max(len(shield), 1)
                    return True
            
            return False
        
        level.validation_function = validate
        
        return level
    
    def _create_level_2_gravity_hook(self) -> Level:
        level = Level(2, "钩子系统: 重写重力函数")
        
        level.objective = "前方是无尽深渊！定义一个 update_gravity 函数来完全控制重力。"
        level.hint = "定义 def update_gravity(player, dt, physics, context): ... 这个函数会覆盖默认的重力计算！你可以反转重力、添加侧向力，或者完全禁用重力。"
        
        level.initial_code = """# ==========================================
# 关卡 2: 钩子系统 - 重写重力函数
# ==========================================
# 
# 这是真正的力量！定义名为 update_gravity 的函数，
# 它会自动注册为钩子，覆盖引擎的默认重力计算！
# 
# 函数签名:
#   def update_gravity(player, dt, physics, context):
#       # player: 玩家对象 (有 x, y, velocity_x, velocity_y 等属性)
#       # dt: 时间增量 (秒)
#       # physics: 物理参数字典 {'gravity': 980, ...}
#       # context: 钩子上下文 (可用于中断执行)
# 
# 默认的重力计算是:
#   player.velocity_y += physics['gravity'] * dt
# 
# 前方是深渊，你需要:
# 方案A: 反转重力方向 (让玩家向上"掉落")
#        player.velocity_y -= physics['gravity'] * dt
# 
# 方案B: 完全禁用重力
#        pass (什么都不做)
# 
# 方案C: 添加侧向重力 (让玩家被吸向墙壁)
#        player.velocity_x += 500 * dt
# 
# 定义你的重力函数:

# 示例 - 反转重力:
# def update_gravity(player, dt, physics, context):
#     # 让玩家向上"掉落"
#     player.velocity_y -= physics['gravity'] * dt
#     
#     # 你还可以添加侧向力
#     # player.velocity_x += 100 * dt

# 在这里编写你的代码:


"""
        
        level.player_start_x = 100.0
        level.player_start_y = 250.0
        
        level.add_object(GameObject(
            x=0.0, y=300.0, width=300.0, height=50.0,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=300.0, y=800.0, width=600.0, height=100.0,
            object_type='platform',
            properties={'color': (80, 30, 30)}
        ))
        
        level.add_object(GameObject(
            x=500.0, y=300.0, width=700.0, height=50.0,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=500.0, y=0.0, width=700.0, height=50.0,
            object_type='platform',
            properties={'color': (80, 80, 120)}
        ))
        
        level.add_object(GameObject(
            x=1050.0, y=220.0, width=60.0, height=60.0,
            object_type='goal'
        ))
        
        def validate(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            defined_funcs = result.get('defined_functions', [])
            registered_hooks = result.get('registered_hooks', [])
            
            for hook in registered_hooks:
                if 'update_gravity' in hook.lower():
                    return True
            
            for func_name in defined_funcs:
                if 'gravity' in func_name.lower():
                    return True
            
            local_vars = result.get('local_vars', {})
            if 'gravity' in local_vars:
                val = local_vars['gravity']
                if val is False or val <= 0:
                    engine.physics['gravity'] = 0
                    return True
            
            return False
        
        level.validation_function = validate
        
        return level
    
    def _create_level_3_decorator_shield(self) -> Level:
        level = Level(3, "装饰器模式: 护盾生成器")
        
        level.objective = "使用装饰器来修改碰撞检测！定义一个 on_enemy_collision 钩子，或者用装饰器包装默认的碰撞函数。"
        level.hint = "钩子函数可以检查玩家状态并提前返回。你可以在敌人碰撞时给玩家护盾，或者直接让敌人消失！"
        
        level.initial_code = """# ==========================================
# 关卡 3: 装饰器与碰撞钩子
# ==========================================
# 
# 定义 on_enemy_collision 函数来控制敌人碰撞！
# 或者定义更高级的 every_frame 函数。
# 
# 可用的钩子函数名 (自动注册):
#   - on_enemy_collision 或 enemy_collision
#   - on_hazard_collision 或 hazard_collision  
#   - on_platform_collision 或 platform_collision
#   - on_goal_collision 或 goal_collision
#   - on_player_damage
#   - game_tick 或 every_frame
# 
# 你也可以手动注册钩子:
#   game.add_hook('enemy_collision', my_function, priority='HIGH')
# 
# 敌人太多了！写一个函数在它们碰到你时：
# 方案A: 给你护盾
#   def on_enemy_collision(player, enemies, context):
#       if player and not player.has_shield:
#           game.give_shield(duration=3.0, power=1)
# 
# 方案B: 让敌人直接消失
#   def game_tick(dt):
#       enemies = game.get_objects_by_type('bug')
#       for enemy in enemies:
#           # 让所有敌人冻结或消失
#           enemy.properties['speed'] = 0
#           # 或者: game.destroy_object(enemy)
# 
# 方案C: 受伤时无敌
#   def on_player_damage(player, damage_source, damage_amount, context):
#       game.make_invincible(duration=2.0)
#       context.interrupt()  # 阻止实际伤害

# 在这里编写你的代码:


"""
        
        level.player_start_x = 100.0
        level.player_start_y = 500.0
        
        level.add_object(GameObject(
            x=0.0, y=550.0, width=1200.0, height=50.0,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=1050.0, y=470.0, width=60.0, height=60.0,
            object_type='goal'
        ))
        
        for i in range(5):
            level.add_object(GameObject(
                x=300.0 + i * 150.0, y=510.0, width=40.0, height=40.0,
                object_type='bug',
                properties={
                    'speed': 60.0 + i * 10.0,
                    'direction': 1 if i % 2 == 0 else -1,
                    'min_x': 200.0 + i * 50.0,
                    'max_x': 900.0 + i * 20.0
                }
            ))
        
        def validate(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            registered_hooks = result.get('registered_hooks', [])
            defined_funcs = result.get('defined_functions', [])
            
            hook_names = ['enemy_collision', 'player_damage', 'game_tick', 
                         'shield_generator', 'hazard_collision']
            
            for hook in registered_hooks:
                hook_lower = hook.lower()
                for name in hook_names:
                    if name in hook_lower:
                        return True
            
            for func_name in defined_funcs:
                func_lower = func_name.lower()
                for name in hook_names:
                    if name in func_lower:
                        return True
            
            return False
        
        level.validation_function = validate
        
        return level
    
    def _create_level_4_game_tick(self) -> Level:
        level = Level(4, "每帧更新: 实时控制游戏世界")
        
        level.objective = "定义 game_tick 函数来获得每一帧的控制权！你可以移动敌人、切换激光、创造奇迹。"
        level.hint = "def game_tick(dt): 会在每一帧被调用。用 game.get_objects_by_type('laser') 获取激光，设置它们的 is_active = False 来关闭！"
        
        level.initial_code = """# ==========================================
# 关卡 4: game_tick - 每帧控制
# ==========================================
# 
# 定义 game_tick 函数，它会在游戏的每一帧被调用！
# 这给了你完全的控制权。
# 
# 函数签名:
#   def game_tick(dt):
#       # dt: 距离上一帧的时间(秒)
# 
# 前方有激光阻挡，还有移动的敌人。
# 你可以:
# 
# 1) 关闭所有激光:
#    lasers = game.get_objects_by_type('laser')
#    for laser in lasers:
#        laser.is_active = False
# 
# 2) 让敌人往反方向走:
#    enemies = game.get_objects_by_type('bug')
#    for enemy in enemies:
#        enemy.properties['direction'] = -1  # 或 1
# 
# 3) 让玩家无敌:
#    player = game.get_player()
#    if player and not player.invincible:
#        game.make_invincible(duration=10.0)
# 
# 4) 甚至可以让平台消失:
#    platforms = game.get_objects_by_type('platform')
#    for p in platforms:
#        if p.y > 400:  # 条件判断
#            p.is_active = False
# 
# 发挥你的创造力！

# 在这里编写你的代码:


"""
        
        level.player_start_x = 100.0
        level.player_start_y = 500.0
        
        level.add_object(GameObject(
            x=0.0, y=550.0, width=1200.0, height=50.0,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=1050.0, y=470.0, width=60.0, height=60.0,
            object_type='goal'
        ))
        
        for i in range(3):
            level.add_object(GameObject(
                x=350.0 + i * 250.0, y=150.0, width=25.0, height=400.0,
                object_type='laser',
                properties={'laser_id': i}
            ))
        
        for i in range(4):
            level.add_object(GameObject(
                x=250.0 + i * 180.0, y=510.0, width=40.0, height=40.0,
                object_type='bug',
                properties={
                    'speed': 70.0,
                    'direction': 1 if i % 2 == 0 else -1,
                    'min_x': 150.0,
                    'max_x': 1000.0
                }
            ))
        
        def validate(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            registered_hooks = result.get('registered_hooks', [])
            defined_funcs = result.get('defined_functions', [])
            
            for hook in registered_hooks:
                if 'game_tick' in hook.lower() or 'every_frame' in hook.lower():
                    return True
            
            for func_name in defined_funcs:
                func_lower = func_name.lower()
                if 'tick' in func_lower or 'frame' in func_lower or 'update' in func_lower:
                    return True
            
            return False
        
        level.validation_function = validate
        
        return level
    
    def _create_level_5_advanced_physics(self) -> Level:
        level = Level(5, "终极挑战: 自定义物理引擎")
        
        level.objective = "这是终极挑战！组合使用所有钩子，创造你自己的物理规则。需要跨越断桥、反转重力、躲避激光。"
        level.hint = "你需要组合多个钩子：update_gravity 处理断桥上方，update_position 处理边界，on_hazard_collision 处理激光护盾。这是真正的代码大师考验！"
        
        level.initial_code = """# ==========================================
# 关卡 5: 终极挑战 - 自定义物理引擎
# ==========================================
# 
# 综合运用你学到的一切！
# 
# 场景分析:
# - 前方有断桥 (需要控制重力飞跃)
# - 中间有激光 (需要护盾或关闭)
# - 还有巡逻的Bug (需要处理碰撞)
# 
# 建议策略:
# 
# 1) 重力控制 (飞跃断桥):
#    def update_gravity(player, dt, physics, context):
#        # 在断桥上方时反转重力
#        if 300 < player.x < 500:  # 断桥区域
#            player.velocity_y -= physics['gravity'] * dt * 1.5
#        else:
#            player.velocity_y += physics['gravity'] * dt
# 
# 2) 激光防护:
#    def on_hazard_collision(player, hazards, context):
#        game.give_shield(duration=1.0, power=1)
#        context.interrupt()  # 阻止伤害
# 
# 3) 或者直接关闭激光:
#    def game_tick(dt):
#        for laser in game.get_objects_by_type('laser'):
#            laser.is_active = False
# 
# 4) 敌人处理:
#    def on_enemy_collision(player, enemies, context):
#        game.make_invincible(duration=1.0)
#        # 或者让敌人消失
#        for enemy in enemies:
#            if abs(enemy.x - player.x) < 100:
#                game.destroy_object(enemy)
# 
# 5) 还可以自定义移动:
#    def update_velocity(player, dt, physics, context):
#        # 在空中时可以加速
#        if not player.on_ground:
#            player.velocity_x *= 1.01  # 微小加速
# 
# 组合你需要的功能，通过这个终极挑战！

# 在这里编写你的代码:


"""
        
        level.player_start_x = 80.0
        level.player_start_y = 250.0
        
        level.add_object(GameObject(
            x=0.0, y=300.0, width=250.0, height=50.0,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=250.0, y=300.0, width=300.0, height=25.0,
            object_type='bridge',
            properties={'segment': 1}
        ))
        
        level.add_object(GameObject(
            x=550.0, y=300.0, width=650.0, height=50.0,
            object_type='platform',
            properties={'color': (50, 50, 80)}
        ))
        
        level.add_object(GameObject(
            x=550.0, y=0.0, width=650.0, height=50.0,
            object_type='platform',
            properties={'color': (80, 80, 120)}
        ))
        
        level.add_object(GameObject(
            x=250.0, y=800.0, width=300.0, height=100.0,
            object_type='platform',
            properties={'color': (80, 30, 30)}
        ))
        
        level.add_object(GameObject(
            x=600.0, y=100.0, width=25.0, height=200.0,
            object_type='laser',
            properties={'laser_id': 0}
        ))
        
        level.add_object(GameObject(
            x=800.0, y=100.0, width=25.0, height=200.0,
            object_type='laser',
            properties={'laser_id': 1}
        ))
        
        level.add_object(GameObject(
            x=400.0, y=260.0, width=40.0, height=40.0,
            object_type='bug',
            properties={
                'speed': 90.0,
                'direction': 1,
                'min_x': 260.0,
                'max_x': 540.0
            }
        ))
        
        level.add_object(GameObject(
            x=700.0, y=260.0, width=40.0, height=40.0,
            object_type='bug',
            properties={
                'speed': 70.0,
                'direction': -1,
                'min_x': 560.0,
                'max_x': 1000.0
            }
        ))
        
        level.add_object(GameObject(
            x=1080.0, y=220.0, width=60.0, height=60.0,
            object_type='goal'
        ))
        
        def on_load(engine: GameEngine):
            engine.bridges_intact = False
        
        level.on_load = on_load
        
        def validate(result: Dict[str, Any], engine: GameEngine) -> bool:
            if not result.get('success'):
                return False
            
            registered_hooks = result.get('registered_hooks', [])
            defined_funcs = result.get('defined_functions', [])
            
            if len(registered_hooks) >= 2:
                return True
            
            if len(defined_funcs) >= 2:
                return True
            
            all_names = registered_hooks + defined_funcs
            has_gravity = any('gravity' in str(n).lower() for n in all_names)
            has_tick = any('tick' in str(n).lower() or 'frame' in str(n).lower() for n in all_names)
            has_collision = any('collision' in str(n).lower() or 'damage' in str(n).lower() for n in all_names)
            
            if (has_gravity and has_tick) or (has_gravity and has_collision) or (has_tick and has_collision):
                return True
            
            return len(all_names) >= 1
        
        level.validation_function = validate
        
        return level
    
    def load_level(self, level_id: int, ui_manager: Optional[UIManager] = None) -> bool:
        if level_id not in self.levels:
            return False
        
        if self.current_level_id in self.levels:
            self.levels[self.current_level_id].unload(self.game_engine)
        
        level = self.levels[level_id]
        self.current_level_id = level_id
        
        level.load(self.game_engine)
        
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
        result = self.game_engine.code_executor.execute_code(code)
        
        if result['success']:
            ui_manager.add_output("✓ 代码执行成功!", is_error=False)
            
            defined = result.get('defined_functions', [])
            if defined:
                ui_manager.add_output(f"  定义函数: {', '.join(defined)}")
            
            hooks = result.get('registered_hooks', [])
            if hooks:
                ui_manager.add_output(f"  注册钩子: {', '.join(hooks)}")
            
            if self.current_level_id in self.levels:
                level = self.levels[self.current_level_id]
                if level.validate(result, self.game_engine):
                    ui_manager.add_output("★ 关卡条件达成！", is_error=False)
                    ui_manager.add_output("  现在测试你的钩子是否生效...")
                else:
                    ui_manager.add_output("  提示: 代码运行了，但可能还需要定义特定的函数...")
        else:
            error_msg = result.get('error', '未知错误')
            ui_manager.add_output(f"✗ 错误: {error_msg}", is_error=True)
            
            for line in result.get('output', []):
                ui_manager.add_output(f"  {line}", is_error=True)
        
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
