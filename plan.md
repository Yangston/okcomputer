Build the complete, production-quality Python host codebase for my **Sprint 1: Gesture-Controlled Room** robotics project.

Do not merely write a plan or create empty scaffolding. Create all source files, configuration files, tests, documentation, sample data, and runnable entry points. Run the test suite and basic smoke tests, fix failures, and leave the repository in a working state.

## 1. Project objective

The completed system should let me:

1. Hold an open palm to deliberately wake/arm the system.
2. Point toward one of several fixed devices visible in a webcam feed.
3. Hold the pointing direction long enough to select that device.
4. Perform an action gesture such as:

   * Fist: primary action or power toggle
   * Swipe right: increase, next, or volume up
   * Swipe left: decrease, previous, or volume down
5. Send exactly one named command to an ESP32 over USB serial.
6. Wait for and display an ESP32 acknowledgement.
7. Log the entire path from camera frame to command acknowledgement.

The laptop owns:

* Webcam capture
* MediaPipe hand tracking
* Gesture classification
* Pointing and device selection
* Interaction state machine
* Command routing
* USB serial communication
* Overlay UI
* Experiment logging and reports

The ESP32 owns:

* IR code storage
* IR carrier timing
* IR transmission
* Safe idle behavior
* Command acknowledgement

Do not generate IR waveforms from Python. Python sends named commands only.

## 2. Development environment

Target environment:

* Windows 11
* VS Code
* Python 3.12
* `uv` for environments, dependencies, and lockfiles
* OpenCV for camera input and overlay rendering
* MediaPipe for hand landmarks
* PySerial for ESP32 communication
* PyYAML for configuration
* pytest for tests
* Ruff for linting and formatting
* mypy or Pyright-compatible type annotations
* pandas and matplotlib only where useful for experiment reports

Use maintained package versions compatible with Python 3.12. Generate a lockfile.

Keep the runtime local. Do not require a cloud account, hosted API, database, browser frontend, or paid service.

## 3. Engineering priorities

Prioritize these qualities:

1. Reliable deliberate interaction over many gestures.
2. Safe idle behavior and easy cancellation.
3. Clear subsystem boundaries.
4. Hardware-independent development using mocks and replay.
5. Detailed structured logs.
6. Reproducible experiments.
7. Readable code suitable for a public portfolio repository.
8. Easy configuration without editing source code.

Avoid:

* A large GUI framework
* Premature machine-learning training pipelines
* Hardcoded serial ports
* Hardcoded room coordinates
* Hardcoded appliance commands
* Global mutable state
* Files containing unrelated responsibilities
* Catching exceptions without reporting them
* Sending repeated commands every frame
* Treating one successful demonstration as adequate testing
* Unnecessary abstractions that make a one-week sprint harder to understand

Use an OpenCV window for the main interface.

## 4. Repository structure

Create approximately this structure, adjusting only when there is a strong technical reason:

```text
gesture-controlled-room/
├── README.md
├── LICENSE
├── pyproject.toml
├── uv.lock
├── .gitignore
├── .python-version
├── configs/
│   ├── app.example.yaml
│   ├── targets.example.yaml
│   └── commands.example.yaml
├── src/
│   └── gesture_room/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── app.py
│       ├── config.py
│       ├── models.py
│       ├── errors.py
│       ├── clock.py
│       ├── camera/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── opencv_camera.py
│       │   ├── video_source.py
│       │   └── synthetic_source.py
│       ├── perception/
│       │   ├── __init__.py
│       │   ├── hand_tracker.py
│       │   ├── landmarks.py
│       │   ├── gesture_classifier.py
│       │   ├── swipe_detector.py
│       │   └── pointing.py
│       ├── interaction/
│       │   ├── __init__.py
│       │   ├── state_machine.py
│       │   ├── target_selector.py
│       │   ├── command_router.py
│       │   └── cooldown.py
│       ├── transport/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── serial_transport.py
│       │   ├── mock_transport.py
│       │   ├── protocol.py
│       │   └── port_discovery.py
│       ├── ui/
│       │   ├── __init__.py
│       │   ├── overlay.py
│       │   ├── colors.py
│       │   └── zone_calibrator.py
│       ├── logging/
│       │   ├── __init__.py
│       │   ├── event_logger.py
│       │   ├── trial_logger.py
│       │   └── schemas.py
│       ├── experiments/
│       │   ├── __init__.py
│       │   ├── replay.py
│       │   ├── gesture_evaluation.py
│       │   ├── false_activation_test.py
│       │   ├── latency_report.py
│       │   └── report_generator.py
│       └── utilities/
│           ├── __init__.py
│           ├── geometry.py
│           ├── rate.py
│           └── paths.py
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fixtures/
│   │   ├── landmark_sequences/
│   │   ├── protocol_messages/
│   │   └── sample_logs/
│   └── conftest.py
├── data/
│   ├── raw/
│   ├── processed/
│   ├── logs/
│   ├── screenshots/
│   └── reports/
├── scripts/
│   ├── serial_smoke_test.py
│   └── create_sample_configs.py
└── docs/
    ├── architecture.md
    ├── interaction_state_machine.md
    ├── serial_protocol.md
    ├── calibration.md
    ├── experiments.md
    ├── decisions.md
    ├── failure_modes.md
    └── esp32_integration.md
```

