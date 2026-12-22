# Kế hoạch triển khai Bài tập lớn cuối kỳ (Nhóm)

> Tổng điểm: 10. Thư mục nộp trên Microsoft Teams đặt tên: **Họ và tên Nhóm trưởng**.
> Sản phẩm: Báo cáo Word ≤ 10 trang (bìa ghi MSSV + họ tên các thành viên), ERD, demo Power BI + AI agent, dữ liệu Supabase, demo web app nhập liệu.

---

## Giai đoạn 0 — Chuẩn bị và chốt đề tài

| # | Việc cần làm | Đầu ra |
|---|---|---|
| 0.1 | Chốt lĩnh vực kinh doanh (VD: bán hàng quán cà phê, quản lý kho, đặt sân, bán hàng online…) | 1 câu mô tả bài toán |
| 0.2 | Lập danh sách thành viên: họ tên + MSSV + phân công vai trò (DB, Power BI, Web app, Báo cáo/Slide) | Bảng phân công |
| 0.3 | Tạo thư mục trên Microsoft Teams tên "Họ và tên Nhóm trưởng" | Thư mục chung |
| 0.4 | Tạo tài khoản Supabase (free), cài Supabase CLI (tuỳ chọn), cài Power BI Desktop, cài Node.js | Môi trường sẵn sàng |
| 0.5 | Ghi lại ngày thuyết trình và deadline nộp | Mốc thời gian |

---

## Giai đoạn 1 — Thiết kế CSDL trên Supabase (1,0 điểm) — tối thiểu 5 bảng

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 1.1 | Liệt kê thực thể (entity) chính | ≥ 5 bảng, gợi ý: `categories`, `products`, `customers`, `orders`, `order_items`, `stores`/`suppliers`, `employees` |
| 1.2 | Xác định thuộc tính từng bảng | Cột, kiểu dữ liệu (text, int, numeric, timestamptz, boolean…), giá trị mặc định |
| 1.3 | Xác định PK / FK | PK dùng `bigint generated always as identity` hoặc `uuid`; FK khai báo ràng buộc |
| 1.4 | Thêm ràng buộc dữ liệu | `NOT NULL`, `UNIQUE`, `CHECK` (giá ≥ 0, số lượng > 0, trạng thái thuộc tập cho phép) |
| 1.5 | Tạo bảng quan hệ N-N nếu có | VD: `order_items` (order_id, product_id, quantity, unit_price) — bắt buộc nếu có nhiều-sản-phẩm/nhiều-đơn |
| 1.6 | Tạo project trên Supabase | Ghi lại project ref, mật khẩu DB, connection string |
| 1.7 | Chạy SQL tạo bảng trong SQL Editor | Lưu toàn bộ DDL vào `sql/schema.sql` để đưa vào báo cáo |
| 1.8 | Sinh dữ liệu mẫu | ≥ 30–100 dòng/bảng chính, dữ liệu hợp lý, trải đủ 3–6 tháng để Power BI có phổ phân tích; có thể dùng `generate_series` hoặc script Python |
| 1.9 | Tạo `sql/seed.sql` / script seed | Chạy được lại từ đầu (idempotent) |
| 1.10 | Kiểm tra dữ liệu | Query đếm dòng, kiểm tra FK không mồ côi, không trùng lặp |

---

## Giai đoạn 2 — Đặc tả Lược đồ & Siêu dữ liệu (1,0 điểm)

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 2.1 | Viết mục đích từng bảng | 1–2 câu/bảng: lưu gì, phục vụ nghiệp vụ nào |
| 2.2 | Lập bảng mô tả cột | Cột: tên cột – kiểu dữ liệu – ràng buộc – ý nghĩa |
| 2.3 | Liệt kê PK, FK, UNIQUE, CHECK từng bảng | Cần khớp 100% với DB thực tế |
| 2.4 | Bổ sung `COMMENT ON TABLE/COLUMN` trong SQL | Tăng tính "metadata" cho schema |
| 2.5 | Đối chiếu bằng query `information_schema` / Supabase Schema Visualizer | Chụp ảnh lưu evidence |

---

