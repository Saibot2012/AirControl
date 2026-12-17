import pyautogui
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