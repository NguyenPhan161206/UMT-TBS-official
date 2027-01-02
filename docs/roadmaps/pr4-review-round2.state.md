# PR4 review round 2 — ledger

Base `f162346`; không flash hoặc đổi trạng thái Jira.

| Bước | Nội dung | Trạng thái | Bằng chứng |
|---|---|---|---|
| 1 | Kiểm tra đủ mẫu cho từng lượt | DONE | pytest fieldtest 9 pass |
| 2 | Tách khoảng cảnh trống | DONE | pytest fieldtest 10 pass |
| 3 | Probe còi đủ chuyển trạng thái | DONE | pytest latency 14; build alertprobe SUCCESS |
| 4 | Test tích hợp sensor task và ACC | DONE | pytest accuracy 10 pass; thêm vào CI |
| 5 | Tổng kiểm phần mềm | DONE | guard OK; 94 pytest; 29 native; 6 build |

## Contracts

Thiếu dữ liệu không suy ra bỏ sót; cảnh có mục tiêu không phải cảnh trống; mốc âm thanh là điều khiển, không phải phép đo vật lý.

## Deviations

- Khi tổng kiểm phát hiện mẫu số bằng 0 vẫn in 0%; giai đoạn 5 sửa thành unavailable và bổ sung assertion.
- Giai đoạn 4 bổ sung bài test vào CI; không cần sửa `sensor_task.cpp`.
- Selfcheck nêu giới hạn chung 400 dòng: `tools/fieldtest/analyze_fieldtest.py` đã có 429 dòng tại base, hiện 451; đây là nợ Python có trước, không tách module ngoài phạm vi. Quy tắc R7 trong hướng dẫn dự án áp dụng cho firmware C/C++/header; `buzzer.cpp` 114 dòng.
