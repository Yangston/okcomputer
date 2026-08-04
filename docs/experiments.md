# Experiments

## Gesture data and confusion testing

Collect labelled rows with `expected`, `predicted`, and optional `lighting_condition`. Include neutral motion and incomplete hands, not only clean command poses. Preserve the original sequence and annotations. `evaluate-gestures` reports total and per-gesture accuracy, confusion counts, rejection/neutral rate, sample counts, and lighting slices.

## False activation

Run `uv run gesture-room run --transport mock` during normal room activity without deliberate gestures and do not press Space, so transmission stays disabled. Analyze its JSONL with `false-activation`; report false wakes, false actions, observed duration, and activations per ten minutes.

## Latency

Trial rows retain command and ACK timestamps. Reports include minimum, maximum, median, P95, and missing ACK count. Frame-to-command latency requires an input-event timestamp in collected trials; never substitute frame duration when it is absent.

## Final 60-trial matrix

Use 3 gestures × 2 targets × 2 lighting conditions × 5 repetitions. Randomize order, preserve every raw row, and annotate distance, angle, observed physical success, and failure code (`vision`, `gesture`, `select`, `fsm`, `transport`, `ir`, `target`, `config`, `cancelled`, `timeout`, or `none`). Report each cell’s sample count; do not report only an overall average.
