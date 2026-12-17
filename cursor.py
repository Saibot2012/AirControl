import pyautogui
from oneEuro import OneEuroFilter

pyautogui.PAUSE = 0


class CursorController:
    def __init__(self, box_min=0.2, box_max=0.8, alpha=0.3):
        self.screen_w, self.screen_h = pyautogui.size()
        self.box_min, self.box_max = box_min, box_max
        self.fx = OneEuroFilter(min_cutoff=2.0, beta=0.05)
        self.fy = OneEuroFilter(min_cutoff=2.0, beta=0.05)
        self.smooth_x = self.screen_w / 2
        self.smooth_y = self.screen_h / 2
        self.enabled = False

    def update(self, x, y, t):
        """x, y: the palm landmark's position (0..1). Moves the cursor if enabled."""
        x = 1 - x
        nx = (x - self.box_min) / (self.box_max - self.box_min)
        nx = max(0, min(1, nx))
        ny = (y - self.box_min) / (self.box_max - self.box_min)
        ny = max(0, min(1, ny))
        target_x = 2 + nx * (self.screen_w - 4)
        target_y = 2 + ny * (self.screen_h - 4)
        self.smooth_x = self.fx(target_x, t)
        self.smooth_y = self.fy(target_y, t)
        if self.enabled:
            pyautogui.moveTo(self.smooth_x, self.smooth_y)

    def toggle(self):
        self.enabled = not self.enabled