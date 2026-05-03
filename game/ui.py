import pygame
import textwrap
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass

@dataclass
class UIElement:
    x: int
    y: int
    width: int
    height: int
    element_type: str
    text: str = ""
    color: tuple = (200, 200, 200)
    bg_color: tuple = (30, 30, 50)
    border_color: tuple = (100, 100, 150)
    is_active: bool = True
    data: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.data is None:
            self.data = {}

class CodeEditor:
    def __init__(self, x: int, y: int, width: int, height: int):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        
        self.lines: List[str] = [""]
        self.cursor_line = 0
        self.cursor_col = 0
        self.scroll_offset = 0
        
        self.font = pygame.font.Font(None, 24)
        self.line_height = 30
        self.padding = 10
        
        self.bg_color = (15, 15, 35)
        self.border_color = (0, 150, 200)
        self.text_color = (200, 200, 200)
        self.cursor_color = (0, 255, 255)
        self.line_num_color = (100, 100, 150)
        
        self.key_repeat_delay = 500
        self.key_repeat_interval = 50
        self._last_key = None
        self._key_timer = 0
        self._is_repeating = False
    
    def insert_char(self, char: str):
        if len(char) == 1:
            current_line = self.lines[self.cursor_line]
            self.lines[self.cursor_line] = (
                current_line[:self.cursor_col] + char + current_line[self.cursor_col:]
            )
            self.cursor_col += 1
    
    def insert_newline(self):
        current_line = self.lines[self.cursor_line]
        indent = 0
        while indent < len(current_line) and current_line[indent] in ' \t':
            indent += 1
        
        new_line = ' ' * indent
        if current_line.rstrip().endswith(':'):
            new_line += '    '
        
        self.lines[self.cursor_line] = current_line[:self.cursor_col]
        self.lines.insert(self.cursor_line + 1, new_line + current_line[self.cursor_col:])
        self.cursor_line += 1
        self.cursor_col = len(new_line)
    
    def delete_char(self, backspace: bool = True):
        if backspace:
            if self.cursor_col > 0:
                current_line = self.lines[self.cursor_line]
                self.lines[self.cursor_line] = current_line[:self.cursor_col-1] + current_line[self.cursor_col:]
                self.cursor_col -= 1
            elif self.cursor_line > 0:
                prev_len = len(self.lines[self.cursor_line - 1])
                self.lines[self.cursor_line - 1] += self.lines[self.cursor_line]
                del self.lines[self.cursor_line]
                self.cursor_line -= 1
                self.cursor_col = prev_len
        else:
            if self.cursor_col < len(self.lines[self.cursor_line]):
                current_line = self.lines[self.cursor_line]
                self.lines[self.cursor_line] = current_line[:self.cursor_col] + current_line[self.cursor_col+1:]
            elif self.cursor_line < len(self.lines) - 1:
                self.lines[self.cursor_line] += self.lines[self.cursor_line + 1]
                del self.lines[self.cursor_line + 1]
    
    def move_cursor(self, dx: int = 0, dy: int = 0):
        if dy != 0:
            new_line = max(0, min(len(self.lines) - 1, self.cursor_line + dy))
            self.cursor_line = new_line
            self.cursor_col = min(self.cursor_col, len(self.lines[self.cursor_line]))
        
        if dx != 0:
            new_col = max(0, min(len(self.lines[self.cursor_line]), self.cursor_col + dx))
            self.cursor_col = new_col
    
    def get_text(self) -> str:
        return '\n'.join(self.lines)
    
    def set_text(self, text: str):
        self.lines = text.split('\n') if text else ['']
        self.cursor_line = 0
        self.cursor_col = 0
    
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            self._last_key = event.key
            self._key_timer = pygame.time.get_ticks()
            self._is_repeating = False
            
            if event.key == pygame.K_RETURN:
                self.insert_newline()
            elif event.key == pygame.K_BACKSPACE:
                self.delete_char(backspace=True)
            elif event.key == pygame.K_DELETE:
                self.delete_char(backspace=False)
            elif event.key == pygame.K_LEFT:
                self.move_cursor(dx=-1)
            elif event.key == pygame.K_RIGHT:
                self.move_cursor(dx=1)
            elif event.key == pygame.K_UP:
                self.move_cursor(dy=-1)
            elif event.key == pygame.K_DOWN:
                self.move_cursor(dy=1)
            elif event.key == pygame.K_TAB:
                for _ in range(4):
                    self.insert_char(' ')
            elif event.unicode and event.key not in [pygame.K_RETURN, pygame.K_BACKSPACE, pygame.K_DELETE, 
                                                       pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN, pygame.K_TAB]:
                self.insert_char(event.unicode)
            
            return True
        return False
    
    def update(self, dt: float):
        pass
    
    def render(self, screen):
        pygame.draw.rect(screen, self.bg_color, (self.x, self.y, self.width, self.height))
        pygame.draw.rect(screen, self.border_color, (self.x, self.y, self.width, self.height), 2)
        
        visible_lines = (self.height - 2 * self.padding) // self.line_height
        
        max_scroll = max(0, len(self.lines) - visible_lines)
        if self.cursor_line - self.scroll_offset >= visible_lines:
            self.scroll_offset = min(max_scroll, self.cursor_line - visible_lines + 1)
        elif self.cursor_line < self.scroll_offset:
            self.scroll_offset = max(0, self.cursor_line)
        
        line_num_width = 40
        code_area_x = self.x + line_num_width
        
        for i in range(visible_lines):
            line_idx = i + self.scroll_offset
            if line_idx >= len(self.lines):
                break
            
            line_y = self.y + self.padding + i * self.line_height
            
            line_num_surf = self.font.render(str(line_idx + 1), True, self.line_num_color)
            screen.blit(line_num_surf, (self.x + 5, line_y))
            
            line_text = self.lines[line_idx]
            text_surf = self.font.render(line_text, True, self.text_color)
            screen.blit(text_surf, (code_area_x, line_y))
            
            if line_idx == self.cursor_line:
                cursor_x = code_area_x + self.font.render(line_text[:self.cursor_col], True, self.text_color).get_width()
                cursor_rect = pygame.Rect(cursor_x, line_y, 2, self.line_height - 2)
                pygame.draw.rect(screen, self.cursor_color, cursor_rect)

