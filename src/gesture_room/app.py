from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gesture_room.camera.opencv_camera import OpenCVCamera
from gesture_room.camera.synthetic_source import SyntheticSource
from gesture_room.camera.video_source import VideoSource
from gesture_room.clock import FakeClock, MonotonicClock
from gesture_room.config import AppConfig, TargetConfig
from gesture_room.errors import GestureRoomError, TransportError
from gesture_room.interaction.command_router import CommandRouter, RouteRejection
from gesture_room.interaction.state_machine import InteractionStateMachine
from gesture_room.interaction.target_selector import TargetSelector
from gesture_room.logging.event_logger import EventLogger
from gesture_room.logging.trial_logger import TrialLogger
from gesture_room.models import (
    FailureCode,
    Gesture,
    InteractionEvent,
    InteractionState,
    RuntimeStatus,
    TrialRecord,
)
from gesture_room.perception.gesture_classifier import ClassifierThresholds, GestureClassifier
from gesture_room.perception.hand_tracker import MediaPipeHandTracker
from gesture_room.perception.pointing import compute_pointing
from gesture_room.perception.swipe_detector import SwipeDetector
from gesture_room.transport.base import CommandTransport
from gesture_room.transport.mock_transport import MockTransport
from gesture_room.transport.serial_transport import SerialTransport
from gesture_room.ui.overlay import OverlayRenderer


def make_transport(config: AppConfig, mode: str, clock: Any | None = None) -> CommandTransport:
    if mode == "mock":
        return MockTransport(config.runtime.mock_ack_delay_seconds, clock=clock)
    return SerialTransport(
        config.serial.port,
        config.serial.baud_rate,
        config.serial.auto_discover,
        clock=clock,
    )


def run_synthetic_demo(
    config: AppConfig,
    targets: dict[str, TargetConfig],
    mappings: dict[str, dict[str, str]],
    log_directory: Path | None = None,
) -> dict[str, Any]:
    clock = FakeClock()
    source = SyntheticSource(clock)
    fsm = InteractionStateMachine(config.interaction, enabled=True)
    router = CommandRouter(targets, mappings, config.gestures.minimum_confidence)
    transport = MockTransport(config.runtime.mock_ack_delay_seconds, clock=clock)
    directory = log_directory or config.logging.directory
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    session = f"synthetic-{stamp}"
    event_logger = EventLogger(directory / f"{session}.jsonl", clock, session)
    trial_logger = TrialLogger(directory / f"{session}.trials.csv")
    transitions: list[str] = []
    sent = 0
    acknowledged = 0
    pending_trial: TrialRecord | None = None
    with source, transport, event_logger, trial_logger:
        event_logger.log("session_start", fsm.state, {"mode": "synthetic", "transport": "mock"})
        while (observation := source.next_observation()) is not None:
            event_logger.log(
                "fsm_input",
                fsm.state,
                {
                    "timestamp": observation.timestamp,
                    "gesture": observation.gesture.value,
                    "confidence": observation.confidence,
                    "target": observation.target,
                    "hand_present": True,
                    "enabled": True,
                },
            )
            for ack in transport.poll():
                if router.complete(ack.command_id):
                    acknowledged += ack.status == "ok"
                    if pending_trial:
                        pending_trial.ack_status = ack.status
                        pending_trial.latency_ms = (
                            ack.received_at
                            - (
                                pending_trial.command_id
                                and float(pending_trial.notes)
                                or ack.received_at
                            )
                        ) * 1000
                        pending_trial.observed_success = None
                        pending_trial.notes = ""
                        trial_logger.write(pending_trial)
                        pending_trial = None
                    result = fsm.step(
                        InteractionEvent(clock.now(), Gesture.NEUTRAL, enabled=True, ack=ack)
                    )
                    _record_result(event_logger, result, transitions)
            result = fsm.step(
                InteractionEvent(
                    observation.timestamp,
                    observation.gesture,
                    observation.confidence,
                    observation.target,
                    enabled=True,
                )
            )
            _record_result(event_logger, result, transitions)
            if result.action:
                target, gesture, confidence = result.action
                routed = router.route(target, gesture, confidence, clock.now(), True)
                if isinstance(routed, RouteRejection):
                    event_logger.log(
                        "command_rejected",
                        fsm.state,
                        {"code": routed.code, "reason": routed.reason},
                    )
                else:
                    transport.send(routed)
                    sent += 1
                    pending_trial = TrialRecord(
                        session,
                        str(uuid.uuid4()),
                        routed.host_timestamp,
                        target=target,
                        gesture=gesture.value,
                        gesture_confidence=confidence,
                        state_before="action",
                        state_after="waiting_for_ack",
                        command_id=routed.id,
                        command=routed.command,
                        transport="mock",
                        sent=True,
                        notes=str(clock.now()),
                    )
                    event_logger.log(
                        "command_sent",
                        fsm.state,
                        {
                            "id": routed.id,
                            "target": target,
                            "command": routed.command,
                            "gesture": routed.gesture.value,
                        },
                    )
            print(
                json.dumps(
                    {
                        "time": observation.timestamp,
                        "gesture": observation.gesture.value,
                        "state": fsm.state.value,
                    }
                )
            )
        clock.advance(config.runtime.mock_ack_delay_seconds + 0.01)
        for ack in transport.poll():
            router.complete(ack.command_id)
            acknowledged += ack.status == "ok"
            if pending_trial:
                pending_trial.ack_status = ack.status
                pending_trial.latency_ms = (ack.received_at - float(pending_trial.notes)) * 1000
                pending_trial.observed_success = None
                pending_trial.notes = ""
                trial_logger.write(pending_trial)
            result = fsm.step(InteractionEvent(clock.now(), Gesture.NEUTRAL, enabled=True, ack=ack))
            _record_result(event_logger, result, transitions)
        event_logger.log("session_end", fsm.state, {"sent": sent, "acknowledged": acknowledged})
    summary = {
        "sent": sent,
        "acknowledged": acknowledged,
        "transitions": transitions,
        "log": str(event_logger.path),
    }
    print(json.dumps({"demo_summary": summary}))
    if sent != 1 or acknowledged != 1:
        raise GestureRoomError(f"synthetic safety path failed: {summary}")
    return summary


