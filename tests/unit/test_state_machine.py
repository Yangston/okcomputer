import pytest

from gesture_room.config import InteractionConfig
from gesture_room.interaction.state_machine import InteractionStateMachine
from gesture_room.models import (
    Gesture,
    InteractionEvent,
    InteractionState,
    TransportAcknowledgement,
)


def event(time, gesture=Gesture.NEUTRAL, confidence=0.95, target=None, **kwargs):
    return InteractionEvent(time, gesture, confidence, target, **kwargs)


def advance_to_waiting(machine):
    machine.step(event(0.0, Gesture.OPEN_PALM))
    machine.step(event(1.0, Gesture.OPEN_PALM))
    machine.step(event(1.1))
    machine.step(event(1.2, target="lamp"))
    machine.step(event(1.3))
    for stamp in (1.4, 1.5, 1.6):
        machine.step(event(stamp))


def test_happy_path_and_exactly_once():
    machine = InteractionStateMachine(InteractionConfig(), enabled=True)
    advance_to_waiting(machine)
    assert machine.state == InteractionState.WAITING_FOR_NEUTRAL
    assert machine.step(event(1.7, Gesture.FIST)).state == InteractionState.ACTION
    emitted = machine.step(event(1.8, Gesture.FIST))
    assert emitted.action == ("lamp", Gesture.FIST, 0.95)
    assert machine.step(event(1.9, Gesture.FIST)).action is None
    ack = TransportAcknowledgement(1, "ok", True, 2.0)
    assert machine.step(event(2.0, ack=ack)).state == InteractionState.COOLDOWN
    assert machine.step(event(3.3)).state == InteractionState.IDLE


def test_early_wake_and_low_confidence_rejection():
    machine = InteractionStateMachine(InteractionConfig(), enabled=True)
    machine.step(event(0, Gesture.OPEN_PALM))
    assert machine.step(event(0.2, Gesture.NEUTRAL)).state == InteractionState.IDLE
    assert machine.step(event(0.3, Gesture.OPEN_PALM, 0.3)).state == InteractionState.IDLE


def test_neutral_required():
    machine = InteractionStateMachine(InteractionConfig(), enabled=True)
    advance_to_waiting(machine)
    machine.neutral_seen = False
    assert machine.step(event(1.7, Gesture.FIST)).state == InteractionState.WAITING_FOR_NEUTRAL


def test_hand_loss_and_target_timeout():
    config = InteractionConfig(hand_loss_timeout_seconds=0.5, armed_timeout_seconds=0.5)
    machine = InteractionStateMachine(config, enabled=True)
    machine.step(event(0, Gesture.OPEN_PALM))
    assert machine.step(event(0.6, hand_present=False)).state == InteractionState.IDLE
    machine.step(event(1, Gesture.OPEN_PALM))
    machine.step(event(2, Gesture.OPEN_PALM))
    assert machine.step(event(2.6)).failure == "selection_timeout"


@pytest.mark.parametrize("state", list(InteractionState))
def test_disable_from_every_state(state):
    machine = InteractionStateMachine(InteractionConfig(), enabled=True)
    machine.state = state
    assert machine.step(event(1, enabled=False)).state == InteractionState.DISABLED


@pytest.mark.parametrize("state", list(InteractionState))
def test_cancel_from_every_active_state(state):
    machine = InteractionStateMachine(InteractionConfig(), enabled=True)
    machine.state = state
    result = machine.step(event(1, cancel=True))
    if state in machine.active_states:
        assert result.state == InteractionState.IDLE


def test_ack_timeout_and_id_mismatch_is_transport_concern():
    machine = InteractionStateMachine(InteractionConfig(action_timeout_seconds=0.2), enabled=True)
    machine.state = InteractionState.WAITING_FOR_ACK
    machine.entered_at = 1.0
    assert machine.step(event(1.3)).failure == "ack_timeout"


def test_stale_events_are_rejected_without_transition():
    machine = InteractionStateMachine(InteractionConfig(), enabled=True)
    machine.step(event(2.0))
    result = machine.step(event(1.0, Gesture.OPEN_PALM))
    assert result.failure == "stale_event"
    assert result.transition is None


def test_action_emission_preserves_triggering_gesture():
    machine = InteractionStateMachine(InteractionConfig(), enabled=True)
    advance_to_waiting(machine)
    machine.step(event(1.7, Gesture.SWIPE_LEFT, 0.91))
    result = machine.step(event(1.8, Gesture.NEUTRAL, 0.2))
    assert result.action == ("lamp", Gesture.SWIPE_LEFT, 0.91)
