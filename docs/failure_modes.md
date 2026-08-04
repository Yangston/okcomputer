# Failure modes

| Symptom | Likely cause | Safe response |
|---|---|---|
| No hand detected | Lighting, occlusion, camera privacy | Improve light, show full hand, verify camera |
| Wrong gesture | Pose geometry or low palm scale | Inspect diagnostics; adjust YAML thresholds conservatively |
| Wrong device selected | Polygon overlap or camera shift | Disable commands, recalibrate, increase separation |
| Unstable pointing | Short index ray or depth angle | Use larger polygons or zone mode |
| Repeated commands | Neutral/cooldown bypass | Disable immediately; run FSM exactly-once tests |
| No serial connection | Wrong COM port or cable | `list-ports`, check data cable and baud |
| Malformed ACK | Firmware debug text/schema mismatch | Compare with protocol v1; line is ignored |
| ACK timeout | Firmware hang, disconnect, lost line | Cool down without retry; inspect both ends |
| ESP32 reset | Power/cable issue | Keep host disabled until firmware ready |
| IR sent but no response | Wrong code, aim, carrier, appliance state | Annotate `observed_success=false`; debug firmware/IR hardware |
| Camera moved | Calibration invalid | Restore placement or recalibrate all polygons |
