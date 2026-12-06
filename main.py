# -*- coding: utf-8 -*-
import time
import random
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.graphics import Color, Rectangle, Line, Ellipse
from kivy.core.window import Window
from kivy.clock import Clock

BOARD_SIZE = 15
EMPTY, BLACK, WHITE = 0, 1, 2

# ==================== AI 核心逻辑 ====================
FIVE = 1000000
OPEN_FOUR = 100000
FOUR = 10000
OPEN_THREE = 5000
THREE = 500
OPEN_TWO = 100
TWO = 10

def check_win_grid(grid, r, c, p):
    for dr, dc in ((1,0), (0,1), (1,1), (1,-1)):
        cnt = 1
        for s in (1, -1):
            nr, nc = r + s*dr, c + s*dc
            while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and grid[nr][nc] == p:
                cnt += 1
                nr += s*dr
                nc += s*dc
        if cnt >= 5: return True
    return False

def get_line_info(grid, r, c, dr, dc, p):
    cnt = 1
    nr, nc = r + dr, c + dc
    while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and grid[nr][nc] == p:
        cnt += 1; nr += dr; nc += dc
    o1 = 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and grid[nr][nc] == EMPTY
    nr, nc = r - dr, c - dc
    while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and grid[nr][nc] == p:
        cnt += 1; nr -= dr; nc -= dc
    o2 = 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and grid[nr][nc] == EMPTY
    return cnt, int(o1) + int(o2)

def point_score(grid, r, c, p):
    total = 0
    for dr, dc in ((1,0), (0,1), (1,1), (1,-1)):
        cnt, opens = get_line_info(grid, r, c, dr, dc, p)
        if cnt >= 5: total += FIVE
        elif cnt == 4:
            total += OPEN_FOUR if opens == 2 else (FOUR if opens == 1 else 0)
        elif cnt == 3:
            total += OPEN_THREE if opens == 2 else (THREE if opens == 1 else 0)
        elif cnt == 2:
            total += OPEN_TWO if opens == 2 else (TWO if opens == 1 else 0)
    return total

def get_best_move(grid, ai_player):
    opp = 3 - ai_player
    candidates = []
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if grid[r][c] == EMPTY:
                # 只考虑已有棋子周围 2 格内的空位，极大加快速度
                has_near = False
                for dr in range(-2, 3):
                    for dc in range(-2, 3):
                        nr, nc = r+dr, c+dc
                        if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and grid[nr][nc] != EMPTY:
                            has_near = True; break
                    if has_near: break
                if has_near or not any(EMPTY in row for row in grid):
                    candidates.append((r, c))
    
    if not candidates:
        return (7, 7)

    # 1. 自己能赢直接赢
    for r, c in candidates:
        grid[r][c] = ai_player
        if check_win_grid(grid, r, c, ai_player):
            grid[r][c] = EMPTY
            return (r, c)
        grid[r][c] = EMPTY

    # 2. 堵对方
    for r, c in candidates:
        grid[r][c] = opp
        if check_win_grid(grid, r, c, opp):
            grid[r][c] = EMPTY
            return (r, c)
        grid[r][c] = EMPTY

    # 3. 评分选最优
    best_score = -1
    best_move = candidates[0]
    for r, c in candidates:
        score = point_score(grid, r, c, ai_player) * 2 + point_score(grid, r, c, opp)
        if score > best_score:
            best_score = score
            best_move = (r, c)
    return best_move

