# Power BI — Bao_Cao.pbip (Phase 4)

Dự án Power BI dạng **PBIP (Power BI Project)** — toàn bộ model + báo cáo ở dạng text (TMDL + PBIR JSON),
generator và validator tất định trong `tools/`. Mở bằng **Power BI Desktop ≥ 2.110** (bật *Preview features → Power BI Project (.pbip) save option*),
rồi **File → Save As → `powerbi/Bao_Cao.pbix`**. Hướng dẫn từng bước (non-tech) xem [`../README.md`](../README.md) và [`../docs/HUONG_DAN_THUC_HANH.md`](../docs/HUONG_DAN_THUC_HANH.md) mục 4–9.

```
powerbi/
├── Bao_Cao.pbip                       # điểm mở dự án
├── Bao_Cao.SemanticModel/             # Star Schema: 7 bảng, 39 measure, 5 quan hệ
│   ├── definition/model.tmdl          # Model + annotation QueryOrder
│   ├── definition/expressions.tmdl    # 2 tham số: Server, Database (Supabase Postgres)
│   ├── definition/relationships.tmdl  # 5 quan hệ *:1, lọc một chiều
│   ├── definition/tables/*.tmdl       # Dim_Date, Dim_Products, Dim_Customers, Dim_Employees,
│   │                                  # Fact_Sales, Fact_Inventory, _Measures (Power Query + DAX)
│   └── diagramLayout.json             # vị trí bảng trong Model view
├── Bao_Cao.Report/                    # PBIR: 4 trang, 53 visual
│   ├── definition/pages/p_tongquan/            # Tổng quan điều hành
│   ├── definition/pages/p_sanpham/             # Sản phẩm & Tồn kho
│   ├── definition/pages/p_khachhang/           # Khách hàng & Nhân viên
│   ├── definition/pages/p_chitiet_khachhang/   # Chi tiết khách hàng (drill-through, ẩn)
│   └── StaticResources/RegisteredResources/MIS_Store_Theme.json
├── DAX_Library.md                     # Bảng tra 39 measure DAX (trích từ TMDL)
├── evidence/                          # Ảnh chèn báo cáo Word + data.json (số liệu từ SQL)
└── tools/                             # gen_model.py, gen_report.py, validate_pbip.py, ...
```

## 1. Kết nối Supabase (2 tham số)

Model dùng `PostgreSQL.Database(Server, Database)` chế độ **Import**; đổi 2 tham số là Refresh được:

| Tham số | Giá trị | Lấy ở đâu |
|---|---|---|
| `Server` | `aws-0-<region>.pooler.supabase.com:5432` | Supabase → **Connect** → *Session pooler* (IPv4, bắt buộc cho Power BI Desktop vì direct host là IPv6-only) |
| `Database` | `postgres` | mặc định |

Trong Power BI Desktop: **Transform data → Manage parameters** (hoặc `Home → Edit parameters`).
User PostgreSQL là `postgres.<project-ref>`; mật khẩu là **Database password** đã đặt khi tạo project.
Lần Refresh đầu tiên Power BI sẽ hỏi lại credential cho PostgreSQL.

> Direct connection `db.<ref>.supabase.co:5432` chỉ có IPv6 → Power BI Desktop báo timeout.
> Dùng pooler port **5432** (Session) hoặc **6543** (Transaction) như bảng trên.

## 2. Power Query (đã viết sẵn trong từng `.tmdl`)

| Bảng | Nguồn | Biến đổi chính |
|---|---|---|
| `Fact_Sales` | `order_items` ⋈ `orders` | `order_day = Date.From(DateTimeZone.SwitchZone(order_date, 7))` (giờ VN); `revenue = quantity * unit_price`; `completed_revenue = if status = "completed" then revenue else 0` |
| `Fact_Inventory` | `products` | `inventory_value = stock_quantity * unit_price`; `is_low_stock = if is_active and stock_quantity <= reorder_level then 1 else 0` |
| `Dim_Products` | `products` ⋈ `categories` | merge để gộp category vào 1 chiều (tránh snowflake); bỏ `description`, `created_at`; thêm `is_low_stock` |
| `Dim_Customers` | `customers` + `orders` | `first_order_date = MIN(order_date)` theo khách (Group), quy đổi ngày giờ VN UTC+7 → phân loại khách mới/quay lại |
| `Dim_Employees` | `employees` | bỏ `email` |
| `Dim_Date` | `orders.order_date` | `List.Dates(MIN, MAX)` ngày giờ VN + cột Year/Quarter/YearQuarter/YearMonth/**YearMonthNo**/MonthNo/MonthName/MonthYear/DayOfWeek; `dataCategory: Time` + `isKey`; `YearMonth`/`MonthYear` sắp theo `YearMonthNo` (số YYYYMM — cột sortByColumn có giá trị duy nhất), `MonthName` sắp theo `MonthNo` |

## 3. Star Schema

