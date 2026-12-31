# Phụ lục: nội dung các issue DMXT chưa hoàn thành

Ảnh chụp Jira ngày 31/12/2026; mô tả gốc có thể cũ, là yêu cầu và đề xuất chứ không phải kết quả đã kiểm chứng. Phần bảng được chuyển thành văn bản; đối chiếu link gốc khi triển khai. Thứ tự theo danh sách Jira. [Kế hoạch ưu tiên](DMXT_KE_HOACH_UU_TIEN.md).

## [DMXT-87](https://kcnumt.atlassian.net/browse/DMXT-87) — Kiểm chứng xử lý báo nhầm trên dữ liệu thật (echo ảo, mất cảm biến, mất liên kết)

Ưu tiên Jira: High.

Hiện trạng: Reviewer 2 yêu cầu làm rõ báo nhầm được xử lý và sửa như thế nào. Hiện chỉ có số mô phỏng cho cơ chế nhanh vào, chậm ra (docs/logs/SENSOR_NODE_RELEASE_CONFIRM_LOG.md), và mục đo lại đúng cảnh cũ trong log đó vẫn chưa làm. Phần mất liên kết và dữ liệu cũ chưa nghiệm thu trên board (https://kcnumt.atlassian.net/browse/DMXT-44#icft=DMXT-44).
Việc cần làm:
F1, echo ảo cạnh vùng mù: dựng lại cảnh ngày 03/10: cảm biến S3 (LEFT_REAR, chân 17 và 18), vật ở khoảng 23 cm. Env yolo_uno_accuracy, ghi mẫu thô 60 s tại 23, 40, 60 và 100 cm. Phát lại chuỗi mẫu thô trên PC qua các bản bộ lọc: bản trước 21/9, bản 21/9 (commit 11c306d, dc50fef, 6c9b306), bản hiện tại, và bản sau https://kcnumt.atlassian.net/browse/DMXT-80#icft=DMXT-80 và https://kcnumt.atlassian.net/browse/DMXT-81#icft=DMXT-81. Lập bảng: phần trăm thời gian báo xa sai, số lần nhảy từ 30 cm trở lên mỗi phút, trễ vào, trễ nhả; dùng dữ liệu thật thay cho mô hình tổng hợp. Lưu script phát lại vào tools/ kèm pytest.
F2, echo ảo gần gây CAUTION giả: dựng lại cảnh trong docs/logs/ACCURACY_DMXT55_LOG.md (vật ở 200 cm, có vật lạ trong búp, 6,9 % mẫu ở khoảng 92 cm, 2,9 s CAUTION giả) và đo tần suất. Thêm cảnh thoáng 30 phút với firmware trước và sau https://kcnumt.atlassian.net/browse/DMXT-81#icft=DMXT-81: số lần CAUTION và DANGER giả mỗi giờ.
F3, tiêm lỗi:
Rút riêng Echo, Trig, 5 V của một cảm biến, khi nó đang thấy vật ở 25 cm và khi cảnh trống; 10 lần mỗi loại. Đo: có cảnh báo ma không; thời gian đến khi slot bị loại khỏi phép tính và hiện SENSOR FAULT; cắm lại có phục hồi không.
Tắt nguồn sensor-node khi banner đang DANGER; 10 lần. Đo thời gian banner chuyển sang mất liên kết và xoá slot; kỳ vọng không quá ESPNOW_LINK_TIMEOUT_MS (1500 ms) cộng chu kỳ watchdog 250 ms; không được kẹt DANGER.
Sửa comment sai ở firmware/waveshare-screen/src/main.c:233: ghi 3000 ms, giá trị thật là 1500 ms.
F4, bảng tổng hợp cho bài: nguồn báo nhầm hoặc báo sai, cơ chế xử lý (file, hằng số), kết quả đo, hạn chế còn lại.
Hoàn thành khi:
F1 đến F4 đều có số; dữ liệu ở data/falsealarm/; docs/logs/FALSE_ALARM_LOG.md có bảng F4.
Pytest của script phát lại pass.
Đánh dấu xong mục tương ứng ở mục 6 của docs/logs/SENSOR_NODE_RELEASE_CONFIRM_LOG.md.
Ghi chú: F1 và F3 không phụ thuộc issue nào, bắt đầu ngay; F3 có thể làm cùng buổi với https://kcnumt.atlassian.net/browse/DMXT-44#icft=DMXT-44. F2 cần https://kcnumt.atlassian.net/browse/DMXT-81#icft=DMXT-81. Bảng F4 đi vào tiểu mục xử lý báo nhầm của bài (https://kcnumt.atlassian.net/browse/DMXT-71#icft=DMXT-71). Ước lượng 1,5 ngày. Hạn đề xuất: 10/01/2027.

## [DMXT-86](https://kcnumt.atlassian.net/browse/DMXT-86) — Thử nghiệm 6 cảm biến trên xe đứng yên với mục tiêu di chuyển

Ưu tiên Jira: Highest.

Hiện trạng: Reviewer 1 yêu cầu đánh giá cấu hình đủ 6 cảm biến trên xe đứng yên với mục tiêu di chuyển, báo cáo vùng phủ, bỏ sót và báo nhầm. Chưa có dữ liệu nào trên xe. Issue này là phần đo chính của buổi thử xe tải (https://kcnumt.atlassian.net/browse/DMXT-76#icft=DMXT-76).
Điều kiện trước khi đo: firmware đã chốt (tag v0.2.0-sas-rc1, ghi commit vào mọi file dữ liệu) sau khi https://kcnumt.atlassian.net/browse/DMXT-80#icft=DMXT-80 và https://kcnumt.atlassian.net/browse/DMXT-81#icft=DMXT-81 vào main; đã xong https://kcnumt.atlassian.net/browse/DMXT-84#icft=DMXT-84 và DMXT-85; trời khô; ghi nhiệt độ và gió; mặt bằng phẳng, trống ít nhất 5 m quanh xe.
An toàn: xe tắt máy (trừ phần C2), kéo phanh tay, chèn bánh, rút chìa. Khoanh vùng bằng cọc tiêu. Không ai đứng sau hoặc dưới xe khi nổ máy. Xe máy chỉ dắt bộ hoặc chạy không quá 10 km/h.
Kẻ vạch: hai đường bao cách thân xe 0,3 m và 1,0 m. Lưới điểm 0,5 m ra tới 1,5 m quanh xe; dày 0,25 m ở 4 góc và ở khoảng giữa hai cảm biến kề nhau.
Phần A, vùng phủ tĩnh (khoảng 1,5 giờ): dựng ống PVC Ø 90–110 mm cao từ 1 m tại từng điểm lưới, 5 s mỗi điểm. Lặp lại với người đứng tại các điểm trên hai vạch 0,3 m và 1,0 m.
Phần B, lượt di chuyển (khoảng 400 lượt, 3 giờ): mục tiêu là người đi bộ và xe đạp hoặc xe máy dắt. Tốc độ chậm khoảng 0,5 m/s và thường khoảng 1,3 m/s, đo bằng thời gian qua hai vạch cách nhau 5 m. Mỗi tổ hợp quỹ đạo, mục tiêu, tốc độ ít nhất 5 lượt.
Mã | Quỹ đạo |
B1 | Dọc sườn trái, cách thân xe 0,25 m, 0,6 m, 0,9 m (trong vùng) và 1,5 m (ngoài vùng, không được báo) |
B2 | Như B1, sườn phải |
B3 | Tiến thẳng vào từng cảm biến từ 3 m đến 0,2 m rồi lùi ra (6 cảm biến) |
B4 | Cắt ngang trước đầu xe và sau đuôi xe, cách 0,5 m |
B5 | Tiến chéo vào 4 góc, nhắm khoảng giữa hai cảm biến kề nhau |
Phần C, báo nhầm ở cảnh trống: C1 là 2 lần 30 phút, không ai trong 3 m. C2, nếu được phép, là 15 phút nổ máy không tải.
Phần D, vùng gần trên xe: người bước sát dưới 15 cm trước một cảm biến sườn, đứng 5 s, bước ra; 10 lần trên mỗi cảm biến, làm với 2 cảm biến. Ghi: có giữ DANGER không, có nhả đúng không.
Phần E, tuỳ chọn: 10 lần đo trễ bằng video 240 hình/giây theo https://kcnumt.atlassian.net/browse/DMXT-83#icft=DMXT-83.
Quay video toàn cảnh mọi phần; mỗi lượt bắt đầu bằng cảnh quay đồng hồ PC.
Hoàn thành khi:
Đủ dữ liệu phần A đến D trong data/fieldtest/, kèm phiếu chạy có tên người thao tác và ảnh hiện trường.
tools/fieldtest/analyze_fieldtest.py chạy ra: tỷ lệ phát hiện theo quỹ đạo, mục tiêu, tốc độ (dạng k trên n kèm Wilson 95 %); danh sách từng lượt bỏ sót kèm nguyên nhân nghi ngờ; số báo nhầm mỗi giờ; hình vùng phủ; các lượt 1,5 m báo riêng.
docs/logs/FIELD_TEST_LOG.md đã viết; cập nhật docs/PROGRESS.md.
Ghi chú: Không có ngưỡng đạt hay không đạt; báo số thật. Báo GVHD ngay trong ngày nếu: bỏ sót trên 5 % số lượt trong vùng; báo nhầm trên 2 lần mỗi giờ ở C1; hoặc có ô lưới nằm trong vạch 1,0 m không được phủ. GVHD quyết định chỉnh lắp đặt hay thu hẹp tuyên bố trong bài. Hạn chế phải ghi trong bài: một xe, một địa điểm, xe đứng yên, thời tiết khô, các loại mục tiêu đã dùng. Cần 4 đến 5 người, 1 ngày thực địa, 1 ngày dự phòng, 1 ngày phân tích. Ngày đề xuất: 12/01/2027, dự phòng 13/01/2027.

## [DMXT-85](https://kcnumt.atlassian.net/browse/DMXT-85) — Công cụ ghi, gán nhãn và tính vùng phủ, bỏ sót, báo nhầm cho buổi thử trên xe

Ưu tiên Jira: High.

Hiện trạng: Reviewer 1 yêu cầu báo cáo vùng phủ, số lần bỏ sót và báo nhầm với 6 cảm biến; Reviewer 2 hỏi báo nhầm được xử lý thế nào. Chưa có công cụ hay định nghĩa nào cho ba chỉ số này (https://kcnumt.atlassian.net/browse/DMXT-59#icft=DMXT-59 chưa làm). tools/recorder chỉ ghi dòng DIST, không có mẫu thô, trạng thái còi hay nhãn sự kiện.
Yêu cầu:
Log firmware: cờ TBS_FIELD_LOG=1, env yolo_uno_fieldlog. Chỉ thêm log, không đổi hành vi (khác env yolo_uno_accuracy, vốn đổi nhịp đọc). Firmware thường không chứa chuỗi của log này. Mỗi chu kỳ in một dòng theo mẫu ghi ở cuối mục này.
Ghi dữ liệu: tools/fieldtest/record_fieldtest.py ghi serial sensor-node (và màn hình nếu cắm) kèm mốc thời gian PC. Phím đánh dấu sự thật mặt đất: e là mục tiêu qua vạch 1,0 m (vào vùng cảnh báo), d là qua vạch 0,3 m (vào vùng DANGER), x là ra khỏi vùng, n là ghi chú. Metadata mỗi lượt: mã lượt, phần, mục tiêu, quỹ đạo, tốc độ, lần lặp, người thao tác, nhiệt độ, commit firmware. Hiện đồng hồ PC cỡ lớn để quay vào video lúc bắt đầu mỗi lượt, dùng đồng bộ video với log.
Phân tích: tools/fieldtest/analyze_fieldtest.py tính đúng theo các định nghĩa sau:
Phát hiện theo lượt: lượt kéo dài từ t_e đến t_x. Lượt được phát hiện nếu hệ thống báo từ CAUTION trở lên trong khoảng từ t_e trừ 0,3 s đến t_x; ngược lại là bỏ sót. Lượt có mốc d: phát hiện DANGER nếu báo DANGER trong khoảng từ t_d trừ 0,3 s đến t_x.
Trễ phát hiện: thời điểm báo trừ t_e. Đây là số thô, sai số bấm phím khoảng 0,2 s; số chính xác lấy từ video.
Báo nhầm: cạnh lên của trạng thái từ CAUTION trở lên nằm ngoài mọi khoảng từ t_e trừ 1 s đến t_x cộng 1 s. Báo số lần mỗi giờ và phần trăm thời gian báo giả, tách CAUTION và DANGER, kèm cảm biến gây ra.
Vùng phủ tĩnh: với mỗi ô lưới, tính tỷ lệ mẫu từ CAUTION trở lên trong 5 s; ô được phủ nếu tỷ lệ từ 80 % trở lên. Xuất CSV và hình bản đồ có đường bao xe và vị trí cảm biến.
Mọi tỷ lệ kèm khoảng tin cậy Wilson 95 %.
Pytest với dữ liệu tổng hợp: lượt có và không có cảnh báo, báo nhầm giữa các lượt, lưới vùng phủ.
Tài liệu: docs/FIELD_TEST.md gồm cách chạy và các định nghĩa trên; bài báo trích nguyên văn các định nghĩa này.
Mẫu dòng log của yêu cầu 1 (mỗi mảng có 6 giá trị, theo thứ tự slot):
FT t=<ms> raw=[..] cls=[..] out=[..] h=[..] zone=<n> buz=<0|1|2> hold=[..]
Hoàn thành khi:
Các lệnh sau pass:
python -m pytest tools/fieldtest -q
cd firmware/sensor-node && pio run -e yolo_uno_fieldlog
Chạy thử trên bàn 5 phút với 2 lượt giả: ra đủ bảng và hình.
Ghi chú: Dùng lại tools/serial_ports.py (hàm resolve_port), schema jsonl của tools/recorder và hàm percentile của công cụ đo độ trễ. Trường hold có giá trị sau khi https://kcnumt.atlassian.net/browse/DMXT-80#icft=DMXT-80 xong; trước đó in 0. Công cụ này cũng phục vụ https://kcnumt.atlassian.net/browse/DMXT-59#icft=DMXT-59. Ước lượng 2 ngày. Hạn đề xuất: 07/01/2027.

## [DMXT-84](https://kcnumt.atlassian.net/browse/DMXT-84) — Lắp 6 cảm biến lên xe tải: vị trí lắp thật, nhiễu chéo và nhịp quét

Ưu tiên Jira: Highest.

Hiện trạng: Reviewer 1 yêu cầu thử đủ 6 cảm biến trên xe đứng yên. Số liệu hiện có đều đo trên bàn với 1 cảm biến; vị trí và góc 6 cảm biến trong hồ sơ EX8 (vehicle_profile.c) còn là placeholder; chưa từng chạy 6 cảm biến cùng lúc trên xe. Issue này là phần lắp đặt của buổi thử xe tải (https://kcnumt.atlassian.net/browse/DMXT-76#icft=DMXT-76).
Việc cần làm:
Chọn cảm biến: trên bàn, đo 6 cảm biến và 2 dự phòng bằng tools/accuracy/measure_accuracy.py, 10 s tại 50, 100 và 200 cm. Loại cái có tỷ lệ reject trên 1 % hoặc bias lệch quá 5 cm so với cả nhóm.
Lắp theo docs/HARDWARE_INSTALLATION.md mục 5, không khoan. Ghi cho từng slot: x_mm, y_mm theo hệ toạ độ của vehicle_profile.h (gốc là tâm hình chữ nhật thân xe nhìn từ trên; x dương sang phải, y dương về đầu xe); hướng búp theo quy ước LVGL (0 là phải, 90 là đuôi, 180 là trái, 270 là đầu); độ cao so với mặt đất; góc chúc hoặc ngẩng; chiều dài cáp. Chụp ảnh từng vị trí và ảnh tổng thể.
Cập nhật hồ sơ xe: nếu là EX8, thay các giá trị PLACEHOLDER trong vehicle_profile.c (cab_length_mm, front_axle_mm, 6 vị trí và góc cảm biến). Xe khác: thêm hồ sơ mới với id mới, không đổi id cũ.
Tín hiệu với cáp dài: tấm chuẩn tại 100 cm trước từng cảm biến, 30 s; so tỷ lệ reject với trên bàn.
Phản xạ mặt đường: xe đỗ, xung quanh trống, 10 phút; đếm mẫu hợp lệ từ 100 cm trở xuống của từng cảm biến (kỳ vọng 0). Nếu có: chỉnh độ cao hoặc góc, ghi số trước và sau. Liên quan https://kcnumt.atlassian.net/browse/DMXT-56#icft=DMXT-56.
Nhiễu chéo: đặt tấm chuẩn tại 50 cm trước lần lượt từng cảm biến, 30 s mỗi lần; 5 cảm biến còn lại không được báo vật trong 100 cm; đếm số mẫu vi phạm.
Nhịp quét: log dòng LOOP của https://kcnumt.atlassian.net/browse/DMXT-82#icft=DMXT-82 trong 5 phút ở cảnh thoáng và 5 phút khi mọi cảm biến đều có vật; báo p50 và p95 chu kỳ lấy mẫu.
Radio trên xe: màn hình trong cabin, sensor-node ở vị trí lắp thật; chạy lượt A1 của docs/LATENCY_TEST.md 5 phút; báo tỷ lệ nhận và RTT chia 2, so với 99,83 % trên bàn.
Nguồn: ghi cách cấp nguồn và dòng tiêu thụ của từng board.
Hoàn thành khi:
docs/logs/VEHICLE_INSTALL_LOG.md có bảng vị trí, ảnh, và số liệu của mục 4 đến 8.
Hồ sơ xe đã cập nhật; lệnh sau pass:
cmake -S firmware/waveshare-screen/host_sim -B build/host_sim && cmake --build build/host_sim && ctest --test-dir build/host_sim
Ghi chú: Cần xe (https://kcnumt.atlassian.net/browse/DMXT-78#icft=DMXT-78, https://kcnumt.atlassian.net/browse/DMXT-76#icft=DMXT-76). Mục 7 cần probe của https://kcnumt.atlassian.net/browse/DMXT-82#icft=DMXT-82. Ước lượng 1,5 ngày. Hạn đề xuất: 10/01/2027.

## [DMXT-83](https://kcnumt.atlassian.net/browse/DMXT-83) — Đo độ trễ vật lý: vật vào vùng đến còi và màn hình (video 240 hình/giây), lập bảng ngân sách độ trễ

Ưu tiên Jira: Highest.

Hiện trạng: Reviewer 1 yêu cầu đo từ lúc vật vào vùng cảnh báo đến lúc còi kêu và đến lúc màn hình hiện cảnh báo. Nhóm chỉ có số đo tính từ mẫu đo đến lúc màn hình nhận gói (https://kcnumt.atlassian.net/browse/DMXT-57#icft=DMXT-57), chưa có số tính từ sự kiện vật lý.
Bố trí:
Điện thoại quay 240 hình/giây trên chân máy; ghi tốc độ thật từ metadata. Một khung hình phải thấy cùng lúc: vật và vạch mốc; LED báo còi (LED và điện trở 330 Ω mắc song song chân BUZZER_PIN, GPIO11); banner OVERALL trên màn hình.
Vật bật lên: tấm phẳng từ 30×30 cm gắn bản lề, nằm ngoài búp, bật dựng đứng tại khoảng cách cố định (25 cm cho DANGER, 80 cm cho CAUTION). Thời gian bật không quá 3 khung hình.
Mốc: t0 là khung hình đầu tiên tấm đã vào trục búp (đánh dấu trục bằng băng dính); t_buz là khung đầu tiên LED sáng; t_disp là khung đầu tiên có ít nhất một nửa diện tích banner đã đổi.
Điều kiện đo (ít nhất 30 lần mỗi ô; riêng V5 ít nhất 20 lần):
Mã | Điều kiện |
V1 | DANGER tại 25 cm, có nền ổn định (tường khoảng 2 m) |
V2 | DANGER tại 25 cm, cảnh thoáng |
V3 | CAUTION tại 80 cm, có nền |
V4 | CAUTION tại 80 cm, cảnh thoáng |
V5 | Nhả: rút tấm khỏi 25 cm (nền tường), đo đến lúc còi tắt và banner SAFE |
Chạy với firmware main hiện tại và với firmware sau DMXT-81; tối thiểu V2 và V4 cho cả hai. Cấu hình cuối cắm đủ 6 cảm biến. Chạy probe của https://kcnumt.atlassian.net/browse/DMXT-82#icft=DMXT-82 đồng thời.
Phân tích:
Mỗi điều kiện một file CSV trong data/latency/ với các cột trial, f0, f_buz, f_disp, fps, ghi chú; script tính n, min, p50, p95, max theo ms. Sai số mỗi mốc là 1 khung hình, khoảng 4,2 ms.
Đối chiếu: video (t0 đến còi) trừ probe (RD đến BUZ) bằng khoảng chờ lấy mẫu; kỳ vọng nằm trong khoảng từ 0 đến một chu kỳ quét.
Bảng ngân sách độ trễ cho bài báo, p50 và p95, cho đường có nền và đường cảnh thoáng, gồm các cột: chờ lấy mẫu, xác nhận bộ lọc, task còi, radio, dispatch UI, vẽ và tấm nền, tổng đến còi, tổng đến màn hình. Ghi rõ 106 ms cũ ứng với đoạn nào.
Hoàn thành khi:
Đủ số lần cho V1 đến V5; bảng trong docs/logs/ALERT_LATENCY_LOG.md; cập nhật docs/PROGRESS.md.
Bảng ngân sách độ trễ sẵn sàng đưa vào bài (https://kcnumt.atlassian.net/browse/DMXT-71#icft=DMXT-71).
Ghi chú: Mục tiêu nội bộ đề xuất, GVHD duyệt, không đạt vẫn báo số thật: sau https://kcnumt.atlassian.net/browse/DMXT-81#icft=DMXT-81, p95 từ t0 đến còi không quá 300 ms và đến màn hình không quá 400 ms ở V1 đến V4. Nếu bài mô tả giọng nói thay còi (https://kcnumt.atlassian.net/browse/DMXT-70#icft=DMXT-70) thì đo thêm mốc mẫu âm thanh đầu tiên. Tuỳ chọn: công tắc hành trình hoặc cảm biến hồng ngoại tại vạch, nối một GPIO trống để lấy t0 tự động; tránh các chân trong thresholds.h, GPIO 19, 20, 26 đến 32, 47, 48, và GPIO 1, 2, 12 (nhánh khuong dùng cho I2S). Ước lượng 1,5 ngày. Hạn đề xuất: 11/01/2027.

## [DMXT-82](https://kcnumt.atlassian.net/browse/DMXT-82) — Probe độ trễ cảnh báo đầu–cuối trên 2 board và công cụ phân tích

Ưu tiên Jira: High.

Hiện trạng: Reviewer 1 nêu: 106 ms (p95) kết thúc ở lúc nhận gói. Đúng: cờ TBS_LATENCY_PROBE (https://kcnumt.atlassian.net/browse/DMXT-57#icft=DMXT-57) chỉ đo đoạn radio và tuổi mẫu. Chưa có mốc thời gian cho bộ lọc, task còi (poll 20 ms), dispatch UI 50 ms (waveshare-screen/src/main.c:159) và lúc màn hình vẽ xong.
Thiết kế:
Cờ mới TBS_ALERT_PROBE=1. Env sensor-node yolo_uno_alertprobe (kế thừa yolo_uno_latency để có RTT), env màn hình yolo_uno_alertprobe. Firmware thường không đổi hành vi và không chứa chuỗi của probe (kiểm bằng cách tìm chuỗi trong firmware.elf, như đã làm với LAT).
Probe chỉ thêm mốc thời gian và log: không in trong ISR, không đổi thứ tự xử lý; ghi vào hàng đợi rồi in ở task khác.
Mốc thời gian lấy bằng esp_timer, đơn vị micro giây. Định dạng dòng log:
sensor-node:
AL RD s=<i> t=<us> cls=<V|B|N|O|K> raw=<cm>
AL OUT s=<i> t=<us> zone=<n> d=<cm>
AL BUZ t=<us> st=<OFF|BEEP|CONT>
AL TX seq=<n> t=<us> zone=<n>
AL LOOP dt=<us>

man hinh:
AL: RX seq=<n> t=<us> zone=<n>
AL: UI seq=<n> t=<us> zone=<n>
AL: FLUSH t=<us>
Ý nghĩa từng dòng:
RD: khi vùng của mẫu thô (SAFE, CAUTION, DANGER hoặc không hợp lệ) đổi so với mẫu trước của cùng cảm biến; mốc là lúc readOnce() trả về.
OUT: khi vùng của đầu ra đã lọc (giá trị ghi vào shared_state) đổi.
BUZ: ngay sau tone() hoặc noTone() khi còi đổi trạng thái.
TX: gói ESP-NOW đầu tiên mang vùng tệ nhất mới.
LOOP: mỗi vòng sensorTask, thời gian vòng vừa xong.
RX: khi vùng tệ nhất của gói vừa nhận khác gói trước.
UI: trong evaluate_hazard(), ngay sau khi đặt chữ banner.
FLUSH: lần vẽ xong đầu tiên sau dòng UI (ghi rõ dùng sự kiện nào của LVGL hoặc adapter).
Hai board dùng hai đồng hồ, nên không trừ chéo mốc thời gian. Tổng bằng (TX trừ RD) trên sensor-node, cộng ESP-NOW một chiều của đúng seq (RTT chia 2, đã có), cộng (FLUSH trừ RX) trên màn hình; ghép theo seq.
Công cụ: mở rộng tools/latency/measure_latency.py (thêm loại sự kiện và lệnh alert) hoặc file mới cùng thư mục dùng lại phần parse và percentile. Xuất CSV sự kiện và bảng n, min, p50, p95, p99, max cho từng đoạn: RD đến OUT (bộ lọc), OUT đến BUZ, OUT đến TX, radio, RX đến UI, UI đến FLUSH, và tổng RD đến BUZ, RD đến FLUSH; thêm thống kê LOOP.
Hoàn thành khi:
Build SUCCESS: sensor-node yolo_uno, yolo_uno_coreiot, yolo_uno_latency, yolo_uno_alertprobe; màn hình yolo_uno, yolo_uno_latency, yolo_uno_alertprobe.
Lệnh sau pass, có test cho log tổng hợp (gồm seq tràn 16 bit và dòng log bị rớt):
python -m pytest tools/latency -q
Một lượt thử 60 s trên board có đủ 8 loại dòng; CSV lưu ở data/latency/.
docs/LATENCY_TEST.md có thêm mục độ trễ cảnh báo; log ở docs/logs/ALERT_LATENCY_LOG.md.
Ghi chú: Probe bắt đầu từ mẫu đầu tiên thấy vật: không thấy khoảng chờ lấy mẫu (từ 0 đến một chu kỳ quét) và không thấy thời gian tấm nền hiển thị. Hai phần đó đo bằng video ở DMXT-83; phải ghi giới hạn này trong tài liệu. Không phụ thuộc issue nào, bắt đầu ngay; rebase sau khi https://kcnumt.atlassian.net/browse/DMXT-80#icft=DMXT-80 và https://kcnumt.atlassian.net/browse/DMXT-81#icft=DMXT-81 vào main. Ước lượng 2 ngày. Hạn đề xuất: 05/01/2027.

## [DMXT-81](https://kcnumt.atlassian.net/browse/DMXT-81) — Firmware: phát hiện lần đầu từ cảnh thoáng (nhịp đọc, health, khởi tạo bộ lọc)

Ưu tiên Jira: Highest.

Hiện trạng: Reviewer 1 yêu cầu độ trễ tính từ lúc vật vào vùng cảnh báo, gồm cả trễ bộ lọc. Đọc code trên main (chưa đo) thấy ba vấn đề:
P1: mẫu lỗi liên tiếp (timeout hoặc ngoài dải) dẫn tới DISCONNECTED (main.cpp:226–239), và cảm biến DISCONNECTED chỉ được đọc 1 lần mỗi 10 chu kỳ (main.cpp:188). Cảnh thoáng trông giống hệt rút dây, nên trên xe ngoài trời phần lớn cảm biến sẽ chạy ở khoảng 1 lần đọc mỗi giây, và màn hình hiện SENSOR FAULT thường trực.
P2: khi chưa có giá trị ổn định, đường nhanh vào không chạy (distance_filter.cpp:283); cần 5 mẫu tạo cụm trong dung sai (lớn hơn trong hai giá trị 8 cm và 8 %). Vật đang chuyển động có thể không tạo được cụm và bị trễ thêm.
P3: đọc tuần tự; mỗi lần không có echo chặn khoảng 41 ms (ECHO_TIMEOUT_US 40000), nên 6 cảm biến ở cảnh thoáng cần khoảng 250 ms mỗi vòng, lớn hơn MEASURE_INTERVAL_MS (100 ms).
Ước tính xấu nhất hiện tại: hơn 1,4 s từ lúc vật vào vùng đến lúc còi kêu. Con số 106 ms trong abstract không gồm đường này. Liên quan https://kcnumt.atlassian.net/browse/DMXT-47#icft=DMXT-47 (cân chỉnh độ trễ bộ lọc cho vật chuyển động).
Việc cần làm:
Đo trước, bắt buộc: với firmware main hiện tại và probe của DMXT-82, cho vật xuất hiện tại 80 cm và 25 cm trong cảnh thoáng, đo thời gian đến khi còi kêu; ít nhất 30 lần mỗi điều kiện, với 1 và với 6 cảm biến cắm; kèm phân bố khoảng thời gian giữa hai lần đọc của cùng một cảm biến. Lưu làm số trước khi sửa.
Health: cảm biến còn sống nhưng không có echo trong dải là SENSOR_HEALTH_OUT_OF_RANGE: vẫn đọc mỗi chu kỳ, không hiện lỗi. DISCONNECTED chỉ khi có dấu hiệu rút dây theo câu Q3 của https://kcnumt.atlassian.net/browse/DMXT-79#icft=DMXT-79. Nếu Q3 cho thấy không phân biệt được tại chân GPIO: coi là OUT_OF_RANGE, bỏ chế độ 1 lần mỗi giây, và ghi rõ giới hạn là không phát hiện được rút dây khi cảnh thoáng.
Nhịp quét: đo và công bố chu kỳ lấy mẫu thực tế của từng cảm biến khi 6 cảm biến cùng chạy; mục tiêu p95 không quá 150 ms ở cảnh thoáng. Được phép: rút ECHO_TIMEOUT_US về đúng tầm cần (500 cm tương ứng khoảng 29 ms khứ hồi); giảm MAX_DISTANCE_CM nếu GVHD đồng ý; kích đồng thời các cảm biến quay ngược hướng nhau nếu DMXT-84 xác nhận không nhiễu chéo.
Khởi tạo nhanh trong vùng cảnh báo: khi chưa có giá trị ổn định, FILTER_ACQUIRE_NEAR_SAMPLES (mặc định 2) mẫu VALID liên tiếp, nhất quán và không quá SENSOR_CAUTION_CM thì có đầu ra ngay. Ngoài 100 cm giữ 5 mẫu như cũ.
Đo lại như bước 1 để có bảng trước và sau.
Test native tối thiểu:
Bộ lọc rỗng, hai mẫu 80 và 82: có đầu ra sau mẫu thứ hai. Một mẫu 80 lẻ rồi NO_ECHO: không có đầu ra.
Vật tiến 1,5 m/s (120, 105, 90, 75): báo CAUTION chậm nhất ở mẫu thứ hai nằm trong vùng.
Hàm thuần phân loại health: chuỗi NO_ECHO dài cho ra OUT_OF_RANGE; chuỗi rút dây cho ra DISCONNECTED sau SENSOR_FAULT_CONSECUTIVE_MISS.
19 test cũ vẫn pass, đặc biệt nhóm echo ảo (release_ignores_isolated_far_echoes, near_target_with_ghost_echoes_stays_near).
Hoàn thành khi:
Các lệnh build và test như ở https://kcnumt.atlassian.net/browse/DMXT-80#icft=DMXT-80 đều pass.
docs/logs/FIRST_DETECTION_LOG.md có bảng trước và sau: trễ đến còi, chu kỳ lấy mẫu p50 và p95.
6 cảm biến hướng ra cảnh thoáng 10 phút: màn hình không hiện SENSOR FAULT (ảnh và log). Rút dây thật vẫn báo lỗi nếu Q3 cho phép.
Mọi tham số mới nằm ở firmware/shared/thresholds.h; PR vào main, CI xanh.
Ghi chú: Khởi tạo bằng 2 mẫu có thể tăng báo nhầm do cặp echo ảo gần; phải đo ở DMXT-87 (phần F2). Làm sau https://kcnumt.atlassian.net/browse/DMXT-80#icft=DMXT-80 vì sửa cùng vùng code. Ước lượng 3 ngày. Hạn đề xuất: 09/01/2027.

## [DMXT-80](https://kcnumt.atlassian.net/browse/DMXT-80) — Firmware: giữ DANGER khi vật vào vùng mù gần (near-field hold) và test native

Ưu tiên Jira: Highest.

Hiện trạng: Reviewer 1 nêu: vật vào vùng mù siêu âm thì còi tắt. Đúng với code trên main (commit 344cbba): mẫu dưới MIN_DISTANCE_CM (15 cm) bị coi là lỗi (ultrasonic_sensor.cpp:97); sau 2 lần lỗi liên tiếp khi vật đang gần, cảm biến bị đánh dấu DISCONNECTED (main.cpp:226–239); còi tắt vì không còn giá trị hợp lệ (buzzer.cpp:45); màn hình chuyển sang SAFE kèm SENSOR FAULT. Abstract nhắc tới bản sửa giữ DANGER, nhưng không nhánh nào (main, khuong, nguyen) có bản sửa này (xem https://kcnumt.atlassian.net/browse/DMXT-74#icft=DMXT-74). Vật tiến nhanh còn có thể đi thẳng từ ngoài 30 cm vào vùng mù trước khi đầu ra bộ lọc kịp xuống 30 cm, nên điều kiện giữ không được chỉ dựa vào việc đầu ra đang là DANGER.
Yêu cầu bắt buộc:
M1, module thuần: near_hold.h và near_hold.cpp, không phụ thuộc Arduino hay FreeRTOS, mỗi cảm biến một instance, chạy được trong env native (thêm vào build_src_filter và test_filter). Không làm main.cpp dài thêm (đang 525 dòng, vượt R7).
M2, phân loại lần đọc: thêm enum vào SensorReading gồm VALID, BELOW_MIN (có xung, dưới MIN_DISTANCE_CM), NO_ECHO (timeout), OVER_MAX, ECHO_STUCK. Không so sánh chuỗi reading.error.
M3, vào HOLD khi một trong hai điều kiện:
E1: NEAR_HOLD_ENTER_BELOW_MIN (mặc định 2) mẫu BELOW_MIN liên tiếp, bất kể trạng thái trước đó.
E2: đang armed rồi có NEAR_HOLD_ENTER_MISS (mặc định 2) mẫu không hợp lệ liên tiếp. Armed nghĩa là 2 mẫu VALID gần nhất liên tiếp nhau, đều không quá NEAR_HOLD_ARM_CM (mặc định 40), lệch nhau không quá FILTER_BASE_CLUSTER_TOLERANCE_CM, và chưa cũ quá NEAR_HOLD_ARM_WINDOW_MS (mặc định 500). Một mẫu gần lẻ không được arm.
M4, trong HOLD: slot phát valid = 1, khoảng cách bằng NEAR_HOLD_REPORT_CM (bằng MIN_DISTANCE_CM), health bằng SENSOR_HEALTH_NEAR_HOLD (giá trị mới, thêm ở cuối enum để không đổi số cũ). Kết quả: còi kêu liên tục, màn hình DANGER, không hiện SENSOR FAULT. Quy tắc ngắt nhanh ở main.cpp:226–239 không áp dụng khi đang armed hoặc HOLD.
M5, thoát HOLD chỉ khi có bằng chứng:
X1, thấy lại vật: 2 mẫu VALID liên tiếp lệch nhau trong dung sai cụm và không quá SENSOR_CAUTION_CM. Trả quyền cho DistanceFilter, khởi tạo từ 2 mẫu đó; mức cảnh báo theo khoảng cách thật.
X2, nền xa ổn định: FILTER_RELEASE_CONFIRM_SAMPLES (5) mẫu VALID liên tiếp đều lớn hơn SENSOR_CAUTION_CM và nhất quán với nhau (lớn nhất trừ nhỏ nhất không quá dung sai cụm). Đầu ra bằng mẫu gần nhất trong số đó. Mẫu xa rời rạc hoặc không nhất quán, kiểu 190, 247, 498 cm, không làm thoát.
X3, chỉ toàn mẫu không hợp lệ: phụ thuộc câu Q2 của https://kcnumt.atlassian.net/browse/DMXT-79#icft=DMXT-79. Nếu phân biệt được vùng mù với cảnh thoáng: thoát sau NEAR_HOLD_CLEAR_SAMPLES mẫu thoáng liên tiếp. Nếu không phân biệt được: giữ tối đa NEAR_HOLD_MAX_MS (đề xuất 5000), sau đó chuyển slot sang DISCONNECTED, màn hình hiện SENSOR FAULT, còi tắt; đây là giới hạn phải nêu trong bài. GVHD duyệt phương án và giá trị trước khi merge.
M6: lệnh MUTE từ màn hình vẫn có hiệu lực trong HOLD.
M7: mọi hằng số ở firmware/shared/thresholds.h, kèm TBS_STATIC_ASSERT: NEAR_HOLD_ARM_CM không nhỏ hơn SENSOR_DANGER_CM, NEAR_HOLD_REPORT_CM không lớn hơn SENSOR_DANGER_CM, các số đếm từ 2 trở lên.
M8: log một dòng mỗi lần đổi trạng thái, theo mẫu:
[S<i>] NEAR_HOLD enter reason=<E1|E2>
[S<i>] NEAR_HOLD exit reason=<X1|X2|X3> held_ms=<n>
M9, màn hình: SENSOR_HEALTH_NEAR_HOLD không phải lỗi (hazard_has_sensor_fault trả false) và được tính vào vùng tệ nhất. Nên có: nhãn slot hiện dấu nhỏ hơn 15 thay cho số 15 cm, kèm test host_sim.
M10, MQTT và CoreIoT: giữ nguyên các trường; trong HOLD giá trị khoảng cách của slot bằng NEAR_HOLD_REPORT_CM.
Test native tối thiểu:
Tiến chậm 60 xuống 16 cm rồi 20 mẫu BELOW_MIN: vào HOLD sau 2 mẫu, đầu ra DANGER liên tục, không mẫu nào valid = 0.
Tiến nhanh (80, 55, rồi BELOW_MIN 2 lần): vào HOLD theo E1 dù đầu ra bộ lọc chưa xuống 30.
Armed rồi NO_ECHO 2 lần: vào HOLD theo E2. Không armed rồi NO_ECHO: không HOLD.
Một mẫu gần lẻ (25 cm) rồi NO_ECHO: không HOLD.
Đang HOLD, xen echo ảo xa rời rạc (190, NO_ECHO, 247, 498, BELOW_MIN): vẫn HOLD.
Lùi dọc trục (BELOW_MIN rồi 16, 18, 22, 30, 45, 70, 110, 150): thoát theo X1; DANGER, CAUTION, SAFE đúng thứ tự; không có đoạn valid = 0 ở giữa.
Vật biến mất, nền 200 cm ổn định: thoát theo X2 sau đúng 5 mẫu, đầu ra khoảng 200.
X3 theo phương án đã chọn: đúng số mẫu hoặc đúng thời gian.
Không hồi quy: đang đo xa ổn định (200 cm) rồi rút dây thì DISCONNECTED sau SENSOR_FAULT_CONSECUTIVE_MISS như cũ.
MUTE không làm đổi trạng thái HOLD.
Hoàn thành khi:
Các lệnh sau đều pass (19 test native cũ và các test mới):
cd firmware/sensor-node && pio test -e native
cd firmware/sensor-node && pio run -e yolo_uno -e yolo_uno_coreiot
cd firmware/waveshare-screen && pio run -e yolo_uno
cmake -S firmware/waveshare-screen/host_sim -B build/host_sim && cmake --build build/host_sim && ctest --test-dir build/host_sim
python tools/guard/arch_guard.py
python tools/guard/scan_secrets.py
python tools/guard/check_rulechain_thresholds.py
python -m pytest tools/guard/test_guard.py -q
docs/logs/NEAR_FIELD_HOLD_LOG.md mô tả quy tắc cuối cùng và giá trị tham số.
Sửa mô tả còi đã cũ ở docs/HARDWARE_INSTALLATION.md (dòng 112) và docs/TEST_PROTOCOL.md mục 2.3: hai chỗ này ghi WARNING dưới 50 cm và DANGER dưới 20 cm; thực tế là CAUTION từ 100 cm trở xuống bíp 120 ms mỗi 1 s, DANGER từ 30 cm trở xuống kêu liên tục.
PR vào main, CI xanh. Sau đó nghiệm thu trên board ở https://kcnumt.atlassian.net/browse/DMXT-74#icft=DMXT-74.
Ghi chú: Quy tắc trên là đề xuất; phải đối chiếu với câu mô tả trong abstract đã nộp (https://kcnumt.atlassian.net/browse/DMXT-78#icft=DMXT-78). Issue này sửa cùng vùng code với DMXT-81 (sensorTask), nên làm nối tiếp, cùng người hoặc cùng nhánh. Ước lượng 2 đến 3 ngày. Hạn đề xuất: 07/01/2027.

## [DMXT-79](https://kcnumt.atlassian.net/browse/DMXT-79) — Đo đặc tính JSN-SR04T ở vùng gần 0–30 cm, cảnh thoáng và khi rút dây

Ưu tiên Jira: Highest.

Hiện trạng: Firmware giữ DANGER (DMXT-80) và firmware phân biệt cảnh thoáng với rút dây (DMXT-81) cần biết cảm biến thật trả về gì, nhưng chưa có số liệu. Log ngày 03/10 (docs/logs/SENSOR_NODE_RELEASE_CONFIRM_LOG.md) chỉ gợi ý rằng vật ở sát vùng mù, khoảng 22,6 cm, sinh echo ảo ở 190, 247 và 498 cm.
Chuẩn bị: Sensor-node chạy env yolo_uno_accuracy: mỗi lần đọc in một dòng ACC, kể cả mẫu bị loại, có pulse, calc và rej. Bố trí theo docs/ACCURACY_TEST.md mục 2. Ghi bằng tools/accuracy/measure_accuracy.py (lệnh record, tag near). Kiểm tra CSV có giữ mẫu bị loại kèm pulse và lý do; nếu thiếu thì bổ sung công cụ và giữ pytest xanh.
Các phép đo:
Mã | Nội dung | Chi tiết |
A | Vùng gần, vật đứng yên | Vật tại 30, 25, 20, 15, 10, 5 và 2 cm, đo từ mặt đầu dò. Ba loại vật: tấm phẳng từ 30×30 cm, ống PVC Ø 90–110 mm, chân người mặc quần. 30 s mỗi ô. Lặp trên 2 module cảm biến khác nhau |
B | Chuyển tiếp | Đưa tấm phẳng chậm, khoảng 5 cm/s, từ 40 cm vào 2 cm rồi ra lại 40 cm, 5 lần. Ghi khoảng cách mà mẫu hợp lệ mất đi và xuất hiện lại |
C | Cảnh thoáng | Cảm biến hướng ra khoảng trống, không vật trong 6 m, 5 phút |
D | Rút dây | Rút riêng từng dây Echo, Trig, 5 V; 1 phút mỗi loại |
E | Nhiễu chéo sơ bộ | Cắm đủ 6 cảm biến trên bàn, hướng ra các phía khác nhau, cảnh thoáng 5 phút |
Với mỗi ô, báo tỷ lệ từng loại kết quả đọc: hợp lệ (kèm phân bố giá trị), duoi vung do (kèm pulse), timeout (pulse=0), vuot pham vi, Echo bi giu HIGH; và tỷ lệ echo ảo, tức mẫu hợp lệ lệch khỏi mốc quá 15 cm.
Hoàn thành khi:
Có đủ bảng A đến E trong docs/logs/NEARFIELD_CHARACTERIZATION_LOG.md, dữ liệu thô ở data/nearfield/.
Trả lời bằng số liệu 4 câu:
Q1: Vật ở dưới 15 cm thì cảm biến trả về gì, theo từng loại vật?
Q2: Có dấu hiệu nào phân biệt vật trong vùng mù với cảnh thoáng không?
Q3: Có phân biệt được cảnh thoáng với rút dây ngay tại chân GPIO không (có xung hay không có xung)?
Q4: Mẫu duoi vung do có tự xuất hiện khi không có vật gần không (nhiễu, nhiễu chéo), tần suất bao nhiêu?
Lệnh sau pass:
python -m pytest tools/accuracy -q
Comment tóm tắt Q1 đến Q4 trên issue này và báo người làm DMXT-80, DMXT-81.
Ghi chú: Ước lượng 1 ngày. Hạn đề xuất: 04/01/2027. Chỉ cần 1 sensor-node và cảm biến, không cần xe.

## [DMXT-78](https://kcnumt.atlassian.net/browse/DMXT-78) — Chốt hạn nộp bản thảo SAS 2027 trên EDAS, mượn xe tải và phân công

Ưu tiên Jira: Highest.

Hiện trạng: Abstract EDAS #1571367006 đã được nhận; bản thảo đầy đủ sẽ được phản biện lại. Reviewer 1 đề nghị Reject với 3 yêu cầu: thử đủ 6 cảm biến trên xe đứng yên; đo độ trễ từ lúc vật vào vùng đến còi và đến màn hình; kiểm chứng giữ DANGER ở vùng mù gần. Reviewer 2 đề nghị Revision với 2 yêu cầu: abstract ngắn gọn hơn; làm rõ cách xử lý báo nhầm. https://kcnumt.atlassian.net/browse/DMXT-71#icft=DMXT-71 đang ghi hạn 20/12/2026, trong khi trang sensorapps.org (đọc ngày 31/12/2026) ghi hạn nộp bản sửa 20/01/2027, bản cuối và đăng ký tác giả 01/02/2027. Nhóm chưa có xe tải (https://kcnumt.atlassian.net/browse/DMXT-76#icft=DMXT-76).
Hoàn thành khi:
Ghi lại hạn nộp bản thảo đầy đủ đúng theo EDAS (kèm ảnh chụp), và EDAS có cho đổi tiêu đề hoặc danh sách tác giả hay không. Hai trang chính thức của hội nghị lệch nhau ở các mốc khác, nên chỉ tin EDAS.
Abstract đã nộp có trong repo tại docs/paper/sas2027/abstract_submitted.md, kèm danh sách mọi khẳng định có số hoặc mô tả cơ chế, đặc biệt câu về bản sửa giữ DANGER. Issue firmware giữ DANGER phải khớp mô tả này, hoặc bài nêu rõ chỗ khác.
Chốt xe (ưu tiên Hyundai New Mighty EX8 vì đã có hồ sơ xe), ngày và địa điểm: 1 ngày lắp, 1 ngày thử, 1 ngày dự phòng; mặt bằng phẳng, trống ít nhất 5 m quanh xe; được gắn cảm biến bằng kẹp, nam châm hoặc băng keo, không khoan.
Đủ thiết bị theo bảng dưới.
Mỗi issue đang chặn https://kcnumt.atlassian.net/browse/DMXT-71#icft=DMXT-71 có người phụ trách và ngày xong.
Thiết bị | Số lượng | Ghi chú |
Cảm biến JSN-SR04T | 6 và 2 dự phòng | CHECKLIST T0.4 ghi 1 module hỏng |
Cáp nối dài cảm biến | 6 | Theo vị trí lắp trên xe |
Nguồn 5 V | 2 | Đổi nguồn 12 V sang 5 V hoặc pin dự phòng |
Điện thoại quay 240 hình/giây và chân máy | 1 | Đo độ trễ |
LED và điện trở 330 Ω | 1 | Báo trạng thái còi trong video |
Ống PVC Ø 90–110 mm, cao từ 1 m | 1 | Mục tiêu chuẩn |
Tấm phẳng cứng từ 30×30 cm | 1 | Mục tiêu chuẩn |
Thước dây, băng dính kẻ vạch, cọc tiêu, chèn bánh | 1 bộ | An toàn và kẻ lưới |
Lịch đề xuất (giả định hạn nộp 20/01/2027):
31/12 đến 04/01: đo đặc tính vùng gần; bắt đầu probe độ trễ và công cụ cho buổi thử trên xe.
03/01 đến 09/01: firmware giữ DANGER, sau đó firmware phát hiện lần đầu từ cảnh thoáng.
08/01 đến 11/01: nghiệm thu giữ DANGER (https://kcnumt.atlassian.net/browse/DMXT-74#icft=DMXT-74), đo độ trễ bằng video, lắp cảm biến lên xe; 11/01 chốt firmware.
12/01 (dự phòng 13/01): buổi thử trên xe.
16/01: bản đầy đủ gửi GVHD. 19/01: nộp EDAS.
Ghi chú: Hiện trạng code và spec gốc của cả đợt nằm ở docs/logs/JIRA_ISSUE_DRAFTS_SAS2027.md trong repo. Nếu thiếu thời gian: không cắt phần giữ DANGER, phần đo độ trễ V1 đến V4 và phần A đến D của buổi thử trên xe. Hạn đề xuất cho issue này: 02/01/2027.

## [DMXT-77](https://kcnumt.atlassian.net/browse/DMXT-77) — Nghiệm thu trên board các tính năng mới chỉ kiểm trên host

Ưu tiên Jira: Medium.

Hiện trạng: Các tính năng sau đã xong và có test trên PC (host_sim, ctest) nhưng chưa chạy trên board: cảnh báo xe cắt ngang có trạng thái (T2.3, DMXT-42); lưu hồ sơ xe vào NVS và giữ sau reset (T4.1b, DMXT-67); chỉnh tay cảm biến ghi đè hồ sơ (T4.1c, DMXT-68); nút Calibrate mở trang SETUP (DMXT-51).
Hoàn thành khi: Mỗi tính năng có log hoặc ảnh từ board thật:
Banner xe cắt ngang hiện khi có xe cắt ngang và tự tắt sau thời gian giữ.
Hồ sơ đã chọn và phần chỉnh tay còn nguyên sau khi rút nguồn.
Nút Calibrate mở đúng trang SETUP.
Ghi chú: Làm cùng buổi bàn thử với DMXT-44 (mất link, dữ liệu cũ, buzzer).

## [DMXT-76](https://kcnumt.atlassian.net/browse/DMXT-76) — Buổi thử trên xe tải EX8: gom các phép đo cần xe

Ưu tiên Jira: Medium.

Hiện trạng: Nhóm chưa có xe tải nên các việc sau đều đang chờ: độ trễ đo trên xe cho bài báo; DMXT-56 (tầm, phản xạ mặt đường, góc búp); kích thước thật của EX8 cho hồ sơ xe (cabin, phần nhô trước, vị trí và góc 6 cảm biến vẫn là placeholder); mức nghe giọng nói trong cabin; dữ liệu thật có gán nhãn cho DMXT-39, DMXT-59 và DMXT-47.
Hoàn thành khi:
Đo độ trễ ESP-NOW và đầu–cuối khi đã lắp trên xe (khoảng cách và vật cản thật).
Đo xong DMXT-56 theo mẫu trong docs/TEST_PROTOCOL.md.
Có số đo cabin, phần nhô trước, vị trí + góc 6 cảm biến; hồ sơ EX8 đã cập nhật.
Đo mức nghe được của giọng nói tại vị trí tai tài xế khi xe nổ máy.
Ghi được bộ dữ liệu thật (tools/record_telemetry.py) kèm nhãn tình huống.
Ghi chú: GVHD sắp xếp xe. Nên làm trước 20/12 để kịp số liệu cho bản sửa. Chuẩn bị sẵn danh sách để gom trong 1–2 buổi.

## [DMXT-75](https://kcnumt.atlassian.net/browse/DMXT-75) — Ảnh bàn thử và hình bố trí cảm biến nhìn từ trên (cho bài báo)

Ưu tiên Jira: Medium.

Hiện trạng: Bài báo chưa có ảnh bàn thử và hình bố trí 6 cảm biến. docs/CHECKLIST.md (T0.4) cũng ghi repo chưa có ảnh hiện trạng đấu dây, dù DMXT-35 đã đóng.
Hoàn thành khi:
Có ảnh bàn thử (2 board, cảm biến, nguồn) và ảnh đấu dây sensor-node, lưu trong docs/images/.
Có hình bố trí cảm biến nhìn từ trên, dùng số đo thật của hồ sơ xe.
Cả hai hình đã đưa vào bản sửa bài báo.
Ghi chú: Hình bố trí nên vẽ sau buổi thử xe tải để vị trí cảm biến là số đo thật.

## [DMXT-74](https://kcnumt.atlassian.net/browse/DMXT-74) — Nghiệm thu trên board bản sửa giữ DANGER khi vật ở cự ly rất gần

Ưu tiên Jira: Medium.

Hiện trạng: Reviewer 1 của SAS 2027 yêu cầu kiểm chứng bản sửa giữ DANGER trên phần cứng, kể cả việc cảnh báo nhả đúng khi vật rời đi. Ngày 31/12/2026 đã rà các nhánh main, khuong và nguyen: không nhánh nào có bản sửa này, nên phần viết firmware được tách sang DMXT-80. Issue này là phần nghiệm thu trên board sau khi DMXT-80 vào main.
Chuẩn bị: 2 board chạy firmware của DMXT-80 (ghi commit). 1 cảm biến kẹp cố định; vật di chuyển dọc thước có vạch cm. Ghi log serial sensor-node có mốc thời gian PC (các dòng NEAR_HOLD và DIST). Quay video còi (LED mắc song song chân còi) và màn hình.
Bảng thử:
H1. Tiến chậm, khoảng 0,2 m/s, từ 60 vào 5 cm, giữ 10 s; 20 lần mỗi loại vật (tấm phẳng, người). Đạt khi: còi liên tục và banner DANGER suốt thời gian vật trong 30 cm; không có khoảng tắt quá 200 ms; không hiện SENSOR FAULT.
H2. Tiến nhanh, từ 1 m/s trở lên, từ 100 vào dưới 10 cm; 20 lần. Đạt khi: như H1.
H3. Giữ tĩnh 60 s tại 10, 5 và 2 cm; 3 lần mỗi mốc. Đạt khi: DANGER toàn bộ thời gian.
H4. Lùi dọc trục từ 5 ra 150 cm, chậm và nhanh; 20 lần. Đạt khi: DANGER, CAUTION, SAFE đúng thứ tự; đo thời gian từ lúc vật qua vạch 100 cm đến lúc còi tắt hẳn và banner SAFE.
H5. Rút vật sang ngang khỏi vùng mù, nền là tường khoảng 2 m; 20 lần. Đạt khi: nhả về đúng mức của nền; không lần nào kẹt.
H6. Như H5 nhưng nền thoáng (không vật trong 5 m); 20 lần. Đạt khi: đúng hành vi X3 đã chọn ở DMXT-80; không lần nào kẹt vô hạn.
H7. Rút dây Echo khi đang HOLD và khi bình thường; 5 lần mỗi loại. Đạt khi: đúng thiết kế; không DANGER vĩnh viễn.
H8. Cảnh thoáng 30 phút, cắm đủ 6 cảm biến; 1 lần. Báo số lần vào HOLD (kỳ vọng 0).
H9. Bấm MUTE khi đang HOLD; 5 lần. Đạt khi: còi tắt; banner DANGER (MUTED).
Hoàn thành khi:
Mọi dòng H1 đến H9 có số. H1 đến H7 báo dạng k trên n kèm khoảng tin cậy Wilson 95 %; thời gian nhả (H4 đến H6) báo p50, p95, max. Lượt hỏng vẫn ghi lại.
Dữ liệu ở data/nearfield/; ghi nơi lưu video; mục kiểm chứng phần cứng trong docs/logs/NEAR_FIELD_HOLD_LOG.md có bảng dùng cho bài báo (DMXT-71).
Dòng nào không đạt thì mở issue lỗi, liên kết vào đây và báo GVHD.
Ghi chú: Thay cho tiêu chí cũ (đưa vật từ 50 cm vào sát rồi giữ yên; chỉ ra commit chứa bản sửa; test native): phần commit và test native nay thuộc DMXT-80. Lặp lại 10 lần trên xe ở phần D của DMXT-86. Ước lượng 1 ngày. Hạn đề xuất: 10/01/2027.

## [DMXT-73](https://kcnumt.atlassian.net/browse/DMXT-73) — Đo lại độ chính xác 6 mốc với thước laser và nhiệt kế (bổ sung DMXT-55)

Ưu tiên Jira: Medium.

Hiện trạng: DMXT-55 (07/10) đo 6 mốc ở 27 °C: bias −0,8 … −6,6 cm, nhiệt độ giải thích ≈ 57 % sai lệch; mức bù nhiệt (MAE 3,5 → 1,9 cm) mới là ước tính.
Hoàn thành khi:
Đo lại 6 mốc, khoảng cách chuẩn lấy bằng thước laser.
Ghi nhiệt độ không khí cạnh cảm biến ở mỗi lượt.
Báo MAE trước và sau khi bù nhiệt bằng nhiệt độ đo thật; cập nhật log trong docs/logs/.
Ghi chú: Dùng env yolo_uno_accuracy và tools/accuracy/measure_accuracy.py như lần trước.

## [DMXT-72](https://kcnumt.atlassian.net/browse/DMXT-72) — Soak test ≥ 48 h trên nguồn riêng với firmware phát hành (bổ sung DMXT-58)

Ưu tiên Jira: Medium.

Hiện trạng: DMXT-58 chạy được 18,47 h (08/10) trên bản thử nghiệm algotest, 2 board lấy nguồn USB laptop; lượt 24 h bị cắt khi laptop tuột sạc rồi ngủ đông. Có lỗi đã biết Failed to acquire LVGL lock 11 lần / 18,5 h.
Hoàn thành khi:
Chạy ≥ 48 h liên tục trên firmware phát hành (sensor-node yolo_uno_coreiot, màn hình yolo_uno), có giọng nói nếu đã merge.
2 board cấp nguồn riêng (adapter hoặc hub có nguồn); máy ghi log cắm điện, tắt sleep/hibernate.
Đạt 3 tiêu chí như DMXT-58: 0 reset ngoài ý muốn, không mất link > 1500 ms, heap đi ngang.
Kết quả ghi vào docs/logs/ và comment số liệu ở ticket này.
Ghi chú: Bắt đầu sớm nhất vì tốn nhiều ngày. Theo dõi riêng số lần Failed to acquire LVGL lock.


Tiếp tục: [Phụ lục phần 2](DMXT_JIRA_CHI_TIET_PHAN_2.md).
