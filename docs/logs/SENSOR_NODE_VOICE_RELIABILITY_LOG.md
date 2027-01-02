# MAX98357A — sửa độ tin cậy ở mức code

Ngày: 2026-11-20. Nhánh: `khuong`, nền `06413b6`.
Yêu cầu: làm trên code trước, chưa thử thực tế. Không flash/đo/nghe trên phần cứng.
Roadmap: `docs/roadmaps/voice-reliability.roadmap.json` và `.state.md`.
Audit trước sửa: `docs/audits/VOICE_ALERT_NO_SOUND_REVIEW_2026-11-20.md`
là ảnh chụp code nền, không phải kết luận trạng thái sau bản sửa này.

## Thay đổi

| File | Hành vi mới |
|---|---|
| `firmware/sensor-node/src/voice_alert.cpp` | I2S write chờ tối đa 100 ms/lần, budget 250 ms/chunk; xử lý partial write đúng offset; lỗi/0 byte/count bất thường không báo thành công |
| `firmware/sensor-node/include/voice_alert.h` | Thêm `bool voiceAlertStart(TaskHandle_t *handle)`; trả handle của voice hoặc còi thực sự được tạo |
| `firmware/sensor-node/src/main.cpp` | Dùng starter có kiểm tra; thiếu task local báo fatal; lỗi tạo task cloud chỉ báo suy giảm cloud |
| `firmware/sensor-node/src/shared_state.cpp` | Fail-fast khi không tạo được mutex; Mute dùng atomic bool lock-free, không chặn callback mạng hoặc task âm thanh |
| `tools/voice/test_voice_alert_runtime.py` | 23 ca chạy module voice thật với fake Arduino/I2S/RTOS |
| `tools/voice/test_shared_state_init.py` | 6 ca chạy module shared-state thật với fake mutex |
| `.github/workflows/ci.yml` | Chạy test voice trong CI; sửa cap dung lượng sensor-node |
| `.github/workflows/release.yml` | Cùng cap sensor-node, vẫn giữ size gate |
| `docs/handoff/ANTIGRAVITY_VOICE_ALERT_HANDOFF.md` | Tách đề xuất lịch sử khỏi triển khai hiện tại; DIN theo shared header là GPIO2 |

- MCLK đặt rõ `I2S_PIN_NO_CHANGE`; không vô tình đưa MCLK ra GPIO0.
- Driver có cleanup, retry init tối đa 3 lần với khoảng nghỉ 250 ms; lỗi dai dẳng
  chuyển sang `buzzerTask` trên chính task hiện tại. Nếu không cấp phát được task
  voice thì thử tạo task còi; cả hai thất bại được báo rõ, không im lặng bỏ qua.
- Startup clip giữ Mute; kết quả phân biệt COMPLETE/STOPPED/FAULT. Log DMA_QUEUED
  chỉ nói driver đã nhận dữ liệu, không nói loa đã phát hay MAX98357A đã được phát hiện.
- Bỏ nhân mẫu x8 gây clipping; giữ biên độ PCM gốc và nhân bản cùng mẫu sang L/R.
  Âm lượng nghe thực tế chưa được cân chỉnh; có thể nhỏ hơn bản x8 trước đây.
- Không đổi GPIO12/13/2, thresholds, payload, thứ tự cảm biến, task priority/core/stack
  hoặc WAV/PCM nhúng. Prototype desktop giữ nguyên.

## Kiểm chứng độc lập bởi agent chính

| Phép kiểm tra | Kết quả |
|---|---|
| `python3.12 -m pytest tools/guard/test_guard.py tools/voice -q` | 59/59 PASS, 3,35 s (30 guard + 23 voice + 6 shared state) |
| PlatformIO native sensor-node | 19/19 PASS, 1,38 s |
| Build `yolo_uno` | SUCCESS; binary 1.439.280 B; RAM 44.624 B |
| Build `yolo_uno_coreiot`, dummy credentials trong bản sao tách biệt | SUCCESS; binary 1.461.696 B; RAM 46.016 B |
| Build `yolo_uno` với `USE_VOICE_ALERT=0`, bản sao tách biệt | SUCCESS; binary 702.064 B |
| Decode partitions.bin của build | app0/app1 mỗi partition 0x330000 = 3.342.336 B |
| `check_size.py` với cap 3.000.000 B cho default/CoreIoT | 2/2 PASS |
| YAML parse + assert cap/pytest invocation của CI/release | PASS; screen cap vẫn 3.700.000 B |
| `python3 tools/guard/arch_guard.py` | ARCH-GUARD OK |
| `python3 tools/guard/check_rulechain_thresholds.py` | CHECK-RULECHAIN OK |
| Schema roadmap và dependency ordering | PASS |

Build xác minh bằng PlatformIO Core **6.1.19 đúng bản CI**, Arduino **2.0.17**,
ESP-IDF **4.4.7**, `espressif32@7.0.1`. Không thay global Python/PlatformIO.
Máy hiện có thể gọi bản pin bằng:

```bash
PYTHONPATH=/home/binhnguyen/.venv-platformio/lib/python3.12/site-packages /usr/bin/python3.12 -m platformio --version
```

Lệnh build/test chạy trong `firmware/sensor-node`:

```bash
python3.12 -m platformio run -e yolo_uno
python3.12 -m platformio test -e native
```

Để dùng đúng Core 6.1.19 cho hai lệnh trên, thêm PYTHONPATH như lệnh version.
Hai build CoreIoT/voice-off đã thực hiện ở `/tmp/umt-voice-hardening-755idr79/isolated/`
với source được so byte với workspace. Không dùng keys thật; không sinh/ghi đè
credentials header trong workspace. Source và binary mặc định được kiểm tại
checkout gốc mà người dùng đang mở.

## Giới hạn và selfcheck

- Bài test chèn lỗi chứng minh xử lý error/partial/timeout/Mute/preemption,
  cleanup/retry/fallback/task allocation; không chứng minh tín hiệu I2S, loa thật,
  độ rõ hoặc độ trễ âm thanh trên thiết bị.
- Giữ cách zero DMA cuối clip: 12 asset hiện có 400 ms zero padding, lớn hơn
  queue cấu hình 96 ms. Nếu thay asset bỏ padding thì cần xác minh/drain đuôi âm;
  đây là giả định hiện hữu, không kết luận đã kiểm được phát trọn câu trên loa.
- Cap 3 MB dựa trên app partition 3.342.336 B, chừa 342.336 B; không dựa trên
  dung lượng flash tổng và không tắt gate. Chưa chạy workflow trên GitHub.
- R7: `main.cpp` đã 528 dòng trước sửa và vẫn 528 dòng. Giữ chỉnh sửa startup
  đúng phạm vi thay vì refactor thuật toán sensor/network để xử lý nợ có trước.
  Các file code/test mới và file firmware khác của tác vụ đều dưới 400 dòng;
  `voice_clips_gen.cpp` lớn từ trước và không bị sửa.
- So manifest SHA-256: bảo toàn nguyên byte cả 25 file đã sửa/untracked/local có
  trước. Pins/protocol/platformio.ini/PCM và 12 WAV khớp HEAD; index vẫn trống,
  không stage/commit/push.
- Secret scan toàn tracked tree và riêng đủ 12 file mới/sửa của tác vụ đều PASS;
  `git diff --check`, YAML và schema roadmap PASS. Selfcheck kết thúc với nợ R7
  có trước đã ghi rõ, không mở rộng refactor. Không coi test/build là nghiệm thu loa.
