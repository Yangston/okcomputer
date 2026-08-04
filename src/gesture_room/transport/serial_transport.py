from __future__ import annotations

import logging
import queue
import threading
import time
from collections.abc import Callable

from gesture_room.clock import Clock, MonotonicClock
from gesture_room.errors import TransportError
from gesture_room.models import RoutedCommand, TransportAcknowledgement
from gesture_room.transport.port_discovery import discover_port
from gesture_room.transport.protocol import LineBuffer, ProtocolError, decode_ack, encode_command

LOGGER = logging.getLogger(__name__)


class SerialTransport:
    name = "serial"

    def __init__(
        self,
        port: str | None,
        baud_rate: int = 115200,
        auto_discover: bool = True,
        clock: Clock | None = None,
        diagnostic: Callable[[str], None] | None = None,
    ) -> None:
        self.port = port
        self.baud_rate = baud_rate
        self.auto_discover = auto_discover
        self.clock = clock or MonotonicClock()
        self.diagnostic = diagnostic or LOGGER.warning
        self.serial: object | None = None
        self.stop_event = threading.Event()
        self.reader: threading.Thread | None = None
        self.acks: queue.Queue[TransportAcknowledgement] = queue.Queue()
        self.reader_error: Exception | None = None
        self.line_buffer = LineBuffer()

    def open(self) -> None:
        import serial

        selected = self.port or (discover_port() if self.auto_discover else None)
        if selected is None:
            raise TransportError("serial.port is required when automatic discovery is disabled")
        try:
            self.serial = serial.Serial(selected, self.baud_rate, timeout=0.1, write_timeout=1.0)
        except serial.SerialException as exc:
            raise TransportError(f"could not open serial port {selected}: {exc}") from exc
        self.stop_event.clear()
        self.line_buffer = LineBuffer()
        self.reader = threading.Thread(
            target=self._reader_loop, name="esp32-serial-reader", daemon=True
        )
        self.reader.start()

    def send(self, command: RoutedCommand) -> None:
        if self.serial is None:
            raise TransportError("serial transport is closed")
        if self.reader_error is not None:
            raise TransportError(f"serial reader failed: {self.reader_error}")
        try:
            self.serial.write(encode_command(command))  # type: ignore[attr-defined]
            self.serial.flush()  # type: ignore[attr-defined]
        except Exception as exc:
            raise TransportError(f"serial write failed: {exc}") from exc

    def _reader_loop(self) -> None:
        assert self.serial is not None
        while not self.stop_event.is_set():
            try:
                waiting = int(getattr(self.serial, "in_waiting", 0))
                chunk: bytes = self.serial.read(waiting or 1)  # type: ignore[attr-defined]
                if not chunk:
                    continue
                for line in self.line_buffer.feed(chunk):
                    try:
                        self.acks.put(decode_ack(line, self.clock.now()))
                    except ProtocolError as exc:
                        self.diagnostic(str(exc))
            except Exception as exc:
                if not self.stop_event.is_set():
                    self.reader_error = exc
                return

    def poll(self) -> list[TransportAcknowledgement]:
        result: list[TransportAcknowledgement] = []
        while True:
            try:
                result.append(self.acks.get_nowait())
            except queue.Empty:
                break
        return result

    def close(self) -> None:
        self.stop_event.set()
        if self.serial is not None:
            try:
                self.serial.close()  # type: ignore[attr-defined]
            finally:
                self.serial = None
        if self.reader is not None:
            self.reader.join(timeout=1.0)
            self.reader = None
        time.sleep(0)

    def __enter__(self) -> SerialTransport:
        self.open()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
