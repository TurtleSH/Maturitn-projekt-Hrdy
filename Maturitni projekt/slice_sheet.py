import os
import pygame

pygame.init()
pygame.display.set_mode((1, 1))

base_dir = os.path.dirname(os.path.abspath(__file__))
raw_path = os.path.join(base_dir, "catgirl_sheet_raw.png")
out_path = os.path.join(base_dir, "catgirl_sheet_clean.png")

NUM_FRAMES = 6
TARGET_W = 64
TARGET_H = 84

raw = pygame.image.load(raw_path).convert_alpha()
w, h = raw.get_size()
col_w = w // NUM_FRAMES

# Purpurové pozadí kolem snímků (odlišné od postavy)
bg_color = raw.get_at((4, 4))

mask = pygame.Surface((w, h), pygame.SRCALPHA)
for y in range(h):
    for x in range(w):
        c = raw.get_at((x, y))
        dist = abs(c.r - bg_color.r) + abs(c.g - bg_color.g) + abs(c.b - bg_color.b)
        if dist > 65 and c.a > 20:
            mask.set_at((x, y), c)

frames = []
max_w = 1
max_h = 1

for i in range(NUM_FRAMES):
    x0 = i * col_w
    x1 = w if i == NUM_FRAMES - 1 else (i + 1) * col_w
    part = mask.subsurface(pygame.Rect(x0, 0, x1 - x0, h))
    box = part.get_bounding_rect()
    if box.width > 0 and box.height > 0:
        cropped = part.subsurface(box).copy()
    else:
        cropped = pygame.Surface((16, 16), pygame.SRCALPHA)
    frames.append(cropped)
    max_w = max(max_w, cropped.get_width())
    max_h = max(max_h, cropped.get_height())

sheet = pygame.Surface((TARGET_W * NUM_FRAMES, TARGET_H), pygame.SRCALPHA)

for i, fr in enumerate(frames):
    canvas = pygame.Surface((max_w, max_h), pygame.SRCALPHA)
    # Vystředí vodorovně, zarovná na chodidla dole
    cx = (max_w - fr.get_width()) // 2
    cy = max_h - fr.get_height()
    canvas.blit(fr, (cx, cy))
    scaled = pygame.transform.scale(canvas, (TARGET_W, TARGET_H))
    sheet.blit(scaled, (i * TARGET_W, 0))

pygame.image.save(sheet, out_path)
print(f"Vytvořeno: {out_path} ({TARGET_W * NUM_FRAMES}x{TARGET_H})")