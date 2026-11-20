# MAX98357A voice reliability — Orchestration State

Roadmap: docs/roadmaps/voice-reliability.roadmap.json
Updated: 2026-11-20
Scope: firmware code + host tests/builds only; user explicitly defers hardware.
Baseline: khuong / 06413b6; prior audit remains a historical snapshot.

| Step | Title | Status | Verified by | Notes |
|---|---|---|---|---|
| 1 | I2S error handling, bounded recovery, regression tests | DONE | Parent: pytest voice runtime 23/23; worker: firmware build SUCCESS | Actual module with fake I2S/RTOS; no hardware claim |
| 2 | Checked startup + mutex failure handling | DONE | Parent: tools/voice pytest29/29; worker: firmware build SUCCESS | Lock-free atomic mute; fail-fast missing mutex/local task; cloud failure only degrades cloud |
| 3 | CI/release cap + host tests + wiring doc | DONE | Parent: pytest59/59, YAML/cap assertions, CI-pinned3 builds + size checker | Default1,439,280B; CoreIoT1,461,696B; voice-off702,064B |

## Contracts established

- bool voiceAlertStart(TaskHandle_t *handle), handle identifies voice or fallback buzzer task, nullptr on total allocation failure.
- I2S writes: max wait100ms/call, chunk budget250ms, no zero-progress success; retry init3 times, then legacy buzzer in same task.
- PCM stays unity gain, same L/R samples; COMPLETE means data queued, not speaker verified.
- Mute get/set uses lock-free std::atomic<bool>, independent from distance/health mutex; shared-state API unchanged.
- Startup checks voice/buzzer/sensor/network allocations; failure to create secondary CoreIoT task is explicitly logged without disabling local alarms.
- Physical BCLK/LRC/DIN remain GPIO12/13/2; no protocol/threshold/task-priority changes.

## Deviations and evidence limits

- Separate corrective roadmap because voice-alert.state.md describes an older,
  unimplemented design; do not rewrite its milestones as current acceptance.
- main.cpp already exceeds 400 lines (528). Keep startup edits small and avoid
  growing that file; existing R7 debt is not hardware failure evidence.
- Hardware, audibility and actual I2S signals remain unverified by agreement.
- Final parent validation: native19/19 and Python59/59; default/CoreIoT(dummy isolated)/voice-off builds using PlatformIO6.1.19.
- Implementation log: docs/logs/SENSOR_NODE_VOICE_RELIABILITY_LOG.md.
