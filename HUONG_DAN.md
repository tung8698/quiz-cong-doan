# Quiz kiểm tra thao tác công đoạn: hướng dẫn triển khai

## Cấu trúc thư mục

```
quiz-app/
├── index.html              # Trang quiz (toàn bộ giao diện + logic)
├── questions.json          # Ngân hàng câu hỏi, sinh tự động từ Excel
├── apps-script/Code.gs     # Script nhận kết quả, ghi vào Google Sheet
├── tools/build_questions.py  # Excel -> questions.json
├── tools/make_qr.py        # Tạo ảnh QR để in
├── tools/load_test.py      # Thử tải: N lượt nộp bài cùng lúc
├── qr_quiz.png             # Ảnh QR đã tạo sẵn
└── data/Total_cau_hoi.xlsx # File Excel gốc
```

## Kiến trúc

```
Điện thoại ──quét QR──▶ GitHub Pages (index.html + questions.json)
                              │  làm bài, chấm điểm ngay trên máy
                              ▼  POST kết quả (JSON)
                     Google Apps Script Web App ──▶ Google Sheet "KetQua"
```

- Không có server riêng. Trang quiz là file tĩnh, phần lưu trữ dùng Google Sheet.
- Mỗi lần nhân viên hoàn thành **một công đoạn** thì ghi **một dòng** vào Sheet.

---

## Bước 1: Tạo Google Sheet và Apps Script

1. Vào Google Drive, tạo một **Google Sheet** mới, đặt tên tuỳ ý (ví dụ "Kết quả quiz công đoạn").
2. Mở menu **Tiện ích mở rộng (Extensions) → Apps Script**.
3. Xoá code mẫu, dán toàn bộ nội dung `apps-script/Code.gs` vào, rồi bấm **Save**.
4. Bấm **Deploy → New deployment**, chọn loại **Web app**:
   - *Execute as*: **Me**
   - *Who has access*: **Anyone** (bắt buộc, vì công nhân không đăng nhập Google)
5. Bấm **Deploy** và cấp quyền khi Google hỏi. Nếu gặp màn "Google hasn't verified this app", chọn *Advanced → Go to … (unsafe)*. Đây là script do chính anh tạo nên an toàn.
6. Copy **Web app URL**, có dạng `https://script.google.com/macros/s/XXXX/exec`.
7. Kiểm tra: mở URL đó trên trình duyệt. Nếu thấy `{"ok":true,"message":"Quiz API đang hoạt động"}` là đạt.

> Mỗi khi sửa `Code.gs`, phải vào **Deploy → Manage deployments → ✏️ → Version: New version → Deploy**. Nếu không làm bước này, URL cũ vẫn chạy code cũ.

## Bước 2: Gắn URL vào trang quiz

Mở `index.html`, tìm dòng sau:

```js
const API_URL = "PASTE_APPS_SCRIPT_URL_HERE";
```

Thay `PASTE_APPS_SCRIPT_URL_HERE` bằng URL vừa copy.

## Bước 3: Đưa trang lên GitHub Pages

1. Tạo một repo mới trên GitHub, ví dụ `quiz-cong-doan`.
2. Upload `index.html` và `questions.json` lên nhánh `main`. Không cần upload `data/` nếu không muốn công khai file Excel.
3. Vào **Settings → Pages → Build and deployment**, chọn *Source: Deploy from a branch*, *Branch: main / (root)*, rồi bấm **Save**.
4. Đợi khoảng 1 phút. Link trang sẽ có dạng `https://<tai-khoan>.github.io/quiz-cong-doan/`.

> Repo **public** thì GitHub Pages miễn phí. Repo **private** thì cần gói GitHub Pro/Team.

## Bước 4: Tạo mã QR để in

```bash
pip install "qrcode[pil]"
```

```bash
python3 tools/make_qr.py https://<tai-khoan>.github.io/quiz-cong-doan/ qr_quiz.png
```

