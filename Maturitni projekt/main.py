import math
import os
import random
import sys
import pygame

from database_service import (
    evaluate_achievements,
    get_leaderboard,
    get_or_create_user,
    init_db,
    record_score,
)
from sprite_animator import CatgirlAnimator

pygame.init()
init_db()

current_dir = os.path.dirname(os.path.abspath(__file__))

# --- FULL HD NASTAVENÍ ---
WIDTH, HEIGHT = 1920, 1080
SCALE = HEIGHT / 800.0  # 1.35

PLAY_W = int(540 * SCALE)  # 729 px
PLAY_X = (WIDTH - PLAY_W) // 2  # 595 px

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Icy Tower 2.0")

# Barvy
WHITE = (255, 255, 255)
BLUE = (0, 120, 215)
RED = (200, 50, 50)
BLACK = (0, 0, 0)
YELLOW = (255, 220, 80)
PANEL_BG = (15, 25, 45)
SIDE_BG = (10, 16, 28)
ICE_BLUE = (175, 220, 250)
PLAYER_COLOR = (170, 155, 210)
PLAYER_OUTLINE = (22, 20, 30)

title_font = pygame.font.Font(None, int(60 * SCALE))
font = pygame.font.Font(None, int(40 * SCALE))
small_font = pygame.font.Font(None, int(26 * SCALE))

DEFAULT_DIFFICULTY = "Normal"

# --- NAČTENÍ POZADÍ ---
try:
    image_path = os.path.join(current_dir, "pozadi.png")
    raw_bg = pygame.image.load(image_path).convert()
    background = pygame.transform.scale(raw_bg, (PLAY_W, HEIGHT))
    menu_bg = pygame.transform.scale(raw_bg, (WIDTH, HEIGHT))
except Exception as e:
    print(f"Chyba při načítání pozadí: {e}")
    background = None
    menu_bg = None

# --- ANIMÁTOR POSTAVY ---
animator = CatgirlAnimator(
    os.path.join(current_dir, "catgirl_sheet_clean.png"),
    frame_w=int(56 * SCALE),
    frame_h=int(76 * SCALE),
    fly_path=os.path.join(current_dir, "catgirl_fly.png"),
)


def draw_text(text, f, color, surface, x, y):
    textobj = f.render(text, True, color)
    textrect = textobj.get_rect()
    textrect.topleft = (x, y)
    surface.blit(textobj, textrect)


def finish_round(user: dict | None, points: int, max_floor: int) -> list[str]:
    """Uloží výsledek kola do DB a vrátí nově odemčené achievementy."""
    if not user:
        return []

    user_id = int(user["id"])
    saved = record_score(
        user_id=user_id,
        points=points,
        max_floor=max_floor,
        difficulty=DEFAULT_DIFFICULTY,
    )
    if saved:
        print(f"Uloženo skóre {points} b (patro {max_floor}) pro uživatele {user['username']}.")

    return evaluate_achievements(user_id=user_id, points=points, max_floor=max_floor)


def draw_leaderboard(surface, top_records: list[dict], x: int, y: int):
    panel_w = int(380 * SCALE)
    panel_h = int(190 * SCALE)
    panel = pygame.Rect(x - 16, y - 14, panel_w, panel_h)
    pygame.draw.rect(surface, PANEL_BG, panel)
    pygame.draw.rect(surface, WHITE, panel, width=2)

    draw_text("TOP ŽEBŘÍČEK", small_font, YELLOW, surface, x, y)
    if not top_records:
        draw_text("Zatím žádná uložená skóre", small_font, WHITE, surface, x, y + int(34 * SCALE))
        return

    for idx, row in enumerate(top_records[:5], start=1):
        line = f"{idx}. {row['username']} - {row['points']} b ({row['max_floor']}F)"
        draw_text(line, small_font, WHITE, surface, x, y + int(idx * 28 * SCALE))


