from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import yaml

from gesture_room.errors import ConfigError


@dataclass(frozen=True)
class CameraConfig:
    index: int = 0
    width: int = 1280
    height: int = 720
    fps: float = 30.0
    mirror: bool = True


@dataclass(frozen=True)
class TrackingConfig:
    max_hands: int = 2
    preferred_hand: str = "either"
    model_path: Path = Path("data/models/hand_landmarker.task")
    detection_confidence: float = 0.6
    tracking_confidence: float = 0.6


@dataclass(frozen=True)
class GestureConfig:
    minimum_confidence: float = 0.72
    open_palm_confidence: float = 0.75
    fist_confidence: float = 0.75
    pinch_confidence: float = 0.75


@dataclass(frozen=True)
class SwipeConfig:
    history_seconds: float = 0.35
    minimum_displacement: float = 0.16
    minimum_velocity: float = 0.65
    maximum_vertical: float = 0.12
    refractory_seconds: float = 0.6


@dataclass(frozen=True)
class InteractionConfig:
    wake_hold_seconds: float = 0.8
    target_dwell_seconds: float = 0.65
    target_loss_grace_seconds: float = 0.2
    hand_loss_timeout_seconds: float = 0.8
    action_timeout_seconds: float = 4.0
    armed_timeout_seconds: float = 8.0
    cooldown_seconds: float = 1.2
    neutral_frames: int = 3
    selection_mode: str = "ray"


@dataclass(frozen=True)
class SerialConfig:
    port: str | None = None
    auto_discover: bool = True
    baud_rate: int = 115200
    ack_timeout_seconds: float = 1.0
    retries: int = 0


@dataclass(frozen=True)
class LoggingConfig:
    directory: Path = Path("data/logs")
    level: str = "INFO"
    screenshots: Path = Path("data/screenshots")


@dataclass(frozen=True)
class OverlayConfig:
    enabled: bool = True
    show_help: bool = True


@dataclass(frozen=True)
class RuntimeConfig:
    headless: bool = False
    mock_ack_delay_seconds: float = 0.05
    commands_enabled_on_startup: bool = False


@dataclass(frozen=True)
class TargetConfig:
    name: str
    display_name: str
    polygon: tuple[tuple[float, float], ...]
    enabled: bool = True


@dataclass(frozen=True)
class AppConfig:
    camera: CameraConfig = field(default_factory=CameraConfig)
    tracking: TrackingConfig = field(default_factory=TrackingConfig)
    gestures: GestureConfig = field(default_factory=GestureConfig)
    swipe: SwipeConfig = field(default_factory=SwipeConfig)
    interaction: InteractionConfig = field(default_factory=InteractionConfig)
    serial: SerialConfig = field(default_factory=SerialConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    overlay: OverlayConfig = field(default_factory=OverlayConfig)
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)


def _mapping(value: object, field_name: str) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ConfigError(f"{field_name}: expected a mapping")
    return cast(dict[str, Any], value)


def _load_yaml(path: Path) -> dict[str, Any]:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError as exc:
        raise ConfigError(f"configuration file not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {path}: {exc}") from exc
    data = _mapping(raw, str(path))
    extends = data.pop("extends", None)
    if extends:
        base = _load_yaml(path.parent / str(extends))
        return _deep_merge(base, data)
    return data


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _construct(cls: type[Any], data: dict[str, Any], section: str) -> Any:
    allowed = set(cls.__dataclass_fields__)
    unknown = set(data) - allowed
    if unknown:
        raise ConfigError(f"{section}.{sorted(unknown)[0]}: unknown field")
    try:
        return cls(**data)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{section}: {exc}") from exc


