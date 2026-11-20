# Rà soát nguyên nhân loa không phát — UMT-TBS V2

Ngày: 2026-11-20. Nhánh: `khuong`, commit `06413b6`.
Phạm vi: loa qua MAX98357A trên **sensor-node**, không phải âm thanh trình duyệt
trong `prototypes/voice-alert/`. Chưa có UART boot, sơ đồ đấu dây thực tế hoặc
board USB để nghe/đo. Không thể xác định duy nhất nguyên nhân thực tế chỉ từ source.

## Kết luận ưu tiên

1. **Lệch hướng dẫn đấu DIN:** code dùng GPIO2, handoff cũ hướng dẫn GPIO14.
   Nếu dây đang theo handoff, dữ liệu I2S không tới ampli.
2. **Log thành công không đáng tin:** `i2s_write()` không được kiểm tra mã trả về
   hay số byte; đã tái hiện ghi 0 byte mà hàm phát vẫn trả true.
3. **Khởi tạo thất bại dẫn đến im mãi:** không retry, không fallback sang còi;
   mã lỗi cụ thể của I2S cũng không được in.
4. **Chưa đủ chứng cứ để kết tội WAV/âm lượng:** 12 mảng đều có tín hiệu, đúng
   PCM mono 16-bit 16 kHz, khớp WAV nguồn. Nhân x8 gây clipping mạnh, không phải volume 0.
5. **Đường phân phối có trở ngại:** binary vừa build 1.431.424 B vượt cap
   CI/release 1.200.000 B. Build thành công trên máy không chứng minh board đã chạy binary này.

## Đường chạy âm thanh

```mermaid
flowchart LR
    A["setup trên sensor-node"] --> B["Tạo VoiceAlertTask"]
    B --> C["Cài I2S và gán GPIO"]
    C --> D["Thử clip 0 ngay khi boot"]
    D --> E["Kiểm Mute và nearest"]
    E --> F["Chọn clip và nhân mono ra L/R"]
    F --> G["DMA I2S: GPIO12 / GPIO13 / GPIO2"]
    G --> H["MAX98357A: nguồn, SD_MODE"]
    H --> I["Loa giữa OUT+ và OUT-"]
```

Câu thử boot không cần vật cản, MQTT, Internet hoặc màn hình. Nó vẫn bị chặn
bởi Mute vì `playClipI2S()` kiểm mute trong từng chunk. Sau reset,
`s_isMuted=false`; lệnh Mute nhận qua ESP-NOW có thể đổi trạng thái này.

## Phát hiện có bằng chứng code / kiểm thử

### F1 — Handoff và code dùng DIN khác nhau

- `firmware/shared/thresholds.h:34`: BCLK=12, LRC=13, DOUT=2.
- `docs/handoff/ANTIGRAVITY_VOICE_ALERT_HANDOFF.md:131`: DIN=14 (đề xuất cũ).
- `voice_alert.cpp:45` lấy chân từ shared header; không có nhánh nào phát DIN ở GPIO14.
- Chưa xác minh nhãn D2 của board thực tế. Các số truyền vào I2S là GPIO chip;
  không tự đồng nhất nhãn header/Grove với GPIO khi chưa đối chiếu pinout đúng board.
- `boards/yolo_uno.json` trong sensor-node dùng variant `m5stack_atoms3`.
  Điều này không tự làm sai GPIO literal, nhưng không cung cấp bằng chứng comment “D2”
  phản ánh đúng header của mọi board Yolo UNO.

Bảng cần đối chiếu với dây thực tế:

| MAX98357A | GPIO theo code hiện tại |
|---|---|
| BCLK | 12 |
| LRC / LRCLK / WS | 13 |
| DIN | 2 |
| GND | GND chung với ESP32 |
| VIN / SD | Theo nguồn và sơ đồ breakout thực tế; không có GPIO điều khiển SD trong code |

### F2 — Ghi I2S thất bại vẫn báo thành công

