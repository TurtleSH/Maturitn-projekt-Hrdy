import math
import os
import pygame


class Spring1D:
    """Jednoduchý 1D harmonický oscilátor s tlumením (pružina pro fyziku pohybu)."""

    def __init__(self, value: float = 0.0, stiffness: float = 180.0, damping: float = 16.0):
        self.value = value
        self.velocity = 0.0
        self.stiffness = stiffness
        self.damping = damping

    def impulse(self, dv: float):
        self.velocity += dv

    def update(self, dt: float, target: float = 0.0):
        # F = -k * (x - target) - c * v
        force = -self.stiffness * (self.value - target) - self.damping * self.velocity
        self.velocity += force * dt
        self.value += self.velocity * dt


class AnimatedCatgirl:
    """Plně animovaná postava s fyzikou (squash & stretch, pružiny na ocasu/uších, setrvačnost)."""

    def __init__(
        self,
        x: float,
        y: float,
        base_dir: str,
        width: int = 72,
        height: int = 96,
    ):
        self.x = float(x)
        self.y = float(y)
        self.width = width
        self.height = height

        self.vel_x = 0.0
        self.vel_y = 0.0
        self.prev_vel_x = 0.0
        self.prev_vel_y = 0.0

        self.gravity = 0.48
        self.jump_strength = -12.5
        self.move_speed = 6.0

        self.grounded = False
        self.coyote_timer = 0
        self.jump_buffer_timer = 0
        self.facing_left = False
        self.walk_phase = 0.0
        self.idle_time = 0.0

        # Fyzikální proměnné (squash & stretch + pružiny)
        self.squash = Spring1D(value=0.0, stiffness=240.0, damping=18.0)  # záporné = širší/nižší, kladné = vyšší/užší
        self.ear_l = Spring1D(value=0.0, stiffness=160.0, damping=12.0)
        self.ear_r = Spring1D(value=0.0, stiffness=160.0, damping=12.0)

        # Řetěz bodů ocasu v lokálních souřadnicích [x, y, vx, vy]
        self.tail_nodes = [[0.0, 0.0, 0.0, 0.0] for _ in range(6)]

        self.sprite = self._load_optional_sprite(base_dir)

    def _load_optional_sprite(self, base_dir: str) -> pygame.Surface | None:
        for fname in ("catgirl_idle.png", "catgirl.png", "kessiko-1_2.jpg"):
            fpath = os.path.join(base_dir, fname)
            if os.path.exists(fpath):
                try:
                    img = pygame.image.load(fpath).convert_alpha()
                    return pygame.transform.scale(img, (self.width, self.height))
                except Exception:
                    return None
        return None

    def get_hitbox(self) -> pygame.Rect:
        """Přesný hitbox pro kolize s plošinami."""
        return pygame.Rect(
            int(self.x) + int(self.width * 0.25),
            int(self.y) + int(self.height * 0.06),
            int(self.width * 0.5),
            int(self.height * 0.94),
        )

    def queue_jump(self, buffer_frames: int = 6):
        self.jump_buffer_timer = buffer_frames

    def apply_horizontal_input(self, move_dir: int):
        """move_dir: -1 vlevo, +1 vpravo, 0 bez směrového vstupu."""
        if move_dir < 0:
            self.vel_x = -self.move_speed
            self.facing_left = True
        elif move_dir > 0:
            self.vel_x = self.move_speed
            self.facing_left = False
        else:
            self.vel_x = 0.0

    def step_physics(self, dt: float, platforms: list, screen_width: int) -> int:
        """
        Provede jeden fyzikální krok.
        Vrací nejvyšší nové dosažené číslo patra (nebo 0, pokud žádné nové).
        """
        dt = min(dt, 0.05)
        self.idle_time += dt

        if self.jump_buffer_timer > 0:
            self.jump_buffer_timer -= 1
        if self.coyote_timer > 0:
            self.coyote_timer -= 1

        # Zrychlení pro reaktivní fyziku doplňků
        accel_x = (self.vel_x - self.prev_vel_x) / max(dt, 1e-4)
        accel_y = (self.vel_y - self.prev_vel_y) / max(dt, 1e-4)

        # Horizontální pohyb + odraz od stěn
        self.x += self.vel_x
        if self.x < 0:
            self.x = 0.0
            self.vel_x = -self.vel_x * 0.5
            self.facing_left = False
            self.squash.impulse(-1.4)
        elif self.x + self.width > screen_width:
            self.x = float(screen_width - self.width)
            self.vel_x = -self.vel_x * 0.5
            self.facing_left = True
            self.squash.impulse(-1.4)

        # Vertikální pohyb a gravitace
        was_grounded = self.grounded
        impact_vel = self.vel_y
        self.vel_y += self.gravity
        prev_bottom = self.y + self.height
        self.y += self.vel_y
        self.grounded = False

        newly_reached_floor = 0

        # Kolize s plošinami při pádu
        if self.vel_y >= 0:
            hitbox = self.get_hitbox()
            for plat in platforms:
                px, py, pw, ph, floor_num = plat
                plat_rect = pygame.Rect(int(px), int(py), int(pw), int(ph))
                if hitbox.colliderect(plat_rect) and prev_bottom <= py + 14:
                    self.y = float(py - self.height)
                    if not was_grounded and impact_vel > 2.0:
                        # Stlačení postavy úměrné rychlosti dopadu
                        squash_amount = -min(0.32, impact_vel * 0.024) * 12.0
                        self.squash.impulse(squash_amount)
                        self.ear_l.impulse(impact_vel * 0.6)
                        self.ear_r.impulse(impact_vel * 0.6)
                    self.vel_y = 0.0
                    self.grounded = True
                    self.coyote_timer = 6
                    if floor_num > 0:
                        newly_reached_floor = floor_num
                    break

        # Provedení skoku (coyote time + jump buffer)
        if self.jump_buffer_timer > 0 and self.coyote_timer > 0:
            self.vel_y = self.jump_strength
            self.grounded = False
            self.coyote_timer = 0
            self.jump_buffer_timer = 0
            # Natažení při odrazu nahoru
            self.squash.impulse(2.6)
            self.ear_l.impulse(4.5)
            self.ear_r.impulse(4.5)

        # Postup kroku při pohybu po zemi
        if self.grounded and abs(self.vel_x) > 0.2:
            self.walk_phase += dt * (abs(self.vel_x) * 2.4)
        else:
            self.walk_phase += dt * 2.0

        # Aktualizace pružin a ocasu
        self.squash.update(dt, target=0.0)
        dir_sign = -1.0 if self.facing_left else 1.0
        target_ear = -dir_sign * (self.vel_x * 0.04) - self.vel_y * 0.025
        self.ear_l.update(dt, target=target_ear + math.sin(self.idle_time * 3.5) * 0.05)
        self.ear_r.update(dt, target=target_ear - math.sin(self.idle_time * 3.5) * 0.05)

        self._update_tail_physics(dt, accel_x, accel_y)

        self.prev_vel_x = self.vel_x
        self.prev_vel_y = self.vel_y
        return newly_reached_floor

    def _update_tail_physics(self, dt: float, accel_x: float, accel_y: float):
        """Simuluje řetězec segmentů ocasu s gravitací, setrvačností a pružinovou vazbou."""
        dir_sign = -1.0 if self.facing_left else 1.0
        # Kořen ocasu v lokálních px vůči středu postavy
        root_x = -dir_sign * 9.0
        root_y = self.height * 0.64

        self.tail_nodes[0][0] = root_x
        self.tail_nodes[0][1] = root_y

        seg_len = 6.5
        stiffness = 140.0
        damping = 10.0

        for i in range(1, len(self.tail_nodes)):
            prev_x, prev_y = self.tail_nodes[i - 1][0], self.tail_nodes[i - 1][1]
            nx, ny, nvx, nvy = self.tail_nodes[i]

            # Přirozený tvar ocasu směrem dozadu a mírně nahoru
            ideal_x = prev_x - dir_sign * seg_len
            ideal_y = prev_y - seg_len * (0.35 - i * 0.08) + math.sin(self.idle_time * 5.0 + i) * 1.4

            # Reakce na zrychlení postavy (setrvačnost)
            inertia_x = -accel_x * 0.0035 * (i * 0.45)
            inertia_y = -accel_y * 0.0025 * (i * 0.45)

            fx = (ideal_x - nx) * stiffness + inertia_x - nvx * damping
            fy = (ideal_y - ny) * stiffness + inertia_y - nvy * damping

            nvx += fx * dt
            nvy += fy * dt
            nx += nvx * dt
            ny += nvy * dt

            # Omezení maximální vzdálenosti od předchozího uzlu
            dx = nx - prev_x
            dy = ny - prev_y
            dist = math.hypot(dx, dy)
            if dist > seg_len * 1.35 and dist > 1e-5:
                nx = prev_x + (dx / dist) * seg_len * 1.35
                ny = prev_y + (dy / dist) * seg_len * 1.35

            self.tail_nodes[i] = [nx, ny, nvx, nvy]

    def draw(self, surface: pygame.Surface):
        """Vykreslí postavu včetně fyzikálních deformací a ocasu."""
        sq = max(-0.26, min(0.26, self.squash.value))
        scale_x = 1.0 - sq
        scale_y = 1.0 + sq

        draw_w = max(16, int(self.width * scale_x))
        draw_h = max(16, int(self.height * scale_y))
        draw_x = int(self.x + (self.width - draw_w) * 0.5)
        draw_y = int(self.y + (self.height - draw_h))

        # 1. Vykreslení fyzikálního ocasu v prostoru scény
        cx = self.x + self.width * 0.5
        world_tail = [(cx + n[0], self.y + n[1]) for n in self.tail_nodes]
        if len(world_tail) >= 2:
            for i in range(len(world_tail) - 1):
                p1 = (int(world_tail[i][0]), int(world_tail[i][1]))
                p2 = (int(world_tail[i + 1][0]), int(world_tail[i + 1][1]))
                thickness = max(3, 7 - i)
                pygame.draw.line(surface, (24, 22, 32), p1, p2, thickness + 2)
                col = (212, 206, 232) if i >= 3 else (168, 158, 198)
                pygame.draw.line(surface, col, p1, p2, thickness)

        # 2. Pokud existuje načtený obrázek, použijeme ho s fyzikálním squash & stretch
        if self.sprite is not None:
            img = pygame.transform.scale(self.sprite, (draw_w, draw_h))
            if self.facing_left:
                img = pygame.transform.flip(img, True, False)
            surface.blit(img, (draw_x, draw_y))
            return

        # 3. Detailní pixel-art kresba přímo v modulu (styl předlohy)
        base_px_w, base_px_h = 24, 32
        canvas = pygame.Surface((base_px_w, base_px_h), pygame.SRCALPHA)

        hair_light = (212, 206, 232)
        hair_mid = (168, 158, 198)
        hair_dark = (112, 102, 148)
        skin_light = (212, 168, 134)
        skin_mid = (176, 132, 102)
        skin_dark = (126, 90, 70)
        eye_cyan = (108, 196, 198)
        top_purple = (146, 126, 178)
        shorts_blue = (44, 72, 136)
        boot_dark = (48, 44, 72)
        boot_purple = (88, 72, 148)
        outline = (24, 22, 32)

        stride = int(math.sin(self.walk_phase) * 2) if self.grounded and abs(self.vel_x) > 0.2 else 0
        if not self.grounded:
            stride = -2 if self.vel_y < 0 else 2

        # Nohy a vysoké boty
        pygame.draw.rect(canvas, outline, (6, 20 + stride, 5, 11))
        pygame.draw.rect(canvas, boot_dark, (7, 21 + stride, 3, 9))
        pygame.draw.rect(canvas, boot_purple, (7, 25 + stride, 3, 4))

        pygame.draw.rect(canvas, outline, (13, 20 - stride, 5, 11))
        pygame.draw.rect(canvas, boot_dark, (14, 21 - stride, 3, 9))
        pygame.draw.rect(canvas, boot_purple, (14, 25 - stride, 3, 4))

        # Kraťasy a fialový crop top
        pygame.draw.rect(canvas, outline, (7, 17, 10, 5))
        pygame.draw.rect(canvas, shorts_blue, (8, 18, 8, 3))
        pygame.draw.rect(canvas, outline, (7, 12, 10, 6))
        pygame.draw.rect(canvas, top_purple, (8, 13, 8, 4))

        # Ruce
        arm_y = 13 - (2 if not self.grounded and self.vel_y < 0 else 0)
        pygame.draw.rect(canvas, outline, (4, arm_y, 3, 7))
        pygame.draw.rect(canvas, skin_mid, (5, arm_y + 1, 2, 5))
        pygame.draw.rect(canvas, outline, (17, arm_y, 3, 7))
        pygame.draw.rect(canvas, skin_light, (17, arm_y + 1, 2, 5))

        # Hlava, vlasy a kočičí uši
        ear_l_off = int(max(-2, min(2, self.ear_l.value * 3)))
        ear_r_off = int(max(-2, min(2, self.ear_r.value * 3)))

        pygame.draw.rect(canvas, outline, (5, 2, 14, 11))
        pygame.draw.rect(canvas, hair_mid, (6, 3, 12, 9))
        pygame.draw.rect(canvas, hair_light, (7, 3, 10, 5))

        # Kočičí uši
        pygame.draw.rect(canvas, outline, (5, 0 + ear_l_off, 4, 4))
        pygame.draw.rect(canvas, hair_light, (6, 1 + ear_l_off, 2, 2))
        pygame.draw.rect(canvas, outline, (15, 0 + ear_r_off, 4, 4))
        pygame.draw.rect(canvas, hair_light, (16, 1 + ear_r_off, 2, 2))

        # Obličej a oči
        pygame.draw.rect(canvas, skin_mid, (7, 6, 10, 6))
        pygame.draw.rect(canvas, skin_light, (8, 6, 8, 3))
        pygame.draw.rect(canvas, hair_dark, (7, 6, 10, 2))

        # Oči (při skoku veselé obloučky)
        if not self.grounded and self.vel_y < -1.5:
            pygame.draw.rect(canvas, outline, (8, 8, 3, 1))
            pygame.draw.rect(canvas, outline, (13, 8, 3, 1))
        else:
            pygame.draw.rect(canvas, outline, (8, 8, 3, 3))
            pygame.draw.rect(canvas, eye_cyan, (9, 8, 2, 2))
            pygame.draw.rect(canvas, outline, (13, 8, 3, 3))
            pygame.draw.rect(canvas, eye_cyan, (14, 8, 2, 2))

        pygame.draw.rect(canvas, skin_dark, (11, 10, 2, 1))

        # Zvětšení se zachováním ostrých pixelů + squash & stretch
        scaled_canvas = pygame.transform.scale(canvas, (draw_w, draw_h))
        if self.facing_left:
            scaled_canvas = pygame.transform.flip(scaled_canvas, True, False)
        surface.blit(scaled_canvas, (draw_x, draw_y))