# Rà soát loa không phát — 2026-11-20

Yêu cầu: kiểm tra code và dự đoán các nguyên nhân loa không kêu trên nhánh mới nhất.
Nhánh `khuong`, HEAD `06413b6`; phạm vi MAX98357A trên sensor-node.

## Đầu ra

- `docs/audits/VOICE_ALERT_NO_SOUND_REVIEW_2026-11-20.md`: phát hiện theo bằng
  chứng, ma trận giả thuyết từ firmware tới phần cứng và trình tự khoanh vùng.
- Nhật ký này; không sửa code sản phẩm, không flash/commit/push.

## Bằng chứng

- Build `python3.12 -m platformio run -e yolo_uno`: SUCCESS; firmware.bin 1.431.424 B.
- Size gate cap 1.200.000 B: FAIL (119,3%); chưa đồng nghĩa vượt app partition.
- Native `python3.12 -m platformio test -e native`: 19/19 PASS; không kiểm audio HW.
- 12/12 array PCM khớp WAV mono 16-bit 16 kHz, tổng 720.178 B; không silent.
- Harness tạm include module thật: write nhận 0/2048 B vẫn trả true; partial
  1024/2048 B vẫn true; mute và DANGER preempt chặn phát; mck bỏ trống thành GPIO0.
- Code DIN GPIO2 khác handoff GPIO14; chưa xác minh dây thật.
- Init I2S lỗi không retry/fallback; task creation không kiểm kết quả.
- Gain x8 clip 11,19–16,36% mẫu. DMA cuối clip không đủ giải thích im vì mỗi clip
  có 400 ms zero padding, dài hơn queue cấu hình 96 ms.
- Đối chiếu datasheet Analog Devices, pinouts Adafruit và driver ESP-IDF 4.4.7.

## Giới hạn và selfcheck

Chưa có board USB/boot log/dây thực tế, chưa xác định nguyên nhân duy nhất.
Không tuyên bố pass phần cứng từ build hoặc fake I2S. Không thay shared contract,
ngưỡng/pin/dependency source; PlatformIO có tải Unity cho test native. Không
stage binary/secret; các file mới dưới 400 dòng. Secret scan tracked files và
hai tài liệu mới đều đạt; `git diff --check` đạt. So SHA-256 xác nhận toàn bộ
23 file đã sửa/untracked/local có trước giữ nguyên; không có diff source firmware
hoặc prototype. Selfcheck hoàn tất trong phạm vi rà soát, không phải nghiệm thu loa.
