import pygame
import ast
import traceback
import inspect
from typing import Dict, Any, Callable, List, Optional, Type
from dataclasses import dataclass, field
from copy import deepcopy

from game.hooks import HookManager, HookPriority, HookContext


@dataclass
class Player:
    x: float
    y: float
    width: int = 40
    height: int = 40
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    speed: float = 300.0
    jump_force: float = 400.0
    has_shield: bool = False
    shield_duration: float = 0.0
    shield_power: int = 0
    is_alive: bool = True
    can_jump: bool = True
    on_ground: bool = False
    invincible: bool = False
    invincible_time: float = 0.0
    tags: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'x': self.x,
            'y': self.y,
            'width': self.width,
            'height': self.height,
            'velocity_x': self.velocity_x,
            'velocity_y': self.velocity_y,
            'speed': self.speed,
            'jump_force': self.jump_force,
            'has_shield': self.has_shield,
            'shield_duration': self.shield_duration,
            'shield_power': self.shield_power,
            'is_alive': self.is_alive,
            'can_jump': self.can_jump,
            'on_ground': self.on_ground,
            'invincible': self.invincible,
            'invincible_time': self.invincible_time,
            'tags': self.tags.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Player':
        player = cls(x=data['x'], y=data['y'])
        for key, value in data.items():
            if hasattr(player, key):
                setattr(player, key, value)
        return player


@dataclass
class GameObject:
    x: float
    y: float
    width: int
    height: int
    object_type: str
    properties: Dict[str, Any] = field(default_factory=dict)
    is_active: bool = True
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    tags: List[str] = field(default_factory=list)
    _id: int = field(default_factory=lambda: id(object()))
    
    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'x': self.x,
            'y': self.y,
            'width': self.width,
            'height': self.height,
            'object_type': self.object_type,
            'properties': self.properties.copy(),
            'is_active': self.is_active,
            'velocity_x': self.velocity_x,
            'velocity_y': self.velocity_y,
            'tags': self.tags.copy(),
            'id': self._id
        }
    
    def overlaps_with(self, other: 'GameObject') -> bool:
        return (
            self.x < other.x + other.width and
            self.x + self.width > other.x and
            self.y < other.y + other.height and
            self.y + self.height > other.y
        )


class GameAPI:
    def __init__(self, engine: 'GameEngine'):
        self._engine = engine
    
    def get_player(self) -> Player:
        return self._engine.player
    
    def get_objects_by_type(self, object_type: str) -> List[GameObject]:
        return [obj for obj in self._engine.game_objects if obj.object_type == object_type]
    
    def get_objects_by_tag(self, tag: str) -> List[GameObject]:
        return [obj for obj in self._engine.game_objects if tag in obj.tags]
    
    def get_all_objects(self) -> List[GameObject]:
        return self._engine.game_objects.copy()
    
    def spawn_object(self, x: float, y: float, width: int, height: int, 
                     object_type: str, properties: Dict[str, Any] = None) -> GameObject:
        obj = GameObject(
            x=x, y=y, width=width, height=height,
            object_type=object_type,
            properties=properties or {}
        )
        self._engine.add_game_object(obj)
        return obj
    
    def destroy_object(self, obj: GameObject):
        if obj in self._engine.game_objects:
            obj.is_active = False
    
    def get_physics(self) -> Dict[str, Any]:
        return self._engine.physics.copy()
    
    def set_physics(self, key: str, value: Any):
        if key in self._engine.physics:
            self._engine.physics[key] = value
    
    def add_hook(self, hook_name: str, callback: Callable, 
                 priority: str = 'NORMAL', is_decorator: bool = False):
        priority_map = {
            'LOWEST': HookPriority.LOWEST,
            'LOW': HookPriority.LOW,
            'NORMAL': HookPriority.NORMAL,
            'HIGH': HookPriority.HIGH,
            'HIGHEST': HookPriority.HIGHEST,
            'OVERRIDE': HookPriority.OVERRIDE
        }
        prio = priority_map.get(priority.upper(), HookPriority.NORMAL)
        
        self._engine.hook_manager.register_hook(
            hook_name=hook_name,
            callback=callback,
            priority=prio,
            is_decorator=is_decorator,
            metadata={'from_player': True}
        )
    
    def remove_hook(self, hook_name: str):
        self._engine.hook_manager.unregister_hook(hook_name)
    
    def win_level(self):
        self._engine.level_complete = True
    
    def kill_player(self):
        if self._engine.player:
            self._engine.player.is_alive = False
    
    def give_shield(self, duration: float = 5.0, power: int = 1):
        if self._engine.player:
            self._engine.player.has_shield = True
            self._engine.player.shield_duration = duration
            self._engine.player.shield_power = power
    
    def make_invincible(self, duration: float = 3.0):
        if self._engine.player:
            self._engine.player.invincible = True
            self._engine.player.invincible_time = duration
    
    def log(self, message: str):
        print(f"[GameAPI] {message}")


