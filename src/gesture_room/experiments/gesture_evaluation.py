from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def evaluate_gestures(path: Path) -> dict[str, Any]:
    frame = (
        pd.read_json(path, lines=path.suffix.lower() == ".jsonl")
        if path.suffix.lower() in {".json", ".jsonl"}
        else pd.read_csv(path)
    )
    if not {"expected", "predicted"}.issubset(frame.columns):
        raise ValueError("labels must contain expected and predicted columns")
    expected, predicted = frame["expected"].astype(str), frame["predicted"].astype(str)
    gestures = sorted(set(expected) | set(predicted))
    confusion = pd.crosstab(expected, predicted, dropna=False).reindex(
        index=gestures, columns=gestures, fill_value=0
    )
    per_gesture = {
        gesture: float((predicted[expected == gesture] == gesture).mean())
        for gesture in gestures
        if (expected == gesture).any()
    }
    result: dict[str, Any] = {
        "sample_count": int(len(frame)),
        "overall_accuracy": float((expected == predicted).mean()) if len(frame) else 0.0,
        "per_gesture_accuracy": per_gesture,
        "rejection_or_neutral_rate": float(predicted.isin(["neutral", "unknown"]).mean())
        if len(frame)
        else 0.0,
        "confusion_matrix": {
            str(index): {str(key): int(value) for key, value in row.items()}
            for index, row in confusion.to_dict(orient="index").items()
        },
    }
    if "lighting_condition" in frame:
        result["accuracy_by_lighting"] = {
            str(name): float(
                (group["expected"].astype(str) == group["predicted"].astype(str)).mean()
            )
            for name, group in frame.groupby("lighting_condition")
        }
    return result


def write_evaluation(path: Path, output: Path | None = None) -> dict[str, Any]:
    result = evaluate_gestures(path)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