def run_game() -> tuple[int, int]:
    """Spustí herní smyčku a vrátí (skóre, nejvyšší_patro)."""
    clock = pygame.time.Clock()

    player_w = int(44 * SCALE)
    player_h = int(64 * SCALE)
    start_plat_y = HEIGHT - 100.0 * SCALE

    player_x = float(PLAY_X + PLAY_W // 2 - player_w // 2)
    player_y = start_plat_y - player_h
    vel_x = 0.0
    vel_y = 0.0

    max_move_speed = 10.5 * SCALE
    accel = 4.2 * SCALE
    decel = 3.8 * SCALE
    gravity = 0.56 * SCALE
    jump_strength = -14.8 * SCALE

    grounded = True
    coyote_timer = 0.0
    jump_buffer_timer = 0.0
    fly_timer = 0.0
    wall_cooldown = 0.0
    wall_lock_timer = 0.0
    coyote_max = 0.11
    jump_buffer_max = 0.14
    facing_left = False

    wall_combo = 0
    last_wall_side = None
    wall_combo_timer = 0.0

    plat_h = 24.0 * SCALE
    margin_x = 24.0 * SCALE

    # Plošiny: [x, y, šířka, výška, číslo_patra]
    platforms = [
        [
            float(PLAY_X + 45 * SCALE),
            start_plat_y,
            float(PLAY_W - 90 * SCALE),
            plat_h,
            0,
        ]
    ]
    highest_floor = 0
    score = 0

    for i in range(1, 10):
        pw = float(random.randint(int(155 * SCALE), int(240 * SCALE)))
        px = float(
            random.randint(
                int(PLAY_X + margin_x),
                int(PLAY_X + PLAY_W - pw - margin_x),
            )
        )
        py = start_plat_y - i * 95.0 * SCALE
        platforms.append([px, py, pw, plat_h, i])

    while True:
        dt = clock.tick(120) / 1000.0
        dt = min(dt, 0.05)
        step = dt * 60.0

        jump_just_pressed = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return score, highest_floor
                if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    jump_buffer_timer = jump_buffer_max
                    jump_just_pressed = True

        if wall_cooldown > 0.0:
            wall_cooldown = max(0.0, wall_cooldown - dt)
        if wall_lock_timer > 0.0:
            wall_lock_timer = max(0.0, wall_lock_timer - dt)

        keys = pygame.key.get_pressed()
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]
        wants_wall_bounce = jump_just_pressed or jump_held or jump_buffer_timer > 0.0

        move_left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        move_right = keys[pygame.K_RIGHT] or keys[pygame.K_d]

        if wall_lock_timer > 0.0:
            move_left = False
            move_right = False

        current_max_speed = max(max_move_speed, abs(vel_x)) if fly_timer > 0.0 else max_move_speed
        effective_decel = decel * 0.12 if fly_timer > 0.0 else decel

        if move_left and not move_right:
            vel_x = max(-current_max_speed, vel_x - accel * step)
            facing_left = True
        elif move_right and not move_left:
            vel_x = min(current_max_speed, vel_x + accel * step)
            facing_left = False
        else:
            if abs(vel_x) <= effective_decel * step:
                vel_x = 0.0
            elif vel_x > 0:
                vel_x -= effective_decel * step
            else:
                vel_x += effective_decel * step

        # Pohyb po ose X + odraz od stěny POUZE se skokem (Space/W/Up)
        player_x += vel_x * step
        min_x = float(PLAY_X)
        max_x = float(PLAY_X + PLAY_W - player_w)
        max_bounce_speed = 22.0 * SCALE

        if wall_combo_timer > 0.0:
            wall_combo_timer = max(0.0, wall_combo_timer - dt)
            if wall_combo_timer == 0.0:
                wall_combo = 0
                last_wall_side = None

        bounced = False
        new_side = None

        if player_x <= min_x:
            player_x = min_x
            if wall_cooldown <= 0.0 and wants_wall_bounce:
                bounced = True
                new_side = "left"
                player_x = min_x + 4.0 * SCALE
            else:
                if vel_x < 0.0:
                    vel_x = 0.0
                wall_combo = 0
        elif player_x >= max_x:
            player_x = max_x
            if wall_cooldown <= 0.0 and wants_wall_bounce:
                bounced = True
                new_side = "right"
                player_x = max_x - 4.0 * SCALE
            else:
                if vel_x > 0.0:
                    vel_x = 0.0
                wall_combo = 0

        if bounced:
            if last_wall_side is not None and last_wall_side != new_side and wall_combo_timer > 0.0:
                wall_combo += 1
            else:
                wall_combo = 1

            last_wall_side = new_side
            wall_combo_timer = 1.9
            wall_cooldown = 0.14
            wall_lock_timer = 0.18
            jump_buffer_timer = 0.0

            base_speed = max(abs(vel_x), 11.0 * SCALE)
            boosted_speed = min(
                max_bounce_speed,
                base_speed * (1.15 + min(wall_combo, 10) * 0.09),
            )

            if new_side == "left":
                vel_x = boosted_speed
                facing_left = False
            else:
                vel_x = -boosted_speed
                facing_left = True

            # Vymrštění nahoru při odrazu od stěny
            launch_vel_y = -(15.5 + min(wall_combo, 10) * 1.1) * SCALE
            vel_y = min(vel_y, launch_vel_y)
            grounded = False
            coyote_timer = 0.0
            fly_timer = 0.90 + min(wall_combo, 10) * 0.10

        if fly_timer > 0.0:
            fly_timer = max(0.0, fly_timer - dt)

        if grounded:
            fly_timer = 0.0
            wall_combo = 0
            last_wall_side = None
            wall_combo_timer = 0.0

        if grounded:
            coyote_timer = coyote_max
        else:
            coyote_timer = max(0.0, coyote_timer - dt)

        if jump_buffer_timer > 0.0:
            jump_buffer_timer = max(0.0, jump_buffer_timer - dt)

        # Běžný skok ze země / coyote time (pokud se zrovna neodrazilo od stěny)
        if not bounced and jump_buffer_timer > 0.0 and coyote_timer > 0.0:
            vel_y = jump_strength
            grounded = False
            coyote_timer = 0.0
            jump_buffer_timer = 0.0

        prev_bottom = player_y + player_h
        if not grounded:
            vel_y += gravity * step
        player_y += vel_y * step

        was_grounded = grounded
        grounded = False

        if vel_y >= 0.0:
            player_rect = pygame.Rect(int(player_x), int(player_y), player_w, player_h)
            for plat in platforms:
                px, py, pw, ph, floor_num = plat
                plat_rect = pygame.Rect(int(px), int(py), int(pw), int(ph))
                tolerance = (24.0 if was_grounded else 18.0) * SCALE
                if player_rect.colliderect(plat_rect) and prev_bottom <= py + tolerance:
                    player_y = py - player_h
                    vel_y = 0.0
                    grounded = True
                    fly_timer = 0.0
                    wall_combo = 0
                    last_wall_side = None
                    wall_combo_timer = 0.0
                    if floor_num > highest_floor:
                        highest_floor = floor_num
                        score = highest_floor * 25
                    break

        scroll_speed = min(3.4 * SCALE, (0.6 + highest_floor * 0.035) * SCALE)
        for plat in platforms:
            plat[1] += scroll_speed * step

        if grounded:
            player_y += scroll_speed * step

        camera_line = HEIGHT * 0.42
        if player_y < camera_line:
            diff = camera_line - player_y
            player_y = camera_line
            for plat in platforms:
                plat[1] += diff

        platforms = [p for p in platforms if p[1] < HEIGHT + 40 * SCALE]
        while len(platforms) < 10:
            top_plat = min(platforms, key=lambda p: p[1])
            next_floor = top_plat[4] + 1
            min_pw = int(130 * SCALE)
            rand_pw = random.randint(int(155 * SCALE), int(240 * SCALE))
            pw = float(max(min_pw, rand_pw - min(next_floor * 1.5, 45) * SCALE))
            px = float(
                random.randint(
                    int(PLAY_X + margin_x),
                    int(PLAY_X + PLAY_W - pw - margin_x),
                )
            )
            py = top_plat[1] - float(random.randint(int(85 * SCALE), int(105 * SCALE)))
            platforms.append([px, py, pw, plat_h, next_floor])

        # --- VYKRESLENÍ ---
        screen.fill(SIDE_BG)
        if background:
            screen.blit(background, (PLAY_X, 0))
        else:
            pygame.draw.rect(screen, (25, 35, 55), (PLAY_X, 0, PLAY_W, HEIGHT))

        pygame.draw.rect(screen, WHITE, (PLAY_X, 0, PLAY_W, HEIGHT), width=2)

        for px, py, pw, ph, floor_num in platforms:
            pygame.draw.rect(screen, ICE_BLUE, (int(px), int(py), int(pw), int(ph)))
            if floor_num > 0 and floor_num % 5 == 0:
                draw_text(
                    f"{floor_num}F",
                    small_font,
                    YELLOW,
                    screen,
                    int(px + 8 * SCALE),
                    int(py - 2 * SCALE),
                )

        sprite = animator.get_frame(
            dt,
            vel_x,
            vel_y,
            grounded,
            facing_left,
            flying=(fly_timer > 0.0),
        )
        if sprite:
            draw_x = int(player_x + player_w / 2 - sprite.get_width() / 2)
            draw_y = int(player_y + player_h - sprite.get_height()) + int(4 * SCALE)
            screen.blit(sprite, (draw_x, draw_y))
        else:
            p_rect = pygame.Rect(int(player_x), int(player_y), player_w, player_h)
            pygame.draw.rect(screen, PLAYER_COLOR, p_rect)
            pygame.draw.rect(screen, PLAYER_OUTLINE, p_rect, width=2)

        hud_x = int(32 * SCALE)
        draw_text(f"Skóre: {score}", font, WHITE, screen, hud_x, int(36 * SCALE))
        draw_text(f"Patro: {highest_floor}", font, YELLOW, screen, hud_x, int(82 * SCALE))
        if wall_combo >= 2:
            draw_text(f"WALL x{wall_combo}!", font, YELLOW, screen, hud_x, int(132 * SCALE))
        elif fly_timer > 0.0:
            draw_text("LET!", font, YELLOW, screen, hud_x, int(132 * SCALE))

        draw_text(
            "A/D / Šipky = pohyb, Space/W/Up u stěny = odraz",
            small_font,
            WHITE,
            screen,
            hud_x,
            HEIGHT - int(110 * SCALE),
        )
        draw_text(
            "Mezerník/W = skok, ESC = menu",
            small_font,
            WHITE,
            screen,
            hud_x,
            HEIGHT - int(72 * SCALE),
        )

        if player_y > HEIGHT:
            return score, highest_floor

        pygame.display.flip()