class CodeExecutor:
    def __init__(self, engine: 'GameEngine'):
        self.engine = engine
        self.api = GameAPI(engine)
        
        self.safe_globals = {
            '__builtins__': {
                'print': print,
                'list': list,
                'range': range,
                'len': len,
                'abs': abs,
                'min': min,
                'max': max,
                'sum': sum,
                'int': int,
                'float': float,
                'str': str,
                'bool': bool,
                'dict': dict,
                'tuple': tuple,
                'type': type,
                'isinstance': isinstance,
                'callable': callable,
                'hasattr': hasattr,
                'getattr': getattr,
                'setattr': setattr,
                'True': True,
                'False': False,
                'None': None,
            }
        }
        
        self.local_vars: Dict[str, Any] = {}
        self._defined_functions: Dict[str, Callable] = {}
        self._execution_history: List[Dict[str, Any]] = []
    
    def _is_safe_ast(self, node: ast.AST) -> bool:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return False
        
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                forbidden = ['exec', 'eval', 'open', 'input', '__import__', 
                            'compile', 'globals', 'locals', 'vars', 'dir']
                if node.func.id in forbidden:
                    return False
        
        if isinstance(node, ast.Attribute):
            forbidden_attrs = ['__dict__', '__class__', '__subclasses__', 
                              '__mro__', '__bases__', '__globals__']
            if isinstance(node.attr, str) and node.attr.startswith('__'):
                return False
        
        for child in ast.iter_child_nodes(node):
            if not self._is_safe_ast(child):
                return False
        
        return True
    
    def _create_player_namespace(self) -> Dict[str, Any]:
        namespace = {
            'game': self.api,
            'GameAPI': GameAPI,
            'HookPriority': HookPriority,
        }
        
        namespace.update(self.safe_globals)
        namespace['__builtins__'] = self.safe_globals['__builtins__'].copy()
        
        return namespace
    
    def execute_code(self, code: str) -> Dict[str, Any]:
        result = {
            'success': False,
            'output': [],
            'error': None,
            'defined_functions': [],
            'registered_hooks': [],
        }
        
        try:
            parsed = ast.parse(code)
            
            if not self._is_safe_ast(parsed):
                result['error'] = "代码包含禁止的操作"
                return result
            
            namespace = self._create_player_namespace()
            namespace.update(self.local_vars)
            
            try:
                exec(compile(code, '<player_code>', 'exec'), namespace)
            except Exception as e:
                result['error'] = f"执行错误: {type(e).__name__}: {str(e)}"
                result['output'].append(traceback.format_exc())
                return result
            
            for name, value in namespace.items():
                if name.startswith('_'):
                    continue
                
                if callable(value) and not isinstance(value, type):
                    try:
                        sig = inspect.signature(value)
                        self._defined_functions[name] = value
                        result['defined_functions'].append(name)
                        
                        hook_name = self._function_name_to_hook(name)
                        if hook_name:
                            self.api.add_hook(hook_name, value, priority='NORMAL')
                            result['registered_hooks'].append(f"{name} -> {hook_name}")
                            result['output'].append(f"已注册钩子: {name} -> {hook_name}")
                    
                    except (TypeError, ValueError):
                        pass
                
                elif not callable(value):
                    self.local_vars[name] = value
            
            result['success'] = True
            result['output'].append("代码执行成功!")
            
            for var_name in self.local_vars:
                if not var_name.startswith('_') and var_name not in ['game', 'HookPriority']:
                    result['output'].append(f"  变量: {var_name} = {repr(self.local_vars[var_name])[:50]}")
            
        except SyntaxError as e:
            result['error'] = f"语法错误: 第{e.lineno}行: {e.msg}"
            if hasattr(e, 'text'):
                result['output'].append(f"  {e.text}")
        except IndentationError as e:
            result['error'] = f"缩进错误: 第{e.lineno}行: {e.msg}"
        except Exception as e:
            result['error'] = f"错误: {type(e).__name__}: {str(e)}"
            result['output'].append(traceback.format_exc())
        
        self._execution_history.append({
            'code': code[:500],
            'result': result['success'],
            'error': result['error'],
        })
        
        if len(self._execution_history) > 50:
            self._execution_history = self._execution_history[-50:]
        
        return result
    
    def _function_name_to_hook(self, func_name: str) -> Optional[str]:
        hook_mappings = {
            'update_gravity': 'update_gravity',
            'on_update_gravity': 'update_gravity',
            'update_velocity': 'update_velocity',
            'on_update_velocity': 'update_velocity',
            'update_position': 'update_position',
            'on_update_position': 'update_position',
            'platform_collision': 'platform_collision',
            'on_platform_collision': 'platform_collision',
            'enemy_collision': 'enemy_collision',
            'on_enemy_collision': 'enemy_collision',
            'hazard_collision': 'hazard_collision',
            'on_hazard_collision': 'hazard_collision',
            'goal_collision': 'goal_collision',
            'on_goal_collision': 'goal_collision',
            'on_player_damage': 'on_player_damage',
            'shield_generator': 'shield_generator',
            'on_shield': 'shield_generator',
            'game_tick': 'game_tick',
            'on_tick': 'game_tick',
            'every_frame': 'game_tick',
        }
        return hook_mappings.get(func_name.lower())
    
    def get_defined_function(self, name: str) -> Optional[Callable]:
        return self._defined_functions.get(name)
    
    def clear_defined_functions(self):
        self._defined_functions.clear()
        self.local_vars.clear()
    
    def evaluate_expression(self, expr: str) -> Any:
        try:
            namespace = self._create_player_namespace()
            namespace.update(self.local_vars)
            return eval(compile(expr, '<expression>', 'eval'), namespace)
        except Exception as e:
            return None


