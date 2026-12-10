import os
import pygame


class CatgirlAnimator:
    def __init__(
        self,
        sheet_path: str,
        frame_w: int = 56,
        frame_h: int = 76,
        fly_path: str | None = None,
    ):
        self.frames_right: list[pygame.Surface] = []
        self.frames_left: list[pygame.Surface] = []
        self.fly_right: pygame.Surface | None = None
        self.fly_left: pygame.Surface | None = None
        self.idle_timer = 0.0
        self.idle_idx = 0
        self.run_timer = 0.0
        self.run_idx = 0
        self.air_timer = 0.0
        self.loaded = False

        if not os.path.exists(sheet_path):
            return

        sheet = pygame.image.load(sheet_path).convert_alpha()
        num_frames = 6
        actual_w = sheet.get_width() // num_frames
        actual_h = sheet.get_height()

        for i in range(num_frames):
            rect = pygame.Rect(i * actual_w, 0, actual_w, actual_h)
            frame = sheet.subsurface(rect).copy()
            if (actual_w, actual_h) != (frame_w, frame_h):
                frame = pygame.transform.scale(frame, (frame_w, frame_h))
            self.frames_right.append(frame)
            self.frames_left.append(pygame.transform.flip(frame, True, False))

        fly_file = fly_path or os.path.join(os.path.dirname(sheet_path), "catgirl_fly.png")
        if os.path.exists(fly_file):
            raw_fly = pygame.image.load(fly_file).convert_alpha()
            bbox = raw_fly.get_bounding_rect()
            if bbox.width > 0 and bbox.height > 0:
                cropped_fly = raw_fly.subsurface(bbox).copy()
            else:
                cropped_fly = raw_fly
            fly_w = int(frame_w * 1.25)
            fly_h = int(frame_h * 0.95)
            self.fly_right = pygame.transform.scale(cropped_fly, (fly_w, fly_h))
            self.fly_left = pygame.transform.flip(self.fly_right, True, False)

        self.loaded = len(self.frames_right) == num_frames

    def get_frame(
        self,
        dt: float,
        vel_x: float,
        vel_y: float,
        grounded: bool,
        facing_left: bool,
        flying: bool = False,
    ) -> pygame.Surface | None:
        if not self.loaded:
            return None

        pool = self.frames_left if facing_left else self.frames_right

        if flying and not grounded:
            self.run_timer = 0.0
            self.idle_timer = 0.0
            if facing_left and self.fly_left:
                return self.fly_left
            if not facing_left and self.fly_right:
                return self.fly_right
            return pool[4]

        if grounded:
            self.air_timer = 0.0
        else:
            self.air_timer += dt

        if not grounded and self.air_timer > 0.08:
            self.run_timer = 0.0
            self.idle_timer = 0.0
            return pool[4] if vel_y < -0.6 else pool[5]

        if abs(vel_x) > 0.35:
            self.idle_timer = 0.0
            self.run_timer += dt
            if self.run_timer >= 0.11:
                self.run_timer = 0.0
                self.run_idx = 1 - self.run_idx
            return pool[2 + self.run_idx]

        self.run_timer = 0.0
        self.idle_timer += dt
        if self.idle_timer >= 0.38:
            self.idle_timer = 0.0
            self.idle_idx = 1 - self.idle_idx
        return pool[self.idle_idx]