# Hướng dẫn & Định nghĩa Chỉ số Thử nghiệm Hiện trường (DMXT-85 / DMXT-86)

Tài liệu này mô tả bộ công cụ ghi log, gán nhãn sự thật mặt đất và phân tích cho buổi thử nghiệm 6 cảm biến trên xe đứng yên (phục vụ phản biện **SAS 2027**). Các định nghĩa tại mục 3 được dùng nguyên văn trong bài báo.

---

## 1. Firmware ghi log (`yolo_uno_fieldlog`)

- Cờ biên dịch: `-DTBS_FIELD_LOG=1`, môi trường PlatformIO: `yolo_uno_fieldlog` (kế thừa `yolo_uno`).
- Chỉ thêm 1 dòng log mỗi chu kỳ cảm biến, **không thay đổi nhịp đọc, bộ lọc hay logic cảnh báo**. Firmware phát hành (`yolo_uno`, `yolo_uno_coreiot`) không biên dịch `field_log.cpp` và không chứa chuỗi `"FT t="`.

### Định dạng dòng `FT`
Mọi mảng 6 phần tử đều theo **thứ tự wire slot ESP-NOW** (`0=FRONT, 1=REAR, 2=LEFT_FRONT, 3=LEFT_REAR, 4=RIGHT_FRONT, 5=RIGHT_REAR`):

```text
FT t=<ms> raw=[r0..r5] cls=[c0..c5] out=[o0..o5] h=[h0..h5] zone=<0|1|2> buz=<0|1|2> hold=[0,0,0,0,0,0]
```

- `t`: `millis()` của `sensor-node`.
- `raw`: khoảng cách thô tính từ xung Echo (`cm`, `nan` nếu không có xung).
- `cls`: phân loại mẫu đọc: `V` (hợp lệ), `B` (dưới `MIN_DISTANCE_CM`), `N` (timeout không có Echo), `O` (vượt `MAX_DISTANCE_CM`), `K` (Echo bị giữ HIGH), `S` (bỏ qua chu kỳ thăm dò khi cảm biến `DISCONNECTED`).
- `out`: khoảng cách sau bộ lọc (`cm`, `nan` nếu chưa hợp lệ).
- `h`: `sensor_health_t` (`0=OK, 1=OUT_OF_RANGE, 2=DISCONNECTED, 3=STALE`).
- `zone`: vùng tệ nhất toàn hệ thống (`0=SAFE, 1=CAUTION, 2=DANGER`) theo `firmware/shared/thresholds.h`.
- `buz`: mức âm thanh **dự kiến** suy từ zone và mute (`0=OFF/MUTED, 1=CAUTION, 2=DANGER`), không phải trạng thái chân còi/loa; không dùng để chứng minh âm thanh hay đo độ trễ đầu ra.
- `hold`: cờ giữ vùng gần cho từng slot (in `0` cho tới khi hoàn tất DMXT-80).

---

## 2. Cách chạy công cụ

### Build & flash firmware ghi log
```bash
cd firmware/sensor-node
pio run -e yolo_uno_fieldlog
pio run -e yolo_uno_fieldlog -t upload --upload-port <detected_port>
```

### Ghi dữ liệu & gán nhãn (`record_fieldtest.py`)
```bash
python tools/fieldtest/record_fieldtest.py ^
  --out data/fieldtest/b1_ped_1p3.jsonl ^
  --sensor-port auto ^
  --trial-id B1_01 --section B --target pedestrian --trajectory B1 ^
  --speed 1.3 --repeat 1 --operator khuong --temp-c 30.5 --show-clock
```

Phím đánh dấu sự thật mặt đất trong lúc ghi:
- `e`: mục tiêu qua vạch **1,0 m** (vào vùng cảnh báo).
- `d`: mục tiêu qua vạch **0,3 m** (vào vùng `DANGER`).
- `x`: mục tiêu ra khỏi vùng.
- `n`: thêm ghi chú văn bản.
- `q`: dừng phiên ghi.

> Dùng `--show-clock` để hiển thị đồng hồ PC cỡ lớn trên màn hình, quay vào đầu mỗi lượt video để đồng bộ thời gian.

### Phân tích & xuất bảng/bản đồ (`analyze_fieldtest.py`)
```bash
python tools/fieldtest/analyze_fieldtest.py data/fieldtest/*.jsonl --out-dir data/fieldtest/out
```

---

## 3. Định nghĩa chính thức các chỉ số (dùng cho bài báo)

1. **Phát hiện theo lượt (Trial Detection / Miss):**
   - Một lượt di chuyển kéo dài từ mốc `t_e` đến `t_x`. Lượt thiếu mẫu hoặc có khoảng trống quá 1000 ms (kể cả đầu/cuối lượt) được báo không đủ dữ liệu và không đưa vào mẫu số; 1000 ms là ngưỡng kiểm tra dữ liệu, cần xác định phù hợp với nhịp ghi thực tế.
   - Lượt được tính là **phát hiện** (`CAUTION+`) nếu hệ thống báo từ `CAUTION` trở lên (`zone >= 1`) tại ít nhất một mẫu trong khoảng `[t_e - 0,3 s, t_x]`; ngược lại là **bỏ sót (miss)**.
   - Với lượt có mốc `t_d`: lượt được tính là **phát hiện `DANGER`** nếu hệ thống báo `DANGER` (`zone >= 2`) trong khoảng `[t_d - 0,3 s, t_x]`.
2. **Trễ phát hiện thô (Detection Latency):**
   - Bằng thời điểm mẫu cảnh báo đầu tiên trong cửa sổ phát hiện trừ `t_e` (hoặc `t_d` đối với `DANGER`).
   - Ghi chú giới hạn: số đo này chịu sai số phản xạ bấm phím người vận hành khoảng ±0,2 s; độ trễ vật lý chính xác đo bằng video 240 hình/giây (DMXT-83).
3. **Báo nhầm (False Alarm):**
   - Mọi **cạnh lên** của trạng thái từ `CAUTION` trở lên (`zone >= 1`, và tách riêng `zone >= 2`) nằm **ngoài** tất cả các khoảng bảo vệ `[t_e - 1,0 s, t_x + 1,0 s]`.
   - Báo cáo: số lần báo nhầm mỗi giờ (chỉ tính trong section C được ghi nhận là cảnh trống, ngoài các khoảng bảo vệ; không tính A/B/D/E vào nền), phần trăm thời gian báo giả (tách `CAUTION+` và `DANGER`), kèm tên slot cảm biến gây kích hoạt.
4. **Vùng phủ tĩnh (Static Coverage):**
   - Tại mỗi ô lưới `(x_m, y_m)` trong phần A, tính tỷ lệ mẫu báo từ `CAUTION` trở lên (`zone >= 1`) trong cửa sổ 5 giây.
   - Ô lưới được tính là **được phủ (covered)** khi tỷ lệ mẫu `>= 80%`. Xuất `coverage.csv` và bản đồ `coverage_map.svg` có đường bao xe và vị trí 6 cảm biến.
5. **Khoảng tin cậy:**
   - Mọi tỷ lệ `k/n` (phát hiện, bỏ sót, vùng phủ) đều báo kèm **khoảng tin cậy Wilson 95%** (`z = 1,96`).

---

## 4. Kiểm thử tự động
```bash
python -m pytest tools/fieldtest -q
# hoặc chạy độc lập không cần pytest:
python tools/fieldtest/test_fieldtest.py
```
