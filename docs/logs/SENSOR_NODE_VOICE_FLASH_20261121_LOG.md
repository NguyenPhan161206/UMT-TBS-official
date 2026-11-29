# Nạp firmware cảm biến có giọng nói — 2026-11-21

## Mục tiêu và phạm vi

Người dùng yêu cầu nạp code mới sau khi hướng dẫn đấu MAX98357A.
Nạp sensor-node hiện tại, nhánh `khuong`, HEAD `4ba9747`.
Env `yolo_uno`: ESP-NOW và USE_VOICE_ALERT=1; không có plugin CoreIoT.
Không nạp board màn hình, không sửa firmware/cấu hình/chân, không commit/push.
Chỉ thêm log này; bảo toàn các thay đổi local có trước.

## Nhận diện thiết bị và quyền truy cập

Sandbox không thấy cổng USB và chặn ghi cache PlatformIO. Sau khi được phép
chạy ngoài sandbox, dò lại bằng `python3.12 -m serial.tools.list_ports -v`:

- Sensor: `/dev/ttyACM0`, VID:PID `303A:1001`, USB JTAG/serial debug unit,
  serial `EC:DA:3B:51:77:94`.
- Screen: `/dev/ttyACM1`, VID:PID `1A86:55D3`, serial `58FA085916`.
- Đối chiếu `tools/serial_ports.py` và board JSON; không suy vai trò từ số ACM.
- Esptool khi nạp nhận ESP32-S3 rev v0.2, USB-Serial/JTAG,
  MAC `ec:da:3b:51:77:94`, khớp thiết bị mục tiêu.

## Lệnh và kết quả

Từ `firmware/sensor-node`:

```bash
python3.12 -m platformio run -e yolo_uno
python3.12 -m platformio run -e yolo_uno -t upload --upload-port /dev/ttyACM0
```

- Build SUCCESS; PlatformIO Core 6.2.0, espressif32@7.0.1,
  Arduino 2.0.17; Core local khác CI pin 6.1.19.
- RAM 44.624 B; firmware.bin 1.439.280 B.
- Upload SUCCESS (15,83 s); bootloader/partition/app đều có
  `Hash of data verified`; hard reset qua RTS sau nạp.
- Firmware SHA-256:
  `d02e69a0553b486f348033645ea55f19e2952f486615e2f01fb28703dc684c60`.

Từ gốc repo:

```bash
python3.12 tools/guard/scan_secrets.py
python3.12 -m pytest tools/voice -q
python3.12 tools/guard/check_size.py firmware/sensor-node/.pio/build/yolo_uno/firmware.bin 3000000
git diff --check
```

Kết quả: secret scan PASS; 29/29 voice/shared-state host tests PASS;
size gate PASS (48,0% cap); diff check PASS trước và sau khi thêm log.

## Quan sát thực tế qua USB serial

Script tạm `/tmp/umt-tbs-voice-observe.py` kiểm đúng VID:PID và serial,
mở độc quyền 115200 baud, reset theo chuỗi hard reset USB của esptool,
đọc khoảng 12 s và chỉ giữ các dòng log thuộc danh sách cho phép.
Capture local: `/tmp/umt-tbs-voice-serial-20261121.log` (211 dòng).

Đã thấy:

```text
BOOT node boot=280 rr=UNKNOWN
[VOICE-I2S] BCLK=12 LRC=13 DIN=2 MCLK=disabled PCM=16000Hz/16bit
Supersonic sensor array started (6 cam bien)
[VOICE-I2S] Clip 0: DMA_QUEUED (not speaker verification)
[VOICE-I2S] Request clip=8 nearest=22.8cm slot=2
[VOICE-I2S] Clip 8: DMA_QUEUED (not speaker verification)
```

Trong capture: slot 2 có số đo khoảng 22–23 cm; các cảm biến vật lý
S0/S2/S3/S4/S5 timeout và có log DISCONNECTED. Không suy timeout là hỏng
phần cứng; chưa kiểm tra dây/nguồn/vật cản của từng cảm biến.

