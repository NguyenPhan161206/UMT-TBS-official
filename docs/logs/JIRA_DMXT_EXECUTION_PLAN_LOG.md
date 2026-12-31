# Jira DMXT — Lập kế hoạch thực thi

- Ngày: 2026-12-31. Mục tiêu: đối chiếu Jira và repo, lập kế hoạch ưu tiên có phụ thuộc, hướng dẫn và cách kiểm chứng.
- Nguồn: 42 issue DMXT chưa Done qua Jira CLI; repo nhánh `khuong`, HEAD `e2051f5`; CONSTITUTION, CONTRIBUTING, PROGRESS, roadmap/ledger, mã và log liên quan. Jira và ledger là ảnh chụp, không tự đổi trạng thái nghiệm thu.
- Đầu ra: `docs/plans/DMXT_KE_HOACH_UU_TIEN.md`, `docs/plans/DMXT_JIRA_CHI_TIET.md`, `docs/plans/DMXT_JIRA_CHI_TIET_PHAN_2.md`, `docs/roadmaps/dmxt-execution.roadmap.json`, `docs/roadmaps/dmxt-execution.state.md`.
- Kiểm tra: đối chiếu 42 mã issue với phụ lục; JSON parse, số bước, ID liên tục, phụ thuộc chỉ về bước trước, 1–3 target mỗi bước; các kiểm tra này PASS. `jsonschema` không có trong Python 3.12 nên chưa xác minh đầy đủ bằng thư viện schema.
- `python3 tools/guard/scan_secrets.py`: PASS; quét riêng các file mới: PASS. Không chạy firmware/build/test phần cứng vì nhiệm vụ chỉ tạo kế hoạch.
- Giới hạn: không xác minh deadline EDAS, thiết bị, quyền admin, cloud, trạng thái thực tế của từng ticket hay số đo mới. Không thay đổi issue Jira hoặc dữ liệu repo đã có trước. Lệnh trong roadmap là kiểm tra dự kiến, không phải kết quả triển khai.
