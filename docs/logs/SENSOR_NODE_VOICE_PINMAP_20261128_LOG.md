# Đồng bộ chân âm thanh Yolo UNO và flash — 2026-11-28

## Mục tiêu và thay đổi

Người dùng yêu cầu sửa code rồi flash để khớp bảng dây đã hướng dẫn:
A0 -> LRC, A1 -> DIN, A5 -> BCLK của MAX98357A.
Nhánh `khuong`, nền `4ba9747`; bảo toàn các thay đổi local có trước.

- `firmware/shared/thresholds.h`: LRC GPIO13 -> GPIO1; giữ BCLK GPIO12,
  DIN GPIO2. Sửa chú thích tên chân Yolo UNO: A0/A1/A5, không phải Dn.
  Thêm static assert ba chân khác nhau và không trùng BUZZER_PIN.
- `tools/voice/test_voice_alert_runtime.py`: kỳ vọng chân WS đổi 13 -> 1.
- Handoff và log hướng dẫn dây thêm đính chính hiện tại; giữ phần lịch sử.
- Ledger voice-reliability thêm hậu kiểm pin, không đổi mốc nghiệm thu cũ.
- Giữ nguyên PCM/12 clip, ngưỡng, payload, slot cảm biến, task và priority.
  Không commit/push; không nạp board màn hình hoặc bản CoreIoT.

## Bảng dây hiện hành

| Yolo UNO | GPIO | MAX98357A |
|---|---:|---|
| A5/SCL | 12 | BCLK |
| A0 | 1 | LRC/WS |
| A1 | 2 | DIN |

Nguồn tham chiếu nhãn chân:
https://ohstem.vn/wp-content/uploads/2023/12/pinout-mach-yolo-uno.png

## Đánh giá hai board

- GPIO1 không trùng SENSOR_PINS (3,4,5,6,7,8,9,10,17,18,21,38),
  BUZZER_PIN=11 hoặc chân USB 19/20 của sensor-node.
- Chỉ sensor-node tham chiếu VOICE_I2S_* trong driver âm thanh.
  Screen không dùng các macro này. GPIO1 của RGB trên board màn hình
  là chân thuộc board khác; không đổi cấu hình RGB của màn hình.
- Shared header được compile và chạy kiểm tra xung đột bằng C11/C++17.
  Không build lại toàn bộ firmware màn hình; chưa nghiệm thu ESP-NOW end-to-end.

## Kiểm tra phần mềm

Từ gốc repo:

```bash
python3.12 tools/guard/gen_credentials.py --check
python3.12 tools/guard/gen_credentials.py --out firmware/sensor-node/include/credentials.h
python3.12 tools/guard/scan_secrets.py
python3.12 tools/guard/arch_guard.py
python3.12 tools/guard/check_rulechain_thresholds.py
python3.12 -m pytest tools/guard/test_guard.py tools/voice -q
```

- Validator/secret scan/arch guard/rule-chain: PASS.
- Credentials header sinh từ keys local có sẵn, gitignored; không in nội dung,
  không ghi đè keys; chỉ dùng để build env CoreIoT, không kết nối cloud.
- Lần test đầu: 11 fail/48 pass vì harness khóa WS=13. Sau cập nhật kỳ vọng
  đúng mapping mới: 59/59 PASS, gồm các lỗi write/timeout/Mute/fallback.
- C11/C++17 pin-check tại `/tmp/umt-voice-pincheck-20261128.c`: PASS cả hai,
  kiểm tra cả ba chân I2S không trùng từng Trig/Echo hoặc buzzer.
- Từ firmware/sensor-node: `python3.12 -m platformio test -e native`: 19/19 PASS.
- `python3.12 -m platformio run -e yolo_uno -e yolo_uno_coreiot`: 2 SUCCESS;
  binary default 1.439.280 B, CoreIoT 1.461.696 B, đều dưới cap 3.000.000 B.
- Sau native test, artifact CoreIoT bị dọn; size check một lần báo MISSING.
  Đã chạy lại hai env và size gate để khôi phục artifact kiểm chứng.
- Toolchain local Core 6.2.0 (khác CI 6.1.19), espressif32@7.0.1,
  Arduino 2.0.17; không đổi dependency pin.

## Flash

- Dò và kiểm ngay trước nạp: `/dev/ttyACM1`, VID:PID 303A:1001,
  serial EC:DA:3B:51:77:94. Màn hình ở `/dev/ttyACM0`, không nạp.
- Config `/tmp/umt-reflash-no-reset-20261128.ini` là bản sao platformio.ini,
  chỉ thêm `board_upload.after_reset = no_reset`.
- Lệnh:

```bash
python3.12 -m platformio run --project-dir /home/binhnguyen/Study/project/UMT-TBS-official/firmware/sensor-node --project-conf /tmp/umt-reflash-no-reset-20261128.ini -e yolo_uno -t upload --upload-port /dev/ttyACM1
```

- SUCCESS, 20,77 s. Esptool nhận ESP32-S3 rev v0.2, MAC ec:da:3b:51:77:94;
  app và image phụ có `Hash of data verified`; `Staying in bootloader.`
- SHA-256 app:
  `a8634461d62c953aa363ec6ffefe9cb2ece7db472800008c9ad7a2215212c173`.
- Không tự reset/đọc serial sau nạp; người dùng cần nhấn RST để chạy.

## Giới hạn và selfcheck

- Đã sửa source, kiểm tra, build và flash; chưa xác nhận nghe được âm thanh.
- Bootloader không cách ly nguồn 5 V; sự cố VIN nóng chảy vẫn cần kiểm tra
  điện thực tế. Đổi GPIO không chứng minh đã hết chập/quá nhiệt.
