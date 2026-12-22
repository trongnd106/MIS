# Kế hoạch triển khai chi tiết — BTL MIS cuối kỳ

> Trạng thái: đã hoàn thành Phase 1–5 (SQL trong `database/`, web app `webapp/` + `index.html`, ERD `database/erd_diagram.*`, Power BI PBIP `powerbi/`, hướng dẫn `docs/HUONG_DAN_THUC_HANH.md`). Còn lại Phase 6–8 (báo cáo Word, phân công, slide, nộp bài — thư mục `nop-bai/`).
> Thứ tự thực hiện: **SQL → Web app → ERD → Power BI → Guide → Báo cáo Word → Phân công**.

## Sản phẩm đầu ra & điểm phụ trách

| # | Sản phẩm | File | Tiêu chí chấm | Ưu tiên |
|---|---|---|---|---|
| 1 | Script SQL Supabase | `supabase_schema_and_seed.sql` | 1,0đ (CSDL) + 1,0đ (schema/metadata) + 1,0đ (3NF) | P0 |
| 2 | Web app nhập liệu | `index.html` | 2,0đ (demo web + ghi DB thật) + 1,0đ (validation/quy trình) | P0 |
| 3 | ERD 7 bảng | `erd_diagram.png` | 1,0đ (ERD) | P1 |
| 4 | Báo cáo Word | `Bao_Cao_Du_An_MIS.docx` | Tổng hợp 8 mục theo thang điểm | P1 |
| 5 | Bảng phân công | `Phan_Cong_Nhiem_Vu_Nhom_5_Thanh_Vien.docx` | Quản trị nhóm (5 người × 4 giai đoạn) | P2 |
| 6 | Hướng dẫn thực hành | `HUONG_DAN_THUC_HANH.md` | Tài liệu kèm DAX + demo | P2 |
| 7 | (Bổ trợ bắt buộc để chụp ảnh) | `powerbi/Bao_Cao.pbix` | 1,0đ (tích hợp) + 1,0đ (báo cáo) | P1 |
| 8 | Slide thuyết trình | `Slide_Thuyet_Trinh.pptx` | Demo + thuyết trình | P2 |

---

## PHASE 1 — Script SQL Supabase (`supabase_schema_and_seed.sql`)

**Mục tiêu:** 7 bảng đạt 3NF, dữ liệu mẫu 24 đơn hàng, RLS bật, có hàm RPC ghi đơn + trừ tồn kho atomically.

### 1.1. Thiết kế 7 bảng

| Bảng | Vai trò | PK | FK | Ràng buộc chính |
|---|---|---|---|---|
| `categories` | Danh mục sản phẩm | `category_id` bigint identity | — | `name` NOT NULL UNIQUE |
| `products` | Sản phẩm + tồn kho hiện tại | `product_id` bigint identity | `category_id` → `categories` | `sku` UNIQUE, `unit_price` CHECK > 0, `stock_quantity` CHECK >= 0, `is_active` bool default true |
| `customers` | Khách hàng | `customer_id` bigint identity | — | `phone` UNIQUE, `email` CHECK chứa `@` (hoặc regex đơn giản) |
| `employees` | Nhân viên bán hàng | `employee_id` bigint identity | — | `role` CHECK IN, `phone` UNIQUE |
| `orders` | Đầu đơn hàng | `order_id` bigint identity | `customer_id` → `customers`, `employee_id` → `employees` | `order_code` UNIQUE, `status` CHECK IN ('pending','completed','cancelled'), `order_date` timestamptz default now() |
| `order_items` | Dòng chi tiết đơn (N-N giữa orders ↔ products) | PK tổ hợp (`order_id`, `product_id`) | `order_id` → `orders` ON DELETE CASCADE, `product_id` → `products` | `quantity` CHECK > 0, `unit_price` CHECK > 0 (giá chốt tại thời điểm bán) |
| `inventory_logs` | Nhật ký biến động tồn kho | `log_id` bigint identity | `product_id` → `products`, `order_id` → `orders` (nullable) | `change_qty` ≠ 0, `transaction_type` CHECK IN ('import','sale','adjustment','return') |