class UIManager:
    def __init__(self, screen):
        self.screen = screen
        self.screen_width = screen.get_width()
        self.screen_height = screen.get_height()
        
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)
        
        self.code_editor = CodeEditor(
            x=10,
            y=self.screen_height - 300,
            width=self.screen_width - 20,
            height=290
        )
        
        self.elements: List[UIElement] = []
        self.buttons: List[dict] = []
        
        self.output_text: List[str] = []
        self.output_max_lines = 10
        
        self.current_level_info = {
            'title': '',
            'objective': '',
            'hint': ''
        }
        
        self.game_status = {
            'level_complete': False,
            'player_alive': True,
            'score': 0
        }
    
    def add_output(self, text: str, is_error: bool = False):
        lines = text.split('\n')
        for line in lines:
            self.output_text.append((line, is_error))
        while len(self.output_text) > self.output_max_lines:
            self.output_text.pop(0)
    
    def clear_output(self):
        self.output_text = []
    
    def set_level_info(self, title: str, objective: str, hint: str):
        self.current_level_info = {
            'title': title,
            'objective': objective,
            'hint': hint
        }
    
    def set_initial_code(self, code: str):
        self.code_editor.set_text(code)
    
    def get_code(self) -> str:
        return self.code_editor.get_text()
    
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = pygame.mouse.get_pos()
            for btn in self.buttons:
                if btn['rect'].collidepoint(mouse_pos):
                    if btn['callback']:
                        btn['callback']()
                    return True
        
        if self.code_editor:
            return self.code_editor.handle_event(event)
        
        return False
    
    def update(self, dt: float):
        if self.code_editor:
            self.code_editor.update(dt)
    
    def render(self, screen):
        self._render_hud(screen)
        self._render_level_info(screen)
        self._render_output_panel(screen)
        
        if self.code_editor:
            self.code_editor.render(screen)
        
        self._render_buttons(screen)
        
        if not self.game_status['player_alive']:
            self._render_game_over(screen)
        elif self.game_status['level_complete']:
            self._render_level_complete(screen)
    
    def _render_hud(self, screen):
        hud_bg = pygame.Rect(0, 0, self.screen_width, 60)
        pygame.draw.rect(screen, (20, 20, 40), hud_bg)
        pygame.draw.line(screen, (0, 150, 200), (0, 60), (self.screen_width, 60), 2)
        
        title_text = self.font_medium.render("赛博语法重构", True, (0, 255, 255))
        screen.blit(title_text, (20, 15))
        
        level_text = self.font_small.render(f"关卡: {self.current_level_info['title']}", True, (200, 200, 200))
        screen.blit(level_text, (250, 20))
        
        score_text = self.font_small.render(f"分数: {self.game_status['score']}", True, (255, 200, 0))
        screen.blit(score_text, (self.screen_width - 150, 20))
    
    def _render_level_info(self, screen):
        info_panel_x = self.screen_width - 350
        info_panel_y = 70
        info_panel_w = 340
        info_panel_h = 150
        
        pygame.draw.rect(screen, (15, 15, 35), (info_panel_x, info_panel_y, info_panel_w, info_panel_h))
        pygame.draw.rect(screen, (0, 100, 150), (info_panel_x, info_panel_y, info_panel_w, info_panel_h), 2)
        
        obj_title = self.font_small.render("任务目标:", True, (0, 200, 255))
        screen.blit(obj_title, (info_panel_x + 10, info_panel_y + 10))
        
        objective_lines = textwrap.wrap(self.current_level_info['objective'], width=40)
        for i, line in enumerate(objective_lines):
            line_surf = self.font_small.render(line, True, (200, 200, 200))
            screen.blit(line_surf, (info_panel_x + 10, info_panel_y + 40 + i * 20))
        
        hint_title = self.font_small.render("提示:", True, (255, 200, 100))
        screen.blit(hint_title, (info_panel_x + 10, info_panel_y + 100))
        
        hint_lines = textwrap.wrap(self.current_level_info['hint'], width=40)
        for i, line in enumerate(hint_lines):
            line_surf = self.font_small.render(line, True, (180, 180, 150))
            screen.blit(line_surf, (info_panel_x + 10, info_panel_y + 125 + i * 18))
    
    def _render_output_panel(self, screen):
        output_x = 10
        output_y = 70
        output_w = 300
        output_h = 120
        
        pygame.draw.rect(screen, (15, 15, 35), (output_x, output_y, output_w, output_h))
        pygame.draw.rect(screen, (100, 50, 100), (output_x, output_y, output_w, output_h), 2)
        
        title = self.font_small.render("控制台输出:", True, (200, 100, 200))
        screen.blit(title, (output_x + 10, output_y + 5))
        
        line_y = output_y + 30
        for i, (line, is_error) in enumerate(self.output_text[-5:]):
            color = (255, 100, 100) if is_error else (150, 200, 150)
            line_surf = self.font_small.render(line[:50], True, color)
            screen.blit(line_surf, (output_x + 10, line_y))
            line_y += 20
    
    def _render_buttons(self, screen):
        pass
    
    def _render_game_over(self, screen):
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        text = self.font_large.render("系统崩溃 - 程序终止", True, (255, 50, 50))
        text_rect = text.get_rect(center=(self.screen_width // 2, self.screen_height // 2 - 50))
        screen.blit(text, text_rect)
        
        subtext = self.font_medium.render("按 R 键重试", True, (200, 200, 200))
        subtext_rect = subtext.get_rect(center=(self.screen_width // 2, self.screen_height // 2 + 20))
        screen.blit(subtext, subtext_rect)
    
    def _render_level_complete(self, screen):
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        text = self.font_large.render("编译成功 - 关卡完成!", True, (0, 255, 100))
        text_rect = text.get_rect(center=(self.screen_width // 2, self.screen_height // 2 - 50))
        screen.blit(text, text_rect)
        
        subtext = self.font_medium.render("按 ENTER 进入下一关", True, (200, 200, 200))
        subtext_rect = subtext.get_rect(center=(self.screen_width // 2, self.screen_height // 2 + 20))
        screen.blit(subtext, subtext_rect)
    
    def add_button(self, x: int, y: int, width: int, height: int, text: str, callback: Callable = None):
        btn_rect = pygame.Rect(x, y, width, height)
        self.buttons.append({
            'rect': btn_rect,
            'text': text,
            'callback': callback,
            'color': (50, 50, 80),
            'hover_color': (70, 70, 110),
            'text_color': (0, 200, 255)
        })