Use a proper `src` layout.

## 5. Required command-line interface

Expose a console command named:

```powershell
gesture-room
```

At minimum, implement:

```powershell
gesture-room run
gesture-room run --transport mock
gesture-room run --source video --video path/to/video.mp4
gesture-room demo --synthetic
gesture-room calibrate-zones
gesture-room list-ports
gesture-room serial-smoke-test
gesture-room replay path/to/session.jsonl
gesture-room evaluate-gestures path/to/labels.csv
gesture-room analyze path/to/session.jsonl
gesture-room create-config
```

Every command must support `--help`.

The most important hardware-independent command is:

```powershell
uv run gesture-room demo --synthetic
```

It must run without a webcam or ESP32 and demonstrate:

* Synthetic hand/gesture events
* Wake
* Target selection
* Action
* Mock command acknowledgement
* Cooldown
* Visible state changes
* Structured log output

Also support:

```powershell
uv run gesture-room run --transport mock
```

This should use a real webcam but a mocked ESP32.

## 6. Configuration system

Use YAML configuration validated at startup. Fail with a readable message that identifies the invalid field.

### `app.yaml`

Support configuration for:

* Camera index
* Requested width and height
* Requested FPS
* Horizontal camera mirroring
* Maximum hands
* Preferred hand, or either hand
* Minimum hand-detection confidence
* Minimum tracking confidence
* Gesture confidence thresholds
* Swipe history duration
* Swipe displacement and velocity thresholds
* Open-palm wake hold duration
* Target-selection dwell duration
* Target-loss grace period
* Hand-loss timeout
* Action timeout
* Cooldown duration
* Neutral-frame requirement
* Serial port
* Automatic serial-port discovery
* Baud rate
* ACK timeout
* Retry count, defaulting to zero or one
* Logging paths
* Log level
* Screenshot path
* Overlay options
* Selection mode
* Headless mode
* Mock acknowledgement delay
* Whether commands are enabled on startup

Support environment-variable overrides for serial port and log level.

### `targets.yaml`

Represent target polygons in normalized image coordinates so the configuration is resolution-independent.

Example:

```yaml
targets:
  lamp:
    display_name: Desk Lamp
    polygon:
      - [0.05, 0.20]
      - [0.30, 0.20]
      - [0.30, 0.80]
      - [0.05, 0.80]
    enabled: true

  fan:
    display_name: Fan
    polygon:
      - [0.68, 0.18]
      - [0.95, 0.18]
      - [0.95, 0.82]
      - [0.68, 0.82]
    enabled: true
```

### `commands.yaml`

Map gestures to target-specific named ESP32 commands.

Example:

```yaml
targets:
  lamp:
    fist: POWER_TOGGLE
    swipe_right: BRIGHTNESS_UP
    swipe_left: BRIGHTNESS_DOWN

  fan:
    fist: POWER_TOGGLE
    swipe_right: FAN_UP
    swipe_left: FAN_DOWN
```

Validate that every enabled target has at least one command.

## 7. Core domain models

Create typed domain models for at least:

* Frame metadata
* Hand landmarks
* Hand observation
* Gesture observation
* Pointing observation
* Target candidate
* Selected target
* Interaction event
* State transition
* Routed command
* Transport acknowledgement
* Trial record
* Failure classification
* Runtime status

Use enums for:

### Gestures

* `NEUTRAL`
* `OPEN_PALM`
* `FIST`
* `PINCH`
* `SWIPE_LEFT`
* `SWIPE_RIGHT`
* `UNKNOWN`