> **Lưu ý 3NF:** Không đặt `total_amount` trong `orders` (cột dẫn xuất `SUM(quantity*unit_price)` — tính bằng view/DAX, tránh dư thừa). `order_items.unit_price` là cột lịch sử (ghi giá bán tại thời điểm giao dịch), không phải phụ thuộc bắc cầu → giải thích trong báo cáo.

### 1.2. Đầu việc

| # | Việc | Đầu ra / Kiểm tra |
|---|---|---|
| 1.1 | Viết phần DDL: `DROP TABLE IF EXISTS ... CASCADE` theo thứ tự ngược FK → `CREATE TABLE` đúng thứ tự | Chạy sạch trên SQL Editor Supabase (Postgres 15) |
| 1.2 | Thêm `COMMENT ON TABLE` / `COMMENT ON COLUMN` cho cả 7 bảng | Metadata rõ ràng cho tiêu chí 2 |
| 1.3 | Tạo index cho FK thường lọc: `orders(order_date)`, `order_items(product_id)`, `products(category_id)` | `\di` kiểm tra |
| 1.4 | Viết seed: 5 categories, 12–15 products, 8 customers, 4 employees, **24 orders** trải 3–6 tháng, 45–60 order_items, inventory_logs tương ứng | `SELECT count(*) FROM orders` = 24 |
| 1.5 | Dùng `DO $$ ... $$` hoặc CTE với `generate_series` để seed idempotent (xoá sạch trước khi seed, reset identity) | Chạy 2 lần không lỗi trùng |
| 1.6 | Tạo view `v_order_summary` (JOIN orders + items + products + customers) | Số liệu khớp query tay |
| 1.7 | Viết function `create_order(p_customer_id, p_employee_id, p_items jsonb)` **SECURITY DEFINER**: kiểm tra tồn kho từng dòng → insert `orders` → insert `order_items` → `UPDATE products SET stock_quantity = stock_quantity - qty` → insert `inventory_logs` → trả về `order_id`; RAISE EXCEPTION khi thiếu hàng | Test gọi bằng `SELECT create_order(...)` trong SQL Editor |
| 1.8 | Bật RLS cho 7 bảng: `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` | Kiểm tra trong Table Editor có biểu tượng RLS |
| 1.9 | Policies cho role `anon`: SELECT trên tất cả bảng (để app/Power BI đọc), INSERT/UPDATE trên `customers`, `products`, `orders`, `order_items`, `inventory_logs` (demo); `categories`/`employees` chỉ SELECT + INSERT | Test bằng anon key |
| 1.10 | Cấp quyền gọi RPC: `GRANT EXECUTE ON FUNCTION create_order TO anon;` | App gọi được |
| 1.11 | Tạo file `supabase_schema_and_seed.sql` duy nhất, chạy được 1 lần từ đầu | Chạy từ project trắng → pass 100% |

### 1.3. Acceptance checklist
- [ ] 7 bảng tồn tại, đúng PK/FK/CHECK/UNIQUE
- [ ] 24 đơn hàng mẫu, có đơn nhiều sản phẩm
- [ ] RLS bật, policy đủ cho anon đọc + ghi demo
- [ ] `create_order` trừ đúng tồn kho và chặn khi vượt tồn
- [ ] File SQL chạy lại từ đầu không lỗi

---

## PHASE 2 — Web App nhập liệu (`index.html`)

**Mục tiêu:** 1 file HTML chạy trực tiếp trên trình duyệt, kết nối Supabase thật, ghi đơn + tự trừ tồn kho, validation hai lớp (client + RPC).

### 2.1. Kiến trúc file đơn
- CDN: `@supabase/supabase-js@2`, Tailwind CDN (hoặc CSS thuần) — không cần build.
- Khối cấu hình: form nhập `Supabase URL` + `anon key`, lưu `localStorage`, nút "Kết nối / Kiểm tra".
- Thanh tab: **Tạo đơn hàng** | **Khách hàng** | **Sản phẩm** | **Danh sách đơn gần đây**.

### 2.2. Đầu việc

