import os
import pygame

pygame.init()
pygame.display.set_mode((1, 1))

base_dir = os.path.dirname(os.path.abspath(__file__))
raw_path = os.path.join(base_dir, "catgirl_fly_raw.png")
out_path = os.path.join(base_dir, "catgirl_fly.png")

raw = pygame.image.load(raw_path).convert_alpha()
w, h = raw.get_size()
bg_color = raw.get_at((4, 4))

clean = pygame.Surface((w, h), pygame.SRCALPHA)
for y in range(h):
    for x in range(w):
        c = raw.get_at((x, y))
        dist = abs(c.r - bg_color.r) + abs(c.g - bg_color.g) + abs(c.b - bg_color.b)
        if dist > 65 and c.a > 20:
            clean.set_at((x, y), c)

bbox = clean.get_bounding_rect()
if bbox.width > 0 and bbox.height > 0:
    clean = clean.subsurface(bbox).copy()

pygame.image.save(clean, out_path)
print(f"Vytvořeno: {out_path} ({clean.get_width()}x{clean.get_height()})")