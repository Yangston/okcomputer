# Architecture

The runtime is a pipeline with explicit boundaries and dependency injection.

- A **frame source** owns capture lifecycle and produces sequential IDs with monotonic timestamps. Webcam, video, and synthetic implementations share the interface.
- The **hand tracker** is the only MediaPipe-aware component. It returns 21 normalized landmarks and chooses a primary hand deterministically by preferred handedness, available handedness score, then palm scale.
- The **gesture classifier** interprets static normalized geometry. The **swipe detector** separately interprets timestamped palm motion, preventing slow pointing from becoming a swipe.
- **Pointing** creates an index-MCP-to-tip ray. The **target selector** scores enabled polygons, rejects ambiguity, and requires dwell; zone mode instead tests the fingertip.
- The pure **FSM** accepts timestamped domain events and emits transitions or at most one action request. It does no camera, drawing, serial, or file I/O.
- The **router** applies target/gesture mappings, confidence, enabled, command-name, and in-flight checks.
- A **transport** sends the same `RoutedCommand` through either mock or USB serial and returns typed ACKs without blocking the frame loop.
- **Loggers** record schema-versioned events and raw trials. The **UI** renders current runtime status without owning decisions.

This keeps hardware-independent tests fast and allows another tracker or future Wi-Fi transport without changing state logic.