def main_menu():
    clock = pygame.time.Clock()
    current_user = get_or_create_user("Standa", "tajne123", "standa@example.com")
    top_records = get_leaderboard(5)
    status_message = ""

    btn_w = int(280 * SCALE)
    btn_h = int(62 * SCALE)
    btn_x = WIDTH // 2 - btn_w // 2
    start_y = int(330 * SCALE)
    exit_y = int(415 * SCALE)

    while True:
        if menu_bg:
            screen.blit(menu_bg, (0, 0))
        else:
            screen.fill(PANEL_BG)

        tik = pygame.time.get_ticks() * 0.005
        offset_y = math.sin(tik) * 12 * SCALE

        title_surf = title_font.render("Icy Tower 2.0", True, WHITE)
        title_shadow = title_font.render("Icy Tower 2.0", True, BLACK)
        title_x = WIDTH // 2 - title_surf.get_width() // 2
        title_y = int(110 * SCALE) + int(offset_y)

        screen.blit(title_shadow, (title_x + 4, title_y + 4))
        screen.blit(title_surf, (title_x, title_y))

        if current_user:
            draw_text(
                f"Hráč: {current_user['username']}",
                small_font,
                YELLOW,
                screen,
                int(28 * SCALE),
                int(22 * SCALE),
            )

        start_button = pygame.Rect(btn_x, start_y, btn_w, btn_h)
        exit_button = pygame.Rect(btn_x, exit_y, btn_w, btn_h)

        pygame.draw.rect(screen, BLUE, start_button)
        pygame.draw.rect(screen, RED, exit_button)

        start_lbl = font.render("SPUSTIT HRU", True, WHITE)
        exit_lbl = font.render("UKONČIT", True, WHITE)
        screen.blit(
            start_lbl,
            (
                start_button.centerx - start_lbl.get_width() // 2,
                start_button.centery - start_lbl.get_height() // 2,
            ),
        )
        screen.blit(
            exit_lbl,
            (
                exit_button.centerx - exit_lbl.get_width() // 2,
                exit_button.centery - exit_lbl.get_height() // 2,
            ),
        )

        if status_message:
            msg_surf = small_font.render(status_message, True, YELLOW)
            screen.blit(
                msg_surf,
                (WIDTH // 2 - msg_surf.get_width() // 2, int(505 * SCALE)),
            )

        draw_leaderboard(
            screen,
            top_records,
            WIDTH // 2 - int(170 * SCALE),
            int(555 * SCALE),
        )

        start_requested = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                start_requested = True
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = pygame.mouse.get_pos()
                if start_button.collidepoint(pos):
                    start_requested = True
                if exit_button.collidepoint(pos):
                    pygame.quit()
                    sys.exit()

        if start_requested:
            points, max_floor = run_game()
            unlocked = finish_round(current_user, points, max_floor)
            top_records = get_leaderboard(5)
            if unlocked:
                status_message = (
                    f"Uloženo {points} b ({max_floor}F) | Nové: {', '.join(unlocked)}"
                )
            else:
                status_message = f"Uloženo {points} bodů (patro {max_floor})!"

        pygame.display.update()
        clock.tick(60)


if __name__ == "__main__":
    main_menu()