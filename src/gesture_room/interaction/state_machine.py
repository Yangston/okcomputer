from __future__ import annotations

from dataclasses import dataclass

from gesture_room.config import InteractionConfig
from gesture_room.models import Gesture, InteractionEvent, InteractionState, StateTransition


@dataclass(frozen=True)
class StepResult:
    state: InteractionState
    transition: StateTransition | None = None
    action: tuple[str, Gesture, float] | None = None
    failure: str | None = None


class InteractionStateMachine:
    """Pure deterministic state machine. All timestamps must be monotonic seconds."""

    active_states = set(InteractionState) - {InteractionState.DISABLED, InteractionState.IDLE}
    action_gestures = {Gesture.FIST, Gesture.PINCH, Gesture.SWIPE_LEFT, Gesture.SWIPE_RIGHT}

    def __init__(self, config: InteractionConfig, enabled: bool = False) -> None:
        self.config = config
        self.state = InteractionState.IDLE if enabled else InteractionState.DISABLED
        self.entered_at = 0.0
        self.selected_target: str | None = None
        self.neutral_count = 0
        self.neutral_seen = False
        self.command_emitted = False
        self.last_hand_seen = 0.0
        self.last_event_at = float("-inf")
        self.pending_action: tuple[Gesture, float] | None = None

    def _transition(
        self, after: InteractionState, timestamp: float, reason: str
    ) -> StateTransition:
        transition = StateTransition(timestamp, self.state, after, reason)
        self.state = after
        self.entered_at = timestamp
        return transition

    def step(self, event: InteractionEvent) -> StepResult:
        now = event.timestamp
        if now < self.last_event_at:
            return StepResult(self.state, failure="stale_event")
        self.last_event_at = now
        transition: StateTransition | None
        if not event.enabled:
            transition = None
            if self.state != InteractionState.DISABLED:
                transition = self._transition(InteractionState.DISABLED, now, "software disabled")
            self._clear()
            return StepResult(self.state, transition)
        if self.state == InteractionState.DISABLED:
            transition = self._transition(InteractionState.IDLE, now, "manually enabled")
            return StepResult(self.state, transition)
        if event.cancel and self.state in self.active_states:
            self._clear()
            transition = self._transition(InteractionState.IDLE, now, "user cancelled")
            return StepResult(
                self.state,
                transition,
                failure="cancelled",
            )
        if event.hand_present:
            self.last_hand_seen = now
        elif (
            self.state in self.active_states
            and now - self.last_hand_seen >= self.config.hand_loss_timeout_seconds
        ):
            self._clear()
            transition = self._transition(InteractionState.IDLE, now, "hand loss timeout")
            return StepResult(
                self.state,
                transition,
                failure="hand_loss",
            )

        transition = None
        action: tuple[str, Gesture, float] | None = None
        failure: str | None = None
        if self.state == InteractionState.IDLE:
            if event.gesture == Gesture.OPEN_PALM and event.gesture_confidence >= 0.72:
                transition = self._transition(InteractionState.WAKE_HOLD, now, "open palm detected")
        elif self.state == InteractionState.WAKE_HOLD:
            if event.gesture != Gesture.OPEN_PALM or event.gesture_confidence < 0.72:
                transition = self._transition(InteractionState.IDLE, now, "wake pose lost early")
            elif now - self.entered_at >= self.config.wake_hold_seconds:
                transition = self._transition(InteractionState.ARMED, now, "wake hold complete")
        elif self.state in {InteractionState.ARMED, InteractionState.POINTING}:
            if now - self.entered_at >= self.config.armed_timeout_seconds:
                transition = self._transition(InteractionState.IDLE, now, "selection timeout")
                failure = "selection_timeout"
            elif event.target:
                self.selected_target = event.target
                transition = self._transition(
                    InteractionState.TARGET_SELECTED, now, "target dwell complete"
                )
            elif self.state == InteractionState.ARMED:
                transition = self._transition(InteractionState.POINTING, now, "awaiting target")
        elif self.state == InteractionState.TARGET_SELECTED:
            self.neutral_count = 0
            self.neutral_seen = False
            transition = self._transition(
                InteractionState.WAITING_FOR_NEUTRAL, now, "require neutral separation"
            )
        elif self.state == InteractionState.WAITING_FOR_NEUTRAL:
            if now - self.entered_at >= self.config.action_timeout_seconds:
                transition = self._transition(InteractionState.IDLE, now, "action timeout")
                failure = "action_timeout"
            elif event.gesture == Gesture.NEUTRAL:
                self.neutral_count += 1
                self.neutral_seen = self.neutral_count >= self.config.neutral_frames
            elif (
                self.neutral_seen
                and event.gesture in self.action_gestures
                and event.gesture_confidence >= 0.72
            ):
                self.pending_action = (event.gesture, event.gesture_confidence)
                transition = self._transition(InteractionState.ACTION, now, "valid action gesture")
        elif self.state == InteractionState.ACTION:
            if (
                not self.command_emitted
                and self.selected_target is not None
                and self.pending_action is not None
            ):
                gesture, confidence = self.pending_action
                action = (self.selected_target, gesture, confidence)
                self.command_emitted = True
                transition = self._transition(
                    InteractionState.WAITING_FOR_ACK, now, "exactly one command emitted"
                )
        elif self.state == InteractionState.WAITING_FOR_ACK:
            if event.ack is not None:
                if event.ack.status == "ok":
                    transition = self._transition(InteractionState.COOLDOWN, now, "acknowledged")
                else:
                    transition = self._transition(
                        InteractionState.COOLDOWN, now, "device rejected command"
                    )
                    failure = event.ack.error or "ack_error"
            elif now - self.entered_at >= self.config.action_timeout_seconds:
                transition = self._transition(InteractionState.COOLDOWN, now, "ack timeout")
                failure = "ack_timeout"
        elif self.state == InteractionState.COOLDOWN:
            if (
                now - self.entered_at >= self.config.cooldown_seconds
                and event.gesture == Gesture.NEUTRAL
            ):
                self._clear()
                transition = self._transition(
                    InteractionState.IDLE, now, "cooldown complete and neutral"
                )
        elif self.state == InteractionState.FAULT and event.cancel:
            self._clear()
            transition = self._transition(InteractionState.IDLE, now, "fault reset")
        return StepResult(self.state, transition, action, failure)

    def transport_failed(self, timestamp: float, reason: str) -> StepResult:
        transition = self._transition(InteractionState.COOLDOWN, timestamp, reason)
        return StepResult(self.state, transition, failure=reason)

    def _clear(self) -> None:
        self.selected_target = None
        self.neutral_count = 0
        self.neutral_seen = False
        self.command_emitted = False
        self.pending_action = None
