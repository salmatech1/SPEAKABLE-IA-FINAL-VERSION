"""Hand detection (MediaPipe), preprocessing and letter classification (SVM).

Replaces recognizer.js, lettres.js and the model converted to JSON: the original
scikit-learn model is used directly.
"""
import io
from pathlib import Path

import joblib
import numpy as np
from PIL import Image, ImageOps

MODELS = Path(__file__).resolve().parent.parent / "models"
THRESHOLD = 0.70


def preprocess(landmarks, handedness):
    """21 points (x, y, z) -> 63 features: wrist origin, palm scale, left mirrored."""
    points = np.asarray(landmarks, dtype=np.float32)
    if points.shape != (21, 3):
        raise ValueError(f"expected 21x3 landmarks, got {points.shape}")
    points = points - points[0]
    scale = np.linalg.norm(points[9])
    if scale > 0:
        points = points / scale
    if handedness == "Left":
        points[:, 0] *= -1
    return points.flatten()


class LetterRecognizer:
    def __init__(self, models=MODELS):
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision

        self._mp = mp
        self.model = joblib.load(models / "lettres_svm.pkl")
        self.detector = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(models / "hand_landmarker.task")),
            num_hands=1,
            min_hand_detection_confidence=0.1,
            min_hand_presence_confidence=0.1))

    @property
    def letters(self):
        return [str(letter) for letter in self.model.classes_]

    def classify(self, landmarks, handedness):
        features = preprocess(landmarks, handedness).reshape(1, -1)
        probabilities = self.model.predict_proba(features)[0]
        best = int(np.argmax(probabilities))
        return str(self.model.classes_[best]), float(probabilities[best])

    def best_guess(self, landmarks, handedness, score):
        """MediaPipe sometimes confuses left and right: when unsure, try both."""
        sign, confidence = self.classify(landmarks, handedness)
        if confidence < THRESHOLD and score < 0.9:
            other = self.classify(landmarks, "Right" if handedness == "Left" else "Left")
            if other[1] > confidence:
                return other
        return sign, confidence

    def __call__(self, jpeg):
        """JPEG bytes -> (letter, confidence), or (None, 0.0) without a hand."""
        photo = ImageOps.mirror(Image.open(io.BytesIO(jpeg)).convert("RGB"))  # as the model expects
        rgb = np.ascontiguousarray(photo)
        result = self.detector.detect(
            self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb))
        if not result.hand_landmarks:
            return None, 0.0
        points = [[p.x, p.y, p.z] for p in result.hand_landmarks[0]]
        hand = result.handedness[0][0]
        return self.best_guess(points, hand.category_name, hand.score)

    def close(self):
        self.detector.close()