def load_app_config(path: Path) -> AppConfig:
    data = _load_yaml(path)
    allowed = {
        "camera",
        "tracking",
        "gestures",
        "swipe",
        "interaction",
        "serial",
        "logging",
        "overlay",
        "runtime",
    }
    unknown = set(data) - allowed
    if unknown:
        raise ConfigError(f"{sorted(unknown)[0]}: unknown section")
    serial_data = _mapping(data.get("serial"), "serial")
    logging_data = _mapping(data.get("logging"), "logging")
    if port := os.getenv("GESTURE_ROOM_SERIAL_PORT"):
        serial_data["port"] = port
    if level := os.getenv("GESTURE_ROOM_LOG_LEVEL"):
        logging_data["level"] = level
    logging_data = {
        **logging_data,
        **{
            key: Path(value)
            for key, value in logging_data.items()
            if key in {"directory", "screenshots"}
        },
    }
    tracking_data = _mapping(data.get("tracking"), "tracking")
    if "model_path" in tracking_data:
        tracking_data["model_path"] = Path(tracking_data["model_path"])
    config = AppConfig(
        camera=_construct(CameraConfig, _mapping(data.get("camera"), "camera"), "camera"),
        tracking=_construct(TrackingConfig, tracking_data, "tracking"),
        gestures=_construct(GestureConfig, _mapping(data.get("gestures"), "gestures"), "gestures"),
        swipe=_construct(SwipeConfig, _mapping(data.get("swipe"), "swipe"), "swipe"),
        interaction=_construct(
            InteractionConfig, _mapping(data.get("interaction"), "interaction"), "interaction"
        ),
        serial=_construct(SerialConfig, serial_data, "serial"),
        logging=_construct(LoggingConfig, logging_data, "logging"),
        overlay=_construct(OverlayConfig, _mapping(data.get("overlay"), "overlay"), "overlay"),
        runtime=_construct(RuntimeConfig, _mapping(data.get("runtime"), "runtime"), "runtime"),
    )
    _validate_app(config)
    return config


def _validate_app(config: AppConfig) -> None:
    checks = {
        "camera.width": config.camera.width > 0,
        "camera.height": config.camera.height > 0,
        "camera.fps": config.camera.fps > 0,
        "tracking.max_hands": config.tracking.max_hands > 0,
        "interaction.neutral_frames": config.interaction.neutral_frames > 0,
        "serial.baud_rate": config.serial.baud_rate > 0,
        "serial.retries": config.serial.retries >= 0,
    }
    for name, valid in checks.items():
        if not valid:
            raise ConfigError(f"{name}: value is outside the valid range")
    confidences = [
        config.tracking.detection_confidence,
        config.tracking.tracking_confidence,
        config.gestures.minimum_confidence,
    ]
    if any(value < 0 or value > 1 for value in confidences):
        raise ConfigError("confidence values must be between 0 and 1")
    if config.tracking.preferred_hand not in {"left", "right", "either"}:
        raise ConfigError("tracking.preferred_hand: expected left, right, or either")
    if config.interaction.selection_mode not in {"ray", "zone"}:
        raise ConfigError("interaction.selection_mode: expected ray or zone")


def load_targets(path: Path) -> dict[str, TargetConfig]:
    raw = _mapping(_load_yaml(path).get("targets"), "targets")
    targets: dict[str, TargetConfig] = {}
    for name, value in raw.items():
        item = _mapping(value, f"targets.{name}")
        polygon_raw = item.get("polygon", [])
        try:
            polygon = tuple((float(point[0]), float(point[1])) for point in polygon_raw)
        except (TypeError, ValueError, IndexError) as exc:
            raise ConfigError(f"targets.{name}.polygon: expected [x, y] pairs") from exc
        if len(polygon) < 3:
            raise ConfigError(f"targets.{name}.polygon: at least three vertices required")
        if any(not (0 <= x <= 1 and 0 <= y <= 1) for x, y in polygon):
            raise ConfigError(f"targets.{name}.polygon: coordinates must be normalized 0..1")
        targets[name] = TargetConfig(
            name=name,
            display_name=str(item.get("display_name", name)),
            polygon=polygon,
            enabled=bool(item.get("enabled", True)),
        )
    if not any(target.enabled for target in targets.values()):
        raise ConfigError("targets: at least one enabled target is required")
    return targets


def load_commands(path: Path, targets: dict[str, TargetConfig]) -> dict[str, dict[str, str]]:
    raw = _mapping(_load_yaml(path).get("targets"), "targets")
    commands: dict[str, dict[str, str]] = {}
    for target_name, mapping in raw.items():
        commands[target_name] = {
            str(k): str(v) for k, v in _mapping(mapping, f"targets.{target_name}").items()
        }
    for name, target_config in targets.items():
        if target_config.enabled and not commands.get(name):
            raise ConfigError(f"commands.targets.{name}: enabled target needs at least one command")
    return commands
