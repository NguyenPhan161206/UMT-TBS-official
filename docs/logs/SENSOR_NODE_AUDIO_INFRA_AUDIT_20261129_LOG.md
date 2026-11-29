# Sensor-node — kiểm tra hạ tầng âm thanh 2026-11-29

## Mục tiêu và phạm vi

- Kiểm tra code có phù hợp Yolo UNO + MAX98357A và chứng minh đường âm thanh
  hiện được quan sát tới tầng nào sau khi người dùng cắm lại thiết bị.
- HEAD: `4ba9747`, nhánh `khuong`; worktree đã có thay đổi trước phiên kiểm tra,
  gồm bản sửa LRC GPIO13 -> GPIO1 ngày 2026-11-28. Giữ nguyên các thay đổi đó.
- Phiên này không sửa firmware, không flash và không gửi lệnh cloud.
  Truy vấn `flash_id` có nạp stub vào RAM và reset board; không ghi flash.
- Đọc CONSTITUTION, CONTRIBUTING, state/log voice liên quan và dùng selfcheck.
  Không đổi trạng thái nghiệm thu phần cứng của roadmap cũ.

## Đường âm thanh và bằng chứng

`sensorTask -> shared_state -> voice task -> PCM trong flash -> I2S0/DMA`
`-> GPIO12/1/2 -> đầu vào MAX98357A -> bộ khuếch đại -> SPK+/SPK- -> loa`

| Tầng | Bằng chứng hiện có | Kết luận có giới hạn |
|---|---|---|
| Chọn cảnh báo | Serial có khoảng cách thay đổi và yêu cầu caution/front | Pipeline cảm biến tới voice đang thực thi |
| Asset | 12 mảng PCM khớp byte với WAV nguồn, đều có tín hiệu | Không phải toàn bộ asset rỗng/im lặng |
| Task và driver | 7 `DMA_QUEUED` trong 20 giây, không có fault trong cửa sổ này | Driver nhận dữ liệu; chưa chứng minh xung ở chân |
| Pin trong code | Log runtime BCLK12/LRC1/DIN2 | Khớp pinmap mới; chưa đo dạng sóng vật lý |
| Nguồn/SD của MAX | Người dùng báo VIN–GND và SD–GND đều 5.01 V | Số đo DC do người dùng cung cấp, chưa kiểm tải/xung sụt áp |
| Đầu vào MAX | Chưa có bản ghi logic analyzer tại chân module | Chưa chứng minh MAX nhận PCM đúng |
| Đầu ra SPK/âm thanh | Người dùng vẫn báo không nghe | Chưa nghiệm thu; chưa xác định linh kiện gây lỗi |

I2S ba dây đang dùng không có ACK/đường phản hồi từ MAX về ESP32. Log
`DMA_QUEUED` không phải phép dò module. Theo API ESP-IDF, `i2s_write` đưa dữ
liệu vào DMA TX; không kiểm tra bộ khuếch đại hay loa.

## Thiết bị và quan sát trực tiếp

- Dò bằng VID:PID `303A:1001` và serial `EC:DA:3B:51:77:94`.
  Sensor-node hiện là `/dev/ttyACM0`; không suy vai trò từ số cổng.
- Không thấy board màn hình trong lần dò này.
- Reader tạm: `/tmp/umt-audio-audit-20261129.py`; 115200 baud, 20 giây,
  exclusive access, chỉ ghi các dòng chẩn đoán được chọn để tránh log secret.
- Bắt đầu UTC `2026-11-29T02:36:51.622378+00:00` (09:36:51 giờ Việt Nam).
- 345 dòng được lọc; boot 568; reset reason `USB_UART_CHIP_RESET`.
  Mở USB serial có thể reset chip; reader không gửi lệnh reset/flash tường minh.
- Dòng cấu hình:
  `[VOICE-I2S] BCLK=12 LRC=1 DIN=2 MCLK=disabled PCM=16000Hz/16bit`.
- 7 kết quả `DMA_QUEUED`; không thấy `FAULT`, `STOPPED`, `failed`, `FATAL`,
  Guru hoặc brownout trong cửa sổ này. Không suy ổn định dài hạn từ 20 giây.
