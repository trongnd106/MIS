# Hướng dẫn thực hành — Bài tập lớn MIS "MIS Store"

> Tài liệu đi kèm dự án **MIS Store**: CSDL bán hàng thời trang 7 bảng trên **Supabase**, web app nhập liệu React ghi trực tiếp vào Supabase, và báo cáo phân tích trên **Power BI** (PBIP) kèm kịch bản Q&A.
> Mọi tên bảng, cột, measure, mã lỗi trong tài liệu này khớp 100% với [`supabase_schema_and_seed.sql`](../database/supabase_schema_and_seed.sql), [`webapp/src/`](../webapp/src/), [`powerbi/`](../powerbi/) và [`erd_diagram.mmd`](../database/erd_diagram.mmd).

**Mục lục**

1. [Chuẩn bị môi trường & tạo project Supabase](#1-chuẩn-bị-môi-trường--tạo-project-supabase)
2. [Chạy `supabase_schema_and_seed.sql`](#2-chạy-supabase_schema_and_seedsql)
3. [Web app nhập liệu (`index.html`)](#3-web-app-nhập-liệu-indexhtml)
4. [Kết nối Power BI với Supabase](#4-kết-nối-power-bi-với-supabase)
5. [Power Query — từng biến đổi](#5-power-query--từng-biến-đổi)
6. [Mô hình Star Schema & quan hệ](#6-mô-hình-star-schema--quan-hệ)
7. [Thư viện DAX](#7-thư-viện-dax)
8. [Xây 3 trang báo cáo + trang drill-through](#8-xây-3-trang-báo-cáo--trang-drill-through)
9. [Q&A / AI agent](#9-qa--ai-agent)
10. [Kiểm đối số liệu DAX ↔ SQL](#10-kiểm-đối-số-liệu-dax--sql)
11. [Troubleshooting](#11-troubleshooting)
12. [Phụ lục: tái tạo toàn bộ ảnh evidence](#12-phụ-lục-tái-tạo-toàn-bộ-ảnh-evidence)

---

## 1. Chuẩn bị môi trường & tạo project Supabase

### 1.1. Phần mềm cần cài

| Phần mềm | Phiên bản | Dùng để |
|---|---|---|
| Trình duyệt | Chrome / Edge / Firefox mới | Mở web app 1 file, Supabase Dashboard |
| Power BI Desktop | ≥ 2.110 (bật *Preview features → Power BI Project (.pbip) save option*) | Mở `powerbi/Bao_Cao.pbip`, Refresh, Save As `.pbix` |
| Docker *(tuỳ chọn)* | container Postgres local `btl-pg` | Chạy `extract_data.py` không cần Supabase |
| Node.js + pnpm *(chỉ khi sửa web app)* | Node 22 | `pnpm run build` trong `webapp/` |

> **Không bắt buộc Node** để demo: [`index.html`](../index.html) là bản bundle 1 file (~1,6 MB, JS + CSS đã inline, không cần server).

### 1.2. Tạo project Supabase

1. Đăng nhập <https://supabase.com/dashboard> → **New project**.
2. Đặt tên (VD `mis-store`), **Database password** (ghi lại — cần cho Power BI), chọn region gần nhất (VD *Southeast Asia (Singapore)*).
3. Chờ project khởi tạo (~1–2 phút).
4. Ghi lại **Project ref** (chuỗi 20 ký tự trong `https://<ref>.supabase.co`) — dùng để tạo username pooler ở mục 4.

### 1.3. Lấy thông tin kết nối

| Thông tin | Lấy ở đâu | Dùng cho |
|---|---|---|
| Project URL | **Connect** dialog (góc trên Dashboard) hoặc **Project Settings → API Keys** | Web app |
| Publishable key / anon key | Cùng chỗ **Connect** → mục API keys, hoặc **Settings → API Keys** | Web app (khóa công khai, RLS bảo vệ dữ liệu) |
| Pooler host + port, user | **Connect** → **Session pooler** (trỏ tới `aws-[INDEX]-[region].pooler.supabase.com:5432`, user `postgres.<project-ref>`) | Power BI |
| Database password | Thiết lập lúc tạo project | Power BI (nhập khi Refresh lần đầu) |

> **Lưu ý tên khóa (2025–2026):** Supabase đang thay khóa `anon` JWT (`eyJ...`) dài hạn bằng **publishable key** (`sb_publishable_...`), và bỏ `service_role` dần từ đầu 2027. Web app chỉ cần **khóa công khai** (publishable hoặc anon) — entry nhãn ghi "Anon key" trong app vẫn nhận cả hai loại. **Không bao giờ** dán `service_role` / `sb_secret_` vào web app hay file trong repo.

---

## 2. Chạy `supabase_schema_and_seed.sql`

### 2.1. Chạy file

1. Supabase Dashboard → **SQL Editor** → **New query**.
2. Mở [`supabase_schema_and_seed.sql`](../database/supabase_schema_and_seed.sql) → copy toàn bộ → dán → **Run** (⌘/Ctrl + Enter).
3. File chạy trong **1 transaction** (`begin; … commit;`): nếu 1 câu lỗi, toàn bộ được rollback. Chạy lại từ đầu vẫn được: đầu file có `drop … if exists` theo đúng thứ tự khóa ngoại.

File làm theo thứ tự: DROP → 7 bảng DDL + CHECK/UNIQUE/FK → index → COMMENT metadata → view `v_order_summary` → seed (5 categories, 15 products, 8 customers, 4 employees, 24 orders, 47 order_items, 60 inventory_logs) → RPC `create_order` / `create_product` → bật RLS + policy + grant.

### 2.2. Kiểm tra 7 bảng sau khi chạy

Chạy trong SQL Editor:

```sql
select 'categories' t, count(*) from public.categories
union all select 'products',       count(*) from public.products        -- kỳ vọng 15
union all select 'customers',      count(*) from public.customers       -- 8
union all select 'employees',      count(*) from public.employees       -- 4
union all select 'orders',         count(*) from public.orders          -- 24
union all select 'order_items',    count(*) from public.order_items     -- 47
union all select 'inventory_logs', count(*) from public.inventory_logs  -- 60
order by 1;
```

Kỳ vọng **toàn bộ 7 bảng có dòng**, số liệu đúng như cột "kỳ vọng" ở trên.

### 2.3. Kiểm tra cấu trúc & RLS

```sql
-- 1) Danh sách cột (metadata COMMENT)
select table_name, column_name, data_type, is_nullable
from information_schema.columns
where table_schema = 'public' and table_name in
  ('categories','products','customers','employees','orders','order_items','inventory_logs')
order by table_name, ordinal_position;

-- 2) COMMENT trên bảng (tiêu chí "Schema & Metadata")
select relname, obj_description(oid) from pg_class
where relnamespace = 'public'::regnamespace and relkind = 'r' order by 1;

-- 3) RLS đã bật cho cả 7 bảng chưa
select relname, relrowsecurity from pg_class
where relnamespace = 'public'::regnamespace and relkind = 'r'
  and relname in ('categories','products','customers','employees','orders','order_items','inventory_logs')
order by 1;                       -- kỳ vọng relrowsecurity = true cho cả 7

-- 4) Policy hiện có
select tablename, policyname, cmd from pg_policies
where schemaname = 'public' order by 1, 2;
```

Kỳ vọng policy: 7 policy `*_select_all` (SELECT) trên cả 7 bảng + 1 policy `customers_insert_anon` (INSERT) trên `customers`. Không bảng nào khác có policy INSERT/UPDATE/DELETE.

### 2.4. Kiểm tra toàn vẹn dữ liệu mẫu

```sql
-- Doanh thu đơn completed — số kiểm đối Power BI
select sum(oi.quantity * oi.unit_price) as total_revenue
from public.order_items oi join public.orders o using (order_id)
where o.status = 'completed';                    -- kỳ vọng 19210000

-- Tồn kho luôn khớp tổng nhật ký (kỳ vọng 0 dòng)
select p.sku, p.stock_quantity, coalesce(sum(l.change_qty), 0) as ledger_sum
from public.products p left join public.inventory_logs l using (product_id)
group by p.sku, p.stock_quantity
having p.stock_quantity <> coalesce(sum(l.change_qty), 0);

-- 3 SKU tồn kho thấp (GD002, GD001, PK002)
select sku, name, stock_quantity, reorder_level from public.products
where is_active and stock_quantity <= reorder_level order by sku;

-- View tổng hợp đơn hàng
select * from public.v_order_summary order by order_id desc, sku limit 20;
```

### 2.5. Thử RPC `create_order`

Trong SQL Editor (role `postgres`):

```sql
-- Tạo 1 đơn 2 dòng: sản phẩm 1 × 1, sản phẩm 12 × 2
select public.create_order(
  1,   -- customer_id (Nguyễn Văn An)
  1,   -- employee_id (Nguyễn Thị Mai)
  '[{"product_id": 1, "quantity": 1}, {"product_id": 12, "quantity": 2}]'::jsonb
) as new_order_id;
```

Kiểm tra kết quả:

```sql
select order_id, order_code, status from public.orders order by order_id desc limit 1;
select sku, stock_quantity from public.products where product_id in (1, 12);
select * from public.inventory_logs order by log_id desc limit 3;
```

Tồn kho của 2 sản phẩm giảm đúng 1 và 2; `inventory_logs` có 2 dòng `sale` âm gắn `order_id` mới.

Thử **thiếu hàng** — phải bị chặn (RAISE EXCEPTION, không tạo đơn):

```sql
-- GD002 (product_id 11) chỉ còn 5 → xin 999 bị từ chối:
select public.create_order(1, 1, '[{"product_id": 11, "quantity": 999}]'::jsonb);
-- ERROR:  Sản phẩm "Giày chạy bộ" không đủ tồn kho (còn 5, yêu cầu 999)
```

### 2.6. Chạy lại file (idempotent)

Chạy lại toàn bộ `supabase_schema_and_seed.sql` từ đầu để về đúng trạng thái seed (24 đơn, doanh thu 19.210.000 ₫). Các đơn thử ở 2.5 sẽ bị xoá cùng toàn bộ dữ liệu.

---

## 3. Web app nhập liệu (`index.html`)

### 3.1. Mở app

1. Mở [`index.html`](../index.html) trực tiếp bằng Chrome/Edge/Firefox (double-click; không cần server).
2. Màn hình **Kết nối tới Supabase** hiện ra → dán **Project URL** và **Anon key** (publishable/anon) → **Kết nối & kiểm tra**.
3. App lưu cấu hình vào `localStorage` (khóa `mis-store-supabase-config`); lần mở sau tự kết nối. **Ngắt kết nối** xoá khóa này.

> Anon key là khóa công khai, an toàn để dán vào trình duyệt; dữ liệu ghi bị ràng buộc bởi RLS (mục 2.3) và RPC `SECURITY DEFINER`.

### 3.2. Các tab & thao tác

| Tab | Ghi vào đâu | Cách dùng |
|---|---|---|
| **Tạo đơn hàng** | RPC `create_order` (orders + order_items + trừ kho + inventory_logs) | Chọn khách hàng, nhân viên; thêm dòng sản phẩm (dropdown hiển thị SKU – tên – giá · tồn); nhập số lượng → thấy *Thành tiền* và *Tổng tiền tạm tính* → **Lưu đơn hàng** |
| **Khách hàng** | INSERT trực tiếp `customers` | Họ tên*, SĐT* (10 số bắt đầu 0), Email, Thành phố → **Thêm khách hàng** |
| **Sản phẩm** | RPC `create_product` (products + tồn kho ban đầu + inventory_logs `import`) | SKU*, danh mục*, tên*, đơn giá (VND)*, tồn kho ban đầu*, ngưỡng cảnh báo (mặc định 10), mô tả → **Thêm sản phẩm** |
| **Đơn gần đây** | Đọc view `v_order_summary` | Bảng 80 dòng chi tiết mới nhất, gom theo đơn (mã đơn, thời gian, khách, nhân viên, sản phẩm, tổng tiền, trạng thái) |

Thanh trên cùng hiển thị trạng thái kết nối (**Chưa kết nối / Đang kiểm tra / Đã kết nối**), nút **Làm mới** và 4 số tổng hợp (Đơn hàng gần đây · Sản phẩm · Khách hàng · Tồn kho thấp).

### 3.3. Validation hai lớp (client + DB)

| Trường | Kiểm ở web app (client) | Kiểm ở DB / RPC (lớp cuối) |
|---|---|---|
| Khách hàng / nhân viên khi tạo đơn | Bắt buộc chọn | `Khách hàng không tồn tại`, `Nhân viên không tồn tại` |
| Dòng hàng | ≥ 1 dòng; phải chọn sản phẩm; không trùng sản phẩm; sản phẩm `is_active` | `Đơn hàng phải có ít nhất một sản phẩm`; `Sản phẩm bị trùng hoặc không hợp lệ trong đơn` |
| Số lượng | Số nguyên dương; **≤ tồn kho** (`max` trên ô nhập; thông báo `"<tên>" chỉ còn N sản phẩm trong kho`) | `Số lượng sản phẩm % phải là số nguyên dương`; `không đủ tồn kho (còn %, yêu cầu %)` — kiểm trong transaction `SELECT … FOR UPDATE` |
| Khách hàng — họ tên | Bắt buộc, ≥ 2 ký tự | `full_name NOT NULL` |
| Khách hàng — SĐT | Regex `^0\d{9}$` | `CHECK (phone ~ '^0[0-9]{9}$')`; `UNIQUE` → app hiện "Số điện thoại này đã tồn tại trong hệ thống." |
| Khách hàng — email | Regex `^[^@\s]+@[^@\s]+\.[^@\s]+$` (nếu nhập) | `CHECK` cùng regex; `UNIQUE` → "Email này đã được đăng ký." |
| Sản phẩm — SKU | Bắt buộc, `^[A-Za-z0-9_-]{2,20}$` | `sku UNIQUE` → "Mã SKU đã tồn tại. Vui lòng chọn mã khác." |
| Sản phẩm — đơn giá | Số dương | `CHECK (unit_price > 0)` |
| Sản phẩm — tồn kho ban đầu / ngưỡng | Số nguyên ≥ 0 | `Tồn kho ban đầu phải >= 0`; `CHECK (stock_quantity >= 0)`, `CHECK (reorder_level >= 0)` |

Khi gửi đơn: nút đổi thành **Đang ghi đơn…** (chống double-submit). Thành công → toast `Đã tạo đơn HD-…` kèm dòng cảnh báo xanh "Đơn … đã được ghi vào Supabase" và danh sách dữ liệu tự tải lại.

### 3.4. Kịch bản test E2E thủ công

| # | Thao tác | Kết quả kỳ vọng |
|---|---|---|
| a | Tab **Tạo đơn hàng** → chọn khách 1, nhân viên 1, dòng 1: `GD001` (Giày sneaker trắng, tồn 8) × 1 → **Lưu đơn hàng** | Toast thành công; ở **Đơn gần đây** đơn mới xuất hiện trên cùng; ở Supabase `products` GD001 giảm 8 → 7; `inventory_logs` có dòng `sale -1`; refresh Power BI → `Total Revenue` tăng 850.000 ₫ |
| b | Chọn dòng `GD002` (tồn 5), nhập số lượng `10` | Ô số lượng/nút lưu bị chặn, hiện lỗi đỏ ngay dưới dòng: `…"Giày chạy bộ" chỉ còn 5 sản phẩm trong kho.` — không có request gửi đi |
| c | Bỏ qua giao diện: gọi thẳng REST RPC `create_order` từ DevTools → Console (thay `<URL>` và `<KEY>` bằng Project URL / anon key): `await fetch('<URL>/rest/v1/rpc/create_order', {method:'POST', headers:{'apikey':'<KEY>','Authorization':'Bearer <KEY>','Content-Type':'application/json'}, body: JSON.stringify({p_customer_id:1, p_employee_id:1, p_items:[{product_id:11, quantity:999}]})}).then(r=>r.text())` *(hoặc chạy SQL ở mục 2.5)* | HTTP 400, thông điệp từ DB: `Sản phẩm "Giày chạy bộ" không đủ tồn kho (còn 5, yêu cầu 999)`; không tạo đơn, không thay đổi tồn kho |
| d | Tab **Khách hàng** → nhập SĐT đã có `0901110001` (Nguyễn Văn An) | Toast lỗi "Không thể thêm khách hàng" — mô tả "Số điện thoại này đã tồn tại trong hệ thống." |
| e | Tab **Sản phẩm** → SKU `AT001` (đã có) | Toast lỗi "Mã SKU đã tồn tại. Vui lòng chọn mã khác." |
| f | Chưa kết nối (sai key / chưa chạy SQL) → **Kết nối & kiểm tra** | Toast "Kết nối thất bại"; app vẫn ở màn hình nhập cấu hình |

Kịch bản trên giả định CSDL đang ở trạng thái seed sạch (GD001 tồn 8, GD002 tồn 5) — nếu vừa làm mục 2.5, chạy lại `supabase_schema_and_seed.sql` (mục 2.6) trước. Sau khi test xong, chạy lại file lần nữa để dữ liệu về seed chuẩn (19.210.000 ₫, 21 đơn completed).

> **Chụp ảnh cho báo cáo Word:** nên lấy 3 ảnh — (1) form Tạo đơn hàng đủ dòng + tổng tiền, (2) lỗi validation đỏ dưới dòng hàng, (3) toast thành công + bảng Supabase Table Editor bên cạnh.

### 3.5. Chạy dev / build lại `index.html` (khi sửa mã)

```bash
export NVM_DIR="$HOME/.nvm" && source "$NVM_DIR/nvm.sh" && nvm use 22
cd webapp
pnpm install
pnpm dev                 # dev server
pnpm run lint            # oxlint
pnpm run build:index     # = pnpm run build (tsc + vite → dist/) + node scripts/inline.mjs
                         #   → ghi đè file index.html ở thư mục gốc dự án
```

---

## 4. Kết nối Power BI với Supabase

### 4.1. Vì sao phải dùng **Session pooler**

| Kiểu kết nối | Host:port | IP | Ghi chú |
|---|---|---|---|
| Direct connection | `db.<project-ref>.supabase.co:5432` | **IPv6** (trừ khi mua add-on IPv4) | Power BI Desktop trên mạng IPv4-only sẽ **timeout** |
| **Shared pooler — Session mode** | `aws-[INDEX]-<region>.pooler.supabase.com:5432` | **IPv4** | **Khuyến nghị** cho Power BI / công cụ BI / client không kiểm soát mạng |
| Shared pooler — Transaction mode | `aws-[INDEX]-<region>.pooler.supabase.com:6543` | IPv4 | Cho serverless; **không hỗ trợ prepared statements** |

- `[INDEX]` là chỉ số cụm pooler, **không suy ra được từ tên region** → luôn copy đúng host từ hộp thoại **Connect → Session pooler**.
- Username cho pooler là `postgres.<project-ref>` (direct connection thì chỉ `postgres`).
- Mật khẩu là **Database password** đã đặt khi tạo project.

### 4.2. Điền 2 tham số `Server` / `Database` của dự án PBIP

Model đã dùng `PostgreSQL.Database(Server, Database)` (chế độ **Import**), 2 tham số nằm ở `powerbi/Bao_Cao.SemanticModel/definition/expressions.tmdl`:

| Tham số | Giá trị |
|---|---|
| `Server` | `aws-[INDEX]-<region>.pooler.supabase.com:5432` (copy từ **Connect → Session pooler**) |
| `Database` | `postgres` |

Cách đổi trên Power BI Desktop:

1. *File → Options → Preview features* → bật **Power BI Project (.pbip) save option**.
2. *File → Open* → `powerbi/Bao_Cao.pbip`.
3. **Home → Transform data → Edit parameters** (hoặc **Transform data → Manage parameters**): sửa `Server` → **OK**.
4. **Home → Refresh**.
5. Lần Refresh đầu tiên Power BI hỏi **credential PostgreSQL**: chọn *Authentication* = **Database** → User name `postgres.<project-ref>`, Password = Database password → **Connect**. Nếu Power BI cảnh báo kết nối chưa được mã hoá (không tin chứng chỉ máy chủ), chọn **OK** để tiếp tục; muốn mã hoá có xác thực đầy đủ thì cài chứng chỉ gốc của Supabase (*Database settings → SSL Configuration → Download Certificate*) vào Trusted Root của Windows.

> Cách khác nếu không dùng PBIP: **Home → Get data → PostgreSQL database** → nhập Server, Database `postgres` → chọn **Import** → chọn đúng 7 bảng trong Navigator. Với PBIP, **không cần** bước này vì Power Query đã viết sẵn.

### 4.3. Lưu `.pbix`

Sau khi Refresh xong: **File → Save As** → `powerbi/Bao_Cao.pbix` (đúng tên trong kế hoạch Phase 4).

---

## 5. Power Query — từng biến đổi

Tất cả partition nằm sẵn trong `powerbi/Bao_Cao.SemanticModel/definition/tables/*.tmdl` (mode `import`). Muốn xem/sửa trực quan: **Transform data → Power Query Editor** → chọn bảng ở panel trái → **Advanced Editor** để thấy đúng M code dưới đây.

### 5.1. Bảng `Fact_Sales` (từ `order_items` ⋈ `orders`)

Mục đích: 1 dòng = 1 dòng chi tiết đơn (47 dòng ở seed), có sẵn doanh thu và ngày giờ VN.

```powerquery
let
    Source = PostgreSQL.Database(Server, Database),
    orders = Source{[Schema = "public", Item = "orders"]}[Data],
    items = Source{[Schema = "public", Item = "order_items"]}[Data],
    #"Merged orders" = Table.NestedJoin(items, {"order_id"}, orders, {"order_id"}, "ord", JoinKind.Inner),
    #"Expanded orders" = Table.ExpandTableColumn(#"Merged orders", "ord",
        {"order_code", "customer_id", "employee_id", "order_date", "status"},
        {"order_code", "customer_id", "employee_id", "order_date", "status"}),
    #"Typed order timestamp" = Table.TransformColumnTypes(#"Expanded orders", {{"order_date", type datetimezone}}),
    #"Added order local date" = Table.AddColumn(#"Typed order timestamp", "order_local_date",
        each Date.From(DateTimeZone.SwitchZone([order_date], 7)), type date),
    #"Typed order local date" = Table.TransformColumnTypes(#"Added order local date", {{"order_local_date", type date}}),
    #"Added revenue" = Table.AddColumn(#"Typed order local date", "revenue",
        each [quantity] * [unit_price], Currency.Type),
    #"Added completed revenue" = Table.AddColumn(#"Added revenue", "completed_revenue",
        each if [status] = "completed" then [revenue] else 0, Currency.Type),
    #"Selected columns" = Table.SelectColumns(#"Added completed revenue",
        {"order_id", "order_code", "order_local_date", "order_date", "status", "customer_id",
         "employee_id", "product_id", "quantity", "unit_price", "revenue", "completed_revenue"}),
    #"Renamed columns" = Table.RenameColumns(#"Selected columns",
        {{"order_local_date", "order_day"}, {"order_date", "order_timestamp"}, {"status", "order_status"}}),
    #"Changed types" = Table.TransformColumnTypes(#"Renamed columns",
        {{"order_id", Int64.Type}, {"order_code", type text}, {"order_day", type date},
         {"order_timestamp", type datetimezone}, {"order_status", type text}, {"customer_id", Int64.Type},
         {"employee_id", Int64.Type}, {"product_id", Int64.Type}, {"quantity", Int64.Type},
         {"unit_price", Currency.Type}, {"revenue", Currency.Type}, {"completed_revenue", Currency.Type}}, "en-US")
in
    #"Changed types"
```

Điểm cần giải thích:
- `DateTimeZone.SwitchZone(order_date, 7)` quy đổi `timestamptz` (UTC) về **giờ Việt Nam UTC+7** rồi cắt ngày → `order_day`.
- `revenue = quantity × unit_price` (cột dẫn xuất, **không lưu** `total_amount` trong CSDL nguồn — giữ 3NF).
- `completed_revenue` = `revenue` nếu đơn `completed`, ngược lại `0`; cột phụ trợ cho **bộ lọc TopN** (Power BI TopN filter chỉ aggregate được cột, không aggregate được measure có `CALCULATE`).

### 5.2. `Fact_Inventory` (từ `products`)

```powerquery
let
    Source = PostgreSQL.Database(Server, Database),
    products = Source{[Schema = "public", Item = "products"]}[Data],
    #"Selected columns" = Table.SelectColumns(products, {"product_id", "stock_quantity", "reorder_level", "unit_price", "is_active"}),
    #"Added inventory value" = Table.AddColumn(#"Selected columns", "inventory_value",
        each [stock_quantity] * [unit_price], Currency.Type),
    #"Added low stock flag" = Table.AddColumn(#"Added inventory value", "is_low_stock",
        each if [is_active] and [stock_quantity] <= [reorder_level] then 1 else 0, Int64.Type),
    #"Changed types" = Table.TransformColumnTypes(#"Added low stock flag",
        {{"product_id", Int64.Type}, {"stock_quantity", Int64.Type}, {"reorder_level", Int64.Type},
         {"unit_price", Currency.Type}, {"is_active", type logical}, {"inventory_value", Currency.Type},
         {"is_low_stock", Int64.Type}}, "en-US")
in
    #"Changed types"
```

### 5.3. `Dim_Products` (từ `products` ⋈ `categories`)

```powerquery
let
    Source = PostgreSQL.Database(Server, Database),
    products = Source{[Schema = "public", Item = "products"]}[Data],
    categories = Source{[Schema = "public", Item = "categories"]}[Data],
    #"Merged categories" = Table.NestedJoin(products, {"category_id"}, categories, {"category_id"}, "cat", JoinKind.LeftOuter),
    #"Expanded categories" = Table.ExpandTableColumn(#"Merged categories", "cat", {"name"}, {"category_name"}),
    #"Removed technical columns" = Table.RemoveColumns(#"Expanded categories", {"description", "created_at"}),
    #"Renamed columns" = Table.RenameColumns(#"Removed technical columns", {{"name", "product_name"}}),
    #"Added low stock flag" = Table.AddColumn(#"Renamed columns", "is_low_stock",
        each if [is_active] and [stock_quantity] <= [reorder_level] then 1 else 0, Int64.Type),
    #"Changed types" = Table.TransformColumnTypes(#"Added low stock flag",
        {{"product_id", Int64.Type}, {"category_id", Int64.Type}, {"sku", type text}, {"product_name", type text},
         {"unit_price", Currency.Type}, {"stock_quantity", Int64.Type}, {"reorder_level", Int64.Type},
         {"is_active", type logical}, {"category_name", type text}, {"is_low_stock", Int64.Type}}, "en-US")
in
    #"Changed types"
```

**Gộp `categories` vào `Dim_Products`** (thay vì để 1 bảng chiều riêng nối qua `products`) → star schema **phẳng** (tránh snowflake), không phải tạo quan hệ 2 bậc.

### 5.4. `Dim_Customers` (từ `customers` + `orders`)

```powerquery
let
    Source = PostgreSQL.Database(Server, Database),
    customers = Source{[Schema = "public", Item = "customers"]}[Data],
    orders = Source{[Schema = "public", Item = "orders"]}[Data],
    #"Removed technical columns" = Table.RemoveColumns(customers, {"created_at"}),
    #"Selected order keys" = Table.TransformColumnTypes(
        Table.SelectColumns(orders, {"customer_id", "order_date"}),
        {{"customer_id", Int64.Type}, {"order_date", type datetimezone}}),
    #"First order per customer" = Table.Group(#"Selected order keys", {"customer_id"},
        {{"first_order_date", each List.Min([order_date]), type datetimezone}}),
    #"First order date day" = Table.TransformColumnTypes(
        Table.AddColumn(#"First order per customer", "first_order_date_day",
            each Date.From(DateTimeZone.SwitchZone([first_order_date], 7)), type date),
        {{"first_order_date_day", type date}}),
    #"Merged first order" = Table.NestedJoin(#"Removed technical columns", {"customer_id"},
        Table.SelectColumns(#"First order date day", {"customer_id", "first_order_date_day"}),
        {"customer_id"}, "first_order", JoinKind.LeftOuter),
    #"Expanded first order" = Table.ExpandTableColumn(#"Merged first order", "first_order", {"first_order_date_day"}),
    #"Renamed columns" = Table.RenameColumns(#"Expanded first order",
        {{"full_name", "customer_name"}, {"first_order_date_day", "first_order_date"}}),
    #"Changed types" = Table.TransformColumnTypes(#"Renamed columns",
        {{"customer_id", Int64.Type}, {"customer_name", type text}, {"phone", type text}, {"email", type text},
         {"city", type text}, {"first_order_date", type date}}, "en-US")
in
    #"Changed types"
```

`first_order_date` = ngày **đặt hàng đầu tiên** của khách (mọi trạng thái, quy về giờ VN) → nguồn cho measure `New Customers`.

### 5.5. `Dim_Employees`

```powerquery
let
    Source = PostgreSQL.Database(Server, Database),
    employees = Source{[Schema = "public", Item = "employees"]}[Data],
    #"Removed columns" = Table.RemoveColumns(employees, {"email"}),
    #"Renamed columns" = Table.RenameColumns(#"Removed columns", {{"full_name", "employee_name"}}),
    #"Changed types" = Table.TransformColumnTypes(#"Renamed columns",
        {{"employee_id", Int64.Type}, {"employee_code", type text}, {"employee_name", type text}, {"role", type text},
         {"phone", type text}, {"hired_at", type date}, {"is_active", type logical}}, "en-US")
in
    #"Changed types"
```

### 5.6. `Dim_Date` — bảng ngày (162 ngày: 2025-01-08 → 2025-06-18)

```powerquery
let
    Source = PostgreSQL.Database(Server, Database),
    orders = Source{[Schema = "public", Item = "orders"]}[Data],
    typedOrders = Table.TransformColumnTypes(Table.SelectColumns(orders, {"order_date"}), {{"order_date", type datetimezone}}),
    orderDays = Table.AddColumn(typedOrders, "day", each Date.From(DateTimeZone.SwitchZone([order_date], 7)), type date),
    minDate = List.Min(orderDays[day]),
    maxDate = List.Max(orderDays[day]),
    dateList = List.Dates(minDate, Duration.Days(maxDate - minDate) + 1, #duration(1, 0, 0, 0)),
    dateTable = Table.FromList(dateList, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
    typed = Table.TransformColumnTypes(dateTable, {{"Date", type date}}),
    addYear = Table.AddColumn(typed, "Year", each Date.Year([Date]), Int64.Type),
    addQuarter = Table.AddColumn(addYear, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    addYearQuarter = Table.AddColumn(addQuarter, "YearQuarter",
        each Text.From(Date.Year([Date])) & "-Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    addYearMonth = Table.AddColumn(addYearQuarter, "YearMonth", each Date.ToText([Date], [Format = "yyyy-MM"]), type text),
    addMonthNo = Table.AddColumn(addYearMonth, "MonthNo", each Date.Month([Date]), Int64.Type),
    addMonthYear = Table.AddColumn(addMonthNo, "MonthYear", each Date.ToText([Date], [Format = "MM/yyyy"]), type text),
    addMonthName = Table.AddColumn(addMonthYear, "MonthName", each "Tháng " & Text.From(Date.Month([Date])), type text),
    addYearMonthNo = Table.AddColumn(addMonthName, "YearMonthNo", each Date.Year([Date]) * 100 + Date.Month([Date]), Int64.Type),
    addDayOfWeek = Table.AddColumn(addYearMonthNo, "DayOfWeek",
        each {"Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"}{Date.DayOfWeek([Date], Day.Monday)}, type text),
    removed = Table.SelectColumns(addDayOfWeek,
        {"Date", "Year", "Quarter", "YearQuarter", "YearMonth", "YearMonthNo", "MonthNo", "MonthName", "MonthYear", "DayOfWeek"})
in
    removed
```

- `YearMonthNo` = năm × 100 + tháng (VD `202501`) — **cột sắp xếp duy nhất** để `YearMonth` / `MonthYear` sắp đúng thứ tự thời gian (`sortByColumn`, xem 6.3).
- 10 cột TMDL tương ứng (gồm `YearMonthNo` ẩn): `Date`, `Year`, `Quarter`, `YearQuarter`, `YearMonth`, `YearMonthNo`, `MonthNo`, `MonthName`, `MonthYear`, `DayOfWeek`.

### 5.7. Tóm tắt 6 bảng sau Power Query

| Bảng | Nguồn Supabase | Số dòng ở seed | Cột dẫn xuất tạo trong Power Query |
|---|---|---|---|
| `Fact_Sales` | `order_items` ⋈ `orders` | 47 | `order_day`, `revenue`, `completed_revenue` |
| `Fact_Inventory` | `products` | 15 | `inventory_value`, `is_low_stock` |
| `Dim_Products` | `products` ⋈ `categories` | 15 | `category_name`, `is_low_stock` |
| `Dim_Customers` | `customers` + Group `orders` | 8 | `first_order_date` |
| `Dim_Employees` | `employees` | 4 | (đổi tên `employee_name`) |
| `Dim_Date` | `orders.order_date` + `List.Dates` | 162 | 9 cột lịch (Year … DayOfWeek) |
| `_Measures` | bảng rỗng `#table(...)` | 0 | 39 measure DAX |

---

## 6. Mô hình Star Schema & quan hệ

### 6.1. Sơ đồ

```
        Dim_Products 1 ───< * Fact_Sales >* ─── 1 Dim_Customers
             │ 1                   │ *
             │                     │ *
             │ *                   │
        Fact_Inventory       1 ── Dim_Date (Date)
                                  │
                            Dim_Employees 1 ───< * Fact_Sales
```

### 6.2. 5 quan hệ (mỗi quan hệ Nhiều–Một, lọc một chiều)

| Từ (nhiều) | Đến (một) | Khóa | Ý nghĩa |
|---|---|---|---|
| `Fact_Sales.customer_id` | `Dim_Customers.customer_id` | `customer_id` | 1 khách ↔ nhiều dòng hàng |
| `Fact_Sales.employee_id` | `Dim_Employees.employee_id` | `employee_id` | 1 nhân viên ↔ nhiều dòng hàng |
| `Fact_Sales.product_id` | `Dim_Products.product_id` | `product_id` | 1 sản phẩm ↔ nhiều dòng hàng |
| `Fact_Sales.order_day` | `Dim_Date.Date` | Ngày (giờ VN) | 1 ngày ↔ nhiều dòng hàng |
| `Fact_Inventory.product_id` | `Dim_Products.product_id` | `product_id` | 1 sản phẩm ↔ 1 dòng tồn kho |

- Tất cả đều **Many-to-One (*:1)**, **Single** cross-filter (từ chiều → fact), **Active**, không quan hệ nhiều-nhiều, không bảng mồ côi.
- Cột khóa bị ẩn (`isHidden`), `Dim_Date.Date` là `isKey`; `Dim_Date` có `dataCategory: Time` → **Mark as date table**.

### 6.3. Vài cấu hình cột bắt buộc

| Bảng | Cột | Thiết lập | Lý do |
|---|---|---|---|
| `Dim_Date` | `YearMonth`, `MonthYear` | **Sort by column = `YearMonthNo`** | `Date` không duy nhất trên 1 nhãn tháng (162 dòng/6 nhãn); `YearMonthNo` duy nhất 1-1 |
| `Dim_Date` | `MonthName` | **Sort by column = `MonthNo`** | `MonthNo` duy nhất theo tháng trong năm |
| `Dim_Date` | `Date` | Data category = *Time* (cả bảng), `isKey` | Mark as date table cho Time Intelligence |
| `Dim_Products` | `unit_price`, `stock_quantity`, `reorder_level` | Summarize = **Don't summarize** | Là thuộc tính chiều, không sum (tránh cộng nhầm giá) |
| `Fact_Sales` | `order_id`, `customer_id`, `employee_id`, `product_id` | Ẩn | Khóa kỹ thuật; `order_id` vẫn dùng cho `DISTINCTCOUNT` |
| `Fact_Inventory` | `product_id` | Ẩn | Khóa nối `Dim_Products` |

### 6.4. Ẩn cột & bảng

- Cột kỹ thuật/tham số ẩn: `Dim_Date[MonthNo, YearMonthNo]`, `Dim_Customers[customer_id, first_order_date]`, `Dim_Employees[employee_id, hired_at]`, `Dim_Products[product_id, category_id, is_low_stock]`, `Fact_Sales[order_id, order_timestamp, customer_id, employee_id, product_id, completed_revenue]`, `Fact_Inventory[product_id]`.
- `_Measures` bảng rỗng chứa 39 measure (5 thư mục) — duy nhất các measure, không cột dữ liệu.

---

## 7. Thư viện DAX

> Bảng tra đầy đủ **39 measure** (công thức + mô tả + format) nằm ở [`DAX_Library.md`](../powerbi/DAX_Library.md) — sinh tự động từ TMDL nên luôn khớp model.
> Quy ước: measure doanh thu mặc định lọc `'Fact_Sales'[order_status] = "completed"` (đơn `pending`/`cancelled` không tính doanh thu). Các measure `… All Statuses` phục vụ đối chiếu.

### 7.1. 8 measure cốt lõi theo kế hoạch Phase 4

**1. `Total Revenue`** — Tổng doanh thu đơn completed = SUM(quantity × unit_price). Kỳ vọng **19.210.000 ₫**.

```dax
CALCULATE( SUM('Fact_Sales'[revenue]), 'Fact_Sales'[order_status] = "completed" )
```

**2. `Total Orders`** — Số đơn completed. Kỳ vọng **21**.

```dax
CALCULATE( DISTINCTCOUNT('Fact_Sales'[order_id]), 'Fact_Sales'[order_status] = "completed" )
```

**3. `Total Quantity`** — Tổng số lượng sản phẩm đã bán. Kỳ vọng **54**.

```dax
CALCULATE( SUM('Fact_Sales'[quantity]), 'Fact_Sales'[order_status] = "completed" )
```

**4. `Avg Order Value`** — Giá trị trung bình mỗi đơn. Kỳ vọng **~914.762 ₫**.

```dax
DIVIDE( [Total Revenue], [Total Orders] )
```

**5. `Total Inventory Value`** — Giá trị tồn kho hiện tại (chỉ sản phẩm `is_active`). Kỳ vọng **361.880.000 ₫**.

```dax
CALCULATE( SUM('Fact_Inventory'[inventory_value]), 'Fact_Inventory'[is_active] = TRUE() )
```

**6. `MoM Growth %`** — Tăng trưởng doanh thu tháng gần nhất trong ngữ cảnh so với tháng liền trước. Toàn kỳ = **−43,7%** (T6 1.880.000 ₫ vs T5 3.340.000 ₫).

```dax
VAR maxDate = MAX('Dim_Date'[Date])
VAR curStart = DATE(YEAR(maxDate), MONTH(maxDate), 1)
VAR curEnd = EOMONTH(maxDate, 0)
VAR prevStart = EOMONTH(maxDate, -2) + 1
VAR prevEnd = EOMONTH(maxDate, -1)
VAR curRev = CALCULATE( [Total Revenue], REMOVEFILTERS('Dim_Date'), 'Dim_Date'[Date] >= curStart, 'Dim_Date'[Date] <= curEnd )
VAR prevRev = CALCULATE( [Total Revenue], REMOVEFILTERS('Dim_Date'), 'Dim_Date'[Date] >= prevStart, 'Dim_Date'[Date] <= prevEnd )
RETURN DIVIDE( curRev - prevRev, prevRev )
```

*Tại sao không dùng `DATEADD`/`SAMEPERIODLASTYEAR`?* Vì measure này phải đúng cả khi ngữ cảnh là **toàn bộ 6 tháng** (KPI tổng) lẫn khi lọc 1 tháng — nó luôn lấy tháng dương lịch của ngày lớn nhất trong ngữ cảnh (`MAX(Dim_Date[Date])`) rồi so với tháng trước đó.

**7. `Low Stock Count`** — Số SKU đang bán có `stock_quantity <= reorder_level`. Kỳ vọng **3** (GD002, GD001, PK002).

```dax
CALCULATE( SUM('Fact_Inventory'[is_low_stock]), 'Fact_Inventory'[is_active] = TRUE() )
```

**8. `Top Product Rank`** — Xếp hạng sản phẩm theo doanh thu trong ngữ cảnh đang lọc.

```dax
IF( ISINSCOPE('Dim_Products'[product_name]),
    RANKX( ALLSELECTED('Dim_Products'[product_name]), [Total Revenue], , DESC, DENSE ),
    BLANK() )
```

`ISINSCOPE` trả `BLANK()` ở cấp tổng để bảng không hiện số hạng vô nghĩa.

### 7.2. Các measure tăng trưởng & khách hàng

| Measure | Công thức | Ghi chú |
|---|---|---|
| `MoM Growth Amount` | cùng 7 VAR như `MoM Growth %`, `RETURN curRev - prevRev` | Chênh lệch tuyệt đối (VND) |
| `Running Revenue` | `CALCULATE( [Total Revenue], FILTER( ALLSELECTED('Dim_Date'[Date]), 'Dim_Date'[Date] <= MAX('Dim_Date'[Date]) ) )` | Luỹ kế theo ngày |
| `Revenue YTD` | `TOTALYTD( [Total Revenue], 'Dim_Date'[Date] )` | Đầu năm tới ngày xét |
| `New Customers` | `CALCULATE( DISTINCTCOUNT('Fact_Sales'[customer_id]), FILTER( ALLSELECTED('Dim_Customers'), 'Dim_Customers'[first_order_date] >= minMonth && 'Dim_Customers'[first_order_date] <= maxMonth ), 'Fact_Sales'[order_status] = "completed" )` | `minMonth/maxMonth = MIN/MAX('Dim_Date'[Date])`; `ALLSELECTED` giữ bộ lọc ngoài visual (thành phố) — nếu dùng `ALL` thì khi lọc 1 thành phố sẽ đếm cả khách thành phố khác |
| `Returning Customers` | `[Total Customers] - [New Customers]` | Từng tháng: T1 0, T2 2, T3 2, T4 4, T5 3, T6 2 |
| `Repeat Rate %` | `DIVIDE( [Repeat Customers], [Total Customers] )` | `Repeat Customers` = `COUNTROWS( FILTER( VALUES('Dim_Customers'[customer_name]), [Total Orders] >= 2 ) )` |
| `Revenue Share %` | `DIVIDE( [Total Revenue], CALCULATE( [Total Revenue], ALLSELECTED() ) )` | Tỷ trọng sản phẩm trong bảng Top 5 |
| `Top 5 Concentration %` | `DIVIDE( [Top 5 Products Revenue], [Total Revenue] )` · `Top 5 Products Revenue = CALCULATE( [Total Revenue], TOPN( 5, ALLSELECTED('Dim_Products'[product_name]), [Total Revenue], DESC ) )` | Tập trung Top 5 = **53,7%** (10.310.000 / 19.210.000) |
| `Stock Status` / `Stock Status Color` | `SWITCH( TRUE(), qty <= 0, "Hết hàng", qty <= reorder, "Tồn thấp", "Đủ hàng" )` · `SWITCH( [Stock Status], "Hết hàng", "#B91C1C", "Tồn thấp", "#B45309", "#15803D" )` | Measure văn bản (không formatString) |
| `Selected Month / City / Product / Customer*` | `SELECTEDVALUE(...)` | Card drill-through & tiêu đề động |

### 7.3. Tạo measure trong Power BI Desktop (nếu làm lại từ đầu)

1. Chọn bảng `_Measures` → **Modeling → New measure**.
2. Dán công thức (VD `Total Revenue`) → gán **Format**: tiền `#,##0 "₫"`, số `#,##0`, phần trăm `0.0%`, MoM `+0.0%;-0.0%;0.0%`.
3. **Display folder**: `1. Doanh thu & Bán hàng` … `5. Phụ trợ UI` (đúng nhóm trong `DAX_Library.md`).
4. Với measure văn bản (`Stock Status`, `Selected …`): **để trống Format** (General).

---

## 8. Xây 3 trang báo cáo + trang drill-through

Dự án PBIP đã dựng sẵn **4 trang, 53 visual** (kích thước 1280×720, 16:9, theme `MIS_Store_Theme.json`). Bảng dưới vừa là "đề bài" để dựng lại tay vừa là mô tả trang thật.

### 8.1. Trang 1 — **Tổng quan điều hành** (`p_tongquan`)

| Visual | Loại | Trục / Values | Lưu ý định dạng |
|---|---|---|---|
| Banner `MIS STORE \| …` | Text box | — | Chữ navy đậm |
| 4 KPI chính | Card | `Total Revenue` · `Total Orders` · `Avg Order Value` · `Total Customers` | Màu navy/blue/teal/amber |
| 4 KPI phụ | Card | `MoM Growth %` · `MoM Growth Amount` · `Low Stock Count` · `Total Inventory Value` | Đỏ cho MoM âm & tồn thấp |
| Doanh thu theo tháng & MoM | **Line and clustered column chart** | X: `Dim_Date[YearMonth]` · Cột (Y): `Total Revenue` · Đường (Y2): `MoM Growth %` | Sắp theo trục X tăng dần |
| Cơ cấu doanh thu theo danh mục | Donut | Nhãn: `Dim_Products[category_name]` · Giá trị: `Total Revenue` | Legend bên phải |
| Doanh thu theo thành phố | Clustered bar | Nhãn: `Dim_Customers[city]` · Giá trị: `Total Revenue` | Hiển thị đơn vị *Triệu* (0 chữ số thập phân) |
| Doanh thu theo trạng thái đơn | Clustered bar | Nhãn: `Fact_Sales[order_status]` · Giá trị: `Revenue All Statuses` | Đối chiếu (gồm pending/cancelled); đơn vị Triệu |
| Doanh thu theo nhân viên | Clustered bar | Nhãn: `Dim_Employees[employee_name]` · Giá trị: `Total Revenue` | Đơn vị Triệu (0 chữ số thập phân) |
| Bảng Top 5 sản phẩm | Table | `Dim_Products[product_name]`, `Total Revenue`, `Total Quantity`, `Revenue Share %` | **Filter TopN** cấp visual: Top 5 theo SUM(`Fact_Sales[completed_revenue]`); sắp `Total Revenue` giảm dần |
| 3 Slicer | Slicer (Dropdown) | `Dim_Date[YearMonth]` · `Dim_Products[category_name]` · `Dim_Customers[city]` | Đặt trên header |

### 8.2. Trang 2 — **Sản phẩm & Tồn kho** (`p_sanpham`)

| Visual | Loại | Trục / Values |
|---|---|---|
| Banner | Text box | — |
| 4 KPI | Card | `Total Quantity` · `Products Sold` · `Low Stock Count` · `Low Stock Value` |
| Top 10 sản phẩm bán chạy | Bar chart (ngang) | Nhãn: `Dim_Products[product_name]` · Giá trị: `Total Revenue` · **Filter TopN = 10** theo SUM(`completed_revenue`) |
| Doanh thu theo danh mục | Clustered column | Nhãn: `Dim_Products[category_name]` · `Total Revenue` |
| Cảnh báo tồn kho thấp | Table | `Dim_Products[sku]`, `Dim_Products[product_name]`, `Fact_Inventory[stock_quantity]`, `Fact_Inventory[reorder_level]`, `Units Sold`, `Total Revenue` · **Filter categorical**: `Dim_Products[is_low_stock] = 1`; sắp `stock_quantity` tăng dần |
| Số lượng bán theo danh mục | Clustered bar | `Dim_Products[category_name]` · `Total Quantity` |
| Doanh thu theo nhân viên | Clustered bar | `Dim_Employees[employee_name]` · `Total Revenue` |
| Tồn kho hiện tại theo sản phẩm | Table | `Dim_Products[sku]`, `product_name`, `category_name`, `Fact_Inventory[stock_quantity]`, `Fact_Inventory[reorder_level]`, `Total Inventory Value` |
| 2 Slicer | Slicer | `Dim_Date[YearMonth]` · `Dim_Products[category_name]` |

### 8.3. Trang 3 — **Khách hàng & Nhân viên** (`p_khachhang`)

| Visual | Loại | Trục / Values |
|---|---|---|
| Banner | Text box | — |
| 4 KPI | Card | `Total Customers` · `New Customers` · `Returning Customers` · `Repeat Rate %` |
| Khách mới vs khách quay lại theo tháng | **Stacked column chart** (`columnChart`) | Nhãn: `Dim_Date[YearMonth]` · Trục Y: `New Customers`, `Returning Customers` (2 measure cùng ở Y — **không** dùng role *Series*) · Legend bật trên cùng |
| Khách hàng theo doanh thu | Table | `Dim_Customers[customer_name]`, `city`, `Total Orders`, `Total Revenue`, `Avg Order Value` — **nguồn drill-through** |
| Doanh thu theo thành phố | Clustered bar | `Dim_Customers[city]` · `Total Revenue` |
| Doanh thu theo vai trò nhân viên | Donut | `Dim_Employees[role]` · `Total Revenue` |
| Hiệu suất nhân viên bán hàng | Table | `Dim_Employees[employee_name]`, `role`, `Total Orders`, `Total Revenue`, `Avg Order Value` |
| 2 Slicer | Slicer | `Dim_Date[YearMonth]` · `Dim_Customers[city]` |

### 8.4. Trang 4 — **Chi tiết khách hàng** (ẩn, **drill-through**) (`p_chitiet_khachhang`)

- Trang đặt `visibility = HiddenInViewMode`, `type = Drillthrough`, tham số drill = `Dim_Customers[customer_name]`.
- Visual: card `Selected Customer Name` · `Selected Customer Revenue` · `Selected Customer Orders` · `Selected Customer City` · `Selected Customer Phone`; bảng **Các đơn hàng của khách đang chọn** (`Fact_Sales[order_code]`, `order_day`, `order_status`, `Total Quantity`, `Total Revenue`); bảng **Sản phẩm khách đã mua** (`Dim_Products[product_name]`, `category_name`, `Total Quantity`, `Total Revenue`); line **Doanh thu theo ngày** (`Fact_Sales[order_day]` × `Total Revenue`); nút **Back** (action button link *Back*).

**Cách dùng drill-through:** tại trang *Khách hàng & Nhân viên* → chuột phải 1 khách trong bảng "Khách hàng theo doanh thu" → **Drill through → Chi tiết khách hàng**.

### 8.5. Cách dựng lại trong Power BI Desktop (tóm tắt thao tác)

1. **Visual → Build**: chọn loại biểu đồ → kéo `Column` vào *X-axis / Category* → kéo measure vào *Y-axis*.
2. **Định dạng** (Format pane): bật *Data labels*, chọn *Display units = Millions*, *Value decimal places = 1*; *Title* đặt theo bảng trên.
3. **Filter TopN**: chọn visual → **Filters pane → Visual-level filters → chọn cột `product_name` → Filter type = Top N → Show items: Top 10 by value → kéo `Fact_Sales[completed_revenue]` (hoặc `Total Revenue`) → Apply filter**.
   - Trong PBIP, bộ lọc dùng là `TopN` aggregate `SUM(Fact_Sales[completed_revenue])` — do TopN của Power BI chỉ aggregate được cột, không aggregate được measure có `CALCULATE`.
4. **Filter categorical** cho bảng tồn thấp: Filters pane → kéo `Dim_Products[is_low_stock]` → *is 1* → Apply.
5. **Drill-through**: tạo trang mới → **Visualizations pane** → nút *Drill through* → kéo `Dim_Customers[customer_name]` vào *Add drill-through fields here* → bật *Turn on drill through*, *Keep all filters*.
6. **Slicer**: chọn loại *Slicer* → kéo field → *Dropdown*; định dạng header.
7. **Theme**: **View → Themes → Browse for themes** → chọn `MIS_Store_Theme.json` (đã nhúng sẵn trong PBIP).

---

## 9. Q&A / AI agent

Model đã bật Q&A tiếng Anh (`Bao_Cao.SemanticModel/definition.pbism → settings.qnaEnabled = true`). Q&A trả lời dựa trên **tên measure** và **tên cột** trong model, nên câu hỏi dùng được ngay khi mở PBIP.

> **Lưu ý 2026:** Microsoft thông báo các trải nghiệm Q&A sẽ ngừng từ **tháng 2/2027** và khuyến nghị **Copilot for Power BI**. Vì vậy ngoài Q&A, dự án có sẵn **kịch bản Q&A bằng tiếng Việt** dùng được với Copilot hoặc AI agent bên ngoài (Angular/ChatGPT với `powerbi/evidence/data.json`).

### 9.1. Dùng Q&A trong Power BI Desktop

1. Mở `powerbi/Bao_Cao.pbip`.
2. Trên trang báo cáo, chọn **Q&A visual** trong **Visualizations → Build visual** (nếu icon bị ẩn: **More options (…)** → *Restore default visuals*). Cách nhanh khác: **nhấp đúp vào vùng trống** trên trang báo cáo → gõ câu hỏi ngay trong hộp thoại Q&A.
3. Gõ câu hỏi, xem gợi ý autocomplete (tên bảng/cột/measure).

### 9.2. Kịch bản câu hỏi (English — dùng cho Q&A visual)

| Câu hỏi | Measure/chiều trả lời | Kết quả kỳ vọng trên seed |
|---|---|---|
| `total revenue` | Total Revenue | 19.210.000 ₫ |
| `total revenue by month` | Total Revenue × `Dim_Date[YearMonth]` | T1 3,41 Tr → T6 1,88 Tr |
| `top 5 products by total revenue` | Total Revenue × `Dim_Products[product_name]` | Giày chạy bộ 2,85 Tr; Balo 2,40 Tr; Quần jean slim 1,80 Tr; … |
| `revenue by category as a donut chart` | `Dim_Products[category_name]` | Giày dép 5,80 Tr (30,2%) |
| `total orders and avg order value by employee` | Total Orders, Avg Order Value | Lê Thị Hồng 5 đơn, 1,11 Tr/đơn |
| `low stock count` | Low Stock Count | 3 |
| `total inventory value` | Total Inventory Value | 361.880.000 ₫ |
| `new customers vs returning customers by month` | New Customers / Returning Customers × YearMonth | T1 4/0; T2 2/2; T4 0/4 |
| `revenue by city where city is Ha Noi` | Total Revenue × `Dim_Customers[city]` | 6.210.000 ₫ |
| `revenue by status` | Revenue All Statuses × `Fact_Sales[order_status]` | completed 19,21 Tr · cancelled 1,72 Tr · pending 0,65 Tr |

### 9.3. Kịch bản hỏi bằng tiếng Việt (chuyển sang câu Q&A tiếng Anh)

| Câu hỏi tiếng Việt | Câu Q&A tiếng Anh tương ứng | Trả lời kỳ vọng |
|---|---|---|
| "Tháng 6 doanh thu tăng hay giảm so với tháng 5?" | `MoM growth %` | −43,7% |
| "Sản phẩm nào bán chạy nhất?" | `top products by total revenue` | Giày chạy bộ (2,85 Tr) |
| "Kho còn bao nhiêu sản phẩm tồn thấp?" | `low stock count` | 3 |
| "Thành phố nào đóng góp doanh thu lớn nhất?" | `revenue by city` | Hà Nội 6,21 Tr |
| "Khách mới và khách quay lại mỗi tháng?" | `new customers and returning customers by month` | T1 4/0; T2 2/2; … |
| "Doanh thu trung bình mỗi đơn là bao nhiêu?" | `avg order value` | 914.762 ₫ |
| "Nhân viên nào bán giỏi nhất?" | `total revenue by employee` | Lê Thị Hồng 5,55 Tr |

### 9.4. Copilot (nếu tài khoản có)

Dùng cùng model đã bật `qnaEnabled`; prompt mẫu:
- *"Tóm tắt doanh thu theo tháng và chỉ ra rủi ro tồn kho."* → trả lời dựa trên `Total Revenue`, `MoM Growth %`, `Low Stock Count`.
- *"Những sản phẩm nào cần nhập hàng ngay?"* → `Low Stock Count`, bảng cảnh báo tồn thấp.
- *"So sánh doanh thu theo thành phố và đề xuất thành phố nên đẩy mạnh marketing."* → `Doanh thu theo thành phố`.

### 9.5. Kịch bản AI agent ngoài Power BI (dựa trên `evidence/data.json`)

Dùng khi trình diễn không có Copilot: đọc `powerbi/evidence/data.json` (trích từ SQL) và hỏi bằng tiếng Việt — câu trả lời neo vào các khóa `kpi`, `monthly`, `by_category`, `by_city`, `by_employee`, `top_products`, `low_stock`, `kpi_inventory`, `customers`, `new_returning_monthly`.

---

## 10. Kiểm đối số liệu DAX ↔ SQL

| Measure (Power BI) | Kỳ vọng trên seed | Truy vấn SQL kiểm đối |
|---|---|---|
| Total Revenue | **19.210.000 ₫** | `SELECT SUM(oi.quantity*oi.unit_price) FROM order_items oi JOIN orders o USING(order_id) WHERE o.status='completed'` |
| Total Orders | **21** | `COUNT(DISTINCT o.order_id) … status='completed'` |
| Total Quantity | **54** | `SUM(oi.quantity) … status='completed'` |
| Avg Order Value | **914.762 ₫** | 19.210.000 / 21 |
| Total Customers | **8** | `COUNT(DISTINCT o.customer_id) … completed` |
| MoM Growth % (T6) | **−43,7%** | (1.880.000 − 3.340.000) / 3.340.000 |
| Top 5 Concentration % | **53,7%** | 10.310.000 / 19.210.000 |
| Total Inventory Value | **361.880.000 ₫** | `SUM(stock_quantity*unit_price) WHERE is_active` |
| Low Stock Count | **3** (GD002, GD001, PK002) | `stock_quantity <= reorder_level AND is_active` |
| New Customers (01–06/2025) | **8** | `first_order_date` rơi trong khoảng đang chọn |

Bảng đầy đủ + ảnh: `powerbi/evidence/DAX_KiemDoi.png`; dữ liệu gốc: `powerbi/evidence/data.json`.

Sau khi Refresh Power BI, đối chiếu nhanh: tạo thẻ *Total Revenue* rồi so với kết quả SQL ở 2.4 (sau khi chạy lại seed).

---

## 11. Troubleshooting

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Power BI **timeout** khi kết nối (`db.<ref>.supabase.co:5432`) | Direct connection chỉ có **IPv6**; mạng IPv4-only báo timeout | Đổi sang **shared pooler — Session mode**: `aws-[INDEX]-<region>.pooler.supabase.com:5432` (copy host từ *Connect → Session pooler*), user `postgres.<project-ref>` |
| **connection refused / không tồn tại host** pooler | Tự ghép host từ tên region | `[INDEX]` là chỉ số cụm, không suy ra được → copy nguyên chuỗi từ Dashboard |
| **password authentication failed** khi Refresh | Dùng user `postgres` (direct) thay vì `postgres.<project-ref>` cho pooler; hoặc sai Database password | Pooler user là `postgres.<project-ref>`; reset mật khẩu ở *Project Settings → Database* nếu quên |
| Refresh hiện hộp thoại *"The connection isn't encrypted"* / lỗi **SSL / chứng chỉ** | Power BI Desktop không tin chứng chỉ máy chủ PostgreSQL (Supabase có bật SSL nhưng chứng chỉ không nằm trong Trusted Root) | Chọn **OK** để tiếp tục (chấp nhận kết nối không mã hoá) cho demo; muốn mã hoá có xác thực đầy đủ, tải chứng chỉ gốc ở *Database settings → SSL Configuration → Download Certificate* và cài vào Trusted Root của Windows |
| Power BI báo **`permission denied for table …`** | RLS bật nhưng thiếu policy SELECT; hoặc kết nối bằng role không được grant | Chạy lại file SQL (mục 2.6) để tạo đủ 7 policy `*_select_all` + `customers_insert_anon`; kiểm bằng `pg_policies` (2.3) |
| Web app: *"Không kết nối được Supabase. Kiểm tra URL, anon key và mạng."* | Sai URL (thừa dấu `/`, thiếu `https://`) hoặc key bị cắt khoảng trắng | Project URL phải bắt đầu `https://`; dán lại key đầy đủ; kiểm tra mạng/proxy |
| Web app: *"Không có quyền thực hiện thao tác này. Kiểm tra RLS policy và anon key."* | Dán `service_role`/secret key sai chỗ, hoặc chưa chạy SQL (chưa bật RLS/policy) | Dùng khóa **công khai** (publishable/anon); chạy file SQL |
| Web app: toast lỗi có nội dung *"Could not find the function public.create_order …"* (`PGRST202`) | Chưa chạy phần RPC trong file SQL | Chạy lại toàn bộ `supabase_schema_and_seed.sql` → kiểm tra `create_order`/`create_product` tồn tại |
| Web app: toast lỗi khi thêm khách/SKU | Trùng `phone`/`email`/`sku` | Đổi giá trị; thông báo tiếng Việt hiện ngay dưới toast |
| Tạo đơn bị chặn dù tồn kho hiển thị còn | Nhiều người dùng cùng lúc (tồn kho cũ trên client) | App gọi RPC `create_order` kiểm `SELECT … FOR UPDATE` trong transaction → thông báo "không đủ tồn kho (còn X, yêu cầu Y)"; tải lại dữ liệu (**Làm mới**) |
| Web app không tự kết nối lại | `localStorage` bị xoá / chặn (trình duyệt ẩn danh, mở file qua `file://` khác profile) | Nhập lại URL + key; bấm **Kết nối & kiểm tra** |
| Ngày trong Power BI lệch 1 ngày | Quên quy đổi UTC→VN | `order_day = Date.From(DateTimeZone.SwitchZone(order_date, 7))`; `first_order_date` cũng dùng `SwitchZone(…, 7)` (mục 5) |
| Biểu đồ tháng sắp sai thứ tự (T1, T10, T2…) | `YearMonth`/`MonthYear` chưa gán *Sort by column* | Gán sort = `YearMonthNo` (duy nhất); `MonthName` sort = `MonthNo` |
| Refresh Power BI xong số liệu không đổi | Refresh dùng credential cũ / chưa refresh | **Home → Refresh**; kiểm tra *Transform data → Data source settings* đúng Server pooler & Database `postgres` |
| Mở PBIP báo lỗi/thiếu tính năng | Chưa bật Preview feature | *File → Options → Preview features* → bật **Power BI Project (.pbip) save option** → mở lại `Bao_Cao.pbip` |
| Sửa SQL xong Power BI không thấy thay đổi schema | Model đang dùng cache | **Home → Refresh**; nếu thêm bảng/cột mới → *Transform data* kiểm tra lại |

---

## 12. Phụ lục: tái tạo toàn bộ ảnh evidence

Khi chưa có Power BI Desktop hoặc muốn dựng lại ảnh minh hoạ + số liệu kiểm đối một cách tất định (từ Postgres local container `btl-pg` hoặc Supabase qua `DATABASE_URL`):

```bash
# chạy từ thư mục gốc dự án
python3 powerbi/tools/extract_data.py     # → powerbi/evidence/data.json (số liệu thật từ SQL)
python3 powerbi/tools/render_evidence.py  # → powerbi/evidence/*.png

python3 powerbi/tools/gen_model.py        # TMDL: 7 bảng, 39 measure, 5 quan hệ
python3 powerbi/tools/gen_report.py       # PBIR: 4 trang, 53 visual
python3 powerbi/tools/gen_dax_doc.py      # powerbi/DAX_Library.md
python3 powerbi/tools/validate_pbip.py    # kiểm schema Microsoft + tham chiếu chéo TMDL
```

Kết quả `validate_pbip.py` phải là `✔ PBIP hợp lệ — không có lỗi.` trước khi mở bằng Power BI Desktop và *Save As* `.pbix`.

---

*Tài liệu này là Phase 5 trong [`ke-hoach-trien-khai-chi-tiet.md`](ke-hoach-trien-khai-chi-tiet.md). Mọi số liệu kỳ vọng (19.210.000 ₫ · 21 đơn · 54 SP · 361.880.000 ₫ tồn kho · 3 SKU tồn thấp) khớp với seed trong `database/supabase_schema_and_seed.sql` và `powerbi/evidence/data.json`.*
