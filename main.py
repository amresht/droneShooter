"""
STAR BLASTER: GROUND DEFENSE (Kivy Cross-Platform Edition)
"""

import random
import math
import sys
import os
import json
import array
import wave
import tempfile

from kivy.config import Config
Config.set('graphics', 'width', '900')
Config.set('graphics', 'height', '650')

from kivy.app import App
from kivy.uix.widget import Widget
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.graphics import (
    Color, Rectangle, Ellipse, Line, Mesh, PushMatrix, PopMatrix, Scale, Translate
)
from kivy.core.text import Label as CoreLabel

WIDTH, HEIGHT = 900, 650
FPS = 60
GROUND_Y = HEIGHT - 60

SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame.json")

def norm_color(c):
    return (c[0]/255.0, c[1]/255.0, c[2]/255.0)

BLACK = norm_color((0, 0, 0))
WHITE = norm_color((255, 255, 255))
CYAN = norm_color((0, 255, 255))
RED = norm_color((255, 60, 60))
GREEN = norm_color((60, 255, 120))
YELLOW = norm_color((255, 220, 60))
ORANGE = norm_color((255, 150, 30))
PURPLE = norm_color((180, 80, 255))
DARK_BLUE = norm_color((6, 10, 28))
NEON_BLUE = norm_color((40, 130, 255))
NEON_PINK = norm_color((255, 40, 160))
GOLD = norm_color((255, 200, 50))
GROUND_COLOR = norm_color((35, 45, 30))
GROUND_DARK = norm_color((20, 28, 18))


# ── Procedural sound effects ──────────────────────────────────────────────────
def save_wav(name, buf, sample_rate=44100):
    path = os.path.join(tempfile.gettempdir(), f"{name}.wav")
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sample_rate)
        f.writeframes(buf.tobytes())
    return path

def make_tone(name, freq=440, duration=0.12, volume=0.4, wave_type="square", decay=True):
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    buf = array.array("h", [0] * n_samples)
    amplitude = int(volume * 32767)
    for i in range(n_samples):
        t = i / sample_rate
        if wave_type == "square":
            val = amplitude if math.sin(2 * math.pi * freq * t) >= 0 else -amplitude
        elif wave_type == "sine":
            val = int(amplitude * math.sin(2 * math.pi * freq * t))
        elif wave_type == "noise":
            val = random.randint(-amplitude, amplitude)
        else:
            val = int(amplitude * math.sin(2 * math.pi * freq * t))
        if decay:
            val = int(val * (1 - i / n_samples))
        buf[i] = val
    return SoundLoader.load(save_wav(name, buf, sample_rate))

def make_sweep(name, f_start=800, f_end=100, duration=0.25, volume=0.4):
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    buf = array.array("h", [0] * n_samples)
    amplitude = int(volume * 32767)
    phase = 0.0
    for i in range(n_samples):
        t = i / n_samples
        freq = f_start + (f_end - f_start) * t
        phase += 2 * math.pi * freq / sample_rate
        val = int(amplitude * math.sin(phase) * (1 - t))
        buf[i] = val
    return SoundLoader.load(save_wav(name, buf, sample_rate))

SOUNDS = {}

def load_sounds():
    try:
        SOUNDS["shoot"] = make_tone("shoot", 880, 0.06, 0.18, "square")
        SOUNDS["ai_shoot"] = make_tone("ai_shoot", 660, 0.05, 0.12, "square")
        SOUNDS["explosion"] = make_sweep("explosion", 700, 60, 0.25, 0.35)
        SOUNDS["big_explosion"] = make_sweep("big_explosion", 500, 40, 0.6, 0.5)
        SOUNDS["hit"] = make_tone("hit", 120, 0.15, 0.4, "noise")
        SOUNDS["powerup"] = make_sweep("powerup", 400, 1200, 0.2, 0.35)
        SOUNDS["levelup"] = make_sweep("levelup", 300, 1500, 0.4, 0.4)
        SOUNDS["wave_clear"] = make_sweep("wave_clear", 500, 1800, 0.5, 0.35)
        SOUNDS["boss_warn"] = make_tone("boss_warn", 150, 0.5, 0.45, "square", decay=False)
        SOUNDS["gameover"] = make_sweep("gameover", 400, 30, 0.8, 0.5)
        SOUNDS["shield"] = make_tone("shield", 1000, 0.18, 0.3, "sine")
    except Exception as e:
        print("Sound init failed:", e)

def play(name):
    s = SOUNDS.get(name)
    if s:
        s.play()


