# Design decisions

- **USB serial before Wi-Fi:** fewer moving parts and observable ACK timing during Sprint 1.
- **Rule-based gestures before training:** diagnostics are transparent and no collection/training pipeline is needed yet.
- **OpenCV before a web dashboard:** the image, landmarks, and controls stay in one local process.
- **Wake → point → select → neutral → action → cooldown:** deliberate separation minimizes accidental and repeated commands.
- **Mock transport:** the full host can be built, replayed, and tested without an ESP32.
- **Named commands:** firmware alone owns appliance IR codes and carrier timing.
- **Normalized polygons:** calibration is independent of requested capture resolution.
- **Monotonic timing:** system clock corrections cannot invalidate dwell, timeout, or cooldown.
- **No automatic toggle retry:** an ACK loss must not silently create a second physical toggle.