- Không thay trạng thái nghiệm thu phần cứng/PROGRESS; build và test host
  không chứng minh tín hiệu I2S, chất lượng âm hoặc cloud/thực địa.
- Header 176 dòng, test Python 292 dòng. Nợ main.cpp/PCM sinh có trước
  không bị sửa. Shared contract/threshold/SENSOR_COUNT và dependencies giữ quy ước.
- Review diff, scan file mới/sửa, git diff --check; không stage secret/binary.

## Theo dõi sau khi người dùng báo loa vẫn im

- Người dùng xác nhận chưa nghe tiếng sau bản sửa; chưa đạt nghiệm thu âm thanh.
- Dò lại đúng sensor serial EC:DA:3B:51:77:94 tại `/dev/ttyACM1`.
- Đọc 15 s bằng `/tmp/umt-passive-serial-20261128.py`; script không gửi
  chuỗi reset riêng, nhưng mở USB serial có thể tác động đường modem.
- Đã thấy USB_UART_CHIP_RESET, boot counter 555, sau đó log thực:
  `BCLK=12 LRC=1 DIN=2 MCLK=disabled PCM=16000Hz/16bit`.
- Clip 0 và nhiều clip 6 đều DMA_QUEUED, nearest khoảng 22,9 cm, slot 0;
  không thấy FAULT/STOPPED/failed trong capture đã lọc 259 dòng.
- Capture `/tmp/umt-passive-serial-20261128.log` được ghi đè bằng lượt mới.
- Board đã chạy bản mapping mới; chưa đo tín hiệu tại chân ampli, điện áp
  nguồn hoặc SD và chưa có ảnh bộ dây thực tế. Không kết luận module hỏng
  chỉ từ log; cần kiểm dây/nguồn/module sau sự cố VIN nóng chảy.
- Đã hỏi người dùng có còn dùng module ở lần nóng chảy và cần ảnh dây thực tế
  khi ngắt nguồn để tiếp tục chẩn đoán. Không sửa/nạp thêm code trong lượt này.

## Kiểm tra các kết nối truy cập được từ máy tính

- Người dùng đã có đồng hồ và báo đã thay dây đúng; yêu cầu kiểm tra phần
  có thể kiểm từ máy, tự xử lý đoạn loa-module. Không tự coi thay dây là số đo.
- Dò USB đúng sensor tại ACM1 và thu lại 15 s: boot 556, BCLK12/LRC1/DIN2,
  clip 0 và nhiều clip 6 DMA_QUEUED; không thấy FAULT/STOPPED/failed/FATAL
  trong cửa sổ capture đã lọc. Không nạp/sửa firmware ở lượt này.
- Parse lại source PCM: đủ 12 clip, tất cả có mẫu khác 0; L/R cùng mẫu.
- Kiểm tra được từ máy: USB/board, cấu hình driver, luồng chọn clip và
  driver nhận dữ liệu. Chưa đo clock/data tại pad ESP32 hoặc tại MAX98357A;
  module không có kênh ACK trong đường I2S ba dây hiện tại.
- Cần người dùng đo VIN-GND và SD-GND ở ngay module (đang nối SD-VIN),
  sau đó continuity A0-LRC, A1-DIN, A5-BCLK, GND-GND khi ngắt nguồn
  nếu cần. Không kết luận phần chưa kiểm chỉ còn loa-module.
- Tham chiếu SD và timing I2S: Analog Devices MAX98357A/B datasheet,
  https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf

## Số đo người dùng và lần sensor-node không còn hiện USB

- Người dùng báo VIN-GND và SD-GND đều 5,01 V; bốn đường nối đều bíp
  khi kiểm tra thông mạch. Đồng hồ DT-9205A; chưa có ảnh đồng hồ hoặc dạng sóng.
- Sau hướng dẫn kiểm tra điện áp DC trung bình, người dùng báo LRC-GND và
  BCLK-GND đều 0,05 V. Đây là số đo người dùng, chưa xác nhận board đang phát
  tại thời điểm đo; DC không thay cho đo tần số/dạng sóng I2S.
- Dò lại USB ngoài sandbox: chỉ còn screen VID:PID 1A86:55D3, serial
  58FA085916 tại ACM0; không có sensor serial EC:DA:3B:51:77:94.
- Không mở serial hoặc reset/nạp vì không nhận diện được sensor USB.
  Việc không thấy USB chưa chứng minh sensor mất nguồn hoặc hỏng: có thể
  đã rút cáp, dùng nguồn riêng, cáp/USB hoặc trạng thái thiết bị thay đổi.
- Đã hỏi cách cấp nguồn tại thời điểm đo; bước tiếp theo xác nhận nguồn và
  tình trạng chạy của sensor trước khi kết luận module hoặc xung I2S.

## Cập nhật số đo sau khi xác nhận dùng USB máy tính

- Người dùng xác nhận sensor cấp bằng máy tính; báo lại LRC-GND 1,64 V,
  BCLK-GND dao động 1,15–1,25 V. Số 0,05 V trước đó không còn là số đo mới nhất.
- Không đồng nhất sự có điện áp trung bình với xung I2S hợp lệ. LRC 1,64 V
  phù hợp mô hình xung 0–3,3 V, duty khoảng 50%; chưa xác nhận tần số/dạng sóng.
- BCLK thấp hơn trung bình 1,65 V lý tưởng; chỉ bằng DT9205A ở DCV chưa thể
  phân biệt sai dạng xung, tải tại chân, điểm đo hoặc đáp ứng đồng hồ.
- Bước tiếp theo: theo dõi DIN-GND tại module khi firmware đang thử phát,
  nếu cần so với A1-GND ngay board. Không dùng số DC làm bằng chứng giải mã
  âm thanh hoặc module còn tốt. Không đổi/nạp firmware trong lượt cập nhật này.
