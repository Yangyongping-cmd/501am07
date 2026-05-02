import pygame
import sys
from game.engine import GameEngine
from game.ui import UIManager
from game.levels import LevelManager

def main():
    pygame.init()
    
    screen_width, screen_height = 1200, 800
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("赛博语法重构 - Cyber Syntax Refactor")
    
    clock = pygame.time.Clock()
    fps = 60
    
    game_engine = GameEngine(screen_width, screen_height)
    ui_manager = UIManager(screen)
    level_manager = LevelManager(game_engine)
    
    level_manager.load_level(1, ui_manager)
    
    keys_pressed = {}
    key_repeat_delay = 400
    key_repeat_interval = 50
    last_key_time = {}
    
    running = True
    while running:
        dt = clock.tick(fps) / 1000.0
        current_time = pygame.time.get_ticks()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.KEYDOWN:
                keys_pressed[event.key] = True
                last_key_time[event.key] = current_time
                
                if event.key == pygame.K_RETURN and pygame.key.get_mods() & pygame.KMOD_CTRL:
                    code = ui_manager.get_code()
                    ui_manager.clear_output()
                    ui_manager.add_output(">>> 执行代码...")
                    level_manager.execute_code(code, ui_manager)
                
                elif event.key == pygame.K_r:
                    if not game_engine.player or not game_engine.player.is_alive:
                        level_manager.load_level(level_manager.current_level_id, ui_manager)
                
                elif event.key == pygame.K_RETURN:
                    if game_engine.level_complete:
                        if level_manager.has_next_level():
                            level_manager.next_level(ui_manager)
                        else:
                            ui_manager.add_output("恭喜！你已完成所有关卡！")
                
                else:
                    ui_manager.handle_event(event)
                    game_engine.handle_event(event)
            
            elif event.type == pygame.KEYUP:
                if event.key in keys_pressed:
                    del keys_pressed[event.key]
                    if event.key in last_key_time:
                        del last_key_time[event.key]
            
            else:
                ui_manager.handle_event(event)
                game_engine.handle_event(event)
        
        for key, pressed in keys_pressed.items():
            if pressed:
                time_since_down = current_time - last_key_time.get(key, 0)
                if time_since_down >= key_repeat_delay:
                    interval = key_repeat_interval
                    elapsed_since_repeat = time_since_down - key_repeat_delay
                    if elapsed_since_repeat >= interval:
                        last_key_time[key] = current_time - (elapsed_since_repeat % interval)
                        
                        fake_event = pygame.event.Event(pygame.KEYDOWN, key=key, unicode='')
                        ui_manager.handle_event(fake_event)
        
        game_engine.update(dt)
        ui_manager.update(dt)
        
        if game_engine.player:
            ui_manager.game_status['player_alive'] = game_engine.player.is_alive
        ui_manager.game_status['level_complete'] = game_engine.level_complete
        
        if game_engine.level_complete:
            ui_manager.game_status['score'] += 100
        
        screen.fill((10, 10, 30))
        
        _draw_background_effects(screen, current_time)
        
        game_engine.render(screen)
        ui_manager.render(screen)
        
        pygame.display.flip()
    
    pygame.quit()
    sys.exit()

def _draw_background_effects(screen, current_time):
    width, height = screen.get_size()
    
    for i in range(20):
        x = (current_time * 0.02 + i * 100) % width
        y = (i * 47) % height
        alpha = 20 + int(10 * (i % 3))
        color = (0, alpha, alpha + 50)
        pygame.draw.circle(screen, color, (int(x), y), 2)
    
    for i in range(10):
        x1 = (i * 200 + current_time * 0.01) % width
        y1 = 0
        x2 = x1
        y2 = height
        alpha = 5 + (i % 2) * 5
        color = (0, alpha, alpha)
        pygame.draw.line(screen, color, (x1, y1), (x2, y2), 1)

if __name__ == "__main__":
    main()