## Giai đoạn 3 — Kiểm tra Chuẩn hóa 3NF (1,0 điểm)

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 3.1 | Trình bày lý thuyết ngắn gọn | 1NF → 2NF → 3NF, phụ thuộc hàm (FD), phụ thuộc bắc cầu |
| 3.2 | Xác định khóa chính từng bảng | Và các FD trong mỗi bảng |
| 3.3 | Chứng minh 1NF | Cột nguyên tố, không chứa tập giá trị, mỗi cột 1 kiểu |
| 3.4 | Chứng minh 2NF | Không có partial dependency (đặc biệt bảng N-N như `order_items`) |
| 3.5 | Chứng minh 3NF | Không có non-key attribute phụ thuộc bắc cầu vào khóa (VD: `order_items` phải lấy `unit_price` chụp tại thời điểm bán – giải thích là cột lịch sử, không phải redundant) |
| 3.6 | Nếu phát hiện bảng chưa đạt | Tách bảng và cập nhật lại schema + ERD |
| 3.7 | Viết bảng tổng hợp kết luận | Bảng – đạt chuẩn nào – lý do |

---

## Giai đoạn 4 — Sơ đồ ERD (1,0 điểm)

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 4.1 | Xác định loại quan hệ từng cặp bảng | 1–1, 1–N, N–N (qua bảng trung gian) |
| 4.2 | Vẽ ERD | Dùng dbdiagram.io / draw.io / Supabase Schema Visualizer; ghi rõ bản số (1, N) |
| 4.3 | Xuất ảnh / file định dạng cao | PNG 300dpi hoặc PDF, chèn vào báo cáo |
| 4.4 | Viết đoạn giải thích quan hệ | VD: 1 khách hàng có nhiều đơn; 1 đơn có nhiều dòng; 1 sản phẩm thuộc 1 danh mục |

---

## Giai đoạn 5 — Tích hợp Power BI & Mô hình hóa Dữ liệu (1,0 điểm)

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 5.1 | Lấy connection string Supabase | **Lưu ý:** direct connection `db.<ref>.supabase.co:5432` thường chỉ IPv6. Dùng **Supavisor Session Pooler** (`aws-0-<region>.pooler.supabase.com:5432`, user `postgres.<ref>`) để Power BI kết nối qua IPv4 |
| 5.2 | Kết nối Power BI Desktop → PostgreSQL | Get Data → PostgreSQL → nhập host, port, database `postgres`, user, password; chọn DirectQuery hoặc Import (khuyến nghị Import cho demo ổn định) |
| 5.3 | Power Query: chuẩn hóa tên bảng/cột | Đổi tên tiếng Việt không dấu, đặt kiểu dữ liệu, xoá cột không dùng |
| 5.4 | Power Query: tạo cột/biến đổi cần thiết | VD: `order_date` → Date table, `revenue = quantity * unit_price`, cột tháng/năm, xử lý null |
| 5.5 | Tạo bảng ngày (Date dimension) | Dùng DAX `CALENDAR()` hoặc Power Query, đánh dấu Mark as Date Table |
| 5.6 | Xây mô hình Star Schema | Fact: `order_items` (hoặc `orders` + `order_items`); Dim: `products`, `categories`, `customers`, `stores`, `date`; quan hệ 1–* một chiều |
| 5.7 | Tạo bảng đo lường (Measures) | `Total Revenue`, `Total Orders`, `Total Quantity`, `Avg Order Value`, `MoM Growth %`, `Top N products`… |
| 5.8 | Kiểm tra chất lượng model | Không quan hệ nhiều-nhiều bất thường, không bảng orphan, ẩn cột kỹ thuật |

---

