import pygame
import sys
import colorsys

# --- 内部演算用の仮想解像度 (ゲームバランス維持用) ---
V_WIDTH, V_HEIGHT = 600, 400
FPS = 60
SCORE_TO_WIN = 10

# 初期設定データ
DEFAULT_COLORS = {
    "LEFT": (52, 152, 219),
    "RIGHT": (231, 76, 60),
    "BALL": (255, 255, 255),
    "BG": (50, 50, 100)
}

DEFAULT_KEYS = {
    "P1_UP": pygame.K_q,
    "P1_DOWN": pygame.K_w,
    "P2_UP": pygame.K_o,
    "P2_DOWN": pygame.K_p
}

def clean_color(color_tuple):
    """色データを(R, G, B)の整数タプルに安全に変換。エラーを絶対に出さないためのガード。"""
    try:
        r = int(max(0, min(255, color_tuple[0])))
        g = int(max(0, min(255, color_tuple[1])))
        b = int(max(0, min(255, color_tuple[2])))
        return (r, g, b)
    except:
        return (255, 255, 255)

# --- フォント管理クラス (メモリリークとSurfaceエラー防止) ---
class FontManager:
    def __init__(self):
        self.fonts = {}
    def get_font(self, size):
        # 同じサイズのフォントを二度作らないことでクラッシュを防止
        if size not in self.fonts:
            try:
                self.fonts[size] = pygame.font.SysFont("Arial", size, bold=True)
            except:
                self.fonts[size] = pygame.font.Font(None, size)
        return self.fonts[size]

