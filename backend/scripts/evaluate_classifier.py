"""Evaluate the image model on a labelled folder of waste images.

Dataset layout:
  DATASET_DIR/
    cardboard/*.jpg
    glass/*.jpg
    metal/*.jpg
    paper/*.jpg
    plastic/*.jpg
    trash/*.jpg

Run from backend with model dependencies installed:
  python -m scripts.evaluate_classifier ../evaluation-images --output ../classifier-evaluation

The script never modifies the application database. Predictions must still be
reviewed for dataset leakage, duplicates, class balance, and domain shift.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from app.services.classification import CATEGORIES, classify_image

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def evaluate(dataset_dir: Path, output_dir: Path) -> int:
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {dataset_dir}")

    truth: list[str] = []
    predictions: list[str] = []
    rows: list[dict[str, str]] = []
    failures: list[dict[str, str]] = []

    for class_dir in sorted(path for path in dataset_dir.iterdir() if path.is_dir()):
        expected = class_dir.name.strip().lower()
        if expected not in CATEGORIES:
            print(f"Skipping unrecognized label directory: {class_dir.name}")
            continue
        for image_path in sorted(class_dir.rglob("*")):
            if not image_path.is_file() or image_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            try:
                result = classify_image(image_path.read_bytes())
                predicted = str(result["category"]).lower()
                if predicted not in CATEGORIES:
                    raise ValueError(f"Unexpected model category: {predicted}")
                truth.append(expected)
                predictions.append(predicted)
                rows.append({
                    "file": str(image_path.relative_to(dataset_dir)),
                    "expected": expected,
                    "predicted": predicted,
                    "model_score": str(result.get("confidence", "")),
                    "correct": str(expected == predicted),
                })
            except Exception as exc:  # retain all failures in the report
                failures.append({"file": str(image_path.relative_to(dataset_dir)), "error": str(exc)})

    if not truth:
        raise ValueError(
            "No images were evaluated. Add files under class-named folders: "
            + ", ".join(CATEGORIES)
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "predictions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["file", "expected", "predicted", "model_score", "correct"])
        writer.writeheader()
        writer.writerows(rows)
    with (output_dir / "failures.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["file", "error"])
        writer.writeheader()
        writer.writerows(failures)

    report = classification_report(truth, predictions, labels=list(CATEGORIES), zero_division=0)
    matrix = confusion_matrix(truth, predictions, labels=list(CATEGORIES))
    with (output_dir / "classification_report.txt").open("w", encoding="utf-8") as handle:
        handle.write(f"Dataset directory: {dataset_dir.resolve()}\n")
        handle.write(f"Evaluated images: {len(truth)}\nFailed images: {len(failures)}\n")
        handle.write(f"Accuracy: {accuracy_score(truth, predictions):.4f}\n\n")
        handle.write(report)
        handle.write("\nConfusion matrix (rows=true, columns=predicted; labels order: ")
        handle.write(", ".join(CATEGORIES) + ")\n")
        for label, values in zip(CATEGORIES, matrix.tolist()):
            handle.write(f"{label}: {values}\n")

    print(f"Evaluated images: {len(truth)}")
    print(f"Failed images: {len(failures)} (see {output_dir / 'failures.csv'})")
    print(f"Accuracy: {accuracy_score(truth, predictions):.4f}")
    print(report)
    print(f"Detailed predictions: {output_dir / 'predictions.csv'}")
    print(f"Full report: {output_dir / 'classification_report.txt'}")
    return 0 if not failures else 2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset_dir", type=Path, help="Folder with one subfolder per waste category")
    parser.add_argument("--output", type=Path, default=Path("classifier-evaluation"), help="Report output directory")
    args = parser.parse_args()
    raise SystemExit(evaluate(args.dataset_dir, args.output))


if __name__ == "__main__":
    main()