- Các yêu cầu front/caution có nearest khoảng 56.4–87.4 cm; có boot test clip 0.
  Các lần queue này không bị mute chặn. Không khẳng định mute không thể xảy ra sau đó.
- Bằng chứng tạm:
  `/tmp/umt-audio-audit-20261129/serial-filtered.log`, `summary.json`.
  Các file `/tmp` có thể bị xóa; số liệu chính được ghi trong log này.

Sau capture, chạy truy vấn đọc metadata (không ghi firmware):

```bash
python3.12 /home/binhnguyen/.platformio/packages/tool-esptoolpy/esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 115200 --before default_reset --after hard_reset flash_id
```

- ESP32-S3 QFN56 rev v0.2; Embedded PSRAM 8 MB (AP_3v3), crystal 40 MHz.
- Manufacturer `5e`, Device `4018`, detected flash **16 MB**.
- Flash eFuse: quad 4 lines, 3.3 V; USB Serial/JTAG.
- PSRAM là đặc tính chip được đọc, không phải chứng minh ứng dụng đã bật PSRAM.
- Capture ở trên có trước truy vấn/reset này; không mô tả như capture sau reset.

## Code có phù hợp module và chân thực tế không?

| Chân Yolo UNO | GPIO thực | Chân MAX |
|---|---:|---|
| A5 / SCL | 12 | BCLK |
| A0 | 1 | LRC / WS |
| A1 | 2 | DIN |

- Nguồn chân hiện hành: `firmware/shared/thresholds.h`; không dùng bảng cũ LRC13.
  D2 là GPIO5, D12 là GPIO47, D13 là GPIO48; tên Dn không bằng số GPIO.
- Các GPIO audio không trùng 12 GPIO cảm biến, GPIO11 buzzer, GPIO19/20 USB.
  Không thấy đường code sensor hiện tại dùng Serial2/Wire hoặc cấu hình lại ba
  GPIO audio cho ngoại vi khác.
- `voice_alert.cpp`: I2S0 master TX, standard I2S, 16 kHz, 16-bit, hai kênh;
  mono được sao chép giống nhau vào L/R. Không có lỗi chỉ phát kênh phải rỗng
  khi SD chọn trái. MCLK và data-in không dùng.
- Theo cấu hình, dự kiến WS = 16 kHz, BCLK = 16,000 × 2 × 16 = 512 kHz.
  Đây là giá trị tính từ config/SDK, **chưa đo bằng thiết bị**.
- MAX98357A hỗ trợ định dạng trên và không cần MCLK hay cấu hình I2C.
  MAX98357B dùng left-justified; không tự coi mọi module mang tên MAX đều tương đương.
  Chưa đọc được ký hiệu IC trên chính module đang cắm.
- Firmware đang dùng âm thanh nhúng trong flash; không cần microSD.
  Chân `SD` của MAX là shutdown/channel select, không phải khe thẻ.
- Driver này không phải driver UART cho DFPlayer. Không thay module loại khác
  rồi kỳ vọng firmware hiện tại tự tương thích.
- Âm thanh phát tại sensor-node; ESP-NOW vận chuyển trạng thái/cmd mute, không
  truyền các WAV này. Boot test và cảnh báo local không đòi màn hình/MQTT/cloud.

## Hai điểm kiến trúc cần ghi nhận

1. **Metadata board chưa khớp phần cứng.** `boards/yolo_uno.json` khai báo flash
   8 MB, `default_8MB.csv`, macro/variant `m5stack_atoms3`; thiết bị đọc được 16 MB.
   Variant đang cài có SDA38/SCL39, khác Yolo UNO SDA11/SCL12. Audio dùng GPIO
   số trực tiếp nên chưa có bằng chứng alias sai đang đổi chân âm thanh.
   Firmware local 1,439,280 byte, nhỏ hơn app partition 3,342,336 byte;
   bảng partition kết thúc ở 8,388,608 byte, nằm trong flash vật lý.
   Phần dung lượng chưa dùng không chứng minh nguyên nhân mất tiếng.
   Không đổi variant/partition trong phiên audit để tránh thêm biến số.
