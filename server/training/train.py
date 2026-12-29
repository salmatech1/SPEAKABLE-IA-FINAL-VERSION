"""Compares KNN, Random Forest and SVM, then saves the best model.

    python -m training.train --features features.npz --out new_model.pkl

The split is random: the score does not measure new signers or cameras.
"""
import argparse

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def candidates():
    return {
        "KNN": make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5)),
        "Random Forest": make_pipeline(StandardScaler(), RandomForestClassifier(n_estimators=200, random_state=0)),
        "SVM": make_pipeline(StandardScaler(), SVC(C=10, gamma="scale", probability=True, random_state=0)),
    }


def split(features, labels):
    """The same 80/20 split for training and evaluation."""
    return train_test_split(features, labels, test_size=0.2, stratify=labels, random_state=42)


def compare(features, labels):
    train_x, test_x, train_y, test_y = split(features, labels)
    results = {}
    for name, model in candidates().items():
        predicted = model.fit(train_x, train_y).predict(test_x)
        results[name] = (accuracy_score(test_y, predicted),
                         f1_score(test_y, predicted, average="macro"), model)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", required=True)
    parser.add_argument("--out", default="new_model.pkl")
    args = parser.parse_args(argv)
    data = np.load(args.features)
    results = compare(data["features"], data["labels"])
    for name, (accuracy, f1, _) in results.items():
        print(f"{name:15s} accuracy {accuracy:.4f}   macro F1 {f1:.4f}")
    # The server needs probabilities: every candidate provides them.
    best = max(results, key=lambda name: results[name][1])
    joblib.dump(results[best][2], args.out)
    print(f"{best} saved in {args.out}")


if __name__ == "__main__":
    main()
