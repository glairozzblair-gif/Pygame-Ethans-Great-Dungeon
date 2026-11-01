"""Ethan's Great Dungeon - Enhanced Edition.

A pure-Python (Pygame only) arena platformer.  Survive the fireballs,
collect gems, grab shields and beat your best score.

Controls
--------
A / D or LEFT / RIGHT : move
SPACE                 : jump (hold for a higher jump)
SHIFT                 : dash (brief invincibility)
E                     : pause / resume
R                     : restart
M                     : mute / unmute
C                     : toggle hitboxes
ESC                   : back to menu / quit from the menu
"""

import json
import math
import os
import random
import sys
from array import array

import pygame

# ---------------------------------------------------------------------------
# Setup / constants
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

WIDTH = 780
HEIGHT = 600
FPS = 60

GROUND_HEIGHT = 137
GROUND_TOP = HEIGHT - GROUND_HEIGHT

# Physics values are in pixels per second.
GRAVITY = 3600.0
JUMP_VELOCITY = -1250.0
MAX_FALL_SPEED = 1500.0
PLAYER_SPEED = 320.0
COYOTE_TIME = 0.10
JUMP_BUFFER = 0.12
DASH_SPEED = 900.0
DASH_TIME = 0.16
DASH_COOLDOWN = 1.0

# Difficulty ramp.
BULLET_BASE_SPEED = 300.0
BULLET_ACCEL = 9.0
BULLET_MAX_SPEED = 780.0
SPAWN_BASE_INTERVAL = 1.5
SPAWN_MIN_INTERVAL = 0.55
WARNING_TIME = 0.35

SAVE_PATH = os.path.join(BASE_DIR, "savegame.json")
DEFAULT_SAVE = {
    "high_score": 0,
    "best_time": 0,
    "total_gems": 0,
    "muted": False,
}

MENU_MUSIC = "Audio/Start Menu Music.flac"
GAME_MUSIC = "Audio/Game Music.flac"
DEATH_MUSIC = "Audio/Death Music.flac"

WHITE = (245, 245, 245)
GOLD = (255, 215, 0)
RED = (240, 80, 80)
CYAN = (120, 225, 255)
GREEN = (120, 255, 170)
DIM = (190, 198, 214)

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def clamp(value, low, high):
    return max(low, min(high, value))


