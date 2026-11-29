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

## Follow-up pin correction — 2026-11-28

- Theo yêu cầu sửa code và flash của người dùng, cấu hình hiện hành đổi riêng
  LRC từ GPIO13 sang GPIO1/A0; BCLK GPIO12/A5 và DIN GPIO2/A1 giữ nguyên.
- Contract GPIO12/13/2 ở phần trên mô tả mốc reliability 2026-11-20.
  Không thay thuật toán, PCM, payload hoặc các mốc nghiệm thu của pha đó.
- Native19/19, guard/voice59/59, C/C++ pin collision checks và hai build sensor
  PASS; đã nạp bản default, giữ bootloader sau nạp. Chưa xác nhận loa nghe được.
- Chi tiết: `docs/logs/SENSOR_NODE_VOICE_PINMAP_20261128_LOG.md`.
- Hậu kiểm USB sau đó: boot 555 xác nhận firmware thực chạy BCLK12/LRC1/DIN2,
  clip 0/6 DMA_QUEUED; người dùng vẫn không nghe tiếng. Nghiệm thu âm thanh
  chưa đạt, không suy module nhận được xung hoặc hết lỗi nguồn từ log này.

## Follow-up infrastructure audit — 2026-11-29

- Sensor được nhận bằng USB serial EC:DA:3B:51:77:94; capture 20 giây boot 568
  xác nhận BCLK12/LRC1/DIN2, 7 DMA_QUEUED, không thấy fault trong cửa sổ đó.
- Voice host tests 29/29; 12 PCM khớp WAV và có tín hiệu. Chưa đo GPIO, đầu vào
  MAX hoặc đầu ra SPK; không suy DMA thành nghiệm thu âm thanh.
- Đọc flash_id cho kết quả flash vật lý 16 MB, khác metadata 8 MB/variant M5.
  Chưa có bằng chứng đây là nguyên nhân mất tiếng; giữ cấu hình trong phiên audit.
- Không flash/sửa firmware; truy vấn metadata có reset board. Chưa nghiệm thu
  âm thanh; fallback hiện chỉ phát hiện lỗi driver, không phát hiện MAX im lặng.
- Bằng chứng/giới hạn và phép kiểm tiếp theo:
  `docs/logs/SENSOR_NODE_AUDIO_INFRA_AUDIT_20261129_LOG.md`.
