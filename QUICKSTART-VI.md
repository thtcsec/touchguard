# TouchGuard Studio 2.0.0

## Mở ứng dụng

Giải nén toàn bộ ZIP. Trên Windows đã có Python 3.11 và pip, nhấp đúp **Start-TouchGuard.cmd**. Lần đầu cần mạng để cài NumPy và Pillow. Giữ cửa sổ chạy ứng dụng mở. Nếu trình duyệt chưa mở, truy cập http://127.0.0.1:8765/. Dừng bằng Ctrl+C.

## Thử nhận diện

1. Trong **Inspect**, xem ba ví dụ đã lưu hoặc chọn 1–48 ảnh PNG/JPEG từ cùng một lần nhấn của cảm biến DIGIT. Không dùng ảnh chụp vật thể bằng điện thoại. Giới hạn tổng cộng 32 MiB.
2. Nhập tên mẫu rồi chọn **Analyze contact**. PREDICT là chấp nhận nhãn, ABSTAIN là chưa đủ điểm, REACQUIRE là cần lấy lại ảnh vì chất lượng kém.
3. Dùng **Add second contact** để đo lại cùng mẫu. Hai lần được đánh giá riêng. Bấm **HTML report** để tải báo cáo có thể in hoặc **JSON** để dùng với phần mềm khác.
4. **History** giữ tối đa 50 kết quả trong bộ nhớ khi máy chủ chạy. Tải báo cáo cần lưu trước khi tắt. **Models** hiển thị mô hình và kết quả đánh giá. **Batch replay** dùng dữ liệu ghi sẵn, không áp dụng lên ảnh vừa tải.

Điểm số không phải xác suất dự đoán đúng. Trên 362 lượt đánh giá, mô hình đúng 187 lượt trước khi áp dụng ngưỡng. Không dùng để tự động kết luận an toàn hoặc ra quyết định sản xuất.

Xem hướng dẫn API và cách chạy trên nền tảng khác trong [STUDIO.md](STUDIO.md).
