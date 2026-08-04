# ESP32 integration contract

Firmware is outside this task. It must:

1. Start with the IR output inactive and remain safe while USB is disconnected.
2. Read newline-delimited UTF-8 JSON without blocking its safety loop.
3. Accept protocol version 1 command messages, validate every required field, and reject unknown versions or commands.
4. Map `(target, command)` names to firmware-owned IR data. Python must never receive or construct carrier waveforms.
5. Transmit at most once per accepted command ID. A small recent-ID deduplication cache is recommended.
6. Return one matching ACK with `status`, `ir_sent`, and, when available, firmware timestamp/duration.
7. Return `status="error"`, `ir_sent=false`, and a stable error such as `invalid_json`, `unknown_command`, `busy`, or `ir_failure` for rejection.
8. Permit a harmless `PING` command for `gesture-room serial-smoke-test`; its ACK should have `ir_sent=false` or document an alternative test command.
9. Keep debug output on separate lines; the host ignores non-ACK lines but records diagnostics.

Bench-test with the IR LED disconnected first. Then run `list-ports`, set `GESTURE_ROOM_SERIAL_PORT`, run `serial-smoke-test`, and only then enable a mapped appliance command.
