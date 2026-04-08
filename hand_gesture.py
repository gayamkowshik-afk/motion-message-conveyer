"""
Hand Gesture Detector
Uses MediaPipe Hands to detect 21 landmarks and classify gestures.
"""

import numpy as np
import mediapipe as mp
import cv2
from dataclasses import dataclass
from typing import Optional
from loguru import logger


@dataclass
class HandGestureResult:
    gesture: str
    message: str
    confidence: float
    landmarks: list
    handedness: str  # "Left" | "Right"


# ─── Gesture Definitions ─────────────────────────────────────────────────────

GESTURE_MAP = {
    "thumbs_up":     "Yes / Good",
    "thumbs_down":   "No / Bad",
    "wave":          "Hello",
    "point_up":      "Help / Attention",
    "fist":          "Stop",
    "peace":         "OK / Peace",
    "call_me":       "Call / Phone",
    "open_palm":     "Wait / Pause",
    "crossed_fingers": "Please",
    "love_sign":     "I love you",
}


class HandGestureDetector:
    """
    Detects and classifies hand gestures using MediaPipe.
    Supports 10+ gestures mapped to natural language messages.
    """

    def __init__(self, min_detection_confidence=0.75, min_tracking_confidence=0.75):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )

        # History for gesture stability (avoid flickering)
        self._gesture_history = []
        self._history_size = 8

        logger.info("✅ HandGestureDetector initialized")

    def process(self, frame: np.ndarray) -> Optional[HandGestureResult]:
        """Process a frame and return detected gesture or None."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        if not results.multi_hand_landmarks:
            self._gesture_history.clear()
            return None

        landmarks = results.multi_hand_landmarks[0]
        handedness = results.multi_handedness[0].classification[0].label

        lm_array = self._extract_landmarks(landmarks, frame.shape)
        gesture, confidence = self._classify_gesture(lm_array)

        # Stabilise with rolling history
        self._gesture_history.append(gesture)
        if len(self._gesture_history) > self._history_size:
            self._gesture_history.pop(0)

        stable_gesture = max(set(self._gesture_history), key=self._gesture_history.count)

        if stable_gesture == "unknown":
            return None

        return HandGestureResult(
            gesture=stable_gesture,
            message=GESTURE_MAP.get(stable_gesture, stable_gesture),
            confidence=confidence,
            landmarks=lm_array.tolist(),
            handedness=handedness,
        )

    def annotate(self, frame: np.ndarray, result: HandGestureResult) -> np.ndarray:
        """Draw landmarks and gesture label on frame."""
        h, w = frame.shape[:2]

        # Draw skeleton (we re-process briefly for drawing)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_results = self.hands.process(rgb)
        if mp_results.multi_hand_landmarks:
            for hand_lm in mp_results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(
                    frame,
                    hand_lm,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_styles.get_default_hand_landmarks_style(),
                    self.mp_styles.get_default_hand_connections_style(),
                )

        # Label
        label = f"{result.gesture} ({result.confidence:.0%})"
        cv2.putText(frame, label, (10, 40), cv2.FONT_HERSHEY_SIMPLEX,
                    1.0, (0, 255, 100), 2, cv2.LINE_AA)

        return frame

    # ─── Private Helpers ─────────────────────────────────────────────────────

    def _extract_landmarks(self, landmarks, shape) -> np.ndarray:
        """Normalise 21 landmarks to [0,1] relative to wrist."""
        h, w = shape[:2]
        pts = np.array([[lm.x * w, lm.y * h] for lm in landmarks.landmark])
        # Normalise relative to wrist (landmark 0)
        wrist = pts[0]
        pts = pts - wrist
        scale = np.max(np.abs(pts)) + 1e-6
        return pts / scale

    def _classify_gesture(self, pts: np.ndarray):
        """
        Rule-based classifier using landmark geometry.
        Returns (gesture_name, confidence).
        """
        fingers = self._finger_states(pts)
        # fingers = [thumb, index, middle, ring, pinky] (1=up, 0=down)

        # Thumbs up: only thumb up
        if fingers == [1, 0, 0, 0, 0]:
            return "thumbs_up", 0.92

        # Thumbs down: thumb down, fingers curled (approximate)
        if fingers == [0, 0, 0, 0, 0] and pts[4][1] > pts[3][1]:
            return "thumbs_down", 0.88

        # Fist: all down
        if fingers == [0, 0, 0, 0, 0]:
            return "fist", 0.90

        # Open palm: all up
        if fingers == [1, 1, 1, 1, 1]:
            return "open_palm", 0.95

        # Peace / Victory: index + middle up
        if fingers == [0, 1, 1, 0, 0]:
            return "peace", 0.91

        # Point up: only index up
        if fingers == [0, 1, 0, 0, 0]:
            return "point_up", 0.93

        # Call me: thumb + pinky up
        if fingers == [1, 0, 0, 0, 1]:
            return "call_me", 0.89

        # Love sign (ILY): thumb + index + pinky up
        if fingers == [1, 1, 0, 0, 1]:
            return "love_sign", 0.90

        # Crossed fingers: index + middle close together (approx)
        if fingers == [0, 1, 1, 0, 0]:
            dist = np.linalg.norm(pts[8] - pts[12])
            if dist < 0.15:
                return "crossed_fingers", 0.84

        return "unknown", 0.0

    def _finger_states(self, pts: np.ndarray) -> list:
        """
        Returns binary list [thumb, index, middle, ring, pinky].
        1 = extended, 0 = curled.
        """
        # Tip and PIP (proximal interphalangeal) landmark indices
        tips = [4, 8, 12, 16, 20]
        pips = [3, 6, 10, 14, 18]

        states = []

        # Thumb: compare x-axis (side-wise extension)
        thumb_up = pts[tips[0]][0] < pts[pips[0]][0]
        states.append(int(thumb_up))

        # Other fingers: compare y-axis (tip higher = extended)
        for tip, pip in zip(tips[1:], pips[1:]):
            states.append(int(pts[tip][1] < pts[pip][1]))

        return states