| # | Việc | Chi tiết |
|---|---|---|
| 2.1 | Khung HTML + CSS responsive | Mobile-first, 4 tab, header hiển thị trạng thái kết nối |
| 2.2 | Lớp `db` bằng supabase-js | `createClient(url, anonKey)`; load từ localStorage; nạp dropdown customers/employees/products |
| 2.3 | Tab Tạo đơn hàng | Chọn khách hàng (hoặc tạo nhanh), nhân viên, ngày; bảng dòng hàng động: chọn sản phẩm → tự điền đơn giá + tồn kho khả dụng; nhập số lượng; nút thêm/xoá dòng; tính tổng tiền preview |
| 2.4 | Validation client | Bắt buộc có ≥ 1 dòng; số lượng nguyên > 0 và **≤ tồn kho**; không trùng sản phẩm 2 dòng; đơn giá > 0; khách hàng/nhân viên bắt buộc; hiển thị lỗi inline từng field |
| 2.5 | Ghi DB | Gọi `supabase.rpc('create_order', { p_customer_id, p_employee_id, p_items })`; hiển thị toast thành công/thất bại; nếu lỗi từ RPC (thiếu hàng) hiển thị message tiếng Việt |
| 2.6 | Tab Khách hàng | Form: họ tên, SĐT (10 số), email, thành phố; insert vào `customers`; validation regex; xử lý lỗi UNIQUE |
| 2.7 | Tab Sản phẩm | Form: tên, SKU, category dropdown, đơn giá, tồn kho ban đầu; insert `products` + `inventory_logs` type `import` (gọi RPC `add_product` hoặc 2 bước insert) |
| 2.8 | Tab Danh sách đơn | Query view `v_order_summary` limit 20, đảo theo `order_id` desc; refresh sau khi tạo |
| 2.9 | Chống double-submit | Disable nút khi đang gửi; reset form sau khi thành công |
| 2.10 | Test E2E thủ công | (a) tạo đơn hợp lệ → thấy trong Supabase + tồn kho giảm; (b) nhập qty > tồn → bị chặn ở client; (c) bypass client bằng console → RPC vẫn raise Exception; (d) tạo khách trùng SĐT → lỗi rõ ràng |
| 2.11 | Đưa vào báo cáo | Chụp ảnh 3 màn hình chính (form đơn, lỗi validation, toast thành công + bảng Supabase) |

### 2.3. Acceptance checklist
- [ ] Mở `index.html` bằng trình duyệt là chạy, không cần server
- [ ] Ghi được đơn nhiều dòng vào Supabase, tồn kho giảm đúng
- [ ] Có validation ở cả client và DB/RPC, thông báo lỗi tiếng Việt
- [ ] Có ít nhất 3 ảnh chụp demo cho báo cáo

---

## PHASE 3 — Sơ đồ ERD (`erd_diagram.png`)

| # | Việc | Chi tiết |
|---|---|---|
| 3.1 | Chốt quan hệ 7 bảng | `categories 1—N products`; `customers 1—N orders`; `employees 1—N orders`; `orders 1—N order_items`; `products 1—N order_items`; `products 1—N inventory_logs`; `orders 1—N inventory_logs` (optional) |
| 3.2 | Vẽ | Dùng dbdiagram.io (DBML) hoặc PlantUML/Mermaid CLI → export PNG độ phân giải cao, nền trắng, 7 bảng đầy đủ PK/FK/kiểu dữ liệu |
| 3.3 | Đối chiếu | Mọi cột trong ERD khớp 100% với SQL; ghi rõ bản số 1/N |
| 3.4 | Lưu | `erd_diagram.png` + nguồn `erd_diagram.dbml` (hoặc `.puml`) để tái tạo |

---

## PHASE 4 — Power BI model & báo cáo (`powerbi/Bao_Cao.pbix`) — nguồn ảnh cho Word