## Giới hạn và selfcheck

- Build/upload/hash và USB log là bằng chứng đã nạp và firmware đang chạy.
- DMA_QUEUED chỉ xác nhận driver nhận dữ liệu; chưa đo tín hiệu I2S,
  chưa xác nhận người dùng nghe được hoặc hiểu rõ câu nói.
- Chưa kiểm chứng màn hình nhận ESP-NOW, cloud, độ trễ hay thực địa.
- Không thay trạng thái nghiệm thu trong roadmap/PROGRESS.
- Selfcheck: chỉ thêm tài liệu dưới 400 dòng; không sửa contract/ngưỡng,
  không thêm module/demo, không stage binary/secret, không thay dependency pin;
  log mới được scan riêng. Nợ R7 firmware hiện hữu không bị sửa trong tác vụ này.

## Theo dõi khi người dùng xác nhận không nghe tiếng

- Người dùng trả lời không nghe loa sau nạp. Ghi nhận kết quả âm thanh thực tế
  không đạt; không xem DMA_QUEUED là nghiệm thu âm thanh.
- Chạy lại script quan sát khoảng 12 s, không sửa/nạp lại code. Boot counter 281;
  tiếp tục thấy clip 0 và clip 8 DMA_QUEUED. Capture ghi đè tại đường dẫn tạm trên.
- Không thấy FAULT/STOPPED/failed/FATAL/Guru Meditation trong capture đã lọc.
  Điều này chỉ giới hạn vào cửa sổ và nhóm log được thu; chưa đo dây I2S.
- Bước tiếp theo cần ảnh bộ dây đang lắp và, nếu có đồng hồ, điện áp
  VIN-GND và SD-GND tại ampli. Ảnh module rời trước đó chưa xác nhận bộ dây.
- Đối chiếu hướng dẫn Adafruit: SD dưới 0,16 V là shutdown; breakout có
  pull-up 1 Mohm về VIN, GAIN hở mặc định 9 dB. Không tăng gain/đổi chân
  hoặc kết luận ampli hỏng khi chưa có số đo/ảnh thực tế.

## Đối chiếu code khi SD đã nối VIN nhưng loa vẫn im

- Người dùng xác nhận đã thử SD-VIN và dây được hàn chắc nhưng không nghe tiếng;
  loa có phản ứng khi thử điện riêng. Đây là xác nhận người dùng, chưa có số đo.
- Datasheet Analog Devices trang 17: SD high chọn kênh trái, không tạo âm thử
  và không xác nhận giao tiếp. I2S không có phản hồi ACK từ ampli.
- Source hiện tại: I2S chuẩn 16 kHz/16-bit, hai kênh cùng mẫu; cấu hình phù hợp
  các định dạng chip hỗ trợ. MCLK không xuất. Chưa đo dạng sóng tại chân module.
- Parse trực tiếp 12 mảng PCM trong `voice_clips_gen.cpp`: tất cả có mẫu khác 0.
  Clip 00 peak 19101, RMS 2926,1; clip 08 peak 16755, RMS 2966,5;
  cả hai có 400 ms zero padding cuối clip. Không có bằng chứng file âm thanh rỗng.
- `i2s_zero_dma_buffer` cuối clip vẫn là giới hạn thiết kế cần lưu ý nếu đổi asset;
  zero padding 400 ms hiện tại lớn hơn queue danh định khoảng 96 ms.
- Log boot 281 cho thấy clip hoàn tất ghi DMA, không báo STOPPED/FAULT trong
  cửa sổ thu. Chưa loại trừ lỗi GPIO thực tế/timing/driver bằng phép đo phần cứng.
- Bước chẩn đoán phần mềm phù hợp tiếp theo: chương trình I2S phát tone đã biết,
  tách khỏi cảnh báo/PCM, giữ nguyên pins và không sửa baseline khi chưa triển khai
  phép thử có phạm vi rõ. Lượt này chỉ đối chiếu nguồn và tính thống kê PCM.
