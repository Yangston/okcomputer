from pathlib import Path

from gesture_room.app import run_synthetic_demo
from gesture_room.config import InteractionConfig
from gesture_room.experiments.replay import replay_session
from gesture_room.interaction.state_machine import InteractionStateMachine
from gesture_room.models import Gesture, InteractionEvent, InteractionState, RoutedCommand
from gesture_room.transport.mock_transport import MockTransport


def test_synthetic_fist_flow(example_config, example_targets, example_commands, tmp_path):
    summary = run_synthetic_demo(example_config, example_targets, example_commands, tmp_path)
    assert summary["sent"] == summary["acknowledged"] == 1
    assert Path(summary["log"]).exists()


def test_synthetic_swipe_action_flow():
    machine = InteractionStateMachine(InteractionConfig(neutral_frames=1), enabled=True)
    for item in [
        InteractionEvent(0, Gesture.OPEN_PALM, 0.9),
        InteractionEvent(1, Gesture.OPEN_PALM, 0.9),
        InteractionEvent(1.1, Gesture.NEUTRAL, target="fan"),
        InteractionEvent(1.2, Gesture.NEUTRAL),
        InteractionEvent(1.3, Gesture.NEUTRAL),
        InteractionEvent(1.4, Gesture.SWIPE_RIGHT, 0.95),
    ]:
        machine.step(item)
    result = machine.step(InteractionEvent(1.5, Gesture.SWIPE_RIGHT, 0.95))
    assert result.action == ("fan", Gesture.SWIPE_RIGHT, 0.95)


def test_timeout_cancel_disable_and_failure_injection():
    machine = InteractionStateMachine(InteractionConfig(action_timeout_seconds=0.1), enabled=True)
    machine.state = InteractionState.WAITING_FOR_ACK
    machine.entered_at = 0
    assert machine.step(InteractionEvent(0.2)).failure == "ack_timeout"
    machine.state = InteractionState.POINTING
    assert machine.step(InteractionEvent(0.3, cancel=True)).state == InteractionState.IDLE
    machine.state = InteractionState.WAITING_FOR_ACK
    assert machine.step(InteractionEvent(0.4, enabled=False)).state == InteractionState.DISABLED
    transport = MockTransport(scenario="timeout")
    transport.open()
    transport.send(RoutedCommand(1, "lamp", "POWER_TOGGLE", Gesture.FIST, 1, 0))
    assert transport.poll() == []


def test_replay_fixture():
    summary = replay_session(Path("tests/fixtures/sample_logs/replay.jsonl"))
    assert summary.inputs == 5
    assert summary.mismatches == ()


def test_example_startup_configuration_without_hardware(
    example_config, example_targets, example_commands
):
    assert not example_config.runtime.commands_enabled_on_startup
    assert example_targets and example_commands