`firmware/sensor-node/src/voice_alert.cpp:132` bỏ kết quả `i2s_write()`,
không kiểm `bytesWritten`, luôn tăng `offset += batch`. Cuối hàm trả true;
`voiceAlertTask` in THÀNH CÔNG dựa trên giá trị này.

Đã biên dịch một harness tạm bằng g++, **include trực tiếp voice_alert.cpp thật**,
thay Arduino/I2S/shared state bằng stub để chủ động chèn lỗi:

| Tình huống | Byte fake driver nhận / byte cần | Hàm hiện tại |
|---|---:|---|
| Bình thường | 2048 / 2048 | true |
| Driver trả lỗi mỗi lần | 0 / 2048 | true — sai |
| Driver chỉ nhận nửa mỗi chunk | 1024 / 2048 | true — bỏ dữ liệu |
| Muted | 0 / 2048 | false |
| CAUTION bị DANGER ngắt | 0 / 2048 | false |

Harness: `/tmp/umt-speaker-audit-b9m2rikr/harness.cpp`.
Lệnh chạy lại binary harness: `/tmp/umt-speaker-audit-b9m2rikr/harness`.
Đây là bằng chứng lỗi xử lý kết quả, không chứng minh driver trên board đang trả lỗi.

Ngoài ra `portMAX_DELAY` không giới hạn thời gian chờ. Nếu luồng DMA không tiến
triển, task có thể kẹt trong write và chưa quay lại kiểm Mute. Chưa tái hiện treo
trên driver thật. Không diễn giải việc thiếu loa vật lý là driver tự phát hiện lỗi:
I2S không có ACK từ MAX98357A.

### F3 — Không kiểm tra tạo task, không hồi phục hoặc fallback

- `src/main.cpp:502`: không kiểm kết quả `xTaskCreatePinnedToCore`.
  Nếu thiếu heap/không tạo được task, toàn bộ log VOICE và câu thử đều không chạy.
- `src/shared_state.cpp:25`: không kiểm tạo mutex thành công.
- `voice_alert.cpp:52`, `:59`: chỉ in thông báo chung khi install/set_pin thất bại,
  không in `esp_err_t` / tên lỗi.
- `voice_alert.cpp:157`: khi init thất bại chỉ log mỗi giây, không thử init lại.
- `src/main.cpp:500`: chọn voice hoặc buzzer bằng compile-time.
  Khi voice hỏng, task buzzer không được tạo để thay thế.
- `voice_alert.cpp:151`: bỏ kết quả câu thử boot; không có xác nhận test thành công.

Các khả năng thiếu RAM, DMA/interrupt không cấp phát được, I2S bị chiếm, stack
overflow, brownout hoặc watchdog cần log thực tế. Source hiện chỉ có một nơi
install I2S, chưa thấy xung đột I2S khác trong sensor-node.

### F4 — MCLK vô tình được đưa ra GPIO0

`i2s_pin_config_t` của SDK local ESP-IDF 4.4.7 có trường đầu `mck_io_num`.
Initializer tại `voice_alert.cpp:45` bỏ trường này nên C++ zero-initialize thành 0.
Driver ở master mode cấu hình GPIO0 làm MCLK; harness cũng quan sát được giá trị 0.

MAX98357A không cần MCLK. Nên cấu hình rõ `mck_io_num=I2S_PIN_NO_CHANGE`.
Đây là lỗi cấu hình ngoài ý định và nguy cơ đụng BOOT/GPIO0 nếu có kết nối ở đó,
**không phải bằng chứng cứ dùng GPIO0 là loa sẽ im**. Không cần nối thêm MCLK vào ampli.