```
        Dim_Products 1 ───< * Fact_Sales >* ─── 1 Dim_Customers
             │ 1                   │ *               
             │                     │                  
             │ *                   │ *                
        Fact_Inventory       1 ── Dim_Date (Date)
                                    │
                              Dim_Employees 1 ───< * Fact_Sales
```

- 5 quan hệ **nhiều-1, lọc một chiều** (`Fact_Sales.customer_id → Dim_Customers.customer_id`, `employee_id → Dim_Employees`,
  `product_id → Dim_Products`, `order_day → Dim_Date.Date`; `Fact_Inventory.product_id → Dim_Products.product_id`).
- Không quan hệ nhiều-nhiều, không bảng mồ côi; cột khóa ẩn (`isHidden`); `Dim_Date` là bảng ngày chính thức.
- `_Measures` là bảng rỗng chứa 39 measure (5 thư mục); model bật Q&A (`qnaEnabled: true`).
- Measure văn bản (Stock Status, Selected …) **không có dòng `formatString`** (Power BI Desktop bỏ trống = General; chuỗi `General` không hợp lệ trong TMDL). `lineageTag` duy nhất toàn model (khóa theo `table.column`).

## 4. 4 trang báo cáo

| Trang | Nội dung (visual) |
|---|---|
| **Tổng quan điều hành** | 4 KPI card (Doanh thu 19.210.000 ₫ · 21 đơn · AOV 914.762 ₫ · 8 khách) · 4 KPI phụ (MoM −43,7% · chênh lệch MoM · 3 SKU tồn thấp · giá trị tồn 361.880.000 ₫) · combo cột doanh thu theo tháng + đường MoM % · donut cơ cấu danh mục · thanh doanh thu theo thành phố · thanh theo trạng thái đơn (đối chiếu) · thanh theo nhân viên · bảng Top 5 sản phẩm (bộ lọc TopN) · 3 slicer Tháng / Danh mục / Thành phố |
| **Sản phẩm & Tồn kho** | 4 KPI (54 SP bán · 15 SKU · 3 SKU tồn thấp · 16.350.000 ₫ hàng tồn thấp) · Top 10 sản phẩm (lọc TopN) · cột doanh thu theo danh mục · bảng cảnh báo tồn thấp (`is_low_stock = 1`) · thanh số lượng theo danh mục · thanh doanh thu theo nhân viên · bảng tồn kho hiện tại · 2 slicer Tháng / Danh mục |
| **Khách hàng & Nhân viên** | 4 KPI (8 khách · 8 khách mới · 0 quay lại toàn kỳ · 100% mua lại) · cột xếp chồng (`columnChart`) khách mới vs quay lại theo tháng (2 measure ở trục Y, không dùng role Series) · bảng khách hàng theo doanh thu (nguồn drill-through) · thanh doanh thu theo thành phố · donut theo vai trò nhân viên · bảng hiệu suất nhân viên · 2 slicer Tháng / Thành phố |
| **Chi tiết khách hàng** (ẩn, drill-through) | Card tên khách · doanh thu · số đơn · thành phố · điện thoại · bảng đơn của khách · bảng sản phẩm khách đã mua · line doanh thu theo ngày · nút Back |

**Drill-through:** tại trang *Khách hàng & Nhân viên* → chuột phải khách trong bảng “Khách hàng theo doanh thu” → *Drill through → Chi tiết khách hàng*.
**Bộ lọc cố định:** các bảng “Top 10 sản phẩm”, “Top 5 sản phẩm”, “Cảnh báo tồn thấp” có `filterConfig` cấp visual (TopN theo `completed_revenue`, categorical `is_low_stock = 1`).

## 5. Q&A / AI agent — kịch bản demo

Model đã bật Q&A tiếng Anh (`definition.pbism → settings.qnaEnabled = true`). Trong Power BI Desktop:
**Home → Q&A** (hoặc thêm visual Q&A) và hỏi:

| Câu hỏi (English) | Measure/chiều trả lời | Kết quả kỳ vọng |
|---|---|---|
| `total revenue` | Total Revenue | 19.210.000 ₫ |
| `total revenue by month` | Total Revenue × Dim_Date[YearMonth] | T1 3,41 Tr → T6 1,88 Tr |
| `top 5 products by total revenue` | Total Revenue × Dim_Products[product_name] | Giày chạy bộ 2,85 Tr; Balo 2,40 Tr; … |
| `revenue by category as a donut chart` | Dim_Products[category_name] | Giày dép 5,80 Tr (30,2%) |
| `total orders and avg order value by employee` | Total Orders, Avg Order Value | Lê Thị Hồng 5 đơn 1,11 Tr/đơn |
| `low stock count` | Low Stock Count | 3 |
| `total inventory value` | Total Inventory Value | 361.880.000 ₫ |
| `new customers vs returning customers by month` | New Customers / Returning Customers × YearMonth | T1 4/0; T2 2/2; T4 0/4 |
| `revenue by city where city is Ha Noi` | Total Revenue × Dim_Customers[city] | 6.210.000 ₫ |

