"""
Flappy Bird - viet bang Python + pygame (co Cai dat: am thanh + do sang)
Cai dat:  pip install pygame
Chay:     python flappy_bird.py

Dieu khien:
  SPACE / Mui ten len / Click chuot : vo canh (nhay len)
  R                                 : choi lai khi thua
  S hoac click bieu tuong banh rang : mo Cai dat (o man hinh bat dau / Game Over)
  ESC                               : thoat (hoac quay lai tu Cai dat)

Trong Cai dat:
  Mui ten LEN/XUONG : chon muc
  Mui ten TRAI/PHAI : chinh gia tri / bat tat
  Hoac dung chuot: click, keo thanh truot
Cai dat duoc luu vao file flappy_settings.json
"""

import json
import math
import os
import random
import sys
from array import array

import pygame

# ----------------------------- Cấu hình -----------------------------
WIDTH, HEIGHT = 400, 600
FPS = 60
GROUND_H = 80

GRAVITY = 0.45
FLAP_STRENGTH = -7.5
MAX_FALL_SPEED = 10

PIPE_WIDTH = 70
PIPE_GAP = 150
PIPE_SPEED = 3
PIPE_SPAWN_MS = 1500

BIRD_X = 90
BIRD_RADIUS = 16

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "flappy_settings.json")

# Màu sắc
SKY = (112, 197, 206)
GREEN = (94, 178, 50)
DARK_GREEN = (60, 130, 30)
GROUND_COLOR = (222, 216, 149)
GROUND_TOP = (120, 190, 60)
YELLOW = (247, 220, 60)
ORANGE = (240, 140, 40)
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
RED = (220, 60, 50)
GRAY = (150, 150, 150)


# ----------------------------- Cài đặt -----------------------------
class Settings:
    def __init__(self):
        self.sound_on = True
        self.volume = 0.7        # 0.0 -> 1.0
        self.brightness = 1.0    # 0.5 (toi) -> 1.5 (sang)
        self.load()

    def load(self):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.sound_on = bool(data.get("sound_on", self.sound_on))
            self.volume = min(1.0, max(0.0, float(data.get("volume", self.volume))))
            self.brightness = min(1.5, max(0.5, float(data.get("brightness", self.brightness))))
        except (OSError, ValueError, TypeError):
            pass

    def save(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({"sound_on": self.sound_on,
                           "volume": round(self.volume, 2),
                           "brightness": round(self.brightness, 2)}, f)
        except OSError:
            pass


# ----------------------------- Âm thanh -----------------------------
def synth(f0, f1, dur, wave="sine", vol=0.5, rate=44100):
    """Tao mot doan am thanh (tan so tu f0 -> f1) khong can file ngoai."""
    n = int(rate * dur)
    buf = array("h")
    phase = 0.0
    attack = max(1, int(rate * 0.004))
    for i in range(n):
        t = i / n
        f = f0 + (f1 - f0) * t
        phase += 2 * math.pi * f / rate
        if wave == "square":
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave == "noise":
            s = random.uniform(-1, 1)
        else:
            s = math.sin(phase)
        env = (1 - t) ** 1.5 * min(1.0, i / attack)
        buf.append(int(s * env * vol * 32767))
    return buf


class SoundManager:
    def __init__(self, settings):
        self.settings = settings
        self.sounds = {}
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=1,
                              buffer=512, allowedchanges=0)
            self._build()
        except pygame.error:
            self.sounds = {}   # may khong co thiet bi am thanh -> choi khong tieng

    def _make(self, buf):
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build(self):
        # Vo canh: tieng "tit" di len
        self.sounds["flap"] = self._make(synth(350, 750, 0.10, "square", 0.25))
        # Ghi diem: hai not cao
        self.sounds["score"] = self._make(
            synth(880, 880, 0.07, "sine", 0.45) + synth(1320, 1320, 0.14, "sine", 0.45))
        # Va cham: tieng "bup" + nhieu
        hit = synth(200, 60, 0.18, "square", 0.45)
        noise = synth(0, 0, 0.18, "noise", 0.35)
        self.sounds["hit"] = self._make(
            array("h", [max(-32767, min(32767, a + b)) for a, b in zip(hit, noise)]))
        # Click giao dien
        self.sounds["click"] = self._make(synth(600, 500, 0.05, "sine", 0.35))

    def play(self, name):
        if not self.settings.sound_on or name not in self.sounds:
            return
        snd = self.sounds[name]
        snd.set_volume(self.settings.volume)
        snd.play()