Nguồn: [driver ESP-IDF v4.4.7](https://github.com/espressif/esp-idf/blob/v4.4.7/components/driver/i2s.c),
[API I2S ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32s3/api-reference/peripherals/i2s.html).

### F5 — Bản build mới không qua size gate hiện tại

- Build `yolo_uno`: SUCCESS, RAM 44.536 / 327.680 B, app usage 1.431.065 / 3.342.336 B.
- File firmware.bin: **1.431.424 B**.
- `ci.yml:94` và `release.yml:82`: cap sensor-node **1.200.000 B**.
- Chạy checker trên binary mới: FAIL, 119,3% cap.
- Binary này vẫn nằm trong app partition local. Đây là lỗi gate/phân phối,
  không phải bằng chứng flash đầy hay I2S không chạy.
- Tag local `v0.1.0-preview` trỏ `20038d4` ngày 2026-09-09, trước commit voice.
  Nếu đang flash binary của tag này thì không có tính năng voice mới.
- Chưa kiểm tra run CI/release từ GitHub; không khẳng định run remote cụ thể đã thất bại.
- Local PlatformIO Core 6.2.0, CI pin 6.1.19; kết quả build thuộc môi trường local đã nêu.

### F6 — Gain x8 gây méo nhưng không giải thích im tuyệt đối

`voice_alert.cpp:124` nhân mẫu x8 rồi saturate 16-bit.
Từ dữ liệu thật, **11,19–16,36%** số mẫu mỗi clip sẽ bị cắt ngọn.
Điều này làm méo tiếng và có thể tăng tải ampli/nguồn; không phải thuật toán mute.
Không nên tiếp tục tăng gain để chữa lỗi chưa có dữ liệu/nguồn/SD.

### F7 — Zero DMA cuối clip cần hiểu đúng

`voice_alert.cpp:138` gọi `i2s_zero_dma_buffer` ngay sau lần write cuối.
Driver 4.4.7 thực hiện memset các buffer TX, không chờ toàn bộ mẫu đã ra chân.
Với clip ngắn hoặc thay asset sau này, đuôi âm có thể mất.

Tuy nhiên **cả 12 clip hiện tại có 400 ms số 0 cuối file**, dài hơn dung lượng
DMA cấu hình 6×256/16.000 = **96 ms**. Vì vậy đây không phải ứng viên tốt giải thích
loa hiện im hoàn toàn; không được quy kết “xóa DMA làm mất cả câu” với dữ liệu này.

## Ma trận các nguyên nhân còn lại và cách phân biệt

“Khả năng” dưới đây là giả thuyết cần đo, không phải lỗi thực tế đã xác nhận.

| ID | Điểm hỏng / điều kiện | Dấu hiệu và phép kiểm |
|---|---|---|
| D1 | Chỉ switch/build trên PC, chưa flash; flash nhầm COM/board/màn hình | Kiểm UART của sensor-node có log VOICE mới; build không tự nạp board |
| D2 | Dùng binary release cũ, partition OTA cũ/rollback, upload thất bại | So artifact/địa chỉ upload và boot log, không dựa vào tên folder |
| D3 | Bản firmware khác đặt USE_VOICE_ALERT=0 hoặc không tạo voice task | Current default là 1 và bản đã build có voice; kiểm cờ của đúng artifact đang chạy |
| D4 | Bootloader/flash mode/board definition không khớp phần cứng | Boot lỗi/reset liên tục; xác minh chip/flash và log thay vì đổi pin ngẫu nhiên |
| R1 | Tạo task/mutex/driver thất bại; thiếu heap/DMA/interrupt | Log init, handle, heap, reset reason; xem F3 |
| R2 | Stack overflow/watchdog/brownout hoặc task bị kẹt | Log panic/BOOT lặp; SOAK có heap và hwm_buzz (ở voice mode là voice task) |
| R3 | Write lỗi/thiếu byte/treo mà không được báo đúng | F2; hiện log THÀNH CÔNG có thể sai |
| R4 | MCLK GPIO0 bị đấu/chiếm ngoài ý định | F4; chỉ kết luận khi kiểm được kết nối GPIO0 |
| C1 | Mute từ màn hình đang true | Cả test boot và cảnh báo đều có thể bị chặn; mặc định sau reset sensor là false |
| C2 | Lệnh Unmute ESP-NOW bị mất hoặc UI và sensor không đồng bộ | UI chỉ đổi trạng thái ý định, không có ACK xác nhận trạng thái mute thật |
| C3 | Không có nearest hợp lệ / khoảng cách >100 cm | Vòng voice bỏ qua; thử mục tiêu đứng yên khoảng 30–80 cm sau khi xác minh đường âm |
| C4 | Vật quá gần vùng mù hoặc raw dưới 15 cm bị reject | JSN-SR04T có vùng mù; không thử bằng cách áp tay sát đầu dò |
| C5 | Echo timeout/kẹt HIGH, nguồn/dây cảm biến lỗi | Log REJECT / DISCONNECTED; không có số hợp lệ để chọn cảnh báo |
| C6 | Filter đang warmup hoặc tín hiệu không tạo được cụm ổn định | Cần tối thiểu 5 mẫu/cụm; `result.hasOutput=false` chưa phát cảnh báo |
| C7 | Mất 2–3 lần đo liên tiếp làm reset filter/invalid, cảm biến disconnected được thăm dò thưa | Thử ổn định một cảm biến; kiểm raw, stable, valid thay vì chỉ nhìn màu dashboard |
| C8 | Chỉ test âm thanh desktop/MQTT/dashboard, chưa có dữ liệu local sensor | Những đường này không tự đưa dữ liệu vào voice task của sensor-node |
| H1 | DIN theo GPIO14 cũ hoặc nhầm GPIO với nhãn chân/cổng Grove | Kiểm dây tới GPIO2 thật; F1 |
| H2 | Đảo BCLK/LRC/DIN, cắm lệch hàng breadboard, mối hàn hoặc dây hở | Đo continuity khi tắt nguồn và sóng ngay tại chân module |
| H3 | MAX98357A không được cấp nguồn, sai cực, nguồn sụt khi phát | Đo VIN-GND tại module trong lúc phát; đo khi không tải chưa đủ |
| H4 | ESP32 và ampli không chung GND | Tín hiệu không có mốc logic chung |
| H5 | SD/EN bị kéo LOW hoặc breakout thiếu/khác mạch kéo lên | Code không điều khiển SD. Đo SD và đối chiếu sơ đồ đúng module; không mặc định mọi breakout để hở đều bật |
| H6 | Loa đấu một đầu về GND thay vì OUT+/OUT-, hoặc hai output chập nhau | Đầu ra ampli là cầu; kiểm sơ đồ đấu loa đúng module |
| H7 | Loa/dây/terminal hỏng, cuộn loa đứt/chập, tải quá nặng hoặc amp quá nhiệt | Kiểm trở cuộn loa khi tắt nguồn, nguồn và trạng thái bảo vệ, thử phần tử đã biết tốt |
| H8 | Dùng nhầm PAM8403 analog/DFPlayer/amp khác; MAX98357B cần left-justified | Đọc mã IC và giao thức; code đang dùng standard I2S cho MAX98357A |
| H9 | Dây clock quá dài, nhiễu, mức logic/mass kém | Logic analyzer tại module: clock có thể tốt ở ESP nhưng hỏng ở phía nhận |
| H10 | SD/gain/nguồn chỉ sẵn sàng sau khi boot test đã qua, hoặc âm bị che bởi môi trường | Câu thử chỉ phát một lần; thử lại reset sau khi phần cứng sẵn sàng; không nhầm gain thấp với data không tới |
| H11 | Ampli hỏng do quá áp/sai đấu hoặc module lỗi | Chỉ kết luận sau khi VIN/SD/clock/DIN/tải đã đúng, hoặc thay module kiểm chứng |

Nguồn phần cứng: [datasheet MAX98357A/B](https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf)
(nguồn 2,5–5,5 V, I2S so với left-justified, SD shutdown, bảo vệ),
[Adafruit pinouts](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts)
(đầu ra cầu, SD và mạch kéo lên cụ thể của breakout).
Không nối cực loa OUT- về GND; không cấp 12/24 V trực tiếp vào module MAX98357A.

## Những nghi ngờ đã giảm mức ưu tiên bằng kiểm chứng

- Không thiếu cờ voice trong env mặc định: `USE_VOICE_ALERT=1`, cả hai module voice
  được compile/link trong build yolo_uno.
- Không có WAV toàn số 0, rỗng, sai count hoặc sai định dạng: cả 12 array khớp WAV.
  Tổng PCM 720.178 B; clip 1,730–2,026 s; RMS -22,3 đến -20,3 dBFS trước x8.
- Không phát riêng vào kênh “sai”: code sao chép cùng mẫu vào cả trái và phải.
  Chọn L/R/mono đúng phạm vi SD hoạt động không tự gây im với dữ liệu hiện tại.
- 16 kHz/16-bit stereo standard I2S thuộc cấu hình MAX98357A hỗ trợ;
  không có căn cứ bắt buộc chuyển sang 44,1 kHz/32-bit để chữa im.
- MAX98357A không cần MCLK, microSD, MP3 hay kết nối mạng.
  Comment “DFPlayer Mini” trong main là comment cũ, không phản ánh implementation.
- Map slot voice khớp main và danh sách 12 clip. Sai slot thường đọc sai phía,
  không tự giải thích loa im hoàn toàn; chưa thấy map sai trong nhánh này.
- Native test 19/19 đạt chỉ kiểm filter/contract, không kiểm driver I2S thật hay loa.
- ESP-NOW/MQTT không hoạt động không tự chặn câu thử boot hoặc đo local,
  ngoài tác động gián tiếp như mute đã nhận hoặc lỗi tài nguyên cần bằng chứng.

## Trình tự khoanh vùng nhanh trên phần cứng

1. Bật Serial 115200 trên đúng sensor-node, reset và thu log đầu phiên. USB CDC
   có thể bỏ lỡ log trong ~200 ms đầu; thiếu log chưa đủ kết luận task không chạy.
   Log init thành công chỉ xác nhận peripheral ESP32, không xác nhận MAX98357A hiện diện.
2. Nếu nghe câu thử boot: đường âm cơ bản hoạt động ở lần thử đó; kiểm mute,
   nearest/valid, khoảng cách và filter cho trường hợp không báo khi có vật cản.
3. Nếu câu thử boot im: ưu tiên đúng firmware/task, DIN GPIO2, nguồn/GND/SD,
   trước khi thay thresholds hoặc filter. Xem có log install/set_pin lỗi không.
4. Khi có log phát nhưng vẫn im, đo logic analyzer trong thời gian phát:
   LRC dự kiến 16 kHz; BCLK dự kiến 512 kHz (16.000×16×2); DIN có dữ liệu ở GPIO2.
   Đây là giá trị suy từ config, chưa đo thực tế.
5. Không có clock ở ESP: xét task/driver/boot. Có ở ESP nhưng không ở amp: dây/pin.
   Clock và data đúng tại amp mà im: xét VIN/SD/output/loa/module. Đồng hồ DC
   thông thường không thay phép đo I2S bằng logic analyzer/oscilloscope.

## Kiểm chứng đã thực hiện và giới hạn

- `(cd firmware/sensor-node && python3.12 -m platformio run -e yolo_uno)`: SUCCESS.
- `(cd firmware/sensor-node && python3.12 -m platformio test -e native)`: 19/19 PASS.
  PlatformIO tải Unity 2.6.1 để chạy test host.
- `python3 tools/guard/check_size.py firmware/sensor-node/.pio/build/yolo_uno/firmware.bin 1200000`: FAIL đúng cap hiện tại.
- Kiểm PCM/WAV bằng Python stdlib: 12/12 khớp, có dữ liệu; tính clipping và silence padding.
- Harness của module thật: tái hiện write lỗi/partial vẫn success, mute/preemption, mck=0.
- Không chạy env CoreIoT, không sinh credential, không flash, chưa đo tín hiệu/nghe thật.
- Không sửa code firmware hoặc prototype. Chỉ thêm báo cáo này và nhật ký tương ứng.