2. **Thiếu xác nhận đầu ra phần cứng.** `s_i2sReady` chỉ phản ánh peripheral ESP32.
   Retry/fallback buzzer nhận biết lỗi install/write/tiến độ của driver; không
   phát hiện được MAX mất kết nối, sai chip hoặc đầu ra loa hỏng khi DMA vẫn chạy.
   Vì vậy module có thể im mà không có fault/fallback. Đây là giới hạn quan sát
   của thiết kế hiện tại, chưa xác định được hỏng tại MAX hay đoạn khác.

## Kiểm tra asset và hồi quy

- `python3.12 -m pytest tools/voice -q`: **29 passed** (0.98 s).
- So sánh 12 mảng nhúng với WAV: khớp byte; mono 16-bit 16 kHz;
  thời lượng 1.730–2.026 s, peak 14,754–19,101, RMS 2,510.4–3,172.3.
- Mọi clip có 400 ms đuôi im lặng. DMA 6 × 256 stereo frame tương đương khoảng
  96 ms; thao tác zero DMA cuối clip chưa được chứng minh gây im toàn bộ clip.
- SHA256 firmware default local:
  `a8634461d62c953aa363ec6ffefe9cb2ece7db472800008c9ad7a2215212c173`.
  Đây là hash artifact local, không phải kết quả đọc/so khớp toàn bộ flash hiện tại.
- Không build lại firmware trong audit vì không sửa source/cấu hình build.

## Phần chưa thể xác nhận từ máy tính

- Ảnh board/module có sẵn là hình tham khảo; chưa thấy toàn bộ bộ dây thực tế.
- Số đo người dùng: VIN/SD 5.01 V, thông mạch các dây; LRC DC 1.64 V,
  BCLK DC khoảng 1.15–1.25 V. Các giá trị trung bình DC không xác định được
  tần số, timing, biên độ xung, dữ liệu DIN hoặc khả năng cấp dòng khi phát.
- DT-9205A không thay logic analyzer để giải mã I2S. Chưa có kết quả DIN được báo.
- Loa được người dùng thử riêng; trở kháng danh định của loa đang dùng chưa xác nhận.
  Chưa kiểm chứng hoạt động/công suất đầu ra MAX sau sự cố VIN nóng trước đây.

## Phép kiểm tiếp theo để chứng minh tới loa

1. Capture tại **chân MAX** BCLK/LRC/DIN, decode standard I2S 16-bit stereo trong
   lúc phát: xác nhận clocks đúng và PCM khác zero. Capture ở ESP32 riêng chưa
   chứng minh tín hiệu đi qua dây tới MAX.
2. Nếu đầu vào đúng, quan sát đầu ra vi sai SPK+/SPK- bằng thiết bị/phương pháp
   phù hợp hoặc thử đối chứng MAX/loa đã biết hoạt động. Không nối SPK- xuống
   GND; không kẹp ground oscilloscope nối đất vào SPK-.
3. Chỉ khi có đầu ra và nghe được clip mới xác nhận toàn tuyến. Flash lại cùng
   code, tăng gain hoặc sửa metadata chưa thay thế được các phép kiểm trên.

## Nguồn và selfcheck

- Code: `src/voice_alert.cpp`, `src/shared_state.cpp`, `src/main.cpp`,
  `src/espnow_client.cpp`, `platformio.ini`, `boards/yolo_uno.json` của sensor;
  `firmware/shared/thresholds.h` và variant trong toolchain local.
- [Pinout Yolo UNO](https://ohstem.vn/wp-content/uploads/2023/12/pinout-mach-yolo-uno.png).
- [MAX98357A/B datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf).
- [ESP-IDF 4.4.7 I2S](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32s3/api-reference/peripherals/i2s.html).
- Selfcheck: chỉ thêm tài liệu audit và ghi follow-up vào state; không đổi
  shared contract/threshold/module, không stage binary/secret, không commit/push.
- `git diff --check`: PASS. Secret scanner toàn bộ tracked files và scanner
  riêng file log mới: PASS, không tìm thấy secret pattern. Hai file tài liệu
  của phiên này dưới 400 dòng; giữ nguyên các sửa đổi có trước.
- Kết quả audit: đã quan sát tới **DMA ESP32**; đầu vào MAX, đầu ra SPK và
  âm thanh thực tế **chưa được xác nhận**. Không ghi nhận hoàn tất sửa loa.
