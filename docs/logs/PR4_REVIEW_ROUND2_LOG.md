# PR4 — sửa các phát hiện review lần 2

Base `f162346`; roadmap `docs/roadmaps/pr4-review-round2.roadmap.json`; chỉ kiểm thử phần mềm.

## Giai đoạn 1

- Lượt không có mẫu hoặc khoảng trống >1000 ms được báo không đủ dữ liệu, không tính vào mẫu số; test thiếu mẫu và khoảng trống. Ngưỡng 1000 ms là ngưỡng chất lượng dữ liệu đề xuất, cần xác nhận nhịp thực tế.
- `python3.12 -m pytest tools/fieldtest -q`: 9 pass.
