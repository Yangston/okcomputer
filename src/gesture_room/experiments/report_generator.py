from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

from gesture_room.experiments.latency_report import latency_statistics


def _read_events(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def generate_report(path: Path, output_directory: Path | None = None) -> dict[str, Any]:
    events = _read_events(path)
    transitions = [event for event in events if event.get("event_type") == "state_transition"]
    commands = [event for event in events if event.get("event_type") == "command_sent"]
    acks = [event for event in events if event.get("event_type") == "ack_received"]
    duration = max((float(event.get("monotonic_elapsed", 0)) for event in events), default=0.0)
    trial_path = path.with_name(path.stem + ".trials.csv")
    trials = pd.read_csv(trial_path) if trial_path.exists() else pd.DataFrame()
    latency = latency_statistics(trials)
    summary: dict[str, Any] = {
        "session_duration_seconds": duration,
        "commands_attempted": len(commands),
        "commands_acknowledged": sum(
            event.get("payload", {}).get("status") == "ok" for event in acks
        ),
        "timeout_count": sum(event.get("event_type") == "timeout" for event in events),
        "success_rate": (
            sum(event.get("payload", {}).get("status") == "ok" for event in acks) / len(commands)
        )
        if commands
        else 0.0,
        "counts_by_gesture": Counter(
            str(event.get("payload", {}).get("gesture")) for event in commands
        ),
        "counts_by_target": Counter(
            str(event.get("payload", {}).get("target")) for event in commands
        ),
        "counts_by_failure_code": Counter(
            str(event.get("payload", {}).get("failure_code"))
            for event in events
            if event.get("payload", {}).get("failure_code")
        ),
        "state_transition_counts": Counter(
            f"{event['payload'].get('before')}->{event['payload'].get('after')}"
            for event in transitions
        ),
        "false_activations": sum(event.get("event_type") == "false_activation" for event in events),
        "duplicate_command_attempts_prevented": sum(
            event.get("payload", {}).get("code") == "in_flight" for event in events
        ),
        "warnings": [
            event.get("payload")
            for event in events
            if event.get("event_type") in {"warning", "recoverable_error"}
        ],
        "latency": latency,
        "data_quality_limitations": [
            "Physical appliance response requires manual annotation or a future sensor."
        ],
    }
    if output_directory:
        output_directory.mkdir(parents=True, exist_ok=True)
        (output_directory / "summary.json").write_text(
            json.dumps(summary, indent=2, default=dict), encoding="utf-8"
        )
        lines = [
            "# Session report",
            "",
            f"- Duration: {duration:.2f} seconds",
            f"- Commands attempted: {len(commands)}",
            f"- Commands acknowledged: {summary['commands_acknowledged']}",
            f"- Success rate: {summary['success_rate']:.1%}",
            f"- Median ACK latency: {latency.get('median_ms', 'n/a')} ms",
            f"- P95 ACK latency: {latency.get('p95_ms', 'n/a')} ms",
            "",
            "Physical success is not inferred from an ACK; annotate raw trial rows when observed.",
        ]
        (output_directory / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        _charts(trials, output_directory)
    return summary


def _charts(trials: pd.DataFrame, output: Path) -> None:
    if len(trials) < 3:
        return
    import matplotlib.pyplot as plt

    if "latency_ms" in trials:
        latency = pd.to_numeric(trials["latency_ms"], errors="coerce").dropna()
    else:
        latency = pd.Series(dtype=float)
    if len(latency) >= 3:
        figure, axis = plt.subplots()
        axis.hist(latency, bins=min(10, len(latency)))
        axis.set(title=f"ACK latency (n={len(latency)})", xlabel="milliseconds", ylabel="trials")
        figure.tight_layout()
        figure.savefig(output / "latency_distribution.png")
        plt.close(figure)
    success = trials.get("ack_status", pd.Series(dtype=str)).eq("ok")
    for column in ("gesture", "target"):
        if column not in trials or trials[column].dropna().nunique() < 1:
            continue
        grouped = (
            pd.DataFrame({column: trials[column], "success": success})
            .dropna(subset=[column])
            .groupby(column)["success"]
            .agg(["mean", "count"])
        )
        sample_count = int(grouped["count"].sum())
        if sample_count < 3:
            continue
        figure, axis = plt.subplots()
        grouped["mean"].plot.bar(ax=axis)
        axis.set(
            title=f"ACK success by {column} (n={sample_count})",
            xlabel=column,
            ylabel="ACK success rate",
            ylim=(0, 1),
        )
        figure.tight_layout()
        figure.savefig(output / f"success_by_{column}.png")
        plt.close(figure)
    if "failure_code" in trials:
        failures = trials["failure_code"].dropna().astype(str)
        failures = failures[failures != "none"]
        if len(failures) >= 3:
            figure, axis = plt.subplots()
            failures.value_counts().plot.bar(ax=axis)
            axis.set(
                title=f"Failure codes (n={len(failures)})",
                xlabel="code",
                ylabel="trials",
            )
            figure.tight_layout()
            figure.savefig(output / "failure_codes.png")
            plt.close(figure)
