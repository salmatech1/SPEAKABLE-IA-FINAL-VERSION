"""Images of letters -> hand features.

    python -m training.extract --images DATASET --out features.npz

DATASET holds one folder per letter (A, B, ...), as the Kaggle "ASL Alphabet".
"""
import argparse
import random
from pathlib import Path

import numpy as np

from speakable.recognition import MODELS, preprocess

LETTERS = "ABCDEFGHIKLMNOPQRSTUVWXY"  # J and Z move: not static
EXTENSIONS = {".jpg", ".jpeg", ".png"}


def images(folder, limit, seed=0):
    files = sorted(p for p in Path(folder).glob("*") if p.suffix.lower() in EXTENSIONS)
    random.Random(seed).shuffle(files)
    return files[:limit]


def extract(dataset, detect, per_letter=1500):
    """detect(path) -> (21 points, handedness) or None."""
    features, labels = [], []
    for letter in LETTERS:
        found = 0
        for path in images(Path(dataset) / letter, per_letter):
            hand = detect(path)
            if hand is not None:
                features.append(preprocess(*hand))
                labels.append(letter)
                found += 1
        print(f"{letter}: {found} hands")
    if not features:
        raise SystemExit("No hand found: check the dataset folder.")
    return np.stack(features), np.array(labels)


def mediapipe_detector():
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    detector = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODELS / "hand_landmarker.task")),
        num_hands=1, min_hand_detection_confidence=0.1))

    def detect(path):
        result = detector.detect(mp.Image.create_from_file(str(path)))
        if not result.hand_landmarks:
            return None
        points = [[p.x, p.y, p.z] for p in result.hand_landmarks[0]]
        return points, result.handedness[0][0].category_name

    return detect


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", required=True)
    parser.add_argument("--out", default="features.npz")
    parser.add_argument("--per-letter", type=int, default=1500)
    args = parser.parse_args(argv)
    features, labels = extract(args.images, mediapipe_detector(), args.per_letter)
    np.savez_compressed(args.out, features=features, labels=labels)
    print(f"Saved {len(labels)} samples in {args.out}")


if __name__ == "__main__":
    main()
