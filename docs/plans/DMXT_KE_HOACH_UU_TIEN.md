# Kế hoạch thực hiện Jira DMXT — ưu tiên, phụ thuộc và cách làm

**Ảnh chụp:** 31/12/2026; Jira project DMXT, 42 issue chưa thuộc nhóm Done. Repo `khuong`, HEAD `e2051f5`, có thay đổi có trước; không tự chuyển nhánh. Các trạng thái Jira chỉ là ảnh chụp, không chứng minh nghiệm thu. Người dùng CLI hiện tại là tài khoản trường; không có issue chưa xong được gán trực tiếp, mọi việc dưới đây là backlog chung. Xem mô tả nguyên gốc từng issue trong [phụ lục](DMXT_JIRA_CHI_TIET.md).

**Đọc cùng:** [roadmap máy đọc](../roadmaps/dmxt-execution.roadmap.json), [ledger](../roadmaps/dmxt-execution.state.md), `docs/PROGRESS.md` (cập nhật 06/10/2026, có thể cũ), các ledger `sensor-release-confirm`, `sensor-fault-stale-handling`, `paper-measurements`, `vehicle-profile`, `vehicle-profile-override`, `voice-reliability`. Không đổi trạng thái nghiệm thu khi chỉ lập kế hoạch.

## 1. Dự án và những gì đã đối chiếu

Hai ESP32-S3: sensor-node đọc sáu JSN-SR04T, lọc rồi xử lý còi/giọng nói; ESP-NOW chuyển snapshot sang màn hình Waveshare ESP-IDF/LVGL. CoreIoT/MQTT là kênh phụ. Xem `firmware/shared/thresholds.h`, `espnow_protocol.h`, `sensor-node/src/main.cpp`, `distance_filter.cpp`, `waveshare-screen/components/hazard_core/`. `SENSOR_ESPNOW_SLOT[]` là ánh xạ vật lý sang wire: không suy từ tên S1–S6. Invalid/stale/disconnected không được thành 0 cm hợp lệ; cập nhật LVGL theo task/lock hiện hành.

- `MIN_DISTANCE_CM=15`, `ECHO_TIMEOUT_US=40000`, `MEASURE_INTERVAL_MS=100`; `ultrasonic_sensor.cpp` loại mẫu dưới ngưỡng. `main.cpp` có nhánh thăm dò DISCONNECTED mỗi 10 chu kỳ và ngưỡng miss khác nhau theo stable. Đây là cơ sở cần tái hiện DMXT-80/81, không tự coi timeout là bằng chứng đủ để phân biệt vật gần, cảnh trống và đứt dây.
- Bộ lọc nhả chậm đã có và có log thử mô phỏng; ledger 03/10 ghi lần đo lại thực tế chưa so sánh được. `tools/recorder/`, `tools/record_telemetry.py`, `tools/replay_telemetry.py` đã tồn tại nhưng chưa chứng minh đủ schema fieldtest. Không viết lại trước khi đối chiếu.
- `vehicle_profile.c` đã có ba profile, EX8 còn một số vị trí PLACEHOLDER; API override có trong `vehicle_settings.c`, ledger ghi host/simulator đã kiểm lịch sử, board/NVS chưa nghiệm thu. `voice_alert.cpp`, clips và host tests đã tồn tại; ledger ghi chưa xác nhận loa nghe được.
- Env đo latency/accuracy đã có; **chưa thấy** `yolo_uno_alertprobe`, `yolo_uno_fieldlog` trong hai `platformio.ini`. Tính năng probe cần thiết kế và test chứ không giả định đã có.
- `docs/PROGRESS.md` có số đo trên bàn lịch sử; 106 ms p95 là mốc mẫu đến board nhận, không bao gồm vật xuất hiện hay màn hình vẽ xong. Soak 18,47 giờ bị ngắt không phải 48 giờ.

## 2. Ưu tiên và đường găng

| Thứ tự | Việc | Đầu ra / phụ thuộc |
|---|---|---|
| P0 ngay | DMXT-61 và thu hồi Jira token đã lộ; DMXT-78 chốt deadline, xe, người | Không ghi secret. Hạn Jira là đề xuất, xác minh EDAS/GVHD; deadline bản thảo 20/01 là nội bộ theo Jira, không khẳng định deadline hội nghị. |
| P1 nền an toàn | DMXT-79 → 80 → 81; DMXT-44/74/77, DMXT-87 F1/F3 chạy song song khi có thiết bị | Số đo trước khi chọn cơ chế; board xác nhận cả DANGER, fault, link, hồi phục. |
| P1 đo được | DMXT-82 → 83; DMXT-85 → 59; DMXT-39/47 | Công cụ + dữ liệu thật; probe không đồng nghĩa độ trễ vật lý. |
| P1 thực địa | DMXT-76/84 → 86, sau firmware và công cụ ổn định | Xe đứng yên; 6 slot, metadata, vùng phủ, bỏ sót, báo nhầm. |
| P1 báo cáo | DMXT-71, 72, 73, 75 chạy song song khi có mẫu/số liệu | Phân biệt bàn/host/xe; chừa dự phòng trước 20/01 theo Jira. |
| P2 củng cố | DMXT-28, 33, 48, 62–68, 70 | Làm theo phụ thuộc, nguồn lực và quyền; ưu tiên bảo mật/nhánh cao hơn tính năng mới. |
| P3 hoãn | DMXT-69 và 65; các epic 5, 7–13 là hạng mục tổng hợp | Không làm profile tự tạo trước khi đóng các rủi ro/đo bắt buộc. |