def load_save():
    data = dict(DEFAULT_SAVE)
    try:
        with open(SAVE_PATH, "r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if isinstance(loaded, dict):
            for key in DEFAULT_SAVE:
                if key in loaded:
                    data[key] = loaded[key]
    except (OSError, ValueError):
        pass

    # Keep a corrupted or hand-edited save file from breaking the game.
    try:
        data["high_score"] = max(0, int(data.get("high_score", 0) or 0))
    except (TypeError, ValueError):
        data["high_score"] = 0
    try:
        data["best_time"] = max(0, int(data.get("best_time", 0) or 0))
    except (TypeError, ValueError):
        data["best_time"] = 0
    try:
        data["total_gems"] = max(0, int(data.get("total_gems", 0) or 0))
    except (TypeError, ValueError):
        data["total_gems"] = 0
    data["muted"] = bool(data.get("muted", False))
    return data


def write_save(data):
    try:
        with open(SAVE_PATH, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
    except OSError:
        pass


def draw_text(surface, text, font, color, pos, anchor="topleft", shadow=True, alpha=255):
    """Render text with an optional drop shadow and alpha."""
    image = font.render(text, True, color)
    if alpha < 255:
        image = image.copy()
        image.set_alpha(alpha)
    rect = image.get_rect()
    setattr(rect, anchor, pos)

    if shadow:
        shadow_image = font.render(text, True, (0, 0, 0))
        if alpha < 255:
            shadow_image = shadow_image.copy()
            shadow_image.set_alpha(alpha)
        shadow_rect = shadow_image.get_rect()
        setattr(shadow_rect, anchor, (pos[0] + 2, pos[1] + 2))
        surface.blit(shadow_image, shadow_rect)

    surface.blit(image, rect)
    return rect


def scale_frames(frames, scale):
    return [
        pygame.transform.smoothscale(
            frame,
            (max(1, int(frame.get_width() * scale)), max(1, int(frame.get_height() * scale))),
        )
        for frame in frames
    ]


def rotate_frames(frames, angle):
    return [pygame.transform.rotate(frame, angle) for frame in frames]


def flip_frames(frames):
    return [pygame.transform.flip(frame, True, False) for frame in frames]


class NullSound:
    """Stand-in used when audio is unavailable (e.g. headless machines)."""

    def play(self, *args, **kwargs):
        return None

    def set_volume(self, *args, **kwargs):
        return None

    def stop(self):
        return None


def synth_sound(notes, waveform="sine", volume=0.75):
    """Build a tiny sound effect with only the standard library.

    This keeps the project dependency-free: no numpy, no extra sound files.
    """
    info = pygame.mixer.get_init()
    if not info:
        return NullSound()
    rate, size, channels = info
    if size != -16:
        return NullSound()

    samples = array("h")
    for freq, duration in notes:
        count = max(1, int(rate * duration))
        attack_len = max(1, int(rate * 0.004))
        release_len = max(1, int(rate * 0.030))
        for index in range(count):
            moment = index / rate
            attack = min(1.0, index / attack_len)
            release = min(1.0, (count - index) / release_len)
            envelope = attack * release
            if waveform == "square":
                raw = 0.70 if math.sin(2 * math.pi * freq * moment) >= 0 else -0.70
                raw += 0.20 * math.sin(2 * math.pi * freq * 2 * moment)
            else:
                raw = math.sin(2 * math.pi * freq * moment)
            value = int(clamp(raw * envelope * volume, -1.0, 1.0) * 32767)
            for _ in range(channels):
                samples.append(value)

    try:
        return pygame.mixer.Sound(buffer=samples.tobytes())
    except pygame.error:
        return NullSound()


# ---------------------------------------------------------------------------
# Pygame / assets
# ---------------------------------------------------------------------------

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()

SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ethan's Great Dungeon")
CLOCK = pygame.time.Clock()

TITLE_FONT = pygame.font.Font("Font/Title.ttf", 50)
START_FONT = pygame.font.Font("Font/Minecraft.ttf", 40)
HUD_FONT = pygame.font.Font("Font/Minecraft.ttf", 24)
SMALL_FONT = pygame.font.Font("Font/Minecraft.ttf", 18)
DEATH_FONT = pygame.font.Font("Font/Minecraft.ttf", 72)

START_SURFACE = pygame.image.load("Graphics/Start_Screen.jpg").convert()
START_SURFACE = pygame.transform.smoothscale(START_SURFACE, (WIDTH, HEIGHT))

DEATH_SURFACE = pygame.image.load("Graphics/Death_screen.png").convert_alpha()
DEATH_SURFACE = pygame.transform.smoothscale(DEATH_SURFACE, (WIDTH, HEIGHT))

DUNGEON_SURFACE = pygame.image.load("Graphics/Dungeon.png").convert_alpha()
DUNGEON_SURFACE = pygame.transform.smoothscale(DUNGEON_SURFACE, (WIDTH, 470))

GROUND_SURFACE = pygame.image.load("Graphics/New_Ground.jpg").convert()
GROUND_SURFACE = pygame.transform.smoothscale(GROUND_SURFACE, (WIDTH, GROUND_HEIGHT))
GROUND_RECT = GROUND_SURFACE.get_rect(bottomleft=(0, HEIGHT))

PLATFORM_DATA = [
    ("Graphics/Platform1.png", (180, 370)),
    ("Graphics/Platform2.png", (405, 195)),
    ("Graphics/Platform3.png", (655, 370)),
]

PLATFORMS = []
for path, position in PLATFORM_DATA:
    surface = pygame.image.load(path).convert_alpha()
    surface = pygame.transform.smoothscale(surface, (200, 95))
    PLATFORMS.append((surface, surface.get_rect(midbottom=position)))
PLATFORM_RECTS = [rect for _surface, rect in PLATFORMS]

PLAYER_SCALE = 0.95


def load_player_frames(names):
    frames = [pygame.image.load(name).convert_alpha() for name in names]
    return scale_frames(frames, PLAYER_SCALE)


PLAYER_FRAMES = {
    "idle": load_player_frames(["Player/idle0.png", "Player/idle1.png", "Player/idle2.png"]),
    "run": load_player_frames([f"Player/newrun{i}.png" for i in range(8)]),
    "jump": load_player_frames([f"Player/jump{i}.png" for i in range(4)]),
}

PROJECTILE_SCALE = 1.8
RIGHT_FRAMES = scale_frames(
    [pygame.image.load(f"NPCs/Projectile_right{i}.png").convert_alpha() for i in range(1, 5)],
    PROJECTILE_SCALE,
)
LEFT_FRAMES = scale_frames(
    [pygame.image.load(f"NPCs/Projectile_left{i}.png").convert_alpha() for i in range(1, 5)],
    PROJECTILE_SCALE,
)

BULLET_FRAMES = {
    "right": RIGHT_FRAMES,
    "left": LEFT_FRAMES,
    "up": rotate_frames(RIGHT_FRAMES, 90),
    "down": rotate_frames(RIGHT_FRAMES, -90),
    "up_right": rotate_frames(RIGHT_FRAMES, 45),
    "down_right": rotate_frames(RIGHT_FRAMES, -45),
    "up_left": rotate_frames(LEFT_FRAMES, -45),
    "down_left": rotate_frames(LEFT_FRAMES, 45),
}

GEM_SPOTS = [
    (90, 420), (250, 420), (390, 420), (530, 420), (690, 420),
    (180, 235), (405, 235), (655, 235),
    (120, 150), (300, 150), (500, 150), (690, 150),
    (300, 310), (520, 310),
]


# ---------------------------------------------------------------------------
# Audio manager
# ---------------------------------------------------------------------------


class Audio:
    MUSIC_VOLUME = 0.12

    def __init__(self, save):
        self.muted = bool(save.get("muted", False))
        self.track = None
        self.base_volumes = {
            "jump": 0.05,
            "fireball": 0.08,
            "death": 0.60,
            "gem": 0.22,
            "shield": 0.28,
            "dash": 0.12,
            "shield_break": 0.30,
        }
        self.sounds = {}

        loaders = {
            "jump": lambda: pygame.mixer.Sound("Audio/Jump Sound.mp3"),
            "fireball": lambda: pygame.mixer.Sound("Audio/Fireball.mp3"),
            "death": lambda: pygame.mixer.Sound("Audio/Death Sound.mp3"),
            "gem": lambda: synth_sound(
                [(880, 0.05), (1175, 0.06), (1568, 0.09)], waveform="sine"
            ),
            "shield": lambda: synth_sound(
                [(523, 0.05), (659, 0.05), (784, 0.05), (1047, 0.12)], waveform="sine"
            ),
            "dash": lambda: synth_sound(
                [(700, 0.04), (520, 0.04), (340, 0.06)], waveform="square"
            ),
            "shield_break": lambda: synth_sound(
                [(420, 0.05), (300, 0.05), (180, 0.09)], waveform="square"
            ),
        }

        for name, loader in loaders.items():
            try:
                self.sounds[name] = loader()
            except (pygame.error, OSError):
                self.sounds[name] = NullSound()

        self.apply_volumes()

    def apply_volumes(self):
        for name, sound in self.sounds.items():
            sound.set_volume(0.0 if self.muted else self.base_volumes.get(name, 0.2))
        try:
            pygame.mixer.music.set_volume(0.0 if self.muted else self.MUSIC_VOLUME)
        except pygame.error:
            pass

    def play(self, name):
        if self.muted:
            return
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def play_music(self, path, force=False):
        if self.track == path and not force:
            return
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.0 if self.muted else self.MUSIC_VOLUME)
            pygame.mixer.music.play(-1)
            self.track = path
        except (pygame.error, OSError):
            self.track = None

    def stop_music(self):
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
        self.track = None

    def pause_music(self):
        try:
            pygame.mixer.music.pause()
        except pygame.error:
            pass

    def unpause_music(self):
        try:
            pygame.mixer.music.unpause()
        except pygame.error:
            pass

    def toggle_mute(self):
        self.muted = not self.muted
        self.apply_volumes()
        return self.muted


# ---------------------------------------------------------------------------
# Visual effects
# ---------------------------------------------------------------------------


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "gravity", "drag")

    def __init__(self, x, y, vx, vy, life, color, size, gravity=0.0, drag=0.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size
        self.gravity = gravity
        self.drag = drag

    def update(self, dt):
        self.life -= dt
        self.vy += self.gravity * dt
        if self.drag:
            self.vx *= max(0.0, 1.0 - self.drag * dt)
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface):
        if self.life <= 0:
            return
        ratio = max(0.0, self.life / self.max_life)
        red, green, blue = self.color
        alpha = int(255 * ratio)
        radius = max(1, int(self.size * (0.4 + 0.6 * ratio)))
        pygame.draw.circle(surface, (red, green, blue, alpha), (int(self.x), int(self.y)), radius)


