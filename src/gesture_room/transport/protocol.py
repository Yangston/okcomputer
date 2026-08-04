from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, cast

from gesture_room.models import RoutedCommand, TransportAcknowledgement

PROTOCOL_VERSION = 1


class ProtocolError(ValueError):
    pass


def encode_command(command: RoutedCommand) -> bytes:
    payload = {
        "type": "command",
        "protocol_version": PROTOCOL_VERSION,
        "id": command.id,
        "target": command.target,
        "command": command.command,
        "gesture": command.gesture.value,
        "confidence": round(command.confidence, 4),
        "host_timestamp": command.host_timestamp,
    }
    validate_command_payload(payload)
    return (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")


def validate_command_payload(payload: dict[str, Any]) -> None:
    required = {
        "type",
        "protocol_version",
        "id",
        "target",
        "command",
        "gesture",
        "confidence",
        "host_timestamp",
    }
    missing = required - payload.keys()
    if missing:
        raise ProtocolError(f"command missing field: {sorted(missing)[0]}")
    if payload["type"] != "command" or payload["protocol_version"] != PROTOCOL_VERSION:
        raise ProtocolError("unsupported command type or protocol version")
    if not isinstance(payload["id"], int) or payload["id"] < 1:
        raise ProtocolError("command id must be a positive integer")
    if not isinstance(payload["confidence"], int | float) or not 0 <= payload["confidence"] <= 1:
        raise ProtocolError("confidence must be between 0 and 1")


def decode_ack(line: bytes | str, received_at: float) -> TransportAcknowledgement:
    try:
        text = line.decode("utf-8") if isinstance(line, bytes) else line
        value = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtocolError(f"invalid acknowledgement JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ProtocolError("acknowledgement must be a JSON object")
    payload = cast(dict[str, Any], value)
    required = {"type", "protocol_version", "id", "status", "ir_sent"}
    missing = required - payload.keys()
    if missing:
        raise ProtocolError(f"acknowledgement missing field: {sorted(missing)[0]}")
    if payload["type"] != "ack" or payload["protocol_version"] != PROTOCOL_VERSION:
        raise ProtocolError("unsupported acknowledgement type or protocol version")
    if not isinstance(payload["id"], int) or payload["status"] not in {"ok", "error"}:
        raise ProtocolError("invalid acknowledgement id or status")
    if not isinstance(payload["ir_sent"], bool):
        raise ProtocolError("acknowledgement ir_sent must be boolean")
    return TransportAcknowledgement(
        command_id=payload["id"],
        status=payload["status"],
        ir_sent=payload["ir_sent"],
        received_at=received_at,
        firmware_timestamp_ms=payload.get("firmware_timestamp_ms"),
        duration_ms=payload.get("duration_ms"),
        error=payload.get("error"),
    )


@dataclass
class LineBuffer:
    data: bytearray

    def __init__(self) -> None:
        self.data = bytearray()

    def feed(self, chunk: bytes) -> list[bytes]:
        self.data.extend(chunk)
        lines: list[bytes] = []
        while b"\n" in self.data:
            line, _, remainder = self.data.partition(b"\n")
            self.data = bytearray(remainder)
            if line.strip():
                lines.append(bytes(line).rstrip(b"\r"))
        return lines
