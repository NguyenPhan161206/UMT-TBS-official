# Hướng dẫn đấu loa theo firmware hiện tại — 2026-11-21

> **Cập nhật source 2026-11-28:** người dùng đã yêu cầu sửa code và flash theo
> bảng dây mới. Shared header đã chuyển LRC sang GPIO1/A0; BCLK GPIO12/A5 và
> DIN GPIO2/A1 giữ nguyên. Các câu "chưa đổi/chưa áp dụng" bên dưới là lịch sử.
> Kết quả build/flash hiện tại xem `SENSOR_NODE_VOICE_PINMAP_20261128_LOG.md`.

> Đính chính sau khi xem pinout OhStem: số GPIO trong firmware không phải
> nhãn Dn trên Yolo UNO. GPIO2 là A1; GPIO12 là A5/SCL; D2 là GPIO5,
> D12 là GPIO47, D13 là GPIO48. GPIO13 không được thể hiện ở các header
> thông thường trong sơ đồ chính thức đã xem. Bảng GPIO12/13/2 bên dưới
> chỉ mô tả code đang nạp, không phải hướng dẫn đủ để đấu vào header Yolo UNO.
> Chưa xác nhận phiên bản board thực tế; chưa đổi chân hoặc nạp bản khác.

## Mục tiêu và phạm vi

Đối chiếu code đang có để hướng dẫn lắp MAX98357A và loa vào sensor-node.
Chỉ thêm log này; không sửa firmware, chân, ngưỡng, roadmap hay trạng thái nghiệm thu.
Bảo toàn thay đổi local có trước; không commit/push/flash.

## Nguồn đã đối chiếu

- `firmware/shared/thresholds.h`: BCLK GPIO12, LRC GPIO13, DIN GPIO2;
  ngưỡng CAUTION 100 cm, DANGER 30 cm; buzzer riêng GPIO11.
- `firmware/sensor-node/platformio.ini`: USE_VOICE_ALERT=1; monitor 115200.
- `firmware/sensor-node/src/voice_alert.cpp`: I2S chuẩn, 16-bit,
  cùng mẫu ở L/R, không xuất MCLK; startup clip 0 có xét Mute.
- `docs/roadmaps/voice-reliability.state.md` và handoff hiện hành:
  GPIO14 là đề xuất cũ; phần cứng chưa nghiệm thu.
- Analog Devices: https://www.analog.com/en/products/MAX98357A.html
- Adafruit breakout pinout:
  https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts

## Hướng dẫn vận hành

- Tắt nguồn trước khi đấu dây. MAX98357A VIN nhận nguồn 5 V ổn định;
  GND nguồn, ampli và sensor-node nối chung.
- GPIO12 -> BCLK, GPIO13 -> LRC/WS, GPIO2 -> DIN.
- Loa thụ động 4–8 ohm nối giữa SPK+ và SPK-; không nối đầu loa xuống GND.
- Không cấp 12/24 V vào ampli. Không nối loa trực tiếp vào GPIO.
- SD/EN không được ở mức shutdown. Chỉ áp dụng cách để hở SD/GAIN
  của Adafruit khi module thực tế có mạch tương ứng; module khác cần sơ đồ.
- Reset board với Mute tắt để thử startup clip; sau đó thử vật cản ở
  khoảng 50–80 cm trước một cảm biến đang trả số đo hợp lệ.

## Lệnh kiểm tra và giới hạn

- Đã chạy `git status --short --branch`, `git diff --stat` và đọc/rg các nguồn trên.
- Kiểm tra tự động sau khi ghi log: assert chân/flag/baud/startup trong nguồn;
  `python3.12 tools/guard/scan_secrets.py --path` trỏ riêng log này.
- Không chạy lại build/unit test vì không sửa mã nguồn.
- Chưa xác nhận firmware đã nạp, phiên bản board/nhãn chân D2, mẫu breakout,
  nguồn, dây thực tế, tín hiệu I2S hoặc âm thanh nghe được.
- Log DMA_QUEUED chỉ xác nhận driver nhận dữ liệu, không phát hiện được loa.
- Selfcheck áp dụng cho thay đổi tài liệu: không đổi contract/threshold/dependency,
  không stage output hay secret, không thêm module production.

## Đính chính sơ đồ chân vật lý Yolo UNO OhStem

Nguồn chính thức đã tải và xem trực tiếp:
https://ohstem.vn/wp-content/uploads/2023/12/pinout-mach-yolo-uno.png

- GPIO12 -> A5 hoặc SCL trên board theo sơ đồ này; không phải D12.
- GPIO2 -> A1; không phải D2. Comment D2 trong thresholds.h hiện sai với sơ đồ.
- GPIO13 hiện được code chọn cho LRC nhưng không thấy đường ra header thông
  thường trong sơ đồ. Không hướng dẫn hàn trực tiếp vào module ESP32.
- Đề xuất nếu xác nhận đúng board này: giữ BCLK GPIO12/A5 và DIN GPIO2/A1,
  chuyển riêng LRC từ GPIO13 sang GPIO1/A0 bằng thay đổi firmware có kiểm chứng.
  Đây mới là phương án đích, chưa áp dụng; đấu LRC vào A0 với firmware cũ sẽ
  không đưa được xung LRC từ code hiện tại đến ampli.
- GPIO1 không nằm trong SENSOR_PINS hoặc BUZZER_PIN của sensor-node hiện tại.
  Board màn hình dùng GPIO1 cho RGB riêng trên board khác; không có chập vật lý
  giữa hai board chỉ vì trùng số GPIO. Macro VOICE chỉ được sensor-node dùng.
- Khi triển khai đổi pin cần build default/CoreIoT và kiểm tra board nhận theo
  phạm vi AGENTS; không sửa payload/slot/PCM. Chưa thực hiện ở lượt hướng dẫn.
- Nguồn thử nên đơn giản: Yolo UNO cấp qua USB; lấy chân 5V và GND của board
  cấp MAX98357A với nguồn USB đủ dòng. VIN của ampli khác VIN 6–12V của Yolo UNO.
- SD nối VIN trên ampli để chọn bật/kênh trái; GAIN hở; loa giữa hai đầu ra +/−.
  Cấp lại nguồn rồi reset để nghe clip đang nhúng. Tiêu chí đạt là nghe được
  clip khởi động và cảnh báo theo vật cản, không chỉ có log DMA_QUEUED.
