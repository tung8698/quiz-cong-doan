# Quiz kiểm tra thao tác công đoạn

Bộ câu hỏi trắc nghiệm cho công nhân dây chuyền: quét QR bằng điện thoại, nhập Mã NV, Cell và chọn tối đa 2 công đoạn (Bắt vít, Cắm HNS/FFC, Checker, Bôi mỡ, Đóng gói). Câu nào sai thì phải làm lại đến khi đúng hết. Kết quả, kèm số lần phải làm lại, được ghi vào Google Sheet.

- `index.html`: trang quiz (tĩnh, chạy trên GitHub Pages)
- `questions.json`: ngân hàng câu hỏi, sinh từ Excel bằng `tools/build_questions.py`
- `apps-script/Code.gs`: Google Apps Script nhận kết quả và ghi vào Sheet
- `tools/make_qr.py`: tạo ảnh QR để in

Xem hướng dẫn triển khai trong [HUONG_DAN.md](HUONG_DAN.md).