In file `qr_quiz.png` ra dán tại line. Ảnh có sẵn dòng chữ "QUÉT MÃ ĐỂ LÀM BÀI KIỂM TRA" và đường link bên dưới.

## Bước 5: Chạy thử

Quét QR và làm thử một bài. Kiểm tra Google Sheet: tab **KetQua** sẽ tự được tạo, có tiêu đề cột và dòng kết quả đầu tiên.

---

## Dữ liệu lưu trong Sheet "KetQua"

| Cột | Ý nghĩa |
|---|---|
| Thời điểm nộp | Lúc hoàn thành công đoạn (giờ theo múi giờ của Apps Script) |
| Mã nhân viên | Giữ nguyên số 0 ở đầu |
| Cell làm việc | Nhân viên tự nhập |
| Công đoạn | Bắt vít / Cắm HNS/FFC / Checker / Bôi mỡ / Đóng gói |
| Số câu | Tổng số câu của công đoạn |
| **Số lần làm lại** | Số vòng phải làm lại câu sai. Đúng hết ngay lần đầu thì = 0 |
| Số câu sai lần đầu | Số câu sai ở vòng 1, phản ánh mức hiểu bài thực tế |
| Các câu đã từng sai | Ví dụ "Câu 1, Câu 5, Câu 9", đánh số theo file Excel, dùng để thống kê câu nào hay sai |
| Thời gian làm (giây) | Từ lúc bắt đầu đến khi đúng hết |
| Mã phiên | Mã ngẫu nhiên của một lượt làm bài. Hai công đoạn trong cùng một lượt có cùng mã phiên |

Muốn thống kê thì dùng ngay Pivot table hoặc filter của Google Sheets. Muốn lấy file Excel thì chọn **File → Download → .xlsx**.

> Múi giờ: trong Apps Script, vào **Project Settings → Time zone**, chọn `(GMT+07:00) Bangkok/Hanoi/Jakarta`.

## Quy tắc làm bài

1. Nhập Mã NV và Cell, chọn 1 hoặc 2 công đoạn. Khi đã chọn đủ 2, các ô còn lại tự khoá.
2. Mỗi công đoạn làm riêng, theo thứ tự như trong file Excel. Thứ tự câu được xáo ngẫu nhiên mỗi vòng.
3. Phải trả lời hết mới nộp được. Khi nộp, trang chỉ báo số câu sai, **không hiện đáp án**.
4. Có câu sai thì làm lại vòng mới **chỉ gồm các câu sai**, lặp đến khi đúng hết.
5. Thứ tự phương án A/B/C/D **không xáo**, vì có phương án dạng "Cả B & C đúng".

## Các cơ chế an toàn

- **Lỡ tải lại trang hoặc tắt trình duyệt:** tiến độ được lưu trong máy (localStorage), mở lại sẽ làm tiếp đúng chỗ đang dở.
- **Mất mạng hoặc máy chủ quá tải lúc nộp:** kết quả được giữ trong hàng đợi trên điện thoại và **tự gửi lại** sau 3s, 6s, 12s, 24s, 48s, rồi tối đa 60s một lần. Mỗi khoảng chờ được nhân với một hệ số ngẫu nhiên từ 0,5 đến 1,5 để hàng trăm máy không cùng gửi lại một lúc. Trang cũng gửi lại ngay khi có mạng trở lại hoặc khi mở lại tab, và có nút "Gửi lại ngay".
- **Dùng chung điện thoại:** nếu mở trang mà đang có bài làm dở, trang hiện thông báo "Đang tiếp tục bài làm dở của mã NV …". Màn hình làm bài luôn có nút **"Huỷ bài / Đổi người"**. Các công đoạn đã hoàn thành vẫn được giữ kết quả, kể cả khi huỷ.
- **Gửi trùng:** Apps Script bỏ qua nếu cùng Mã phiên và Công đoạn đã có trong Sheet. Việc tìm được thực hiện bằng TextFinder ngay trên máy chủ Google, nên sheet có nhiều dòng vẫn nhanh.
- **Nhiều người ghi cùng lúc:** Apps Script dùng khoá ghi để các lượt ghi xếp hàng, chờ tối đa 30 giây. Hết 30 giây chưa đến lượt thì trả `busy` và trang tự gửi lại.
- **Chèn công thức:** các ô bắt đầu bằng `= + - @` bị loại ký tự đầu để tránh công thức độc hại trong Sheet.