# ----------------------------- Lớp Chim -----------------------------
class Bird:
    def __init__(self):
        self.reset()

    def reset(self):
        self.x = BIRD_X
        self.y = HEIGHT // 2 - 40
        self.vel = 0.0

    def flap(self):
        self.vel = FLAP_STRENGTH

    def update(self):
        self.vel = min(self.vel + GRAVITY, MAX_FALL_SPEED)
        self.y += self.vel

    def rect(self):
        # Hộp va chạm hơi nhỏ hơn hình vẽ để chơi "dễ thở" hơn
        r = BIRD_RADIUS - 3
        return pygame.Rect(self.x - r, self.y - r, r * 2, r * 2)

    def draw(self, surf, t):
        # Góc nghiêng theo vận tốc
        angle = max(-25, min(70, -self.vel * 4))
        size = BIRD_RADIUS * 3
        bird_surf = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2

        # Thân
        pygame.draw.circle(bird_surf, YELLOW, (c, c), BIRD_RADIUS)
        pygame.draw.circle(bird_surf, BLACK, (c, c), BIRD_RADIUS, 2)
        # Cánh (vỗ lên xuống)
        wing_off = 3 if (t // 100) % 2 == 0 else -3
        pygame.draw.ellipse(bird_surf, WHITE, (c - 12, c - 2 + wing_off, 14, 9))
        pygame.draw.ellipse(bird_surf, BLACK, (c - 12, c - 2 + wing_off, 14, 9), 1)
        # Mắt
        pygame.draw.circle(bird_surf, WHITE, (c + 7, c - 5), 5)
        pygame.draw.circle(bird_surf, BLACK, (c + 9, c - 5), 2)
        # Mỏ
        pygame.draw.polygon(
            bird_surf, ORANGE,
            [(c + 12, c), (c + 22, c + 3), (c + 12, c + 7)],
        )

        rotated = pygame.transform.rotate(bird_surf, angle)
        surf.blit(rotated, rotated.get_rect(center=(self.x, self.y)))


# ----------------------------- Lớp Ống -----------------------------
class Pipe:
    def __init__(self, x):
        self.x = x
        margin = 70
        self.gap_y = random.randint(margin + PIPE_GAP // 2,
                                    HEIGHT - GROUND_H - margin - PIPE_GAP // 2)
        self.passed = False

    def update(self):
        self.x -= PIPE_SPEED

    def off_screen(self):
        return self.x + PIPE_WIDTH < 0

    def rects(self):
        top = pygame.Rect(self.x, 0, PIPE_WIDTH, self.gap_y - PIPE_GAP // 2)
        bottom_y = self.gap_y + PIPE_GAP // 2
        bottom = pygame.Rect(self.x, bottom_y, PIPE_WIDTH,
                             HEIGHT - GROUND_H - bottom_y)
        return top, bottom

    def draw(self, surf):
        top, bottom = self.rects()
        for r, is_top in ((top, True), (bottom, False)):
            pygame.draw.rect(surf, GREEN, r)
            pygame.draw.rect(surf, DARK_GREEN, r, 3)
            # Phần miệng ống
            cap_h = 24
            cap_y = r.bottom - cap_h if is_top else r.top
            cap = pygame.Rect(r.x - 4, cap_y, PIPE_WIDTH + 8, cap_h)
            pygame.draw.rect(surf, GREEN, cap)
            pygame.draw.rect(surf, DARK_GREEN, cap, 3)


# ----------------------------- Vẽ nền -----------------------------
def draw_background(surf, clouds):
    surf.fill(SKY)
    for cx, cy, s in clouds:
        pygame.draw.ellipse(surf, WHITE, (cx, cy, 70 * s, 30 * s))
        pygame.draw.ellipse(surf, WHITE, (cx + 15 * s, cy - 12 * s, 40 * s, 30 * s))


def draw_ground(surf, offset):
    y = HEIGHT - GROUND_H
    pygame.draw.rect(surf, GROUND_COLOR, (0, y, WIDTH, GROUND_H))
    pygame.draw.rect(surf, GROUND_TOP, (0, y, WIDTH, 14))
    pygame.draw.line(surf, DARK_GREEN, (0, y), (WIDTH, y), 3)
    # Sọc di chuyển cho cảm giác chim đang bay
    for x in range(-40, WIDTH + 40, 40):
        sx = x - offset % 40
        pygame.draw.line(surf, (200, 190, 120), (sx, y + 16), (sx + 20, y + 14 + 14), 4)


def draw_text(surf, text, font, color, center, shadow=True):
    if shadow:
        s = font.render(text, True, BLACK)
        surf.blit(s, s.get_rect(center=(center[0] + 2, center[1] + 2)))
    img = font.render(text, True, color)
    surf.blit(img, img.get_rect(center=center))


def apply_brightness(surf, overlay, brightness):
    """Lam toi (<1.0) bang lop den mo, lam sang (>1.0) bang lop trang mo."""
    if abs(brightness - 1.0) < 0.01:
        return
    if brightness < 1.0:
        alpha = int((1.0 - brightness) / 0.5 * 170)
        overlay.fill((0, 0, 0, alpha))
    else:
        alpha = int((brightness - 1.0) / 0.5 * 130)
        overlay.fill((255, 255, 255, alpha))
    surf.blit(overlay, (0, 0))


# ----------------------------- Màn hình Cài đặt -----------------------------
GEAR_RECT = pygame.Rect(WIDTH - 48, 10, 38, 38)

PANEL = pygame.Rect(0, 0, 340, 400)
PANEL.center = (WIDTH // 2, 290)
TOGGLE_RECT = pygame.Rect(PANEL.x + 30, PANEL.y + 75, 280, 46)
VOLUME_ROW = pygame.Rect(PANEL.x + 30, PANEL.y + 145, 280, 62)
BRIGHT_ROW = pygame.Rect(PANEL.x + 30, PANEL.y + 225, 280, 62)
BACK_RECT = pygame.Rect(PANEL.x + 80, PANEL.y + 320, 180, 48)
SETTING_ITEMS = [TOGGLE_RECT, VOLUME_ROW, BRIGHT_ROW, BACK_RECT]


def draw_gear(surf, rect, hover=False):
    pygame.draw.rect(surf, (255, 255, 255, 0), rect)
    cx, cy = rect.center
    color = WHITE if not hover else YELLOW
    pygame.draw.rect(surf, (0, 0, 0), rect.inflate(4, 4), border_radius=8)
    pygame.draw.rect(surf, (70, 90, 110), rect, border_radius=8)
    for i in range(8):
        a = math.radians(i * 45)
        x1 = cx + math.cos(a) * 9
        y1 = cy + math.sin(a) * 9
        x2 = cx + math.cos(a) * 14
        y2 = cy + math.sin(a) * 14
        pygame.draw.line(surf, color, (x1, y1), (x2, y2), 4)
    pygame.draw.circle(surf, color, (cx, cy), 10)
    pygame.draw.circle(surf, (70, 90, 110), (cx, cy), 4)


def slider_track(row):
    return pygame.Rect(row.x, row.y + 38, row.w, 10)


def draw_slider(surf, font, label, row, value01, value_text, selected):
    if selected:
        pygame.draw.rect(surf, YELLOW, row.inflate(14, 8), 2, border_radius=8)
    draw_text(surf, label, font, BLACK, (row.x + 2, row.y + 10), shadow=False)
    # can trai cho label
    txt = font.render(value_text, True, BLACK)
    surf.blit(txt, txt.get_rect(midright=(row.right, row.y + 10)))
    track = slider_track(row)
    pygame.draw.rect(surf, GRAY, track, border_radius=5)
    fill = track.copy()
    fill.width = int(track.w * value01)
    pygame.draw.rect(surf, GREEN, fill, border_radius=5)
    pygame.draw.rect(surf, BLACK, track, 2, border_radius=5)
    knob_x = track.x + int(track.w * value01)
    pygame.draw.circle(surf, WHITE, (knob_x, track.centery), 11)
    pygame.draw.circle(surf, BLACK, (knob_x, track.centery), 11, 2)


def draw_settings(surf, settings, fonts, selected):
    font_big, font_mid, font_small = fonts
    # Lam toi nen phia sau
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((0, 0, 0, 90))
    surf.blit(shade, (0, 0))

    pygame.draw.rect(surf, GROUND_COLOR, PANEL, border_radius=14)
    pygame.draw.rect(surf, BLACK, PANEL, 3, border_radius=14)
    draw_text(surf, "CAI DAT", font_mid, BLACK, (PANEL.centerx, PANEL.y + 35), shadow=False)

    # Bat/tat am thanh
    if selected == 0:
        pygame.draw.rect(surf, YELLOW, TOGGLE_RECT.inflate(14, 8), 2, border_radius=8)
    pygame.draw.rect(surf, (245, 240, 200), TOGGLE_RECT, border_radius=8)
    pygame.draw.rect(surf, BLACK, TOGGLE_RECT, 2, border_radius=8)
    surf.blit(font_small.render("Am thanh", True, BLACK),
              (TOGGLE_RECT.x + 14, TOGGLE_RECT.centery - 10))
    state_rect = pygame.Rect(0, 0, 70, 30)
    state_rect.midright = (TOGGLE_RECT.right - 10, TOGGLE_RECT.centery)
    pygame.draw.rect(surf, GREEN if settings.sound_on else RED, state_rect, border_radius=15)
    pygame.draw.rect(surf, BLACK, state_rect, 2, border_radius=15)
    draw_text(surf, "BAT" if settings.sound_on else "TAT", font_small, WHITE,
              state_rect.center, shadow=False)

    # Am luong
    draw_slider(surf, font_small, "Am luong", VOLUME_ROW, settings.volume,
                f"{int(settings.volume * 100)}%", selected == 1)
    # Do sang (50% - 150%)
    draw_slider(surf, font_small, "Do sang", BRIGHT_ROW, settings.brightness - 0.5,
                f"{int(settings.brightness * 100)}%", selected == 2)

    # Nut quay lai
    if selected == 3:
        pygame.draw.rect(surf, YELLOW, BACK_RECT.inflate(14, 8), 2, border_radius=10)
    pygame.draw.rect(surf, (245, 240, 200), BACK_RECT, border_radius=10)
    pygame.draw.rect(surf, BLACK, BACK_RECT, 2, border_radius=10)
    draw_text(surf, "QUAY LAI", font_small, BLACK, BACK_RECT.center, shadow=False)

    draw_text(surf, "Phim mui ten hoac keo chuot de chinh", pygame.font.SysFont("arial", 14),
              BLACK, (PANEL.centerx, PANEL.bottom - 14), shadow=False)


# ----------------------------- Game chính -----------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Flappy Bird")
    clock = pygame.time.Clock()

    settings = Settings()
    sound = SoundManager(settings)
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    font_big = pygame.font.SysFont("arial", 52, bold=True)
    font_mid = pygame.font.SysFont("arial", 28, bold=True)
    font_small = pygame.font.SysFont("arial", 18)
    fonts = (font_big, font_mid, font_small)

    clouds = [[random.randint(0, WIDTH), random.randint(40, 300),
               random.choice([1, 1.3, 1.6])] for _ in range(5)]

    bird = Bird()
    pipes = []
    score = 0
    best = 0
    ground_offset = 0
    state = "start"          # start | playing | over | settings
    prev_state = "start"     # trang thai de quay lai tu Cai dat
    selected = 0             # muc dang chon trong Cai dat
    dragging = None          # 1 = am luong, 2 = do sang
    last_spawn = 0

    def start_game():
        nonlocal pipes, score, state, last_spawn
        bird.reset()
        pipes = []
        score = 0
        state = "playing"
        last_spawn = pygame.time.get_ticks() - PIPE_SPAWN_MS + 600
        bird.flap()
        sound.play("flap")

    def open_settings():
        nonlocal state, prev_state, selected
        prev_state = state
        state = "settings"
        selected = 0
        sound.play("click")

    def close_settings():
        nonlocal state, dragging
        settings.save()
        dragging = None
        state = prev_state
        sound.play("click")

    def set_slider_from_mouse(which, mx):
        track = slider_track(VOLUME_ROW if which == 1 else BRIGHT_ROW)
        v = min(1.0, max(0.0, (mx - track.x) / track.w))
        if which == 1:
            settings.volume = v
        else:
            settings.brightness = 0.5 + v

    def adjust(direction):
        """Dung phim trai/phai de chinh muc dang chon."""
        if selected == 0:
            settings.sound_on = not settings.sound_on
            sound.play("click")
        elif selected == 1:
            settings.volume = min(1.0, max(0.0, settings.volume + 0.05 * direction))
            sound.play("click")
        elif selected == 2:
            settings.brightness = min(1.5, max(0.5, settings.brightness + 0.05 * direction))

    while True:
        now = pygame.time.get_ticks()

        # ---------- Sự kiện ----------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                settings.save()
                pygame.quit()
                sys.exit()

            # ===== Màn hình Cài đặt =====
            if state == "settings":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        close_settings()
                    elif event.key == pygame.K_UP:
                        selected = (selected - 1) % len(SETTING_ITEMS)
                    elif event.key == pygame.K_DOWN:
                        selected = (selected + 1) % len(SETTING_ITEMS)
                    elif event.key == pygame.K_LEFT:
                        adjust(-1)
                    elif event.key == pygame.K_RIGHT:
                        adjust(+1)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if selected == 0:
                            adjust(+1)
                        elif selected == 3:
                            close_settings()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    pos = event.pos
                    if TOGGLE_RECT.collidepoint(pos):
                        selected = 0
                        settings.sound_on = not settings.sound_on
                        sound.play("click")
                    elif VOLUME_ROW.inflate(14, 14).collidepoint(pos):
                        selected = 1
                        dragging = 1
                        set_slider_from_mouse(1, pos[0])
                    elif BRIGHT_ROW.inflate(14, 14).collidepoint(pos):
                        selected = 2
                        dragging = 2
                        set_slider_from_mouse(2, pos[0])
                    elif BACK_RECT.collidepoint(pos):
                        close_settings()
                elif event.type == pygame.MOUSEMOTION and dragging:
                    set_slider_from_mouse(dragging, event.pos[0])
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if dragging == 1:
                        sound.play("flap")   # nghe thu am luong
                    dragging = None
                continue

            # ===== Các trạng thái còn lại =====
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    settings.save()
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_s and state in ("start", "over"):
                    open_settings()
                    continue
                if event.key in (pygame.K_SPACE, pygame.K_UP):
                    if state == "start":
                        start_game()
                    elif state == "playing":
                        bird.flap()
                        sound.play("flap")
                if event.key == pygame.K_r and state == "over":
                    start_game()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state in ("start", "over") and GEAR_RECT.collidepoint(event.pos):
                    open_settings()
                    continue
                if state == "start":
                    start_game()
                elif state == "playing":
                    bird.flap()
                    sound.play("flap")
                elif state == "over":
                    start_game()

        # ---------- Cập nhật ----------
        for c in clouds:
            c[0] -= 0.4
            if c[0] < -120:
                c[0] = WIDTH + random.randint(0, 100)
                c[1] = random.randint(40, 300)

        if state == "start" or (state == "settings" and prev_state == "start"):
            # Chim bập bềnh trước khi bắt đầu
            bird.y = HEIGHT // 2 - 40 + pygame.math.Vector2(0, 8).rotate(now / 3).y
            ground_offset += PIPE_SPEED
        elif state == "playing":
            ground_offset += PIPE_SPEED
            bird.update()

            if now - last_spawn >= PIPE_SPAWN_MS:
                pipes.append(Pipe(WIDTH + 10))
                last_spawn = now

            for p in pipes:
                p.update()
                if not p.passed and p.x + PIPE_WIDTH < bird.x:
                    p.passed = True
                    score += 1
                    sound.play("score")
            pipes = [p for p in pipes if not p.off_screen()]

            # Va chạm
            b = bird.rect()
            hit = b.top <= 0 or b.bottom >= HEIGHT - GROUND_H
            for p in pipes:
                if any(b.colliderect(r) for r in p.rects()):
                    hit = True
            if hit:
                state = "over"
                best = max(best, score)
                bird.y = min(bird.y, HEIGHT - GROUND_H - BIRD_RADIUS)
                sound.play("hit")
        elif state == "over" or (state == "settings" and prev_state == "over"):
            # Chim rơi xuống đất nếu chưa chạm
            if bird.y < HEIGHT - GROUND_H - BIRD_RADIUS:
                bird.update()
                bird.y = min(bird.y, HEIGHT - GROUND_H - BIRD_RADIUS)

        # ---------- Vẽ ----------
        draw_background(screen, clouds)
        for p in pipes:
            p.draw(screen)
        draw_ground(screen, ground_offset)
        bird.draw(screen, now)

        # Độ sáng áp dụng lên toàn bộ cảnh game (UI vẽ sau nên vẫn dễ đọc)
        apply_brightness(screen, overlay, settings.brightness)

        shown = prev_state if state == "settings" else state
        mouse = pygame.mouse.get_pos()
        if shown == "start":
            draw_text(screen, "FLAPPY BIRD", font_big, WHITE, (WIDTH // 2, 150))
            draw_text(screen, "Nhan SPACE hoac click de bat dau",
                      font_small, WHITE, (WIDTH // 2, 330))
            draw_text(screen, "Nhan S de mo Cai dat",
                      font_small, WHITE, (WIDTH // 2, 360))
            if state != "settings":
                draw_gear(screen, GEAR_RECT, GEAR_RECT.collidepoint(mouse))
        elif shown == "playing":
            draw_text(screen, str(score), font_big, WHITE, (WIDTH // 2, 70))
        elif shown == "over":
            draw_text(screen, str(score), font_big, WHITE, (WIDTH // 2, 70))
            panel = pygame.Rect(0, 0, 280, 210)
            panel.center = (WIDTH // 2, 280)
            pygame.draw.rect(screen, GROUND_COLOR, panel, border_radius=12)
            pygame.draw.rect(screen, BLACK, panel, 3, border_radius=12)
            draw_text(screen, "GAME OVER", font_mid, RED, (WIDTH // 2, 228), shadow=False)
            draw_text(screen, f"Diem: {score}", font_mid, BLACK, (WIDTH // 2, 275), shadow=False)
            draw_text(screen, f"Cao nhat: {best}", font_mid, BLACK, (WIDTH // 2, 315), shadow=False)
            draw_text(screen, "R / click: choi lai    S: cai dat",
                      font_small, BLACK, (WIDTH // 2, 358), shadow=False)
            if state != "settings":
                draw_gear(screen, GEAR_RECT, GEAR_RECT.collidepoint(mouse))

        if state == "settings":
            draw_settings(screen, settings, fonts, selected)

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()