class FloatingText:
    __slots__ = ("text", "x", "y", "color", "font", "life", "max_life", "vy")

    def __init__(self, text, x, y, color, font, life=0.9):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.font = font
        self.life = life
        self.max_life = life
        self.vy = -42.0

    def update(self, dt):
        self.life -= dt
        self.y += self.vy * dt

    def draw(self, surface):
        if self.life <= 0:
            return
        ratio = max(0.0, self.life / self.max_life)
        image = self.font.render(self.text, True, self.color).copy()
        image.set_alpha(int(255 * ratio))
        surface.blit(image, image.get_rect(center=(int(self.x), int(self.y))))


class Gem:
    __slots__ = ("x", "y", "base_y", "kind", "phase", "life", "max_life", "radius", "rect", "angle")

    def __init__(self, x, y, kind="gem"):
        self.x = x
        self.y = y
        self.base_y = y
        self.kind = kind
        self.phase = random.uniform(0.0, math.tau)
        self.life = 9.0 if kind == "gem" else 12.0
        self.max_life = self.life
        self.radius = 13 if kind == "gem" else 16
        self.rect = pygame.Rect(0, 0, self.radius * 2, self.radius * 2)
        self.rect.center = (x, y)
        self.angle = random.uniform(0.0, 90.0)

    def update(self, dt, time_now):
        self.life -= dt
        self.phase += dt * 2.2
        self.angle += dt * 75.0
        self.y = self.base_y + math.sin(self.phase) * 7.0
        self.rect.center = (int(self.x), int(self.y))

    def draw(self, surface, time_now):
        if self.life < 2.0 and int(self.life * 8) % 2 == 0:
            return

        center_x = int(self.x)
        center_y = int(self.y)
        radius = self.radius

        if self.kind == "gem":
            pulse = 1.0 + 0.12 * math.sin(time_now * 5.0)
            pygame.draw.circle(
                surface, (255, 200, 40, 32), (center_x, center_y), int((radius + 8) * pulse)
            )
            points = []
            for index in range(4):
                angle = math.radians(self.angle + index * 90)
                points.append(
                    (
                        int(center_x + math.cos(angle) * radius),
                        int(center_y + math.sin(angle) * radius * 1.15),
                    )
                )
            pygame.draw.polygon(surface, (255, 205, 40, 235), points)
            pygame.draw.polygon(surface, (255, 255, 220, 255), points, 2)
            pygame.draw.circle(surface, (255, 255, 255, 200), (center_x - 3, center_y - 4), 2)
        else:
            pygame.draw.circle(surface, (80, 200, 255, 38), (center_x, center_y), radius + 9)
            pygame.draw.circle(surface, (120, 225, 255, 220), (center_x, center_y), radius, 2)
            pygame.draw.circle(surface, (160, 240, 255, 90), (center_x, center_y), radius - 5)
            pygame.draw.line(
                surface, (210, 250, 255, 235), (center_x - 7, center_y), (center_x + 7, center_y), 2
            )
            pygame.draw.line(
                surface, (210, 250, 255, 235), (center_x, center_y - 7), (center_x, center_y + 7), 2
            )


class Bullet:
    __slots__ = ("frames", "rect", "vx", "vy", "anim")

    def __init__(self, frames, center, vx, vy):
        self.frames = frames
        self.rect = frames[0].get_rect(center=center)
        self.vx = vx
        self.vy = vy
        self.anim = 0.0

    @property
    def hit_rect(self):
        return self.rect.inflate(-int(self.rect.width * 0.45), -int(self.rect.height * 0.45))

    @property
    def alive(self):
        return (
            -180 < self.rect.centerx < WIDTH + 180
            and -180 < self.rect.centery < HEIGHT + 180
        )

    def update(self, dt):
        self.rect.x += int(round(self.vx * dt))
        self.rect.y += int(round(self.vy * dt))
        self.anim += dt * 12.0

    def draw(self, surface):
        frame = self.frames[int(self.anim) % len(self.frames)]
        surface.blit(frame, self.rect)