**Đường găng:** xác nhận xe/hạn → đo 79 → hợp đồng và sửa 80/81 → kiểm board 74/44/77 → probe 82 + field tools 85 → lắp 84 → thử 86 → phân tích và viết 71. F1/F3 của 87, quay ảnh 75 và chuẩn bị log/biểu mẫu làm song song. Các ngày 07/01, 10–13/01 và 20/01/2027 trong Jira là **đề xuất/chưa xác minh**, không phải lịch đã đặt.

## 3. Thực thi chi tiết theo cụm

### P0 — DMXT-61, 78: quyền truy cập và điều phối

1. Chủ tài khoản thu hồi API token Jira đã xuất hiện trong chat và tạo token thay thế; không chép token vào issue, log, shell command hay repo. Kiểm tra mật khẩu hotspot đã từng lộ, xác định phạm vi, thay đổi trên thiết bị và cập nhật cấu hình local theo R1; không in mật khẩu. Xử lý lịch sử Git/remote chỉ sau khi xác định phạm vi và có thẩm quyền.
2. Người phụ trách xác minh deadline chính thức trên EDAS và hạn nội bộ với GVHD; đặt xe, địa điểm, 4–5 người, 1 ngày dự phòng và thiết bị. Tạo bảng owner, thời điểm, điều kiện huỷ và liên hệ. Không giả định lịch Jira đã được xác nhận.
3. DoD: biên bản không chứa bí mật, kiểm tra `python3 tools/guard/scan_secrets.py`; xác nhận trực tiếp token/mật khẩu cũ đã vô hiệu. Scanner tracked mặc định, quét thêm đúng file mới; scanner không chứng minh mật khẩu đã đổi.

### P1 — DMXT-79 → 80 → 81: cảm biến và firmware an toàn

1. Theo `docs/ACCURACY_TEST.md`, ghi raw/echo theo nhiều mốc 0–30 cm, thoáng và từng kiểu rút dây; ghi thiết bị, slot/pin thực tế, vật, thời gian và điều kiện. Chạy `python3.12 -m pytest tools/accuracy -q`; kiểm board và dữ liệu mới là bằng chứng đo.
2. Trước DMXT-80 viết bảng trạng thái: mẫu hợp lệ gần, mất echo sau gần, khởi động trong vùng gần, mất nguồn/Echo/Trig, xa lại và liên kết mất. Cùng GVHD chọn giới hạn giữ và cách thể hiện uncertainty: cảm biến siêu âm không đủ thông tin để bảo đảm phân biệt mọi trường hợp. Giữ cảnh báo không được biến số đo cũ thành khoảng cách hợp lệ hoặc che lỗi vô thời hạn. Viết native tests trước, rồi thay từng module nhỏ; cân nhắc contract hai board nếu cần.
3. DMXT-81 đo từng đường: nhịp scan sáu cảm biến, timeout, khởi tạo bộ lọc và phục hồi. So sánh trước/sau; đề xuất giải pháp theo dữ liệu và kiểm tra nhiễu chéo; thay sampling/task priority phải có đánh giá hai board. Tránh tự gắn giả định OUT_OF_RANGE với an toàn tuyệt đối.
4. Xác minh `cd firmware/sensor-node && python3.12 -m platformio test -e native`, build `yolo_uno`, `yolo_uno_coreiot` khi có cấu hình local hợp lệ và build màn hình nếu contract thay đổi. Quét guard; sau đó DMXT-74 thử vật vào vùng mù, giữ, nhả và rút dây trên board; DMXT-44 thử stale/mất link/khôi phục; lưu raw, video, firmware commit và thời gian. Không gọi host pass là phần cứng pass.

### P1 — DMXT-82/83: từ probe tới phép đo vật lý

