import math
import os
import random
import sys
import pygame

from catgirl_physics import AnimatedCatgirl
from database_service import (
    get_difficulty_id,
    get_leaderboard,
    login_user,
    register_user,
    save_score,
    unlock_achievement,
)

pygame.init()

current_dir = os.path.dirname(os.path.abspath(__file__))

# Nastavení okna
WIDTH, HEIGHT = 600, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Icy Tower 2.0")

# Barvy
WHITE = (255, 255, 255)
BLUE = (0, 120, 215)
RED = (200, 50, 50)
BLACK = (0, 0, 0)
YELLOW = (255, 220, 80)
PANEL_BG = (15, 25, 45)

title_font = pygame.font.SysFont(None, 60)
font = pygame.font.SysFont(None, 38)
small_font = pygame.font.SysFont(None, 26)

DEFAULT_DIFFICULTY = "Střední"
PLAYER_W, PLAYER_H = 72, 96

# --- NAČTENÍ POZADÍ ---
try:
    image_path = os.path.join(current_dir, "pozadi.png")
    raw_bg = pygame.image.load(image_path)
    background = pygame.transform.smoothscale(raw_bg, (WIDTH, HEIGHT)).convert()
except Exception as e:
    print(f"Chyba při načítání pozadí: {e}")
    background = None


def draw_text(text: str, f, color, surface, x: int, y: int):
    textobj = f.render(text, True, color)
    textrect = textobj.get_rect()
    textrect.topleft = (x, y)
    surface.blit(textobj, textrect)


def get_or_create_demo_player() -> dict | None:
    """Zajistí výchozího hráče v DB, než bude hotové UI přihlašování."""
    hrac = login_user("hrac1", "heslo123")
    if hrac is None:
        new_id = register_user("hrac1", "heslo123", "hrac1@example.com")
        if new_id is not None:
            hrac = {"id_uzivatele": new_id, "uzivatelske_jmeno": "hrac1"}
    return hrac


def finish_round(id_uzivatele: int | None, body: int) -> list[str]:
    """Uloží výsledek kola a vrátí seznam nově odemčených achievementů."""
    unlocked_names: list[str] = []
    if id_uzivatele is None:
        return unlocked_names

    id_obtiznosti = get_difficulty_id(DEFAULT_DIFFICULTY)
    if id_obtiznosti is None:
        print(f"Obtížnost '{DEFAULT_DIFFICULTY}' nebyla v DB nalezena.")
        return unlocked_names

    if save_score(id_uzivatele, id_obtiznosti, body):
        print(f"Uloženo skóre {body} pro uživatele ID {id_uzivatele}.")

    if body >= 100 and unlock_achievement(id_uzivatele, "První stovka"):
        unlocked_names.append("První stovka")

    if body >= 1000 and unlock_achievement(id_uzivatele, "Mistr věže"):
        unlocked_names.append("Mistr věže")

    return unlocked_names


def draw_leaderboard(surface, top_records: list[dict], x: int, y: int):
    panel = pygame.Rect(x - 12, y - 10, 344, 175)
    pygame.draw.rect(surface, PANEL_BG, panel)
    pygame.draw.rect(surface, WHITE, panel, width=1)

    draw_text("TOP ŽEBŘÍČEK", small_font, YELLOW, surface, x, y)
    if not top_records:
        draw_text("Zatím žádná uložená skóre", small_font, WHITE, surface, x, y + 30)
        return

    for idx, row in enumerate(top_records[:5], start=1):
        line = f"{idx}. {row['uzivatelske_jmeno']} - {row['body']} b"
        draw_text(line, small_font, WHITE, surface, x, y + idx * 27)


