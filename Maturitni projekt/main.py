import math
import os
import random
import sys
import pygame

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
ICE_BLUE = (175, 220, 250)
PLAYER_COLOR = (170, 155, 210)
PLAYER_OUTLINE = (22, 20, 30)

title_font = pygame.font.SysFont(None, 60)
font = pygame.font.SysFont(None, 40)
small_font = pygame.font.SysFont(None, 26)

# --- NAČTENÍ POZADÍ ---
try:
    image_path = os.path.join(current_dir, "pozadi.png")
    background = pygame.image.load(image_path).convert()
    background = pygame.transform.scale(background, (WIDTH, HEIGHT))
except Exception as e:
    print(f"Chyba při načítání pozadí: {e}")
    background = None


def draw_text(text, f, color, surface, x, y):
    textobj = f.render(text, True, color)
    textrect = textobj.get_rect()
    textrect.topleft = (x, y)
    surface.blit(textobj, textrect)


def run_game():
    """Spustí herní smyčku a vrátí dosažené skóre."""
    clock = pygame.time.Clock()

    player_w, player_h = 44, 64
    player_x = WIDTH // 2 - player_w // 2
    player_y = HEIGHT - 80 - player_h
    vel_x = 0.0
    vel_y = 0.0

    move_speed = 6.0
    gravity = 0.48
    jump_strength = -12.8
    grounded = False
    facing_left = False

    # Plošiny: [x, y, šířka, výška, číslo_patra]
    platforms = [[80, HEIGHT - 80, WIDTH - 160, 18, 0]]
    highest_floor = 0
    score = 0

    for i in range(1, 9):
        pw = random.randint(110, 170)
        px = random.randint(20, WIDTH - pw - 20)
        py = HEIGHT - 80 - i * 95
        platforms.append([px, py, pw, 18, i])

    while True:
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return score
                if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and grounded:
                    vel_y = jump_strength
                    grounded = False

        keys = pygame.key.get_pressed()
        vel_x = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            vel_x = -move_speed
            facing_left = True
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            vel_x = move_speed
            facing_left = False

        # Horizontální pohyb a okraje okna
        player_x += vel_x
        if player_x < 0:
            player_x = 0.0
        elif player_x + player_w > WIDTH:
            player_x = float(WIDTH - player_w)

        # Vertikální pohyb a kolize shora na plošiny
        prev_bottom = player_y + player_h
        vel_y += gravity
        player_y += vel_y
        grounded = False

        if vel_y >= 0:
            player_rect = pygame.Rect(int(player_x), int(player_y), player_w, player_h)
            for plat in platforms:
                px, py, pw, ph, floor_num = plat
                plat_rect = pygame.Rect(int(px), int(py), int(pw), int(ph))
                if player_rect.colliderect(plat_rect) and prev_bottom <= py + 14:
                    player_y = float(py - player_h)
                    vel_y = 0.0
                    grounded = True
                    if floor_num > highest_floor:
                        highest_floor = floor_num
                        score = highest_floor * 25
                    break

        # Posun kamery vzhůru, když hráč vyletí výš
        if player_y < HEIGHT * 0.42:
            diff = HEIGHT * 0.42 - player_y
            player_y = HEIGHT * 0.42
            for plat in platforms:
                plat[1] += diff

        # Pomalé automatické sjíždění věže
        scroll_speed = min(3.0, 0.5 + highest_floor * 0.03)
        for plat in platforms:
            plat[1] += scroll_speed

        # Mazání spodních plošin a generování nových nahoře
        platforms = [p for p in platforms if p[1] < HEIGHT + 30]
        while len(platforms) < 9:
            top_plat = min(platforms, key=lambda p: p[1])
            next_floor = top_plat[4] + 1
            pw = max(85, random.randint(105, 165) - min(next_floor * 2, 45))
            px = random.randint(20, WIDTH - pw - 20)
            py = top_plat[1] - random.randint(85, 105)
            platforms.append([px, py, pw, 18, next_floor])

        # --- VYKRESLENÍ ---
        if background:
            screen.blit(background, (0, 0))
        else:
            screen.fill((25, 35, 55))

        for px, py, pw, ph, floor_num in platforms:
            pygame.draw.rect(screen, ICE_BLUE, (int(px), int(py), int(pw), int(ph)))
            if floor_num > 0 and floor_num % 5 == 0:
                draw_text(f"{floor_num}F", small_font, YELLOW, screen, int(px) + 6, int(py) - 2)

        p_rect = pygame.Rect(int(player_x), int(player_y), player_w, player_h)
        pygame.draw.rect(screen, PLAYER_COLOR, p_rect)
        pygame.draw.rect(screen, PLAYER_OUTLINE, p_rect, width=2)

        # Indikátor směru pohledu
        eye_x = int(player_x + 8) if facing_left else int(player_x + player_w - 14)
        pygame.draw.rect(screen, BLACK, (eye_x, int(player_y + 14), 6, 6))

        draw_text(f"Skóre: {score}", small_font, WHITE, screen, 20, 18)
        draw_text(f"Patro: {highest_floor}", small_font, YELLOW, screen, 20, 44)
        draw_text("A/D / Šipky = pohyb, Mezerník/W = skok, ESC = menu", small_font, WHITE, screen, 20, HEIGHT - 32)

        # Pád pod okraj obrazovky
        if player_y > HEIGHT:
            return score

        pygame.display.flip()


def main_menu():
    clock = pygame.time.Clock()
    last_score = None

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
        text_y = 100

        # 1. Černý stín
        draw_text("Icy Tower 2.0", title_font, BLACK, screen, text_x + 3, text_y + int(offset_y) + 3)
        # 2. Hlavní bílý text
        draw_text("Icy Tower 2.0", title_font, WHITE, screen, text_x, text_y + int(offset_y))

        # --- TLAČÍTKA ---
        start_button = pygame.Rect(200, 350, 200, 50)
        exit_button = pygame.Rect(200, 450, 200, 50)

        pygame.draw.rect(screen, BLUE, start_button)
        pygame.draw.rect(screen, RED, exit_button)

        draw_text("SPUSTIT HRU", font, WHITE, screen, 206, 360)
        draw_text("UKONČIT", font, WHITE, screen, 235, 460)

        if last_score is not None:
            draw_text(f"Poslední skóre: {last_score}", small_font, YELLOW, screen, 215, 520)

        # --- ZPRACOVÁNÍ UDÁLOSTÍ ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    pos = pygame.mouse.get_pos()
                    if start_button.collidepoint(pos):
                        last_score = run_game()
                    if exit_button.collidepoint(pos):
                        pygame.quit()
                        sys.exit()

        pygame.display.update()
        clock.tick(60)


if __name__ == "__main__":
    main_menu()