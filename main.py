import pygame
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