# ── State persistence ──────────────────────────────────────────────────────────
def load_state():
    try:
        with open(SAVE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_state(state_dict):
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(state_dict, f)
    except Exception as e:
        print("Could not save state:", e)


# ── Entities ──────────────────────────────────────────────────────────────────
def inv_y(y):
    return HEIGHT - y

class Star:
    def __init__(self):
        self.reset(random.randint(0, HEIGHT))

    def reset(self, y=0):
        self.x = random.randint(0, WIDTH)
        self.y = y
        self.speed = random.uniform(0.3, 1.4)
        self.size = random.choice([1, 1, 2])
        b = random.uniform(0.4, 0.9)
        self.color = (b, b, b)

    def update(self):
        self.y += self.speed
        if self.y > GROUND_Y:
            self.reset()

    def draw(self, canvas):
        Color(*self.color)
        Ellipse(pos=(self.x - self.size, inv_y(self.y) - self.size), size=(self.size*2, self.size*2))

class Particle:
    def __init__(self, x, y, color, speed_range=(1, 5), gravity=0.08, life_range=(15, 35)):
        self.x, self.y = x, y
        self.color = color
        angle = random.uniform(0, 2 * math.pi)
        spd = random.uniform(*speed_range)
        self.vx = math.cos(angle) * spd
        self.vy = math.sin(angle) * spd
        self.gravity = gravity
        self.life = random.randint(*life_range)
        self.max_life = self.life
        self.radius = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.life -= 1

    def draw(self, canvas):
        ratio = max(0.0, self.life / self.max_life)
        rad = max(1.0, self.radius * ratio)
        Color(self.color[0], self.color[1], self.color[2], ratio)
        Ellipse(pos=(self.x - rad, inv_y(self.y) - rad), size=(rad*2, rad*2))

def explode(particles_list, x, y, color, count=20, speed_range=(1, 5)):
    for _ in range(count):
        particles_list.append(Particle(x, y, color, speed_range=speed_range))

_text_cache = {}
def draw_text(text, x, y, font_size, color, alpha=1.0, align="center"):
    key = (text, font_size, color)
    if key not in _text_cache:
        label = CoreLabel(text=text, font_size=font_size, color=(color[0], color[1], color[2], 1))
        label.refresh()
        _text_cache[key] = label.texture
    texture = _text_cache[key]
    Color(1, 1, 1, alpha)
    w, h = texture.size
    
    if align == "center":
        pos = (x - w/2, inv_y(y) - h)
    elif align == "left":
        pos = (x, inv_y(y) - h)
    elif align == "right":
        pos = (x - w, inv_y(y) - h)
    
    Rectangle(pos=pos, size=(w, h), texture=texture)
    return w, h

class FloatText:
    def __init__(self, x, y, text, color=WHITE, life=50, vy=-1.0, size="small"):
        self.x, self.y = x, y
        self.text = text
        self.color = color
        self.life = life
        self.max_life = life
        self.vy = vy
        self.font_size = 24 if size == "med" else 16

    def update(self):
        self.y += self.vy
        self.life -= 1

    def draw(self, canvas):
        ratio = max(0.0, self.life / self.max_life)
        draw_text(self.text, self.x, self.y, self.font_size, self.color, alpha=ratio)

class Bullet:
    def __init__(self, x, y, vx, vy, color=CYAN, damage=1, owner="player", radius=4):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.color = color
        self.damage = damage
        self.owner = owner
        self.alive = True
        self.radius = radius

    def update(self):
        self.x += self.vx
        self.y += self.vy
        if self.y < -30 or self.y > HEIGHT + 30 or self.x < -30 or self.x > WIDTH + 30:
            self.alive = False

    def get_rect(self):
        return (self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def draw(self, canvas):
        Color(*self.color)
        Ellipse(pos=(self.x - self.radius, inv_y(self.y) - self.radius), size=(self.radius*2, self.radius*2))
        Color(self.color[0], self.color[1], self.color[2], 0.3)
        Ellipse(pos=(self.x - self.radius*2, inv_y(self.y) - self.radius*2), size=(self.radius*4, self.radius*4))


POWERUP_TYPES = {
    "health":   {"color": GREEN,  "letter": "+",  "label": "HEALTH"},
    "rapid":    {"color": YELLOW, "letter": "R",  "label": "RAPID FIRE"},
    "shield":   {"color": CYAN,   "letter": "S",  "label": "SHIELD"},
    "multi":    {"color": GOLD,   "letter": "x2", "label": "SCORE x2"},
}

class PowerUp:
    def __init__(self, x, y, kind):
        self.x, self.y = x, y
        self.kind = kind
        self.vy = 1.6
        self.alive = True
        self.radius = 14
        self.pulse = 0

    def update(self):
        self.y += self.vy
        self.pulse += 0.15
        if self.y > HEIGHT + 30:
            self.alive = False

    def get_rect(self):
        return (self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def draw(self, canvas):
        cfg = POWERUP_TYPES[self.kind]
        pulse_r = self.radius + math.sin(self.pulse) * 3
        Color(*cfg["color"])
        Line(circle=(self.x, inv_y(self.y), pulse_r), width=1.5)
        Line(circle=(self.x, inv_y(self.y), max(1, pulse_r - 6)), width=1.5)
        draw_text(cfg["letter"], self.x, self.y - 8, 16, BLACK)

class PlayerGun:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.range = 480
        self.shoot_delay_base = 16
        self.cooldown = 0
        self.angle = -90
        self.damage = 1

    def find_target(self, enemies):
        best = None
        best_dist = self.range
        for e in enemies:
            d = math.hypot(e.x - self.x, e.y - self.y)
            if d < best_dist:
                best = e
                best_dist = d
        return best

    def update(self, enemies, bullets, rapid=False):
        target = self.find_target(enemies)
        delay = max(5, self.shoot_delay_base // 2) if rapid else self.shoot_delay_base
        if target:
            dx, dy = target.x - self.x, target.y - self.y
            self.angle = math.degrees(math.atan2(dy, dx))
        if self.cooldown > 0:
            self.cooldown -= 1
        if target and self.cooldown == 0:
            rad = math.radians(self.angle)
            speed = 13
            bullets.append(Bullet(self.x, self.y, math.cos(rad) * speed, math.sin(rad) * speed,
                                   color=CYAN, damage=self.damage, owner="player"))
            self.cooldown = delay
            play("shoot")

    def draw(self, canvas, base_color=NEON_BLUE):
        rad = math.radians(self.angle)
        bx = self.x + math.cos(rad) * 26
        by = self.y + math.sin(rad) * 26
        Color(40/255, 50/255, 70/255)
        Ellipse(pos=(self.x - 20, inv_y(self.y) - 20), size=(40, 40))
        Color(*base_color)
        Ellipse(pos=(self.x - 14, inv_y(self.y) - 14), size=(28, 28))
        Color(*WHITE)
        Line(points=[self.x, inv_y(self.y), bx, inv_y(by)], width=2.5)

class AITurret(PlayerGun):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.shoot_delay_base = 20
        self.range = 420

    def update(self, enemies, bullets, rapid=False):
        target = self.find_target(enemies)
        delay = max(6, self.shoot_delay_base // 2) if rapid else self.shoot_delay_base
        if target:
            dx, dy = target.x - self.x, target.y - self.y
            self.angle = math.degrees(math.atan2(dy, dx))
        if self.cooldown > 0:
            self.cooldown -= 1
        if target and self.cooldown == 0:
            rad = math.radians(self.angle)
            speed = 11
            bullets.append(Bullet(self.x, self.y, math.cos(rad) * speed, math.sin(rad) * speed,
                                   color=PURPLE, damage=self.damage, owner="player"))
            self.cooldown = delay
            play("ai_shoot")

    def draw(self, canvas):
        rad = math.radians(self.angle)
        bx = self.x + math.cos(rad) * 20
        by = self.y + math.sin(rad) * 20
        Color(50/255, 30/255, 70/255)
        Ellipse(pos=(self.x - 15, inv_y(self.y) - 15), size=(30, 30))
        Color(*PURPLE)
        Ellipse(pos=(self.x - 10, inv_y(self.y) - 10), size=(20, 20))
        Color(*NEON_PINK)
        Line(points=[self.x, inv_y(self.y), bx, inv_y(by)], width=2)

class Base:
    GUN_SLOT_OFFSETS = [(-70, -10), (70, -10), (-110, 10), (110, 10)]

    def __init__(self, saved_state=None):
        self.x = WIDTH // 2
        self.y = GROUND_Y - 10
        self.hp = 3
        self.max_hp = 3
        self.score = 0
        self.speed = 5
        self.main_gun = PlayerGun(self.x, self.y)
        self.ai_guns = []
        self.next_unlock_score = 200
        self.unlock_increment = 250

        self.rapid_timer = 0
        self.shield_timer = 0
        self.multi_timer = 0
        self.invincible = 0
        self.bullets = []
        self.target_x = self.x

        if saved_state:
            self.hp = saved_state.get("hp", 3)
            self.score = saved_state.get("score", 0)
            ai_gun_count = saved_state.get("ai_guns", 0)
            for _ in range(ai_gun_count):
                self._add_ai_gun_silent()

    def _add_ai_gun_silent(self):
        ox, oy = self.GUN_SLOT_OFFSETS[len(self.ai_guns)]
        self.ai_guns.append(AITurret(self.x + ox, self.y + oy))
        self.next_unlock_score += self.unlock_increment

    def gun_count(self):
        return 1 + len(self.ai_guns)

    def move_to(self, target_x):
        self.target_x = max(40, min(WIDTH - 40, target_x))

    def update_movement(self):
        if abs(self.target_x - self.x) > self.speed:
            self.x += self.speed if self.target_x > self.x else -self.speed
        else:
            self.x = self.target_x
        self._reposition_guns()

    def _reposition_guns(self):
        self.main_gun.x, self.main_gun.y = self.x, self.y
        for i, gun in enumerate(self.ai_guns):
            ox, oy = self.GUN_SLOT_OFFSETS[i]
            gun.x, gun.y = self.x + ox, self.y + oy

    def maybe_unlock_gun(self, floaters):
        while self.score >= self.next_unlock_score and len(self.ai_guns) < 4:
            ox, oy = self.GUN_SLOT_OFFSETS[len(self.ai_guns)]
            self.ai_guns.append(AITurret(self.x + ox, self.y + oy))
            floaters.append(FloatText(self.x, self.y - 60, "+1 AI GUN!", GOLD, life=70, vy=-1.2, size="med"))
            play("levelup")
            self.next_unlock_score += self.unlock_increment

    def add_score(self, pts, floaters):
        mult = 2 if self.multi_timer > 0 else 1
        self.score += pts * mult
        self.maybe_unlock_gun(floaters)

    def take_damage(self, amount=1):
        if self.shield_timer > 0:
            return False
        if self.invincible == 0:
            self.hp -= amount
            self.invincible = 60
            play("hit")
            return True
        return False

    def apply_powerup(self, kind, floaters):
        if kind == "health":
            self.hp = min(self.max_hp, self.hp + 1)
            floaters.append(FloatText(self.x, self.y - 40, "+1 HP", GREEN, size="med"))
        elif kind == "rapid":
            self.rapid_timer = 420
            floaters.append(FloatText(self.x, self.y - 40, "RAPID FIRE!", YELLOW, size="med"))
        elif kind == "shield":
            self.shield_timer = 420
            floaters.append(FloatText(self.x, self.y - 40, "SHIELD UP!", CYAN, size="med"))
        elif kind == "multi":
            self.multi_timer = 600
            floaters.append(FloatText(self.x, self.y - 40, "SCORE x2!", GOLD, size="med"))
        play("powerup")

    def update(self, enemies):
        self.update_movement()

        if self.rapid_timer > 0:
            self.rapid_timer -= 1
        if self.shield_timer > 0:
            self.shield_timer -= 1
        if self.multi_timer > 0:
            self.multi_timer -= 1
        if self.invincible > 0:
            self.invincible -= 1

        rapid = self.rapid_timer > 0
        self.main_gun.update(enemies, self.bullets, rapid=rapid)
        for gun in self.ai_guns:
            gun.update(enemies, self.bullets, rapid=rapid)

        for b in self.bullets:
            b.update()
        self.bullets = [b for b in self.bullets if b.alive]

    def draw(self, canvas, time_ticks):
        Color(60/255, 70/255, 90/255)
        plat_y = inv_y(self.y + 10) - 14
        Rectangle(pos=(self.x - 50, plat_y), size=(100, 14))
        Color(90/255, 100/255, 130/255)
        Rectangle(pos=(self.x - 50, inv_y(self.y + 10) - 5), size=(100, 5))

        visible = self.invincible == 0 or (self.invincible // 5) % 2 == 0
        if visible:
            if self.shield_timer > 0:
                alpha = 0.2 + 0.1 * math.sin(time_ticks * 0.01)
                Color(CYAN[0], CYAN[1], CYAN[2], alpha)
                Line(circle=(self.x, inv_y(self.y), 65), width=2)
            self.main_gun.draw(canvas)
            for gun in self.ai_guns:
                gun.draw(canvas)

        for b in self.bullets:
            b.draw(canvas)


DRONE_TYPES = {
    "scout":   {"hp": 1, "speed": 1.6, "points": 10, "color": RED,       "size": 16, "shoot": False},
    "heavy":   {"hp": 4, "speed": 0.9, "points": 35, "color": ORANGE,    "size": 24, "shoot": False},
    "swift":   {"hp": 1, "speed": 2.8, "points": 20, "color": NEON_PINK, "size": 14, "shoot": False},
    "gunner":  {"hp": 2, "speed": 1.3, "points": 25, "color": PURPLE,    "size": 18, "shoot": True},
}

class Drone:
    def __init__(self, kind="scout"):
        cfg = DRONE_TYPES[kind]
        self.kind = kind
        self.hp = cfg["hp"]
        self.max_hp = cfg["hp"]
        self.speed = cfg["speed"]
        self.points = cfg["points"]
        self.color = cfg["color"]
        self.size = cfg["size"]
        self.can_shoot = cfg["shoot"]
        self.shoot_timer = random.randint(60, 140)

        edge = random.choice(["top", "top", "top", "left", "right"])
        if edge == "top":
            self.x = random.randint(40, WIDTH - 40)
            self.y = -self.size
            self.vx = random.uniform(-0.4, 0.4)
            self.vy = self.speed
        elif edge == "left":
            self.x = -self.size
            self.y = random.randint(20, HEIGHT // 3)
            self.vx = self.speed * 0.8
            self.vy = self.speed * 0.5
        else:
            self.x = WIDTH + self.size
            self.y = random.randint(20, HEIGHT // 3)
            self.vx = -self.speed * 0.8
            self.vy = self.speed * 0.5

        self.alive = True
        self.reached_ground = False
        self.wobble = random.uniform(0, math.pi * 2)

    def get_rect(self):
        return (self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)

    def update(self, bullets):
        self.wobble += 0.06
        if self.kind == "swift":
            self.x += math.sin(self.wobble) * 1.5
        self.x += self.vx
        self.y += self.vy

        if self.y > HEIGHT * 0.25 and abs(self.vy) > 0.1:
            target_x = WIDTH // 2
            self.vx += (target_x - self.x) * 0.00025

        if self.can_shoot:
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                bullets.append(Bullet(self.x, self.y, 0, 5, color=RED, damage=1, owner="enemy"))
                self.shoot_timer = random.randint(90, 150)

        if self.y >= GROUND_Y - 6:
            self.reached_ground = True
            self.alive = False

    def hit(self, damage, particles_list):
        self.hp -= damage
        explode(particles_list, self.x, self.y, self.color, 6, speed_range=(1, 3))
        if self.hp <= 0:
            self.alive = False
            explode(particles_list, self.x, self.y, self.color, 24)
            play("explosion")
            return True
        play("hit")
        return False

    def draw(self, canvas):
        Color(*self.color)
        pts = [
            self.x,              inv_y(self.y - self.size),
            self.x + self.size,  inv_y(self.y),
            self.x + self.size * 0.5, inv_y(self.y + self.size),
            self.x - self.size * 0.5, inv_y(self.y + self.size),
            self.x - self.size,  inv_y(self.y),
        ]
        center_x, center_y = self.x, inv_y(self.y)
        indices = [0, 1, 2, 0, 2, 3, 0, 3, 4]
        vertices = []
        for i in range(5):
            vertices.extend([pts[i*2], pts[i*2+1], 0, 0])
        Mesh(vertices=vertices, indices=indices, mode='triangles')
        
        Color(*WHITE)
        r = max(3, self.size // 4)
        Ellipse(pos=(self.x - r, inv_y(self.y) - r), size=(r*2, r*2))

        if self.max_hp > 1:
            bar_w = self.size * 2
            filled = int(bar_w * self.hp / self.max_hp)
            by = inv_y(self.y - self.size - 10)
            Color(80/255, 0, 0)
            Rectangle(pos=(self.x - bar_w/2, by - 4), size=(bar_w, 4))
            Color(*GREEN)
            Rectangle(pos=(self.x - bar_w/2, by - 4), size=(filled, 4))


class Boss:
    def __init__(self, wave):
        self.wave = wave
        self.max_hp = 60 + wave * 25
        self.hp = self.max_hp
        self.x = WIDTH // 2
        self.y = -100
        self.target_y = 110
        self.w, self.h = 160, 100
        self.alive = True
        self.move_dir = 1
        self.shoot_timer = 60
        self.entering = True
        self.points = 500 + wave * 100
        self.hit_flash = 0

    def get_rect(self):
        return (self.x - self.w // 2, self.y - self.h // 2, self.w, self.h)

    def update(self, bullets):
        if self.entering:
            self.y += 2
            if self.y >= self.target_y:
                self.entering = False
            return

        self.x += self.move_dir * 1.6
        if self.x < 150 or self.x > WIDTH - 150:
            self.move_dir *= -1

        self.shoot_timer -= 1
        if self.shoot_timer <= 0:
            for ang_off in (-30, -15, 0, 15, 30):
                rad = math.radians(90 + ang_off)
                speed = 6
                bullets.append(Bullet(self.x, self.y + self.h // 2,
                                       math.cos(rad) * speed, math.sin(rad) * speed,
                                       color=ORANGE, damage=1, owner="enemy", radius=5))
            self.shoot_timer = random.randint(70, 100)

        if self.hit_flash > 0:
            self.hit_flash -= 1

    def hit(self, damage, particles_list):
        self.hp -= damage
        self.hit_flash = 6
        explode(particles_list, self.x + random.randint(-60, 60), self.y + random.randint(-30, 30), ORANGE, 5, speed_range=(1, 3))
        if self.hp <= 0:
            self.alive = False
            explode(particles_list, self.x, self.y, ORANGE, 80, speed_range=(2, 8))
            explode(particles_list, self.x, self.y, RED, 60, speed_range=(2, 9))
            play("big_explosion")
            return True
        return False

    def draw(self, canvas):
        color = WHITE if self.hit_flash > 0 else PURPLE
        Color(*color)
        pts = [
            self.x - self.w // 2, inv_y(self.y),
            self.x - self.w // 4, inv_y(self.y - self.h // 2),
            self.x + self.w // 4, inv_y(self.y - self.h // 2),
            self.x + self.w // 2, inv_y(self.y),
            self.x + self.w // 3, inv_y(self.y + self.h // 2),
            self.x - self.w // 3, inv_y(self.y + self.h // 2),
        ]
        indices = [0, 1, 2, 0, 2, 3, 0, 3, 5, 3, 4, 5]
        vertices = []
        for i in range(6):
            vertices.extend([pts[i*2], pts[i*2+1], 0, 0])
        Mesh(vertices=vertices, indices=indices, mode='triangles')

        Color(*RED)
        Ellipse(pos=(self.x - 18, inv_y(self.y) - 18), size=(36, 36))
        Color(*WHITE)
        Ellipse(pos=(self.x - 8, inv_y(self.y) - 8), size=(16, 16))

        bar_w = WIDTH - 200
        filled = int(bar_w * max(0, self.hp) / self.max_hp)
        Color(60/255, 0, 0)
        Rectangle(pos=(100, inv_y(20) - 18), size=(bar_w, 18))
        Color(*RED)
        Rectangle(pos=(100, inv_y(20) - 18), size=(filled, 18))
        draw_text(f"BOSS  {max(0, self.hp)}/{self.max_hp}", 100 + bar_w/2, 22, 16, WHITE)


def wave_drone_pool(wave):
    pool = []
    base_count = 6 + wave * 2
    pool += [("scout", base_count)]
    if wave >= 2:
        pool += [("swift", wave * 2)]
    if wave >= 3:
        pool += [("heavy", wave)]
    if wave >= 4:
        pool += [("gunner", wave)]
    return pool

class WaveManager:
    BOSS_EVERY = 4

    def __init__(self, saved_wave=1):
        self.wave = saved_wave
        self.drones = []
        self.boss = None
        self.spawn_queue = []
        self.spawn_timer = 0
        self.spawn_delay = 55
        self.is_boss_wave = False
        self._boss_pending = False
        self._load_wave()

    def _load_wave(self):
        self.is_boss_wave = (self.wave % self.BOSS_EVERY == 0)
        if self.is_boss_wave:
            self.spawn_queue = []
            self.boss = None
            self._boss_pending = True
        else:
            self._boss_pending = False
            self.spawn_queue = []
            for kind, count in wave_drone_pool(self.wave):
                self.spawn_queue += [kind] * count
            random.shuffle(self.spawn_queue)
            self.spawn_delay = max(20, 55 - self.wave * 2)

    def update(self, bullets):
        if self.is_boss_wave:
            if self._boss_pending and self.boss is None:
                self.boss = Boss(self.wave)
                self._boss_pending = False
            if self.boss:
                self.boss.update(bullets)
        else:
            self.spawn_timer -= 1
            if self.spawn_timer <= 0 and self.spawn_queue:
                self.drones.append(Drone(self.spawn_queue.pop(0)))
                self.spawn_timer = self.spawn_delay

        for d in self.drones:
            d.update(bullets)
        self.drones = [d for d in self.drones if d.alive]

    def is_wave_done(self):
        if self.is_boss_wave:
            return self.boss is not None and not self.boss.alive
        return not self.spawn_queue and not self.drones

    def next_wave(self):
        self.wave += 1
        self.boss = None
        self._load_wave()


def rect_collide(r1, r2):
    x1, y1, w1, h1 = r1
    x2, y2, w2, h2 = r2
    return (x1 < x2 + w2 and x1 + w1 > x2 and
            y1 < y2 + h2 and y1 + h1 > y2)

def point_in_rect(px, py, r):
    x, y, w, h = r
    return x <= px <= x + w and y <= py <= y + h


# ── Game Widget ───────────────────────────────────────────────────────────────
class GameWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.state = "title"
        
        saved = load_state()
        self.high_score = saved.get("high_score", 0)
        self.has_save = "wave" in saved and saved.get("hp", 0) > 0
        self.saved_state = saved if self.has_save else None
        
        self.base = None
        self.wm = None
        self.powerups = []
        self.particles = []
        self.floaters = []
        self.stars = [Star() for _ in range(140)]
        self.frame_count = 0
        self.wave_clear_timer = 0
        self.boss_intro_timer = 0
        
        self.ticks = 0

    def start_game(self, resume=False):
        if resume and self.saved_state:
            self.base = Base(self.saved_state)
            self.wm = WaveManager(self.saved_state.get("wave", 1))
        else:
            self.base = Base()
            self.wm = WaveManager()
            
        self.powerups = []
        self.particles = []
        self.floaters = []
        self.frame_count = 0
        self.state = "playing"
        
        self._save_current_state()

    def _save_current_state(self):
        if not self.base or not self.wm:
            return
        if self.base.hp <= 0:
            save_state({"high_score": self.high_score})
            self.has_save = False
            return

        state = {
            "high_score": self.high_score,
            "wave": self.wm.wave,
            "score": self.base.score,
            "hp": self.base.hp,
            "ai_guns": len(self.base.ai_guns)
        }
        save_state(state)
        self.saved_state = state
        self.has_save = True

    def get_virtual_coords(self, tx, ty):
        scale_x = Window.width / WIDTH
        scale_y = Window.height / HEIGHT
        scale_min = min(scale_x, scale_y)
        offset_x = (Window.width - WIDTH * scale_min) / 2
        # offset_y = (Window.height - HEIGHT * scale_min) / 2
        vx = (tx - offset_x) / scale_min
        # vy = (ty - offset_y) / scale_min
        return vx

    def on_touch_down(self, touch):
        if self.state == "title":
            if self.has_save:
                self.start_game(resume=True)
            else:
                self.start_game(resume=False)
            return True
        elif self.state == "game_over":
            self.state = "title"
            return True

        if self.state == "playing":
            if self.base:
                vx = self.get_virtual_coords(touch.x, touch.y)
                self.base.move_to(vx)
        return True

    def on_touch_move(self, touch):
        if self.state == "playing" and self.base:
            vx = self.get_virtual_coords(touch.x, touch.y)
            self.base.move_to(vx)
        return True

    def update(self, dt):
        self.ticks += 1
        
        for s in self.stars:
            s.update()

        if self.state == "playing":
            self.frame_count += 1

            targets_for_aim = list(self.wm.drones)
            if self.wm.is_boss_wave and self.wm.boss:
                targets_for_aim.append(self.wm.boss)

            self.base.update(targets_for_aim)
            self.wm.update(self.base.bullets)

            if self.frame_count % 320 == 0:
                if random.random() < 0.55:
                    kind = random.choice(list(POWERUP_TYPES.keys()))
                    x = random.randint(60, WIDTH - 60)
                    self.powerups.append(PowerUp(x, -20, kind))

            for p in self.powerups:
                p.update()
            self.powerups[:] = [p for p in self.powerups if p.alive]

            targets = list(self.wm.drones)
            if self.wm.is_boss_wave and self.wm.boss:
                targets.append(self.wm.boss)

            for b in self.base.bullets:
                if not b.alive or b.owner != "player":
                    continue
                for t in targets:
                    if b.alive and rect_collide(t.get_rect(), b.get_rect()):
                        b.alive = False
                        killed = t.hit(b.damage, self.particles)
                        if killed:
                            self.base.add_score(t.points, self.floaters)
                            self._save_current_state()
                        break

            for b in self.base.bullets:
                if b.owner == "enemy" and b.alive:
                    base_rect = (self.base.x - 55, self.base.y - 25, 110, 50)
                    if rect_collide(base_rect, b.get_rect()):
                        b.alive = False
                        if self.base.take_damage(1):
                            self._save_current_state()

            self.base.bullets = [b for b in self.base.bullets if b.alive]

            for d in self.wm.drones:
                if d.reached_ground:
                    explode(self.particles, d.x, GROUND_Y, RED, 16)
                    if self.base.take_damage(1):
                        self._save_current_state()

            base_rect = (self.base.x - 60, self.base.y - 30, 120, 60)
            for p in self.powerups:
                if p.alive and rect_collide(base_rect, p.get_rect()):
                    p.alive = False
                    self.base.apply_powerup(p.kind, self.floaters)
                    self._save_current_state()

            if self.base.hp <= 0:
                self.high_score = max(self.high_score, self.base.score)
                save_state({"high_score": self.high_score})
                self.has_save = False
                play("gameover")
                self.state = "game_over"

            if self.wm.is_wave_done():
                play("wave_clear")
                self.state = "wave_clear"
                self.wave_clear_timer = 130
                self._save_current_state()

        elif self.state == "wave_clear":
            self.wave_clear_timer -= 1
            if self.wave_clear_timer <= 0:
                self.wm.next_wave()
                if self.wm.is_boss_wave:
                    self.state = "boss_intro"
                    self.boss_intro_timer = 110
                    play("boss_warn")
                else:
                    self.state = "playing"
                self._save_current_state()

        elif self.state == "boss_intro":
            self.boss_intro_timer -= 1
            if self.boss_intro_timer <= 0:
                self.state = "playing"

        for p in self.particles:
            p.update()
        self.particles[:] = [p for p in self.particles if p.life > 0]
        
        for f in self.floaters:
            f.update()
        self.floaters[:] = [f for f in self.floaters if f.life > 0]

        self.canvas.ask_update()

    def _draw_ground(self):
        Color(*GROUND_DARK)
        Rectangle(pos=(0, 0), size=(WIDTH, HEIGHT - GROUND_Y))
        Color(*GROUND_COLOR)
        Rectangle(pos=(0, inv_y(GROUND_Y) - 6), size=(WIDTH, 6))
        
        Color(*GROUND_DARK)
        for i in range(0, WIDTH, 40):
            Line(points=[i, inv_y(GROUND_Y + 6), i + 14, 0], width=1)

    def _draw_hud(self):
        if not self.base or not self.wm: return
        
        draw_text(f"SCORE  {self.base.score:06d}", 12, 12, 24, CYAN, align="left")
        draw_text(f"BEST {self.high_score:06d}", 12, 42, 16, (130/255, 190/255, 1.0), align="left")

        wave_label = "BOSS WAVE" if self.wm.is_boss_wave else f"WAVE {self.wm.wave}"
        wave_color = RED if self.wm.is_boss_wave else YELLOW
        draw_text(wave_label, WIDTH/2, 12, 24, wave_color)

        for i in range(self.base.max_hp):
            col = GREEN if i < self.base.hp else (50/255, 50/255, 50/255)
            Color(*col)
            Rectangle(pos=(WIDTH - 30 - i * 28, inv_y(14) - 22), size=(22, 22))
        
        draw_text("HP", WIDTH - 34 - self.base.max_hp * 28, 17, 16, WHITE, align="right")
        draw_text(f"GUNS: {self.base.gun_count()}/5", WIDTH - 130, 44, 16, PURPLE, align="left")

        y_off = 70
        if self.base.rapid_timer > 0:
            draw_text(f"RAPID FIRE {self.base.rapid_timer // FPS + 1}s", 12, y_off, 16, YELLOW, align="left")
            y_off += 20
        if self.base.shield_timer > 0:
            draw_text(f"SHIELD {self.base.shield_timer // FPS + 1}s", 12, y_off, 16, CYAN, align="left")
            y_off += 20
        if self.base.multi_timer > 0:
            draw_text(f"SCORE x2 {self.base.multi_timer // FPS + 1}s", 12, y_off, 16, GOLD, align="left")
            y_off += 20

        if len(self.base.ai_guns) < 4:
            remain = max(0, self.base.next_unlock_score - self.base.score)
            draw_text(f"Next AI gun in {remain} pts", WIDTH/2, 44, 16, (160/255, 160/255, 200/255))

    def _draw_overlay(self, title, sub="", color=WHITE, sub2=""):
        Color(0, 0, 0, 0.65)
        Rectangle(pos=(0, 0), size=(WIDTH, HEIGHT))
        draw_text(title, WIDTH/2, HEIGHT/2 - 80, 64, color)
        if sub:
            draw_text(sub, WIDTH/2, HEIGHT/2 + 0, 24, WHITE)
        if sub2:
            draw_text(sub2, WIDTH/2, HEIGHT/2 + 40, 16, (200/255, 200/255, 200/255))

    def on_canvas(self, *args):
        pass

    def draw_all(self):
        with self.canvas:
            self.canvas.clear()
            
            scale_x = Window.width / WIDTH
            scale_y = Window.height / HEIGHT
            scale_min = min(scale_x, scale_y)
            offset_x = (Window.width - WIDTH * scale_min) / 2
            offset_y = (Window.height - HEIGHT * scale_min) / 2

            PushMatrix()
            Translate(offset_x, offset_y)
            Scale(scale_min, scale_min, 1)

            Color(*DARK_BLUE)
            Rectangle(pos=(0,0), size=(WIDTH, HEIGHT))
            
            for s in self.stars:
                s.draw(self.canvas)
            
            self._draw_ground()
            
            if self.state == "title":
                draw_text("STAR BLASTER", WIDTH/2, 110, 64, CYAN)
                draw_text("GROUND DEFENSE", WIDTH/2, 175, 40, NEON_PINK)
                
                lines = [
                    "TAP/DRAG - move your base",
                    "Your main gun auto-aims and fires",
                    "Score points to unlock AI turret guns",
                    "Catch power-ups before they hit the ground",
                    "",
                    "TAP ANYWHERE TO RESUME" if self.has_save else "TAP ANYWHERE TO START",
                ]
                y = 280
                for line in lines:
                    col = GOLD if "TAP ANYWHERE" in line else WHITE
                    f_size = 24 if "TAP ANYWHERE" in line else 16
                    draw_text(line, WIDTH/2, y, f_size, col)
                    y += 28
                
                draw_text(f"HIGH SCORE: {self.high_score}", WIDTH/2, y + 10, 16, (130/255, 190/255, 1.0))
            else:
                if self.wm:
                    for d in self.wm.drones:
                        d.draw(self.canvas)
                    if self.wm.is_boss_wave and self.wm.boss:
                        self.wm.boss.draw(self.canvas)
                
                for p in self.powerups:
                    p.draw(self.canvas)
                for pt in self.particles:
                    pt.draw(self.canvas)
                
                if self.base:
                    self.base.draw(self.canvas, self.ticks)
                    self._draw_hud()
                
                for f in self.floaters:
                    f.draw(self.canvas)
                
                if self.state == "wave_clear":
                    next_wave_num = self.wm.wave + 1
                    self._draw_overlay(f"WAVE {self.wm.wave} CLEAR!", f"Wave {next_wave_num} incoming...", YELLOW)
                
                if self.state == "boss_intro":
                    self._draw_overlay("WARNING", "BOSS APPROACHING", RED)
                
                if self.state == "game_over":
                    self._draw_overlay("GAME OVER", f"Score: {self.base.score}   High Score: {self.high_score}",
                                  RED, "Tap anywhere to return to title")

            PopMatrix()

class StarBlasterApp(App):
    def build(self):
        load_sounds()
        game = GameWidget()
        Clock.schedule_interval(game.update, 1.0 / FPS)
        Clock.schedule_interval(lambda dt: game.draw_all(), 1.0 / FPS)
        return game

if __name__ == "__main__":
    StarBlasterApp().run()
