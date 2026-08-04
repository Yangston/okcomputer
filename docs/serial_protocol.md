# USB serial protocol

The link is 115200 baud by default and carries newline-delimited UTF-8 JSON. Protocol version is `1`. One line is one message; partial reads are buffered. Non-JSON debug lines and unrelated ACK IDs are logged and ignored.

Command fields: `type="command"`, `protocol_version`, positive session-local `id`, configured `target`, uppercase named `command`, source `gesture`, heuristic `confidence` from 0–1, and UTC `host_timestamp`.

```json
{"type":"command","protocol_version":1,"id":42,"target":"fan","command":"FAN_UP","gesture":"swipe_right","confidence":0.93,"host_timestamp":"2026-08-03T19:41:22.123Z"}
```

ACK fields: `type="ack"`, `protocol_version`, matching `id`, `status` (`ok` or `error`), and boolean `ir_sent`. Successful firmware may add `firmware_timestamp_ms` and `duration_ms`; errors should add a stable `error` code.

```json
{"type":"ack","protocol_version":1,"id":42,"status":"ok","ir_sent":true,"firmware_timestamp_ms":182392,"duration_ms":28}
```

The host waits for `serial.ack_timeout_seconds`. It does not block the camera loop: a reader thread parses lines into a queue. Disconnects become transport failures, and shutdown signals and joins the reader. Retries default to zero; retrying a toggle after the first ACK was lost risks a double toggle. If retries are enabled for an idempotent firmware command, the command ID must remain stable and firmware should deduplicate it.
