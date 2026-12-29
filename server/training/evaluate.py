"""Report of a saved model on the test split.

    python -m training.evaluate --features features.npz --model new_model.pkl
"""
import argparse
import csv
import time

import joblib
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

from .train import split


def evaluate(model, features, labels):
    _, test_x, _, test_y = split(features, labels)
    predicted = model.predict(test_x)
    names = sorted(set(labels))
    start = time.perf_counter()
    for row in test_x[:50]:
        model.predict_proba(row.reshape(1, -1))
    latency = (time.perf_counter() - start) * 1000 / len(test_x[:50])
    return (classification_report(test_y, predicted, zero_division=0),
            names, confusion_matrix(test_y, predicted, labels=names), latency)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--matrix", default="confusion.csv")
    args = parser.parse_args(argv)
    data = np.load(args.features)
    report, names, matrix, latency = evaluate(joblib.load(args.model), data["features"], data["labels"])
    print(report)
    print(f"Mean prediction time: {latency:.1f} ms")
    with open(args.matrix, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["", *names])
        writer.writerows([name, *row] for name, row in zip(names, matrix))
    print(f"Confusion matrix saved in {args.matrix}")


if __name__ == "__main__":
    main()