# ==================== 界面 ====================
class GomokuBoard(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.grid = [[EMPTY]*BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.human_color = BLACK # 默认玩家执黑
        self.turn = BLACK
        self.game_over = False
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *args):
        self.canvas.clear()
        cell = min(self.width, self.height) / BOARD_SIZE
        ox = self.x + (self.width - cell * BOARD_SIZE) / 2
        oy = self.y + (self.height - cell * BOARD_SIZE) / 2

        with self.canvas:
            Color(0.86, 0.72, 0.53)
            Rectangle(pos=(ox, oy), size=(cell * BOARD_SIZE, cell * BOARD_SIZE))
            Color(0.2, 0.15, 0.1)
            for i in range(BOARD_SIZE):
                Line(points=[ox + i*cell, oy, ox + i*cell, oy + cell*BOARD_SIZE], width=1)
                Line(points=[ox, oy + i*cell, ox + cell*BOARD_SIZE, oy + i*cell], width=1)
            for r in range(BOARD_SIZE):
                for c in range(BOARD_SIZE):
                    if self.grid[r][c] != EMPTY:
                        cx, cy = ox + c*cell + cell/2, oy + (BOARD_SIZE-1-r)*cell + cell/2
                        Color(0,0,0) if self.grid[r][c]==BLACK else Color(1,1,1)
                        Ellipse(pos=(cx-cell*0.4, cy-cell*0.4), size=(cell*0.8, cell*0.8))

    def on_touch_down(self, touch):
        # 当玩家颜色不等于当前回合，或者游戏结束，或者没点中棋盘时，不响应
        if self.game_over or not self.collide_point(*touch.pos) or self.turn != self.human_color:
            return False
        
        cell = min(self.width, self.height) / BOARD_SIZE
        ox = self.x + (self.width - cell * BOARD_SIZE) / 2
        oy = self.y + (self.height - cell * BOARD_SIZE) / 2
        col = int((touch.x - ox) / cell)
        row = BOARD_SIZE - 1 - int((touch.y - oy) / cell)

        if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE and self.grid[row][col] == EMPTY:
            self.grid[row][col] = self.human_color
            self.redraw()
            
            if check_win_grid(self.grid, row, col, self.human_color):
                self.show_popup("You win!")
                return True
                
            self.turn = 3 - self.human_color
            App.get_running_app().update_status("AI thinking...")
            Clock.schedule_once(self.ai_play, 0.05)
            return True

    def ai_play(self, dt):
        if self.game_over: return
        ai_color = 3 - self.human_color
        r, c = get_best_move(self.grid, ai_color)
        self.grid[r][c] = ai_color
        self.redraw()

        if check_win_grid(self.grid, r, c, ai_color):
            self.show_popup("AI wins!")
            return

        self.turn = self.human_color
        App.get_running_app().update_status("Your turn")

    def show_popup(self, text):
        self.game_over = True
        App.get_running_app().update_status(text)
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        content.add_widget(Label(text=text, font_size='24sp', color=(1,0,0,1)))
        btn = Button(text="Again", size_hint_y=0.5)
        content.add_widget(btn)
        popup = Popup(title='Game over', content=content, size_hint=(0.8, 0.4), auto_dismiss=False)
        
        def restart(*args):
            popup.dismiss()
            # 重开时默认回到玩家执黑
            self.reset_game(BLACK)
            
        btn.bind(on_press=restart)
        popup.open()

    def reset_game(self, human_color=BLACK):
        self.grid = [[EMPTY]*BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.human_color = human_color
        self.turn = BLACK
        self.game_over = False
        self.redraw()

        if self.human_color == BLACK:
            App.get_running_app().update_status("You play Black first")
        else:
            App.get_running_app().update_status("You play White. AI thinking...")
            # 玩家执白时，AI（黑棋）先走天元
            Clock.schedule_once(self.ai_play, 0.2)

class GomokuApp(App):
    def build(self):
        Window.clearcolor = (0.9, 0.9, 0.9, 1)
        root = BoxLayout(orientation='vertical', padding=8, spacing=8)
        
        self.status = Label(text="You play Black first", size_hint_y=0.08, font_size='18sp', color=(0.2, 0.2, 0.2, 1))
        root.add_widget(self.status)
        
        self.board = GomokuBoard(size_hint_y=0.84)
        root.add_widget(self.board)

        # 底部按钮布局
        btn_layout = BoxLayout(size_hint_y=0.08, spacing=10)
        
        btn_black = Button(text="Play Black")
        btn_black.bind(on_press=lambda x: self.board.reset_game(BLACK))
        btn_layout.add_widget(btn_black)

        btn_white = Button(text="Play White")
        btn_white.bind(on_press=lambda x: self.board.reset_game(WHITE))
        btn_layout.add_widget(btn_white)

        root.add_widget(btn_layout)
        
        # 启动时默认执黑
        Clock.schedule_once(lambda dt: self.board.reset_game(BLACK), 0.1)

        return root

    def update_status(self, text):
        self.status.text = text

if __name__ == '__main__':
    GomokuApp().run()