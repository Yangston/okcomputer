from __future__ import annotations

from dataclasses import dataclass

from gesture_room.errors import TransportError


@dataclass(frozen=True)
class PortInfo:
    device: str
    description: str
    hardware_id: str


def list_ports() -> list[PortInfo]:
    from serial.tools import list_ports as serial_list_ports

    return [
        PortInfo(port.device, port.description, port.hwid) for port in serial_list_ports.comports()
    ]


def discover_port() -> str:
    ports = list_ports()
    likely = [
        port
        for port in ports
        if any(
            token in f"{port.description} {port.hardware_id}".lower()
            for token in ("usb", "cp210", "ch340", "esp32")
        )
    ]
    if len(likely) == 1:
        return likely[0].device
    details = ", ".join(f"{port.device} ({port.description})" for port in ports) or "none"
    if not likely:
        raise TransportError(f"no unambiguous USB serial device found; available ports: {details}")
    raise TransportError(f"multiple likely USB serial devices found; available ports: {details}")