## Cập nhật ngân hàng câu hỏi

1. Sửa file Excel theo đúng quy ước hiện tại:
   - mỗi sheet là một công đoạn, dữ liệu ở cột A;
   - câu hỏi in đậm;
   - phương án bắt đầu bằng `a.` hoặc `A.`;
   - **đáp án đúng tô chữ màu xanh `0000CC`**.
2. Chạy lệnh:
   ```bash
   python3 tools/build_questions.py data/Total_cau_hoi.xlsx questions.json
   ```
   Script sẽ **báo lỗi và không ghi file** nếu có câu không có đáp án hoặc có nhiều hơn một đáp án được tô màu.
3. Upload `questions.json` mới lên GitHub.
4. Nếu thêm sheet (công đoạn) mới, khai báo tên trong biến `SECTIONS` ở đầu `build_questions.py`.

## Hạn chế cần biết

- **Đáp án nằm trong `questions.json` công khai.** Người rành máy tính có thể mở file này xem đáp án. Với mục đích đào tạo và nhắc lại quy trình thì chấp nhận được. Nếu cần thi nghiêm túc, phải chuyển phần chấm điểm lên server (Apps Script hoặc backend riêng).
- **URL Apps Script cũng công khai.** Về lý thuyết, người khác có thể gửi dữ liệu giả vào Sheet. Script đã kiểm tra định dạng dữ liệu, nhưng không xác thực được người gửi.
- **Mã nhân viên không được đối chiếu với danh sách nhân sự.** Có thể bổ sung một sheet "NhanVien" để kiểm tra nếu cần.
- **Hạn mức của Google Apps Script:** giới hạn cần quan tâm là **số lượt chạy đồng thời**, khoảng 30 lượt mỗi tài khoản. Vượt mức này, Google trả lỗi "Service invoked too many times" và trang sẽ tự gửi lại. Ngoài ra, các lượt ghi phải xếp hàng qua khoá ghi, nên **tốc độ ghi chỉ khoảng vài dòng mỗi giây**. Vì vậy, khi hàng trăm người nộp cùng lúc, kết quả cuối cùng có thể mất vài phút mới vào hết Sheet, nhưng không bị mất. Tổng lượt mỗi ngày (vài trăm đến vài nghìn) không phải là vấn đề.

## Thử tải

```bash
python3 tools/load_test.py --url https://script.google.com/macros/s/XXX/exec -n 500
```

- Script bắn N lượt nộp **cùng một lúc**. Mỗi lượt tự gửi lại theo đúng thuật toán của trang quiz. Khoảng 5% số lượt còn cố ý gửi lặp lại sau khi đã thành công, để kiểm tra cơ chế chống trùng.
- Dữ liệu thử có cờ `test`, nên được ghi vào sheet **LoadTest** riêng, **không đụng vào sheet KetQua**. Nếu Apps Script vẫn đang chạy bản cũ (chưa có cờ này), script tự dừng trước khi gửi.
- Kết quả in ra gồm: số lượt thành công, số lượt thành công ngay lần đầu, số lần phải gửi lại, các lỗi gặp phải, thời gian để ghi xong toàn bộ, và **đối chiếu số dòng trong Sheet** (kỳ vọng đúng N dòng, không mất, không trùng).
- Thử xong thì xoá sheet LoadTest đi.
