"""
Sign Language Detector — ASL Finger Spelling (A–Z)
Uses MediaPipe hand landmarks + a lightweight classifier to recognise
American Sign Language (ASL) static hand poses for letters A-Z.
Letters are buffered to form words and sentences.
"""

import numpy as np
import mediapipe as mp
import cv2
from dataclasses import dataclass, field
from typing import Optional
from collections import deque
import time
from loguru import logger


@dataclass
class SignLanguageResult:
    letter: str                 # Current detected letter
    confidence: float
    word_buffer: str            # Letters accumulated so far
    committed_words: list       # Completed words
    sentence: str               # Full composed sentence


# ─── ASL Landmark Signatures ─────────────────────────────────────────────────
# Each letter is described as a set of finger state rules.
# finger_states: [thumb, index, middle, ring, pinky] — 1=up, 0=down
# Additional rules use landmark geometry for ambiguous letters.

ASL_RULES = {
    # Simple finger-state rules
    "A": {"fingers": [0, 0, 0, 0, 0], "thumb_side": True},
    "B": {"fingers": [0, 1, 1, 1, 1]},
    "C": {"fingers": [0, 0, 0, 0, 0], "curved": True},
    "D": {"fingers": [0, 1, 0, 0, 0], "thumb_touch_middle": True},
    "E": {"fingers": [0, 0, 0, 0, 0], "bent": True},
    "F": {"fingers": [1, 0, 1, 1, 1], "thumb_touch_index": True},
    "G": {"fingers": [1, 1, 0, 0, 0], "horizontal": True},
    "H": {"fingers": [0, 1, 1, 0, 0], "horizontal": True},
    "I": {"fingers": [0, 0, 0, 0, 1]},
    "J": {"fingers": [0, 0, 0, 0, 1], "moving": True},
    "K": {"fingers": [1, 1, 1, 0, 0]},
    "L": {"fingers": [1, 1, 0, 0, 0]},
    "M": {"fingers": [0, 0, 0, 0, 0], "thumb_under_3": True},
    "N": {"fingers": [0, 0, 0, 0, 0], "thumb_under_2": True},
    "O": {"fingers": [0, 0, 0, 0, 0], "o_shape": True},
    "P": {"fingers": [1, 1, 1, 0, 0], "down_facing": True},
    "Q": {"fingers": [1, 1, 0, 0, 0], "down_facing": True},
    "R": {"fingers": [0, 1, 1, 0, 0], "crossed": True},
    "S": {"fingers": [0, 0, 0, 0, 0], "thumb_front": True},
    "T": {"fingers": [0, 0, 0, 0, 0], "thumb_between_1_2": True},
    "U": {"fingers": [0, 1, 1, 0, 0]},
    "V": {"fingers": [0, 1, 1, 0, 0], "spread": True},
    "W": {"fingers": [0, 1, 1, 1, 0]},
    "X": {"fingers": [0, 1, 0, 0, 0], "bent_index": True},
    "Y": {"fingers": [1, 0, 0, 0, 1]},
    "Z": {"fingers": [0, 1, 0, 0, 0], "moving": True},
}

DWELL_TIME = 1.2          # Seconds to hold a letter before committing
WORD_BREAK_TIME = 2.5     # Seconds of no gesture = word break


