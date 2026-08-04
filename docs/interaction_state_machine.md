# Interaction state machine

```mermaid
stateDiagram-v2
  [*] --> DISABLED
  DISABLED --> IDLE: manual enable
  IDLE --> WAKE_HOLD: confident open palm
  WAKE_HOLD --> ARMED: hold complete
  WAKE_HOLD --> IDLE: pose lost
  ARMED --> POINTING: seek target
  POINTING --> TARGET_SELECTED: stable dwell
  TARGET_SELECTED --> WAITING_FOR_NEUTRAL
  WAITING_FOR_NEUTRAL --> ACTION: neutral frames then action
  ACTION --> WAITING_FOR_ACK: exactly one command
  WAITING_FOR_ACK --> COOLDOWN: ACK / timeout / error
  COOLDOWN --> IDLE: duration + neutral
```

| From | Guard | To | Safety reason |
|---|---|---|---|
| Any active state | cancel | IDLE | Drop selection and pending intent |
| Any state | disable | DISABLED | Stop command eligibility immediately |
| WAKE_HOLD | open palm lost early | IDLE | Reject accidental wake |
| ARMED/POINTING | timeout or hand loss | IDLE | No stale interaction |
| WAITING_FOR_NEUTRAL | required neutral frames | same | Separate wake/point pose from action |
| ACTION | first processing tick | WAITING_FOR_ACK | Emit once and latch |
| WAITING_FOR_ACK | error/timeout | COOLDOWN | Never resend continuously |
| COOLDOWN | time elapsed and neutral | IDLE | Avoid held-gesture repetition |

All durations use a monotonic clock. Wall time is used only for human-readable log timestamps.