# --- UIパーツクラス ---
class Button:
    def __init__(self, vx, vy, vw, vh, text, color):
        self.vx, self.vy, self.vw, self.vh = vx, vy, vw, vh
        self.text = text
        self.color = color
        self.rect = pygame.Rect(0, 0, 0, 0)

    def draw(self, screen, sw, sh, fm):
        # 仮想座標から実座標へ変換
        x = int((self.vx - self.vw//2) * sw)
        y = int(self.vy * sh)
        w = int(self.vw * sw)
        h = int(self.vh * sh)
        self.rect = pygame.Rect(x, y, w, h)
        
        c = clean_color(self.color)
        # 外枠を描画
        pygame.draw.rect(screen, (40, 40, 40), self.rect.inflate(int(4*sw), int(4*sh)), border_radius=int(7*sw))
        # ボタン本体を描画
        pygame.draw.rect(screen, c, self.rect, border_radius=int(5*sw))
        
        # フォントサイズを解像度に合わせる
        font = fm.get_font(max(10, int(15 * sh)))
        bg_lum = (0.299*c[0] + 0.587*c[1] + 0.114*c[2])
        txt_col = (255, 255, 255) if bg_lum < 128 else (0, 0, 0)
        txt_img = font.render(self.text, True, txt_col)
        screen.blit(txt_img, (self.rect.centerx - txt_img.get_width()//2, self.rect.centery - txt_img.get_height()//2))

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

class RGBSlider:
    def __init__(self, vx, vy, vw, label):
        self.vx, self.vy, self.vw = vx, vy, vw
        self.label = label
        self.val = 255
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.knob_rect = pygame.Rect(0, 0, 0, 0)
        self.dragging = False

    def set_val(self, val):
        self.val = max(0, min(255, val))

    def draw(self, screen, sw, sh, fm):
        x, y, w = int(self.vx * sw), int(self.vy * sh), int(self.vw * sw)
        h = int(10 * sh)
        self.rect = pygame.Rect(x, y, w, h)
        kx = self.rect.left + (self.val / 255) * self.rect.width
        self.knob_rect = pygame.Rect(kx - int(5*sw), y - int(5*sh), int(10*sw), int(20*sh))
        
        # スライダーの棒
        pygame.draw.rect(screen, (100, 100, 100), self.rect, border_radius=int(5*sw))
        # つまみ
        pygame.draw.rect(screen, (220, 220, 220), self.knob_rect, border_radius=int(3*sw))
        
        # ラベルと数値
        font = fm.get_font(max(10, int(14 * sh)))
        txt = font.render(f"{self.label}: {int(self.val)}", True, (255, 255, 255))
        screen.blit(txt, (self.rect.x - int(50*sw), self.rect.y))

    def update(self, real_mx):
        if self.dragging:
            rel_x = real_mx - self.rect.left
            self.val = max(0, min(255, (rel_x / max(1, self.rect.width)) * 255))

class ColorPicker:
    def __init__(self, vx, vy, vw, vh):
        self.vx, self.vy, self.vw, self.vh = vx, vy, vw, vh
        self.surface = None
        self.rect = pygame.Rect(0, 0, 0, 0)

    def draw(self, screen, sw, sh):
        x, y, w, h = int(self.vx*sw), int(self.vy*sh), int(self.vw*sw), int(self.vh*sh)
        self.rect = pygame.Rect(x, y, w, h)
        # 解像度が変わったときだけサーフェスを再生成
        if self.surface is None or self.surface.get_size() != (w, h):
            self.surface = pygame.Surface((w, h))
            for ix in range(w):
                for iy in range(h):
                    r, g, b = colorsys.hls_to_rgb(ix/w, 0.5, 1.0 - iy/h)
                    self.surface.set_at((ix, iy), (int(r*255), int(g*255), int(b*255)))
        pygame.draw.rect(screen, (255, 255, 255), self.rect.inflate(int(4*sw), int(4*sh)), 2)
        screen.blit(self.surface, (x, y))

    def get_color_at(self, pos):
        if self.rect.collidepoint(pos):
            rel_x, rel_y = pos[0] - self.rect.x, pos[1] - self.rect.y
            try:
                col = self.surface.get_at((rel_x, rel_y))
                return (int(col.r), int(col.g), int(col.b))
            except:
                return None
        return None

# --- メインゲームクラス ---
class PongGame:
    def __init__(self):
        pygame.init()
        # 解像度設定リスト
        self.res_list = [(854, 480), (1280, 720), (1920, 1080)]
        self.res_names = ["480p", "720p", "1080p"]
        self.res_idx = 1 # デフォルト 720p
        
        self.screen = pygame.display.set_mode(self.res_list[self.res_idx], pygame.RESIZABLE)
        pygame.display.set_caption("Ultimate Pong Pro - PRESENTATION FINAL")
        self.clock = pygame.time.Clock()
        self.fm = FontManager()

        # ゲーム設定変数の初期化
        self.game_mode = "2P"
        self.ai_difficulty = "HARD"
        self.difficulty = "HARD"
        self.max_speed = 10.0
        self.colors = {k: clean_color(v) for k, v in DEFAULT_COLORS.items()}
        self.key_map = DEFAULT_KEYS.copy()
        
        self.state = "START"
        self.ball_y_history = []
        self.mapping_action = None
        self.picking_target = None
        
        self.init_ui()
        self.reset_full_game()

    def init_ui(self):
        """全てのUIボタンを定義（仮想座標 600x400 基準）"""
        CX = V_WIDTH // 2
        
        # タイトル画面のボタン
        self.btn_start = Button(CX, 170, 180, 45, "START GAME", (46, 204, 113))
        self.btn_settings = Button(CX, 230, 180, 45, "SETTINGS", (200, 200, 200))
        
        # 設定画面のボタン
        self.btn_res = Button(CX, 35, 200, 30, f"RES: {self.res_names[self.res_idx]}", (150, 150, 255))
        self.btn_mode = Button(CX - 140, 70, 220, 30, f"MODE: {self.game_mode}", (255, 255, 255))
        self.btn_ai_diff = Button(CX - 140, 105, 220, 30, f"AI LEVEL: {self.ai_difficulty}", (255, 200, 100))
        self.btn_diff = Button(CX - 140, 140, 220, 30, f"BALL SPEED: {self.difficulty}", (255, 255, 255))
        
        self.btn_k_p1u = Button(CX + 140, 70, 220, 30, f"P1 UP: {pygame.key.name(self.key_map['P1_UP'])}", (100, 200, 255))
        self.btn_k_p1d = Button(CX + 140, 105, 220, 30, f"P1 DOWN: {pygame.key.name(self.key_map['P1_DOWN'])}", (100, 200, 255))
        self.btn_k_p2u = Button(CX + 140, 140, 220, 30, f"P2 UP: {pygame.key.name(self.key_map['P2_UP'])}", (255, 100, 100))
        self.btn_k_p2d = Button(CX + 140, 175, 220, 30, f"P2 DOWN: {pygame.key.name(self.key_map['P2_DOWN'])}", (255, 100, 100))

        self.btn_c_left = Button(CX - 140, 175, 220, 28, "LEFT PADDLE COLOR", (200, 200, 200))
        self.btn_c_right = Button(CX - 140, 210, 220, 28, "RIGHT PADDLE COLOR", (200, 200, 200))
        self.btn_c_ball = Button(CX + 140, 210, 220, 28, "BALL COLOR", (200, 200, 200))
        self.btn_c_bg = Button(CX, 245, 220, 28, "BACKGROUND COLOR", (200, 200, 200))
        
        self.btn_back = Button(CX, 295, 100, 35, "BACK", (231, 76, 60))
        self.btn_reset = Button(CX, 340, 220, 30, "RESET ALL", (100, 100, 100))

        # カラーピッカーとスライダー
        self.picker = ColorPicker(50, 60, 250, 150)
        self.sliders = [
            RGBSlider(380, 80, 180, "R"),
            RGBSlider(380, 120, 180, "G"),
            RGBSlider(380, 160, 180, "B")
        ]
        self.btn_confirm = Button(CX, 330, 120, 40, "OK", (46, 204, 113))

    def reset_full_game(self):
        """ゲーム全体（スコア含む）をリセット"""
        self.score_l, self.score_r = 0, 0
        self.rect_l_y, self.rect_r_y = 140, 140
        self.vel_l, self.vel_r = 0, 0
        self.accel, self.friction = 9.6, 0.7
        self.reset_ball()

    def reset_ball(self):
        """ボールの位置と速度をリセット"""
        self.ball_pos = [300.0, 200.0]
        self.ball_radius = 10
        self.dx = 5.0 * (1 if getattr(self, 'dx', 5) < 0 else -1)
        self.dy, self.last_x = 0.0, 300.0
        self.ball_trails, self.paddle_trails, self.ball_y_history = [], [], []

    def handle_input(self):
        mx, my = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            
            # --- キー割り当てモード中 ---
            if self.state == "MAPPING":
                if event.type == pygame.KEYDOWN:
                    self.key_map[self.mapping_action] = event.key
                    self.init_ui()
                    self.state = "SETTINGS"
                continue

            # --- スペースキーによる画面遷移 ---
            if event.type == pygame.KEYDOWN:
                if self.state == "START" and event.key == pygame.K_SPACE:
                    self.state = "PLAYING"
                elif self.state == "GAMEOVER" and event.key == pygame.K_SPACE:
                    self.reset_full_game()
                    self.state = "START"

            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.state == "START":
                    if self.btn_start.is_clicked((mx, my)): self.state = "PLAYING"
                    if self.btn_settings.is_clicked((mx, my)): self.state = "SETTINGS"
                elif self.state == "SETTINGS":
                    if self.btn_back.is_clicked((mx, my)): self.state = "START"
                    if self.btn_res.is_clicked((mx, my)):
                        self.res_idx = (self.res_idx + 1) % 3
                        self.screen = pygame.display.set_mode(self.res_list[self.res_idx], pygame.RESIZABLE)
                        self.init_ui()
                    if self.btn_reset.is_clicked((mx, my)):
                        self.colors = {k: clean_color(v) for k, v in DEFAULT_COLORS.items()}
                        self.key_map = DEFAULT_KEYS.copy()
                        self.init_ui()
                    if self.btn_mode.is_clicked((mx, my)):
                        self.game_mode = "1P" if self.game_mode == "2P" else "2P"
                        self.init_ui()
                    if self.btn_ai_diff.is_clicked((mx, my)):
                        lvls = ["VISITOR", "EASY", "HARD", "PRO"]
                        self.ai_difficulty = lvls[(lvls.index(self.ai_difficulty) + 1) % 4]
                        self.init_ui()
                    if self.btn_diff.is_clicked((mx, my)):
                        m = {"VISITOR": (3.0, "EASY"), "EASY": (5.0, "HARD"), "HARD": (10.0, "VISITOR")}
                        self.max_speed, self.difficulty = m[self.difficulty]
                        self.init_ui()
                    
                    key_btns = {"P1_UP": self.btn_k_p1u, "P1_DOWN": self.btn_k_p1d, "P2_UP": self.btn_k_p2u, "P2_DOWN": self.btn_k_p2d}
                    for action, btn in key_btns.items():
                        if btn.is_clicked((mx, my)):
                            self.mapping_action = action
                            self.state = "MAPPING"
                    
                    for t in ["LEFT", "RIGHT", "BALL", "BG"]:
                        if getattr(self, f"btn_c_{t.lower()}").is_clicked((mx, my)):
                            self.picking_target, self.state = t, "PICKING"
                            curr = self.colors[t]
                            for i, s in enumerate(self.sliders): s.set_val(curr[i])

                elif self.state == "PICKING":
                    col = self.picker.get_color_at((mx, my))
                    if col:
                        self.colors[self.picking_target] = col
                        for i, s in enumerate(self.sliders): s.set_val(col[i])
                    for s in self.sliders:
                        if s.knob_rect.inflate(20, 20).collidepoint((mx, my)):
                            s.dragging = True
                    if self.btn_confirm.is_clicked((mx, my)):
                        self.state = "SETTINGS"

            if event.type == pygame.MOUSEBUTTONUP:
                for s in self.sliders: s.dragging = False

        if self.state == "PICKING":
            for s in self.sliders: s.update(mx)
            self.colors[self.picking_target] = clean_color((self.sliders[0].val, self.sliders[1].val, self.sliders[2].val))

    def update_ai(self):
        """AIの思考ロジック。各レベルの弱点と特性を実装。"""
        if self.state != "PLAYING" or self.game_mode != "1P": return
        self.ball_y_history.append(self.ball_pos[1])
        
        if self.ai_difficulty == "PRO":
            delay = 3 # 0.05秒
            ty = self.ball_y_history.pop(0) if len(self.ball_y_history) > delay else self.ball_y_history[0]
            self.rect_r_y += (ty - (self.rect_r_y + 60)) * 0.95
        elif self.ai_difficulty == "HARD":
            ty = self.ball_pos[1]
            if abs((self.rect_r_y + 60) - ty) > 10:
                if (self.rect_r_y + 60) < ty: self.vel_r += self.accel * 0.8
                else: self.vel_r -= self.accel * 0.8
        elif self.ai_difficulty == "EASY":
            if self.ball_pos[0] > V_WIDTH // 2:
                if (self.rect_r_y + 60) < self.ball_pos[1]: self.vel_r += self.accel * 0.4
                else: self.vel_r -= self.accel * 0.4
        elif self.ai_difficulty == "VISITOR":
            if self.ball_pos[0] > V_WIDTH * 0.7:
                if (self.rect_r_y + 60) < self.ball_pos[1]: self.vel_r += self.accel * 0.2
                else: self.vel_r -= self.accel * 0.2
        
        if len(self.ball_y_history) > 10: self.ball_y_history.pop(0)

    def update(self):
        """物理演算。仮想座標 (600x400) 内ですべて計算する。"""
        if self.state != "PLAYING": return
        self.update_ai()
        
        # キー入力判定
        ks = pygame.key.get_pressed()
        if ks[self.key_map["P1_UP"]]: self.vel_l -= self.accel
        if ks[self.key_map["P1_DOWN"]]: self.vel_l += self.accel
        if self.game_mode == "2P":
            if ks[self.key_map["P2_UP"]]: self.vel_r -= self.accel
            if ks[self.key_map["P2_DOWN"]]: self.vel_r += self.accel
        
        self.vel_l *= self.friction
        self.vel_r *= self.friction
        self.rect_l_y = max(0, min(V_HEIGHT - 120, self.rect_l_y + self.vel_l))
        self.rect_r_y = max(0, min(V_HEIGHT - 120, self.rect_r_y + self.vel_r))

        # ボールの加速
        if (self.last_x < 300 <= self.ball_pos[0]) or (self.last_x > 300 >= self.ball_pos[0]):
            self.dx *= 1.25
            self.dy *= 1.25
        self.last_x = self.ball_pos[0]
        
        # PRO AI 速度リミッター解除 (9点時に13.0)
        lim = 13.0 if (self.game_mode == "1P" and self.ai_difficulty == "PRO" and self.score_r == 9) else self.max_speed
        self.dx = max(-lim, min(lim, self.dx))
        self.dy = max(-lim, min(lim, self.dy))
        self.ball_pos[0] += self.dx
        self.ball_pos[1] += self.dy

        # 残像データの追加
        self.ball_trails.append([self.ball_pos[0], self.ball_pos[1], 150])
        self.paddle_trails.append([self.rect_l_y, self.colors["LEFT"], 80, True])
        self.paddle_trails.append([self.rect_r_y, self.colors["RIGHT"], 80, False])

        # 壁衝突
        if self.ball_pos[1] <= 10 or self.ball_pos[1] >= V_HEIGHT - 10: self.dy *= -1
        
        # パドル衝突判定 (マッチポイント時はパドルサイズ 96)
        ph = 96 if (self.score_l == 9 or self.score_r == 9) else 120
        if self.ball_pos[0]-10 <= 25 and self.rect_l_y <= self.ball_pos[1] <= self.rect_l_y + ph and self.dx < 0:
            self.dx *= -1
            self.dy = (self.ball_pos[1] - (self.rect_l_y + ph//2)) * 0.3
        if self.ball_pos[0]+10 >= 575 and self.rect_r_y <= self.ball_pos[1] <= self.rect_r_y + ph and self.dx > 0:
            self.dx *= -1
            self.dy = (self.ball_pos[1] - (self.rect_r_y + ph//2)) * 0.3

        # スコアとゲームオーバー判定
        if self.ball_pos[0] < 0:
            self.score_r += 1
            self.reset_ball()
        elif self.ball_pos[0] > V_WIDTH:
            self.score_l += 1
            self.reset_ball()
            
        if self.score_l >= SCORE_TO_WIN or self.score_r >= SCORE_TO_WIN:
            self.state = "GAMEOVER"
        
        # --- UnboundLocalError 対策を施した残像削除ループ ---
        for i in range(len(self.ball_trails)-1, -1, -1):
            self.ball_trails[i][2] -= 60
            if self.ball_trails[i][2] <= 0:
                self.ball_trails.pop(i)
        for i in range(len(self.paddle_trails)-1, -1, -1):
            self.paddle_trails[i][2] -= 40
            if self.paddle_trails[i][2] <= 0:
                self.paddle_trails.pop(i)

    def draw(self):
        """レンダリング。仮想座標を実解像度比率(sw, sh)で変換してクッキリ描画。"""
        rw, rh = self.screen.get_size()
        sw, sh = rw / V_WIDTH, rh / V_HEIGHT
        bg = clean_color(self.colors["BG"])
        self.screen.fill((int(bg[0]*0.2), int(bg[1]*0.2), int(bg[2]*0.2)))

        if self.state == "START":
            self.draw_text("SUPER PONG PRO", 60, (255, 255, 255), 70, sh)
            self.btn_start.draw(self.screen, sw, sh, self.fm)
            self.btn_settings.draw(self.screen, sw, sh, self.fm)
            self.draw_text(f"MODE: {self.game_mode} | AI: {self.ai_difficulty}", 15, (200, 200, 200), 320, sh)
            
        elif self.state == "SETTINGS":
            self.draw_text("SETTINGS", 25, (255, 255, 255), 5, sh)
            btns = [
                self.btn_res, self.btn_mode, self.btn_ai_diff, self.btn_diff,
                self.btn_k_p1u, self.btn_k_p1d, self.btn_k_p2u, self.btn_k_p2d,
                self.btn_c_left, self.btn_c_right, self.btn_c_ball, self.btn_c_bg,
                self.btn_back, self.btn_reset
            ]
            for b in btns: b.draw(self.screen, sw, sh, self.fm)
            
        elif self.state == "PICKING":
            self.picker.draw(self.screen, sw, sh)
            for s in self.sliders: s.draw(self.screen, sw, sh, self.fm)
            # 現在の色のプレビュー
            pc = clean_color(self.colors[self.picking_target])
            pygame.draw.rect(self.screen, pc, (int(380*sw), int(210*sh), int(180*sw), int(60*sh)), border_radius=int(10*sw))
            self.btn_confirm.draw(self.screen, sw, sh, self.fm)
            
        elif self.state in ["PLAYING", "GAMEOVER"]:
            ph = 96 if (self.score_l == 9 or self.score_r == 9) else 120
            # 残像の描画 (ValueError 対策で int キャストを徹底)
            for ry, col, a, is_l in self.paddle_trails:
                x = 10*sw if is_l else 575*sw
                s = pygame.Surface((int(15*sw), int(ph*sh)), pygame.SRCALPHA)
                r, g, b = int(col[0]), int(col[1]), int(col[2])
                pygame.draw.rect(s, (r, g, b, int(max(0, a))), (0, 0, int(15*sw), int(ph*sh)))
                self.screen.blit(s, (int(x), int(ry*sh)))
            for tx, ty, a in self.ball_trails:
                s = pygame.Surface((int(20*sw), int(20*sh)), pygame.SRCALPHA)
                bc = clean_color(self.colors["BALL"])
                pygame.draw.circle(s, (int(bc[0]), int(bc[1]), int(bc[2]), int(max(0, a))), (int(10*sw), int(10*sh)), int(10*sw))
                self.screen.blit(s, (int((tx-10)*sw), int((ty-10)*sh)))
            
            # 実体の描画
            pygame.draw.rect(self.screen, self.colors["LEFT"], (int(10*sw), int(self.rect_l_y*sh), int(15*sw), int(ph*sh)))
            pygame.draw.rect(self.screen, self.colors["RIGHT"], (int(575*sw), int(self.rect_r_y*sh), int(15*sw), int(ph*sh)))
            if self.state == "PLAYING":
                pygame.draw.circle(self.screen, self.colors["BALL"], (int(self.ball_pos[0]*sw), int(self.ball_pos[1]*sh)), int(10*sh))
            
            # スコアとマッチポイント表示
            self.draw_text(f"{self.score_l} : {self.score_r}", 30, (255, 255, 255), 20, sh)
            if self.score_l == 9: self.draw_text("MATCH POINT", 15, self.colors["LEFT"], 45, sh, 0.25)
            if self.score_r == 9:
                txt = "LIMITER RELEASED!" if (self.game_mode == "1P" and self.ai_difficulty == "PRO") else "MATCH POINT"
                self.draw_text(txt, 15, self.colors["RIGHT"], 45, sh, 0.75)
        
        if self.state == "GAMEOVER":
            winner = "LEFT WINS!" if self.score_l >= SCORE_TO_WIN else "RIGHT WINS!"
            self.draw_text(winner, 60, (255, 255, 255), 150, sh)
            self.draw_text("PRESS SPACE TO RETURN TO TITLE", 20, (255, 255, 255), 230, sh)
            
        if self.state == "MAPPING":
            ov = pygame.Surface(self.screen.get_size()); ov.set_alpha(200); self.screen.blit(ov, (0, 0))
            self.draw_text("PRESS ANY KEY FOR:", 25, (255, 255, 255), 150, sh)
            self.draw_text(self.mapping_action.replace("_", " "), 40, (255, 255, 100), 190, sh)
        
        pygame.display.flip()

    def draw_text(self, text, v_size, color, vy, sh, xr=0.5):
        """解像度に合わせてテキストを描画"""
        font = self.fm.get_font(int(v_size * sh))
        img = font.render(text, True, color)
        self.screen.blit(img, (int(self.screen.get_width()*xr) - img.get_width()//2, int(vy*sh)))

    def run(self):
        """メインループ"""
        while True:
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)

if __name__ == "__main__":
    PongGame().run()