| # | Việc | Chi tiết |
|---|---|---|
| 4.1 | Kết nối Supabase | Power BI → PostgreSQL → host Supavisor pooler (`aws-0-<region>.pooler.supabase.com:5432`, user `postgres.<project-ref>`); mode Import |
| 4.2 | Power Query | Đổi tên bảng, ép kiểu, tạo `revenue = quantity * unit_price`; tạo bảng `Date` từ `orders.order_date` |
| 4.3 | Star schema | Fact: `order_items` (kèm `orders`); Dim: `products`, `categories`, `customers`, `employees`, `Date`; quan hệ 1–* một chiều; `categories` lọc qua `products` (tránh snowflake nếu muốn chuẩn sao — có thể merge category vào products trong Power Query) |
| 4.4 | Measures DAX | `Total Revenue`, `Total Orders`, `Total Quantity`, `Avg Order Value`, `Total Inventory Value`, `MoM Growth %`, `Low Stock Count`, `Top Product Rank` — công thức chi tiết đưa vào `HUONG_DAN_THUC_HANH.md` |
| 4.5 | Trang 1 — Tổng quan | 4 KPI card + line doanh thu theo tháng + bar theo danh mục + donut theo trạng thái + slicer thời gian |
| 4.6 | Trang 2 — Sản phẩm & tồn kho | Top 10 sản phẩm bán chạy, sản phẩm tồn kho thấp (cảnh báo), doanh thu theo nhân viên, bảng chi tiết |
| 4.7 | Trang 3 (bonus) — Khách hàng | Top khách hàng, cơ cấu khách mới/quay lại, drill-through |
| 4.8 | Q&A / Copilot | Thêm visual Q&A hoặc kịch bản hỏi ngôn ngữ tự nhiên cho AI agent |
| 4.9 | Kiểm đối số liệu | Đối chiếu Total Revenue với `SELECT SUM(quantity*unit_price) FROM order_items` |
| 4.10 | Chụp ảnh | Model view, trang 1, trang 2, trang 3 → lưu `evidence/` để nhúng vào Word |

---

## PHASE 5 — Hướng dẫn thực hành (`HUONG_DAN_THUC_HANH.md`)

| # | Việc | Nội dung bắt buộc |
|---|---|---|
| 5.1 | Cài đặt & tạo project Supabase | Tạo project, lấy URL/anon key, mở SQL Editor |
| 5.2 | Chạy `supabase_schema_and_seed.sql` | Copy-paste, kiểm tra 7 bảng, chạy câu test |
| 5.3 | Cấu hình `index.html` | Điền URL + anon key, mở bằng trình duyệt, kịch bản demo |
| 5.4 | Kết nối Power BI | Hướng dẫn Supavisor pooler, xử lý lỗi IPv6/timeout thường gặp |
| 5.5 | Power Query transformations | Từng bước tạo cột, bảng Date, đặt quan hệ |
| 5.6 | Thư viện DAX | Bảng công thức đầy đủ cho 8 measures + giải thích |
| 5.7 | Xây 2–3 trang báo cáo | Từng visual, field kéo thả, định dạng |
| 5.8 | Q&A / AI agent | Kịch bản câu hỏi mẫu + cách dùng |
| 5.9 | Troubleshooting | Bảng lỗi thường gặp: RLS chặn, CORS, pooler, kiểu ngày, refresh dữ liệu |

---

## PHASE 6 — Báo cáo Word (`Bao_Cao_Du_An_MIS.docx`, ≤ 10 trang)

### 6.1. Cấu trúc 8 mục theo thang điểm

| Mục | Nội dung | Điểm |
|---|---|---|
| Bìa | Tên đề tài, môn học, **MSSV + họ tên 5 thành viên**, GVHD, ngày | — |
| 1. Giới thiệu | Bối cảnh, bài toán kinh doanh, phạm vi, kiến trúc tổng thể (Supabase + Web + Power BI) | — |
| 2. Thiết kế CSDL & Đặc tả schema | 7 bảng, mục đích, bảng cột/kiểu/PK/FK/ràng buộc, metadata | 1,0 + 1,0 |
| 3. Chuẩn hóa 3NF | 1NF → 2NF → 3NF, FD từng bảng, bảng kết luận, giải thích `unit_price` | 1,0 |
| 4. ERD | Ảnh `erd_diagram.png` + giải thích quan hệ | 1,0 |
| 5. Power BI | Mô hình quan hệ (ảnh model), Power Query, bảng DAX, ảnh 2–3 trang báo cáo | 1,0 + 1,0 |
| 6. Ứng dụng kinh doanh | Người dùng mục tiêu, phòng ban, bảng "Báo cáo → Quyết định" ≥ 5 quyết định | 1,0 |
| 7. Nhập liệu & vận hành | Nền tảng, validation rules DB + app, RLS/phân quyền, lưu đồ quy trình | 1,0 |
| 8. Web app & Kết luận | Kiến trúc, ảnh demo, kết quả test E2E, hạn chế & hướng phát triển | Hỗ trợ 2,0 |

### 6.2. Đầu việc

