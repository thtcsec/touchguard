# TouchGuard Studio 2.1.0

1. Tải [gói Studio có sẵn model](https://github.com/thtcsec/touchguard/releases/download/v2.1.0/TouchGuard-Studio-v2.1.0.zip). Giải nén toàn bộ vào thư mục mới. Gói Source code của GitHub chỉ có model cơ sở.
2. Trên Windows có Python 3.11 64-bit, nhấp đúp **Start-TouchGuard.cmd**. Lần đầu cần mạng để cài thư viện. Giữ cửa sổ lệnh mở trong khi dùng. Ứng dụng chạy trên CPU tại http://127.0.0.1:8765 và dùng được ngoại tuyến sau khi cài.
3. Kiểm tra mục **Contact model** có 12 lựa chọn. Dùng **CNN ensemble** cho ảnh đơn hoặc chuỗi. Với **Four-model ensemble** hoặc **Sparsh**, chọn nhiều khung hình khác nhau của cùng một lần nhấn. Chỉ dùng ảnh xúc giác DIGIT. Không dùng ảnh chụp bề mặt bằng điện thoại.
4. Chọn tối đa 48 ảnh PNG/JPEG, cùng kích thước, tổng tối đa 32 MiB. Kiểm tra thứ tự tên tệp rồi bấm **Analyze contact**. Ba ví dụ lưu sẵn chỉ minh họa kết quả của model cơ sở.
5. **PREDICT** đưa ra nhãn, **ABSTAIN** giữ lại nhãn khi điểm thấp, **REACQUIRE** yêu cầu lấy lại ảnh khi chất lượng kém. Điểm số không phải xác suất dự đoán đúng.
6. Dùng **Add second contact** để thêm lần chạm khác của cùng mẫu. Giữ nguyên tên mẫu và model. Có thể xem riêng, lấy trung bình hoặc áp dụng giới hạn thay đổi nhãn. Xem quyết định của cặp ở **Pair decision**. Trong **History**, chọn **Rank contacts** để so sánh thứ tự ưu tiên chạm lại. Đây chỉ là đề xuất.
7. Tải HTML hoặc JSON trước khi đóng. Lịch sử tối đa 50 báo cáo nằm trong bộ nhớ, thao tác xóa lịch sử cũng đặt lại hạn mức. Nhấn Ctrl+C để dừng.

Gói có Sparsh theo [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Xem [nguồn model](MODEL-NOTICES.md) và [hướng dẫn API](STUDIO.md).