Copilot trong Power BI Desktop (nếu tài khoản có) dùng cùng model: hỏi *“Tóm tắt doanh thu theo tháng và chỉ ra rủi ro tồn kho”* →
trả lời dựa trên Total Revenue, MoM Growth %, Low Stock Count.

## 6. Kiểm đối số liệu (DAX ↔ SQL)

| Measure | Kỳ vọng | SQL kiểm đối |
|---|---|---|
| Total Revenue | 19.210.000 ₫ | `SELECT SUM(quantity*unit_price) FROM order_items JOIN orders USING(order_id) WHERE status='completed'` |
| Total Orders | 21 | `COUNT(DISTINCT order_id) … completed` |
| Total Quantity | 54 | `SUM(quantity) … completed` |
| Avg Order Value | 914.762 ₫ | 19.210.000 / 21 |
| Total Customers | 8 | `COUNT(DISTINCT customer_id) … completed` |
| MoM Growth % (T6) | −43,7% | (1.880.000 − 3.340.000) / 3.340.000 |
| Top 5 Concentration % | 53,7% | 10.310.000 / 19.210.000 |
| Total Inventory Value | 361.880.000 ₫ | `SUM(stock_quantity*unit_price) WHERE is_active` |
| Low Stock Count | 3 | `stock_quantity <= reorder_level` (GD002, GD001, PK002) |
| New Customers (toàn kỳ 01–06/2025) | 8 | `first_order_date` trong khoảng đang chọn |

Bảng đầy đủ: `evidence/DAX_KiemDoi.png`; dữ liệu gốc: `evidence/data.json`.

## 7. Quy trình tạo lại toàn bộ (tất định)

```bash
# 1) (tuỳ chọn) kiểm đối dữ liệu thật từ Postgres local/Supabase
python3 powerbi/tools/extract_data.py      # → evidence/data.json  (docker container btl-pg hoặc DATABASE_URL)
python3 powerbi/tools/render_evidence.py   # → evidence/*.png

# 2) sinh lại model + report
python3 powerbi/tools/gen_model.py         # TMDL: 7 bảng, 39 measure, 5 quan hệ
python3 powerbi/tools/gen_report.py        # PBIR: 4 trang, 53 visual
python3 powerbi/tools/gen_dax_doc.py       # DAX_Library.md

# 3) kiểm tra trước khi mở Power BI Desktop (schema Microsoft + tham chiếu chéo TMDL)
python3 powerbi/tools/validate_pbip.py
```

`validate_pbip.py` kiểm:
1. Mọi JSON PBIR hợp lệ theo JSON Schema của Microsoft (visualContainer 2.10.0, page 2.1.0, report 3.3.0, …).
2. Mọi Entity.Column / Entity.Measure / selector metadata / filter trong `visual.json` tồn tại trong TMDL.
3. Quan hệ trỏ đúng cột, cùng kiểu dữ liệu; mỗi bảng có partition; có bảng ngày.
4. TMDL: `lineageTag` duy nhất toàn model; `sortByColumn` trỏ cột có thật trong cùng bảng; không có `formatString: General`.
5. Visual: `visualType` hợp lệ theo base theme Power BI Desktop; role dữ liệu đúng loại visual (`VISUAL_ROLES`); một field không xuất hiện ở 2 role; không tràn trang, ≤ 20 visual hiện/trang, tên visual không trùng.

## 8. Mở bằng Power BI Desktop & lưu `.pbix`

1. Power BI Desktop → *File → Options → Preview features* → bật **Power BI Project (.pbip) save option**.
2. *File → Open* → `powerbi/Bao_Cao.pbip`.
3. *Transform data → Edit parameters*: điền `Server` (pooler Supabase) → **Refresh**.
4. **File → Save As** → `powerbi/Bao_Cao.pbix` (đúng tên trong kế hoạch Phase 4).
5. Chụp ảnh thật (Model view + 3 trang + drill-through) ghi đè vào `evidence/` nếu muốn dùng ảnh màn hình thay ảnh mockup.

## 9. Ghi chú thiết kế

- `Fact_Sales` ở grain **1 dòng order_items** (47 dòng); `revenue` là cột dẫn xuất tạo trong Power Query từ `quantity * unit_price`
  (không lưu `total_amount` ở `orders` — giữ 3NF của CSDL nguồn).
- Measure doanh thu mặc định lọc `order_status = "completed"` (21/24 đơn). Measure `… All Statuses` phục vụ đối chiếu.
- `MoM Growth %` tính theo tháng dương lịch của ngày lớn nhất trong ngữ cảnh → đúng cho cả KPI tổng, KPI khi lọc 1 tháng và từng điểm trên biểu đồ.
- `TopN` visual dùng cột phụ `Fact_Sales[completed_revenue]` (đã gán 0 cho đơn không completed) vì filter TopN của Power BI chỉ aggregate được cột, không aggregate được measure có CALCULATE.
- `Dim_Products` gộp `categories` để star schema phẳng; `Dim_Customers[first_order_date]` là cột ẩn phục vụ measure khách mới.
