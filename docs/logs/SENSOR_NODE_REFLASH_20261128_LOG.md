# Chuẩn bị flash lại sensor-node — 2026-11-28

## Phạm vi và trạng thái

Người dùng yêu cầu flash lại code. Firmware giữ nguyên HEAD `4ba9747`,
env `yolo_uno`, USE_VOICE_ALERT=1, BCLK/LRC/DIN GPIO12/13/2.
Không đổi code, pin, credential, board màn hình hoặc trạng thái nghiệm thu.
Ban đầu chỉ chuẩn bị vì chưa có xác nhận cách ly module âm thanh sau sự cố
dây VIN chảy. Sau đó người dùng báo đã thay dây và tiếp tục yêu cầu flash.
Đã nạp firmware với lựa chọn `no_reset` để giữ bootloader sau nạp;
không chủ động chạy chương trình phát âm thanh hoặc đọc log bằng reset.
Trạng thái cuối: flash SUCCESS, chưa kiểm tra runtime/loa.
USB vẫn cấp điện ở chế độ bootloader; không coi no_reset là cách ly nguồn.

## Lệnh đã chạy và kết quả

- `git status --short --branch`: nhánh khuong ahead 1; bảo toàn thay đổi có trước.
- `python3.12 -m platformio run -e yolo_uno` tại firmware/sensor-node:
  SUCCESS, 3,53 s; Core 6.2.0, espressif32@7.0.1; RAM 44.624 B,
  app sử dụng 1.438.921 B theo ELF; binary qua size gate bên dưới.
- `python3.12 tools/guard/scan_secrets.py`: PASS.
- `python3.12 -m serial.tools.list_ports -v`, ngoài sandbox, chỉ liệt kê:
  sensor `/dev/ttyACM1`, VID:PID 303A:1001, serial EC:DA:3B:51:77:94;
  screen `/dev/ttyACM0`, VID:PID 1A86:55D3, serial 58FA085916.
  Không tái sử dụng số ACM của lần nạp trước.
- Quét secret riêng log, size gate cap 3.000.000 B và diff check sau ghi log.

## Thực hiện upload sau khi người dùng nhắc lại yêu cầu

- Dò lại cổng: sensor vẫn `/dev/ttyACM1`, serial EC:DA:3B:51:77:94;
  esptool nhận đúng ESP32-S3 rev v0.2, MAC ec:da:3b:51:77:94.
- Tạo `/tmp/umt-reflash-no-reset-20261128.ini` từ platformio.ini hiện tại,
  chỉ thêm `board_upload.after_reset = no_reset` vào env yolo_uno.
  Đối chiếu implementation uploader của espressif32@7.0.1:
  `upload.after_reset` được chuyển thành đối số esptool `--after`.
- Không sửa platformio.ini hoặc board JSON của workspace.

Lệnh nạp (chạy ngoài sandbox):

```bash
python3.12 -m platformio run --project-dir /home/binhnguyen/Study/project/UMT-TBS-official/firmware/sensor-node --project-conf /tmp/umt-reflash-no-reset-20261128.ini -e yolo_uno -t upload --upload-port /dev/ttyACM1
```

- SUCCESS, 22,85 s; bootloader, partitions, boot_app0 và app có
  `Hash of data verified`.
- Dòng kết thúc: `Staying in bootloader.`; không thực hiện hard reset sau nạp.
- firmware.bin 1.439.280 B, size gate PASS, SHA-256 trước/sau giống nhau:
  `d02e69a0553b486f348033645ea55f19e2952f486615e2f01fb28703dc684c60`.

## Giới hạn và selfcheck

- Người dùng xác nhận thay dây, chưa có số đo chứng minh hết chập/quá nhiệt.
- Không đo nguồn hoặc xác minh tình trạng module/chân cắm thực tế.
- Việc flash lại bản này chưa sửa vấn đề nhãn chân Yolo UNO/GPIO13 đã nêu
  trong SENSOR_NODE_SPEAKER_WIRING_GUIDANCE_LOG.md và không kiểm chứng loa.
- Selfcheck: chỉ thêm log, không thêm module/threshold, không stage/commit/push,
  không sửa dependency pin hoặc binary tracked. Secret scan tracked tree và
  riêng log PASS; diff check PASS; source và pin giữ nguyên.

## Lần nạp lại sau khi người dùng cắm lại dây

- Người dùng làm rõ: chỉ cần flash lại, không yêu cầu sửa code hoặc pin.
- Đã dò lại đúng serial sensor EC:DA:3B:51:77:94 ở `/dev/ttyACM1`.
- Chạy lại cùng lệnh upload với config tạm `no_reset` ở trên.
- SUCCESS, 17,55 s; esptool nhận đúng MAC; flash app 1.439.280 B và
  các image phụ đều được hash verification; kết thúc `Staying in bootloader.`
- Không mở serial/reset sau nạp; chưa quan sát chương trình hoặc xác minh loa.
- Firmware vẫn BCLK/LRC/DIN GPIO12/13/2. Không áp dụng đề xuất chuyển LRC
  sang GPIO1 vì yêu cầu cuối cùng chỉ là flash lại bản hiện có.
- Source và platformio.ini không đổi; chỉ bổ sung kết quả vào log này.

## Lần nạp tiếp theo theo yêu cầu "flash lại đi"

- Dò lại đúng sensor-node serial EC:DA:3B:51:77:94 tại `/dev/ttyACM1`;
  không nạp màn hình tại `/dev/ttyACM0`.
- Cùng lệnh và cấu hình upload `no_reset`: SUCCESS, 17,30 s.
- App 1.439.280 B; các image có hash verification; kết thúc ở bootloader.
- Không sửa code/pin và không thực hiện reset hoặc nghiệm thu âm thanh.

## Kiểm tra sau khi người dùng bấm RST nhưng không nghe tiếng

- Dò lại đúng sensor serial EC:DA:3B:51:77:94 ở `/dev/ttyACM1`.
- Script `/tmp/umt-passive-serial-20261128.py` mở 115200 baud, DTR/RTS
  cấu hình false trước open; không gửi chuỗi reset hay lệnh upload.
  Tuy nhiên mở cổng vẫn có thể làm đổi trạng thái đường modem theo driver.
- Trong cửa sổ đọc đã thấy `rst:0x15 (USB_UART_CHIP_RESET)` và
  `BOOT node boot=553 rr=UNKNOWN`. Không gán nguyên nhân lần boot này
  riêng cho nút người dùng bấm hoặc thao tác mở cổng.
- Đã thấy BCLK=12 LRC=13 DIN=2, sensor task khởi động, clip 0 DMA_QUEUED
  và yêu cầu cảnh báo clip 6, nearest khoảng 22,6 cm, slot 0.
  Điều này xác nhận ứng dụng đang chạy trong cửa sổ quan sát;
  không còn chỉ biết trạng thái bootloader sau upload.
- Capture local 258 dòng tại `/tmp/umt-passive-serial-20261128.log`.
- Cần xác nhận dây LRC thực tế: bảng hướng dẫn đích là A0/GPIO1, nhưng
  code đang nạp vẫn GPIO13. Không kết luận RST hỏng từ việc loa im.
- Chưa sửa code hoặc pin: yêu cầu trước đó chỉ flash; đã hỏi lại vị trí
  dây LRC trước khi sửa mapping để tránh tiếp tục nạp cấu hình không khớp.
