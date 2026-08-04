from pathlib import Path

import pytest

from gesture_room.clock import FakeClock
from gesture_room.interaction.command_router import CommandRouter, RouteRejection
from gesture_room.models import Gesture, RoutedCommand
from gesture_room.transport.mock_transport import MockTransport
from gesture_room.transport.protocol import LineBuffer, ProtocolError, decode_ack, encode_command


def test_router_mappings_and_rejections(example_targets, example_commands):
    router = CommandRouter(example_targets, example_commands, 0.7)
    command = router.route("lamp", Gesture.FIST, 0.9, 1.0, True)
    assert isinstance(command, RoutedCommand) and command.command == "POWER_TOGGLE"
    assert isinstance(router.route("lamp", Gesture.FIST, 0.9, 1.1, True), RouteRejection)
    assert router.complete(command.id)
    assert isinstance(router.route("missing", Gesture.FIST, 0.9, 1.2, True), RouteRejection)
    assert isinstance(router.route("lamp", Gesture.PINCH, 0.9, 1.2, True), RouteRejection)
    assert isinstance(router.route("lamp", Gesture.FIST, 0.2, 1.2, True), RouteRejection)
    assert isinstance(router.route("lamp", Gesture.FIST, 0.9, 1.2, False), RouteRejection)


def test_protocol_encode_decode_and_partial_lines():
    command = RoutedCommand(42, "fan", "FAN_UP", Gesture.SWIPE_RIGHT, 0.93, 0)
    assert encode_command(command).endswith(b"\n")
    ack = decode_ack(Path("tests/fixtures/protocol_messages/ack_ok.json").read_bytes(), 2.0)
    assert ack.command_id == 42 and ack.ir_sent
    buffer = LineBuffer()
    assert buffer.feed(b'{"x":') == []
    assert buffer.feed(b"1}\nhello\n") == [b'{"x":1}', b"hello"]
    with pytest.raises(ProtocolError):
        decode_ack("not json", 0)


@pytest.mark.parametrize(
    "scenario,ack_count", [("success", 1), ("timeout", 0), ("malformed", 0), ("reject", 1)]
)
def test_mock_scenarios(scenario, ack_count):
    clock = FakeClock()
    transport = MockTransport(0.1, scenario=scenario, clock=clock)
    transport.open()
    command = RoutedCommand(1, "lamp", "POWER_TOGGLE", Gesture.FIST, 0.9, 0)
    transport.send(command)
    clock.advance(0.11)
    result = transport.poll()
    assert len(result) == ack_count
    if scenario == "reject":
        assert result[0].status == "error"
    transport.close()


def test_mock_disconnect():
    transport = MockTransport(scenario="disconnect")
    transport.open()
    with pytest.raises(Exception, match="disconnected"):
        transport.send(RoutedCommand(1, "x", "PING", Gesture.NEUTRAL, 1, 0))