1. Tách probe thành các bước nhỏ: schema và đồng hồ; env sensor; env màn hình; parser/ghép dữ liệu; test. Không in từ ISR, không thay thứ tự logic, chứng minh bản release không chứa probe. Tránh tính hiệu thời gian giữa hai board khi chưa đồng bộ; mô tả offset, sai số và overhead.
2. DMXT-83 dùng video ghi vật qua mốc, LED/còi và banner. Thử V1–V4 tối thiểu 30 lượt/ô, V5 tối thiểu 20 theo issue; ghi fps thực, frame mốc và sai số, p50/p95/min/max; so sánh trước/sau DMXT-81 ở V2/V4. Kiểm tra mạch LED và chân thực tế trước khi đấu; chỉ thực hiện trên thiết bị đã được phép.
3. Lập bảng thời gian chờ chu kỳ, lọc, còi, radio, dispatch và vẽ nếu quan sát/đồng bộ được. Video là phép đo vật lý độc lập; không cộng percentile từng đoạn như thể ra percentile tổng. Mục tiêu 300/400 ms chỉ là đề xuất Jira chờ GVHD phê duyệt; báo số thật kể cả không đạt.
4. Test `python3.12 -m pytest tools/latency -q`; build env probe khi được tạo và hai env phát hành liên quan. Lưu CSV, video và `docs/logs/ALERT_LATENCY_LOG.md`.

### P1 — DMXT-39/85/59/87: dữ liệu và báo nhầm

1. Dùng lại recorder/replay hiện có; xác định khác biệt giữa telemetry đã lọc và raw/health/buzzer, không tuyên bố dữ liệu đó tương đương. Lập schema field log theo slot, metadata commit/board/thời tiết và đồng hồ PC; tạo env tách biệt, chứng minh overhead và không đổi hành vi.
2. DMXT-85 xây recorder đánh dấu e/d/x/n và analyzer; kiểm lượt phát hiện từ `t_e - 0,3 s` tới `t_x`, báo nhầm ngoài khoảng `t_e - 1 s` đến `t_x + 1 s`, ô phủ nếu ≥80% trong 5 s; k/n kèm Wilson 95%. Lưu raw, nhãn, mã phân tích, metadata; đánh dấu sai số bấm phím, dùng video cho trễ chính xác. Thử dữ liệu tổng hợp cả trường hợp không có mẫu/lượt.
3. DMXT-39 ghi bộ dữ liệu thật, đối chiếu schema; 59 đánh giá trên tập đã gán nhãn. DMXT-87 tái hiện echo ảo gần 23/40/60/100 cm, cảnh 200 cm, cảnh thoáng, các ca rút dây và tắt node; đối chiếu từng phiên bản lọc từ dữ liệu raw giống nhau nếu lấy được mã cũ. Không đánh đồng replay tổng hợp với đo trên xe.
4. Chạy `python3.12 -m pytest tools/recorder tools/latency -q`, và `python3.12 -m pytest tools/fieldtest -q` sau khi có tool. Thử bàn 5 phút hai lượt; log F1–F4, các trường hợp thiếu và sai số.

### P1 — DMXT-76/84/86/56: lắp và thử xe

1. Đặt xe/địa điểm, phân vai vận hành, an toàn, ghi nhãn, video và giám sát; xác nhận điều kiện Jira. Xe đứng yên, tắt máy, phanh và chèn bánh; chỉ thử máy nổ khi được phép, không đứng sau/dưới xe khi nổ máy.
2. Chọn 6 cảm biến và 2 dự phòng; đo tại 50/100/200 cm theo DMXT-84. Lắp không khoan, ghi tọa độ theo `vehicle_profile.h`, góc, độ cao, dây, ảnh; giữ mapping physical→wire. Đo phản xạ mặt đường, nhiễu chéo, chu kỳ, radio và nguồn; cập nhật profile chỉ từ số đo thật và test host/board.
3. Chuẩn bị lưới và nhãn: A vùng phủ tĩnh, B lượt người/xe đạp hoặc xe máy dắt theo quỹ đạo và tốc độ issue, C cảnh trống, D vùng gần; E video tùy chọn. Ít nhất 5 lượt mỗi tổ hợp B; ghi mọi lượt lỗi và lệch giao thức, không loại bỏ âm thầm. Đồng bộ video/đồng hồ và ghi commit đã chốt; tag/merge chỉ khi được cho phép.
4. Xuất tỷ lệ k/n, Wilson 95%, bản đồ, từng lượt bỏ sót và số báo nhầm/giờ. Ngưỡng >5% bỏ sót hoặc >2 lần/giờ là điều kiện báo GVHD theo Jira, không phải tự tuyên bố đạt/không đạt. Kết luận chỉ áp dụng một xe, một địa điểm, điều kiện đã thử.

### P1 — DMXT-71/72/73/75: số liệu và bản thảo