### Interaction states

Use names similar to:

* `DISABLED`
* `IDLE`
* `WAKE_HOLD`
* `ARMED`
* `POINTING`
* `TARGET_SELECTED`
* `WAITING_FOR_NEUTRAL`
* `ACTION`
* `WAITING_FOR_ACK`
* `COOLDOWN`
* `FAULT`

The exact names may be refined, but the state model must remain explicit and testable.

### Failure codes

* `VISION`
* `GESTURE`
* `SELECT`
* `FSM`
* `TRANSPORT`
* `IR`
* `TARGET`
* `CONFIG`
* `CANCELLED`
* `TIMEOUT`
* `NONE`

## 8. Camera abstraction

Create a common frame-source interface.

Implement:

1. OpenCV webcam source
2. Video-file source
3. Synthetic source

Requirements:

* Monotonic frame timestamps
* Sequential frame IDs
* Clean context-manager lifecycle
* Helpful camera-open errors
* Configurable mirroring
* Actual measured FPS, not only requested FPS
* No busy loop when frames fail
* Clean shutdown

The synthetic source should create simple frames and a scheduled stream of synthetic observations for the end-to-end demo.

## 9. Hand tracking

Create a MediaPipe adapter rather than spreading MediaPipe calls through the application.

Use the current maintained MediaPipe hand-landmark API compatible with Python 3.12. Isolate it behind a `HandTracker` interface so it can be replaced or mocked.

Return:

* 21 normalized landmarks
* Handedness
* Detection or tracking confidence where available
* Palm centre
* Approximate palm scale
* Source frame ID and timestamp

If confidence is unavailable from a particular API result, document and implement a reasonable proxy rather than inventing a fake precise probability.

Select one primary hand using a deterministic rule, such as:

1. Preferred handedness when configured
2. Highest reliable confidence
3. Largest visible palm area

Do not alternate unpredictably between hands.

## 10. Gesture classification

Implement a transparent rule-based classifier based on normalized landmark geometry.

Initial gestures:

* Open palm
* Fist
* Pinch
* Neutral
* Swipe left
* Swipe right

Requirements:

* Normalize geometric thresholds by palm size.
* Do not use fixed pixel distances for finger relationships.
* Separate static-pose classification from temporal swipe detection.
* Return a gesture, confidence-like score, and diagnostic values.
* Default to `NEUTRAL` or `UNKNOWN` when evidence is weak.
* Do not force every frame into a command gesture.
* Make thresholds configurable.
* Keep diagnostic data available for overlay and logs.

Static gesture heuristics should consider:

* Finger extension relative to joints
* Finger curl
* Thumb-index distance
* Palm orientation where useful
* Number of extended fingers
* Landmark visibility and hand scale

The confidence value may be a calibrated heuristic score rather than a learned probability. Clearly document this distinction.

## 11. Swipe detector

Implement temporal swipe detection using a short history of normalized palm-centre or wrist positions.

Requirements:

* Timestamped history
* Configurable time window
* Minimum horizontal displacement
* Minimum horizontal velocity
* Maximum tolerated vertical movement
* Direction classification
* Refractory period
* History reset after successful swipe
* History reset when the hand disappears
* Protection against a slow point movement being classified as a swipe

Expose diagnostics such as displacement, velocity, and history age.

## 12. Pointing and target selection

Compute a pointing ray using hand landmarks.

Use a sensible default such as:

* Origin near the index-finger MCP or wrist
* Direction from index MCP toward index fingertip

Make this implementation configurable and document the decision.

Extend the ray to the image boundary and evaluate it against configured target polygons.

Implement reusable geometry functions for:

* Segment intersection
* Ray-polygon intersection
* Point-in-polygon
* Distance from ray to polygon or target centre
* Normalized-to-pixel conversion
* Pixel-to-normalized conversion

Target-selection requirements:

* Score all enabled targets.
* Reject ambiguous overlaps.
* Track a candidate over time.
* Require a stable dwell before locking a target.
* Allow a short configurable target-loss grace period.
* Display candidate and selected targets differently.
* Never send an action merely because the ray crossed a polygon for one frame.

Support two modes:

1. `ray`: actual ray-polygon selection
2. `zone`: select based on the fingertip or pointing position entering one of several large zones

The zone mode is the documented fallback when ray selection is unstable.