## Giai đoạn 6 — Thiết kế Báo cáo Power BI (1,0 điểm) — tối thiểu 2 trang

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 6.1 | Chốt theme/layout chung | Kích thước 16:9, màu nhất quán, logo nhóm, tiêu đề trang |
| 6.2 | **Trang 1 — Tổng quan điều hành** | KPI cards (Doanh thu, Số đơn, Số KH, AOV), biểu đồ doanh thu theo tháng (line), doanh thu theo danh mục (bar/donut), slicer thời gian |
| 6.3 | **Trang 2 — Phân tích chuyên sâu** | Top 10 sản phẩm bán chạy, doanh thu theo cửa hàng/khu vực, cơ cấu khách hàng (mới/cũ), biểu đồ heatmap/tháng-ngày |
| 6.4 | **Trang 3 (khuyến khích) — Chi tiết & Drill-through** | Bảng chi tiết đơn hàng, tooltip, drill-through theo sản phẩm/khách hàng |
| 6.5 | Tương tác | Slicer đồng bộ (Sync slicers), nút điều hướng trang (Bookmarks + Buttons) |
| 6.6 | AI agent / đối thoại với dữ liệu | Thêm Q&A visual / Copilot (nếu có) hoặc mô tả kịch bản hỏi đáp bằng NL để demo |
| 6.7 | Kiểm tra | Số liệu khớp với query SQL kiểm đối; xuất `.pbix` lưu vào thư mục nộp |

---

## Giai đoạn 7 — Ứng dụng Kinh doanh & Hỗ trợ Ra quyết định (1,0 điểm)

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 7.1 | Xác định đối tượng người dùng mục tiêu | Chủ cửa hàng/giám đốc, quản lý bán hàng, nhân viên kho… |
| 7.2 | Liệt kê phòng ban/đơn vị liên quan | Kinh doanh, Marketing, Kho vận, Kế toán… |
| 7.3 | Lập bản đồ "Báo cáo → Người dùng → Quyết định" | VD: Top SP bán chạy → Quản lý bán hàng → nhập hàng/khuyến mãi; Doanh thu theo tháng → Giám đốc → giao chỉ tiêu tháng tới |
| 7.4 | Viết ≥ 3–5 quyết định cụ thể | Có số liệu/kịch bản minh họa gắn với báo cáo |

---

## Giai đoạn 8 — Nền tảng Nhập liệu, Quy tắc & Quy trình Vận hành (1,0 điểm)

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 8.1 | Chọn nền tảng nhập liệu | Web app (mục 9) là chính; Supabase Table Editor làm công cụ quản trị dự phòng |
| 8.2 | Liệt kê validation rules ở DB | `NOT NULL`, `UNIQUE`, `CHECK`, FK, trigger tùy chọn (VD: cập nhật tồn kho) |
| 8.3 | Liệt kê validation ở app | Form bắt buộc, định dạng số/ngày, dropdown lấy từ bảng danh mục, thông báo lỗi |
| 8.4 | Mô tả quy trình vận hành nhập liệu | Ai nhập – nhập khi nào – nhập ở đâu – kiểm duyệt thế nào – xử lý khi sai |
| 8.5 | Phân quyền | Ai được Insert/Update bảng nào; RLS policy tương ứng |
| 8.6 | Vẽ lưu đồ (flowchart) quy trình | Sơ đồ đơn giản: Nhập form → Validate → Ghi Supabase → Báo cáo cập nhật |

---

## Giai đoạn 9 — Demo Ứng dụng Web Nhập liệu (2,0 điểm)

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 9.1 | Chọn công nghệ | Đơn giản nhất: **Next.js (React) + `@supabase/supabase-js`**; hoặc HTML/JS thuần nếu muốn nhanh |
| 9.2 | Khởi tạo project + kết nối Supabase | Dùng `NEXT_PUBLIC_SUPABASE_URL` + `NEXT_PUBLIC_SUPABASE_ANON_KEY` trong `.env.local` (không commit key, hoặc dùng key anon công khai + RLS) |
| 9.3 | Thiết kế các màn hình nhập liệu | Tối thiểu: Thêm đơn hàng (kèm nhiều dòng sản phẩm), Thêm khách hàng, Thêm sản phẩm; lý tưởng: danh sách + sửa/xoá |
| 9.4 | Viết form + validation client | Bắt lỗi trước khi gửi: trường trống, số âm, ngày không hợp lệ, sản phẩm chưa chọn |
| 9.5 | Viết logic ghi DB | Insert theo thứ tự đúng FK (`orders` → `order_items`), dùng RPC/transaction nếu cần toàn vẹn |
| 9.6 | Cấu hình RLS policies | Cho phép `anon` (hoặc role `authenticated`) INSERT/UPDATE trên bảng được phép; test cả trường hợp bị từ chối |
| 9.7 | Xử lý phản hồi | Toast thành công/thất bại, hiển thị lỗi từ DB |
| 9.8 | Test end-to-end | Nhập 1 bản ghi từ web → kiểm tra xuất hiện trong Supabase Table Editor → Refresh Power BI thấy số liệu mới |
| 9.9 | Chuẩn bị kịch bản demo | Các bước demo 3–5 phút, dữ liệu mẫu để nhập, ảnh chụp dự phòng nếu mạng lỗi |
| 9.10 | Deploy (khuyến khích) | Vercel/Netlify để demo bằng URL công khai, không phụ thuộc máy cá nhân |

