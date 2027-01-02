# Ghi chú phần cứng sensor-node

## Yolo UNO đang sử dụng — chân A5

- Ngày 2027-01-02, người dùng xác nhận lỗ cắm **A5** trên Yolo UNO sensor-node
  đang sử dụng bị hư. Không dùng A5 để nối tín hiệu cho board này.
- Đây là tình trạng của board được người dùng xác nhận, không phải kết luận
  tất cả board Yolo UNO đều có lỗi. Chưa có biên bản đo hoặc ảnh chi tiết trong repo.
- Phương án chuyển BCLK của MAX98357A sang **D1/TX (GPIO43)** đã được chuẩn bị
  và flash ở nhánh `khuong`; phải đối chiếu firmware thực tế trước khi đấu dây.
  Commit firmware này chưa nằm trên `main` tại thời điểm ghi chú.
- Ngắt nguồn trước khi thay dây; tín hiệu D1 và âm thanh qua loa cần được kiểm tra
  trên phần cứng, không suy ra chỉ từ build hoặc log DMA.