## 13. Interaction state machine

The state machine is the most important part of the host software.

Implement it as a pure, deterministic component driven by timestamped events. Keep camera drawing, serial I/O, and file writing outside the core transition logic.

Required interaction:

```text
DISABLED
  -> IDLE when manually enabled

IDLE
  -> WAKE_HOLD when a valid open palm appears

WAKE_HOLD
  -> ARMED after the open palm remains valid for the configured duration
  -> IDLE if the pose is lost too early

ARMED / POINTING
  -> TARGET_SELECTED after one target remains stable for the dwell duration
  -> IDLE after a timeout or cancel

TARGET_SELECTED
  -> WAITING_FOR_NEUTRAL so the wake gesture cannot become an action

WAITING_FOR_NEUTRAL
  -> ACTION when a valid action gesture occurs after a neutral observation

ACTION
  -> WAITING_FOR_ACK after exactly one routed command is emitted

WAITING_FOR_ACK
  -> COOLDOWN after ACK success
  -> FAULT or COOLDOWN with a recorded failure after timeout/error

COOLDOWN
  -> IDLE only after the cooldown expires and neutral input is observed
```

Requirements:

* Exactly one command per completed action.
* No command output from low-confidence observations.
* No repeated command every frame.
* No action without deliberate wake and target selection.
* Keyboard cancellation from every active state.
* Software disable from every state.
* Hand-loss and stale-event handling.
* Clearly defined timeout behavior.
* State-transition reasons.
* Unit tests for every transition and rejection.
* Safe startup in `DISABLED` or `IDLE` with command transmission disabled until explicitly enabled.
* A fault must never continuously resend a command.

Use a monotonic clock internally so system clock adjustments do not break dwell times or cooldowns.

## 14. Command router

The router receives:

* Selected target
* Gesture
* Gesture confidence
* Command ID
* Current timestamp

It loads the configured target/gesture mapping and returns either:

* A valid named command
* A typed rejection explaining why no command should be sent

Router checks must include:

* Target exists and is enabled
* Gesture is mapped for that target
* Confidence exceeds threshold
* System is enabled
* No duplicate in-flight command
* Command name is valid
* No unmapped fallback that could send the wrong action

Use a monotonically increasing command ID for each application session.

## 15. USB serial protocol

Implement newline-delimited UTF-8 JSON.

The Python host should send messages like:

```json
{
  "type": "command",
  "protocol_version": 1,
  "id": 42,
  "target": "fan",
  "command": "FAN_UP",
  "gesture": "swipe_right",
  "confidence": 0.93,
  "host_timestamp": "2026-08-03T19:41:22.123Z"
}
```

Expected successful acknowledgement:

```json
{
  "type": "ack",
  "protocol_version": 1,
  "id": 42,
  "status": "ok",
  "ir_sent": true,
  "firmware_timestamp_ms": 182392,
  "duration_ms": 28
}
```

Expected error acknowledgement:

```json
{
  "type": "ack",
  "protocol_version": 1,
  "id": 42,
  "status": "error",
  "error": "unknown_command",
  "ir_sent": false
}
```

Requirements:

* Validate outgoing and incoming messages.
* Match ACKs to command IDs.
* Ignore or log unrelated debug lines without crashing.
* Handle partial lines.
* Handle invalid JSON.
* Handle device disconnect.
* Handle ACK timeout.
* Do not block the camera-processing loop waiting for serial input.
* Use a reader thread, asynchronous queue, or similarly simple reliable mechanism.
* Shut the thread down cleanly.
* Track command-send and ACK timestamps for latency.
* Make retry behavior explicit and configurable.
* Default to avoiding retries that could accidentally toggle a device twice.
* Provide a serial smoke-test CLI.
* Provide automatic serial-port discovery, but require an unambiguous match.
* Print available ports and their descriptions when discovery fails.

Do not implement Wi-Fi transport in this version. Design the transport interface so Wi-Fi could be added later without changing perception or state-machine code.

## 16. Mock transport

Implement a realistic mock ESP32 transport.

It should:

* Accept the same command model as the serial transport.
* Return an ACK after configurable latency.
* Support success, timeout, malformed response, disconnect, and command-rejection scenarios.
* Allow deterministic seeded failure injection.
* Be usable in unit tests, integration tests, webcam development, replay, and synthetic demo mode.
* Record all received commands.