def _record_result(event_logger: EventLogger, result: Any, transitions: list[str]) -> None:
    if result.transition:
        text = f"{result.transition.before.value}->{result.transition.after.value}"
        transitions.append(text)
        event_logger.log(
            "state_transition",
            result.state,
            {
                "before": result.transition.before.value,
                "after": result.transition.after.value,
                "reason": result.transition.reason,
            },
        )


def run_live(
    config: AppConfig,
    targets: dict[str, TargetConfig],
    mappings: dict[str, dict[str, str]],
    transport_mode: str,
    source_mode: str = "camera",
    video: Path | None = None,
) -> None:
    import cv2

    clock = MonotonicClock()
    source: Any = (
        VideoSource(video, config.camera.mirror, clock)
        if source_mode == "video" and video is not None
        else OpenCVCamera(
            config.camera.index,
            config.camera.width,
            config.camera.height,
            config.camera.fps,
            config.camera.mirror,
            clock,
        )
    )
    tracker = MediaPipeHandTracker(
        config.tracking.max_hands,
        config.tracking.detection_confidence,
        config.tracking.tracking_confidence,
        config.tracking.preferred_hand,
        config.tracking.model_path,
    )
    classifier = GestureClassifier(ClassifierThresholds(config.gestures.minimum_confidence))
    swipe = SwipeDetector(
        config.swipe.history_seconds,
        config.swipe.minimum_displacement,
        config.swipe.minimum_velocity,
        config.swipe.maximum_vertical,
        config.swipe.refractory_seconds,
    )
    selector = TargetSelector(
        targets,
        config.interaction.target_dwell_seconds,
        config.interaction.target_loss_grace_seconds,
        config.interaction.selection_mode,
    )
    enabled = config.runtime.commands_enabled_on_startup
    fsm = InteractionStateMachine(config.interaction, enabled)
    router = CommandRouter(targets, mappings, config.gestures.minimum_confidence)
    transport = make_transport(config, transport_mode, clock)
    renderer = OverlayRenderer(config.overlay.show_help)
    status = RuntimeStatus(state=fsm.state, enabled=enabled)
    status.diagnostics["transport"] = transport_mode
    event_path = (
        config.logging.directory / f"session-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.jsonl"
    )
    event_logger = EventLogger(event_path, clock)
    trial_logger = TrialLogger(event_path.with_name(event_path.stem + ".trials.csv"))
    pending_trials: dict[int, TrialRecord] = {}
    send_times: dict[int, float] = {}
    attempts: dict[int, int] = {}
    previous_hand_present = False
    previous_gesture = Gesture.UNKNOWN
    previous_candidate: str | None = None
    try:
        source.open()
        transport.open()
        event_logger.open()
        trial_logger.open()
        event_logger.log(
            "session_start",
            fsm.state,
            {
                "transport": transport_mode,
                "commands_enabled": enabled,
                "camera": {
                    "width": config.camera.width,
                    "height": config.camera.height,
                    "fps": config.camera.fps,
                    "mirror": config.camera.mirror,
                },
                "selection_mode": config.interaction.selection_mode,
                "max_hands": config.tracking.max_hands,
                "target_names": sorted(targets),
            },
        )
        while True:
            frame = source.read()
            if frame is None:
                if source_mode == "video":
                    break
                continue
            hands = tracker.process(frame.image, frame.metadata)
            primary = hands[0] if hands else None
            gesture = Gesture.NEUTRAL
            confidence = 0.0
            pointing = None
            selected_name = None
            selection_progress = 0.0
            swipe_displacement = 0.0
            swipe_velocity = 0.0
            if primary:
                static = classifier.classify(primary)
                swipe_result = swipe.update(frame.metadata.timestamp, primary.palm_center)
                gesture = (
                    swipe_result.gesture
                    if swipe_result.gesture != Gesture.NEUTRAL
                    else static.gesture
                )
                confidence = 0.95 if swipe_result.gesture != Gesture.NEUTRAL else static.confidence
                swipe_displacement = swipe_result.displacement_x
                swipe_velocity = swipe_result.velocity
                pointing = compute_pointing(primary)
                if fsm.state in {InteractionState.ARMED, InteractionState.POINTING}:
                    selection = selector.update(pointing)
                    selection_progress = selection.progress
                    status.candidate, status.selected = (
                        selection.candidate,
                        selection.selected or status.selected,
                    )
                    selected_name = selection.selected.target if selection.selected else None
                elif fsm.state in {
                    InteractionState.IDLE,
                    InteractionState.WAKE_HOLD,
                    InteractionState.DISABLED,
                }:
                    selector.reset()
                    status.candidate = None
            else:
                swipe.update(frame.metadata.timestamp, None)
            hand_present = primary is not None
            if status.recording and hand_present != previous_hand_present:
                event_logger.log(
                    "hand_acquired" if hand_present else "hand_lost",
                    fsm.state,
                    {"handedness": primary.handedness if primary else None},
                    frame.metadata.frame_id,
                )
            if status.recording and gesture != previous_gesture:
                event_logger.log(
                    "gesture_candidate_changed",
                    fsm.state,
                    {"gesture": gesture.value, "confidence": confidence},
                    frame.metadata.frame_id,
                )
            candidate_name = status.candidate.target if status.candidate else None
            if status.recording and candidate_name != previous_candidate:
                event_logger.log(
                    "target_candidate_changed",
                    fsm.state,
                    {"target": candidate_name, "progress": selection_progress},
                    frame.metadata.frame_id,
                )
            previous_hand_present = hand_present
            previous_gesture = gesture
            previous_candidate = candidate_name
            now = frame.metadata.timestamp
            in_flight = router.in_flight
            if (
                in_flight is not None
                and now - send_times.get(in_flight, now) >= config.serial.ack_timeout_seconds
            ):
                command = status.last_command
                if command is not None and attempts.get(in_flight, 1) <= config.serial.retries:
                    transport.send(command)
                    attempts[in_flight] = attempts.get(in_flight, 1) + 1
                    send_times[in_flight] = now
                    if status.recording:
                        event_logger.log(
                            "command_retry",
                            fsm.state,
                            {"id": in_flight, "attempt": attempts[in_flight]},
                        )
                else:
                    router.complete(in_flight)
                    if fsm.state == InteractionState.WAITING_FOR_ACK:
                        fsm.transport_failed(now, "ack timeout")
                    trial = pending_trials.pop(in_flight, None)
                    if trial:
                        trial.ack_status = "timeout"
                        trial.failure_code = FailureCode.TIMEOUT
                        trial_logger.write(trial)
                    status.warning = f"ACK timeout for command {in_flight}"
                    if status.recording:
                        event_logger.log("timeout", fsm.state, {"id": in_flight})
            ack = None
            for candidate_ack in transport.poll():
                if router.complete(candidate_ack.command_id):
                    ack = candidate_ack
                    break
                if status.recording:
                    event_logger.log(
                        "ack_id_mismatch",
                        fsm.state,
                        {"id": candidate_ack.command_id},
                        frame.metadata.frame_id,
                    )
            result = fsm.step(
                InteractionEvent(
                    frame.metadata.timestamp,
                    gesture,
                    confidence,
                    selected_name,
                    hand_present=primary is not None,
                    enabled=enabled,
                    ack=ack,
                )
            )
            if result.transition and status.recording:
                event_logger.log(
                    "state_transition",
                    result.state,
                    {
                        "before": result.transition.before.value,
                        "after": result.transition.after.value,
                        "reason": result.transition.reason,
                    },
                    frame.metadata.frame_id,
                )
            if result.action:
                routed = router.route(*result.action, frame.metadata.timestamp, enabled)
                if isinstance(routed, RouteRejection):
                    status.warning = routed.reason
                    if status.recording:
                        event_logger.log(
                            "command_rejected",
                            fsm.state,
                            {"code": routed.code, "reason": routed.reason},
                        )
                else:
                    trial = TrialRecord(
                        event_logger.session_id,
                        str(uuid.uuid4()),
                        routed.host_timestamp,
                        frame_id=frame.metadata.frame_id,
                        target=routed.target,
                        target_score=status.selected.score if status.selected else None,
                        gesture=routed.gesture.value,
                        gesture_confidence=routed.confidence,
                        state_before="action",
                        state_after="waiting_for_ack",
                        command_id=routed.id,
                        command=routed.command,
                        transport=transport_mode,
                    )
                    pending_trials[routed.id] = trial
                    try:
                        transport.send(routed)
                        trial.sent = True
                        send_times[routed.id] = now
                        attempts[routed.id] = 1
                        status.last_command = routed
                        if status.recording:
                            event_logger.log(
                                "command_sent",
                                fsm.state,
                                {
                                    "id": routed.id,
                                    "target": routed.target,
                                    "command": routed.command,
                                    "gesture": routed.gesture.value,
                                },
                            )
                    except TransportError as exc:
                        status.warning = str(exc)
                        fsm.transport_failed(clock.now(), str(exc))
                        router.complete(routed.id)
                        trial.failure_code = FailureCode.TRANSPORT
                        trial.notes = str(exc)
                        trial_logger.write(trial)
                        pending_trials.pop(routed.id, None)
            if ack:
                status.last_ack = ack
                trial = pending_trials.pop(ack.command_id, None)
                if trial:
                    trial.ack_status = ack.status
                    trial.latency_ms = (ack.received_at - send_times[ack.command_id]) * 1000
                    trial.failure_code = FailureCode.NONE if ack.status == "ok" else FailureCode.IR
                    trial_logger.write(trial)
                    status.diagnostics["latency_ms"] = trial.latency_ms
                if status.recording:
                    event_logger.log(
                        "ack_received", fsm.state, {"id": ack.command_id, "status": ack.status}
                    )
            if fsm.state == InteractionState.IDLE:
                selector.reset()
                status.candidate = None
                status.selected = None
            status.state, status.enabled, status.last_gesture, status.fps = (
                fsm.state,
                enabled,
                gesture,
                frame.metadata.measured_fps,
            )
            status.diagnostics.update(
                frame_timestamp=frame.metadata.timestamp,
                primary_hand=primary.handedness if primary else "none",
                gesture_confidence=confidence,
                candidate_progress=selection_progress,
                swipe_displacement=swipe_displacement,
                swipe_velocity=swipe_velocity,
                wake_progress=(
                    min(
                        1.0,
                        (now - fsm.entered_at) / config.interaction.wake_hold_seconds,
                    )
                    if fsm.state == InteractionState.WAKE_HOLD
                    else 0.0
                ),
                cooldown_remaining=(
                    max(
                        0.0,
                        config.interaction.cooldown_seconds - (now - fsm.entered_at),
                    )
                    if fsm.state == InteractionState.COOLDOWN
                    else 0.0
                ),
            )
            if not config.runtime.headless:
                renderer.draw(frame.image, status, targets, primary, pointing)
                cv2.imshow("Gesture-Controlled Room", frame.image)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == 32:
                    enabled = not enabled
                    if status.recording:
                        event_logger.log("enabled_changed", fsm.state, {"enabled": enabled})
                elif key == 27:
                    fsm.step(InteractionEvent(clock.now(), cancel=True, enabled=enabled))
                    selector.reset()
                elif key == ord("r"):
                    fsm.step(InteractionEvent(clock.now(), cancel=True, enabled=enabled))
                    router.reset()
                elif key == ord("l"):
                    status.recording = not status.recording
                    event_logger.log("logging_toggled", fsm.state, {"recording": status.recording})
                elif key == ord("h"):
                    renderer.show_help = not renderer.show_help
                elif key == ord("c"):
                    status.warning = "Quit and run gesture-room calibrate-zones"
                elif key == ord("s"):
                    config.logging.screenshots.mkdir(parents=True, exist_ok=True)
                    saved = cv2.imwrite(
                        str(config.logging.screenshots / f"frame-{frame.metadata.frame_id}.png"),
                        frame.image,
                    )
                    if not saved:
                        status.warning = "screenshot save failed"
                        event_logger.log("recoverable_error", fsm.state, {"error": status.warning})
    finally:
        for trial in pending_trials.values():
            trial.failure_code = FailureCode.CANCELLED
            trial.notes = "application shutdown before acknowledgement"
            trial_logger.write(trial)
        event_logger.log("session_end", fsm.state) if event_logger.file else None
        trial_logger.close()
        event_logger.close()
        tracker.close()
        transport.close()
        source.close()
        cv2.destroyAllWindows()
