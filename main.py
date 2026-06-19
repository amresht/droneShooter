"""
STAR BLASTER: GROUND DEFENSE
A base-defense arcade shooter built with Python + Pygame.

Run:
    pip install pygame
    python space_shooter.py
"""

import pygame
import random
import math
import sys
import os
import json
import array

# ── Setup ─────────────────────────────────────────────────────────────────────
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=1)

WIDTH, HEIGHT = 900, 650
FPS = 60
GROUND_Y = HEIGHT - 60

SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame.json")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
CYAN = (0, 255, 255)
RED = (255, 60, 60)
GREEN = (60, 255, 120)
YELLOW = (255, 220, 60)
ORANGE = (255, 150, 30)
PURPLE = (180, 80, 255)
DARK_BLUE = (6, 10, 28)
NEON_BLUE = (40, 130, 255)
NEON_PINK = (255, 40, 160)
GOLD = (255, 200, 50)
GROUND_COLOR = (35, 45, 30)
GROUND_DARK = (20, 28, 18)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("STAR BLASTER: GROUND DEFENSE")
clock = pygame.time.Clock()

font_xl = pygame.font.SysFont("consolas", 64, bold=True)
font_large = pygame.font.SysFont("consolas", 40, bold=True)
font_med = pygame.font.SysFont("consolas", 24, bold=True)
font_small = pygame.font.SysFont("consolas", 16)


# ── Procedural sound effects (no external audio files needed) ──────────────────
def make_tone(freq=440, duration=0.12, volume=0.4, wave="square", decay=True):
    """Generate a simple synthesized sound as a pygame Sound object."""
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    buf = array.array("h", [0] * n_samples)
    amplitude = int(volume * 32767)
    for i in range(n_samples):
        t = i / sample_rate
        if wave == "square":
            val = amplitude if math.sin(2 * math.pi * freq * t) >= 0 else -amplitude
        elif wave == "sine":
            val = int(amplitude * math.sin(2 * math.pi * freq * t))
        elif wave == "noise":
            val = random.randint(-amplitude, amplitude)
        else:
            val = int(amplitude * math.sin(2 * math.pi * freq * t))
        if decay:
            val = int(val * (1 - i / n_samples))
        buf[i] = val
    return pygame.mixer.Sound(buffer=buf)


def make_sweep(f_start=800, f_end=100, duration=0.25, volume=0.4):
    """Frequency sweep, good for explosions/powerdowns."""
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
    return pygame.mixer.Sound(buffer=buf)


SOUNDS = {}

def load_sounds():
    try:
        SOUNDS["shoot"] = make_tone(880, 0.06, 0.18, "square")
        SOUNDS["ai_shoot"] = make_tone(660, 0.05, 0.12, "square")
        SOUNDS["explosion"] = make_sweep(700, 60, 0.25, 0.35)
        SOUNDS["big_explosion"] = make_sweep(500, 40, 0.6, 0.5)
        SOUNDS["hit"] = make_tone(120, 0.15, 0.4, "noise")
        SOUNDS["powerup"] = make_sweep(400, 1200, 0.2, 0.35)
        SOUNDS["levelup"] = make_sweep(300, 1500, 0.4, 0.4)
        SOUNDS["wave_clear"] = make_sweep(500, 1800, 0.5, 0.35)
        SOUNDS["boss_warn"] = make_tone(150, 0.5, 0.45, "square", decay=False)
        SOUNDS["gameover"] = make_sweep(400, 30, 0.8, 0.5)
        SOUNDS["shield"] = make_tone(1000, 0.18, 0.3, "sine")
    except Exception as e:
        print("Sound init failed, continuing without audio:", e)

load_sounds()

def play(name):
    s = SOUNDS.get(name)
    if s:
        try:
            s.play()
        except Exception:
            pass


# ── High score persistence ──────────────────────────────────────────────────
def load_highscore():
    try:
        with open(SAVE_FILE, "r") as f:
            data = json.load(f)
            return int(data.get("high_score", 0))
    except Exception:
        return 0

def save_highscore(score):
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump({"high_score": score}, f)
    except Exception as e:
        print("Could not save high score:", e)


# ── Starfield ─────────────────────────────────────────────────────────────────
class Star:
    def __init__(self):
        self.reset(random.randint(0, HEIGHT))

    def reset(self, y=0):
        self.x = random.randint(0, WIDTH)
        self.y = y
        self.speed = random.uniform(0.3, 1.4)
        self.size = random.choice([1, 1, 2])
        b = random.randint(100, 230)
        self.color = (b, b, b)

    def update(self):
        self.y += self.speed
        if self.y > GROUND_Y:
            self.reset()

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.size)

stars = [Star() for _ in range(140)]


# ── Particles ─────────────────────────────────────────────────────────────────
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

    def draw(self, surf):
        ratio = max(0.0, self.life / self.max_life)
        r = int(self.color[0] * ratio)
        g = int(self.color[1] * ratio)
        b = int(self.color[2] * ratio)
        rad = max(1, int(self.radius * ratio))
        pygame.draw.circle(surf, (r, g, b), (int(self.x), int(self.y)), rad)