The main application must behave identically above the transport layer whether serial or mock transport is selected.

## 17. OpenCV overlay

Display a clean debugging overlay showing:

* Live camera frame
* Hand landmarks
* Primary-hand indicator
* Pointing ray
* Target polygons
* Current target candidate
* Candidate dwell progress
* Locked target
* Current gesture
* Gesture diagnostic confidence
* Swipe displacement and velocity when relevant
* Current state
* Wake-hold progress
* Cooldown remaining
* FPS
* Frame timestamp
* Enabled or disabled status
* Last command
* Last ACK status
* Latest end-to-end latency
* Warning or fault message
* Current transport mode
* Recording status

Use a small centralized color palette. Avoid unreadable text backgrounds and overlapping labels.

Keyboard controls:

* `q`: quit
* `space`: enable or disable command transmission
* `esc`: cancel current interaction and return to safe idle
* `r`: reset recoverable fault/state
* `l`: toggle session logging
* `s`: save screenshot
* `h`: show or hide help
* `c`: launch or indicate zone calibration where practical

Display the controls in the overlay help panel.

## 18. Zone calibration tool

Implement an interactive calibration command:

```powershell
gesture-room calibrate-zones
```

It should:

* Open the configured camera.
* Show a mirrored or unmirrored frame according to configuration.
* Let the user define polygon vertices by clicking.
* Let the user undo the most recent point.
* Let the user finish a polygon.
* Ask for or accept target names from CLI options.
* Display previously defined polygons.
* Save normalized coordinates to a YAML file.
* Avoid corrupting an existing configuration if calibration is cancelled.
* Validate polygon size and minimum vertex count.
* Create a timestamped backup before overwriting a file.

Document the exact mouse and keyboard controls.

## 19. Logging

Create two complementary logs.

### Event log

Use JSONL for detailed machine-readable events.

Events should include:

* Session start and end
* Configuration summary with secrets or irrelevant machine paths removed
* Frame-processing warnings
* Hand acquisition and loss
* Gesture candidate changes
* Target candidate changes
* State transitions
* Command routing
* Command transmission
* ACK reception
* Timeouts
* Cancellation
* Disable/enable actions
* Recoverable errors
* Fatal errors

Every event should include:

* Schema version
* Session ID
* Host wall-clock timestamp
* Monotonic elapsed time
* Event type
* Frame ID where applicable
* State
* Structured payload

### Trial log

Create CSV or JSONL rows suitable for measurement.

Include at least:

```text
session_id
trial_id
timestamp
frame_id
target
target_score
gesture
gesture_confidence
state_before
state_after
command_id
command
transport
sent
ack_status
latency_ms
observed_success
failure_code
notes
camera_condition
lighting_condition
distance_m
angle_deg
```

Not every field will be known automatically. Permit manual annotation after a session without corrupting raw logs.

Every emitted command must create a trial record even when it fails.

Never report only averages. Preserve raw rows.

Use buffered writes with reliable flushing on shutdown.

## 20. Recording and replay

Implement session replay so bugs can be investigated without moving real hardware.

At minimum, support replaying:

* Logged gesture observations
* Pointing observations
* Target-selection events
* State-machine inputs
* Mock transport outcomes

A replay should be able to:

* Re-run the state machine deterministically.
* Compare newly produced transitions against recorded transitions.
* Run at real time, faster than real time, or step-by-step.
* Avoid transmitting real serial commands unless an explicit unsafe-sounding override is supplied. Default replay transport must be mock.
* Produce a replay summary showing mismatches.

Where practical, allow video-file input to drive the current vision pipeline while transport remains mocked.

## 21. Experiment utilities

Implement tools for the Sprint 1 acceptance tests.

### Gesture evaluation

Given a labelled CSV or JSON file, calculate:

* Overall gesture accuracy
* Per-gesture accuracy
* Confusion matrix
* Rejection or neutral rate
* Sample counts
* Accuracy by lighting condition when labels exist

Do not require seaborn.

### False-activation test

Provide a command or documented procedure that:

* Runs the system in an idle-observation mode.
* Records all gesture and state events.
* Prevents real command transmission by default.
* Reports false wake events and false action events.
* Calculates false activations per ten minutes.

### Latency report

Calculate:

* Frame-to-command latency where available
* Command-send-to-ACK latency
* End-to-end host latency
* Median
* 95th percentile
* Minimum and maximum
* Missing-ACK count

