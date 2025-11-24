import os
import pygame
from sys import exit
from random import randint 

os.chdir(os.path.dirname(__file__))

def display_time():
    try:
        if Paused:
            Current_time = Pause_time - Start_time - Pause_offset
        else:
            Current_time = pygame.time.get_ticks() // 1000 - Start_time - Pause_offset
    except NameError:
        Current_time = pygame.time.get_ticks() // 1000 - Start_time

    Time_surface = Time_Font.render(f"Time: {Current_time}", False, "White")
    Time_rect = Time_surface.get_rect(midbottom=(370, 80))
    Screen.blit(Time_surface, Time_rect)

def Bullet_movement(Bullet_list, speed):
    new_list = []
    for frames, rect, direction, frame_index in Bullet_list:
        if direction == "left":
            rect.x -= speed
        elif direction == "up":
            rect.x -= speed
        else:
            rect.x += speed
            
        frame_index += 0.2
        if frame_index >= len(frames):
            frame_index = 0

        if -200 < rect.x < 1000 and -200 < rect.y < 700:
            new_list.append([frames, rect, direction, frame_index])
    return new_list

pygame.init()
Screen_width = 780
Screen_height = 600
Screen = pygame.display.set_mode((Screen_width, Screen_height))
Clock = pygame.time.Clock()
pygame.display.set_caption("Ethan's Great Dungeon")

Menu_music = "Audio/Start Menu Music.flac"
Game_music = "Audio/Game Music.flac"
Death_sound = pygame.mixer.Sound("Audio/Death Sound.mp3")
Death_sound.set_volume(0.7)
Death_music = "Audio/Death Music.flac"
Death_sound_played = False
Death_time = None
Death_music_played = False
Fireball_sound = pygame.mixer.Sound("Audio/Fireball.mp3")
Fireball_sound.set_volume(0.1)


pygame.mixer.music.load(Menu_music)
pygame.mixer.music.play(-1)
pygame.mixer.music.set_volume(0.1)
Jump_sound = pygame.mixer.Sound("Audio/Jump Sound.mp3")
Jump_sound.set_volume(0.05)

Title_Font = pygame.font.Font("Font/Title.ttf", 50)
Start_Font = pygame.font.Font("Font/Minecraft.ttf", 40)
Time_Font = pygame.font.Font("Font/Minecraft.ttf", 50)
Pause_Font = pygame.font.Font("Font/Minecraft.ttf", 20)
Death_Font = pygame.font.Font("Font/Minecraft.ttf", 80)

Game_active = False
Start_Menu = True
Paused = False
Show_collisions = False
Start_time = pygame.time.get_ticks() // 1000
Pause_time = 0
Pause_offset = 0
High_score = 0
Bullet_timer = pygame.USEREVENT + 1
Bullet_spawn_rate = 1500
pygame.time.set_timer(Bullet_timer, Bullet_spawn_rate)

Start_surface = pygame.image.load("Graphics/Start_Screen.jpg").convert_alpha()
Start_surface = pygame.transform.smoothscale(Start_surface, (Screen_width, Screen_height))
Death_surface = pygame.image.load("Graphics/Death_screen.png").convert_alpha()
Death_surface = pygame.transform.smoothscale(Death_surface, (Screen_width, Screen_height))

Dungeon_surface = pygame.image.load("Graphics/Dungeon.png").convert_alpha()
Dungeon_surface = pygame.transform.smoothscale(Dungeon_surface, (Screen_width, 470))

Ground_surface = pygame.image.load('Graphics/New_Ground.jpg').convert_alpha()
Ground_height = 137
Scale_factor = Ground_height / Ground_surface.get_height()
new_width = Screen_width
new_height = int(Ground_surface.get_height() * Scale_factor)
Ground_surface = pygame.transform.smoothscale(Ground_surface, (new_width, new_height))
Ground_rect = Ground_surface.get_rect(bottomleft=(0, 600))