1. DMXT-73 lặp 6 mốc với thước laser và nhiệt kế, ghi raw/lọc, chuẩn, sai số và nhiệt độ theo `docs/ACCURACY_TEST.md`; không trộn phép đo cũ và mới nếu firmware hoặc điều kiện khác.
2. DMXT-72 cấp nguồn riêng, ghi heartbeat cả hai board liên tục ≥48 giờ, nguồn điện và log trước/sau; phân biệt reset board và PC mất nguồn. Dùng `docs/SOAK_TEST.md`, `tools/soak/soak_logger.py`; `python3.12 -m pytest tools/soak -q`. Lần lịch sử 18,47 giờ chưa đạt thời lượng.
3. DMXT-75 chụp bàn thử, sơ đồ nhìn từ trên và chú giải slot thực tế; không công bố vị trí giả là số đo. DMXT-71 lập bảng phản hồi reviewer → bằng chứng → đoạn sửa → hạn chế. Dùng số thực, mô tả độ trễ đúng điểm bắt đầu/kết thúc; thêm kết quả 83/86/87 và sai số khi có. `make -C report` và `make -C report-code` chỉ khi sửa tương ứng và có LaTeX. Chốt lịch theo DMXT-78.

### P2 — Các ticket còn lại, không xây lại những gì đã có

- **DMXT-47:** thu chuỗi vật chuyển động bằng 39, baseline trước/sau điều chỉnh `distance_filter.cpp`; đo trễ vào/nhả và báo nhầm; test native + replay và board. Phụ thuộc 79–81, 87.
- **DMXT-48/67/68:** kiểm profile EX8, hai profile và override đang có; đối chiếu ledger, host test, mô phỏng, rồi kiểm lưu NVS qua reset/mất điện trên board. Sửa riêng phần thiếu; không thay ID/profile schema tùy tiện. Chạy host_sim theo AGENTS; nếu thiếu SDL/Xvfb ghi blocker.
- **DMXT-70:** đối chiếu `voice-reliability.state.md`, `voice_alert.cpp`, assets và `tools/voice`; chạy pytest/build, đo BCLK/LRC/DIN và nghe loa thật, kiểm fallback/mute và không chặn cảnh báo. DMA queued không chứng minh có tiếng. Kiểm pin thực tế trong `thresholds.h` và wiring hiện hành.
- **DMXT-28:** sau khi local ổn định, kiểm tra credential bằng validator không in nội dung; với quyền và thiết bị được giao, kiểm telemetry, `warning_status`, buzzer, mất mạng/phục hồi trên CoreIoT; phân biệt MQTT connected với nghiệm thu đầy đủ.
- **DMXT-33/64:** đối chiếu nhánh, CI và kết quả trễ trước đề xuất nhánh chính; admin cấu hình protected branch, PR và CI bắt buộc rồi kiểm chính sách. Không tự chuyển nhánh/push/đổi rule khi chưa được giao.
- **DMXT-62/63:** xác nhận chủ sở hữu, quyền, ràng buộc URL/CI/secrets và kế hoạch rollback trước khi chuyển repo hoặc archive/private V1; các thao tác ngoài repo chỉ thực hiện khi có yêu cầu rõ ràng. Chỉ archive sau khi xác nhận rotation.
- **DMXT-65/69:** kiểm tài liệu V1 nào còn cần rồi chuyển nội dung không chứa secret và giữ nguồn/phiên bản; tính năng tạo profile mới để giai đoạn sau, cần roadmap riêng, schema NVS/version, giới hạn RAM/UI và test trước khi code.

### Epic tổng hợp

DMXT-5 điều phối; DMXT-7 sensor-node/còi; DMXT-8 màn hình; DMXT-9 ESP-NOW/CoreIoT; DMXT-10 profile; DMXT-11 test/CI; DMXT-12 đo lường; DMXT-13 báo cáo. Mỗi epic được rà soát sau các ticket con tương ứng; không tính epic là một bước triển khai trùng lặp hay tự đóng khi chưa đủ bằng chứng.

## 4. Kiểm chứng và cách tiếp tục

Từ gốc repo: `python3 tools/guard/scan_secrets.py`, `python3 tools/guard/arch_guard.py`, `python3 tools/guard/check_rulechain_thresholds.py`, `python3.12 -m pytest tools/guard/test_guard.py -q`. Native và ba build theo AGENTS khi sửa firmware; test từng công cụ khi sửa tương ứng. Host_sim cần SDL2/LVGL/Xvfb; phần cứng phải dò `python3 -m serial.tools.list_ports -v`, không đoán cổng. Không flash, gửi cloud, tạo tag, commit hoặc thay trạng thái Jira chỉ vì kế hoạch nhắc tới.

Ledger mới đánh dấu TODO cho các pha kế hoạch, không sửa ledger cũ; trước mỗi pha chia tiếp thành thay đổi 1–3 file, chạy DoD và ghi log `docs/logs/`. Nếu thiếu thiết bị/quyền, làm phần độc lập, ghi cụ thể phần chưa xác minh. Mọi thay đổi nghiệm thu phải theo quy trình và bằng chứng thực tế.