### General session report

Generate a Markdown report and machine-readable summary containing:

* Session duration
* Commands attempted
* Commands acknowledged
* Timeout count
* Success rate
* Counts by gesture
* Counts by target
* Counts by failure code
* Median and P95 latency
* State-transition counts
* False activations
* Duplicate-command attempts prevented
* Relevant warnings
* Data-quality limitations

Generate charts only when adequate data is available:

* Success rate by gesture
* Success rate by target
* Latency distribution
* Failure-code counts

Use honest labels and include sample counts.

## 22. Error handling and shutdown

The application must recover gracefully from expected problems:

* Webcam cannot open
* Webcam frame drops
* MediaPipe returns no hand
* Invalid configuration
* Serial port is missing
* Serial port disconnects
* Invalid serial line
* ACK timeout
* Log directory is unwritable
* Screenshot save failure
* Empty target configuration
* Unsupported command mapping

Requirements:

* Show a concise user-facing error.
* Write technical context to logs.
* Avoid giant raw tracebacks for expected CLI mistakes.
* Preserve tracebacks for unexpected developer errors.
* Release the webcam.
* Close the serial port.
* Stop reader threads.
* Flush logs.
* Destroy OpenCV windows.
* Never leave a background process running after exit.

Handle Ctrl+C cleanly.

## 23. Tests

Write meaningful tests, not token tests.

### Unit tests

Cover at least:

* Config loading and validation
* Normalized geometry conversions
* Point-in-polygon
* Ray-polygon intersection
* Target scoring
* Ambiguous target rejection
* Dwell-based target selection
* Open-palm classification fixtures
* Fist classification fixtures
* Pinch classification fixtures
* Neutral rejection fixtures
* Swipe-left detection
* Swipe-right detection
* Slow-motion rejection
* Vertical-motion rejection
* History reset
* Every state-machine happy-path transition
* Early wake cancellation
* Low-confidence rejection
* Hand-loss timeout
* Target-loss timeout
* Neutral-frame requirement
* Cancel from every active state
* Disable from every state
* Exactly-once command emission
* ACK success
* ACK timeout
* ACK ID mismatch
* Cooldown behavior
* Router mappings
* Unknown-target rejection
* Unmapped-gesture rejection
* Serial message validation
* Partial serial lines
* Invalid JSON lines
* Mock transport failures
* Event-log schema
* Trial-log schema
* Report calculations

### Integration tests

Cover at least:

1. Synthetic observations → wake → target select → fist → mock ACK → cooldown.
2. Synthetic swipe action flow.
3. Command timeout flow.
4. Cancellation before action.
5. Disable while waiting for ACK.
6. Replay of a recorded fixture.
7. Mock transport with injected failures.
8. Application startup using example configuration without real hardware.

Use a fake or injected monotonic clock so timing tests run instantly and deterministically. Do not use real multi-second sleeps in tests.

Create representative landmark-sequence fixtures as JSON rather than requiring a live camera during tests.

Aim for strong coverage of safety-critical state and routing logic.

## 24. Code quality

Use:

* Type annotations on public interfaces
* Docstrings where behavior is not obvious
* Small cohesive functions
* Dependency injection for clocks, frame sources, trackers, and transports
* Structured logging
* Enums instead of magic strings
* `pathlib`
* Context managers for resources
* Explicit exceptions
* Frozen dataclasses where suitable
* Clear protocol/interface definitions

Configure:

* Ruff linting
* Ruff formatting
* pytest
* Coverage reporting
* Static type checking

Add commands such as:

```powershell
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv run pytest --cov=gesture_room --cov-report=term-missing
```

Make these commands actually pass before completing the task.

## 25. Documentation

Write a polished README containing:

1. One-paragraph product explanation
2. System architecture diagram in Mermaid
3. Safety boundary
4. Feature list
5. Repository layout
6. Windows PowerShell setup
7. `uv` installation assumption
8. Environment creation
9. Running the synthetic demo
10. Running with webcam and mock transport
11. Finding the ESP32 serial port
12. Running with real serial transport
13. Calibrating room target zones
14. Editing gesture-to-command mappings
15. Keyboard controls
16. Log locations
17. Running tests
18. Generating reports
19. Troubleshooting
20. Current limitations
21. ESP32 protocol contract
22. Clear note that the Python app cannot verify whether the physical appliance actually responded unless the user annotates the result or a future sensor provides feedback

