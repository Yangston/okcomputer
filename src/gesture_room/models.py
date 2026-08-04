from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class Gesture(StrEnum):
    NEUTRAL = "neutral"
    OPEN_PALM = "open_palm"
    FIST = "fist"
    PINCH = "pinch"
    SWIPE_LEFT = "swipe_left"
    SWIPE_RIGHT = "swipe_right"
    UNKNOWN = "unknown"


class InteractionState(StrEnum):
    DISABLED = "disabled"
    IDLE = "idle"
    WAKE_HOLD = "wake_hold"
    ARMED = "armed"
    POINTING = "pointing"
    TARGET_SELECTED = "target_selected"
    WAITING_FOR_NEUTRAL = "waiting_for_neutral"
    ACTION = "action"
    WAITING_FOR_ACK = "waiting_for_ack"
    COOLDOWN = "cooldown"
    FAULT = "fault"


class FailureCode(StrEnum):
    VISION = "vision"
    GESTURE = "gesture"
    SELECT = "select"
    FSM = "fsm"
    TRANSPORT = "transport"
    IR = "ir"
    TARGET = "target"
    CONFIG = "config"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    NONE = "none"


@dataclass(frozen=True)
class FrameMetadata:
    frame_id: int
    timestamp: float
    width: int
    height: int
    measured_fps: float = 0.0


@dataclass(frozen=True)
class Landmark:
    x: float
    y: float
    z: float = 0.0
    visibility: float = 1.0


@dataclass(frozen=True)
class HandLandmarks:
    points: tuple[Landmark, ...]

    def __post_init__(self) -> None:
        if len(self.points) != 21:
            raise ValueError("hand landmarks must contain exactly 21 points")

    def __getitem__(self, index: int) -> Landmark:
        return self.points[index]


@dataclass(frozen=True)
class HandObservation:
    frame_id: int
    timestamp: float
    landmarks: HandLandmarks
    handedness: str
    confidence: float
    palm_center: tuple[float, float]
    palm_scale: float


@dataclass(frozen=True)
class GestureObservation:
    frame_id: int
    timestamp: float
    gesture: Gesture
    confidence: float
    diagnostics: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class PointingObservation:
    frame_id: int
    timestamp: float
    origin: tuple[float, float]
    direction: tuple[float, float]
    tip: tuple[float, float]
    valid: bool
    diagnostics: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class TargetCandidate:
    target: str
    score: float
    since: float


@dataclass(frozen=True)
class SelectedTarget:
    target: str
    score: float
    selected_at: float


@dataclass(frozen=True)
class InteractionEvent:
    timestamp: float
    gesture: Gesture = Gesture.UNKNOWN
    gesture_confidence: float = 0.0
    target: str | None = None
    target_score: float = 0.0
    hand_present: bool = True
    cancel: bool = False
    enabled: bool = True
    ack: TransportAcknowledgement | None = None


@dataclass(frozen=True)
class StateTransition:
    timestamp: float
    before: InteractionState
    after: InteractionState
    reason: str


@dataclass(frozen=True)
class RoutedCommand:
    id: int
    target: str
    command: str
    gesture: Gesture
    confidence: float
    created_at: float
    host_timestamp: str = field(
        default_factory=lambda: (
            datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        )
    )


@dataclass(frozen=True)
class TransportAcknowledgement:
    command_id: int
    status: str
    ir_sent: bool
    received_at: float
    firmware_timestamp_ms: int | None = None
    duration_ms: int | None = None
    error: str | None = None


@dataclass
class TrialRecord:
    session_id: str
    trial_id: str
    timestamp: str
    frame_id: int | None = None
    target: str | None = None
    target_score: float | None = None
    gesture: str | None = None
    gesture_confidence: float | None = None
    state_before: str | None = None
    state_after: str | None = None
    command_id: int | None = None
    command: str | None = None
    transport: str | None = None
    sent: bool = False
    ack_status: str | None = None
    latency_ms: float | None = None
    frame_to_command_ms: float | None = None
    end_to_end_ms: float | None = None
    observed_success: bool | None = None
    failure_code: str = FailureCode.NONE
    notes: str = ""
    camera_condition: str = ""
    lighting_condition: str = ""
    distance_m: float | None = None
    angle_deg: float | None = None


@dataclass
class RuntimeStatus:
    state: InteractionState = InteractionState.DISABLED
    enabled: bool = False
    candidate: TargetCandidate | None = None
    selected: SelectedTarget | None = None
    last_gesture: Gesture = Gesture.UNKNOWN
    last_command: RoutedCommand | None = None
    last_ack: TransportAcknowledgement | None = None
    warning: str | None = None
    fps: float = 0.0
    recording: bool = True
    diagnostics: dict[str, Any] = field(default_factory=dict)