particles = []

def explode(x, y, color, count=20, speed_range=(1, 5)):
    for _ in range(count):
        particles.append(Particle(x, y, color, speed_range=speed_range))


# ── Floating text (score popups, "+1 GUN" etc.) ─────────────────────────────────
class FloatText:
    def __init__(self, x, y, text, color=WHITE, life=50, vy=-1.0, size="small"):
        self.x, self.y = x, y
        self.text = text
        self.color = color
        self.life = life
        self.max_life = life
        self.vy = vy
        self.font = font_med if size == "med" else font_small

    def update(self):
        self.y += self.vy
        self.life -= 1

    def draw(self, surf):
        ratio = max(0.0, self.life / self.max_life)
        surfc = self.font.render(self.text, True, self.color)
        surfc.set_alpha(int(255 * ratio))
        surf.blit(surfc, (self.x - surfc.get_width() // 2, self.y))

floaters = []


# ── Bullet ────────────────────────────────────────────────────────────────────
class Bullet:
    def __init__(self, x, y, vx, vy, color=CYAN, damage=1, owner="player", radius=4):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.color = color
        self.damage = damage
        self.owner = owner  # "player" or "enemy"
        self.alive = True
        self.radius = radius

    def update(self):
        self.x += self.vx
        self.y += self.vy
        if self.y < -30 or self.y > HEIGHT + 30 or self.x < -30 or self.x > WIDTH + 30:
            self.alive = False

    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.radius)
        glow = pygame.Surface((self.radius * 4, self.radius * 4), pygame.SRCALPHA)
        r, g, b = self.color
        pygame.draw.circle(glow, (r, g, b, 70), (self.radius * 2, self.radius * 2), self.radius * 2)
        surf.blit(glow, (self.x - self.radius * 2, self.y - self.radius * 2))


# ── Power-ups ─────────────────────────────────────────────────────────────────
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
        return pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def draw(self, surf):
        cfg = POWERUP_TYPES[self.kind]
        pulse_r = self.radius + math.sin(self.pulse) * 3
        pygame.draw.circle(surf, cfg["color"], (int(self.x), int(self.y)), int(pulse_r), 3)
        pygame.draw.circle(surf, cfg["color"], (int(self.x), int(self.y)), max(1, int(pulse_r) - 6))
        label = font_small.render(cfg["letter"], True, BLACK)
        surf.blit(label, (self.x - label.get_width() // 2, self.y - label.get_height() // 2))


# ── Player turret (main, player-controlled position; auto-aim/fire) ────────────
class PlayerGun:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.range = 480
        self.shoot_delay_base = 16
        self.cooldown = 0
        self.angle = -90  # pointing up by default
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

    def draw(self, surf, base_color=NEON_BLUE):
        rad = math.radians(self.angle)
        bx = self.x + math.cos(rad) * 26
        by = self.y + math.sin(rad) * 26
        pygame.draw.circle(surf, (40, 50, 70), (int(self.x), int(self.y)), 20)
        pygame.draw.circle(surf, base_color, (int(self.x), int(self.y)), 14)
        pygame.draw.line(surf, WHITE, (self.x, self.y), (bx, by), 5)


# ── AI turret (unlocked via score thresholds, fixed position around player) ────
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

    def draw(self, surf):
        rad = math.radians(self.angle)
        bx = self.x + math.cos(rad) * 20
        by = self.y + math.sin(rad) * 20
        pygame.draw.circle(surf, (50, 30, 70), (int(self.x), int(self.y)), 15)
        pygame.draw.circle(surf, PURPLE, (int(self.x), int(self.y)), 10)
        pygame.draw.line(surf, NEON_PINK, (self.x, self.y), (bx, by), 4)


# ── Base / Player state ─────────────────────────────────────────────────────────
class Base:
    """Represents the player's ground base: position, HP, guns, power-up effects."""
    GUN_SLOT_OFFSETS = [(-70, -10), (70, -10), (-110, 10), (110, 10)]  # relative to main gun

    def __init__(self):
        self.x = WIDTH // 2
        self.y = GROUND_Y - 10
        self.hp = 3
        self.max_hp = 3
        self.score = 0
        self.speed = 5
        self.main_gun = PlayerGun(self.x, self.y)
        self.ai_guns = []          # list of AITurret
        self.next_unlock_score = 200
        self.unlock_increment = 250

        self.rapid_timer = 0
        self.shield_timer = 0
        self.multi_timer = 0
        self.invincible = 0
        self.bullets = []

    def gun_count(self):
        return 1 + len(self.ai_guns)

    def move(self, keys):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x += self.speed
        self.x = max(40, min(WIDTH - 40, self.x))
        self._reposition_guns()

    def _reposition_guns(self):
        self.main_gun.x, self.main_gun.y = self.x, self.y
        for i, gun in enumerate(self.ai_guns):
            ox, oy = self.GUN_SLOT_OFFSETS[i]
            gun.x, gun.y = self.x + ox, self.y + oy

    def maybe_unlock_gun(self):
        while self.score >= self.next_unlock_score and len(self.ai_guns) < 4:
            ox, oy = self.GUN_SLOT_OFFSETS[len(self.ai_guns)]
            self.ai_guns.append(AITurret(self.x + ox, self.y + oy))
            floaters.append(FloatText(self.x, self.y - 60, "+1 AI GUN!", GOLD, life=70, vy=-1.2, size="med"))
            play("levelup")
            self.next_unlock_score += self.unlock_increment

    def add_score(self, pts):
        mult = 2 if self.multi_timer > 0 else 1
        self.score += pts * mult
        self.maybe_unlock_gun()

    def take_damage(self, amount=1):
        if self.shield_timer > 0:
            return False
        if self.invincible == 0:
            self.hp -= amount
            self.invincible = 60
            play("hit")
            return True
        return False

    def apply_powerup(self, kind):
        if kind == "health":
            self.hp = min(self.max_hp, self.hp + 1)
            floaters.append(FloatText(self.x, self.y - 40, "+1 HP", GREEN, size="med"))
        elif kind == "rapid":
            self.rapid_timer = 420  # 7 sec
            floaters.append(FloatText(self.x, self.y - 40, "RAPID FIRE!", YELLOW, size="med"))
        elif kind == "shield":
            self.shield_timer = 420
            floaters.append(FloatText(self.x, self.y - 40, "SHIELD UP!", CYAN, size="med"))
        elif kind == "multi":
            self.multi_timer = 600
            floaters.append(FloatText(self.x, self.y - 40, "SCORE x2!", GOLD, size="med"))
        play("powerup")

    def update(self, keys, enemies):
        self.move(keys)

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

    def draw(self, surf):
        # Base platform
        pygame.draw.rect(surf, (60, 70, 90), (self.x - 50, self.y + 10, 100, 14), border_radius=4)
        pygame.draw.rect(surf, (90, 100, 130), (self.x - 50, self.y + 10, 100, 5), border_radius=4)

        visible = self.invincible == 0 or (self.invincible // 5) % 2 == 0
        if visible:
            if self.shield_timer > 0:
                shield_surf = pygame.Surface((140, 140), pygame.SRCALPHA)
                alpha = 60 + int(30 * math.sin(pygame.time.get_ticks() * 0.01))
                pygame.draw.circle(shield_surf, (*CYAN, alpha), (70, 70), 65, 4)
                surf.blit(shield_surf, (self.x - 70, self.y - 70))
            self.main_gun.draw(surf)
            for gun in self.ai_guns:
                gun.draw(surf)

        for b in self.bullets:
            b.draw(surf)


# ── Enemy drones ─────────────────────────────────────────────────────────────────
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

        # Spawn from a random point along the top, or sides (descend toward ground)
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
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)

    def update(self, bullets):
        self.wobble += 0.06
        if self.kind == "swift":
            self.x += math.sin(self.wobble) * 1.5
        self.x += self.vx
        self.y += self.vy

        # Steer slowly toward center-ish once below the upper third (drone "descends on player")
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

    def hit(self, damage=1):
        self.hp -= damage
        explode(self.x, self.y, self.color, 6, speed_range=(1, 3))
        if self.hp <= 0:
            self.alive = False
            explode(self.x, self.y, self.color, 24)
            play("explosion")
            return True
        play("hit")
        return False

    def draw(self, surf):
        pts = [
            (self.x,              self.y - self.size),
            (self.x + self.size,  self.y),
            (self.x + self.size * 0.5, self.y + self.size),
            (self.x - self.size * 0.5, self.y + self.size),
            (self.x - self.size,  self.y),
        ]
        pygame.draw.polygon(surf, self.color, pts)
        pygame.draw.circle(surf, WHITE, (int(self.x), int(self.y)), max(3, self.size // 4))

        if self.max_hp > 1:
            bar_w = self.size * 2
            filled = int(bar_w * self.hp / self.max_hp)
            pygame.draw.rect(surf, (80, 0, 0), (self.x - bar_w // 2, self.y - self.size - 10, bar_w, 4))
            pygame.draw.rect(surf, GREEN, (self.x - bar_w // 2, self.y - self.size - 10, filled, 4))


# ── Boss ──────────────────────────────────────────────────────────────────────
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
        return pygame.Rect(self.x - self.w // 2, self.y - self.h // 2, self.w, self.h)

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

    def hit(self, damage=1):
        self.hp -= damage
        self.hit_flash = 6
        explode(self.x + random.randint(-60, 60), self.y + random.randint(-30, 30), ORANGE, 5, speed_range=(1, 3))
        if self.hp <= 0:
            self.alive = False
            explode(self.x, self.y, ORANGE, 80, speed_range=(2, 8))
            explode(self.x, self.y, RED, 60, speed_range=(2, 9))
            play("big_explosion")
            return True
        return False

    def draw(self, surf):
        color = WHITE if self.hit_flash > 0 else PURPLE
        pts = [
            (self.x - self.w // 2, self.y),
            (self.x - self.w // 4, self.y - self.h // 2),
            (self.x + self.w // 4, self.y - self.h // 2),
            (self.x + self.w // 2, self.y),
            (self.x + self.w // 3, self.y + self.h // 2),
            (self.x - self.w // 3, self.y + self.h // 2),
        ]
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.circle(surf, RED, (int(self.x), int(self.y)), 18)
        pygame.draw.circle(surf, WHITE, (int(self.x), int(self.y)), 8)

        bar_w = WIDTH - 200
        filled = int(bar_w * max(0, self.hp) / self.max_hp)
        pygame.draw.rect(surf, (60, 0, 0), (100, 20, bar_w, 18), border_radius=4)
        pygame.draw.rect(surf, RED, (100, 20, filled, 18), border_radius=4)
        label = font_small.render(f"BOSS  {max(0, self.hp)}/{self.max_hp}", True, WHITE)
        surf.blit(label, (100 + bar_w // 2 - label.get_width() // 2, 22))


# ── Wave management ──────────────────────────────────────────────────────────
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

    def __init__(self):
        self.wave = 1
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


# ── HUD ───────────────────────────────────────────────────────────────────────
def draw_ground(surf):
    pygame.draw.rect(surf, GROUND_DARK, (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
    pygame.draw.rect(surf, GROUND_COLOR, (0, GROUND_Y, WIDTH, 6))
    for i in range(0, WIDTH, 40):
        pygame.draw.line(surf, GROUND_DARK, (i, GROUND_Y + 6), (i + 14, HEIGHT), 2)


def draw_hud(base, wave_mgr, high_score):
    score_surf = font_med.render(f"SCORE  {base.score:06d}", True, CYAN)
    screen.blit(score_surf, (12, 12))

    hs_surf = font_small.render(f"BEST {high_score:06d}", True, (130, 190, 255))
    screen.blit(hs_surf, (12, 42))

    wave_label = "BOSS WAVE" if wave_mgr.is_boss_wave else f"WAVE {wave_mgr.wave}"
    wave_color = RED if wave_mgr.is_boss_wave else YELLOW
    wave_surf = font_med.render(wave_label, True, wave_color)
    screen.blit(wave_surf, (WIDTH // 2 - wave_surf.get_width() // 2, 12))

    for i in range(base.max_hp):
        col = GREEN if i < base.hp else (50, 50, 50)
        pygame.draw.rect(screen, col, (WIDTH - 30 - i * 28, 14, 22, 22), border_radius=4)
    hp_label = font_small.render("HP", True, WHITE)
    screen.blit(hp_label, (WIDTH - 34 - base.max_hp * 28, 17))

    gun_label = font_small.render(f"GUNS: {base.gun_count()}/5", True, PURPLE)
    screen.blit(gun_label, (WIDTH - 130, 44))

    y_off = 70
    if base.rapid_timer > 0:
        t = font_small.render(f"RAPID FIRE {base.rapid_timer // FPS + 1}s", True, YELLOW)
        screen.blit(t, (12, y_off)); y_off += 20
    if base.shield_timer > 0:
        t = font_small.render(f"SHIELD {base.shield_timer // FPS + 1}s", True, CYAN)
        screen.blit(t, (12, y_off)); y_off += 20
    if base.multi_timer > 0:
        t = font_small.render(f"SCORE x2 {base.multi_timer // FPS + 1}s", True, GOLD)
        screen.blit(t, (12, y_off)); y_off += 20

    if len(base.ai_guns) < 4:
        remain = max(0, base.next_unlock_score - base.score)
        t = font_small.render(f"Next AI gun in {remain} pts", True, (160, 160, 200))
        screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 44))


def draw_overlay(title, sub="", color=WHITE, sub2=""):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 170))
    screen.blit(overlay, (0, 0))
    t = font_xl.render(title, True, color)
    screen.blit(t, (WIDTH // 2 - t.get_width() // 2, HEIGHT // 2 - 80))
    if sub:
        s = font_med.render(sub, True, WHITE)
        screen.blit(s, (WIDTH // 2 - s.get_width() // 2, HEIGHT // 2 + 0))
    if sub2:
        s2 = font_small.render(sub2, True, (200, 200, 200))
        screen.blit(s2, (WIDTH // 2 - s2.get_width() // 2, HEIGHT // 2 + 40))


def draw_title_screen(high_score):
    screen.fill(DARK_BLUE)
    for s in stars:
        s.update(); s.draw(screen)
    draw_ground(screen)

    title = font_xl.render("STAR BLASTER", True, CYAN)
    sub_title = font_large.render("GROUND DEFENSE", True, NEON_PINK)
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 110))
    screen.blit(sub_title, (WIDTH // 2 - sub_title.get_width() // 2, 175))

    lines = [
        "A/D or ARROW KEYS - move your base",
        "Your main gun auto-aims and fires at the nearest drone",
        "Score points to unlock up to 4 AI-controlled turret guns",
        "Catch power-ups before they hit the ground",
        "Don't let drones reach the ground - you lose HP!",
        "",
        "Press ENTER or SPACE to start",
    ]
    y = 280
    for line in lines:
        col = GOLD if "ENTER" in line else WHITE
        f = font_med if "ENTER" in line else font_small
        surf = f.render(line, True, col)
        screen.blit(surf, (WIDTH // 2 - surf.get_width() // 2, y))
        y += 28

    hs = font_small.render(f"HIGH SCORE: {high_score}", True, (130, 190, 255))
    screen.blit(hs, (WIDTH // 2 - hs.get_width() // 2, y + 10))


# ── Power-up spawn logic ─────────────────────────────────────────────────────
def maybe_spawn_powerup(powerups, frame_count):
    if frame_count % 320 == 0:
        if random.random() < 0.55:
            kind = random.choice(list(POWERUP_TYPES.keys()))
            x = random.randint(60, WIDTH - 60)
            powerups.append(PowerUp(x, -20, kind))


# ── Main game ─────────────────────────────────────────────────────────────────
def main():
    high_score = load_highscore()
    state = "title"  # title | playing | wave_clear | boss_intro | game_over

    base = None
    wm = None
    powerups = []
    frame_count = 0
    wave_clear_timer = 0
    boss_intro_timer = 0

    def reset_game():
        nonlocal base, wm, powerups, frame_count
        base = Base()
        wm = WaveManager()
        powerups = []
        particles.clear()
        floaters.clear()
        frame_count = 0

    running_app = True
    while running_app:
        clock.tick(FPS)
        keys = pygame.key.get_pressed()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
                if state == "title" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    reset_game()
                    state = "playing"
                elif state == "game_over" and event.key in (pygame.K_RETURN, pygame.K_r):
                    state = "title"

        # ── Update ──
        if state == "playing":
            frame_count += 1

            targets_for_aim = list(wm.drones)
            if wm.is_boss_wave and wm.boss:
                targets_for_aim.append(wm.boss)

            base.update(keys, targets_for_aim)
            wm.update(base.bullets)

            maybe_spawn_powerup(powerups, frame_count)
            for p in powerups:
                p.update()
            powerups[:] = [p for p in powerups if p.alive]

            # Player/AI bullets vs drones/boss
            targets = list(wm.drones)
            if wm.is_boss_wave and wm.boss:
                targets.append(wm.boss)

            for b in base.bullets:
                if not b.alive or b.owner != "player":
                    continue
                for t in targets:
                    if b.alive and t.get_rect().collidepoint(b.x, b.y):
                        b.alive = False
                        killed = t.hit(b.damage)
                        if killed:
                            base.add_score(t.points)
                        break

            # Enemy bullets vs base
            for b in base.bullets:
                if b.owner == "enemy" and b.alive:
                    base_rect = pygame.Rect(base.x - 55, base.y - 25, 110, 50)
                    if base_rect.collidepoint(b.x, b.y):
                        b.alive = False
                        base.take_damage(1)

            base.bullets = [b for b in base.bullets if b.alive]

            # Drones reaching ground -> damage
            for d in wm.drones:
                if d.reached_ground:
                    explode(d.x, GROUND_Y, RED, 16)
                    base.take_damage(1)

            # Power-up collection
            base_rect = pygame.Rect(base.x - 60, base.y - 30, 120, 60)
            for p in powerups:
                if p.alive and base_rect.collidepoint(p.x, p.y):
                    p.alive = False
                    base.apply_powerup(p.kind)

            if base.hp <= 0:
                high_score = max(high_score, base.score)
                save_highscore(high_score)
                play("gameover")
                state = "game_over"

            if wm.is_wave_done():
                play("wave_clear")
                state = "wave_clear"
                wave_clear_timer = 130

        elif state == "wave_clear":
            wave_clear_timer -= 1
            if wave_clear_timer <= 0:
                wm.next_wave()
                if wm.is_boss_wave:
                    state = "boss_intro"
                    boss_intro_timer = 110
                    play("boss_warn")
                else:
                    state = "playing"

        elif state == "boss_intro":
            boss_intro_timer -= 1
            if boss_intro_timer <= 0:
                state = "playing"

        for p in particles:
            p.update()
        particles[:] = [p for p in particles if p.life > 0]
        for f in floaters:
            f.update()
        floaters[:] = [f for f in floaters if f.life > 0]

        # ── Draw ──
        if state == "title":
            draw_title_screen(high_score)
        else:
            screen.fill(DARK_BLUE)
            for s in stars:
                s.update(); s.draw(screen)
            draw_ground(screen)

            if wm:
                for d in wm.drones:
                    d.draw(screen)
                if wm.is_boss_wave and wm.boss:
                    wm.boss.draw(screen)

            for p in powerups:
                p.draw(screen)
            for pt in particles:
                pt.draw(screen)

            if base:
                base.draw(screen)
                draw_hud(base, wm, high_score)

            for f in floaters:
                f.draw(screen)

            if state == "wave_clear":
                next_wave_num = wm.wave + 1
                draw_overlay(f"WAVE {wm.wave} CLEAR!", f"Wave {next_wave_num} incoming...", YELLOW)

            if state == "boss_intro":
                draw_overlay("WARNING", "BOSS APPROACHING", RED)

            if state == "game_over":
                draw_overlay("GAME OVER", f"Score: {base.score}   High Score: {high_score}",
                              RED, "Press ENTER to return to title")

        pygame.display.flip()


if __name__ == "__main__":
    main()import pygame
import random
import math
import sys
import os

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Constants
WIDTH, HEIGHT = 800, 600
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
CYAN = (0, 255, 255)
RED = (255, 50, 50)
GREEN = (50, 255, 100)
YELLOW = (255, 220, 50)
ORANGE = (255, 150, 30)
PURPLE = (180, 80, 255)
DARK_BLUE = (5, 10, 30)
NEON_BLUE = (30, 120, 255)
NEON_PINK = (255, 30, 150)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("STAR BLASTER")
clock = pygame.time.Clock()

# Fonts
font_large = pygame.font.SysFont("consolas", 52, bold=True)
font_med = pygame.font.SysFont("consolas", 28, bold=True)
font_small = pygame.font.SysFont("consolas", 18)

# ── Stars background ──────────────────────────────────────────────────────────
class Star:
    def __init__(self):
        self.reset(random.randint(0, HEIGHT))

    def reset(self, y=0):
        self.x = random.randint(0, WIDTH)
        self.y = y
        self.speed = random.uniform(1, 4)
        self.size = random.choice([1, 1, 1, 2])
        brightness = random.randint(120, 255)
        self.color = (brightness, brightness, brightness)

    def update(self):
        self.y += self.speed
        if self.y > HEIGHT:
            self.reset()

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.size)

stars = [Star() for _ in range(120)]

# ── Particle ──────────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color, vel=None):
        self.x, self.y = x, y
        self.color = color
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1, 5)
        self.vx = math.cos(angle) * speed if vel is None else vel[0] + math.cos(angle) * 2
        self.vy = math.sin(angle) * speed if vel is None else vel[1] + math.sin(angle) * 2
        self.life = random.randint(15, 35)
        self.max_life = self.life
        self.radius = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.05
        self.life -= 1

    def draw(self, surface):
        alpha_ratio = self.life / self.max_life
        r = int(self.color[0] * alpha_ratio)
        g = int(self.color[1] * alpha_ratio)
        b = int(self.color[2] * alpha_ratio)
        if self.radius > 0:
            pygame.draw.circle(surface, (r, g, b), (int(self.x), int(self.y)), self.radius)

particles = []

def explode(x, y, color, count=25):
    for _ in range(count):
        particles.append(Particle(x, y, color))

# ── Bullet ────────────────────────────────────────────────────────────────────
class Bullet:
    def __init__(self, x, y, dy=-12, color=CYAN, damage=1):
        self.x, self.y = x, y
        self.dy = dy
        self.color = color
        self.damage = damage
        self.alive = True
        self.w, self.h = 4, 14

    def update(self):
        self.y += self.dy
        if self.y < -20 or self.y > HEIGHT + 20:
            self.alive = False

    def draw(self, surface):
        rect = pygame.Rect(self.x - self.w // 2, self.y - self.h // 2, self.w, self.h)
        pygame.draw.rect(surface, self.color, rect, border_radius=2)
        # Glow
        glow = pygame.Surface((self.w + 6, self.h + 6), pygame.SRCALPHA)
        r, g, b = self.color
        glow.fill((r, g, b, 40))
        surface.blit(glow, (self.x - self.w // 2 - 3, self.y - self.h // 2 - 3))

# ── Player ────────────────────────────────────────────────────────────────────
class Player:
    def __init__(self):
        self.w, self.h = 44, 50
        self.x = WIDTH // 2
        self.y = HEIGHT - 80
        self.speed = 6
        self.hp = 5
        self.max_hp = 5
        self.score = 0
        self.shoot_cooldown = 0
        self.shoot_delay = 14
        self.invincible = 0
        self.bullets = []
        self.thruster_anim = 0

    def get_rect(self):
        return pygame.Rect(self.x - self.w // 2, self.y - self.h // 2, self.w, self.h)

    def update(self, keys):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x += self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.y -= self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.y += self.speed

        self.x = max(self.w // 2, min(WIDTH - self.w // 2, self.x))
        self.y = max(self.h // 2, min(HEIGHT - self.h // 2, self.y))

        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

        if (keys[pygame.K_SPACE] or keys[pygame.K_z]) and self.shoot_cooldown == 0:
            self.bullets.append(Bullet(self.x - 12, self.y - 10, dy=-12, color=CYAN))
            self.bullets.append(Bullet(self.x + 12, self.y - 10, dy=-12, color=CYAN))
            self.shoot_cooldown = self.shoot_delay

        if self.invincible > 0:
            self.invincible -= 1

        self.thruster_anim = (self.thruster_anim + 1) % 10
        for b in self.bullets:
            b.update()
        self.bullets = [b for b in self.bullets if b.alive]

    def take_damage(self):
        if self.invincible == 0:
            self.hp -= 1
            self.invincible = 90
            explode(self.x, self.y, ORANGE, 20)
            return True
        return False

    def draw(self, surface):
        visible = self.invincible == 0 or (self.invincible // 5) % 2 == 0

        if visible:
            # Thruster flame
            flame_h = 12 + (self.thruster_anim % 5) * 2
            flame_colors = [YELLOW, ORANGE, RED]
            for i, fc in enumerate(flame_colors):
                fh = flame_h - i * 4
                if fh > 0:
                    pts = [
                        (self.x - 8 + i * 2, self.y + self.h // 2 - 5),
                        (self.x,              self.y + self.h // 2 + fh),
                        (self.x + 8 - i * 2, self.y + self.h // 2 - 5),
                    ]
                    pygame.draw.polygon(surface, fc, pts)

            # Ship body
            body_pts = [
                (self.x,              self.y - self.h // 2),
                (self.x + self.w // 2, self.y + self.h // 2),
                (self.x,              self.y + self.h // 4),
                (self.x - self.w // 2, self.y + self.h // 2),
            ]
            pygame.draw.polygon(surface, NEON_BLUE, body_pts)

            # Cockpit
            pygame.draw.ellipse(surface, CYAN,
                (self.x - 9, self.y - 16, 18, 22))

            # Wings
            wing_l = [(self.x - 16, self.y + 10), (self.x - self.w // 2 - 8, self.y + self.h // 2),
                      (self.x - 8, self.y + 5)]
            wing_r = [(self.x + 16, self.y + 10), (self.x + self.w // 2 + 8, self.y + self.h // 2),
                      (self.x + 8, self.y + 5)]
            pygame.draw.polygon(surface, PURPLE, wing_l)
            pygame.draw.polygon(surface, PURPLE, wing_r)

        for b in self.bullets:
            b.draw(surface)

# ── Enemy ─────────────────────────────────────────────────────────────────────
class Enemy:
    TYPES = {
        "grunt":  {"hp": 1, "speed": 2.0, "points": 10,  "color": RED,    "size": (32, 28), "shoot_rate": 0},
        "tank":   {"hp": 3, "speed": 1.2, "points": 30,  "color": ORANGE, "size": (40, 35), "shoot_rate": 0},
        "speeder":{"hp": 1, "speed": 3.5, "points": 20,  "color": NEON_PINK, "size": (28, 24), "shoot_rate": 0},
        "shooter":{"hp": 2, "speed": 1.5, "points": 25,  "color": PURPLE, "size": (34, 30), "shoot_rate": 80},
    }

    def __init__(self, kind="grunt"):
        cfg = self.TYPES[kind]
        self.kind = kind
        self.hp = cfg["hp"]
        self.max_hp = cfg["hp"]
        self.speed = cfg["speed"]
        self.points = cfg["points"]
        self.color = cfg["color"]
        self.w, self.h = cfg["size"]
        self.shoot_rate = cfg["shoot_rate"]
        self.shoot_timer = random.randint(0, self.shoot_rate) if self.shoot_rate else 0
        self.x = random.randint(self.w // 2, WIDTH - self.w // 2)
        self.y = -self.h
        self.alive = True
        self.wobble = random.uniform(0, math.pi * 2)
        self.bullets = []

    def get_rect(self):
        return pygame.Rect(self.x - self.w // 2, self.y - self.h // 2, self.w, self.h)

    def update(self):
        self.y += self.speed
        self.wobble += 0.05
        if self.kind == "speeder":
            self.x += math.sin(self.wobble) * 2.5

        if self.shoot_rate:
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                self.bullets.append(Bullet(self.x, self.y + self.h // 2, dy=5, color=RED, damage=1))
                self.shoot_timer = self.shoot_rate

        for b in self.bullets:
            b.update()
        self.bullets = [b for b in self.bullets if b.alive]

        if self.y > HEIGHT + self.h:
            self.alive = False

    def hit(self, damage=1):
        self.hp -= damage
        explode(self.x, self.y, self.color, 8)
        if self.hp <= 0:
            self.alive = False
            explode(self.x, self.y, self.color, 30)
            return True  # killed
        return False

    def draw(self, surface):
        # Body
        pts = [
            (self.x,              self.y - self.h // 2),
            (self.x + self.w // 2, self.y),
            (self.x + self.w // 3, self.y + self.h // 2),
            (self.x - self.w // 3, self.y + self.h // 2),
            (self.x - self.w // 2, self.y),
        ]
        pygame.draw.polygon(surface, self.color, pts)
        # Core
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), 6)

        # HP bar (for multi-hp enemies)
        if self.max_hp > 1:
            bar_w = self.w
            filled = int(bar_w * self.hp / self.max_hp)
            pygame.draw.rect(surface, (80, 0, 0),   (self.x - bar_w // 2, self.y - self.h // 2 - 8, bar_w, 5))
            pygame.draw.rect(surface, GREEN,         (self.x - bar_w // 2, self.y - self.h // 2 - 8, filled, 5))

        for b in self.bullets:
            b.draw(surface)

# ── HUD ───────────────────────────────────────────────────────────────────────
def draw_hud(player, wave, high_score):
    # Score
    score_surf = font_med.render(f"SCORE  {player.score:06d}", True, CYAN)
    screen.blit(score_surf, (10, 10))

    # High score
    hs_surf = font_small.render(f"BEST {high_score:06d}", True, (120, 200, 255))
    screen.blit(hs_surf, (10, 42))

    # Wave
    wave_surf = font_med.render(f"WAVE {wave}", True, YELLOW)
    screen.blit(wave_surf, (WIDTH // 2 - wave_surf.get_width() // 2, 10))

    # HP
    for i in range(player.max_hp):
        col = GREEN if i < player.hp else (50, 50, 50)
        pygame.draw.rect(screen, col, (WIDTH - 30 - i * 28, 12, 22, 22), border_radius=4)

    label = font_small.render("HP", True, WHITE)
    screen.blit(label, (WIDTH - 30 - player.max_hp * 28 - 28, 15))

def draw_overlay(text, sub="", color=WHITE):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    screen.blit(overlay, (0, 0))
    t = font_large.render(text, True, color)
    screen.blit(t, (WIDTH // 2 - t.get_width() // 2, HEIGHT // 2 - 60))
    if sub:
        s = font_med.render(sub, True, WHITE)
        screen.blit(s, (WIDTH // 2 - s.get_width() // 2, HEIGHT // 2 + 20))

# ── Wave spawner ──────────────────────────────────────────────────────────────
def get_wave_config(wave):
    configs = []
    base = 5 + wave * 3
    configs += [("grunt", base)]
    if wave >= 2:
        configs += [("speeder", wave * 2)]
    if wave >= 3:
        configs += [("tank", wave)]
    if wave >= 4:
        configs += [("shooter", wave)]
    return configs

class WaveManager:
    def __init__(self):
        self.wave = 1
        self.spawn_queue = []
        self.spawn_timer = 0
        self.spawn_delay = 50
        self.enemies = []
        self._load_wave()

    def _load_wave(self):
        self.spawn_queue = []
        for kind, count in get_wave_config(self.wave):
            self.spawn_queue += [kind] * count
        random.shuffle(self.spawn_queue)

    def update(self):
        self.spawn_timer -= 1
        if self.spawn_timer <= 0 and self.spawn_queue:
            self.enemies.append(Enemy(self.spawn_queue.pop(0)))
            self.spawn_timer = self.spawn_delay

        for e in self.enemies:
            e.update()
        self.enemies = [e for e in self.enemies if e.alive]

    def is_wave_done(self):
        return not self.spawn_queue and not self.enemies

    def next_wave(self):
        self.wave += 1
        self._load_wave()

# ── Main game loop ────────────────────────────────────────────────────────────
def main():
    high_score = 0

    while True:  # game restart loop
        player = Player()
        wm = WaveManager()
        particles.clear()
        game_state = "playing"  # playing | wave_clear | game_over
        wave_clear_timer = 0

        running = True
        while running:
            clock.tick(FPS)
            keys = pygame.key.get_pressed()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()
                    if game_state == "game_over" and event.key in (pygame.K_RETURN, pygame.K_r):
                        running = False  # restart

            # ── Update ──
            if game_state == "playing":
                player.update(keys)
                wm.update()

                # Bullet ↔ enemy collision
                for e in wm.enemies:
                    for b in player.bullets:
                        if b.alive and e.get_rect().colliderect(
                                pygame.Rect(b.x - 2, b.y - 7, 4, 14)):
                            b.alive = False
                            killed = e.hit(b.damage)
                            if killed:
                                player.score += e.points

                    # Enemy bullets ↔ player
                    for b in e.bullets:
                        if b.alive and player.get_rect().colliderect(
                                pygame.Rect(b.x - 2, b.y - 7, 4, 14)):
                            b.alive = False
                            player.take_damage()

                    # Enemy body ↔ player
                    if e.get_rect().colliderect(player.get_rect()):
                        player.take_damage()

                if player.hp <= 0:
                    high_score = max(high_score, player.score)
                    game_state = "game_over"

                if wm.is_wave_done():
                    game_state = "wave_clear"
                    wave_clear_timer = 120

            elif game_state == "wave_clear":
                wave_clear_timer -= 1
                if wave_clear_timer <= 0:
                    wm.next_wave()
                    game_state = "playing"

            # Update particles
            for p in particles:
                p.update()
            particles[:] = [p for p in particles if p.life > 0]

            # ── Draw ──
            screen.fill(DARK_BLUE)
            for s in stars:
                s.update()
                s.draw(screen)

            for p in particles:
                p.draw(screen)

            for e in wm.enemies:
                e.draw(screen)

            player.draw(screen)
            draw_hud(player, wm.wave, high_score)

            if game_state == "wave_clear":
                draw_overlay(f"WAVE {wm.wave} CLEAR!", "Next wave incoming...", YELLOW)

            if game_state == "game_over":
                draw_overlay("GAME OVER", f"Score: {player.score}   Press R to restart", RED)

            pygame.display.flip()

if __name__ == "__main__":
    main()