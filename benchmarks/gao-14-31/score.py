"""Compare independent program predictions with GAO's 2014 assessments."""

import argparse
import csv
import json
from pathlib import Path

REFERENCE = Path(__file__).with_name("programs.csv")
GROUPS = ("likely_change", "indirect_eligibility", "likely_unchanged")
CHOICES = (*GROUPS, "abstain")


def read_predictions(path, reference):
    predictions = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source, strict=True)
        if next(rows, None) != ["id", "prediction"]:
            raise ValueError("expected the exact header id,prediction")
        for row in rows:
            if len(row) != 2:
                raise ValueError(f"line {rows.line_num} requires two fields")
            key, choice = row
            if key not in reference:
                raise ValueError(f"unknown program ID {key!r}")
            if key in predictions:
                raise ValueError(f"duplicate program ID {key!r}")
            if choice not in CHOICES:
                raise ValueError(f"invalid prediction {choice!r} for {key}")
            predictions[key] = choice
    return predictions


def score(path):
    with REFERENCE.open(encoding="utf-8", newline="") as source:
        reference = {row["id"]: row["group"] for row in csv.DictReader(source)}
    predictions = read_predictions(path, reference)
    matrix = {group: dict.fromkeys(CHOICES, 0) for group in GROUPS}
    for key, group in reference.items():
        matrix[group][predictions.get(key, "abstain")] += 1

    total = len(reference)
    missing = sorted(reference.keys() - predictions.keys())
    explicit = sorted(key for key, value in predictions.items() if value == "abstain")
    covered = total - len(missing) - len(explicit)
    return {
        "total": total,
        "covered": covered,
        "coverage": covered / total,
        "correct": sum(matrix[group][group] for group in GROUPS),
        "missing_ids": missing,
        "explicit_abstentions": explicit,
        "confusion_matrix": matrix,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    args = parser.parse_args()
    try:
        result = score(args.predictions)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