---

## Giai đoạn 10 — Báo cáo Word (≤ 10 trang)

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 10.1 | Bìa | Tên đề tài, môn học, **MSSV + họ tên đầy đủ thành viên**, GVHD, ngày |
| 10.2 | Mục 1: Giới thiệu bài toán & phạm vi | Nửa trang |
| 10.3 | Mục 2: Thiết kế CSDL + bảng đặc tả schema | Điểm 1.0 + 1.0 |
| 10.4 | Mục 3: Chứng minh 3NF | Điểm 1.0 |
| 10.5 | Mục 4: ERD | Điểm 1.0 |
| 10.6 | Mục 5: Power BI model + ảnh báo cáo các trang | Điểm 1.0 + 1.0 |
| 10.7 | Mục 6: Ứng dụng kinh doanh & quyết định | Điểm 1.0 |
| 10.8 | Mục 7: Nền tảng nhập liệu, validation, quy trình | Điểm 1.0 |
| 10.9 | Mục 8: Web app nhập liệu (kiến trúc, ảnh minh họa) | Hỗ trợ điểm 2.0 |
| 10.10 | Mục 9: Kết luận & hướng phát triển | Ngắn |
| 10.11 | Rà soát | ≤ 10 trang, đánh số trang, mục lục, hình có caption, font/thụt lề thống nhất |

---

## Giai đoạn 11 — Thuyết trình & Nộp bài

| # | Việc cần làm | Chi tiết |
|---|---|---|
| 11.1 | Làm slide (15–30 slide) | Theo đúng thứ tự 9 tiêu chí chấm điểm |
| 11.2 | Phân vai thuyết trình | Mỗi phần gắn với 1 thành viên, ước lượng thời gian |
| 11.3 | Rehearsal | Chạy thử toàn bộ: slide → Power BI → web app → Supabase, có mạng/máy dự phòng |
| 11.4 | Chuẩn bị Q&A | Dự đoán câu hỏi: tại sao 3NF? tại sao kiểu dữ liệu đó? RLS? lỗi threat? |
| 11.5 | Upload lên Teams | Thư mục tên nhóm trưởng: báo cáo Word, `.pbix`, `schema.sql`, `seed.sql`, ảnh ERD, mã nguồn web, slide |
| 11.6 | Checklist cuối | Đủ file – đúng tên – mở được – trước hạn |

---

## Gợi ý tiến độ (4 tuần)

| Tuần | Công việc |
|---|---|
| 1 | GĐ 0, 1, 2, 3 (chốt mô hình & dữ liệu) |
| 2 | GĐ 4, 5, 6 (ERD + Power BI) |
| 3 | GĐ 7, 8, 9 (quy trình + web app) |
| 4 | GĐ 10, 11 (báo cáo, slide, rehearsal, nộp) |

---

## Cấu trúc thư mục nộp đề xuất

```
Ho-ten-Nhom-truong/
├── Bao-cao-BTL.docx
├── Slide-Thuyet-trinh.pptx
├── PowerBI/
│   └── Bao-cao-<domain>.pbix
├── Database/
│   ├── schema.sql
│   ├── seed.sql
│   └── ERD.png
├── WebApp/
│   └── (mã nguồn + README hướng dẫn chạy)
└── Evidence/
    ├── supabase-tables.png
    ├── powerbi-model.png
    └── demo-webapp.png
```