def run_game() -> int:
    """Spustí herní smyčku Icy Tower 2.0 s postupným zrychlováním a vrátí skóre."""
    clock = pygame.time.Clock()

    player = AnimatedCatgirl(
        x=WIDTH // 2 - PLAYER_W // 2,
        y=HEIGHT - 176,
        base_dir=current_dir,
        width=PLAYER_W,
        height=PLAYER_H,
    )

    # Postupné zrychlování věže
    base_scroll_speed = 0.55
    max_scroll_speed = 3.2
    speed_per_floor = 0.035

    # Plošiny: [x, y, width, height, cislo_patra]
    platforms = [[100, HEIGHT - 80, WIDTH - 200, 18, 0]]
    highest_floor = 0
    score = 0

    for i in range(1, 9):
        pw = random.randint(110, 170)
        px = random.randint(20, WIDTH - pw - 20)
        py = HEIGHT - 80 - i * 95
        platforms.append([px, py, pw, 18, i])

    while True:
        dt = clock.tick(60) / 1000.0

        # --- OVLÁDÁNÍ ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return score
                if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    player.queue_jump(buffer_frames=6)

        keys = pygame.key.get_pressed()
        move_dir = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_dir -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_dir += 1
        player.apply_horizontal_input(move_dir)

        # Fyzikální krok postavy a kontrola nového patra
        reached_floor = player.step_physics(dt, platforms, WIDTH)
        if reached_floor > highest_floor:
            highest_floor = reached_floor
            score = highest_floor * 25

        # Automatický posun věže dolů, když hráč stoupá
        if player.y < HEIGHT * 0.42:
            diff = HEIGHT * 0.42 - player.y
            player.y = HEIGHT * 0.42
            for plat in platforms:
                plat[1] += diff

        # Odstranění spodních plošin a generování nových nahoře
        platforms = [p for p in platforms if p[1] < HEIGHT + 30]
        while len(platforms) < 9:
            top_plat = min(platforms, key=lambda p: p[1])
            next_floor = top_plat[4] + 1
            pw = max(85, random.randint(105, 165) - min(next_floor * 2, 45))
            px = random.randint(20, WIDTH - pw - 20)
            py = top_plat[1] - random.randint(85, 105)
            platforms.append([px, py, pw, 18, next_floor])

        # Aktuální rychlost posunu věže podle dosaženého patra
        current_scroll_speed = min(
            max_scroll_speed,
            base_scroll_speed + highest_floor * speed_per_floor,
        )
        for plat in platforms:
            plat[1] += current_scroll_speed

        # --- VYKRESLENÍ ---
        if background:
            screen.blit(background, (0, 0))
        else:
            screen.fill((25, 35, 55))

        for px, py, pw, ph, floor_num in platforms:
            pygame.draw.rect(screen, (180, 225, 255), (int(px), int(py), int(pw), int(ph)))
            if floor_num > 0 and floor_num % 5 == 0:
                draw_text(f"{floor_num}F", small_font, YELLOW, screen, int(px) + 6, int(py) - 2)

        player.draw(screen)

        # Horní lišta
        draw_text(f"Skóre: {score}", small_font, WHITE, screen, 20, 18)
        draw_text(f"Patro: {highest_floor}", small_font, YELLOW, screen, 20, 44)
        draw_text(f"Rychlost: {current_scroll_speed:.2f}", small_font, WHITE, screen, 20, 70)
        draw_text(f"FPS: {int(clock.get_fps())}", small_font, WHITE, screen, 20, 96)
        draw_text("A/D nebo šipky, Skok: W/Mezerník", small_font, WHITE, screen, WIDTH - 295, 18)

        # Pád pod okraj = konec kola
        if player.y > HEIGHT:
            return score

        pygame.display.flip()


def main_menu():
    clock = pygame.time.Clock()
    hrac = get_or_create_demo_player()
    top_records = get_leaderboard(5)
    status_message = ""

    while True:
        # --- VYKRESLENÍ POZADÍ ---
        if background:
            screen.blit(background, (0, 0))
        else:
            screen.fill(WHITE)

        # --- POHYBLIVÝ NADPIS SE STÍNEM ---
        tik = pygame.time.get_ticks() * 0.005
        offset_y = math.sin(tik) * 10

        text_x = 160
        text_y = 85

        draw_text("Icy Tower 2.0", title_font, BLACK, screen, text_x + 3, text_y + int(offset_y) + 3)
        draw_text("Icy Tower 2.0", title_font, WHITE, screen, text_x, text_y + int(offset_y))

        # --- TLAČÍTKA ---
        start_button = pygame.Rect(190, 265, 220, 50)
        exit_button = pygame.Rect(190, 335, 220, 50)

        pygame.draw.rect(screen, BLUE, start_button)
        pygame.draw.rect(screen, RED, exit_button)

        draw_text("SPUSTIT HRU", font, WHITE, screen, 205, 277)
        draw_text("UKONČIT", font, WHITE, screen, 235, 347)

        if status_message:
            draw_text(status_message, small_font, YELLOW, screen, 90, 405)

        # --- ŽEBŘÍČEK ---
        draw_leaderboard(screen, top_records, 140, 455)

        # --- ZPRACOVÁNÍ UDÁLOSTÍ ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = pygame.mouse.get_pos()

                if start_button.collidepoint(pos):
                    dosazene_body = run_game()
                    unlocked = finish_round(
                        hrac["id_uzivatele"] if hrac else None,
                        dosazene_body,
                    )
                    top_records = get_leaderboard(5)
                    if unlocked:
                        status_message = (
                            f"Uloženo {dosazene_body} b! Nové: {', '.join(unlocked)}"
                        )
                    else:
                        status_message = f"Konec kola: uloženo {dosazene_body} bodů!"

                elif exit_button.collidepoint(pos):
                    pygame.quit()
                    sys.exit()

        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main_menu()