| # | Việc | Chi tiết |
|---|---|---|
| 6.1 | Viết nội dung các mục 1–8 | Nguồn: SQL, ERD, kết quả Power BI, ảnh web app |
| 6.2 | Chèn ảnh + caption | ERD, model Power BI, 3 trang báo cáo, 3 ảnh web app, ảnh bảng Supabase |
| 6.3 | Kiểm tra độ dài | ≤ 10 trang (không tính bìa), font Times New Roman 12–13, giãn dòng hợp lý |
| 6.4 | Định dạng | Đánh số trang, mục lục, heading nhất quán, bảng có header |
| 6.5 | Kiểm đối chéo | Tên bảng/cột trong Word khớp SQL và ERD 100%; số liệu khớp Power BI |
| 6.6 | Xuất PDF dự phòng | `Bao_Cao_Du_An_MIS.pdf` để nộp kèm |

---

## PHASE 7 — Bảng phân công (`Phan_Cong_Nhiem_Vu_Nhom_5_Thanh_Vien.docx`)

| # | Việc | Chi tiết |
|---|---|---|
| 7.1 | Bảng thông tin 5 thành viên | Họ tên, MSSV, vai trò (Nhóm trưởng, DB, Power BI, Web, Báo cáo) |
| 7.2 | Chia 4 giai đoạn | GĐ1: Thiết kế CSDL & 3NF; GĐ2: ERD + Power BI; GĐ3: Web app + nhập liệu/vận hành; GĐ4: Báo cáo + slide + demo |
| 7.3 | Ma trận phân công | Mỗi giai đoạn: đầu việc, người phụ trách (R), người hỗ trợ (S), deadline, sản phẩm bàn giao |
| 7.4 | Tỷ lệ đóng góp | % điểm/khối lượng từng thành viên, tổng 100% |
| 7.5 | Quy ước làm việc | Kênh liên lạc, lịch họp, phiên bản file, nơi lưu Teams |

---

## PHASE 8 — Đóng gói, slide & nộp bài

| # | Việc | Chi tiết |
|---|---|---|
| 8.1 | Làm slide 15–20 trang | Theo thứ tự 9 tiêu chí, có ảnh demo, phần DAX và kịch bản Q&A |
| 8.2 | Kịch bản demo 5 phút | Web app nhập đơn → Supabase cập nhật → Refresh Power BI thấy số mới |
| 8.3 | Rehearsal + phương án dự phòng | Ảnh/video demo nếu mạng lỗi; máy dự phòng |
| 8.4 | Tạo thư mục Teams tên nhóm trưởng | Cấu trúc như dưới |
| 8.5 | Upload & checklist cuối | Đủ file, mở được, trước deadline |

---

## Thứ tự thực hiện & phụ thuộc

```
[Supabase project] → Phase 1 (SQL) → Phase 2 (index.html) ─┐
                         │                                  ├→ Phase 6 (Word)
                         ├→ Phase 3 (ERD) ──────────────────┤
                         └→ Phase 4 (Power BI + ảnh) ───────┘
Phase 1–4 → Phase 5 (HUONG_DAN) ; Phase 6 → Phase 7 (Phan Cong) ; all → Phase 8
```

## Tiến độ đề xuất (4 tuần)

| Tuần | Hoàn thành |
|---|---|
| Tuần 1 | Phase 1 + Phase 2 (SQL chạy thật + web app ghi DB thật) |
| Tuần 2 | Phase 3 + Phase 4 (ERD + Power BI `.pbix` + ảnh) |
| Tuần 3 | Phase 5 + Phase 6 (guide + báo cáo Word) |
| Tuần 4 | Phase 7 + Phase 8 (phân công + slide + rehearsal + nộp Teams) |

## Cấu trúc thư mục nộp đề xuất

```
Ho-ten-Nhom-truong/
├── Bao_Cao_Du_An_MIS.docx (và .pdf)
├── Phan_Cong_Nhiem_Vu_Nhom_5_Thanh_Vien.docx
├── supabase_schema_and_seed.sql
├── index.html
├── erd_diagram.png (+ nguồn dbml/puml)
├── HUONG_DAN_THUC_HANH.md
├── Slide_Thuyet_Trinh.pptx
├── PowerBI/Bao_Cao.pbix
└── Evidence/ (ảnh supabase, model, báo cáo, web app)
```
