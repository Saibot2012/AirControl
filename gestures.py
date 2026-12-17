import pyautogui
from pyautogui import click, scroll

from oneEuro import OneEuroFilter

class PinchController:
    def __init__(self, press=0.35, release=0.60, drag_threshold=0.3, scroll_gain=5000):
        self.press, self.release = press, release
        self.drag_threshold = drag_threshold
        self.scroll_gain = scroll_gain
        self.state = "IDLE"            # IDLE, UNDECIDED or SCROLLING
        self.seen_release = False
        self.start_y = 0.0             # palm y when the pinch started
        self.last_y = 0.0              # palm y last frame (for scrolling)
        self.fy = OneEuroFilter(min_cutoff=2.0, beta=0.05)

    def update(self, pinch, palm_y, hand_size, t):
        """Call every frame. Returns True while the cursor should be frozen."""
        palm_y = self.fy(palm_y, t)
        if pinch > self.release:
            self.seen_release = True

        if self.state == "IDLE":
            if self.seen_release and pinch < self.press:
                self.start_y = palm_y
                self.last_y = palm_y
                self.state = "UNDECIDED"

        elif self.state == "UNDECIDED":
            if pinch > self.release:
                pyautogui.click()
                self.state = "IDLE"
            elif abs(palm_y - self.start_y) > self.drag_threshold * hand_size:
                self.state = "SCROLLING"
                self.last_y = palm_y

        elif self.state == "SCROLLING":
            if pinch > self.release:
                self.state = 'IDLE'
            else:
                dy = palm_y - self.last_y
                pyautogui.scroll(int(dy * self.scroll_gain))
                self.last_y = palm_y

        return self.state != "IDLE"

class TwoHandActions:
    def __init__(self, press=0.35, release=0.60, scroll_gain=6000):
        self.press, self.release = press, release
        self.scroll_gain = scroll_gain
        self.click_down = False  # index pinch currently held?
        self.scrolling = False  # middle pinch currently held?
        self.last_y = 0.0
        self.scroll_rest = 0.0
        self.fy = OneEuroFilter(min_cutoff=2.0, beta=0.05)

    def update(self, index_pinch, middle_pinch, palm_y, t):
        palm_y = self.fy(palm_y, t)

        # --- click: thumb + index, fires the moment you pinch ---
        if not self.click_down and index_pinch < self.press:
            self.click_down = True
            pyautogui.click()
        elif self.click_down and index_pinch > self.release:
            self.click_down = False


        # --- scroll: thumb + middle, pinch and drag ---
        if not self.scrolling and middle_pinch < self.press:
            self.scrolling = True
            self.last_y = palm_y
        elif self.scrolling and middle_pinch > self.release:
            self.scrolling = False
        elif self.scrolling:
            dy = palm_y - self.last_y
            amount = dy * self.scroll_gain + self.scroll_rest
            steps = int(amount)
            self.scroll_rest = amount - steps
            if steps:
                pyautogui.scroll(steps)
            self.last_y = palm_y

class Clutch:
        def __init__(self, enter_curl=0.9, exit_curl=1.3, enter_ext=1.6, exit_ext=1.5):
            self.enter_curl = enter_curl
            self.exit_curl = exit_curl
            self.enter_ext = enter_ext
            self.exit_ext = exit_ext
            self.active = False

        def update(self, curl, ext):
            if not self.active and curl < 0.9 and ext > 1.6:
                self.active = True
            elif self.active and (curl > 1.3 or ext < 1.5):
                self.active = False
            return self.active

