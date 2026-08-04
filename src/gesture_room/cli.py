from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from gesture_room.app import run_live, run_synthetic_demo
from gesture_room.config import load_app_config, load_commands, load_targets
from gesture_room.errors import GestureRoomError
from gesture_room.experiments.false_activation_test import analyze_false_activations
from gesture_room.experiments.gesture_evaluation import write_evaluation
from gesture_room.experiments.replay import replay_session
from gesture_room.experiments.report_generator import generate_report
from gesture_room.models import Gesture, RoutedCommand
from gesture_room.transport.port_discovery import list_ports
from gesture_room.transport.serial_transport import SerialTransport
from gesture_room.ui.zone_calibrator import calibrate_zones


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gesture-room", description="Gesture-Controlled Room host"
    )
    parser.add_argument("--config", type=Path, default=Path("configs/app.example.yaml"))
    parser.add_argument("--targets", type=Path, default=Path("configs/targets.example.yaml"))
    parser.add_argument("--commands", type=Path, default=Path("configs/commands.example.yaml"))
    sub = parser.add_subparsers(dest="subcommand", required=True)
    run = sub.add_parser("run", help="run webcam or video pipeline")
    run.add_argument("--transport", choices=("mock", "serial"), default="serial")
    run.add_argument("--source", choices=("camera", "video"), default="camera")
    run.add_argument("--video", type=Path)
    demo = sub.add_parser("demo", help="run hardware-free demonstration")
    demo.add_argument(
        "--synthetic", action="store_true", help="use deterministic synthetic observations"
    )
    calibrate = sub.add_parser("calibrate-zones", help="draw target polygons")
    calibrate.add_argument("--output", type=Path, default=Path("configs/targets.yaml"))
    calibrate.add_argument("--names", nargs="+", default=["lamp", "fan"])
    sub.add_parser("list-ports", help="list serial devices")
    smoke = sub.add_parser("serial-smoke-test", help="send one PING command and wait for ACK")
    smoke.add_argument("--timeout", type=float, default=2.0)
    replay = sub.add_parser("replay", help="re-run recorded FSM inputs with mock-only behavior")
    replay.add_argument("path", type=Path)
    replay.add_argument("--speed", type=float, default=0.0)
    replay.add_argument("--step", action="store_true")
    evaluate = sub.add_parser("evaluate-gestures", help="analyze expected/predicted labels")
    evaluate.add_argument("path", type=Path)
    evaluate.add_argument("--output", type=Path)
    analyze = sub.add_parser("analyze", help="generate a session report")
    analyze.add_argument("path", type=Path)
    analyze.add_argument("--output", type=Path, default=Path("data/reports"))
    false_activation = sub.add_parser("false-activation", help="analyze an idle observation log")
    false_activation.add_argument("path", type=Path)
    create = sub.add_parser("create-config", help="copy editable example configuration")
    create.add_argument("--directory", type=Path, default=Path("configs"))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.subcommand == "list-ports":
            ports = list_ports()
            print(
                "\n".join(f"{p.device}\t{p.description}\t{p.hardware_id}" for p in ports)
                or "No serial ports found."
            )
            return 0
        if args.subcommand == "create-config":
            return _create_configs(args.directory)
        config = load_app_config(args.config)
        if args.subcommand == "calibrate-zones":
            calibrate_zones(config.camera, args.output, args.names)
            return 0
        if args.subcommand == "serial-smoke-test":
            return _serial_smoke(config, args.timeout)
        if args.subcommand == "replay":
            print(json.dumps(replay_session(args.path, args.speed, args.step).__dict__, indent=2))
            return 0
        if args.subcommand == "evaluate-gestures":
            print(json.dumps(write_evaluation(args.path, args.output), indent=2))
            return 0
        if args.subcommand == "analyze":
            print(json.dumps(generate_report(args.path, args.output), indent=2, default=dict))
            return 0
        if args.subcommand == "false-activation":
            print(json.dumps(analyze_false_activations(args.path), indent=2))
            return 0
        targets = load_targets(args.targets)
        mappings = load_commands(args.commands, targets)
        if args.subcommand == "demo":
            if not args.synthetic:
                parser.error("demo currently requires --synthetic")
            run_synthetic_demo(config, targets, mappings)
            return 0
        if args.subcommand == "run":
            if args.source == "video" and args.video is None:
                parser.error("run --source video requires --video PATH")
            run_live(config, targets, mappings, args.transport, args.source, args.video)
            return 0
    except GestureRoomError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


def _create_configs(directory: Path) -> int:
    directory.mkdir(parents=True, exist_ok=True)
    for name in ("app", "targets", "commands"):
        source = Path("configs") / f"{name}.example.yaml"
        destination = directory / f"{name}.yaml"
        if destination.exists():
            raise GestureRoomError(f"will not overwrite existing {destination}")
        shutil.copy2(source, destination)
        print(f"created {destination}")
    return 0


def _serial_smoke(config: object, timeout: float) -> int:
    from gesture_room.config import AppConfig

    assert isinstance(config, AppConfig)
    command = RoutedCommand(1, "host", "PING", Gesture.NEUTRAL, 1.0, time.monotonic())
    with SerialTransport(
        config.serial.port, config.serial.baud_rate, config.serial.auto_discover
    ) as transport:
        transport.send(command)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if acknowledgements := transport.poll():
                print(json.dumps(acknowledgements[0].__dict__, indent=2))
                return 0 if acknowledgements[0].status == "ok" else 1
            time.sleep(0.01)
    raise GestureRoomError(f"no ACK for command 1 within {timeout:.2f}s")