Create additional documents:

### `docs/architecture.md`

Explain boundaries between:

* Frame source
* Hand tracker
* Gesture classifier
* Pointing selector
* FSM
* Router
* Transport
* Logger
* UI

### `docs/interaction_state_machine.md`

Include a Mermaid state diagram and transition table.

### `docs/serial_protocol.md`

Document every field, message type, timeout rule, duplicate-command risk, and example.

### `docs/calibration.md`

Explain camera placement, zone setup, normalized coordinates, and why the camera must remain fixed after calibration.

### `docs/experiments.md`

Explain:

* Gesture dataset collection
* Confusion testing
* False-activation testing
* Latency testing
* 60-trial final matrix
* Raw-row preservation
* Failure-code classification

### `docs/decisions.md`

Record important design choices:

* USB serial before Wi-Fi
* Rule-based gestures before a trained model
* OpenCV overlay before a web dashboard
* Wake → point → select → neutral → action → cooldown
* Mock transport for hardware-independent development
* Named commands instead of Python-generated IR timing
* Normalized target polygons
* Monotonic timing
* No automatic retry for toggle-like commands by default

### `docs/failure_modes.md`

Create a practical troubleshooting table for:

* No hand detected
* Wrong gesture
* Wrong device selected
* Unstable pointing
* Repeated commands
* No serial connection
* Malformed ACK
* ACK timeout
* ESP32 reset
* IR sent but target does not respond
* Camera moved after calibration

### `docs/esp32_integration.md`

Describe exactly what the future ESP32 firmware must implement, but do not build the firmware in this task.

## 26. Example configurations and fixtures

Provide useful example configurations for:

* One lamp
* One fan
* Mock mode
* Real serial mode
* Ray-selection mode
* Zone-selection fallback mode

Provide sample logs demonstrating:

* Successful command
* ACK timeout
* User cancellation
* Wrong-target ambiguity
* Gesture rejection
* Mock transport failure

Provide enough synthetic landmark and observation fixtures for tests to be understandable.

## 27. Acceptance criteria

The task is complete only when all of the following are true:

1. `uv sync` succeeds on Python 3.12.
2. Linting passes.
3. Formatting checks pass.
4. Type checks pass, or any narrow exclusions are justified in configuration.
5. Tests pass.
6. The synthetic demo runs without a camera or ESP32.
7. Webcam plus mock transport mode is implemented.
8. Real USB-serial transport is implemented.
9. Zone calibration is implemented.
10. State transitions are visible in the overlay.
11. Exactly one command is emitted per deliberate action.
12. Disable and cancel behavior are tested.
13. Logs are generated in structured formats.
14. A replay path works.
15. Reports can be generated from included sample logs.
16. The README contains copy-pasteable Windows PowerShell commands.
17. No code contains real appliance-specific IR timings.
18. No Python code attempts to drive an IR LED directly.
19. The code starts safely without silently transmitting commands.
20. The codebase is understandable enough for an engineering student to modify during a seven-day sprint.

## 28. Implementation order

Implement in this order:

1. Repository and development configuration
2. Domain models and configuration
3. Clock abstraction
4. Geometry and target selection
5. Gesture and swipe logic
6. Pure state machine
7. Command router
8. Transport protocol
9. Mock transport
10. Structured logging
11. Synthetic end-to-end integration
12. Tests for all existing logic
13. MediaPipe adapter
14. Webcam and video frame sources
15. OpenCV overlay
16. Serial transport
17. Calibration tool
18. Replay
19. Experiment analysis
20. Documentation and final validation

Do not begin by polishing the UI. First prove the full synthetic path:

```text
synthetic hand
→ wake
→ point
→ target dwell
→ neutral
→ action
→ routed command
→ mock ACK
→ trial log
→ cooldown
```

Then connect the real webcam. Add real serial transport only after the mock path is reliable.

## 29. Final Codex response

After creating and validating the codebase, provide:

1. A concise description of what was built.
2. The final repository tree.
3. Exact setup and run commands.
4. Test, lint, and type-check results.
5. The first command I should run.
6. Any hardware-dependent behavior that could not be physically verified.
7. Important assumptions.
8. The next three concrete integration steps once my ESP32 is connected.

Do not stop after proposing architecture. Create the working codebase now. Make reasonable assumptions instead of waiting for clarification, and document those assumptions.