class SignLanguageDetector:
    """
    Detects ASL finger-spelling (A–Z) and composes letters into words/sentences.
    Letters must be held for DWELL_TIME seconds to be committed.
    """

    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.8,
        )

        # Buffers
        self._current_letter = None
        self._letter_start_time = None
        self._word_buffer = []
        self._committed_words = []
        self._last_detection_time = time.time()

        # History for stability
        self._letter_history = deque(maxlen=10)

        logger.info("✅ SignLanguageDetector initialized (ASL A–Z)")

    def process(self, frame: np.ndarray) -> Optional[SignLanguageResult]:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        now = time.time()

        if not results.multi_hand_landmarks:
            # Check if we should commit word
            if now - self._last_detection_time > WORD_BREAK_TIME and self._word_buffer:
                self._committed_words.append("".join(self._word_buffer))
                self._word_buffer = []
            return None

        self._last_detection_time = now
        landmarks = results.multi_hand_landmarks[0]
        pts = self._extract_landmarks(landmarks, frame.shape)

        letter, confidence = self._classify_letter(pts)

        if letter is None:
            return None

        # Stability filter
        self._letter_history.append(letter)
        stable = max(set(self._letter_history), key=self._letter_history.count)
        if self._letter_history.count(stable) < 6:
            return None  # Not stable enough

        # Dwell timer logic
        if stable != self._current_letter:
            self._current_letter = stable
            self._letter_start_time = now
        elif now - self._letter_start_time >= DWELL_TIME:
            # Commit letter
            if not self._word_buffer or self._word_buffer[-1] != stable:
                self._word_buffer.append(stable)
            self._letter_start_time = now + DWELL_TIME  # Prevent repeat

        sentence = " ".join(self._committed_words + ["".join(self._word_buffer)])

        return SignLanguageResult(
            letter=stable,
            confidence=confidence,
            word_buffer="".join(self._word_buffer),
            committed_words=list(self._committed_words),
            sentence=sentence.strip(),
        )

    def annotate(self, frame: np.ndarray, result: SignLanguageResult) -> np.ndarray:
        dwell_frac = 0
        if self._letter_start_time:
            elapsed = time.time() - self._letter_start_time
            dwell_frac = min(elapsed / DWELL_TIME, 1.0)

        label = f"ASL: {result.letter} ({result.confidence:.0%})"
        cv2.putText(frame, label, (10, 120), cv2.FONT_HERSHEY_SIMPLEX,
                    0.9, (100, 200, 255), 2, cv2.LINE_AA)

        # Dwell bar
        bar_w = 200
        cv2.rectangle(frame, (10, 135), (10 + bar_w, 150), (50, 50, 50), -1)
        cv2.rectangle(frame, (10, 135), (10 + int(bar_w * dwell_frac), 150), (100, 200, 255), -1)

        # Word buffer
        word_label = f"Word: {result.word_buffer}"
        cv2.putText(frame, word_label, (10, 175), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, (255, 255, 100), 2, cv2.LINE_AA)

        # Sentence
        sentence_label = f"Sentence: {result.sentence[-50:]}"
        cv2.putText(frame, sentence_label, (10, 205), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (200, 255, 200), 1, cv2.LINE_AA)

        return frame

    def clear(self):
        """Clear all buffers — call on user request."""
        self._word_buffer = []
        self._committed_words = []
        self._current_letter = None

    # ─── Private Helpers ─────────────────────────────────────────────────────

    def _extract_landmarks(self, landmarks, shape) -> np.ndarray:
        h, w = shape[:2]
        pts = np.array([[lm.x * w, lm.y * h, lm.z] for lm in landmarks.landmark])
        wrist = pts[0, :2]
        pts[:, :2] -= wrist
        scale = np.max(np.abs(pts[:, :2])) + 1e-6
        pts[:, :2] /= scale
        return pts

    def _finger_states(self, pts) -> list:
        tips = [4, 8, 12, 16, 20]
        pips = [3, 6, 10, 14, 18]
        states = []
        thumb_up = pts[tips[0], 0] < pts[pips[0], 0]
        states.append(int(thumb_up))
        for tip, pip in zip(tips[1:], pips[1:]):
            states.append(int(pts[tip, 1] < pts[pip, 1]))
        return states

    def _classify_letter(self, pts):
        """
        Classify ASL letter from landmarks.
        Returns (letter, confidence) or (None, 0).
        """
        fingers = self._finger_states(pts)

        # Score each letter rule
        scores = {}
        for letter, rule in ASL_RULES.items():
            required_fingers = rule["fingers"]
            if fingers == required_fingers:
                # Geometry checks for disambiguation
                score = self._geometry_score(pts, rule)
                scores[letter] = score

        if not scores:
            return None, 0.0

        best = max(scores, key=scores.get)
        best_score = scores[best]

        if best_score < 0.5:
            return None, 0.0

        return best, best_score

    def _geometry_score(self, pts, rule) -> float:
        """Additional geometry-based scoring for disambiguation."""
        score = 0.75  # Base score for finger match

        if rule.get("spread"):
            # V vs U: V has wider gap between index and middle
            gap = abs(pts[8, 0] - pts[12, 0])
            score += 0.15 if gap > 0.15 else -0.1

        if rule.get("bent_index"):
            # X: bent index (PIP high, tip lower than pip)
            bent = pts[8, 1] > pts[7, 1]
            score += 0.2 if bent else -0.15

        if rule.get("horizontal"):
            # G/H: hand rotated sideways
            angle = abs(pts[8, 0] - pts[5, 0])
            score += 0.15 if angle > 0.2 else -0.1

        if rule.get("o_shape"):
            # O: thumb and fingers form circle
            dist = np.linalg.norm(pts[4, :2] - pts[8, :2])
            score += 0.2 if dist < 0.15 else -0.1

        if rule.get("thumb_touch_index"):
            dist = np.linalg.norm(pts[4, :2] - pts[8, :2])
            score += 0.2 if dist < 0.12 else -0.1

        return min(max(score, 0), 1.0)