class GameEngine:
    def __init__(self, screen_width: int, screen_height: int):
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        self.player: Optional[Player] = None
        self.game_objects: List[GameObject] = []
        
        self.physics = {
            'gravity': 980.0,
            'gravity_x': 0.0,
            'friction': 0.85,
            'air_resistance': 0.98,
            'max_velocity_x': 800.0,
            'max_velocity_y': 1200.0,
            'bounce_factor': 0.0,
        }
        
        self.hook_manager = HookManager(self)
        self.code_executor = CodeExecutor(self)
        
        self.current_level = None
        self.level_complete = False
        self.game_paused = False
        self.game_time = 0.0
        
        self.camera_x = 0.0
        self.camera_y = 0.0
        self.camera_smoothness = 0.1
        
        self.lasers_active = True
        self.bridges_intact = False
        
        self._register_default_hooks()
    
    def _register_default_hooks(self):
        self.hook_manager.set_original('update_gravity', self._default_update_gravity)
        self.hook_manager.set_original('update_velocity', self._default_update_velocity)
        self.hook_manager.set_original('update_position', self._default_update_position)
        self.hook_manager.set_original('platform_collision', self._default_platform_collision)
        self.hook_manager.set_original('enemy_collision', self._default_enemy_collision)
        self.hook_manager.set_original('hazard_collision', self._default_hazard_collision)
        self.hook_manager.set_original('goal_collision', self._default_goal_collision)
        self.hook_manager.set_original('on_player_damage', self._default_on_player_damage)
        self.hook_manager.set_original('shield_generator', self._default_shield_generator)
        self.hook_manager.set_original('game_tick', self._default_game_tick)
    
    def _default_update_gravity(self, player: Player, dt: float, physics: Dict[str, Any], context: HookContext):
        if not player:
            return
        
        gravity = physics.get('gravity', 980.0)
        gravity_x = physics.get('gravity_x', 0.0)
        
        player.velocity_y += gravity * dt
        player.velocity_x += gravity_x * dt
        
        max_vy = physics.get('max_velocity_y', 1200.0)
        if abs(player.velocity_y) > max_vy:
            player.velocity_y = max_vy if player.velocity_y > 0 else -max_vy
    
    def _default_update_velocity(self, player: Player, dt: float, physics: Dict[str, Any], context: HookContext):
        if not player:
            return
        
        friction = physics.get('friction', 0.85)
        air_resistance = physics.get('air_resistance', 0.98)
        
        if player.on_ground:
            player.velocity_x *= friction
        else:
            player.velocity_x *= air_resistance
        
        max_vx = physics.get('max_velocity_x', 800.0)
        if abs(player.velocity_x) > max_vx:
            player.velocity_x = max_vx if player.velocity_x > 0 else -max_vx
    
    def _default_update_position(self, player: Player, dt: float, physics: Dict[str, Any], context: HookContext):
        if not player:
            return
        
        player.x += player.velocity_x * dt
        player.y += player.velocity_y * dt
        
        if player.x < 0:
            player.x = 0
            player.velocity_x = 0
        
        screen_right = self.screen_width - player.width
        if player.x > screen_right:
            player.x = screen_right
            player.velocity_x = 0
        
        if player.y > self.screen_height + 100:
            player.is_alive = False
    
    def _default_platform_collision(self, player: Player, platforms: List[GameObject], context: HookContext):
        if not player:
            return
        
        player.on_ground = False
        player_rect = pygame.Rect(int(player.x), int(player.y), player.width, player.height)
        
        for platform in platforms:
            if not platform.is_active:
                continue
            
            plat_rect = platform.get_rect()
            
            if player_rect.colliderect(plat_rect):
                prev_bottom = player.y + player.height - player.velocity_y * 0.016
                prev_top = player.y - player.velocity_y * 0.016
                
                if player.velocity_y > 0 and prev_bottom <= plat_rect.top:
                    player.y = plat_rect.top - player.height
                    player.velocity_y = 0
                    player.on_ground = True
                    player.can_jump = True
                
                elif player.velocity_y < 0 and prev_top >= plat_rect.bottom:
                    player.y = plat_rect.bottom
                    player.velocity_y = 0
                
                else:
                    prev_right = player.x + player.width - player.velocity_x * 0.016
                    prev_left = player.x - player.velocity_x * 0.016
                    
                    if player.velocity_x > 0 and prev_right <= plat_rect.left:
                        player.x = plat_rect.left - player.width
                        player.velocity_x = 0
                    elif player.velocity_x < 0 and prev_left >= plat_rect.right:
                        player.x = plat_rect.right
                        player.velocity_x = 0
    
    def _default_enemy_collision(self, player: Player, enemies: List[GameObject], context: HookContext):
        if not player or not player.is_alive:
            return
        
        player_rect = pygame.Rect(int(player.x), int(player.y), player.width, player.height)
        
        for enemy in enemies:
            if not enemy.is_active:
                continue
            
            enemy_rect = enemy.get_rect()
            
            if player_rect.colliderect(enemy_rect):
                if player.has_shield and player.shield_power > 0:
                    player.shield_power -= 1
                    if player.shield_power <= 0:
                        player.has_shield = False
                    enemy.is_active = False
                elif not player.invincible:
                    self.hook_manager.execute_hook(
                        'on_player_damage',
                        player=player,
                        damage_source=enemy,
                        damage_amount=1
                    )
    
    def _default_hazard_collision(self, player: Player, hazards: List[GameObject], context: HookContext):
        if not player or not player.is_alive:
            return
        
        if not self.lasers_active:
            return
        
        player_rect = pygame.Rect(int(player.x), int(player.y), player.width, player.height)
        
        for hazard in hazards:
            if not hazard.is_active:
                continue
            
            hazard_rect = hazard.get_rect()
            
            if player_rect.colliderect(hazard_rect):
                if player.has_shield and player.shield_power > 0:
                    player.shield_power -= 1
                    if player.shield_power <= 0:
                        player.has_shield = False
                elif not player.invincible:
                    self.hook_manager.execute_hook(
                        'on_player_damage',
                        player=player,
                        damage_source=hazard,
                        damage_amount=1
                    )
    
    def _default_goal_collision(self, player: Player, goals: List[GameObject], context: HookContext):
        if not player or not player.is_alive:
            return
        
        player_rect = pygame.Rect(int(player.x), int(player.y), player.width, player.height)
        
        for goal in goals:
            if not goal.is_active:
                continue
            
            goal_rect = goal.get_rect()
            
            if player_rect.colliderect(goal_rect):
                self.level_complete = True
    
    def _default_on_player_damage(self, player: Player, damage_source, damage_amount: int, context: HookContext):
        if player:
            player.is_alive = False
    
    def _default_shield_generator(self, player: Player, context: HookContext):
        if not player:
            return
        
        if player.has_shield and player.shield_duration > 0:
            player.shield_duration -= 0.016
            if player.shield_duration <= 0:
                player.has_shield = False
                player.shield_power = 0
        
        if player.invincible and player.invincible_time > 0:
            player.invincible_time -= 0.016
            if player.invincible_time <= 0:
                player.invincible = False
    
    def _default_game_tick(self, dt: float, context: HookContext):
        for obj in self.game_objects:
            if obj.object_type == 'bug' and obj.is_active:
                speed = obj.properties.get('speed', 50.0)
                direction = obj.properties.get('direction', 1)
                min_x = obj.properties.get('min_x', 0.0)
                max_x = obj.properties.get('max_x', 1000.0)
                
                obj.x += speed * direction * dt
                
                if obj.x <= min_x:
                    obj.x = min_x
                    obj.properties['direction'] = 1
                elif obj.x >= max_x:
                    obj.x = max_x
                    obj.properties['direction'] = -1
            
            elif obj.object_type == 'bridge':
                obj.is_active = self.bridges_intact
            
            elif obj.object_type == 'laser':
                obj.is_active = self.lasers_active
    
    def init_player(self, x: float, y: float):
        self.player = Player(x=x, y=y)
    
    def add_game_object(self, obj: GameObject):
        self.game_objects.append(obj)
    
    def clear_game_objects(self):
        self.game_objects.clear()
    
    def get_objects_by_type(self, object_type: str) -> List[GameObject]:
        return [obj for obj in self.game_objects if obj.object_type == object_type]
    
    def handle_event(self, event):
        if not self.player or not self.player.is_alive:
            return
        
        if event.type == pygame.KEYDOWN:
            if event.key in [pygame.K_a, pygame.K_LEFT]:
                self.player.velocity_x = -self.player.speed
            elif event.key in [pygame.K_d, pygame.K_RIGHT]:
                self.player.velocity_x = self.player.speed
            elif event.key in [pygame.K_w, pygame.K_UP, pygame.K_SPACE]:
                if self.player.on_ground and self.player.can_jump:
                    self.player.velocity_y = -self.player.jump_force
                    self.player.on_ground = False
                    self.player.can_jump = False
        
        elif event.type == pygame.KEYUP:
            if event.key in [pygame.K_a, pygame.K_LEFT, pygame.K_d, pygame.K_RIGHT]:
                pass
    
    def update(self, dt: float):
        if self.game_paused:
            return
        
        self.game_time += dt
        
        self.hook_manager.execute_hook('game_tick', dt=dt)
        
        if self.player and self.player.is_alive:
            platforms = self.get_objects_by_type('platform')
            bridges = self.get_objects_by_type('bridge')
            all_platforms = platforms + bridges
            
            enemies = self.get_objects_by_type('bug')
            hazards = self.get_objects_by_type('laser')
            goals = self.get_objects_by_type('goal')
            
            self.hook_manager.execute_hook(
                'update_gravity',
                player=self.player,
                dt=dt,
                physics=self.physics
            )
            
            self.hook_manager.execute_hook(
                'update_velocity',
                player=self.player,
                dt=dt,
                physics=self.physics
            )
            
            self.hook_manager.execute_hook(
                'update_position',
                player=self.player,
                dt=dt,
                physics=self.physics
            )
            
            self.hook_manager.execute_hook(
                'platform_collision',
                player=self.player,
                platforms=all_platforms
            )
            
            self.hook_manager.execute_hook(
                'enemy_collision',
                player=self.player,
                enemies=enemies
            )
            
            self.hook_manager.execute_hook(
                'hazard_collision',
                player=self.player,
                hazards=hazards
            )
            
            self.hook_manager.execute_hook(
                'goal_collision',
                player=self.player,
                goals=goals
            )
            
            self.hook_manager.execute_hook(
                'shield_generator',
                player=self.player
            )
        
        self._update_camera()
    
    def _update_camera(self):
        if not self.player:
            return
        
        target_x = self.player.x - self.screen_width / 2 + self.player.width / 2
        target_y = self.player.y - self.screen_height / 2 + self.player.height / 2
        
        self.camera_x += (target_x - self.camera_x) * self.camera_smoothness
        self.camera_y += (target_y - self.camera_y) * self.camera_smoothness
    
    def check_on_ground(self) -> bool:
        return self.player.on_ground if self.player else False
    
    def check_collision(self, rect1, rect2):
        return rect1.colliderect(rect2)
    
    def render(self, screen):
        for obj in self.game_objects:
            if not obj.is_active:
                continue
            
            screen_x = obj.x - self.camera_x
            screen_y = obj.y - self.camera_y
            
            if screen_x + obj.width < -100 or screen_x > self.screen_width + 100:
                continue
            if screen_y + obj.height < -100 or screen_y > self.screen_height + 100:
                continue
            
            self._render_object(screen, obj, screen_x, screen_y)
        
        if self.player and self.player.is_alive:
            self._render_player(screen)
    
    def _render_object(self, screen, obj: GameObject, x: float, y: float):
        rect = pygame.Rect(int(x), int(y), obj.width, obj.height)
        
        if obj.object_type == 'platform':
            color = obj.properties.get('color', (80, 80, 100))
            pygame.draw.rect(screen, color, rect)
            pygame.draw.rect(screen, (60, 60, 80), rect, 2)
            
            grid_color = (70, 70, 90)
            for i in range(0, obj.width, 20):
                pygame.draw.line(screen, grid_color, (x + i, y), (x + i, y + obj.height), 1)
            for j in range(0, obj.height, 20):
                pygame.draw.line(screen, grid_color, (x, y + j), (x + obj.width, y + j), 1)
        
        elif obj.object_type == 'bug':
            center_x = int(x + obj.width / 2)
            center_y = int(y + obj.height / 2)
            radius = obj.width // 2
            
            glow_color = (255, 30, 30, 100)
            pygame.draw.circle(screen, (255, 50, 50), (center_x, center_y), radius + 3)
            pygame.draw.circle(screen, (200, 0, 0), (center_x, center_y), radius)
            pygame.draw.circle(screen, (255, 100, 100), (center_x - 3, center_y - 3), radius // 3)
            
            eye_color = (255, 255, 0)
            pygame.draw.circle(screen, eye_color, (center_x - 5, center_y - 2), 3)
            pygame.draw.circle(screen, eye_color, (center_x + 5, center_y - 2), 3)
        
        elif obj.object_type == 'laser':
            if obj.is_active:
                import random
                flicker = random.randint(-20, 20)
                color1 = (255, 0, 100)
                color2 = (255, 100 + flicker, 150)
                
                pygame.draw.rect(screen, color2, rect)
                pygame.draw.rect(screen, color1, (x + 2, y + 2, obj.width - 4, obj.height - 4))
                
                center_x = x + obj.width / 2
                pygame.draw.line(screen, (255, 200, 200), 
                               (center_x, y), (center_x, y + obj.height), 2)
        
        elif obj.object_type == 'goal':
            import math
            time_val = self.game_time * 3
            pulse = 0.8 + 0.2 * math.sin(time_val)
            
            center_x = int(x + obj.width / 2)
            center_y = int(y + obj.height / 2)
            radius = int(min(obj.width, obj.height) / 2 * pulse)
            
            pygame.draw.circle(screen, (0, 255, 150), (center_x, center_y), radius + 5)
            pygame.draw.circle(screen, (0, 200, 100), (center_x, center_y), radius)
            pygame.draw.circle(screen, (100, 255, 200), (center_x, center_y), radius // 2)
            
            for i in range(8):
                angle = (i * math.pi / 4) + time_val
                outer_r = radius + 10
                inner_r = radius * 0.6
                x1 = center_x + math.cos(angle) * inner_r
                y1 = center_y + math.sin(angle) * inner_r
                x2 = center_x + math.cos(angle) * outer_r
                y2 = center_y + math.sin(angle) * outer_r
                pygame.draw.line(screen, (0, 255, 150), (int(x1), int(y1)), (int(x2), int(y2)), 2)
        
        elif obj.object_type == 'bridge':
            if obj.is_active:
                color = (139, 90, 43)
                highlight = (160, 110, 60)
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, highlight, (x, y, obj.width, 5))
                
                for i in range(0, obj.width, 15):
                    pygame.draw.line(screen, (100, 60, 30), (x + i, y), (x + i, y + obj.height), 1)
            else:
                pass
    
    def _render_player(self, screen):
        if not self.player:
            return
        
        x = self.player.x - self.camera_x
        y = self.player.y - self.camera_y
        
        if self.player.invincible:
            import math
            alpha = int(128 + 127 * math.sin(self.game_time * 20))
            color = (100, alpha, 255)
        elif self.player.has_shield:
            color = (50, 200, 255)
        else:
            color = (100, 180, 255)
        
        player_rect = pygame.Rect(int(x), int(y), self.player.width, self.player.height)
        
        if self.player.has_shield:
            import math
            pulse = 1.0 + 0.1 * math.sin(self.game_time * 10)
            shield_radius = int(self.player.width * pulse)
            center_x = int(x + self.player.width / 2)
            center_y = int(y + self.player.height / 2)
            pygame.draw.circle(screen, (0, 200, 255, 100), (center_x, center_y), shield_radius, 3)
            pygame.draw.circle(screen, (0, 150, 255, 50), (center_x, center_y), shield_radius + 5, 1)
        
        pygame.draw.rect(screen, color, player_rect)
        pygame.draw.rect(screen, (50, 120, 200), player_rect, 2)
        
        eye_color = (255, 255, 255)
        eye_x1 = int(x + self.player.width * 0.3)
        eye_x2 = int(x + self.player.width * 0.7)
        eye_y = int(y + self.player.height * 0.3)
        
        pygame.draw.circle(screen, eye_color, (eye_x1, eye_y), 5)
        pygame.draw.circle(screen, eye_color, (eye_x2, eye_y), 5)
        
        pygame.draw.circle(screen, (0, 0, 0), (eye_x1, eye_y), 2)
        pygame.draw.circle(screen, (0, 0, 0), (eye_x2, eye_y), 2)
        
        if self.player.velocity_x > 0:
            pygame.draw.circle(screen, (0, 0, 0), (eye_x1 + 1, eye_y), 2)
            pygame.draw.circle(screen, (0, 0, 0), (eye_x2 + 1, eye_y), 2)
        elif self.player.velocity_x < 0:
            pygame.draw.circle(screen, (0, 0, 0), (eye_x1 - 1, eye_y), 2)
            pygame.draw.circle(screen, (0, 0, 0), (eye_x2 - 1, eye_y), 2)