Projectile_right_frames = [
    pygame.image.load("NPCs/Projectile_right1.png").convert_alpha(),
    pygame.image.load("NPCs/Projectile_right2.png").convert_alpha(),
    pygame.image.load("NPCs/Projectile_right3.png").convert_alpha(),
    pygame.image.load("NPCs/Projectile_right4.png").convert_alpha(),
]

Projectile_left_frames = [
    pygame.image.load("NPCs/Projectile_left1.png").convert_alpha(),
    pygame.image.load("NPCs/Projectile_left2.png").convert_alpha(),
    pygame.image.load("NPCs/Projectile_left3.png").convert_alpha(),
    pygame.image.load("NPCs/Projectile_left4.png").convert_alpha(),
]

Projectile_scale = 2

def scale_frames(frames, scale):
    return [
        pygame.transform.smoothscale(frame, (int(frame.get_width()*scale), int(frame.get_height()*scale)))
        for frame in frames
    ]

Projectile_right_frames = scale_frames(Projectile_right_frames, Projectile_scale)
Projectile_left_frames = scale_frames(Projectile_left_frames, Projectile_scale)

Bullet_rect_list = []

Platform_data = [
    ("Graphics/Platform1.png", (180, 370)),
    ("Graphics/Platform2.png", (405, 195)),
    ("Graphics/Platform3.png", (655, 370))
]

Platforms = []
for path, pos in Platform_data:
    surf = pygame.image.load(path).convert_alpha()
    surf = pygame.transform.smoothscale(surf, (200, 95))
    rect = surf.get_rect(midbottom=pos)
    Platforms.append((surf, rect))

Player_idle_frames = [
    pygame.image.load("Player/idle0.png").convert_alpha(),
    pygame.image.load("Player/idle1.png").convert_alpha(),
    pygame.image.load("Player/idle2.png").convert_alpha(),
    #pygame.image.load("Player/newrun0.png").convert_alpha(),
]

Player_run_frames = [
    pygame.image.load("Player/newrun0.png").convert_alpha(),
    pygame.image.load("Player/newrun1.png").convert_alpha(),
    pygame.image.load("Player/newrun2.png").convert_alpha(),
    pygame.image.load("Player/newrun3.png").convert_alpha(),
    pygame.image.load("Player/newrun4.png").convert_alpha(),
    pygame.image.load("Player/newrun5.png").convert_alpha(),
    pygame.image.load("Player/newrun6.png").convert_alpha(),
    pygame.image.load("Player/newrun7.png").convert_alpha(),
]

Player_jump_frames = [
    pygame.image.load("Player/Jump0.png").convert_alpha(),
    pygame.image.load("Player/Jump1.png").convert_alpha(),
    pygame.image.load("Player/Jump2.png").convert_alpha(),
    pygame.image.load("Player/Jump3.png").convert_alpha(),
]

Scaling = 0.95
def scale_frames(frames):
    return [
        pygame.transform.smoothscale(frame, (int(frame.get_width()*Scaling), int(frame.get_height()*Scaling)))
        for frame in frames
    ]

Player_idle_frames = scale_frames(Player_idle_frames)
Player_run_frames = scale_frames(Player_run_frames)
Player_jump_frames = scale_frames(Player_jump_frames)

Idle_index = 0
Run_index = 0
Jump_index = 0
Idle_speed = 0.1
Run_speed = 0.3
Jump_speed = 0.1 

Player_rect = Player_idle_frames[0].get_rect(midbottom=(80, 500))
Player_surface = Player_idle_frames[0]

Player_speed = 5
Player_gravity = 0 
can_jump = True
Player_dead = False
Death_text = None

