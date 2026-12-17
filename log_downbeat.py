"""
AirControl, experiment 1: what does a wrist downbeat look like?

Tracks one hand, measures the wrist(0) -> middle knuckle(9) line every frame,
and logs it to a CSV so you can plot it afterwards.

Setup:
    pip install mediapipe opencv-python numpy
    Download the model into this folder:
    https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task

Run:
    python log_downbeat.py
    Do 5 slow flicks, 5 fast flicks, then move your hand around normally.
    Press q to stop. The data is saved to downbeat_log.csv.
"""
import csv
import math
import time

import cv2
import mediapipe as mp
import numpy as np
import pyautogui
from cursor import CursorController
from gestures import Clutch
from gestures import PinchController
from gestures import TwoHandActions

MODEL_PATH = "hand_landmarker.task"
LOG_PATH = "downbeat_log.csv"

WRIST, MIDDLE_MCP = 0, 9
FINGERTIPS = [8, 12, 16, 20]       # index, middle, ring, pinky tips
FINGER_MCPS = [5, 9, 13, 17]       # their knuckles




def dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)

def hand_line(lm):
    """Angle (degrees) and length of the wrist -> middle knuckle line.

    lm is a list of 21 landmarks with .x, .y, .z (x, y are 0..1 of the frame,
    y grows DOWNWARDS in images).
    """
    dx = lm[MIDDLE_MCP].x - lm[WRIST].x
    dy = lm[MIDDLE_MCP].y - lm[WRIST].y
    length = math.hypot(dx, dy)
    angle = math.degrees(math.atan2(dy, dx))
    return angle, length


def is_fist(lm):
    """True if the hand is closed.

    Idea: in a fist, each fingertip is closer to the wrist than its knuckle is.
    """
    curled = 0
    for tip, mcp in zip(FINGERTIPS, FINGER_MCPS):
        if dist(lm[WRIST], lm[tip]) < dist(lm[WRIST], lm[mcp]):
            curled += 1
    return curled >= 3

THUMB_TIP, INDEX_TIP = 4, 8
MIDDLE_TIP = 12
OTHER_TIPS = [12, 16, 20]      # middle, ring, pinky

def curl_ratio(lm):
    hand_size = dist(lm[WRIST], lm[MIDDLE_MCP])
    tips = [dist(lm[WRIST], lm[t]) for t in OTHER_TIPS]
    return (sum(tips) / len(tips)) / hand_size if hand_size > 0 else 0.0

def index_extension(lm):
    hand_size = dist(lm[WRIST], lm[MIDDLE_MCP])
    return dist(lm[WRIST], lm[INDEX_TIP]) / hand_size if hand_size > 0 else 0.0

def pinch_ratio(lm, tip=INDEX_TIP):
    gap = dist(lm[THUMB_TIP], lm[tip])
    hand_size = dist(lm[WRIST], lm[MIDDLE_MCP])
    return gap / hand_size if hand_size > 0 else 0.0

def make_landmarker(num_hands):
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=num_hands,
    )
    return mp.tasks.vision.HandLandmarker.create_from_options(options)
def main():
    two_hand_mode = False
    clutch = Clutch()
    was_clutched = False
    pinch_ctrl = PinchController()
    two_hand = TwoHandActions()
    cursor = CursorController()
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2,
    )
    landmarker = make_landmarker(1)

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 60)
    t0 = time.perf_counter()
    last = t0

    with open(LOG_PATH, "w", newline="") as f:
        log = csv.writer(f)
        log.writerow(["t_capture_ms", "t_ready_ms", "wrist_x", "wrist_y",
                      "angle_deg", "length", "pinch", "curl_ratio", "index_extension"])

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            t_capture = (time.perf_counter() - t0) * 1000   # when the frame arrived

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            result = landmarker.detect_for_video(image, int(t_capture))
            t_ready = (time.perf_counter() - t0) * 1000     # when landmarks were ready

            if result.hand_landmarks:
                right = left = None
                for i, hand in enumerate(result.hand_landmarks):
                    label = result.handedness[i][0].category_name
                    if label == "Right":
                        right = hand
                    elif label == "Left":
                        left = hand
                if two_hand_mode and right is not None and left is not None:
                    cursor.update(right[MIDDLE_MCP].x, right[MIDDLE_MCP].y, t_capture / 1000)
                    lm = left
                    angle, length = hand_line(lm)
                    pinch = pinch_ratio(lm)
                    middle = pinch_ratio(lm, MIDDLE_TIP)
                    two_hand.update(pinch, middle, lm[MIDDLE_MCP].y, t_capture / 1000)
                    pinch_ctrl.state = "IDLE"  # reset the one-hand controller so it can't get stuck
                elif right is not None or left is not None:
                    lm = right if right is not None else left
                    angle, length = hand_line(lm)
                    pinch = pinch_ratio(lm)
                    curl = curl_ratio(lm)
                    ext = index_extension(lm)
                    t = t_capture / 1000

                    clutched = clutch.update(curl, ext)
                    if clutched and not was_clutched:  # index just went up
                        cursor.freeze()
                        pinch_ctrl.state = "IDLE"
                    elif not clutched and was_clutched:  # index just went down
                        cursor.resume()
                    was_clutched = clutched

                    if not clutched:
                        frozen = pinch_ctrl.update(pinch, lm[MIDDLE_MCP].y, length, t)
                        if not frozen:
                            cursor.update(lm[MIDDLE_MCP].x, lm[MIDDLE_MCP].y, t)
                log.writerow([f"{t_capture:.1f}", f"{t_ready:.1f}",
                              f"{lm[WRIST].x:.4f}", f"{lm[WRIST].y:.4f}",
                              f"{angle:.2f}", f"{length:.4f}", f"{pinch:.3f}",f"{curl_ratio(lm):.3f}", f"{index_extension(lm):.3f}"],
                             )

                h, w = frame.shape[:2]
                for hand in (right, left):
                    if hand is not None:
                        for p in hand:
                            cv2.circle(frame, (int(p.x * w), int(p.y * h)), 3, (0, 255, 0), -1)
                a, b = lm[WRIST], lm[MIDDLE_MCP]
                cv2.line(frame, (int(a.x * w), int(a.y * h)), (int(b.x * w), int(b.y * h)), (0, 0, 255), 2)
                cv2.putText(frame, f"pinch {pinch:.2f}", (10, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

            now = time.perf_counter()
            fps = 1.0 / max(now - last, 1e-6)
            last = now
            cv2.putText(frame, f"{fps:5.1f} FPS  infer {t_ready - t_capture:5.1f} ms", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.imshow("AirControl - experiment 1", frame)

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            if key == ord("c"):
                cursor.toggle()
            if key == ord("m"):
                two_hand_mode = not two_hand_mode
                landmarker.close()
                landmarker = make_landmarker(2 if two_hand_mode else 1)


    cap.release()
    cv2.destroyAllWindows()
    landmarker.close()
    print(f"Saved {LOG_PATH}")


if __name__ == "__main__":
    main()