class SpawnWarning:
    __slots__ = ("spec", "timer", "total")

    def __init__(self, spec, delay=WARNING_TIME):
        self.spec = spec
        self.timer = delay
        self.total = delay

    def draw(self, surface, time_now):
        pulse = 0.5 + 0.5 * math.sin(time_now * 20.0)
        alpha = int(90 + 130 * pulse)
        x, y = self.spec["warn_pos"]
        vx, vy = self.spec["vx"], self.spec["vy"]
        magnitude = math.hypot(vx, vy) or 1.0
        unit_x, unit_y = vx / magnitude, vy / magnitude

        radius = 12 + int(4 * pulse)
        pygame.draw.circle(surface, (255, 80, 70, alpha // 4), (int(x), int(y)), radius)
        pygame.draw.circle(surface, (255, 120, 90, alpha), (int(x), int(y)), radius, 2)

        tip = (x + unit_x * 22, y + unit_y * 22)
        left = (x + unit_x * 7 - unit_y * 9, y + unit_y * 7 + unit_x * 9)
        right = (x + unit_x * 7 + unit_y * 9, y + unit_y * 7 - unit_x * 9)
        pygame.draw.polygon(
            surface,
            (255, 110, 80, alpha),
            [(int(tip[0]), int(tip[1])), (int(left[0]), int(left[1])), (int(right[0]), int(right[1]))],
        )


# ---------------------------------------------------------------------------
# Player
# ---------------------------------------------------------------------------


class Player:
    def __init__(self, frames):
        self.sets = {
            "idle": frames["idle"],
            "run": frames["run"],
            "jump": frames["jump"],
        }
        self.flipped = {
            name: flip_frames(frames) for name, frames in self.sets.items()
        }
        self.rect = self.sets["idle"][0].get_rect(midbottom=(80, GROUND_TOP))
        self.image = self.sets["idle"][0]
        self.reset()

    def reset(self):
        self.rect.midbottom = (80, GROUND_TOP)
        self.vy = 0.0
        self.facing = 1
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.dash_dir = 1
        self.invuln = 0.0
        self.shield = False
        self.anim_time = 0.0
        self.on_ground = True
        self.trail_timer = 0.0
        self.image = self.sets["idle"][0]

    @property
    def hitbox(self):
        return self.rect.inflate(-18, -12)

    def request_jump(self):
        self.jump_buffer = JUMP_BUFFER

    def request_dash(self):
        if self.dash_cd <= 0.0 and self.dash_timer <= 0.0:
            self.dash_timer = DASH_TIME
            self.dash_cd = DASH_COOLDOWN
            self.dash_dir = self.facing
            self.invuln = max(self.invuln, DASH_TIME + 0.06)
            return True
        return False

    def update(self, dt, keys, platforms, ground_top, dash_trail=None):
        jumped = False

        move = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move += 1
        if move:
            self.facing = move

        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        self.coyote = max(0.0, self.coyote - dt)
        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.invuln = max(0.0, self.invuln - dt)

        if self.dash_timer > 0.0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            velocity_x = self.dash_dir * DASH_SPEED
            self.vy = 0.0
            self.invuln = max(self.invuln, 0.02)
            self.trail_timer -= dt
            if dash_trail and self.trail_timer <= 0.0:
                dash_trail()
                self.trail_timer = 0.018
        else:
            velocity_x = move * PLAYER_SPEED
            self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)
            # Variable jump height: releasing SPACE early cuts the jump.
            if self.vy < 0.0 and not keys[pygame.K_SPACE]:
                self.vy += GRAVITY * 0.9 * dt

        if self.jump_buffer > 0.0 and self.coyote > 0.0 and self.dash_timer <= 0.0:
            self.vy = JUMP_VELOCITY
            self.jump_buffer = 0.0
            self.coyote = 0.0
            jumped = True

        # Horizontal movement.  Floating platforms are one-way, so they do
        # not block horizontal movement.
        self.rect.x += int(round(velocity_x * dt))
        self.rect.left = max(0, self.rect.left)
        self.rect.right = min(WIDTH, self.rect.right)

        # Vertical movement and platform/ground collision.  Platforms can be
        # jumped through from below and are only solid when landing on top.
        self.on_ground = False
        previous_bottom = self.rect.bottom
        self.rect.y += int(round(self.vy * dt))
        for platform in platforms:
            if (
                self.vy > 0.0
                and previous_bottom <= platform.top
                and self.rect.colliderect(platform)
            ):
                self.rect.bottom = platform.top
                self.vy = 0.0
                self.on_ground = True

        if self.rect.bottom >= ground_top:
            self.rect.bottom = ground_top
            self.vy = 0.0
            self.on_ground = True

        if self.on_ground:
            self.coyote = COYOTE_TIME

        # Animation.
        self.anim_time += dt
        if self.dash_timer > 0.0:
            name, animation_speed = "run", 22
        elif not self.on_ground:
            name, animation_speed = "jump", 9
        elif move:
            name, animation_speed = "run", 12
        else:
            name, animation_speed = "idle", 5

        frames = self.flipped[name] if self.facing < 0 else self.sets[name]
        self.image = frames[int(self.anim_time * animation_speed) % len(frames)]
        return jumped


# ---------------------------------------------------------------------------
# Game
# ---------------------------------------------------------------------------


class Game:
    def __init__(self):
        self.scene = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.back_fx = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.fx = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

        self.save = load_save()
        self.audio = Audio(self.save)
        self.player = Player(PLAYER_FRAMES)

        self.state = "menu"
        self.high_score = int(self.save["high_score"])
        self.best_time = int(self.save["best_time"])

        self.bullets = []
        self.warnings = []
        self.gems = []
        self.particles = []
        self.texts = []

        self.play_time = 0.0
        self.score = 0.0
        self.run_gems = 0

        self.spawn_timer = 1.0
        self.gem_timer = 1.5
        self.shield_timer = random.uniform(14.0, 20.0)
        self.death_timer = 0.0
        self.death_music_started = False
        self.new_high = False
        self.shake = 0.0
        self.show_collisions = False

        self.menu_time = 0.0
        self.menu_ember_timer = 0.0

        self.audio.play_music(MENU_MUSIC, force=True)

    # -- lifecycle ---------------------------------------------------------

    def start_run(self):
        if self.state in ("playing", "paused", "dying"):
            self.commit_run()

        self.state = "playing"
        self.player.reset()
        self.bullets.clear()
        self.warnings.clear()
        self.gems.clear()
        self.particles.clear()
        self.texts.clear()

        self.play_time = 0.0
        self.score = 0.0
        self.run_gems = 0
        self.spawn_timer = 1.0
        self.gem_timer = 1.5
        self.shield_timer = random.uniform(14.0, 20.0)
        self.death_timer = 0.0
        self.death_music_started = False
        self.new_high = False
        self.shake = 0.0

        self.audio.play_music(GAME_MUSIC, force=True)

    def to_menu(self):
        if self.state in ("playing", "paused", "dying", "dead"):
            self.commit_run()

        self.state = "menu"
        self.player.reset()
        self.bullets.clear()
        self.warnings.clear()
        self.gems.clear()
        self.texts.clear()
        self.particles.clear()

        self.play_time = 0.0
        self.score = 0.0
        self.run_gems = 0
        self.shake = 0.0
        self.new_high = False
        self.menu_time = 0.0
        self.menu_ember_timer = 0.0

        self.audio.stop_music()
        self.audio.play_music(MENU_MUSIC, force=True)

    def commit_run(self):
        self.save["high_score"] = max(int(self.save["high_score"]), int(self.score))
        self.save["best_time"] = max(int(self.save["best_time"]), int(self.play_time))
        self.high_score = int(self.save["high_score"])
        self.best_time = int(self.save["best_time"])
        write_save(self.save)

    def shutdown(self):
        if self.state in ("playing", "paused", "dying"):
            self.commit_run()
        self.save["muted"] = self.audio.muted
        write_save(self.save)
        self.audio.stop_music()
        pygame.quit()

    # -- events ------------------------------------------------------------

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type != pygame.KEYDOWN:
            return True

        key = event.key

        if key == pygame.K_m:
            self.audio.toggle_mute()
            self.save["muted"] = self.audio.muted
            write_save(self.save)
            return True

        if key == pygame.K_c:
            self.show_collisions = not self.show_collisions
            return True

        if key == pygame.K_ESCAPE:
            if self.state == "menu":
                return False
            self.to_menu()
            return True

        if key == pygame.K_r:
            self.start_run()
            return True

        if key == pygame.K_e:
            if self.state in ("playing", "paused"):
                self.toggle_pause()
            return True

        if key == pygame.K_SPACE:
            if self.state == "menu":
                self.start_run()
            elif self.state == "dead" and self.death_timer > 1.0:
                self.start_run()
            elif self.state == "playing":
                self.player.request_jump()
            return True

        if key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
            if self.state == "playing" and self.player.request_dash():
                self.audio.play("dash")
            return True

        if key == pygame.K_RETURN:
            if self.state in ("menu", "dead"):
                self.start_run()
            return True

        return True

    def toggle_pause(self):
        if self.state == "playing":
            self.state = "paused"
            self.audio.pause_music()
        elif self.state == "paused":
            self.state = "playing"
            self.audio.unpause_music()

    # -- update ------------------------------------------------------------

    def update(self, dt):
        if self.state == "paused":
            return

        self.update_effects(dt)
        self.update_shake(dt)

        if self.state == "menu":
            self.update_menu(dt)
        elif self.state == "dying":
            self.death_timer += dt
            if self.death_timer >= 0.8:
                self.state = "dead"
        elif self.state == "dead":
            self.death_timer += dt
            if not self.death_music_started and self.death_timer >= 2.0:
                self.audio.play_music(DEATH_MUSIC, force=True)
                self.death_music_started = True
        elif self.state == "playing":
            self.update_play(dt)

    def update_play(self, dt):
        self.play_time += dt
        self.score += dt * 10.0

        keys = pygame.key.get_pressed()
        jumped = self.player.update(dt, keys, PLATFORM_RECTS, GROUND_TOP, self.dash_trail)
        if jumped:
            self.audio.play("jump")

        # Schedule a new wave.
        self.spawn_timer -= dt
        if self.spawn_timer <= 0.0:
            for spec in self.make_spawn_wave():
                self.warnings.append(SpawnWarning(spec))
            interval = max(
                SPAWN_MIN_INTERVAL,
                SPAWN_BASE_INTERVAL - self.play_time * 0.012,
            )
            self.spawn_timer = interval * random.uniform(0.85, 1.15)

        # Turn warnings into real bullets.
        remaining_warnings = []
        for warning in self.warnings:
            warning.timer -= dt
            if warning.timer <= 0.0:
                spec = warning.spec
                self.bullets.append(
                    Bullet(spec["frames"], spec["center"], spec["vx"], spec["vy"])
                )
                self.audio.play("fireball")
            else:
                remaining_warnings.append(warning)
        self.warnings = remaining_warnings

        # Bullets.
        for bullet in self.bullets:
            bullet.update(dt)
        self.bullets = [bullet for bullet in self.bullets if bullet.alive]

        for bullet in list(self.bullets):
            if not self.player.hitbox.colliderect(bullet.hit_rect):
                continue
            if self.player.invuln > 0.0:
                continue
            if self.player.shield:
                self.player.shield = False
                self.player.invuln = 1.2
                self.bullets.remove(bullet)
                self.shake = max(self.shake, 0.5)
                self.burst(bullet.rect.center, CYAN, 20)
                self.add_text("SHIELD!", self.player.rect.center, CYAN)
                self.audio.play("shield_break")
            else:
                self.die()
                return

        # Gems and shields.
        self.gem_timer -= dt
        if self.gem_timer <= 0.0:
            if sum(1 for gem in self.gems if gem.kind == "gem") < 3:
                self.spawn_gem()
            self.gem_timer = random.uniform(2.2, 3.6)

        self.shield_timer -= dt
        if self.shield_timer <= 0.0:
            if not self.player.shield and not any(gem.kind == "shield" for gem in self.gems):
                self.spawn_shield()
            self.shield_timer = random.uniform(16.0, 24.0)

        for gem in self.gems:
            gem.update(dt, self.play_time)

        for gem in list(self.gems):
            if self.player.hitbox.colliderect(gem.rect):
                self.collect(gem)
                self.gems.remove(gem)

        self.gems = [gem for gem in self.gems if gem.life > 0.0]

    def update_menu(self, dt):
        self.menu_time += dt
        self.menu_ember_timer -= dt
        if self.menu_ember_timer <= 0.0:
            self.menu_ember_timer = random.uniform(0.05, 0.12)
            self.particles.append(
                Particle(
                    random.uniform(0.0, WIDTH),
                    HEIGHT + 8.0,
                    random.uniform(-12.0, 12.0),
                    -random.uniform(25.0, 70.0),
                    random.uniform(4.0, 8.0),
                    (255, random.randint(130, 200), 60),
                    random.uniform(1.0, 3.0),
                )
            )

    def update_effects(self, dt):
        for particle in self.particles:
            particle.update(dt)
        self.particles = [particle for particle in self.particles if particle.life > 0.0]

        for text in self.texts:
            text.update(dt)
        self.texts = [text for text in self.texts if text.life > 0.0]

    def update_shake(self, dt):
        if self.shake > 0.0:
            self.shake = max(0.0, self.shake - dt * 1.6)

    # -- spawning ----------------------------------------------------------

    @property
    def bullet_speed(self):
        return min(
            BULLET_MAX_SPEED,
            BULLET_BASE_SPEED + BULLET_ACCEL * self.play_time,
        )

    @staticmethod
    def make_spec(direction, center, velocity, warn_pos):
        return {
            "frames": BULLET_FRAMES[direction],
            "center": center,
            "vx": velocity[0],
            "vy": velocity[1],
            "warn_pos": warn_pos,
        }

    def make_spawn_wave(self):
        speed = self.bullet_speed
        choices = ["side", "side", "top"]
        if self.play_time >= 8.0:
            choices.append("diag")
        if self.play_time >= 20.0:
            choices.append("top")
        if self.play_time >= 30.0:
            choices.append("rain")
        if self.play_time >= 45.0:
            choices.append("cross")

        kind = random.choice(choices)

        if kind == "side":
            y = random.randint(130, GROUND_TOP - 40)
            if random.random() < 0.5:
                return [self.make_spec("right", (-60, y), (speed, 0), (22, y))]
            return [self.make_spec("left", (WIDTH + 60, y), (-speed, 0), (WIDTH - 22, y))]

        if kind == "top":
            x = random.randint(60, WIDTH - 60)
            return [self.make_spec("down", (x, -60), (0, speed), (x, 80))]

        if kind == "diag":
            if random.random() < 0.5:
                return [
                    self.make_spec(
                        "down_right",
                        (-40, -40),
                        (speed * 0.72, speed * 0.72),
                        (40, 80),
                    )
                ]
            return [
                self.make_spec(
                    "down_left",
                    (WIDTH + 40, -40),
                    (-speed * 0.72, speed * 0.72),
                    (WIDTH - 40, 80),
                )
            ]

        if kind == "rain":
            xs = random.sample(range(70, WIDTH - 70, 40), k=3)
            return [
                self.make_spec("down", (x, -60), (0, speed * 0.95), (x, 80))
                for x in xs
            ]

        # Crossfire.
        y1 = random.randint(150, 260)
        y2 = random.randint(300, GROUND_TOP - 40)
        return [
            self.make_spec("right", (-60, y1), (speed, 0), (22, y1)),
            self.make_spec("left", (WIDTH + 60, y2), (-speed, 0), (WIDTH - 22, y2)),
        ]

    def spawn_gem(self):
        x, y = random.choice(GEM_SPOTS)
        for _ in range(6):
            if all(abs(x - gem.x) > 42 or abs(y - gem.y) > 42 for gem in self.gems):
                break
            x, y = random.choice(GEM_SPOTS)
        self.gems.append(Gem(x, y, "gem"))

    def spawn_shield(self):
        x, y = random.choice(GEM_SPOTS)
        for _ in range(6):
            if all(abs(x - gem.x) > 42 or abs(y - gem.y) > 42 for gem in self.gems):
                break
            x, y = random.choice(GEM_SPOTS)
        self.gems.append(Gem(x, y, "shield"))

    # -- game events -------------------------------------------------------

    def collect(self, gem):
        if gem.kind == "gem":
            self.run_gems += 1
            self.score += 100.0
            self.save["total_gems"] = int(self.save.get("total_gems", 0)) + 1
            self.burst((gem.x, gem.y), GOLD, 14)
            self.add_text("+100", (gem.x, gem.y - 18), GOLD)
            self.audio.play("gem")
        else:
            self.player.shield = True
            self.score += 25.0
            self.burst((gem.x, gem.y), CYAN, 20)
            self.add_text("SHIELD", (gem.x, gem.y - 18), CYAN)
            self.audio.play("shield")

    def die(self):
        self.new_high = int(self.score) > int(self.save["high_score"])
        self.state = "dying"
        self.death_timer = 0.0
        self.death_music_started = False
        self.shake = 1.0
        self.burst(self.player.rect.center, (255, 150, 60), 45)
        self.burst(self.player.rect.center, (255, 230, 120), 20)
        self.audio.stop_music()
        self.audio.play("death")
        self.commit_run()

    def burst(self, position, color, count):
        for _ in range(count):
            angle = random.uniform(0.0, math.tau)
            speed = random.uniform(40.0, 340.0)
            self.particles.append(
                Particle(
                    position[0],
                    position[1],
                    math.cos(angle) * speed,
                    math.sin(angle) * speed,
                    random.uniform(0.30, 0.90),
                    color,
                    random.uniform(2.0, 5.0),
                    gravity=700.0,
                    drag=1.8,
                )
            )

    def add_text(self, text, position, color):
        self.texts.append(
            FloatingText(text, position[0], position[1], color, SMALL_FONT)
        )

    def dash_trail(self):
        player = self.player
        self.particles.append(
            Particle(
                player.rect.centerx - player.facing * 14,
                player.rect.centery + random.uniform(-14.0, 14.0),
                -player.facing * random.uniform(30.0, 90.0),
                random.uniform(-25.0, 25.0),
                0.28,
                CYAN,
                random.uniform(2.0, 4.0),
                drag=2.0,
            )
        )

    # -- drawing -----------------------------------------------------------

    def shake_offset(self):
        if self.shake <= 0.0:
            return 0, 0
        magnitude = 10.0 * self.shake
        return (
            int(random.uniform(-magnitude, magnitude)),
            int(random.uniform(-magnitude, magnitude)),
        )

    def draw(self):
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "dead":
            self.draw_death()
        else:
            self.draw_world()
            if self.state in ("playing", "paused"):
                self.draw_hud(SCREEN)
            if self.state == "paused":
                self.draw_pause(SCREEN)

        pygame.display.update()

    def draw_world(self):
        self.scene.blit(DUNGEON_SURFACE, (0, 0))
        self.scene.blit(GROUND_SURFACE, GROUND_RECT)

        for surface, rect in PLATFORMS:
            self.scene.blit(surface, rect)

        self.back_fx.fill((0, 0, 0, 0))
        for gem in self.gems:
            gem.draw(self.back_fx, self.play_time)
        for warning in self.warnings:
            warning.draw(self.back_fx, self.play_time)
        self.scene.blit(self.back_fx, (0, 0))

        for bullet in self.bullets:
            bullet.draw(self.scene)

        if self.state != "dying":
            if not (
                self.player.invuln > 0.0
                and self.player.dash_timer <= 0.0
                and int(self.player.invuln * 24) % 2 == 0
            ):
                self.scene.blit(self.player.image, self.player.rect)

        self.fx.fill((0, 0, 0, 0))
        for particle in self.particles:
            particle.draw(self.fx)
        for text in self.texts:
            text.draw(self.fx)

        if self.player.shield and self.state != "dying":
            center_x, center_y = self.player.rect.center
            radius = 42 + int(math.sin(self.play_time * 6.0) * 3)
            pygame.draw.circle(self.fx, (100, 220, 255, 36), (center_x, center_y), radius)
            pygame.draw.circle(self.fx, (140, 235, 255, 180), (center_x, center_y), radius, 2)

        self.scene.blit(self.fx, (0, 0))

        if self.show_collisions:
            self.draw_collisions(self.scene)

        offset_x, offset_y = self.shake_offset()
        SCREEN.fill((0, 0, 0))
        SCREEN.blit(self.scene, (offset_x, offset_y))

    def draw_collisions(self, surface):
        for _platform_surface, rect in PLATFORMS:
            pygame.draw.rect(surface, (255, 60, 60), rect, 2)
        pygame.draw.rect(surface, (60, 255, 60), self.player.hitbox, 2)
        pygame.draw.rect(surface, (60, 120, 255), GROUND_RECT, 2)
        for bullet in self.bullets:
            pygame.draw.rect(surface, (255, 255, 0), bullet.hit_rect, 2)
        for gem in self.gems:
            pygame.draw.rect(surface, (255, 0, 255), gem.rect, 2)

    def draw_hud(self, surface):
        # A slim top strip keeps the upper platform visible while still
        # making the run information easy to read.
        bar = pygame.Surface((WIDTH, 44), pygame.SRCALPHA)
        bar.fill((8, 10, 22, 110))
        surface.blit(bar, (0, 0))
        pygame.draw.line(surface, (90, 110, 160), (0, 43), (WIDTH, 43), 1)

        draw_text(surface, f"TIME {int(self.play_time):02d}", HUD_FONT, WHITE, (WIDTH // 2, 6), "midtop")
        draw_text(surface, f"SCORE {int(self.score)}", SMALL_FONT, GOLD, (16, 12))
        draw_text(
            surface,
            f"BEST {int(max(self.high_score, self.score))}",
            SMALL_FONT,
            (205, 205, 215),
            (WIDTH - 16, 12),
            "topright",
        )

        # Bottom-left dash meter.
        draw_text(surface, "DASH", SMALL_FONT, (170, 180, 200), (16, HEIGHT - 54))
        meter_x, meter_y, meter_w, meter_h = 68, HEIGHT - 49, 96, 8
        pygame.draw.rect(surface, (40, 46, 64), (meter_x, meter_y, meter_w, meter_h), border_radius=4)
        ready = self.player.dash_cd <= 0.0
        ratio = 1.0 if ready else 1.0 - self.player.dash_cd / DASH_COOLDOWN
        meter_color = CYAN if ready else (80, 130, 160)
        pygame.draw.rect(
            surface,
            meter_color,
            (meter_x, meter_y, max(1, int(meter_w * ratio)), meter_h),
            border_radius=4,
        )
        if ready:
            draw_text(surface, "READY", SMALL_FONT, CYAN, (meter_x + meter_w + 8, HEIGHT - 57))

        draw_text(surface, f"GEMS {self.run_gems}", SMALL_FONT, GREEN, (WIDTH - 16, HEIGHT - 54), "topright")

        if self.player.shield:
            draw_text(surface, "SHIELD ACTIVE", SMALL_FONT, CYAN, (16, HEIGHT - 78))

        draw_text(
            surface,
            "A/D MOVE   SPACE JUMP   SHIFT DASH   E PAUSE   M MUTE",
            SMALL_FONT,
            (200, 205, 220),
            (WIDTH // 2, HEIGHT - 26),
            "midtop",
            alpha=110,
        )

        if self.audio.muted:
            draw_text(surface, "MUTED", SMALL_FONT, (255, 160, 160), (WIDTH - 16, HEIGHT - 26), "topright")

    def draw_pause(self, surface):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((4, 6, 14, 175))
        surface.blit(overlay, (0, 0))

        panel = pygame.Rect(150, 120, 480, 360)
        pygame.draw.rect(surface, (16, 20, 36), panel, border_radius=14)
        pygame.draw.rect(surface, (100, 130, 200), panel, 2, border_radius=14)

        draw_text(surface, "PAUSED", START_FONT, WHITE, (WIDTH // 2, 145), "midtop")
        draw_text(
            surface,
            f"TIME {int(self.play_time)}    SCORE {int(self.score)}    GEMS {self.run_gems}",
            SMALL_FONT,
            GOLD,
            (WIDTH // 2, 215),
            "midtop",
        )

        controls = [
            "A / D or ARROWS   MOVE",
            "SPACE   JUMP (HOLD FOR HEIGHT)",
            "SHIFT   DASH (BRIEF INVINCIBILITY)",
            "E   RESUME      R   RESTART",
            "M   MUTE        C   HITBOXES",
            "ESC   RETURN TO MENU",
        ]
        for index, line in enumerate(controls):
            draw_text(
                surface,
                line,
                SMALL_FONT,
                (210, 215, 230),
                (WIDTH // 2, 258 + index * 26),
                "midtop",
            )

        if (pygame.time.get_ticks() // 600) % 2 == 0:
            draw_text(surface, "PRESS E TO RESUME", SMALL_FONT, CYAN, (WIDTH // 2, 440), "midtop")

    def draw_death(self):
        SCREEN.blit(DEATH_SURFACE, (0, 0))
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 0, 6, 135))
        SCREEN.blit(overlay, (0, 0))

        self.fx.fill((0, 0, 0, 0))
        for particle in self.particles:
            particle.draw(self.fx)
        for text in self.texts:
            text.draw(self.fx)
        SCREEN.blit(self.fx, (0, 0))

        draw_text(SCREEN, "YOU DIED", DEATH_FONT, RED, (WIDTH // 2, 70), "midtop")
        if self.new_high and (pygame.time.get_ticks() // 500) % 2 == 0:
            draw_text(SCREEN, "NEW HIGH SCORE!", START_FONT, GOLD, (WIDTH // 2, 160), "midtop")

        panel = pygame.Rect(170, 230, 440, 220)
        pygame.draw.rect(SCREEN, (14, 10, 20), panel, border_radius=14)
        pygame.draw.rect(SCREEN, (150, 60, 70), panel, 2, border_radius=14)

        draw_text(SCREEN, f"SCORE      {int(self.score)}", SMALL_FONT, GOLD, (WIDTH // 2, 250), "midtop")
        draw_text(SCREEN, f"TIME       {int(self.play_time)}s", SMALL_FONT, WHITE, (WIDTH // 2, 282), "midtop")
        draw_text(SCREEN, f"GEMS       {self.run_gems}", SMALL_FONT, GREEN, (WIDTH // 2, 314), "midtop")
        draw_text(SCREEN, f"BEST       {int(self.save['high_score'])}", SMALL_FONT, (200, 205, 220), (WIDTH // 2, 346), "midtop")
        draw_text(SCREEN, f"BEST TIME  {int(self.save['best_time'])}s", SMALL_FONT, (200, 205, 220), (WIDTH // 2, 378), "midtop")

        if (pygame.time.get_ticks() // 650) % 2 == 0:
            draw_text(SCREEN, "PRESS R TO RETRY", START_FONT, WHITE, (WIDTH // 2, 475), "midtop")
        draw_text(SCREEN, "ESC FOR MENU", SMALL_FONT, DIM, (WIDTH // 2, 530), "midtop")

    def draw_menu(self):
        SCREEN.blit(START_SURFACE, (0, 0))
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 50))
        SCREEN.blit(shade, (0, 0))

        self.fx.fill((0, 0, 0, 0))
        for particle in self.particles:
            particle.draw(self.fx)
        SCREEN.blit(self.fx, (0, 0))

        bob = math.sin(self.menu_time * 1.6) * 5.0
        draw_text(SCREEN, "Ethan's Great", TITLE_FONT, GOLD, (WIDTH // 2, 120 + bob), "midtop")
        draw_text(SCREEN, "Dungeon", TITLE_FONT, GOLD, (WIDTH // 2, 182 + bob), "midtop")

        idle_frames = self.player.sets["idle"]
        frame = idle_frames[int(self.menu_time * 5) % len(idle_frames)]
        image = pygame.transform.rotozoom(frame, 0, 1.6)
        rect = image.get_rect(center=(WIDTH // 2, 380 + math.sin(self.menu_time * 2.0) * 6))

        glow = pygame.Surface((170, 44), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 200, 80, 55), glow.get_rect())
        SCREEN.blit(glow, glow.get_rect(center=(WIDTH // 2, rect.bottom - 6)))
        SCREEN.blit(image, rect)

        if (pygame.time.get_ticks() // 650) % 2 == 0:
            draw_text(SCREEN, "PRESS R TO START", START_FONT, WHITE, (WIDTH // 2, 455), "midtop")

        draw_text(
            SCREEN,
            (
                f"HIGH SCORE {int(self.save['high_score'])}    "
                f"BEST TIME {int(self.save['best_time'])}s    "
                f"GEMS {int(self.save['total_gems'])}"
            ),
            SMALL_FONT,
            (220, 225, 235),
            (WIDTH // 2, 510),
            "midtop",
        )
        draw_text(
            SCREEN,
            "A/D MOVE   SPACE JUMP   SHIFT DASH   E PAUSE   M MUTE",
            SMALL_FONT,
            (190, 198, 214),
            (WIDTH // 2, 545),
            "midtop",
        )

        if self.audio.muted:
            draw_text(SCREEN, "MUTED", SMALL_FONT, (255, 160, 160), (WIDTH // 2, 570), "midtop")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main():
    game = Game()
    running = True

    while running:
        dt = min(CLOCK.tick(FPS) / 1000.0, 1.0 / 30.0)

        for event in pygame.event.get():
            if not game.handle_event(event):
                running = False
                break

        if not running:
            break

        game.update(dt)
        game.draw()

    game.shutdown()
    sys.exit(0)


if __name__ == "__main__":
    main()