Bullet_base_speed = 5
Bullet_acceleration = 0.1
Bullet_max_speed = 100
Bullet_speed = Bullet_base_speed
Play_time = 0

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                Game_active = True
                Start_Menu = False
                Paused = False
                Player_dead = False
                Death_text = None
                pygame.mixer.music.stop()
                pygame.mixer.music.load(Game_music)
                pygame.mixer.music.play(-1)
                Player_rect.midbottom = (80, 500)
                Player_gravity = 0
                can_jump = True
                Start_time = pygame.time.get_ticks() // 1000
                Pause_offset = 0
                Bullet_rect_list.clear() 
                Run_index = 0
                Idle_index = 0
                Jump_index = 0
                Play_time = 0
                Bullet_speed = Bullet_base_speed
                Death_music_played = False

            if event.key == pygame.K_e and Game_active and not Player_dead:
                if not Paused:
                    Pause_time = pygame.time.get_ticks() // 1000
                    pygame.mixer.music.pause()
                else:
                    Pause_offset += pygame.time.get_ticks() // 1000 - Pause_time
                    pygame.mixer.music.unpause()
                Paused = not Paused

        if event.type == Bullet_timer and Game_active and not Paused and not Player_dead:
            choice = randint(0, 2)
            if choice == 0:
                Fireball_sound.play()
                frames = Projectile_left_frames
                rect = frames[0].get_rect(midbottom=(0, 260))
                
                direction = "right"
            elif choice == 1:
                Fireball_sound.play()
                frames = Projectile_right_frames
                rect = frames[0].get_rect(midbottom=(800, 450))
                direction = "left"
            else:
                Fireball_sound.play()
                frames = Projectile_right_frames
                rect = frames[0].get_rect(midbottom=(800, 90))
                Fireball_sound.play()
                direction = "up"
            Bullet_rect_list.append([frames, rect, direction, 0])

    Keys = pygame.key.get_pressed()
    Player_x_coordinate = 0
    Player_y_coordinate = 0
    Moving = False
    Jumping = False

    if Game_active and not Paused and not Player_dead:
        Play_time = max(0, pygame.time.get_ticks() // 1000 - Start_time - Pause_offset)
        Bullet_speed = min(Bullet_max_speed, int(Bullet_base_speed + Bullet_acceleration * Play_time))

        if Keys[pygame.K_a]:
            Player_x_coordinate = -Player_speed
            Moving = True
        if Keys[pygame.K_d]:
            Player_x_coordinate = Player_speed
            Moving = True
        if Keys[pygame.K_SPACE] and can_jump:
            Jump_sound.play()
            Player_gravity = -21.5
            can_jump = False
            Jumping = True

        Player_gravity += 1
        Player_y_coordinate += Player_gravity

        Player_rect.x += Player_x_coordinate
        for plat_surf, plat_rect in Platforms:
            if Player_rect.colliderect(plat_rect):
                if Player_x_coordinate > 0:
                    Player_rect.right = plat_rect.left
                elif Player_x_coordinate < 0:
                    Player_rect.left = plat_rect.right

        on_platform = False
        Player_rect.y += Player_y_coordinate
        for plat_surf, plat_rect in Platforms:
            if Player_rect.colliderect(plat_rect):
                if Player_y_coordinate > 0:
                    Player_rect.bottom = plat_rect.top
                    Player_gravity = 0
                    can_jump = True
                    on_platform = True
                elif Player_y_coordinate < 0:
                    Player_rect.top = plat_rect.bottom
                    Player_gravity = 0

        if Player_rect.bottom >= Ground_rect.top:
            Player_rect.bottom = Ground_rect.top
            Player_gravity = 0
            can_jump = True

        if not on_platform and Player_rect.bottom < Ground_rect.top:
            can_jump = False

        if Moving:
            Run_index += Run_speed
            if Run_index >= len(Player_run_frames):
                Run_index = 0
            Player_surface = Player_run_frames[int(Run_index)]
        else:
            Idle_index += Idle_speed
            if Idle_index >= len(Player_idle_frames):
                Idle_index = 0
            Player_surface = Player_idle_frames[int(Idle_index)]

        if (Jumping or (Player_rect.bottom < Ground_rect.top and not on_platform)):
            Jump_index += Jump_speed
            if Jump_index >= len(Player_jump_frames):
                Jump_index = 0
                Jumping = False
            Player_surface = Player_jump_frames[int(Jump_index)]

        Bullet_rect_list = Bullet_movement(Bullet_rect_list, Bullet_speed)

        for frames, rect, direction, frame_index in Bullet_rect_list:
            if Player_rect.colliderect(rect):
                Player_dead = True
                Game_active = False
                Death_text = Death_Font.render("You Died!", False, "White")
                if Play_time > High_score:
                    High_score = Play_time
                pygame.mixer.music.stop()
                Death_sound.play()
                Death_time = pygame.time.get_ticks()
                    #Death_music_played = False
                if pygame.time.get_ticks() - Death_time >= 2000:
                    pygame.mixer.music.load(Death_music)
                    pygame.mixer.music.play(-1)

        if Show_collisions == False:
            if Keys[pygame.K_c]:
                Show_collisions = True
            

    if Player_dead:
        Screen.blit(Death_surface, (0, 0))
        if (pygame.time.get_ticks() // 700) % 2 == 0:
            Screen.blit(Death_text, (220, 250))
            High_score_surface = Start_Font.render(f"High Score: {High_score}", False, "White")
            High_score_rect = High_score_surface.get_rect(midbottom=(400, 380))
            Screen.blit(High_score_surface, High_score_rect)
        if Death_time and not Death_music_played:
            if pygame.time.get_ticks() - Death_time >= 2000:
                pygame.mixer.music.load(Death_music)
                pygame.mixer.music.play(-1)
                Death_music_played = True

    else:
        Screen.blit(Dungeon_surface, (0, 0))
        Screen.blit(Ground_surface, Ground_rect)
        Screen.blit(Player_surface, Player_rect)

        for plat_surf, plat_rect in Platforms:
            Screen.blit(plat_surf, plat_rect)

        display_time()

        for frames, rect, direction, frame_index in Bullet_rect_list:
            current_frame = frames[int(frame_index)]
            Screen.blit(current_frame, rect)

        if Paused and Game_active:
            Pause_text = Start_Font.render("Paused", False, "White")
            Pause_rect = Pause_text.get_rect(center=(375, 300))
            Screen.blit(Pause_text, Pause_rect)

        if (pygame.time.get_ticks() // 700) % 2 == 0:
            Pause_hint = Pause_Font.render("Press E to Pause/Unpause", False, "White")
            Pause_hint_rect = Pause_hint.get_rect(topright=(505, 530))
            Reset_hint = Pause_Font.render("Press R to Restart", False, "White")
            Reset_hint_rect = Reset_hint.get_rect(topright=(470, 555))
            Screen.blit(Pause_hint, Pause_hint_rect)
            Screen.blit(Reset_hint, Reset_hint_rect)

    if Start_Menu and not Game_active and not Player_dead:
        Screen.blit(Start_surface, (0, 0))
        Start_Scale = pygame.transform.rotozoom(Player_surface, 0, 1.5)
        Screen.blit(Start_Scale, Start_Scale.get_rect(center=(390, 400)))
        Title_text1 = Title_Font.render("Ethan's Great", False, (255, 215, 0))
        Title_text2 = Title_Font.render("Dungeon", False, (255, 215, 0))
        Screen.blit(Title_text1, (143, 150))
        Screen.blit(Title_text2, (250, 220))
        Idle_index += Idle_speed
        if Idle_index >= len(Player_idle_frames):
            Idle_index = 0
        Player_surface = Player_idle_frames[int(Idle_index)]
        

        
        if (pygame.time.get_ticks() // 700) % 2 == 0:
            Start_text = Start_Font.render("Press R to Start", False, "White")
            Screen.blit(Start_text, (220, 480))

    if Show_collisions:
        for plat_surf, plat_rect in Platforms:
            pygame.draw.rect(Screen, (255,0,0), plat_rect, 2)
            pygame.draw.rect(Screen, (0,255,0), Player_rect, 2)
            pygame.draw.rect(Screen, (0,0,255), Ground_rect, 2)
        for frames, rect, direction, frame_index in Bullet_rect_list:
            pygame.draw.rect(Screen, (255,255,0), rect, 2)

    pygame.display.update()
    Clock.tick(60)
