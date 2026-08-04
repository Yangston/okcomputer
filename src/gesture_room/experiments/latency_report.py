from __future__ import annotations

from typing import Any

import pandas as pd


def latency_statistics(frame: pd.DataFrame) -> dict[str, Any]:
    series = pd.to_numeric(
        frame.get("latency_ms", pd.Series(dtype=float)), errors="coerce"
    ).dropna()
    stats: dict[str, Any] = {
        "sample_count": int(len(series)),
        "missing_ack_count": int(
            frame.get("ack_status", pd.Series([None] * len(frame))).isna().sum()
        ),
    }
    if len(series):
        stats.update(
            median_ms=float(series.median()),
            p95_ms=float(series.quantile(0.95)),
            minimum_ms=float(series.min()),
            maximum_ms=float(series.max()),
        )
    for column in ("frame_to_command_ms", "end_to_end_ms"):
        values = pd.to_numeric(frame.get(column, pd.Series(dtype=float)), errors="coerce").dropna()
        if len(values):
            stats[column] = {
                "sample_count": int(len(values)),
                "median_ms": float(values.median()),
                "p95_ms": float(values.quantile(0.95)),
                "minimum_ms": float(values.min()),
                "maximum_ms": float(values.max()),
            }
    return stats
